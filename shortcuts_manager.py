import json
import os

SHORTCUTS_FILE = "app_shortcuts.json"

def load_shortcuts():
    if not os.path.exists(SHORTCUTS_FILE):
        return {}
    try:
        with open(SHORTCUTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_shortcuts(data):
    with open(SHORTCUTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
