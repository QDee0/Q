import os
import sys
import json
import time
import threading

# Set WebView2 background transparency environment variable BEFORE initializing webview
# os.environ['WEBVIEW2_DEFAULT_BACKGROUND_COLOR'] = '0'

import webview
import pywinstyles


from main import AssistantCore
from app_config import load_config, save_config
from shortcuts_manager import load_shortcuts, save_shortcuts
from memory_manager import load_memorized_commands, save_memorized_commands, add_memorized_command, delete_memorized_command
from rag_manager import rag_instance
import sounddevice as sd
from gui import INFO_SECTIONS, INFO_UPDATES, INFO_COMMANDS
import plugin_manager

class JSBridge:
    def __init__(self, gui_app):
        self._app = gui_app
        self._core = gui_app.core

    def on_web_loaded(self):
        """Called when HTML/JS is fully ready."""
        print("[Web GUI] Веб-інтерфейс успішно завантажено.")
        self._app.web_ready = True
        
        # 1. Fetch audio devices dynamically
        input_devs = ["default"]
        output_devs = ["default"]
        try:
            devices = sd.query_devices()
            for i, d in enumerate(devices):
                if d['max_input_channels'] > 0:
                    try:
                        s = sd.InputStream(device=i, channels=1, samplerate=int(d['default_samplerate'] or 16000))
                        s.close()
                        input_devs.append(f"{d['name']} ({i})")
                    except Exception:
                        pass
                if d['max_output_channels'] > 0:
                    try:
                        s = sd.OutputStream(device=i, channels=1, samplerate=int(d['default_samplerate'] or 16000))
                        s.close()
                        output_devs.append(f"{d['name']} ({i})")
                    except Exception:
                        pass
        except Exception as e:
            print(f"Помилка отримання аудіо пристроїв: {e}")

        # 2. Load config settings into JS with devices
        cfg = load_config()
        self._app.window.evaluate_js(f"loadSettings({json.dumps(cfg)}, {json.dumps(input_devs)}, {json.dumps(output_devs)})")
        
        # 2.1 Load help data (sections, updates & commands)
        self._app.window.evaluate_js(f"loadHelpData({json.dumps(INFO_SECTIONS)}, {json.dumps(INFO_UPDATES)}, {json.dumps(INFO_COMMANDS)})")
        
        # 2.2 Load quick action chips
        chips = self._app.load_quick_actions()
        self._app.window.evaluate_js(f"loadChips({json.dumps(chips)})")
        
        # 3. Load gestures commands list
        gestures = [
            {"gesture": "Вказівний + Середній пальці", "action": "Переміщення курсора миші"},
            {"gesture": "Зведення пальців (Тап)", "action": "Лівий клік миші"},
            {"gesture": "Кулак (Fist)", "action": "Пауза відтворення медіа"},
            {"gesture": "Відкрита долоня (Palm)", "action": "Продовжити відтворення медіа"}
        ]
        self._app.window.evaluate_js(f"loadCommandsList({json.dumps(gestures)})")
        
        # 3.1 Load custom gestures list
        try:
            custom_gestures = self.get_custom_gestures()
            self._app.window.evaluate_js(f"loadCustomGesturesList({json.dumps(custom_gestures)})")
        except Exception as e:
            print(f"[Web GUI Error] Помилка завантаження користувацьких жестів при старті: {e}")
            
        # 4. Load memory commands
        mem = load_memorized_commands()
        self._app.window.evaluate_js(f"loadMemoryList({json.dumps(mem)})")
        
        # 5. Load RAG, Telegram, Integrations and Shortcuts
        try:
            self._app.window.evaluate_js(f"loadRagFiles({json.dumps(self.get_rag_files())})")
            self._app.window.evaluate_js(f"loadTelegramSettings({json.dumps(self.get_telegram_settings())})")
            self._app.window.evaluate_js(f"loadIntegrationsSettings({json.dumps(self.get_integrations_settings())})")
            self._app.window.evaluate_js(f"loadShortcuts({json.dumps(self.get_shortcuts())})")
        except Exception as e:
            print(f"[Web GUI Error] Помилка завантаження додаткових сервісів: {e}")

        # 5.1 Load mods/plugins
        try:
            self._app.window.evaluate_js(f"loadMods({json.dumps(plugin_manager.list_plugins_manifests())})")
        except Exception as e:
            print(f"[Web GUI Error] Помилка завантаження плагінів: {e}")

        # 6. Load initial controls state
        self.update_ui_states()
        
        # 6.1 Auto-start assistant listening if auto_listen is True
        if cfg.get("auto_listen", False):
            print("[Web GUI] Автозапуск прослуховування...")
            threading.Thread(target=self.toggle_active_state, daemon=True).start()
        
        # 7. Start logs tailing loop
        threading.Thread(target=self._app.tail_logs_loop, daemon=True).start()

    def send_command(self, text):
        """Processes user text input."""
        if text:
            print(f"\r\n[Ви] (Текст): {text}")
            threading.Thread(target=self._core.process_text_input, args=(text,), daemon=True).start()

    def trigger_mic(self):
        """Triggers microphone dictation directly."""
        if not self._app.is_active:
            self.toggle_active_state()
        else:
            threading.Thread(target=self._core.on_hotkey, daemon=True).start()

    def toggle_active_state(self):
        """Toggles Q Assistant engine state (active / idle)."""
        if self._app.is_active:
            self._core.stop()
            self._app.is_active = False
            print("\r\n[Система] Асистент вимкнено.")
            self._app.add_system_message("Асистент вимкнено.")
            self._app.update_hud_state("sleeping")
        else:
            self._core.start()
            self._app.is_active = True
            print("\r\n[Система] Асистент увімкнено.")
            self._app.add_system_message("Асистент увімкнено. Слухаю...")
            self._app.update_hud_state("sleeping")
            
            # Start background FastAPI remote server & local daemon if not yet done
            if not self._app.services_started:
                self._app.services_started = True
                threading.Thread(target=self._app.start_background_services, daemon=True).start()
                
        self.update_ui_states()

    def toggle_gestures(self):
        """Toggles hand tracking controller."""
        try:
            from gesture_control import gesture_controller_instance
            if gesture_controller_instance.is_running:
                gesture_controller_instance.stop()
                self._app.add_system_message("Жест-контроль вимкнено.")
            else:
                success, msg = gesture_controller_instance.start(self._core, show_preview=True, gui_app=self._app)
                if success:
                    self._app.add_system_message("Жест-контроль увімкнено. Відкрито камеру.")
                else:
                    self._app.add_system_message(f"Помилка запуску жестів: {msg}")
        except Exception as e:
            print(f"Помилка жестів: {e}")
            self._app.add_system_message(f"Помилка: {e}")
            
        self.update_ui_states()

    def toggle_hud(self):
        """Toggles HUD desktop widget."""
        try:
            from hud_widget import HUDWidget
            if self._app.hud_widget and self._app.hud_widget.winfo_exists():
                try:
                    self._app.hud_widget.after(0, self._app.hud_widget.close)
                except:
                    try:
                        self._app.hud_widget.close()
                    except:
                        pass
                self._app.hud_widget = None
                self._core.hud_status_callback = self._app.update_hud_state
            else:
                def on_hud_double_click():
                    if self._app.hud_widget:
                        self._app.hud_widget.show_notification("Я К'ю - ваш голосовий асистент!")
                
                def _hud_thread():
                    hud = HUDWidget(on_click_callback=on_hud_double_click)
                    self._app.hud_widget = hud
                    self._core.hud_status_callback = self._app.update_hud_state
                    if self._app.is_active:
                        hud.set_state("sleeping")
                    hud.root_owner.mainloop()
                
                threading.Thread(target=_hud_thread, daemon=True).start()
                time.sleep(0.25)
        except Exception as e:
            print(f"Помилка HUD: {e}")
            
        self.update_ui_states()

    def stop_active_process(self):
        """Forces core to terminate current active task or speaker."""
        self._core.stop_current_task()

    def add_quick_action(self, name, command):
        """Adds a quick action button (chip) to JSON and updates interface."""
        chips = self._app.load_quick_actions()
        chips.append({"label": name, "command": command})
        self._app.save_quick_actions(chips)
        self._app.window.evaluate_js(f"loadChips({json.dumps(chips)})")
        print(f"[Система] Створено швидку плитку: {name}")

    def remove_quick_action(self, label):
        """Removes quick action chip from JSON."""
        chips = self._app.load_quick_actions()
        chips = [c for c in chips if c["label"] != label]
        self._app.save_quick_actions(chips)
        self._app.window.evaluate_js(f"loadChips({json.dumps(chips)})")
        print(f"[Система] Видалено швидку плитку: {label}")

    def save_config(self, config_str):
        """Parses and saves configuration settings from Web UI."""
        try:
            new_cfg = json.loads(config_str)
            cfg = load_config()
            
            # Map values
            cfg["wake_words"] = [w.strip() for w in new_cfg.get("wake_words", "").split(",") if w.strip()]
            cfg["hotkey"] = new_cfg.get("hotkey", cfg.get("hotkey", "ctrl+shift+q"))
            cfg["ai_engine"] = new_cfg.get("ai_engine", cfg.get("ai_engine", "gemini"))
            cfg["stt_engine"] = new_cfg.get("stt_engine", cfg.get("stt_engine", "google"))
            cfg["whisper_model_size"] = new_cfg.get("whisper_model_size", cfg.get("whisper_model_size", "base"))
            cfg["input_device"] = new_cfg.get("input_device", cfg.get("input_device", "default"))
            cfg["output_device"] = new_cfg.get("output_device", cfg.get("output_device", "default"))
            cfg["autostart"] = bool(new_cfg.get("autostart", False))
            cfg["auto_listen"] = bool(new_cfg.get("auto_listen", False))
            cfg["server_host"] = new_cfg.get("server_host", cfg.get("server_host", "0.0.0.0"))
            try:
                cfg["server_port"] = int(new_cfg.get("server_port", 8000))
            except:
                cfg["server_port"] = 8000
                
            cfg["vision_enabled"] = bool(new_cfg.get("vision_enabled", False))
            cfg["sandbox_enabled"] = bool(new_cfg.get("sandbox_enabled", True))
            cfg["third_person_enabled"] = bool(new_cfg.get("third_person_enabled", True))
            cfg["github_plugins_repo"] = new_cfg.get("github_plugins_repo", cfg.get("github_plugins_repo", "illya-user/q-plugins-repository")).strip()
            
            cfg["voice_volume"] = float(new_cfg.get("voice_volume", 1.0))
            cfg["mic_gain"] = float(new_cfg.get("mic_gain", 5.0))
            cfg["speech_threshold"] = float(new_cfg.get("speech_threshold", 0.25))
            
            try:
                cfg["pause_threshold"] = float(new_cfg.get("pause_threshold", 0.7))
            except:
                pass
            try:
                cfg["follow_up_time"] = int(new_cfg.get("follow_up_time", 5))
            except:
                pass
                
            cfg["telegram_enabled"] = bool(new_cfg.get("telegram_enabled", False))
            cfg["gesture_control_enabled"] = bool(new_cfg.get("gesture_control_enabled", False))
            
            save_config(cfg)
            self._app.setup_autostart(cfg["autostart"])
            print("[Система] Налаштування збережено.")
            
            # Reload features if core is active
            if self._app.is_active:
                self._core.stop()
                self._core.start()
                print("[Система] Перезапущено асистента з новими налаштуваннями.")
                
            self.update_ui_states()
        except Exception as e:
            print(f"[Помилка] Збереження налаштувань: {e}")

    def restart_assistant(self):
        """Restarts the whole app process."""
        self._app.cleanup_and_exit(restart=True)

    def exit_app(self):
        """Gracefully quits the app."""
        self._app.cleanup_and_exit(restart=False)

    # --- Obsidian RAG Knowledge Base Methods ---
    def get_rag_files(self):
        return rag_instance.get_files()

    def add_rag_document(self):
        import tkinter.filedialog as fd
        filepath = fd.askopenfilename(title="Оберіть документ", filetypes=[("Documents", "*.pdf *.docx *.txt")])
        if filepath:
            success = rag_instance.add_file(filepath)
            if success:
                self._app.add_system_message(f"Документ {os.path.basename(filepath)} додано до Бази Знань.")
            else:
                self._app.add_system_message("Помилка додавання документа.")
        return rag_instance.get_files()

    def delete_rag_document(self, filename):
        rag_instance.remove_file(filename)
        return rag_instance.get_files()

    # --- Telegram Bot Configuration Methods ---
    def get_telegram_settings(self):
        cfg = load_config()
        return {
            "enabled": cfg.get("telegram_enabled", False),
            "token": cfg.get("telegram_token", ""),
            "key": cfg.get("telegram_auth_key", "Q-XXXXXX"),
            "chats": cfg.get("telegram_authorized_chats", [])
        }

    def save_telegram_settings(self, enabled, token):
        cfg = load_config()
        cfg["telegram_enabled"] = bool(enabled)
        cfg["telegram_token"] = token.strip()
        save_config(cfg)
        print("[Система] Налаштування Telegram збережено.")
        self._app.add_system_message("Налаштування Telegram збережено.")
        if self._app.is_active:
            self._core.stop()
            self._core.start()
            print("[Система] Перезапущено асистента для оновлення Telegram бота.")
        return self.get_telegram_settings()

    def regenerate_telegram_key(self):
        from app_config import generate_auth_key
        cfg = load_config()
        new_key = generate_auth_key()
        cfg["telegram_auth_key"] = new_key
        save_config(cfg)
        print(f"[Система] Згенеровано новий ключ: {new_key}")
        return self.get_telegram_settings()

    def delete_telegram_device(self, chat_id):
        cfg = load_config()
        chats = cfg.get("telegram_authorized_chats", [])
        if chat_id in chats:
            chats.remove(chat_id)
            cfg["telegram_authorized_chats"] = chats
            save_config(cfg)
            print(f"[Система] Відключено Telegram Chat ID: {chat_id}")
            if self._core.telegram_manager and self._core.telegram_manager.bot:
                try:
                    self._core.telegram_manager.bot.send_message(chat_id, "🔒 Ваш акаунт було відключено від цього ПК.")
                except:
                    pass
        return self.get_telegram_settings()

    def reset_all_telegram_devices(self):
        cfg = load_config()
        chats = cfg.get("telegram_authorized_chats", [])
        if self._core.telegram_manager and self._core.telegram_manager.bot:
            for chat_id in chats:
                try:
                    self._core.telegram_manager.bot.send_message(chat_id, "🔒 Всі пристрої було відключено від цього ПК.")
                except:
                    pass
        cfg["telegram_authorized_chats"] = []
        save_config(cfg)
        print("[Система] Усі підключення Telegram скинуто.")
        return self.get_telegram_settings()

    # --- Integrations Configuration Methods ---
    def get_integrations_settings(self):
        cfg = load_config()
        return {
            "gmail_username": cfg.get("gmail_username", ""),
            "gmail_password": cfg.get("gmail_password", ""),
            "discord_webhook_url": cfg.get("discord_webhook_url", "")
        }

    def save_integrations_settings(self, gmail_user, gmail_pass, discord_url):
        cfg = load_config()
        cfg["gmail_username"] = gmail_user.strip()
        cfg["gmail_password"] = gmail_pass.strip()
        cfg["discord_webhook_url"] = discord_url.strip()
        save_config(cfg)
        print("[Інтеграції] Налаштування збережено.")
        self._app.add_system_message("Налаштування інтеграцій збережено.")
        return self.get_integrations_settings()

    def test_gmail_smtp(self, user, pwd):
        from integrations_manager import send_gmail
        if not user or not pwd:
            return {"success": False, "msg": "Будь ласка, введіть Email та Пароль!"}
        success, msg = send_gmail(user, pwd, user, "Тест Q Assistant SMTP", "Привіт! Це тестовий лист від вашого голосового асистента К'ю.")
        return {"success": success, "msg": msg}

    def test_gmail_imap(self, user, pwd):
        from integrations_manager import get_gmail_unread_count
        if not user or not pwd:
            return {"success": False, "msg": "Будь ласка, введіть Email та Пароль!"}
        success, result = get_gmail_unread_count(user, pwd)
        if success:
            return {"success": True, "msg": f"Успішно! Непрочитаних листів: {result}"}
        else:
            return {"success": False, "msg": str(result)}

    def test_discord_webhook(self, url):
        from integrations_manager import send_discord_webhook
        if not url:
            return {"success": False, "msg": "Будь ласка, введіть Webhook URL!"}
        success, msg = send_discord_webhook(url, "🚀 Тестове повідомлення від Q Assistant!")
        return {"success": success, "msg": msg}

    def update_ui_states(self):
        """Helper to sync backend toggle values with Web UI."""
        try:
            gestures_active = False
            try:
                from gesture_control import gesture_controller_instance
                gestures_active = gesture_controller_instance.is_running
            except:
                pass
                
            hud_active = self._app.hud_widget is not None and self._app.hud_widget.winfo_exists()
            
            js_call = f"updateControlsState({json.dumps(self._app.is_active)}, {json.dumps(gestures_active)}, {json.dumps(hud_active)})"
            self._app.window.evaluate_js(js_call)
        except Exception as e:
            print(f"[Web GUI] Error syncing status: {e}")

    # --- Shortcuts Configuration Methods ---
    def get_shortcuts(self):
        return load_shortcuts()

    def add_shortcut(self, phrase, path):
        phrase = phrase.strip().lower()
        path = path.strip()
        if phrase and path:
            sc = load_shortcuts()
            sc[phrase] = path
            save_shortcuts(sc)
            print(f"[Система] Збережено ярлик програми: {phrase} -> {path}")
        return load_shortcuts()

    def delete_shortcut(self, phrase):
        sc = load_shortcuts()
        if phrase in sc:
            del sc[phrase]
            save_shortcuts(sc)
            print(f"[Система] Видалено ярлик програми: {phrase}")
        return load_shortcuts()

    # --- Memory Management Methods ---
    def get_memory_commands(self):
        """Loads and returns all memory commands."""
        return load_memorized_commands()

    def save_memory_item(self, original_text, keywords_str, action_type, payload):
        """Saves or updates a memory command and returns updated list."""
        keywords = [k.strip() for k in keywords_str.split(",") if k.strip()]
        add_memorized_command(original_text, keywords, action_type, payload)
        print(f"[Система] Збережено команду пам'яті: {original_text}")
        return load_memorized_commands()

    def delete_memory_item(self, original_text):
        """Deletes a memory command and returns updated list."""
        delete_memorized_command(original_text)
        print(f"[Система] Видалено команду пам'яті: {original_text}")
        return load_memorized_commands()

    # --- Camera & Virtual Keyboard Methods ---
    def start_camera_stream(self):
        """Starts video streaming to the Web UI."""
        try:
            from gesture_control import gesture_controller_instance
            success, msg = gesture_controller_instance.start_camera_stream(self._core, self._app)
            if success:
                self._app.add_system_message("Камеру успішно увімкнено.")
            return {"success": success, "msg": msg}
        except Exception as e:
            return {"success": False, "msg": str(e)}

    def stop_camera_stream(self):
        """Stops video streaming."""
        try:
            from gesture_control import gesture_controller_instance
            success, msg = gesture_controller_instance.stop_camera_stream()
            if success:
                self._app.add_system_message("Камеру успішно вимкнено.")
            return {"success": success, "msg": msg}
        except Exception as e:
            return {"success": False, "msg": str(e)}

    def toggle_virtual_keyboard(self, enabled):
        """Enables or disables virtual keyboard typing logic."""
        try:
            from gesture_control import gesture_controller_instance
            gesture_controller_instance.set_keyboard_enabled(enabled)
            status = "увімкнено" if enabled else "вимкнено"
            self._app.add_system_message(f"Віртуальну клавіатуру {status}.")
            return {"success": True}
        except Exception as e:
            return {"success": False, "msg": str(e)}

    def set_keyboard_mode(self, mode):
        """Changes keyboard mapping mode between desk projection and air mesh."""
        try:
            from gesture_control import gesture_controller_instance
            gesture_controller_instance.set_keyboard_mode(mode)
            mode_ua = "На столі (Паперова)" if mode == "desk" else "У повітрі (Наекранна)"
            self._app.add_system_message(f"Встановлено режим клавіатури: {mode_ua}.")
            return {"success": True}
        except Exception as e:
            return {"success": False, "msg": str(e)}

    def toggle_camera_debug(self, enabled):
        """Enables or disables on-frame debug drawing."""
        try:
            from gesture_control import gesture_controller_instance
            gesture_controller_instance.set_debug_mode(enabled)
            return {"success": True}
        except Exception as e:
            return {"success": False, "msg": str(e)}

    def start_camera_calibration(self):
        """Triggers gesture corner calibration."""
        try:
            from gesture_control import gesture_controller_instance
            success, msg = gesture_controller_instance.start_calibration()
            return {"success": success, "msg": msg}
        except Exception as e:
            return {"success": False, "msg": str(e)}

    def start_gesture_recording(self, name, action_type, action_value):
        """Prepares the gesture controller to capture the next frame's hand as a custom gesture."""
        try:
            from gesture_control import gesture_controller_instance
            gesture_controller_instance.record_gesture_name = name
            gesture_controller_instance.record_gesture_action_type = action_type
            gesture_controller_instance.record_gesture_action_value = action_value
            return {"success": True}
        except Exception as e:
            return {"success": False, "msg": str(e)}

    def get_custom_gestures(self):
        """Returns the list of currently saved custom gestures without their numerical landmark data."""
        try:
            from gesture_control import gesture_controller_instance
            res = []
            for name, data in gesture_controller_instance.custom_gestures.items():
                res.append({
                    "name": name,
                    "action_type": data.get("action_type"),
                    "action_value": data.get("action_value")
                })
            return res
        except Exception as e:
            print(f"[Web GUI Error] Помилка get_custom_gestures: {e}")
            return []

    def delete_custom_gesture(self, name):
        """Removes a custom gesture from config and saves changes."""
        try:
            from gesture_control import gesture_controller_instance
            if name in gesture_controller_instance.custom_gestures:
                del gesture_controller_instance.custom_gestures[name]
                gesture_controller_instance.save_custom_gestures()
                self._app.add_system_message(f"Жест '{name}' успішно видалено.")
                return {"success": True, "gestures": self.get_custom_gestures()}
            return {"success": False, "msg": "Жест не знайдено"}
        except Exception as e:
            return {"success": False, "msg": str(e)}

    # --- Mod Hub / Plugin Management Methods ---
    def get_mods(self):
        """Returns the current integrated list of plugins/mods."""
        return plugin_manager.list_plugins_manifests()

    def toggle_mod(self, plugin_id, enable):
        """Enables or disables an installed plugin."""
        success = plugin_manager.toggle_plugin_state(plugin_id, enable)
        if success:
            state_str = "увімкнено" if enable else "вимкнено"
            self._app.add_system_message(f"Мод '{plugin_id}' {state_str}.")
        return self.get_mods()

    def install_mod(self, plugin_id):
        """Installs a recommended plugin by its ID."""
        success = plugin_manager.install_recommended_plugin(plugin_id)
        if success:
            self._app.add_system_message(f"Мод '{plugin_id}' успішно встановлено та увімкнено.")
        else:
            self._app.add_system_message(f"Помилка встановлення моду '{plugin_id}'.")
        return self.get_mods()

    def delete_mod(self, plugin_id):
        """Deletes an installed plugin from disk."""
        success = plugin_manager.delete_plugin_folder(plugin_id)
        if success:
            self._app.add_system_message(f"Мод '{plugin_id}' успішно видалено.")
        else:
            self._app.add_system_message(f"Помилка видалення моду '{plugin_id}'.")
        return self.get_mods()

    def save_github_repo(self, repo_name):
        """Saves the GitHub repository name for plugins."""
        cfg = load_config()
        cfg["github_plugins_repo"] = repo_name.strip()
        save_config(cfg)
        print(f"[Plugins] Репозиторій плагінів оновлено на: {repo_name}")
        self._app.add_system_message(f"Репозиторій плагінів оновлено на: {repo_name}")
        return self.get_mods()

    def search_external_plugins(self, query):
        """Searches GitHub for repositories containing Q Assistant plugins."""
        print(f"[Plugins] Пошук сторонніх плагінів за запитом: '{query}'")
        return plugin_manager.search_github_plugins(query)

    def install_external_plugin(self, repo_full_name):
        """Downloads and installs a plugin directly from any GitHub repository."""
        print(f"[Plugins] Запит на встановлення плагіна з: {repo_full_name}")
        self._app.add_system_message(f"Початок встановлення плагіна з репозиторію: {repo_full_name}...")
        success = plugin_manager.install_external_github_plugin(repo_full_name)
        if success:
            self._app.add_system_message(f"Плагін з {repo_full_name} успішно встановлено та активовано.")
        else:
            self._app.add_system_message(f"Не вдалося встановити плагін з репозиторію {repo_full_name}. Перевірте наявність manifest.json та plugin.py.")
        return self.get_mods()

    def get_monitored_repos(self):
        """Returns the current list of monitored repositories."""
        cfg = load_config()
        return cfg.get("monitored_repos", ["QDee0/q-plugins-repository"])

    def add_monitored_repo(self, repo_name):
        """Adds a repository to the monitoring list."""
        repo_name = repo_name.strip()
        if not repo_name or '/' not in repo_name:
            return self.get_mods()
        cfg = load_config()
        repos = cfg.get("monitored_repos", ["QDee0/q-plugins-repository"])
        if repo_name not in repos:
            repos.append(repo_name)
            cfg["monitored_repos"] = repos
            save_config(cfg)
            print(f"[Plugins] Додано джерело моніторингу: {repo_name}")
            self._app.add_system_message(f"Додано джерело моніторингу: {repo_name}")
        return self.get_mods()

    def remove_monitored_repo(self, repo_name):
        """Removes a repository from the monitoring list."""
        repo_name = repo_name.strip()
        cfg = load_config()
        repos = cfg.get("monitored_repos", ["QDee0/q-plugins-repository"])
        if repo_name in repos:
            repos.remove(repo_name)
            cfg["monitored_repos"] = repos
            save_config(cfg)
            print(f"[Plugins] Вилучено джерело моніторингу: {repo_name}")
            self._app.add_system_message(f"Вилучено джерело моніторингу: {repo_name}")
        return self.get_mods()

class TextRedirector:
    def __init__(self):
        try:
            with open("session.log", "w", encoding="utf-8") as f:
                f.write("=== LOG SESSION START ===\r\n")
        except:
            pass

    def write(self, str_data):
        try:
            with open("session.log", "a", encoding="utf-8") as f:
                f.write(str_data)
        except:
            pass

    def flush(self):
        pass

    def isatty(self):
        return False

class WebGUI:
    def __init__(self):
        self.core = AssistantCore()
        self.hud_widget = None
        self.is_active = False
        self.web_ready = False
        self.services_started = False
        self.current_hud_state = "sleeping"
        
        # Set up callbacks
        self.core.chat_callback = self.add_chat_bubble
        self.core.hud_status_callback = self.update_hud_state
        
        # Set up stdout redirection
        sys.stdout = TextRedirector()
        sys.stderr = sys.stdout

        # Initialize webview window
        html_path = os.path.abspath(os.path.join("templates", "gui.html"))
        
        # Load local actions config
        self.quick_actions = self.load_quick_actions()

        print("[Web GUI] Ініціалізація вікна...")
        self.window = webview.create_window(
            "Q Assistant",
            url=f"file:///{html_path}" if os.path.exists(html_path) else "about:blank",
            width=800,
            height=600,
            transparent=False,
            frameless=False,
            resizable=True,
            js_api=JSBridge(self)
        )
        
        # Run state update thread
        threading.Thread(target=self.waveform_sync_loop, daemon=True).start()



    def waveform_sync_loop(self):
        """Continuously checks voice mixer and HUD status to sync wave animation state."""
        last_state = "idle"
        while True:
            try:
                if self.web_ready:
                    # Determine speaking status
                    import pygame
                    is_speaking = False
                    try:
                        is_speaking = pygame.mixer.Channel(1).get_busy()
                    except:
                        pass
                        
                    hud_state = self.current_hud_state
                    
                    if not self.is_active:
                        state = "idle"
                    elif is_speaking:
                        state = "speaking"
                    elif hud_state == "thinking":
                        state = "thinking"
                    elif hud_state == "listening":
                        state = "listening"
                    else:
                        state = "idle"
                        
                    if state != last_state:
                        self.window.evaluate_js(f"setWaveState('{state}')")
                        last_state = state
            except:
                pass
            time.sleep(0.15)

    def tail_logs_loop(self):
        """Reads log updates from session.log and forwards them to Web UI."""
        last_size = 0
        while True:
            try:
                if self.web_ready and os.path.exists("session.log"):
                    size = os.path.getsize("session.log")
                    if size != last_size:
                        with open("session.log", "r", encoding="utf-8") as f:
                            # Read last 150 lines
                            lines = f.readlines()
                            tail = "".join(lines[-150:])
                            self.window.evaluate_js(f"updateLogs({json.dumps(tail)})")
                        last_size = size
            except Exception as e:
                pass
            time.sleep(0.5)

    def add_chat_bubble(self, sender, text, msg_type="system"):
        """Core callback forwarding messages to Web interface."""
        if self.web_ready:
            # Escape strings for safe evaluation
            js_call = f"addChatMessage({json.dumps(sender)}, {json.dumps(text)}, {json.dumps(msg_type)})"
            self.window.evaluate_js(js_call)
            
        # Notify HUD if active
        if self.hud_widget and self.hud_widget.winfo_exists():
            if msg_type in ["q", "system"] and sender != "Ви":
                import re
                clean_text = re.sub(r'\[.*?\]', '', text).strip()
                if clean_text:
                    self.hud_widget.show_notification(clean_text)

    def update_hud_state(self, state):
        self.current_hud_state = state
        if self.hud_widget and self.hud_widget.winfo_exists():
            try:
                self.hud_widget.set_state(state)
            except:
                pass

    def add_system_message(self, text):
        self.add_chat_bubble("Система", text, "system")

    def load_quick_actions(self):
        actions_file = "quick_actions.json"
        default_actions = [
            {"label": "🎮 Discord", "command": "запусти Discord"},
            {"label": "🎵 Spotify", "command": "запусти Spotify"},
            {"label": "🧹 Очистити", "command": "очистити чат"},
            {"label": "📷 Скріншот", "command": "зроби скріншот"}
        ]
        
        if not os.path.exists(actions_file):
            try:
                with open(actions_file, "w", encoding="utf-8") as f:
                    json.dump(default_actions, f, ensure_ascii=False, indent=4)
            except:
                pass
                
        if os.path.exists(actions_file):
            try:
                with open(actions_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                pass
        return default_actions

    def save_quick_actions(self, actions):
        try:
            with open("quick_actions.json", "w", encoding="utf-8") as f:
                json.dump(actions, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"[Помилка] Збереження quick_actions.json: {e}")

    def start_background_services(self):
        """Launches inline remote FastAPI server on startup."""
        try:
            import q_server
            
            print("[Система] Запуск віддаленого веб-сервера (inline)...")
            threading.Thread(target=q_server.run_server, args=(self.core,), daemon=True).start()
        except Exception as e:
            print(f"[Помилка Сервісів] Не вдалося запустити FastAPI: {e}")

    def setup_autostart(self, enable):
        try:
            startup_dir = os.path.join(os.getenv('APPDATA'), r"Microsoft\Windows\Start Menu\Programs\Startup")
            vbs_path = os.path.join(startup_dir, "Q_Assistant.vbs")
            if enable:
                bat_path = os.path.abspath("start_q.bat")
                vbs_content = f'Set WshShell = CreateObject("WScript.Shell")\r\nWshShell.Run chr(34) & "{bat_path}" & chr(34), 0\r\nSet WshShell = Nothing'
                with open(vbs_path, "w", encoding="utf-16") as f:
                    f.write(vbs_content)
                print("[Система] Додано ярлик автозапуску у Windows.")
            else:
                if os.path.exists(vbs_path):
                    os.remove(vbs_path)
                    print("[Система] Вилучено ярлик автозапуску з Windows.")
        except Exception as e:
            print(f"[Система] Помилка налаштування автозапуску: {e}")

    def cleanup_and_exit(self, restart=False):
        """Cleans active states, stops background processes and terminates app."""
        try:
            from gesture_control import gesture_controller_instance
            gesture_controller_instance.stop()
        except:
            pass
            
        if self.hud_widget and self.hud_widget.winfo_exists():
            try:
                self.hud_widget.close()
            except:
                pass
                
        self.core.stop()
        
        if restart:
            import subprocess
            print("\r\n[Система] Перезапуск програми...")
            subprocess.Popen([sys.executable] + sys.argv)
            
        os._exit(0)

if __name__ == "__main__":
    app = WebGUI()
    webview.start()
