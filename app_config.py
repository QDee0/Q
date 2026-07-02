import json
import os

CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "wake_words": ["к'ю", "кю", "q", "привіт к'ю", "q q", "кю кю", "кіу"],
    "pause_threshold": 0.7,
    "hotkey": "ctrl+shift+q",
    "stop_hotkey": "ctrl+shift+a",
    "ai_engine": "gemini", # or "grok"
    "stt_engine": "google", # or "local_whisper"
    "whisper_model_size": "base",
    "voice_volume": 1.0,
    "autostart": False,
    "auto_listen": False,
    "follow_up_time": 5,
    "telegram_enabled": False,
    "telegram_token": "",
    "telegram_auth_key": "",
    "telegram_authorized_chats": [],
    "input_device": "default",
    "output_device": "default",
    "server_host": "0.0.0.0",
    "server_port": 8000,
    "gmail_username": "",
    "gmail_password": "",
    "discord_webhook_url": "",
    "github_plugins_repo": "QDee0/q-plugins-repository",
    "monitored_repos": ["QDee0/q-plugins-repository"]
}

def generate_auth_key():
    import random
    import string
    chars = string.ascii_uppercase + string.digits
    return "Q-" + "".join(random.choice(chars) for _ in range(6))

def load_config():
    if not os.path.exists(CONFIG_FILE):
        config = DEFAULT_CONFIG.copy()
        config["telegram_auth_key"] = generate_auth_key()
        save_config(config)
        return config
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Merge with defaults
            for k, v in DEFAULT_CONFIG.items():
                if k not in data:
                    data[k] = v
            
            # Ensure telegram_auth_key exists
            if not data.get("telegram_auth_key"):
                data["telegram_auth_key"] = generate_auth_key()
                save_config(data)
                
            return data
    except Exception:
        config = DEFAULT_CONFIG.copy()
        config["telegram_auth_key"] = generate_auth_key()
        return config


def save_config(config_data):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config_data, f, ensure_ascii=False, indent=4)
