import os
import json
import re
import torch
import torch.nn as nn
import torch.optim as optim
from model import IntentModel, export_to_json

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
        return torch.tensor(vec, dtype=torch.float32)
        
    for word in words:
        idx = djb2_hash(word) % size
        vec[idx] += 1.0
        
    norm = sum(x**2 for x in vec) ** 0.5
    if norm > 0:
        vec = [x / norm for x in vec]
        
    return torch.tensor(vec, dtype=torch.float32)

def load_training_dataset():
    paths = ["scratch/ai_trainer/training_dataset.json", "training_dataset.json"]
    for p in paths:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
    raise FileNotFoundError("Could not find training_dataset.json")

def train():
    dataset = load_training_dataset()
    
    # Generate templates database for inference lookup
    templates_db = {}
    
    # Prepare training samples: 3 tones for each query
    samples = []
    for idx, item in enumerate(dataset):
        templates_db[str(idx)] = {
            "gemini": item["responses"]["gemini"],
            "gpt": item["responses"]["gpt"],
            "grok": item["responses"]["grok"]
        }
        
        # Tone 0: Gemini, Tone 1: GPT, Tone 2: Grok
        for tone_idx, tone_name in enumerate(["gemini", "gpt", "grok"]):
            samples.append({
                "query": item["query"],
                "tone": tone_idx,
                "command": item["command"],
                "template": idx
            })
            
    # Export templates database to root
    with open("templates_db.json", "w", encoding="utf-8") as f:
        json.dump(templates_db, f, indent=2, ensure_ascii=False)
        
    model = IntentModel()
    optimizer = optim.Adam(model.parameters(), lr=0.01)
    criterion = nn.CrossEntropyLoss()
    epochs = 400
    
    logs = []
    
    for epoch in range(1, epochs + 1):
        optimizer.zero_grad()
        
        input_list = []
        target_cmd_list = []
        target_temp_list = []
        
        for sample in samples:
            text_vec = text_to_vector(sample["query"])
            tone_vec = [0.0, 0.0, 0.0]
            tone_vec[sample["tone"]] = 1.0
            tone_tensor = torch.tensor(tone_vec, dtype=torch.float32)
            input_tensor = torch.cat([text_vec, tone_tensor])
            
            input_list.append(input_tensor)
            target_cmd_list.append(sample["command"])
            target_temp_list.append(sample["template"])
            
        batch_inputs = torch.stack(input_list)
        batch_targets_cmd = torch.tensor(target_cmd_list, dtype=torch.long)
        batch_targets_temp = torch.tensor(target_temp_list, dtype=torch.long)
        
        outputs = model(batch_inputs)
        
        loss_cmd = criterion(outputs["command_logits"], batch_targets_cmd)
        loss_temp = criterion(outputs["template_logits"], batch_targets_temp)
        
        loss = loss_cmd + loss_temp
        
        loss.backward()
        optimizer.step()
        
        epoch_loss = loss.item()
        logs.append({
            "epoch": epoch,
            "avg_loss": epoch_loss
        })
        
        if epoch % 30 == 0:
            print(f"Epoch {epoch}/{epochs} | Avg Loss: {epoch_loss:.4f}")
            
    # Evaluate final accuracy
    correct_cmd = 0
    correct_temp = 0
    model.eval()
    with torch.no_grad():
        for sample in samples:
            text_vec = text_to_vector(sample["query"])
            tone_vec = [0.0, 0.0, 0.0]
            tone_vec[sample["tone"]] = 1.0
            tone_tensor = torch.tensor(tone_vec, dtype=torch.float32)
            input_tensor = torch.cat([text_vec, tone_tensor]).unsqueeze(0)
            
            outputs = model(input_tensor)
            pred_cmd = torch.argmax(outputs["command_logits"].squeeze(0)).item()
            pred_temp = torch.argmax(outputs["template_logits"].squeeze(0)).item()
            
            if pred_cmd == sample["command"]:
                correct_cmd += 1
            if pred_temp == sample["template"]:
                correct_temp += 1
                
    dataset_size = len(samples)
    print(f"Final Accuracy | Command: {correct_cmd}/{dataset_size} | Template: {correct_temp}/{dataset_size}")
    
    export_to_json(model, "model_weights.json")
    with open("training_log.json", "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=2)
    print("Training finished. Weights and templates exported successfully!")

if __name__ == "__main__":
    train()
