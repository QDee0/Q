import re

def try_parse_audio_control(user_text):
    text = user_text.lower().strip("?!., ")
    
    # 1. Перевірка на перемикання пристроїв (set_device)
    switch_verbs = ["переключи", "перемкни", "зміни", "переключити", "перемкнути", "змінити", "switch", "change"]
    is_switch = any(v in text for v in switch_verbs)
    
    if is_switch:
        is_input = any(w in text for w in ["мікрофон", "микрофон", "ввід", "запис", "mic", "input"])
        is_output = any(w in text for w in ["динамік", "колонки", "навушники", "вивід", "відтворення", "speakers", "headphones", "output"])
        is_other = "інш" in text or "other" in text or ("мікрофон" in text or "микрофон" in text or "ввід" in text or "вивід" in text or "пристрій" in text or "пристрої" in text)
        
        target_channel = None
        channels = {
            "навушники": ["навушники", "навушників", "навушниках", "headphones"],
            "колонки": ["колонки", "колонок", "колонках", "динаміки", "динаміків", "speakers"],
            "гра": ["гра", "гри", "гру", "ігри", "ігру", "ігра", "game", "gaming"],
            "чат": ["чат", "чату", "chat"],
            "медіа": ["медіа", "media"],
            "допоміжний": ["допоміжний", "aux"]
        }
        for channel_key, variants in channels.items():
            if any(v in text for v in variants):
                target_channel = channel_key
                break
                
        if is_other:
            if is_input:
                return "audio_control", {"action": "audio_control", "sub_action": "set_device", "device_keyword": "мікрофон на інший"}
            else:
                return "audio_control", {"action": "audio_control", "sub_action": "set_device", "device_keyword": "динамік на інший"}
                
        if target_channel:
            return "audio_control", {"action": "audio_control", "sub_action": "set_device", "device_keyword": target_channel}
            
        # Fallback cycling if switch verb is present but no explicit target/other keywords (e.g. "зміни мікрофон")
        if is_input:
            return "audio_control", {"action": "audio_control", "sub_action": "set_device", "device_keyword": "мікрофон на інший"}
        else:
            return "audio_control", {"action": "audio_control", "sub_action": "set_device", "device_keyword": "динамік на інший"}

    # 2. Existing volume controls fallback
    channels = {
        "гра": ["гра", "гри", "гру", "ігри", "ігру", "ігра", "game", "gaming"],
        "чат": ["чат", "чату", "chat"],
        "медіа": ["медіа", "media"],
        "мікрофон": ["мікрофон", "мікрофона", "мікрофону", "mic", "microphone"],
        "допоміжний": ["допоміжний", "aux"],
        "навушники": ["навушники", "навушників", "навушниках", "headphones"],
        "колонки": ["колонки", "колонок", "колонках", "динаміки", "динаміків", "speakers"]
    }
    
    matched_channel = None
    for channel_key, variants in channels.items():
        if any(v in text for v in variants):
            matched_channel = channel_key
            break
            
    mute_verbs = ["вимкни", "виключи", "вимкнути", "виключити", "приглуши", "заглуши", "тиша", "без звуку"]
    unmute_verbs = ["увімкни", "включи", "увімкнути", "включити", "поверни звук"]
    
    device_keyword = matched_channel if matched_channel else "system_master"
    
    if any(v in text for v in mute_verbs) and ("гучність" in text or "звук" in text or "гучності" in text or "звуку" in text):
        return "audio_control", {"sub_action": "set_volume", "device_keyword": device_keyword, "level": 0}
        
    if any(v in text for v in unmute_verbs) and ("гучність" in text or "звук" in text or "гучності" in text or "звуку" in text):
        return "audio_control", {"sub_action": "set_volume", "device_keyword": device_keyword, "level": 50}
        
    m = re.search(r"(\d+)\s*%?", text)
    if m:
        level = int(m.group(1))
        if 0 <= level <= 100:
            volume_keywords = ["гучність", "звук", "гучності", "volume", "sound", "level", "рівень"]
            if any(k in text for k in volume_keywords) or matched_channel:
                return "audio_control", {"sub_action": "set_volume", "device_keyword": device_keyword, "level": level}
                
    return None

def test():
    test_cases = [
        "Переключи пристрій мікрофона на інший",
        "Перемкни мікрофон на інший",
        "Зміни мікрофон",
        "Переключи пристрій виводу на інший",
        "Перемкни пристрій відтворення на інший",
        "Зміни колонки на інші",
        "Перемкни звук на навушники",
        "збільш гучність гри на 40",
        "вимкни звук мікрофона",
        "переключи на колонки"
    ]
    with open("scratch/parser_test_output.txt", "w", encoding="utf-8") as f:
        for tc in test_cases:
            res = try_parse_audio_control(tc)
            f.write(f"Input: '{tc}'\nResult: {res}\n\n")

if __name__ == "__main__":
    test()
