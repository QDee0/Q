#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <sstream>
#include <cmath>
#include <algorithm>
#include <cctype>

// Basic character-level parser for JSON nested arrays
std::vector<float> parse_1d_array(const std::string& str, size_t& pos) {
    std::vector<float> res;
    while (pos < str.size() && str[pos] != '[') pos++;
    pos++; // skip '['
    
    std::string num_str = "";
    while (pos < str.size() && str[pos] != ']') {
        char c = str[pos];
        if (std::isdigit(c) || c == '.' || c == '-' || c == 'e' || c == '+') {
            num_str += c;
        } else if (c == ',' || c == ' ' || c == '\n' || c == '\r') {
            if (!num_str.empty()) {
                res.push_back(std::stof(num_str));
                num_str = "";
            }
        }
        pos++;
    }
    if (!num_str.empty()) {
        res.push_back(std::stof(num_str));
    }
    pos++; // skip ']'
    return res;
}

std::vector<std::vector<float>> parse_2d_array(const std::string& str, size_t& pos) {
    std::vector<std::vector<float>> res;
    while (pos < str.size() && str[pos] != '[') pos++;
    pos++; // skip outer '['
    
    while (pos < str.size()) {
        while (pos < str.size() && std::isspace(str[pos])) pos++;
        if (str[pos] == ']') {
            pos++; // skip outer ']'
            break;
        }
        if (str[pos] == '[') {
            res.push_back(parse_1d_array(str, pos));
        } else if (str[pos] == ',') {
            pos++;
        }
    }
    return res;
}

unsigned int djb2_hash(const std::string& str) {
    unsigned int hash = 5381;
    for (char c : str) {
        hash = ((hash << 5) + hash) + static_cast<unsigned char>(c);
    }
    return hash;
}

std::vector<float> text_to_vector(const std::string& text, size_t size = 128) {
    std::vector<float> vec(size, 0.0f);
    std::string cleaned = "";
    
    // Normalize and clean string
    for (char c : text) {
        unsigned char uc = static_cast<unsigned char>(c);
        if (std::isalnum(uc) || uc == ' ' || uc > 127) { // keep cyrillic and ascii alphanumerics
            cleaned += std::tolower(uc);
        }
    }
    
    std::stringstream ss(cleaned);
    std::string word;
    int count = 0;
    while (ss >> word) {
        unsigned int h = djb2_hash(word);
        vec[h % size] += 1.0f;
        count++;
    }
    
    if (count == 0) return vec;
    
    // L2 Normalization
    float sum_sq = 0.0f;
    for (float val : vec) {
        sum_sq += val * val;
    }
    float norm = std::sqrt(sum_sq);
    if (norm > 0.0f) {
        for (float& val : vec) {
            val /= norm;
        }
    }
    return vec;
}

// Global weights
std::vector<std::vector<float>> fc1_w;
std::vector<float> fc1_b;
std::vector<std::vector<float>> fc2_w;
std::vector<float> fc2_b;
std::vector<std::vector<float>> cmd_w;
std::vector<float> cmd_b;
std::vector<std::vector<float>> tone_w;
std::vector<float> tone_b;
std::vector<std::vector<float>> temp_w;
std::vector<float> temp_b;

bool load_weights(const std::string& path) {
    std::ifstream file(path);
    if (!file.is_open()) return false;
    
    std::stringstream buffer;
    buffer << file.rdbuf();
    std::string content = buffer.str();
    
    size_t pos = 0;
    
    // Parse fc1
    pos = content.find("\"fc1\"", 0);
    if (pos == std::string::npos) return false;
    pos = content.find("\"weight\"", pos);
    fc1_w = parse_2d_array(content, pos);
    pos = content.find("\"bias\"", pos);
    fc1_b = parse_1d_array(content, pos);
    
    // Parse fc2
    pos = content.find("\"fc2\"", pos);
    if (pos == std::string::npos) return false;
    pos = content.find("\"weight\"", pos);
    fc2_w = parse_2d_array(content, pos);
    pos = content.find("\"bias\"", pos);
    fc2_b = parse_1d_array(content, pos);
    
    // Parse command_head
    pos = content.find("\"command_head\"", pos);
    if (pos == std::string::npos) return false;
    pos = content.find("\"weight\"", pos);
    cmd_w = parse_2d_array(content, pos);
    pos = content.find("\"bias\"", pos);
    cmd_b = parse_1d_array(content, pos);
    
    // Parse tone_head
    pos = content.find("\"tone_head\"", pos);
    if (pos == std::string::npos) return false;
    pos = content.find("\"weight\"", pos);
    tone_w = parse_2d_array(content, pos);
    pos = content.find("\"bias\"", pos);
    tone_b = parse_1d_array(content, pos);
    
    // Parse template_head
    pos = content.find("\"template_head\"", pos);
    if (pos == std::string::npos) return false;
    pos = content.find("\"weight\"", pos);
    temp_w = parse_2d_array(content, pos);
    pos = content.find("\"bias\"", pos);
    temp_b = parse_1d_array(content, pos);
    
    return true;
}

std::vector<float> forward_layer(const std::vector<float>& input, const std::vector<std::vector<float>>& weights, const std::vector<float>& biases, bool relu = true) {
    std::vector<float> output(biases.size(), 0.0f);
    for (size_t i = 0; i < biases.size(); ++i) {
        float sum = biases[i];
        for (size_t j = 0; j < input.size(); ++j) {
            sum += input[j] * weights[i][j];
        }
        output[i] = relu ? std::max(0.0f, sum) : sum;
    }
    return output;
}

int argmax(const std::vector<float>& vec) {
    return std::distance(vec.begin(), std::max_element(vec.begin(), vec.end()));
}

int main(int argc, char* argv[]) {
    if (argc < 2) {
        std::cerr << "Usage: " << argv[0] << " <query>" << std::endl;
        return 1;
    }
    
    std::string query = argv[1];
    
    if (!load_weights("model_weights.json")) {
        std::cerr << "Error: Could not load weights from model_weights.json" << std::endl;
        return 1;
    }
    
    std::vector<float> x = text_to_vector(query);
    
    std::vector<float> h1 = forward_layer(x, fc1_w, fc1_b, true);
    std::vector<float> h2 = forward_layer(h1, fc2_w, fc2_b, true);
    
    std::vector<float> cmd_logits = forward_layer(h2, cmd_w, cmd_b, false);
    std::vector<float> tone_logits = forward_layer(h2, tone_w, tone_b, false);
    std::vector<float> temp_logits = forward_layer(h2, temp_w, temp_b, false);
    
    std::cout << argmax(cmd_logits) << " " << argmax(tone_logits) << " " << argmax(temp_logits) << std::endl;
    
    return 0;
}
