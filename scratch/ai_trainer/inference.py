import sys
import json
import re
import math

def djb2_hash(s):
    h = 5381
    for char in s:
        h = ((h << 5) + h) + ord(char)
    return h & 0xFFFFFFFF

def text_to_vector(text, size=128):
    text = text.lower()
    text = re.sub(r'[^a-zа-яіїєґ0-9\s]', '', text)
    words = text.split()
    
    vec = [0.0] * size
    if not words:
        return vec
        
    for word in words:
        idx = djb2_hash(word) % size
        vec[idx] += 1.0
        
    norm = sum(x**2 for x in vec) ** 0.5
    if norm > 0:
        vec = [x / norm for x in vec]
        
    return vec

def forward_layer(input_vec, weight_matrix, bias_vector, relu=True):
    output = []
    for i in range(len(bias_vector)):
        val = bias_vector[i]
        for j in range(len(input_vec)):
            val += input_vec[j] * weight_matrix[i][j]
        if relu:
            val = max(0.0, val)
        output.append(val)
    return output

def argmax(vec):
    return vec.index(max(vec))

def main():
    if len(sys.argv) < 2:
        print("Usage: python inference.py <query>")
        sys.exit(1)
        
    query = sys.argv[1]
    
    try:
        with open("model_weights.json", "r", encoding="utf-8") as f:
            weights = json.load(f)
    except Exception as e:
        # Спробуємо знайти у поточній папці
        try:
            with open("scratch/ai_trainer/model_weights.json", "r", encoding="utf-8") as f:
                weights = json.load(f)
        except Exception:
            print("Error: Could not load model_weights.json")
            sys.exit(1)
            
    x = text_to_vector(query)
    
    h1 = forward_layer(x, weights["fc1"]["weight"], weights["fc1"]["bias"], relu=True)
    h2 = forward_layer(h1, weights["fc2"]["weight"], weights["fc2"]["bias"], relu=True)
    
    cmd_logits = forward_layer(h2, weights["command_head"]["weight"], weights["command_head"]["bias"], relu=False)
    tone_logits = forward_layer(h2, weights["tone_head"]["weight"], weights["tone_head"]["bias"], relu=False)
    temp_logits = forward_layer(h2, weights["template_head"]["weight"], weights["template_head"]["bias"], relu=False)
    
    print(f"{argmax(cmd_logits)} {argmax(tone_logits)} {argmax(temp_logits)}")

if __name__ == "__main__":
    main()
