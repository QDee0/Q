import sys
import json
from ai_agent import process_command
from app_config import load_config, save_config

def test_styles():
    config = load_config()
    
    # Test for Grok
    config["ai_engine"] = "grok"
    save_config(config)
    res_grok = process_command("play some music")
    print(f"Grok Style Response: {res_grok}")
    
    # Test for GPT
    config["ai_engine"] = "openai"
    save_config(config)
    res_gpt = process_command("play some music")
    print(f"GPT Style Response: {res_gpt}")
    
    # Test for Gemini
    config["ai_engine"] = "gemini"
    save_config(config)
    res_gemini = process_command("play some music")
    print(f"Gemini Style Response: {res_gemini}")

if __name__ == "__main__":
    test_styles()