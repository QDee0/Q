import os
import subprocess
import base64
from io import BytesIO
import pyautogui
from PIL import Image
from dotenv import load_dotenv
import json
import winreg
import re
import glob
import time

from app_config import load_config
from shortcuts_manager import load_shortcuts
from memory_manager import load_memorized_commands, add_memorized_command

UKR_ENG_MAPPING = {
    "діскорд": "discord",
    "дискорд": "discord",
    "стім": "steam",
    "стим": "steam",
    "спотіфай": "spotify",
    "спотифай": "spotify",
    "кс": "counter-strike",
    "кс2": "counter-strike 2",
    "кс 2": "counter-strike 2",
    "ксго": "csgo",
    "кс го": "csgo",
    "контр страйк": "counter-strike",
    "контр-страйк": "counter-strike",
    "телеграм": "telegram",
    "хром": "chrome",
    "гугл хром": "chrome",
    "опера": "opera",
    "едж": "edge",
    "ворд": "word",
    "ексель": "excel",
    "паверпоінт": "powerpoint",
    "блокнот": "notepad",
    "калькулятор": "calc",
    "провідник": "explorer",
    "скайп": "skype",
    "браузер": "browser",
    "інтернет": "browser"
}

APP_SYNONYMS = {
    "cs2": ["cs2", "counter-strike 2", "counter strike 2", "cs 2", "counter-strike", "counter strike"],
    "counter-strike 2": ["cs2", "counter-strike 2", "counter strike 2", "cs 2", "counter-strike", "counter strike"],
    "кс2": ["cs2", "counter-strike 2", "counter strike 2", "cs 2", "counter-strike", "counter strike"],
    "кс 2": ["cs2", "counter-strike 2", "counter strike 2", "cs 2", "counter-strike", "counter strike"],
    "кс": ["cs2", "counter-strike 2", "counter strike 2", "cs 2", "counter-strike", "counter strike", "csgo", "cs:go"],
    "discord": ["discord", "діскорд", "дискорд"],
    "steam": ["steam", "стім", "стим"],
    "spotify": ["spotify", "спотіфай", "спотифай"],
    "browser": ["browser", "chrome", "edge", "opera", "firefox", "brave", "браузер", "інтернет", "msedge"]
}

def normalize_name(name):
    # Remove punctuation, lowercase, and collapse multiple spaces
    name = re.sub(r'[^\w\s]', ' ', name.lower())
    return " ".join(name.split())

def get_steam_path():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        steam_path, _ = winreg.QueryValueEx(key, "SteamPath")
        winreg.CloseKey(key)
        return steam_path.replace("\\", "/")
    except Exception:
        pass
    
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Wow6432Node\Valve\Steam")
        steam_path, _ = winreg.QueryValueEx(key, "InstallPath")
        winreg.CloseKey(key)
        return steam_path.replace("\\", "/")
    except Exception:
        pass
        
    for path in [r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam", r"E:\Steam", r"D:\Steam"]:
        if os.path.exists(path):
            return path.replace("\\", "/")
    return None

_shortcuts_cache = None
_shortcuts_cache_time = 0
_steam_games_cache = None
_steam_games_cache_time = 0

def get_installed_steam_games():
    global _steam_games_cache, _steam_games_cache_time
    current_time = time.time()
    if _steam_games_cache is not None and (current_time - _steam_games_cache_time) < 300:
        return _steam_games_cache

    steam_path = get_steam_path()
    if not steam_path:
        return {}
        
    acf_paths = [os.path.join(steam_path, "steamapps")]
    lib_vdf = os.path.join(steam_path, "steamapps", "libraryfolders.vdf")
    if os.path.exists(lib_vdf):
        try:
            with open(lib_vdf, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                paths = re.findall(r'"path"\s+"([^"]+)"', content)
                for path in paths:
                    p = os.path.join(path.replace("\\\\", "/").replace("\\", "/"), "steamapps")
                    if os.path.exists(p) and p not in acf_paths:
                        acf_paths.append(p)
        except:
            pass
            
    games = {}
    
    # 1. Scan appmanifest files (installed games)
    for acf_dir in acf_paths:
        for fpath in glob.glob(os.path.join(acf_dir, "appmanifest_*.acf")):
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    acf = f.read()
                    appid_match = re.search(r'"appid"\s+"(\d+)"', acf)
                    name_match = re.search(r'"name"\s+"([^"]+)"', acf)
                    if appid_match and name_match:
                        games[name_match.group(1).lower()] = appid_match.group(1)
            except:
                pass
                
    # 2. Hardcoded database of popular games (especially if they are not installed or are streamed)
    popular_games = {
        "the witcher 3: wild hunt": "292030",
        "the witcher 3": "292030",
        "witcher 3": "292030",
        "witcher": "292030",
        "відьмак 3: дикий гін": "292030",
        "відьмак 3": "292030",
        "відьмак": "292030",
        "cyberpunk 2077": "1091500",
        "cyberpunk": "1091500",
        "кіберпанк": "1091500",
        "grand theft auto v": "271590",
        "gta v": "271590",
        "gta 5": "271590",
        "gta": "271590",
        "гта 5": "271590",
        "гта": "271590",
        "dota 2": "570",
        "dota": "570",
        "дота": "570",
        "rust": "252490",
        "раст": "252490",
        "pubg: battlegrounds": "578080",
        "pubg": "578080",
        "пабг": "578080",
        "apex legends": "1172470",
        "apex": "1172470",
        "апекс": "1172470",
        "counter-strike 2": "730",
        "cs2": "730",
        "кс2": "730",
        "кс 2": "730",
        "кс": "730",
    }
    
    for name, appid in popular_games.items():
        if name not in games:
            games[name] = appid
            
    _steam_games_cache = games
    _steam_games_cache_time = current_time
    return games

def get_windows_shortcuts():
    global _shortcuts_cache, _shortcuts_cache_time
    current_time = time.time()
    if _shortcuts_cache is not None and (current_time - _shortcuts_cache_time) < 300:
        return _shortcuts_cache

    dirs = []
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
        for folder_name in ["Desktop", "Programs"]:
            try:
                val, _ = winreg.QueryValueEx(key, folder_name)
                dirs.append(os.path.expandvars(val))
            except: pass
        winreg.CloseKey(key)
    except: pass

    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
        for folder_name in ["Common Desktop", "Common Programs"]:
            try:
                val, _ = winreg.QueryValueEx(key, folder_name)
                dirs.append(os.path.expandvars(val))
            except: pass
        winreg.CloseKey(key)
    except: pass

    user_profile = os.environ.get("USERPROFILE", "")
    program_data = os.environ.get("ProgramData", r"C:\ProgramData")
    
    fallback_dirs = [
        os.path.join(user_profile, "Desktop"),
        os.path.join(user_profile, "OneDrive", "Desktop"),
        os.path.join(user_profile, "AppData", "Roaming", "Microsoft", "Windows", "Start Menu", "Programs"),
        os.path.join(program_data, "Microsoft", "Windows", "Start Menu", "Programs"),
        r"C:\Users\Public\Desktop"
    ]
    
    for d in fallback_dirs:
        if d and os.path.exists(d) and d not in dirs:
            dirs.append(d)

    shortcuts = {}
    for directory in dirs:
        if not directory or not os.path.exists(directory):
            continue
        for root, _, files in os.walk(directory):
            for file in files:
                if file.lower().endswith((".lnk", ".url")):
                    name_without_ext = os.path.splitext(file)[0]
                    path = os.path.join(root, file)
                    shortcuts[name_without_ext.lower()] = path
    _shortcuts_cache = shortcuts
    _shortcuts_cache_time = current_time
    return shortcuts

def get_name_variants(name):
    variants = {name.lower()}
    mapped = UKR_ENG_MAPPING.get(name.lower())
    if mapped:
        variants.add(mapped)
    for k, syn_list in APP_SYNONYMS.items():
        if name.lower() == k or (mapped and mapped == k):
            variants.update(syn_list)
    return variants

def resolve_app_path(app_name):
    custom_shortcuts = load_shortcuts()
    system_shortcuts = get_windows_shortcuts()
    steam_games = get_installed_steam_games()
    
    query_variants = get_name_variants(app_name)
    normalized_queries = {normalize_name(q) for q in query_variants}
    
    # 1. Custom shortcuts check (exact or synonym normalized check)
    for key, path in custom_shortcuts.items():
        key_variants = get_name_variants(key)
        normalized_keys = {normalize_name(k) for k in key_variants}
        if normalized_queries.intersection(normalized_keys):
            return path, key
            
    # 2. Steam games check (exact or synonym normalized check)
    for game_name, appid in steam_games.items():
        game_variants = get_name_variants(game_name)
        normalized_keys = {normalize_name(k) for k in game_variants}
        if normalized_queries.intersection(normalized_keys):
            return f"steam://rungameid/{appid}", game_name.title()
            
    # 3. System shortcuts check (exact or synonym normalized check)
    for key, path in system_shortcuts.items():
        key_variants = get_name_variants(key)
        normalized_keys = {normalize_name(k) for k in key_variants}
        if normalized_queries.intersection(normalized_keys):
            friendly_name = os.path.splitext(os.path.basename(path))[0]
            return path, friendly_name
            
    # 4. Fallback substring check on system shortcuts (normalized)
    for key, path in system_shortcuts.items():
        norm_key = normalize_name(key)
        for n_q in normalized_queries:
            if n_q and (n_q in norm_key or norm_key in n_q):
                friendly_name = os.path.splitext(os.path.basename(path))[0]
                return path, friendly_name
                
    # 5. Fallback substring check on Steam games (normalized)
    for game_name, appid in steam_games.items():
        norm_game = normalize_name(game_name)
        for n_q in normalized_queries:
            if n_q and (n_q in norm_game or norm_game in n_q):
                return f"steam://rungameid/{appid}", game_name.title()
                
    return None, None

load_dotenv()

active_processes = []
chat_history = []

def stop_active_processes():
    """Зупиняє всі запущені процеси (PowerShell або Python)."""
    global active_processes
    for p in active_processes:
        try:
            p.terminate()
        except:
            pass
    active_processes.clear()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
XAI_API_KEY = os.getenv("XAI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

BASE_SYSTEM_INSTRUCTION = """
Ти - голосовий асистент "К'ю", створений для ПК на Windows.
У тебе є здатність керувати мишкою та клавіатурою і бачити екран.

Обери ОДИН з наступних варіантів для відповіді:

1. Якщо користувач просить виконати дію на ПК (запустити програму, відкрити вікно, налаштування, сайт тощо), відповідай ВИКЛЮЧНО у форматі MARKDOWN блоку коду PowerShell:
```powershell
Start-Process "calc.exe"
```

2. Якщо потрібно виконати складнішу дію, наприклад клікнути мишкою, ввести текст чи керувати інтерфейсом за допомогою pyautogui/keyboard, відповідай ВИКЛЮЧНО у форматі MARKDOWN блоку коду Python:
```python
import pyautogui
pyautogui.click(100, 200)
```

3. Згенерувати нову навичку (якщо просять додати функцію):
```python
def my_new_skill():
    pass
```

4. Змінити твоє ім'я (wake words):
```json
{"new_names": ["нове ім'я"]}
```

5. Створити таймер або нагадування (в секундах):
```json
{"action": "timer", "seconds": 600, "message": "Час перевірити духовку"}
```

6. Пошук в Інтернеті (наприклад, новини, погода, поточні події):
```json
{"action": "search_web", "query": "новини технологій"}
```

7. Пошук у локальній Базі Знань (читання завантажених користувачем документів, файлів):
```json
{"action": "search_rag", "query": "умови договору оренди"}
```

8. Керування звуком та пристроями відтворення:
```json
{"action": "audio_control", "sub_action": "set_volume", "device_keyword": "гра", "level": 50}
```
або для перемикання звуку на інший пристрій:
```json
{"action": "audio_control", "sub_action": "set_device", "device_keyword": "навушники"}
```
(Можливі device_keyword: гра, чат, медіа, мікрофон, навушники, колонки).

9. Звичайна розмова / відповідь на запитання: якщо це звичайне питання, інформаційний запит, пояснення, або просто розмова (наприклад: "розкажи мені повну абревіатуру нато", "яка погода була вчора", "привіт", "хто ти"), відповідай коротко і зрозуміло ЗВИЧАЙНИМ ТЕКСТОМ (БЕЗ жодних блоків коду, БЕЗ ```python, БЕЗ ```powershell і БЕЗ ```json). Просто напиши текстову відповідь.

10. Управління локальним медіа-плеєром та завантаженням музики:
```json
{"action": "media_control", "sub_action": "play"}
{"action": "media_control", "sub_action": "pause"}
{"action": "media_control", "sub_action": "stop"}
{"action": "media_control", "sub_action": "next"}
{"action": "media_control", "sub_action": "prev"}
{"action": "media_control", "sub_action": "set_volume", "level": 70}
{"action": "media_control", "sub_action": "download", "query": "назва пісні", "permanently": true}
```
Примітка: Якщо користувач використовує слово "завантаж", встановлюйте "permanently": true. Якщо користувач каже просто "увімкни", "програй", "запусти пісню" без слова "завантаж", встановлюйте "permanently": false (для тимчасового відтворення/стрімінгу).

11. Керування локальними контейнерами Docker (для розробників):
```json
{"action": "docker_control", "sub_action": "list"}
{"action": "docker_control", "sub_action": "start", "container_name": "my-nginx"}
{"action": "docker_control", "sub_action": "stop", "container_name": "my-nginx"}
{"action": "docker_control", "sub_action": "logs", "container_name": "my-nginx", "lines": 40}
{"action": "docker_control", "sub_action": "status", "container_name": "my-nginx"}
```

ВАЖЛИВО:
- Не пиши жодних вступних слів чи пояснень перед блоками коду, якщо обираєш варіанти 1-8, 10-11. Видавай тільки блок коду або JSON.
- Для варіанту 9 (звичайна розмова та запитання) пиши виключно чистий текст відповіді без будь-яких markdown блоків.
- Якщо користувач просить "відкрий калькулятор" або "запусти браузер", НЕ ПИШИ "ось команда". ВІДРАЗУ видавай блок ```powershell !
- Для введення тексту (особливо кирилицею) ОБОВ'ЯЗКОВО використовуй `keyboard.write` в Python скриптах:
```python
import pyautogui
import keyboard
pyautogui.write = lambda text, interval=0.0: keyboard.write(text)
```
- Для пошуку та фокусування вікон додатків (наприклад, Telegram, Discord, Chrome) використовуй `pywinauto` для надійності:
```python
import os
import time
from pywinauto import Application
try:
    app = Application().connect(title_re=".*Telegram.*", found_index=0)
    app.window(title_re=".*Telegram.*").set_focus()
except Exception:
    os.startfile("tg://")
    time.sleep(1.5)
    app = Application().connect(title_re=".*Telegram.*", found_index=0)
    app.window(title_re=".*Telegram.*").set_focus()
```
- Якщо тебе просять відкрити конкретний чат або контакт у Telegram (наприклад, "відкрий чат діма машков" або "знайди в телеграмі чат діма"), використовуй такий Python скрипт:
```python
import os
import time
from pywinauto import Application
import pyautogui
import keyboard

try:
    app = Application().connect(title_re=".*Telegram.*", found_index=0)
    win = app.window(title_re=".*Telegram.*")
    win.set_focus()
except Exception:
    os.startfile("tg://")
    time.sleep(1.5)
    app = Application().connect(title_re=".*Telegram.*", found_index=0)
    win = app.window(title_re=".*Telegram.*")
    win.set_focus()

time.sleep(0.2)
pyautogui.hotkey('ctrl', 'f')
time.sleep(0.2)
keyboard.write('ім\'я контакту')
time.sleep(0.5)
pyautogui.press('enter')
```
- Якщо ти отримав скріншот, ти бачиш екран користувача. Якщо тебе просять написати в месенджер чи документ, знайди поле вводу (його координати x, y з урахуванням роздільної здатності скріншоту приблизно), і поверни скрипт pyautogui, що клікає туди, а для введення тексту використовує `keyboard.write`.
"""

system_instruction = BASE_SYSTEM_INSTRUCTION

gemini_model = None
xai_client = None
groq_client = None
ollama_client = None

def init_gemini():
    global gemini_model, system_instruction
    if GEMINI_API_KEY and gemini_model is None:
        try:
            import google.generativeai as genai
            genai.configure(api_key=GEMINI_API_KEY)
            gemini_model = genai.GenerativeModel(
                model_name="gemini-2.5-flash",
                system_instruction=system_instruction,
                generation_config={"temperature": 0.1}
            )
        except Exception as e:
            print(f"Error initializing Gemini: {e}")

def get_xai_client():
    global xai_client
    if xai_client is None and XAI_API_KEY:
        try:
            import openai
            xai_client = openai.OpenAI(
                api_key=XAI_API_KEY,
                base_url="https://api.xai.com/v1"
            )
        except Exception as e:
            print(f"Error initializing Grok client: {e}")
    return xai_client

def get_groq_client():
    global groq_client
    if groq_client is None and GROQ_API_KEY:
        try:
            import openai
            groq_client = openai.OpenAI(
                api_key=GROQ_API_KEY,
                base_url="https://api.groq.com/openai/v1"
            )
        except Exception as e:
            print(f"Error initializing Groq client: {e}")
    return groq_client

def get_ollama_client():
    global ollama_client
    if ollama_client is None:
        try:
            import openai
            ollama_client = openai.OpenAI(
                api_key="ollama_local",
                base_url="http://localhost:11434/v1"
            )
        except Exception as e:
            print(f"Error initializing Ollama client: {e}")
    return ollama_client

def update_system_instruction(plugins_doc=""):
    global system_instruction, gemini_model
    if plugins_doc:
        system_instruction = BASE_SYSTEM_INSTRUCTION + "\n\n" + plugins_doc
    else:
        system_instruction = BASE_SYSTEM_INSTRUCTION
    gemini_model = None

def get_screenshot_base64(engine):
    from screen_annotator import get_annotated_screenshot
    annotated_path = get_annotated_screenshot()
    if annotated_path and os.path.exists(annotated_path):
        screenshot = Image.open(annotated_path)
    else:
        screenshot = pyautogui.screenshot()
        
    buffered = BytesIO()
    
    # Зменшуємо щоб уникнути лімітів
    if engine in ["groq", "ollama"]:
        screenshot.thumbnail((1024, 768)) # Groq and Ollama are more sensitive to huge images
    else:
        screenshot.thumbnail((1920, 1080))
        
    screenshot.save(buffered, format="JPEG", quality=85)
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

CLOSE_APP_PROCESS_MAPPING = {
    "діскорд": "discord",
    "дискорд": "discord",
    "discord": "discord",
    "стім": "steam",
    "стим": "steam",
    "steam": "steam",
    "телеграм": "telegram",
    "telegram": "telegram",
    "тг": "telegram",
    "tg": "telegram",
    "хром": "chrome",
    "chrome": "chrome",
    "гугл хром": "chrome",
    "едж": "msedge",
    "edge": "msedge",
    "microsoft edge": "msedge",
    "спотіфай": "spotify",
    "spotify": "spotify",
    "ворд": "winword",
    "word": "winword",
    "ексель": "excel",
    "excel": "excel",
    "паверпоінт": "powerpnt",
    "powerpoint": "powerpnt",
    "блокнот": "notepad",
    "notepad": "notepad",
    "калькулятор": "calc",
    "calc": "calc",
    "провідник": "explorer",
    "explorer": "explorer",
    "скайп": "skype",
    "skype": "skype",
    "вайбер": "viber",
    "viber": "viber",
    "зум": "zoom",
    "zoom": "zoom",
    "тімс": "teams",
    "teams": "teams"
}

def try_parse_close_app(user_text):
    text = user_text.lower().strip("?!., ")
    
    # Ключові дієслова для закриття/вимкнення
    close_verbs = r"(?:вимкни|закрий|зупини|виключи|заверши|убий|вимкнути|закрити|виключити|завершити|close|exit|quit|kill|stop)"
    
    # Патерн: вимкни [назва]
    pat = rf"^{close_verbs}\s+(?:додаток|програму|гру|процес\s+)?(.+)$"
    
    m = re.match(pat, text, re.IGNORECASE)
    if m:
        app_name = m.group(1).strip()
        # Виключаємо загальні службові слова та аудіо-команди
        if app_name in ["", "дію", "музику", "відтворення", "себе", "команду", "дзвінок", "звонок", "розмову"] or any(x in app_name for x in ["гучність", "звук", "динамік", "колонки"]):
            return None
        return app_name
    return None

def try_parse_disconnect_call(user_text):
    text = user_text.lower().strip("?!., ")
    
    # Ключові слова для відключення від дзвінка / войсу / каналу
    disconnect_verbs = r"(?:відключись|вийди|поклади|скинь|заверши|вимкни|відключити|вийти|покласти|скинути|завершити|вимкнути)"
    call_words = r"(?:дзвінка|дзвінок|звонка|звонок|розмови|розмову|зв'язку|аудіодзвінка|відеодзвінка|трубку|войсу|войс|голосового\s+каналу|голосовий\s+канал|каналу|канал|кімнати|кімнату)"
    
    # Патерн: відключись з звонка в [назва]
    patterns = [
        rf"^{disconnect_verbs}\s+(?:з|від|із|з-під\s+)?{call_words}\s+(?:в|у|на\s+)?([^\s]+)$",
        rf"^{disconnect_verbs}\s+(?:в|у|на\s+)?([^\s]+)\s+(?:з|від|із\s+)?{call_words}$",
        rf"^{disconnect_verbs}\s+(?:з|від|із\s+)?{call_words}$"
    ]
    
    for pat in patterns:
        m = re.match(pat, text, re.IGNORECASE)
        if m:
            if m.lastindex and m.lastindex >= 1:
                app_name = m.group(1).strip()
                return app_name if app_name else "discord"
            return "discord"
            
    return None

def try_parse_telegram_chat(user_text):
    text = user_text.lower().strip("?!., ")
    
    # Ключові дієслова для запуску/відкриття/пошуку
    verbs_pat = r"(?:відкрий|запусти|знайди|відкрити|запустити|знайти|пошукай|шукай|open|run|launch|find|search)"
    # Синоніми Телеграму
    tg_pat = r"(?:в\s+)?(?:телеграмі|телеграм|тг|telegram|tg)"
    # Синоніми для чату/контакту
    chat_pat = r"(?:чат\s+з|чат\s+для|чат|контакт|діалог|переписку|роботу з|розмову з)"
    
    # Виключаємо інші відомі месенджери та програми, щоб не перехоплювати їхні запити
    exclude_keywords = [
        "діскорд", "дискорд", "discord", "вайбер", "viber", "скайп", "skype", 
        "whatsapp", "вотсап", "вацап", "месенджер", "messenger", "facebook", 
        "фейсбук", "інстаграм", "instagram", "інста", "хром", "chrome", "brave", "браузер",
        "калькулятор", "блокнот"
    ]
    if any(ew in text for ew in exclude_keywords):
        return None
        
    patterns = [
        # відкрий чат в телеграмі [ім'я]
        rf"^{verbs_pat}\s+{chat_pat}\s+(?:в\s+)?{tg_pat}\s+(.+)$",
        # відкрий в телеграмі чат [ім'я]
        rf"^{verbs_pat}\s+(?:в\s+)?{tg_pat}\s+{chat_pat}\s+(.+)$",
        # відкрий в телеграмі [ім'я] (без слова "чат")
        rf"^{verbs_pat}\s+(?:в\s+)?{tg_pat}\s+(.+)$",
        # відкрий чат [ім'я] (по дефолту вважаємо, що це Telegram, якщо немає виключень)
        rf"^{verbs_pat}\s+{chat_pat}\s+(.+)$",
    ]
    
    for pat in patterns:
        m = re.match(pat, text, re.IGNORECASE)
        if m:
            contact = m.group(1).strip()
            # Додаткова перевірка: якщо після вилучення залишилися службові слова або ім'я порожнє
            if contact and contact not in ["десктоп", "desktop", "апп", "app", "додаток", "програму"]:
                return contact
                
    return None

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
            
        # Якщо вказано дієслово зміни, але без явного пристрою, виконуємо ротацію відповідно до типу
        if is_input:
            return "audio_control", {"action": "audio_control", "sub_action": "set_device", "device_keyword": "мікрофон на інший"}
        else:
            return "audio_control", {"action": "audio_control", "sub_action": "set_device", "device_keyword": "динамік на інший"}

    # 2. Встановлення гучності (set_volume)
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
    
    # Вимкнення звуку (mute)
    if any(v in text for v in mute_verbs) and ("гучність" in text or "звук" in text or "гучності" in text or "звуку" in text):
        return "audio_control", {"sub_action": "set_volume", "device_keyword": device_keyword, "level": 0}
        
    # Увімкнення звуку (unmute)
    if any(v in text for v in unmute_verbs) and ("гучність" in text or "звук" in text or "гучності" in text or "звуку" in text):
        return "audio_control", {"sub_action": "set_volume", "device_keyword": device_keyword, "level": 50}
        
    # Встановлення рівня гучності
    m = re.search(r"(\d+)\s*%?", text)
    if m:
        level = int(m.group(1))
        if 0 <= level <= 100:
            volume_keywords = ["гучність", "звук", "гучності", "volume", "sound", "level", "рівень"]
            if any(k in text for k in volume_keywords) or matched_channel:
                return "audio_control", {"sub_action": "set_volume", "device_keyword": device_keyword, "level": level}
                
    return None

def try_parse_media_control(user_text):
    text = user_text.lower().strip("?!., ")
    
    # 1. Simple playback controls
    play_phrases = [
        "грай", "продовж", "увімкни музику", "включи музику", "відтвори музику", "play",
        "зніми з паузи", "зніми музику з паузи", "зняти з паузи", "зняти музику з паузи",
        "увімкни", "включи", "продовж відтворення", "грати", "зняти музику з паузи"
    ]
    spotify_play_phrases = [
        "увімкни спотіфай", "увімкни spotify", "увімкни музику в спотіфай", "увімкни музику в spotify",
        "запусти спотіфай", "запусти spotify"
    ]
    pause_phrases = ["пауза", "зупини музику", "постав на паузу", "стоп музика", "pause"]
    stop_phrases = ["зупини відтворення", "stop music", "вимкни музику", "виключи музику"]
    next_phrases = ["наступна", "наступний трек", "наступна пісня", "наступний", "next track", "next song", "next"]
    prev_phrases = ["попередня", "попередній трек", "попередня пісня", "попередній", "prev track", "prev song", "prev"]
    
    if text in play_phrases:
        return "media_control", {"sub_action": "play"}
    if text in spotify_play_phrases:
        return "media_control", {"sub_action": "play", "target": "spotify"}
    if text in pause_phrases:
        return "media_control", {"sub_action": "pause"}
    if text in stop_phrases:
        return "media_control", {"sub_action": "stop"}
    if text in next_phrases:
        return "media_control", {"sub_action": "next"}
    if text in prev_phrases:
        return "media_control", {"sub_action": "prev"}
        
    # 2. Volume controls
    m_vol = re.match(r"^(?:встанови|зміни|постав|гучність)\s+(?:гучність\s+)?(?:плеєра\s+)?(?:на\s+)?(\d+)(?:\s*%)?$", text)
    if m_vol:
        return "media_control", {"sub_action": "set_volume", "level": int(m_vol.group(1))}
        
    # 3. Downloads / stream
    if "завантаж" in text:
        clean = text
        for word in ["завантаж пісню", "завантаж"]:
            clean = clean.replace(word, "")
        clean = clean.strip()
        if clean:
            return "media_control", {"sub_action": "download", "query": clean, "permanently": True}
            
    if ("увімкни" in text or "включи" in text or "програй" in text) and not text in play_phrases:
        clean = text
        for word in ["увімкни пісню", "увімкни", "включи пісню", "включи", "програй пісню", "програй"]:
            clean = clean.replace(word, "")
        clean = clean.strip()
        # Exclude app names / media platforms to prevent downloading apps
        avoid_words = ["світло", "комп'ютер", "комп", "екрани", "екран", "камеру", "спотіфай", "spotify", "дискорд", "discord", "телеграм", "telegram", "браузер", "browser", "chrome", "хром"]
        if clean and not any(w in clean for w in avoid_words):
            return "media_control", {"sub_action": "download", "query": clean, "permanently": False}
            
    return None

def try_parse_docker_control(user_text):
    text = user_text.lower().strip("?!., ")
    
    # 1. List containers
    list_phrases = ["список контейнерів", "покажи контейнери", "докер контейнери", "список докерів", "docker ps", "docker containers"]
    if text in list_phrases:
        return "docker_control", {"sub_action": "list"}
        
    # 2. Control single container
    m_start = re.match(r"^(?:запусти|старт|увімкни|включи)\s+(?:контейнер\s+)?(?:докер\s+)?([^\s]+)$", text)
    if m_start:
        c_name = m_start.group(1)
        if c_name not in ["музику", "відтворення", "себе", "команду", "калькулятор", "блокнот", "провідник"]:
            return "docker_control", {"sub_action": "start", "container_name": c_name}
            
    m_stop = re.match(r"^(?:зупини|стоп|вимкни|виключи)\s+(?:контейнер\s+)?(?:докер\s+)?([^\s]+)$", text)
    if m_stop:
        c_name = m_stop.group(1)
        if c_name not in ["музику", "відтворення", "себе", "команду", "калькулятор", "блокнот", "провідник"]:
            return "docker_control", {"sub_action": "stop", "container_name": c_name}
            
    m_logs = re.match(r"^(?:покажи\s+)?логи\s+(?:контейнера\s+)?(?:докер\s+)?([^\s]+)$", text)
    if m_logs:
        return "docker_control", {"sub_action": "logs", "container_name": m_logs.group(1), "lines": 40}
        
    m_status = re.match(r"^(?:статус|перевір|здоров'я|інфо)\s+(?:контейнера\s+)?(?:докер\s+)?([^\s]+)$", text)
    if m_status:
        return "docker_control", {"sub_action": "status", "container_name": m_status.group(1)}
        
    return None

def process_command(user_text):
    config = load_config()
    
    # Fast local intent recognition using our trained hybrid model
    try:
        weights_path = os.path.join(os.path.dirname(__file__), "model_weights.json")
        if not os.path.exists(weights_path):
            weights_path = "model_weights.json"
            
        templates_path = os.path.join(os.path.dirname(__file__), "templates_db.json")
        if not os.path.exists(templates_path):
            templates_path = "templates_db.json"

        if os.path.exists(weights_path) and os.path.exists(templates_path):
            with open(weights_path, "r", encoding="utf-8") as f:
                weights = json.load(f)
            with open(templates_path, "r", encoding="utf-8") as f:
                templates_db = json.load(f)
            
            # Map configuration engine to active tone
            engine = config.get("ai_engine", "gemini").lower()
            if "grok" in engine:
                tone_idx = 2
                tone_name = "grok"
            elif "gpt" in engine or "openai" in engine:
                tone_idx = 1
                tone_name = "gpt"
            else:
                tone_idx = 0
                tone_name = "gemini"
            
            def local_djb2(s):
                h = 5381
                for char in s:
                    h = ((h << 5) + h) + ord(char)
                return h & 0xFFFFFFFF

            def local_vec(text, size=128):
                t = text.lower()
                t = re.sub(r'[^a-zа-яіїєґ0-9\s]', '', t)
                words = t.split()
                vec = [0.0] * size
                if not words: return vec
                for w in words:
                    idx = local_djb2(w) % size
                    vec[idx] += 1.0
                norm = sum(x**2 for x in vec) ** 0.5
                if norm > 0: vec = [x / norm for x in vec]
                return vec

            def local_forward(input_vec, w_matrix, b_vec, relu=True):
                out = []
                for i in range(len(b_vec)):
                    val = b_vec[i]
                    for j in range(len(input_vec)):
                        val += input_vec[j] * w_matrix[i][j]
                    if relu: val = max(0.0, val)
                    out.append(val)
                return out

            x_vec = local_vec(user_text)
            
            # One-hot tone encoding
            tone_vec = [0.0, 0.0, 0.0]
            tone_vec[tone_idx] = 1.0
            
            # Concat text + tone = 131 inputs
            input_vec = x_vec + tone_vec
            
            h1 = local_forward(input_vec, weights["fc1"]["weight"], weights["fc1"]["bias"], relu=True)
            h2 = local_forward(h1, weights["fc2"]["weight"], weights["fc2"]["bias"], relu=True)
            
            cmd_logits = local_forward(h2, weights["command_head"]["weight"], weights["command_head"]["bias"], relu=False)
            temp_logits = local_forward(h2, weights["template_head"]["weight"], weights["template_head"]["bias"], relu=False)
            
            pred_cmd = cmd_logits.index(max(cmd_logits))
            pred_temp = temp_logits.index(max(temp_logits))
            
            if pred_cmd > 0:
                print(f"[-] Локальний ШІ передбачив команду: {pred_cmd} (Стиль: {tone_name})")
                
                # Fetch multi-style response
                resp_text = templates_db.get(str(pred_temp), {}).get(tone_name, "Виконую.")
                
                # Dynamic timestamp inject
                if "{time}" in resp_text or pred_cmd == 5:
                    from datetime import datetime
                    resp_text = resp_text.replace("{time}", datetime.now().strftime("%H:%M"))
                
                if pred_cmd == 1:
                    return "media_control", {"action": "media_control", "sub_action": "play", "custom_reply": resp_text}
                elif pred_cmd == 2:
                    return "media_control", {"action": "media_control", "sub_action": "pause", "custom_reply": resp_text}
                elif pred_cmd == 3:
                    return "powershell", {"code": "Start-Process chrome", "custom_reply": resp_text}
                elif pred_cmd == 4:
                    return "powershell", {"code": "Stop-Process -Name chrome -Force", "custom_reply": resp_text}
                elif pred_cmd == 5:
                    return "text", resp_text
                elif pred_cmd == 6:
                    return "audio_control", {"action": "audio_control", "sub_action": "mute", "custom_reply": resp_text}
                elif pred_cmd == 7:
                    return "audio_control", {"action": "audio_control", "sub_action": "unmute", "custom_reply": resp_text}
                elif pred_cmd == 8:
                    return "text", resp_text
                elif pred_cmd == 9:
                    return "docker_control", {"action": "docker_control", "sub_action": "list", "custom_reply": resp_text}
    except Exception as e:
        print(f"Помилка локального ШІ-інференсу: {e}")
        
    # Спроба детерміністично розпізнати аудіо-команди (гучність системна/Sonar)
    audio_res = try_parse_audio_control(user_text)
    if audio_res:
        return audio_res[0], audio_res[1]
        
    # Спроба детерміністично розпізнати медіа-команди
    media_res = try_parse_media_control(user_text)
    if media_res:
        return media_res[0], media_res[1]
        
    # Спроба детерміністично розпізнати докер-команди
    docker_res = try_parse_docker_control(user_text)
    if docker_res:
        return docker_res[0], docker_res[1]
    
    # Check if the command contains launch verbs or is exactly a shortcut name
    verbs = ["запусти", "відкрий", "увімкни", "запустити", "відкрити", "open", "run", "launch", "start", "включи", "увімкнути", "включити"]
    contains_launch_verb = any(v in user_text.lower() for v in verbs)
    
    # Clean the query to extract the app name candidate
    app_name_query = user_text.lower()
    for v in verbs:
        if v in app_name_query:
            app_name_query = app_name_query.replace(v, "").strip()
            
    for prefix in ["програму", "додаток", "гру", "app", "game"]:
        if app_name_query.startswith(prefix + " "):
            app_name_query = app_name_query[len(prefix):].strip()
            break
            
    app_name_query = app_name_query.strip("?!., ")
    
    # Check if the text matches exactly any of the custom or system shortcuts or CS2
    custom_shortcuts = load_shortcuts()
    system_shortcuts = get_windows_shortcuts()
    
    is_exact_shortcut = False
    for key in list(custom_shortcuts.keys()) + list(system_shortcuts.keys()) + ["cs2", "кс2", "кс 2", "counter-strike 2"]:
        if user_text.lower().strip("?!., ") == key.lower():
            is_exact_shortcut = True
            app_name_query = key
            break
            
    if (contains_launch_verb or is_exact_shortcut) and app_name_query:
        resolved_path, friendly_name = resolve_app_path(app_name_query)
        if resolved_path:
            try:
                os.startfile(resolved_path)
                return "text", f"Відкриваю {friendly_name}"
            except Exception as e:
                print(f"Помилка запуску {resolved_path}: {e}")

    # Спроба розпізнати команду закриття/вимкнення додатка або процесу
    app_to_close = try_parse_close_app(user_text)
    if app_to_close:
        print(f"[-] Виявлено запит на закриття додатка: '{app_to_close}'")
        query_variants = get_name_variants(app_to_close)
        
        process_names = set()
        for q in query_variants:
            norm_q = normalize_name(q)
            for k, p_name in CLOSE_APP_PROCESS_MAPPING.items():
                if normalize_name(k) == norm_q:
                    process_names.add(p_name)
                    
        if not process_names:
            for q in query_variants:
                proc_candidate = normalize_name(q).replace(" ", "")
                if proc_candidate:
                    process_names.add(proc_candidate)
                    
        if process_names:
            ps_code = f"Get-Process | Where-Object {{ $_.ProcessName -match '({'|'.join(process_names)})' }} | Stop-Process -Force"
            return "powershell", ps_code

    # Спроба розпізнати команду відключення від дзвінка
    call_app_name = try_parse_disconnect_call(user_text)
    if call_app_name:
        print(f"[-] Виявлено запит на відключення від дзвінка в: '{call_app_name}'")
        if any(x in call_app_name.lower() for x in ["діскорд", "дискорд", "discord"]):
            python_code = (
                "import pyautogui\n"
                "import time\n"
                "discord_window = None\n"
                "for window in pyautogui.getAllWindows():\n"
                "    if 'discord' in window.title.lower():\n"
                "        discord_window = window\n"
                "        break\n\n"
                "if discord_window:\n"
                "    try:\n"
                "        discord_window.restore()\n"
                "        discord_window.activate()\n"
                "        time.sleep(0.5)\n"
                "        click_x = discord_window.left + 285\n"
                "        click_y = discord_window.top + discord_window.height - 75\n"
                "        orig_x, orig_y = pyautogui.position()\n"
                "        pyautogui.click(click_x, click_y)\n"
                "        pyautogui.moveTo(orig_x, orig_y)\n"
                "        print('Надіслано клік для відключення від дзвінка.')\n"
                "    except Exception as e:\n"
                "        print(f'Помилка керування вікном Discord: {e}')\n"
                "else:\n"
                "    print('Вікно Discord не знайдено.')"
            )
            return "python_exec", python_code
        else:
            # Для інших месенджерів/додатків (Telegram, Viber, Skype), закінчуємо дзвінок закриттям самого додатка
            query_variants = get_name_variants(call_app_name)
            process_names = set()
            for q in query_variants:
                norm_q = normalize_name(q)
                for k, p_name in CLOSE_APP_PROCESS_MAPPING.items():
                    if normalize_name(k) == norm_q:
                        process_names.add(p_name)
            if not process_names:
                for q in query_variants:
                    proc_candidate = normalize_name(q).replace(" ", "")
                    if proc_candidate:
                        process_names.add(proc_candidate)
            if process_names:
                ps_code = f"Get-Process | Where-Object {{ $_.ProcessName -match '({'|'.join(process_names)})' }} | Stop-Process -Force"
                return "powershell", ps_code

    # Спроба розпізнати команду відкриття конкретного чату в Telegram
    contact_name = try_parse_telegram_chat(user_text)
    if contact_name:
        print(f"[-] Виявлено запит на відкриття чату Telegram для: '{contact_name}'")
        python_code = (
            "import os\n"
            "import time\n"
            "import pyautogui\n"
            "import keyboard\n\n"
            "os.startfile('tg://')\n"
            "time.sleep(1.0)\n"
            "pyautogui.hotkey('ctrl', 'f')\n"
            "time.sleep(0.3)\n"
            "keyboard.write(" + repr(contact_name) + ")\n"
            "time.sleep(0.8)\n"
            "pyautogui.press('enter')"
        )
        return "python_exec", python_code

    # Перевірка збережених команд
    try:
        mem_cmds = load_memorized_commands()
        best_match = None
        highest_score = 0
        
        for cmd in mem_cmds:
            kw_list = cmd.get("keywords", [])
            if not kw_list: continue
            
            # Рахуємо скільки ключових слів є в тексті користувача
            match_count = sum(1 for kw in kw_list if kw.lower() in user_text.lower())
            score = match_count / len(kw_list)
            
            # Якщо текст повністю співпадає
            if user_text.lower() == cmd.get("original_text", "").lower():
                score = 1.0
                
            if score >= 0.7 and score > highest_score: # Збіг мінімум 70%
                highest_score = score
                best_match = cmd
                
        if best_match:
            print(f"[-] Виконую збережену команду (Збіг: {highest_score*100:.0f}%)")
            return best_match["action_type"], best_match["payload"]
    except Exception as e:
        print(f"Помилка перевірки пам'яті: {e}")

    engine = config.get("ai_engine", "gemini")
    vision_setting = config.get("vision_enabled", False)
    
    force_vision = "[force_vision]" in user_text
    if force_vision:
        user_text = user_text.replace("[force_vision]", "").strip()
        
    # Авторозуміння потреби в зорі:
    # Навіть якщо зір увімкнений в налаштуваннях, ми використовуємо його лише тоді, коли це випливає з контексту.
    vision_keywords = ["екран", "бачиш", "подивись", "що тут", "прочитай", "скрін", "зображен", "вікно", "написано", "знайди", "колір"]
    vision = (vision_setting and any(kw in user_text.lower() for kw in vision_keywords)) or force_vision
    
    try:
        text_response = ""
        global chat_history
        
        # Додаємо запит користувача в історію
        chat_history.append({"role": "user", "content": user_text})
        if len(chat_history) > 10: chat_history.pop(0)

        
        if engine == "gemini":
            init_gemini()
            if not gemini_model: return "text", "API ключ Gemini відсутній в .env"
            
            contents = []
            for msg in chat_history:
                role = "user" if msg["role"] == "user" else "model"
                contents.append({"role": role, "parts": [msg["content"]]})
                
            # Перевіримо ключові слова для пам'яті екрану (Time Machine)
            memory_keywords = ["хвилин тому", "минули", "що я робив", "що було на екрані", "згадай що", "яка програма була", "секунд тому", "минулого"]
            use_screen_memory = vision_setting and any(kw in user_text.lower() for kw in memory_keywords)
            
            if use_screen_memory:
                from screen_memory import screen_memory_instance
                memory_parts = screen_memory_instance.get_as_multimodal_parts(minutes_ago=3)
                if memory_parts:
                    print(f"[Пам'ять екрана] Додаю {len(memory_parts)//2} кадрів контексту з минулого екрану.")
                    contents[-1]["parts"] = memory_parts + contents[-1]["parts"]
            elif vision:
                from screen_annotator import get_annotated_screenshot
                annotated_path = get_annotated_screenshot()
                if annotated_path and os.path.exists(annotated_path):
                    screenshot = Image.open(annotated_path)
                else:
                    screenshot = pyautogui.screenshot()
                    screenshot.thumbnail((1920, 1080))
                contents[-1]["parts"].insert(0, screenshot)
                
            response = gemini_model.generate_content(contents)
            text_response = response.text.strip()
            
        elif engine == "grok":
            client = get_xai_client()
            if not client: return "text", "API ключ Grok (XAI_API_KEY) відсутній в .env"
            messages = [{"role": "system", "content": system_instruction}]
            for msg in chat_history[:-1]:
                messages.append(msg)
                
            if vision:
                b64 = get_screenshot_base64("grok")
                messages.append({
                    "role": "user",
                    "content": [{"type": "text", "text": user_text}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "high"}}]
                })
            else:
                 messages.append(chat_history[-1])
            response = client.chat.completions.create(model="grok-2-vision-1212" if vision else "grok-2-1212", messages=messages, temperature=0.2)
            if not getattr(response, "choices", None):
                return "text", f"Сервер xAI повернув пусту або нестандартну відповідь: {response}"
            
            content = response.choices[0].message.content
            if content is None:
                return "text", "Grok не повернув тексту."
            text_response = content.strip()

        elif engine == "groq":
            client = get_groq_client()
            if not client: return "text", "API ключ Groq (GROQ_API_KEY) відсутній в .env"
            # Всі vision моделі на Groq тимчасово вимкнені, тому використовуємо лише текст
            model = "llama-3.3-70b-versatile"
            messages = [{"role": "system", "content": system_instruction}]
            for msg in chat_history:
                messages.append(msg)
            
            try:
                response = client.chat.completions.create(model=model, messages=messages, temperature=0.2)
                text_response = response.choices[0].message.content.strip()
            except Exception as e:
                return "text", f"Помилка Groq: {str(e)}"

        elif engine.startswith("ollama"):
            client = get_ollama_client()
            if not client: return "text", "Не вдалося отримати клієнт Ollama."
            if vision:
                model = "llama3.2-vision:latest"
            else:
                if engine == "ollama-fast":
                    model = "llama3.2:1b"
                elif engine == "ollama-medium":
                    model = "llama3.2"
                else:
                    model = "llama3:latest"
                
            messages = [{"role": "system", "content": system_instruction}]
            for msg in chat_history[:-1]:
                messages.append(msg)
                
            if vision:
                b64 = get_screenshot_base64("ollama")
                messages.append({
                    "role": "user",
                    "content": [{"type": "text", "text": user_text}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}]
                })
            else:
                 messages.append(chat_history[-1])
            try:
                response = client.chat.completions.create(model=model, messages=messages, temperature=0.2)
                text_response = response.choices[0].message.content.strip()
            except Exception as ce:
                return "text", "Помилка Ollama. Переконайтеся, що Ollama запущена і модель завантажена."
                
        else:
             return "text", f"Невідомий рушій ШІ: {engine}"

        chat_history.append({"role": "assistant", "content": text_response})
        if len(chat_history) > 10: chat_history.pop(0)

        return parse_ai_response(text_response)
        
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "ResourceExhausted" in error_msg:
            print("\n[-] Перевищено безкоштовний ліміт запитів до ШІ (Помилка 429).")
            print("Підказка: Додайте часті команди (наприклад, 'діскорд') у вкладку 'Власні команди', щоб система не зверталась до ШІ щоразу.")
            return "text", "Перевищено ліміт запитів. Зачекайте трохи або використовуйте власні команди."
            
        import traceback
        traceback.print_exc()
        return "text", f"Помилка ШІ: {error_msg}"

def parse_ai_response(text):
    text = text.strip()
    if text.startswith("```powershell") or text.startswith("```ps1"):
        code = "\n".join(text.split("\n")[1:-1]).strip()
        return "powershell", code
    elif text.startswith("```python"):
        code = "\n".join(text.split("\n")[1:-1]).strip()
        if "def " in code and "pyautogui" not in code:
            return "python_skill", code
        return "python_exec", code
    elif text.startswith("```json"):
        code = "\n".join(text.split("\n")[1:-1]).strip()
        try:
            data = json.loads(code)
            if "new_names" in data:
                return "change_name", data["new_names"]
            if data.get("action") == "timer":
                return "timer", data
            if data.get("action") == "search_web":
                return "search_web", data.get("query", "")
            if data.get("action") == "search_rag":
                return "search_rag", data.get("query", "")
            if data.get("action") == "audio_control":
                return "audio_control", data
            if data.get("action") == "media_control":
                return "media_control", data
            if data.get("action") == "docker_control":
                return "docker_control", data
        except: pass
        return "text", "Неправильний JSON"
    
    clean = text.replace("```", "").strip()
    return "text", clean

def execute_powershell(code):
    try:
        # Script Guard Check
        from security_sandbox import analyze_powershell, ask_user_approval
        is_safe, matched = analyze_powershell(code)
        if not is_safe:
            print(f"[Script Guard] Виявлено небезпечну команду PowerShell: '{matched}'")
            approved = ask_user_approval(code, matched)
            if not approved:
                print("[Script Guard] Виконання PowerShell скасовано користувачем.")
                return False
                
        # Check if the code is just starting an app like: Start-Process "steam" or Start-Process steam
        # Match pattern: Start-Process ["']?([^"'\s]+)["']?
        match = re.match(r'^\s*Start-Process\s+["\']?([^"\'\s]+)["\']?\s*$', code, re.IGNORECASE)
        if match:
            app_name = match.group(1)
            # If it's a direct executable that exists in PATH or is an absolute path, run it
            if os.path.exists(app_name) or app_name.lower() in ["calc", "calc.exe", "notepad", "notepad.exe", "explorer", "explorer.exe"]:
                # Let powershell run it normally
                pass
            else:
                # Try to resolve it via our shortcut finder
                resolved_path, friendly_name = resolve_app_path(app_name)
                if resolved_path:
                    os.startfile(resolved_path)
                    return True
        
        proc = subprocess.Popen(["powershell", "-c", code], shell=True)
        active_processes.append(proc)
        return True
    except Exception as e:
        print(f"Error executing PowerShell: {e}")
        return False

def execute_python(code):
    try:
        from security_sandbox import analyze_python, run_in_docker, ask_user_approval
        config = load_config()
        sandbox_enabled = config.get("sandbox_enabled", True)
        
        # Static check
        is_safe, matched = analyze_python(code)
        
        # Determine if GUI/keyboard hooks or local players are used
        uses_gui = "pyautogui" in code or "keyboard" in code or "active_processes" in code or "media_player" in code
        
        if uses_gui:
            if not is_safe:
                print(f"[Script Guard] Виявлено небезпечну команду Python (GUI-залежну): '{matched}'")
                approved = ask_user_approval(code, matched)
                if not approved:
                    print("[Script Guard] Виконання Python скасовано користувачем.")
                    return False
        else:
            # Run in sandbox if enabled or unsafe
            if sandbox_enabled or not is_safe:
                print("[Script Guard] Виконую Python-скрипт в ізольованій пісочниці Docker...")
                success, logs = run_in_docker(code)
                if not success and "Docker Daemon не запущений" in logs:
                    if is_safe:
                        print("[Script Guard] Docker Daemon не запущений, але код безпечний. Перемикаюсь на локальне виконання...")
                    else:
                        print(f"[Script Guard] Docker Daemon не запущений, а код містить небезпечні виклики '{matched}'. Блокую виконання.")
                        return False
                else:
                    print(f"[Sandbox Logs]:\n{logs}")
                    return success
                
        # Prepend monkeypatch for pyautogui to use keyboard.write for Cyrillic support
        monkeypatch = (
            "import pyautogui\n"
            "import keyboard\n"
            "pyautogui.write = lambda text, interval=0.0: keyboard.write(text)\n"
            "pyautogui.typewrite = lambda text, interval=0.0: keyboard.write(text)\n\n"
        )
        full_code = monkeypatch + code
        
        with open("temp_exec.py", "w", encoding="utf-8") as f:
            f.write(full_code)
        proc = subprocess.Popen(["python", "temp_exec.py"])
        active_processes.append(proc)
        return True
    except Exception as e:
        print(f"Error executing python: {e}")
        return False

def add_dynamic_skill(code):
    try:
        with open("dynamic_skills.py", "a", encoding="utf-8") as f:
            f.write("\n\n" + code + "\n")
        return True
    except: return False

def memorize_command(original_text, action_type, payload):
    config = load_config()
    engine = config.get("ai_engine", "gemini")
    
    prompt = f'Виділи 2-5 ключових слів (або синонімів) з цієї команди: "{original_text}". Поверни ТІЛЬКИ валідний JSON масив рядків. Нічого більше. Наприклад: ["відкрий", "калькулятор", "calc"]'
    
    keywords = []
    try:
        text_response = ""
        if engine == "gemini":
            init_gemini()
            if gemini_model:
                response = gemini_model.generate_content([prompt])
                text_response = response.text.strip()
        elif engine == "grok":
            client = get_xai_client()
            if client:
                messages = [{"role": "system", "content": "Ти помічник, який повертає тільки JSON."}, {"role": "user", "content": prompt}]
                response = client.chat.completions.create(model="grok-2-1212", messages=messages, temperature=0.1)
                text_response = response.choices[0].message.content.strip()
        elif engine == "groq":
            client = get_groq_client()
            if client:
                messages = [{"role": "system", "content": "Ти помічник, який повертає тільки JSON."}, {"role": "user", "content": prompt}]
                response = client.chat.completions.create(model="llama-3.3-70b-versatile", messages=messages, temperature=0.1)
                text_response = response.choices[0].message.content.strip()
        elif engine.startswith("ollama"):
            client = get_ollama_client()
            if client:
                messages = [{"role": "system", "content": "Ти помічник, який повертає тільки JSON."}, {"role": "user", "content": prompt}]
                response = client.chat.completions.create(model="llama3:latest", messages=messages, temperature=0.1)
                text_response = response.choices[0].message.content.strip()
            
        if text_response:
            text_response = text_response.replace("```json", "").replace("```", "").strip()
            import json
            keywords_parsed = json.loads(text_response)
            if isinstance(keywords_parsed, list):
                keywords = [k.lower() for k in keywords_parsed]
    except Exception as e:
        print(f"Помилка генерації ключових слів: {e}")
        
    if not keywords:
        # Якщо ШІ не впорався, просто беремо слова довші за 3 символи
        keywords = [w.lower() for w in original_text.split() if len(w) > 3]
        if not keywords:
             keywords = original_text.split()
             
    return add_memorized_command(original_text, keywords, action_type, payload)
