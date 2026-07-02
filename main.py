import speech_recognition as sr
import keyboard
import threading
import time
import re
import os
import pygame
import numpy as np
from ai_agent import process_command, execute_powershell, execute_python, add_dynamic_skill, stop_active_processes
from app_config import load_config, save_config
from audio_stream_processor import AudioStreamProcessor

def speak(text, lang='uk'):
    from tts_engine import speak as tts_speak
    tts_speak(text, lang)

def stop_tts():
    from tts_engine import stop_tts as tts_stop
    tts_stop()

def resolve_device_index(device_str, is_input=True):
    if not device_str or device_str == "default":
        return None
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        
        # 1. Clean the saved device string (remove trailing (index))
        import re
        clean_name = re.sub(r'\s*\(\d+\)$', '', device_str).strip()
        # Remove common prefixes to match core name
        clean_name_clean = clean_name.replace("Микрофон гарнитуры", "").replace("Микрофон", "").replace("Динамики", "").replace("Громкоговоритель", "").strip(" -()")
        
        best_match_idx = None
        best_match_score = 0
        
        for i, d in enumerate(devices):
            channels_key = 'max_input_channels' if is_input else 'max_output_channels'
            if d[channels_key] > 0:
                d_name = d['name']
                if d_name.strip() == clean_name:
                    return i
                
                # Word overlap score
                words_saved = set(re.findall(r'\w+', clean_name_clean.lower()))
                words_device = set(re.findall(r'\w+', d_name.lower()))
                overlap = words_saved.intersection(words_device)
                overlap = {w for w in overlap if w not in ["device", "sound", "audio", "virtual", "input", "output"]}
                
                if overlap:
                    score = len(overlap)
                    if score > best_match_score:
                        best_match_score = score
                        best_match_idx = i
                        
        if best_match_idx is not None and best_match_score >= 1:
            print(f"[Аудіо] Автовизначення: Знайдено найкращий збіг для '{clean_name}' -> '{devices[best_match_idx]['name']}' (індекс {best_match_idx})")
            return best_match_idx
            
        # Fallback to direct index parsing
        try:
            val = int(device_str.split("(")[-1].replace(")", ""))
            channels_key = 'max_input_channels' if is_input else 'max_output_channels'
            if val < len(devices) and devices[val][channels_key] > 0:
                return val
        except:
            pass
    except Exception as e:
        print(f"[Аудіо] Помилка автовизначення пристрою: {e}")
    return None

class AssistantCore:
    def __init__(self):
        self.config = load_config()
        self.is_running = False
        self.recognizer = sr.Recognizer()
        self.last_executed = None
        self._chat_callbacks = []
        self.telegram_manager = None
        self.hud_status_callback = None

        # VAD & Audio Stream Processor (Initialized once in __init__)
        self.stream_processor = AudioStreamProcessor()
        self.stream_processor.on_speech_start_callback = self.on_speech_start
        self.stream_processor.on_speech_final_callback = self.on_speech_final
        self.stream_processor.is_tts_playing_func = self.is_tts_playing
        
        # State control
        self.direct_command_active = False
        self.is_follow_up = False
        self.follow_up_timer = None
        self.whisper_model = None
        self.whisper_loading = False
        self.force_vision_active = False
        self.alt_q_recording = False
        self.room_context_buffer = []

        # Pre-load SFX sounds into memory lazily
        self.sfx_cache = {}

    @property
    def chat_callback(self):
        def multiplex(*args, **kwargs):
            for cb in self._chat_callbacks:
                try:
                    cb(*args, **kwargs)
                except Exception as e:
                    print(f"[Core Callback Error]: Failed to call {cb.__name__ if hasattr(cb, '__name__') else cb}: {e}")
        return multiplex

    @chat_callback.setter
    def chat_callback(self, cb):
        if cb is None:
            self._chat_callbacks = []
        elif cb not in self._chat_callbacks:
            self._chat_callbacks.append(cb)

    def set_hud_state(self, state):
        if self.hud_status_callback:
            try:
                self.hud_status_callback(state)
            except Exception as e:
                print(f"[Core HUD Callback Error]: {e}")

    def is_tts_playing(self):
        """Check if Edge TTS is currently speaking."""
        try:
            import tts_engine
            channel_busy = False
            try:
                channel_busy = pygame.mixer.Channel(1).get_busy()
            except:
                pass
            return channel_busy or tts_engine.playback_active
        except:
            return False

    def on_speech_start(self):
        """Callback triggered immediately when user starts speaking (Barge-in)."""
        if self.is_tts_playing():
            print("[-] [Barge-in] Користувач почав говорити. Зупиняю TTS...")
            self.stop_current_task()

    def _init_whisper(self):
        if self.whisper_model is not None or self.whisper_loading:
            return
        self.whisper_loading = True
        
        def _load():
            model_size = self.config.get("whisper_model_size", "base")
            print(f"[Система] Завантаження локальної моделі Faster-Whisper ({model_size})...")
            if self.chat_callback:
                self.chat_callback("Система", f"Завантажую локальну модель Whisper ({model_size}). Це може зайняти хвилину...", "system")
            try:
                import sys
                from faster_whisper import WhisperModel
                import torch
                has_cuda = torch.cuda.is_available()
                
                device = "cuda" if has_cuda else "cpu"
                compute_type = "float16" if has_cuda else "int8"
                
                try:
                    self.whisper_model = WhisperModel(model_size, device=device, compute_type=compute_type)
                except Exception as e:
                    print(f"[Whisper] Помилка ініціалізації на {device}: {e}. Перемикаюсь на CPU...")
                    self.whisper_model = WhisperModel(model_size, device="cpu", compute_type="int8")
                    
                # Warmup Whisper model to prevent cold start delay
                try:
                    import numpy as np
                    warmup_audio = np.zeros(8000, dtype=np.float32) # 0.5s of silence
                    self.whisper_model.transcribe(warmup_audio, language="uk", beam_size=1)
                    print("[Whisper] Локальна модель прогріта (warmup completed).")
                except Exception as warmup_err:
                    print(f"[Whisper] Помилка розігріву моделі: {warmup_err}")

                print(f"[Система] Локальна модель Faster-Whisper ({model_size}) успішно завантажена.")
                if self.chat_callback:
                    self.chat_callback("Система", f"Локальна модель Whisper ({model_size}) завантажена і готова до роботи.", "system")
            except Exception as e:
                print(f"[Whisper] Помилка завантаження моделі: {e}")
                if self.chat_callback:
                    self.chat_callback("Система", f"Помилка завантаження Whisper: {e}", "system")
            finally:
                self.whisper_loading = False
                
        threading.Thread(target=_load, daemon=True).start()

    def transcribe_audio(self, audio_data, audio_np):
        """Transcribe audio using selected STT engine.
        audio_data is sr.AudioData (for Google)
        audio_np is float32 numpy array (for Whisper)
        """
        stt_engine = self.config.get("stt_engine", "google")
        if stt_engine == "local_whisper":
            if self.whisper_model is None:
                if not self.whisper_loading:
                    self._init_whisper()
                print("[Whisper] Модель ще завантажується. Резервний Google STT...")
                # Fallback to google
            else:
                try:
                    segments, info = self.whisper_model.transcribe(
                        audio_np,
                        language="uk",
                        beam_size=1,
                        condition_on_previous_text=False
                    )
                    return "".join(segment.text for segment in segments).strip()
                except Exception as e:
                    print(f"[Whisper] Помилка транскрибування: {e}. Резервний Google STT...")
        
        try:
            return self.recognizer.recognize_google(audio_data, language='uk-UA').strip()
        except Exception:
            return ""

    def get_room_context(self):
        import time
        now = time.time()
        # Keep only text from last 180 seconds (3 minutes)
        self.room_context_buffer = [item for item in self.room_context_buffer if now - item[0] <= 180.0]
        if not self.room_context_buffer:
            return ""
        # Join the text parts
        return " | ".join(item[1] for item in self.room_context_buffer)

    def on_speech_final(self, audio_data_np):
        """Callback triggered when a full user phrase is finalized by Silero VAD."""
        if not self.is_running:
            return
            
        print(f"[VAD] Отримано повну аудіо фразу від VAD. Тривалість: {len(audio_data_np)/16000:.1f} сек. Запуск розпізнавання...")
        
        # Convert float32 array to 16-bit PCM bytes
        audio_int16 = (audio_data_np * 32767).astype(np.int16)
        audio_bytes = audio_int16.tobytes()
        
        # Create sr.AudioData object (16kHz, 16-bit mono)
        audio_data = sr.AudioData(audio_bytes, 16000, 2)
        
        # Ensure Whisper is loading if selected
        stt_engine = self.config.get("stt_engine", "google")
        if stt_engine == "local_whisper" and self.whisper_model is None and not self.whisper_loading:
            self._init_whisper()
            
        self.set_hud_state("thinking")
        text = self.transcribe_audio(audio_data, audio_data_np).lower().strip()
        print(f"[STT] Результат розпізнавання: '{text}'")
        if not text:
            return
            
        print(f"[VAD-STT] Розпізнано: {text}")
            
        is_command = False
        remaining_text = text
        
        # Check if direct command mode (hotkey) or follow-up is active
        if self.force_vision_active:
            is_command = True
            self.force_vision_active = False
            remaining_text = f"[force_vision] {text}"
            self.direct_command_active = False
            self.is_follow_up = False
            if self.follow_up_timer:
                self.follow_up_timer.cancel()
        elif self.direct_command_active or self.is_follow_up:
            is_command = True
            self.direct_command_active = False
            self.is_follow_up = False
            if self.follow_up_timer:
                self.follow_up_timer.cancel()
        else:
            # Check for wake words in the text
            wake_words = self.config.get("wake_words", ["q"])
            for word in wake_words:
                if word in text:
                    # Extract command after the wake word
                    parts = text.split(word, 1)
                    remaining_text = parts[1].strip()
                    is_command = True
                    break
                    
        if is_command:
            # Clean leading/trailing punctuation and spaces from command
            cleaned_cmd = remaining_text.strip(".,!? ")
            if not cleaned_cmd:
                # If only wake word was said, trigger active listening
                self.listen_active()
                return
                
            remaining_text = cleaned_cmd

            # Handle "Third person in the room" context retrieval
            third_person = self.config.get("third_person_enabled", True)
            context_injected = False
            if third_person and remaining_text:
                # Operational keywords indicating direct actions (context not required)
                operational_keywords = [
                    "запусти", "відкрий", "увімкни", "вимкни", "закрий", "натисни", 
                    "stop", "volume", "гучн", "плей", "пауз", "грай", "постав", 
                    "run", "open", "turn", "close", "press", "play", "pause"
                ]
                # Ignore words to manually bypass context for this query
                ignore_keywords = ["просто", "чисто", "напряму", "ігноруй", "just", "bypass", "purely"]
                
                is_operational = any(kw in remaining_text.lower() for kw in operational_keywords + ignore_keywords)
                
                if not is_operational:
                    room_context = self.get_room_context()
                    if room_context:
                        print(f"[Контекст кімнати] {room_context}")
                        # Prepend to command text for LLM
                        remaining_text = f"[Контекст розмови в кімнаті: \"{room_context}\"] {remaining_text}"
                        context_injected = True
            
            self.stream_processor.clear_rolling_audio()
            
            # Play thinking sound effect
            self.play_sfx("thinking")
            
            # Process command
            self.process_text_input(remaining_text)
            
            # Start follow-up window
            self.start_follow_up_timer()
        else:
            # Not a command, store in room context buffer for future commands
            import time
            self.room_context_buffer.append((time.time(), text))

    def start_follow_up_timer(self):
        if self.follow_up_timer:
            self.follow_up_timer.cancel()
            
        def _wait_and_start():
            # Wait a brief moment to allow the TTS thread to start playing if it is currently preparing
            time.sleep(0.5)
            # While TTS is playing, keep waiting
            while self.is_tts_playing():
                time.sleep(0.2)
                
            # Once TTS finishes (or if it wasn't playing), start the timer
            if self.is_running:
                self.stream_processor.reset()
                follow_up_time = float(self.config.get("follow_up_time", 5))
                self.is_follow_up = True
                self.set_hud_state("listening")
                
                def _timeout():
                    self.is_follow_up = False
                    if self.is_running and not self.direct_command_active:
                        self.set_hud_state("sleeping")
                        
                if self.follow_up_timer:
                    self.follow_up_timer.cancel()
                self.follow_up_timer = threading.Timer(follow_up_time, _timeout)
                self.follow_up_timer.start()
                print(f"[Follow-up] Вікно швидкого запиту відкрито на {follow_up_time} сек.")

        threading.Thread(target=_wait_and_start, daemon=True).start()

    def play_sfx(self, name):
        """Play premium Windows system sounds as auditory cues."""
        import pygame
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except Exception as e:
            print(f"[SFX] Не вдалося ініціалізувати pygame mixer: {e}")
            return
            
        sound = self.sfx_cache.get(name)
        if sound is None:
            sound_paths = {
                "activate": r"C:\Windows\Media\Speech On.wav",
                "deactivate": r"C:\Windows\Media\Speech Off.wav",
                "thinking": r"C:\Windows\Media\Speech Sleep.wav",
                "notification": r"C:\Windows\Media\notify.wav"
            }
            path = sound_paths.get(name)
            if path and os.path.exists(path):
                try:
                    sound = pygame.mixer.Sound(path)
                    self.sfx_cache[name] = sound
                except Exception as e:
                    print(f"Error loading SFX {name}: {e}")
                    
        if sound:
            try:
                sound.set_volume(float(self.config.get("voice_volume", 1.0)) * 0.4)
                sound.play()
            except Exception as e:
                print(f"Error playing SFX {name} from cache: {e}")

    def stop_current_task(self):
        print("[-] Зупиняю всі поточні дії...")
        stop_tts()
        stop_active_processes()

    def _split_commands(self, text):
        raw_text = text.strip()
        delimiters = r"\s+(?:і|та|а\s+також|and|й)\s+|[,&]"
        parts = re.split(delimiters, raw_text, flags=re.IGNORECASE)
        
        commands = []
        current_verb = ""
        verbs = ["запусти", "відкрий", "увімкни", "запустити", "відкрити", "open", "run", "launch", "start", "включи", "увімкнути", "включити", "вимкни", "закрий", "зупини", "виключи", "заверши", "убий", "вимкнути", "закрити", "виключити", "завершити", "close", "exit", "quit", "kill", "stop", "напиши", "write", "type"]
        
        for part in parts:
            part = part.strip()
            if not part:
                continue
                
            words = part.lower().split()
            has_verb = False
            if words and words[0] in verbs:
                has_verb = True
                current_verb = words[0]
                
            if not has_verb and current_verb:
                commands.append(f"{current_verb} {part}")
            else:
                commands.append(part)
                
        return commands

    def _execute_single_action(self, text, action_type, payload, send_reply):
        success, msg = self._execute_single_action_inner(text, action_type, payload, send_reply)
        if success and isinstance(payload, dict) and "custom_reply" in payload:
            return True, payload["custom_reply"]
        return success, msg

    def _execute_single_action_inner(self, text, action_type, payload, send_reply):
        if action_type not in ["text", "change_name", "python_skill"]:
            self.last_executed = {
                "text": text,
                "action_type": action_type,
                "payload": payload
            }
        
        real_payload = payload.get("code") if (isinstance(payload, dict) and "code" in payload) else payload
        
        if action_type == "powershell":
            if execute_powershell(real_payload): 
                return True, "Завдання виконано"
            else: 
                return False, "Помилка виконання завдання"
        elif action_type == "python_exec":
            if execute_python(real_payload): 
                return True, "Виконую дію"
            else: 
                return False, "Помилка виконання дії"
        elif action_type == "python_skill":
            if add_dynamic_skill(real_payload): 
                return True, "Навичка збережена"
            else: 
                return False, "Помилка збереження"
        elif action_type == "change_name":
            self.config["wake_words"] = payload
            save_config(self.config)
            return True, f"Тепер я {payload[0]}"
        elif action_type == "text":
            return True, payload
        elif action_type == "timer":
            try:
                delay = int(payload.get("seconds", 0))
                msg = payload.get("message", "Час вийшов")
                if delay > 0:
                    self.handle_timer(delay, msg)
                    return True, None
                else:
                    return False, "Помилка: вказано неправильний час"
            except Exception as e:
                print(f"Помилка таймера: {e}")
                return False, "Помилка таймера"
        elif action_type == "search_web":
            send_reply("Система", f"Шукаю в Інтернеті: {payload}...", "system")
            try:
                from duckduckgo_search import DDGS
                from token_juice import compress_context
                results = DDGS().text(payload, max_results=3)
                context = f"Результати пошуку для '{payload}':\n"
                for i, r in enumerate(results):
                    compressed_body = compress_context(r.get('body', ''))
                    context += f"{i+1}. {r.get('title', '')}: {compressed_body}\n"
                
                prompt = f"Користувач запитав: '{text}'.\n\nОсь результати пошуку в Інтернеті:\n{context}\n\nСпираючись на ці дані, дай користувачу коротку і зрозумілу відповідь українською мовою."
                send_reply("Система", "Формую відповідь...", "system")
                final_action, final_payload = process_command(prompt)
                
                if final_action == "text":
                    return True, final_payload
                elif final_action == "powershell":
                    execute_powershell(final_payload)
                    return True, "Завдання виконано"
            except Exception as e:
                print(f"Search error: {e}")
                return False, "Помилка пошуку в Інтернеті"
        elif action_type == "search_rag":
            send_reply("Система", f"Шукаю в документах: {payload}...", "system")
            try:
                from rag_manager import search_knowledge_base
                from token_juice import compress_context
                results = search_knowledge_base(payload, top_k=3)
                if not results:
                    return True, "Я не знайшов відповіді у ваших документах."
                    
                context = f"Знайдені фрагменти з документів для запиту '{payload}':\n"
                for i, r in enumerate(results):
                    compressed_text = compress_context(r['text'])
                    context += f"--- Файл: {r['source']} ---\n{compressed_text}\n"
                
                prompt = f"Користувач запитав: '{text}'.\n\nОсь інформація з локальної бази знань:\n{context}\n\nСпираючись ВИКЛЮЧНО на ці дані, дай користувачу коротку і зрозумілу відповідь українською мовою. Якщо даних недостатньо, так і скажи."
                send_reply("Система", "Формую відповідь...", "system")
                final_action, final_payload = process_command(prompt)
                
                if final_action == "text":
                    return True, final_payload
                elif final_action == "powershell":
                    execute_powershell(final_payload)
                    return True, "Виконую"
            except Exception as e:
                print(f"RAG error: {e}")
                return False, "Помилка роботи з базою знань"
        elif action_type == "audio_control":
            try:
                from audio_manager import set_device_volume, set_default_device
                sub_action = payload.get("sub_action")
                keyword = payload.get("device_keyword", "")
                if sub_action == "set_volume":
                    level = int(payload.get("level", 50))
                    success, msg = set_device_volume(keyword, level)
                elif sub_action == "set_device":
                    success, msg = set_default_device(keyword)
                else:
                    success, msg = False, "Невідома аудіо команда"
                return success, msg
            except Exception as e:
                print(f"Audio error: {e}")
                return False, f"Помилка аудіо: {e}"
        elif action_type == "media_control":
            try:
                from media_player import media_player_instance
                sub_action = payload.get("sub_action")
                target = payload.get("target")
                if sub_action == "play":
                    success, msg = media_player_instance.play(target=target)
                elif sub_action == "pause":
                    success, msg = media_player_instance.pause(target=target)
                elif sub_action == "stop":
                    success, msg = media_player_instance.stop()
                elif sub_action == "next":
                    success, msg = media_player_instance.next()
                elif sub_action == "prev":
                    success, msg = media_player_instance.prev()
                elif sub_action == "set_volume":
                    level = int(payload.get("level", 50))
                    success, msg = media_player_instance.set_volume(level)
                elif sub_action == "download":
                    query = payload.get("query", "")
                    download_permanently = payload.get("permanently", False)
                    media_player_instance.download_and_play(query, download_only=download_permanently)
                    return True, f"Шукаю та завантажую '{query}'..."
                else:
                    success, msg = False, "Невідома медіа-команда"
                return success, msg
            except Exception as e:
                print(f"Media error: {e}")
                return False, f"Помилка медіа-плеєра: {e}"
        return False, None

    def process_text_input(self, text, skip_chat_callback=False, reply_callback=None):
        """Called directly from GUI text box or hotkey/voice or Telegram."""
        self.set_hud_state("thinking")
        
        def send_reply(sender, content, msg_type="q"):
            if self.chat_callback and not (skip_chat_callback and sender == "Ви"):
                self.chat_callback(sender, content, msg_type)
            if reply_callback:
                reply_callback(content)
        
        if self.chat_callback and not skip_chat_callback:
            self.chat_callback("Ви", text, "user")
        
        if text.strip() in ["стоп", "зупинись", "зупинити", "stop", "зупини"]:
            self.stop_current_task()
            send_reply("Система", "Дію зупинено.", "system")
            self.set_hud_state("sleeping")
            return
            
        save_phrases = ["запам'ятай", "запомни", "збережи", "запам'ятай команду", "запомни команду"]
        if any(text.strip() == phrase or text.strip().startswith(phrase + " ") for phrase in save_phrases):
            if self.last_executed and self.last_executed["action_type"] not in ["text", "change_name", "python_skill"]:
                from ai_agent import memorize_command
                print("[-] Спроба зберегти останню команду...")
                if memorize_command(self.last_executed["text"], self.last_executed["action_type"], self.last_executed["payload"]):
                    send_reply("К'ю", "Команду успішно збережено", "q")
                    speak("Команду успішно збережено")
                else:
                    send_reply("К'ю", "Помилка збереження команди", "q")
                    speak("Помилка збереження команди")
            else:
                send_reply("К'ю", "Немає придатної команди для збереження", "q")
                speak("Немає придатної команди для збереження")
            self.set_hud_state("sleeping")
            return

        sub_commands = self._split_commands(text)
        
        if len(sub_commands) > 1:
            send_reply("Система", f"Виконую кілька дій ({len(sub_commands)})...", "system")
            all_success = True
            replies = []
            
            for i, sub_cmd in enumerate(sub_commands):
                print(f"[-] Виконання підкоманди {i+1}/{len(sub_commands)}: '{sub_cmd}'")
                if i > 0:
                    time.sleep(0.5)
                
                action_type, payload = process_command(sub_cmd)
                success, reply_msg = self._execute_single_action(sub_cmd, action_type, payload, send_reply)
                if not success:
                    all_success = False
                if reply_msg:
                    replies.append(reply_msg)
            
            if replies:
                unique_replies = []
                for r in replies:
                    if r not in unique_replies:
                        unique_replies.append(r)
                
                final_reply = " та ".join(unique_replies)
                send_reply("К'ю", final_reply, "q")
                speak(final_reply)
            else:
                status_str = "Всі дії виконано" if all_success else "Деякі дії виконано з помилками"
                send_reply("К'ю", status_str, "q")
                speak(status_str)
        else:
            send_reply("Система", "Обробка запиту...", "system")
            print(f"[-] Обробка: '{text}'")
            action_type, payload = process_command(text)
            success, reply_msg = self._execute_single_action(text, action_type, payload, send_reply)
            if reply_msg:
                send_reply("К'ю", reply_msg, "q")
                speak(reply_msg)
        self.set_hud_state("sleeping")

    def handle_timer(self, delay, message):
        def _trigger():
            if self.chat_callback: self.chat_callback("К'ю", f"⏰ Нагадування: {message}", "q")
            speak(message)
            if self.telegram_manager:
                self.telegram_manager.broadcast(f"⏰ Нагадування: {message}")
        threading.Timer(delay, _trigger).start()
        
        if delay >= 60:
            m = delay // 60
            s = delay % 60
            time_str = f"{m} хв" + (f" {s} сек" if s else "")
        else:
            time_str = f"{delay} сек"
            
        if self.chat_callback: self.chat_callback("К'ю", f"Таймер встановлено на {time_str}", "q")
        speak(f"Таймер встановлено на {time_str}")

    def listen_active(self):
        """Active listening triggered via GUI or hotkey."""
        self.direct_command_active = True
        self.set_hud_state("listening")
        self.play_sfx("activate")
        if self.chat_callback: 
            self.chat_callback("К'ю", "Слухаю...", "q")
        speak("Слухаю")

    def on_hotkey(self):
        """Called when system-wide shortcut is pressed."""
        self.listen_active()

    def start_alt_q_dictation(self):
        """Alt+Q key down: Start raw dictation recording."""
        if not self.is_running:
            return
        self.stop_current_task()
        self.alt_q_recording = True
        self.play_sfx("activate")
        self.stream_processor.start_raw_recording()
        
    def stop_alt_q_dictation(self):
        """Alt+Q key up: Stop raw dictation, transcribe, and type into active field."""
        if not self.alt_q_recording:
            return
        self.alt_q_recording = False
        self.play_sfx("deactivate")
        
        raw_audio = self.stream_processor.stop_raw_recording()
        if len(raw_audio) == 0:
            return
            
        def _process():
            # Convert raw_audio to PCM for transcribing
            audio_int16 = (raw_audio * 32767).astype(np.int16)
            audio_bytes = audio_int16.tobytes()
            audio_data = sr.AudioData(audio_bytes, 16000, 2)
            
            text = self.transcribe_audio(audio_data, raw_audio).strip()
            if text:
                print(f"[Диктування Alt+Q] Розпізнано: {text}")
                import keyboard
                keyboard.write(text)
        
        threading.Thread(target=_process, daemon=True).start()

    def on_ctrl_alt_q(self):
        """Ctrl+Alt+Q pressed: Force vision screenshot + voice query."""
        if not self.is_running:
            return
        self.stop_current_task()
        self.force_vision_active = True
        self.listen_active()

    def start(self):
        if self.is_running: 
            return
        self.is_running = True
        self.config = load_config()
        
        # Configure speech threshold, mic gain, and silence timeout from settings
        self.stream_processor.speech_threshold = float(self.config.get("speech_threshold", 0.25))
        self.stream_processor.mic_gain = float(self.config.get("mic_gain", 5.0))
        self.stream_processor.silence_timeout = float(self.config.get("pause_threshold", 0.8))
        self.stream_processor.silence_limit = int(self.stream_processor.sample_rate * self.stream_processor.silence_timeout)
        
        # Parse input device using robust name matching
        device_str = self.config.get("input_device", "default")
        device_index = resolve_device_index(device_str, is_input=True)
                
        # Start VAD audio processing
        self.stream_processor.set_device(device_index)
        self.stream_processor.start()
        
        # Start screen memory loop
        try:
            from screen_memory import screen_memory_instance
            screen_memory_instance.start()
        except Exception as e:
            print(f"Error starting screen memory: {e}")
            
        # Start plugin manager watcher
        try:
            import plugin_manager
            plugin_manager.start_watcher()
        except Exception as e:
            print(f"Error starting plugin watcher: {e}")
        
        # Load Whisper if local_whisper is selected
        if self.config.get("stt_engine", "google") == "local_whisper":
            self._init_whisper()
        
        # Hook hotkeys and events
        try: 
            keyboard.unhook_all()
        except: 
            pass

        hk = self.config.get("hotkey", "ctrl+shift+q")
        try:
            keyboard.add_hotkey(hk, self.on_hotkey)
        except Exception as e:
            print("Не вдалося встановити головну гарячу клавішу.")

        try:
            keyboard.add_hotkey("ctrl+alt+q", self.on_ctrl_alt_q)
        except Exception as e:
            print("Не вдалося встановити гарячу клавішу Ctrl+Alt+Q.")

        def on_key_event(event):
            if event.name == 'q':
                if event.event_type == keyboard.KEY_DOWN:
                    if keyboard.is_pressed('alt') and not keyboard.is_pressed('ctrl') and not self.alt_q_recording:
                        self.start_alt_q_dictation()
                elif event.event_type == keyboard.KEY_UP:
                    if self.alt_q_recording:
                        self.stop_alt_q_dictation()

        try:
            keyboard.hook(on_key_event)
        except Exception as e:
            print(f"Помилка реєстрації hook клавіатури: {e}")

        # Start Telegram Bot if enabled
        if self.config.get("telegram_enabled") and self.config.get("telegram_token"):
            try:
                from telegram_bot import TelegramBotManager
                if not self.telegram_manager:
                    self.telegram_manager = TelegramBotManager(self)
                self.telegram_manager.start()
            except Exception as e:
                print(f"[Помилка Telegram] Не вдалося запустити бота: {e}")

    def stop(self):
        self.is_running = False
        
        # Stop screen memory loop
        try:
            from screen_memory import screen_memory_instance
            screen_memory_instance.stop()
        except Exception as e:
            print(f"Error stopping screen memory: {e}")
            
        # Stop plugin manager watcher
        try:
            import plugin_manager
            plugin_manager.stop_watcher()
        except Exception as e:
            print(f"Error stopping plugin watcher: {e}")
            
        # Stop VAD audio stream
        self.stream_processor.stop()
        
        if self.follow_up_timer:
            self.follow_up_timer.cancel()
            
        try: 
            keyboard.unhook_all()
        except: 
            pass

        if self.telegram_manager:
            try:
                self.telegram_manager.stop()
            except Exception as e:
                print(f"[Помилка Telegram] Не вдалося зупинити бота: {e}")
            self.telegram_manager = None
