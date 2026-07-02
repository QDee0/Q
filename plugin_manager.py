import os
import sys
import inspect
import importlib
import threading
import time
import json
import subprocess
import ai_agent

PLUGINS_DIR = os.path.dirname(os.path.abspath(__file__))
PLUGINS_FOLDER = os.path.join(PLUGINS_DIR, "plugins")

# Ensure plugins folder exists
if not os.path.exists(PLUGINS_FOLDER):
    os.makedirs(PLUGINS_FOLDER)

# Watcher thread state
_watcher_thread = None
_watcher_running = False
_file_timestamps = {}

# Built-in recommended plugins repository (Windhawk style)
RECOMMENDED_PLUGINS = {
    "screen_brightness": {
        "manifest": {
            "id": "screen_brightness",
            "name": "Яскравість екрана ☀️",
            "description": "Дозволяє К'ю регулювати яскравість монітора хост-комп'ютера за допомогою WMI команд.",
            "version": "1.0.0",
            "enabled": False,
            "compatibility": "compatible",
            "author": "Antigravity",
            "changelog": "1.0.0: Перший реліз. Додано регулювання яскравості від 0 до 100%."
        },
        "code": """import subprocess

def set_brightness(level_percent):
    \"\"\"Встановлює яскравість екрана монітора (0-100).
    Приклад: set_brightness(75)
    \"\"\"
    try:
        level = max(0, min(100, int(level_percent)))
        # Execute PowerShell WMI query
        cmd = f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})"
        subprocess.Popen(["powershell", "-Command", cmd], shell=True)
        return f"Яскравість екрана встановлено на {level}%."
    except Exception as e:
        return f"Не вдалося змінити яскравість: {e}"
"""
    },
    "weather_client": {
        "manifest": {
            "id": "weather_client",
            "name": "Прогноз погоди 🌤️",
            "description": "Отримання поточного стану погоди та прогнозу для будь-якого міста світу через безкоштовне open-meteo API.",
            "version": "1.0.0",
            "enabled": False,
            "compatibility": "compatible",
            "author": "Antigravity",
            "changelog": "1.0.0: Інтегровано геокодування міст та безкоштовний погодний провайдер Open-Meteo."
        },
        "code": """import urllib.request
import urllib.parse
import json

def get_weather(city_name):
    \"\"\"Отримує поточну погоду для вказаного міста.
    Приклад: get_weather('Київ')
    \"\"\"
    try:
        # 1. Geocoding
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(city_name)}&count=1&language=uk"
        with urllib.request.urlopen(geo_url, timeout=5) as response:
            geo_data = json.loads(response.read().decode('utf-8'))
            
        if not geo_data.get('results'):
            return f"Місто '{city_name}' не знайдено."
            
        loc = geo_data['results'][0]
        lat, lon = loc['latitude'], loc['longitude']
        resolved_name = loc.get('name', city_name)
        country = loc.get('country', '')
        
        # 2. Fetch weather
        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        with urllib.request.urlopen(weather_url, timeout=5) as response:
            w_data = json.loads(response.read().decode('utf-8'))
            
        cur = w_data.get('current_weather')
        if not cur:
            return "Не вдалося отримати дані про погоду."
            
        temp = cur.get('temperature')
        wind = cur.get('windspeed')
        
        return f"Зараз у місті {resolved_name} ({country}): {temp}°C, швидкість вітру {wind} км/год."
    except Exception as e:
        return f"Помилка отримання погоди: {e}"
"""
    },
    "currency_converter": {
        "manifest": {
            "id": "currency_converter",
            "name": "Конвертер валют 💱",
            "description": "Миттєва конвертація між популярними валютами (USD, EUR, UAH) за поточним ринковим курсом.",
            "version": "1.0.0",
            "enabled": False,
            "compatibility": "compatible",
            "author": "Antigravity",
            "changelog": "1.0.0: Реалізовано завантаження курсів валют відносно гривні (UAH) або долара (USD)."
        },
        "code": """import urllib.request
import json

def convert_currency(amount, from_val, to_val):
    \"\"\"Конвертує грошову суму з однієї валюти в іншу.
    Приклад: convert_currency(100, 'USD', 'UAH')
    \"\"\"
    try:
        amount = float(amount)
        from_val = from_val.strip().upper()
        to_val = to_val.strip().upper()
        
        # Free public API (no key required)
        url = f"https://open.er-api.com/v6/latest/{from_val}"
        with urllib.request.urlopen(url, timeout=5) as response:
            rates_data = json.loads(response.read().decode('utf-8'))
            
        if rates_data.get('result') != 'success':
            return "Не вдалося завантажити курси валют."
            
        rates = rates_data.get('rates', {})
        if to_val not in rates:
            return f"Валюта {to_val} не підтримується."
            
        rate = rates[to_val]
        converted = amount * rate
        return f"{amount} {from_val} = {converted:.2f} {to_val} (курс: {rate:.4f})"
    except Exception as e:
        return f"Помилка конвертації: {e}"
"""
    },
    "home_assistant_control": {
        "manifest": {
            "id": "home_assistant_control",
            "name": "Home Assistant 🏡",
            "description": "Інтеграція з Home Assistant для керування освітленням, розетками та кліматом розумного будинку.",
            "version": "1.0.0",
            "enabled": False,
            "compatibility": "compatible",
            "author": "Antigravity",
            "changelog": "1.0.0: Перша версія. Додано базові запити до Home Assistant API."
        },
        "code": """import urllib.request
import json

def control_smart_home(entity_id, state):
    \"\"\"Керує пристроями в Home Assistant.
    Приклад: control_smart_home('light.living_room', 'on')
    \"\"\"
    try:
        ha_url = "http://homeassistant.local:8123/api/states/" + entity_id
        headers = {
            "Authorization": "Bearer YOUR_LONG_LIVED_ACCESS_TOKEN",
            "Content-Type": "application/json"
        }
        data = json.dumps({"state": state}).encode('utf-8')
        req = urllib.request.Request(ha_url, data=data, headers=headers, method='POST')
        with urllib.request.urlopen(req, timeout=5) as response:
            res = json.loads(response.read().decode('utf-8'))
        return f"Статус пристрою {entity_id} змінено на {state}."
    except Exception as e:
        return f"Не вдалося з'єднатися з Home Assistant: {e}. Будь ласка, перевірте токен та URL."
"""
    },
    "face_recognition": {
        "manifest": {
            "id": "face_recognition",
            "name": "Розпізнавання облич 👤",
            "description": "Сканування облич через веб-камеру для авторизації та персоналізованого спілкування з різними користувачами.",
            "version": "0.9.0-alpha",
            "enabled": False,
            "compatibility": "incompatible",
            "incompatibility_reason": "Потребує важких бібліотек комп'ютерного зору (OpenCV з face_recognition, dlib), які займають понад 1 ГБ і часто викликають конфлікти з MediaPipe Hands.",
            "author": "GitHub Community",
            "changelog": "0.9.0: Концепт модуля розпізнавання облич через dlib."
        },
        "code": """# Цей модуль позначений як важко реалізований.
# Встановлення заблоковано через несумісність бібліотек.
def detect_user_face():
    return "Модуль не може бути завантажений."
"""
    },
    "mi_home_control": {
        "manifest": {
            "id": "mi_home_control",
            "name": "Xiaomi Mi Home 📱",
            "description": "Керування побутовою технікою екосистеми Xiaomi (роботи-пилососи, зволожувачі, очищувачі повітря) напряму з К'ю.",
            "version": "0.8.0-beta",
            "enabled": False,
            "compatibility": "incompatible",
            "incompatibility_reason": "Протокол шифрування Xiaomi MiIO вимагає вилучення токенів пристроїв через кастомні додатки Mi Home, що є надто складним процесом.",
            "author": "GitHub Community",
            "changelog": "0.8.0: Концепт інтеграції з python-miio."
        },
        "code": """# Цей модуль позначений як важко реалізований.
# Встановлення заблоковано через складність вилучення токенів.
def control_xiaomi_device():
    return "Модуль не активований."
"""
    },
    "stable_diffusion": {
        "manifest": {
            "id": "stable_diffusion",
            "name": "Stable Diffusion 🎨",
            "description": "Генерація зображень за допомогою локальної нейромережі Stable Diffusion (Automatic1111 WebUI).",
            "version": "0.9.5-beta",
            "enabled": False,
            "compatibility": "incompatible",
            "incompatibility_reason": "Вимагає наявності дискретної відеокарти Nvidia з мінімум 6-8 ГБ VRAM, а також встановленого локального бекенду обсягом моделей від 5 ГБ.",
            "author": "GitHub Community",
            "changelog": "0.9.5: Додано базові запити до локального API Automatic1111."
        },
        "code": """# Цей модуль позначений як важко реалізований.
# Встановлення заблоковано через високі вимоги до VRAM та розміру моделей.
def generate_local_image():
    return "Потрібен локальний сервер Stable Diffusion."
"""
    },
    "mic_equalizer": {
        "manifest": {
            "id": "mic_equalizer",
            "name": "Шумозаглушення мікрофона 🎙️",
            "description": "Нейромережеве інтелектуальне приглушення шумів оточення для вхідного аудіопотоку в реальному часі.",
            "version": "0.5.0-alpha",
            "enabled": False,
            "compatibility": "incompatible",
            "incompatibility_reason": "Потребує встановлення низькорівневих драйверів віртуального аудіокабелю (VAC) та Kernel-level драйверів Windows.",
            "author": "GitHub Community",
            "changelog": "0.5.0: Концепт шумозаглушення на базі RNNoise."
        },
        "code": """# Цей модуль позначений як важко реалізований.
# Встановлення заблоковано через вимоги до драйверів ядра Windows.
def toggle_noise_reduction():
    return "Драйвери ядра не знайдені."
"""
    }
}

def get_plugin_functions():
    """Scans and reloads active manifest-based plugins, returning a list of function descriptions."""
    descriptions = []
    
    # 1. Load dynamic_skills
    try:
        if "dynamic_skills" in sys.modules:
            importlib.reload(sys.modules["dynamic_skills"])
        else:
            importlib.import_module("dynamic_skills")
        
        module = sys.modules["dynamic_skills"]
        funcs = inspect.getmembers(module, inspect.isfunction)
        for name, func in funcs:
            if func.__module__ == "dynamic_skills" and not name.startswith("_"):
                doc = func.__doc__ or "Немає опису."
                sig = str(inspect.signature(func))
                descriptions.append(f"- `dynamic_skills.{name}{sig}`: {doc.strip()}")
    except Exception as e:
        print(f"[Plugins] Помилка завантаження dynamic_skills: {e}")
        
    # 2. Load custom folder-based plugins from plugins/
    if os.path.exists(PLUGINS_FOLDER):
        if PLUGINS_DIR not in sys.path:
            sys.path.insert(0, PLUGINS_DIR)
            
        for folder in os.listdir(PLUGINS_FOLDER):
            folder_path = os.path.join(PLUGINS_FOLDER, folder)
            if os.path.isdir(folder_path):
                manifest_path = os.path.join(folder_path, "manifest.json")
                plugin_file = os.path.join(folder_path, "plugin.py")
                
                if os.path.exists(manifest_path) and os.path.exists(plugin_file):
                    try:
                        with open(manifest_path, "r", encoding="utf-8") as f:
                            manifest = json.load(f)
                            
                        # Load only active plugins
                        if manifest.get("enabled", True):
                            mod_name = folder
                            full_mod_name = f"plugins.{mod_name}.plugin"
                            
                            # Force reload or import
                            if full_mod_name in sys.modules:
                                importlib.reload(sys.modules[full_mod_name])
                            else:
                                importlib.import_module(full_mod_name)
                                
                            module = sys.modules[full_mod_name]
                            funcs = inspect.getmembers(module, inspect.isfunction)
                            for name, func in funcs:
                                if func.__module__ == full_mod_name and not name.startswith("_"):
                                    doc = func.__doc__ or "Немає опису."
                                    sig = str(inspect.signature(func))
                                    descriptions.append(f"- `from plugins.{mod_name}.plugin import {name}; {name}{sig}`: {doc.strip()}")
                    except Exception as e:
                        print(f"[Plugins] Помилка завантаження плагіна {folder}: {e}")
                        
    return descriptions

def reload_and_update():
    """Reloads plugins and updates the AI agent system instruction."""
    funcs_desc = get_plugin_functions()
    if funcs_desc:
        doc_str = "\n\nДодаткові плагіни та функції, які ти можеш використовувати (імпортуй їх та викликай в Python-блоках):\n" + "\n".join(funcs_desc)
    else:
        doc_str = ""
        
    ai_agent.update_system_instruction(doc_str)
    print(f"[Plugins] Системний промпт оновлено. Доступно плагінів/функцій: {len(funcs_desc)}")

_cached_github_plugins = {}
_github_status = "not_checked"
_translations = {}
TRANSLATIONS_FILE = os.path.join(PLUGINS_FOLDER, "translated_descriptions.json")

def load_translations():
    global _translations
    if os.path.exists(TRANSLATIONS_FILE):
        try:
            with open(TRANSLATIONS_FILE, "r", encoding="utf-8") as f:
                _translations = json.load(f)
        except Exception:
            _translations = {}
    else:
        _translations = {}

def save_translations():
    global _translations
    try:
        os.makedirs(os.path.dirname(TRANSLATIONS_FILE), exist_ok=True)
        with open(TRANSLATIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(_translations, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"[Plugins] Помилка збереження перекладів: {e}")

def translate_and_summarize_plugin(plugin_id, original_desc):
    global _translations
    if not original_desc or original_desc == "Опис відсутній.":
        return
    if plugin_id in _translations:
        return
        
    def run_translation():
        try:
            import ai_agent
            import app_config
            config = app_config.load_config()
            engine = config.get("ai_engine", "gemini")
            
            prompt = (
                f"Переклади цей опис плагіна українською мовою та структуруй його строго за шаблоном:\n"
                f"🎯 Суть плагіну: [опис головної мети одним реченням]\n"
                f"🛠️ Що робить: [опис основних функцій одним реченням]\n"
                f"⚡ Вплив на К'ю: [яку можливість це додає асистенту]\n\n"
                f"Оригінальний опис: {original_desc}"
            )
            
            text_response = ""
            if engine == "gemini":
                ai_agent.init_gemini()
                if ai_agent.gemini_model:
                    response = ai_agent.gemini_model.generate_content([prompt])
                    text_response = response.text.strip()
            elif engine == "grok":
                client = ai_agent.get_xai_client()
                if client:
                    messages = [{"role": "user", "content": prompt}]
                    response = client.chat.completions.create(model="grok-2-1212", messages=messages, temperature=0.1)
                    text_response = response.choices[0].message.content.strip()
            elif engine == "groq":
                client = ai_agent.get_groq_client()
                if client:
                    messages = [{"role": "user", "content": prompt}]
                    response = client.chat.completions.create(model="llama-3.3-70b-versatile", messages=messages, temperature=0.1)
                    text_response = response.choices[0].message.content.strip()
            elif engine.startswith("ollama"):
                client = ai_agent.get_ollama_client()
                if client:
                    messages = [{"role": "user", "content": prompt}]
                    response = client.chat.completions.create(model="llama3:latest", messages=messages, temperature=0.1)
                    text_response = response.choices[0].message.content.strip()
                    
            if text_response:
                _translations[plugin_id] = text_response
                save_translations()
                print(f"[Plugins] Переклад для плагіна '{plugin_id}' успішно завершено.")
        except Exception as e:
            print(f"[Plugins] Помилка фонового перекладу плагіна '{plugin_id}': {e}")
            
    threading.Thread(target=run_translation, daemon=True).start()

def fetch_github_plugins():
    """Tries to download the latest plugins lists from all monitored GitHub repositories."""
    global _cached_github_plugins, _github_status
    import app_config
    import urllib.request
    import urllib.error
    
    cfg = app_config.load_config()
    monitored_repos = cfg.get("monitored_repos", ["QDee0/q-plugins-repository"])
    
    all_plugins = {}
    success_count = 0
    err_404_count = 0
    total_repos = len(monitored_repos)
    
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    for repo in monitored_repos:
        repo = repo.strip()
        if not repo or '/' not in repo:
            continue
            
        # 1. Try plugins.json first (catalog)
        catalog_url = f"https://raw.githubusercontent.com/{repo}/main/plugins.json"
        try:
            req = urllib.request.Request(catalog_url, headers=headers)
            with urllib.request.urlopen(req, timeout=3.0) as response:
                data = json.loads(response.read().decode('utf-8'))
                if isinstance(data, dict):
                    for pid, pdata in data.items():
                        pdata = pdata.copy()
                        pdata["repo_origin"] = repo
                        all_plugins[pid] = pdata
                    success_count += 1
                    continue
        except urllib.error.HTTPError as e:
            if e.code == 404:
                # 2. Try manifest.json direct plugin index
                manifest_url = f"https://raw.githubusercontent.com/{repo}/main/manifest.json"
                try:
                    req_m = urllib.request.Request(manifest_url, headers=headers)
                    with urllib.request.urlopen(req_m, timeout=3.0) as response_m:
                        manifest_data = json.loads(response_m.read().decode('utf-8'))
                        pid = repo.split('/')[-1]
                        all_plugins[pid] = {
                            "manifest": manifest_data,
                            "code_url": f"https://raw.githubusercontent.com/{repo}/main/plugin.py",
                            "repo_origin": repo,
                            "direct_install": True
                        }
                        success_count += 1
                        continue
                except urllib.error.HTTPError as e2:
                    if e2.code == 404:
                        err_404_count += 1
                    else:
                        print(f"[Plugins] Помилка HTTP при спробі прямого доступу до {repo}: {e2.code}")
                except Exception as e_err:
                    print(f"[Plugins] Помилка прямого парсингу {repo}: {e_err}")
            else:
                print(f"[Plugins] Помилка HTTP при доступі до {repo}: {e.code}")
        except Exception as e:
            print(f"[Plugins] Помилка з'єднання з {repo}: {e}")
            
    if success_count > 0:
        _github_status = "connected"
    elif err_404_count == total_repos and total_repos > 0:
        _github_status = "error_404"
    else:
        _github_status = "error_connection"
        
    _cached_github_plugins = all_plugins
    return all_plugins

def list_plugins_manifests():
    """Returns a list of all local manifests plus recommended ones (from GitHub or fallback)."""
    import app_config
    cfg = app_config.load_config()
    monitored_repos = cfg.get("monitored_repos", ["QDee0/q-plugins-repository"])
    
    load_translations()
    installed = []
    
    # Read installed plugins from disk
    if os.path.exists(PLUGINS_FOLDER):
        for folder in os.listdir(PLUGINS_FOLDER):
            folder_path = os.path.join(PLUGINS_FOLDER, folder)
            if os.path.isdir(folder_path):
                manifest_path = os.path.join(folder_path, "manifest.json")
                plugin_file = os.path.join(folder_path, "plugin.py")
                if os.path.exists(manifest_path):
                    try:
                        with open(manifest_path, "r", encoding="utf-8") as f:
                            manifest = json.load(f)
                            manifest["id"] = folder
                            manifest["installed"] = True
                            
                            if os.path.exists(plugin_file):
                                with open(plugin_file, "r", encoding="utf-8") as pf:
                                    manifest["code"] = pf.read()
                            else:
                                manifest["code"] = ""
                                
                            # Apply translation if cached
                            pid = folder
                            orig_desc = manifest.get("description", "Опис відсутній.")
                            if pid in _translations:
                                manifest["description"] = _translations[pid]
                            else:
                                translate_and_summarize_plugin(pid, orig_desc)
                                manifest["description"] = f"⏳ [Перекладається ШІ...] {orig_desc}"
                                
                            installed.append(manifest)
                    except:
                        pass
                        
    installed_ids = {p["id"] for p in installed}
    
    # Fetch plugins from all monitored GitHub repos
    github_plugins = fetch_github_plugins()
    source_plugins = github_plugins if github_plugins else RECOMMENDED_PLUGINS
    
    recommended = []
    for pid, pdata in source_plugins.items():
        if pid not in installed_ids:
            try:
                manifest = pdata["manifest"].copy()
                manifest["id"] = pid
                manifest["installed"] = False
                manifest["repo_origin"] = pdata.get("repo_origin", monitored_repos[0] if monitored_repos else "")
                
                # Apply translation if cached
                orig_desc = manifest.get("description", "Опис відсутній.")
                if pid in _translations:
                    manifest["description"] = _translations[pid]
                else:
                    translate_and_summarize_plugin(pid, orig_desc)
                    manifest["description"] = f"⏳ [Перекладається ШІ...] {orig_desc}"
                    
                manifest["code"] = pdata.get("code", "")
                recommended.append(manifest)
            except Exception as e:
                print(f"[Plugins] Помилка обробки рекомендованого плагіна {pid}: {e}")
                
    return {
        "status": _github_status,
        "repos": monitored_repos,
        "plugins": installed + recommended
    }

def toggle_plugin_state(plugin_id, enabled):
    """Activates or deactivates an installed plugin."""
    manifest_path = os.path.join(PLUGINS_FOLDER, plugin_id, "manifest.json")
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)
            manifest["enabled"] = bool(enabled)
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest, f, ensure_ascii=False, indent=4)
            reload_and_update()
            return True
        except Exception as e:
            print(f"[Plugins] Error toggling plugin {plugin_id}: {e}")
    return False

def install_recommended_plugin(plugin_id):
    """Deploys a pre-defined recommended plugin code on the disk."""
    import urllib.request
    pdata = None
    if _cached_github_plugins and plugin_id in _cached_github_plugins:
        pdata = _cached_github_plugins[plugin_id]
    elif plugin_id in RECOMMENDED_PLUGINS:
        pdata = RECOMMENDED_PLUGINS[plugin_id]
        
    if not pdata:
        return False
        
    # If code is missing (direct install from GitHub), download it dynamically
    if "code" not in pdata:
        repo_origin = pdata.get("repo_origin")
        code_url = pdata.get("code_url") or f"https://raw.githubusercontent.com/{repo_origin}/main/plugin.py"
        try:
            print(f"[Plugins] Завантаження коду плагіна з: {code_url}")
            req = urllib.request.Request(code_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=4.0) as response:
                pdata = pdata.copy()
                pdata["code"] = response.read().decode('utf-8')
        except Exception as e:
            print(f"[Plugins] Помилка завантаження коду для {plugin_id}: {e}")
            return False
            
    plugin_dir = os.path.join(PLUGINS_FOLDER, plugin_id)
    os.makedirs(plugin_dir, exist_ok=True)
    
    manifest_path = os.path.join(plugin_dir, "manifest.json")
    plugin_file = os.path.join(plugin_dir, "plugin.py")
    
    try:
        manifest = pdata["manifest"].copy()
        manifest["enabled"] = True  # Enable upon installation
        
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=4)
            
        with open(plugin_file, "w", encoding="utf-8") as f:
            f.write(pdata["code"])
            
        reload_and_update()
        print(f"[Plugins] Успішно встановлено плагін: {plugin_id}")
        return True
    except Exception as e:
        print(f"[Plugins] Error installing recommended plugin {plugin_id}: {e}")
        return False

def delete_plugin_folder(plugin_id):
    """Deletes the plugin folder and reloads workspace."""
    plugin_dir = os.path.join(PLUGINS_FOLDER, plugin_id)
    if os.path.exists(plugin_dir) and os.path.isdir(plugin_dir):
        import shutil
        try:
            # Unload from sys.modules to prevent lock issues
            full_mod_name = f"plugins.{plugin_id}.plugin"
            if full_mod_name in sys.modules:
                del sys.modules[full_mod_name]
                
            shutil.rmtree(plugin_dir)
            reload_and_update()
            print(f"[Plugins] Вилучено плагін з диска: {plugin_id}")
            return True
        except Exception as e:
            print(f"[Plugins] Error deleting plugin {plugin_id}: {e}")
    return False

def search_github_plugins(query=""):
    """Searches GitHub repositories for Q Assistant plugins using public search API."""
    import urllib.request
    import json
    
    # We search for repositories containing the topic 'q-assistant-plugin' or keyword in name
    q = "topic:q-assistant-plugin"
    if query:
        q = f"{query}+{q}"
        
    url = f"https://api.github.com/search/repositories?q={q}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/vnd.github.v3+json'
    }
    
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=3.5) as response:
            res = json.loads(response.read().decode('utf-8'))
            items = res.get('items', [])
            results = []
            for item in items:
                results.append({
                    "name": item.get("name"),
                    "full_name": item.get("full_name"),
                    "description": item.get("description") or "Опис відсутній.",
                    "stars": item.get("stargazers_count", 0),
                    "url": item.get("html_url"),
                    "owner": item.get("owner", {}).get("login"),
                    "branch": item.get("default_branch", "main")
                })
            return results
    except Exception as e:
        print(f"[Plugins] Помилка пошуку репозиторіїв: {e}")
        return []

def install_external_github_plugin(repo_full_name, branch="main"):
    """Downloads manifest.json and plugin.py from a specified developer repo and installs them."""
    import urllib.request
    import json
    
    # Check that repo_full_name looks like 'owner/repo'
    parts = repo_full_name.strip().split('/')
    if len(parts) != 2:
        print(f"[Plugins] Некоректне ім'я репозиторію: {repo_full_name}")
        return False
        
    plugin_id = parts[1]  # Use repository name as plugin folder name
    
    manifest_url = f"https://raw.githubusercontent.com/{repo_full_name}/{branch}/manifest.json"
    plugin_url = f"https://raw.githubusercontent.com/{repo_full_name}/{branch}/plugin.py"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    try:
        # 1. Download manifest.json
        print(f"[Plugins] Завантаження маніфесту з: {manifest_url}")
        req_m = urllib.request.Request(manifest_url, headers=headers)
        with urllib.request.urlopen(req_m, timeout=3.5) as response:
            manifest_data = json.loads(response.read().decode('utf-8'))
            
        # 2. Download plugin.py
        print(f"[Plugins] Завантаження коду з: {plugin_url}")
        req_p = urllib.request.Request(plugin_url, headers=headers)
        with urllib.request.urlopen(req_p, timeout=3.5) as response:
            plugin_code = response.read().decode('utf-8')
            
        # 3. Save locally
        plugin_dir = os.path.join(PLUGINS_FOLDER, plugin_id)
        os.makedirs(plugin_dir, exist_ok=True)
        
        # Ensure enabled is true
        manifest_data["enabled"] = True
        
        with open(os.path.join(plugin_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest_data, f, ensure_ascii=False, indent=4)
            
        with open(os.path.join(plugin_dir, "plugin.py"), "w", encoding="utf-8") as f:
            f.write(plugin_code)
            
        reload_and_update()
        print(f"[Plugins] Успішно встановлено сторонній плагін: {repo_full_name}")
        return True
    except Exception as e:
        print(f"[Plugins] Не вдалося встановити сторонній плагін {repo_full_name}: {e}")
        return False

def _watcher_loop():
    global _watcher_running, _file_timestamps
    print("[Plugins] Запуск фонового спостерігача змін у файлах плагінів...")
    
    # Initialize timestamps
    dynamic_skills_path = os.path.join(PLUGINS_DIR, "dynamic_skills.py")
    if os.path.exists(dynamic_skills_path):
        _file_timestamps[dynamic_skills_path] = os.path.getmtime(dynamic_skills_path)
        
    if os.path.exists(PLUGINS_FOLDER):
        for folder in os.listdir(PLUGINS_FOLDER):
            folder_path = os.path.join(PLUGINS_FOLDER, folder)
            if os.path.isdir(folder_path):
                manifest_path = os.path.join(folder_path, "manifest.json")
                plugin_file = os.path.join(folder_path, "plugin.py")
                if os.path.exists(manifest_path):
                    _file_timestamps[manifest_path] = os.path.getmtime(manifest_path)
                if os.path.exists(plugin_file):
                    _file_timestamps[plugin_file] = os.path.getmtime(plugin_file)
                
    while _watcher_running:
        time.sleep(2.0)
        changed = False
        
        # Check dynamic_skills.py
        if os.path.exists(dynamic_skills_path):
            mtime = os.path.getmtime(dynamic_skills_path)
            if _file_timestamps.get(dynamic_skills_path) != mtime:
                _file_timestamps[dynamic_skills_path] = mtime
                changed = True
                print(f"[Plugins] Виявлено зміни у: dynamic_skills.py")
                
        # Check plugins/ folder
        if os.path.exists(PLUGINS_FOLDER):
            current_files = set()
            for folder in os.listdir(PLUGINS_FOLDER):
                folder_path = os.path.join(PLUGINS_FOLDER, folder)
                if os.path.isdir(folder_path):
                    manifest_path = os.path.join(folder_path, "manifest.json")
                    plugin_file = os.path.join(folder_path, "plugin.py")
                    
                    if os.path.exists(manifest_path):
                        current_files.add(manifest_path)
                        mtime = os.path.getmtime(manifest_path)
                        if _file_timestamps.get(manifest_path) != mtime:
                            _file_timestamps[manifest_path] = mtime
                            changed = True
                            print(f"[Plugins] Виявлено зміни у маніфесті: {folder}")
                            
                    if os.path.exists(plugin_file):
                        current_files.add(plugin_file)
                        mtime = os.path.getmtime(plugin_file)
                        if _file_timestamps.get(plugin_file) != mtime:
                            _file_timestamps[plugin_file] = mtime
                            changed = True
                            print(f"[Plugins] Виявлено зміни у плагіні: {folder}")
            
            # Detect deleted files
            deleted_paths = [p for p in _file_timestamps if p.startswith(PLUGINS_FOLDER) and p not in current_files]
            for p in deleted_paths:
                del _file_timestamps[p]
                changed = True
                print(f"[Plugins] Вилучено файл плагіна: {os.path.basename(p)}")
                
        if changed:
            try:
                reload_and_update()
            except Exception as e:
                print(f"[Plugins] Помилка перезавантаження плагінів: {e}")

def start_watcher():
    global _watcher_thread, _watcher_running
    if _watcher_running:
        return
    _watcher_running = True
    # Initial load
    reload_and_update()
    _watcher_thread = threading.Thread(target=_watcher_loop, daemon=True)
    _watcher_thread.start()

def stop_watcher():
    global _watcher_running
    _watcher_running = False

class MCPClient:
    """A basic Model Context Protocol client for standard I/O (stdin/stdout) JSON-RPC 2.0 communication."""
    def __init__(self, command, args=None):
        self.command = command
        self.args = args or []
        self.proc = None
        self.id_counter = 0

    def start(self):
        """Starts the MCP server process."""
        try:
            self.proc = subprocess.Popen(
                [self.command] + self.args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                bufsize=1
            )
            return True
        except Exception as e:
            print(f"[MCP] Failed to start server {self.command}: {e}")
            return False

    def send_request(self, method, params=None):
        """Sends a JSON-RPC 2.0 request and returns the response payload."""
        if not self.proc or self.proc.poll() is not None:
            return None
        self.id_counter += 1
        req = {
            "jsonrpc": "2.0",
            "id": self.id_counter,
            "method": method,
            "params": params or {}
        }
        try:
            self.proc.stdin.write(json.dumps(req) + "\n")
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
            if line:
                return json.loads(line)
        except Exception as e:
            print(f"[MCP] Request error: {e}")
        return None

    def list_tools(self):
        """Queries the MCP server for available tools."""
        res = self.send_request("tools/list")
        if res and "result" in res:
            return res["result"].get("tools", [])
        return []

    def call_tool(self, name, arguments=None):
        """Invokes a specific tool on the MCP server."""
        res = self.send_request("tools/call", {"name": name, "arguments": arguments or {}})
        if res and "result" in res:
            return res["result"].get("content", [])
        return []

    def stop(self):
        """Stops the MCP server process."""
        if self.proc:
            self.proc.terminate()
            self.proc.wait()
