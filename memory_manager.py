import json
import os

MEMORY_FILE = "memorized_commands.json"

def load_memorized_commands():
    if not os.path.exists(MEMORY_FILE):
        return []
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_memorized_commands(commands):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(commands, f, ensure_ascii=False, indent=4)

def add_memorized_command(original_text, keywords, action_type, payload):
    commands = load_memorized_commands()
    
    # Check if a command with the exact original_text already exists to update it,
    # otherwise append a new one.
    updated = False
    for cmd in commands:
        if cmd.get("original_text") == original_text:
            cmd["keywords"] = keywords
            cmd["action_type"] = action_type
            cmd["payload"] = payload
            updated = True
            break
            
    if not updated:
        commands.append({
            "original_text": original_text,
            "keywords": keywords,
            "action_type": action_type,
            "payload": payload
        })
        
    save_memorized_commands(commands)
    return True

def delete_memorized_command(original_text):
    commands = load_memorized_commands()
    commands = [cmd for cmd in commands if cmd.get("original_text") != original_text]
    save_memorized_commands(commands)
    return True

