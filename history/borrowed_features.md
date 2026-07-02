# 🔌 Запозичені функції та інтеграції в Q Assistant

У цьому файлі описано рішення, архітектурні концепції та бібліотеки, які були запозичені з відомих open-source репозиторіїв та інтегровані в асистента Q.

---

### 1. [mascot-speech-demo](https://github.com/mascotbot-templates/mascot-speech-demo)
* **Запозичені концепції:**
  * **Асинхронна черга відтворення (Async TTS Queue):** Генерація тексту та аудіо пореченнєво, відтворення починається відразу після надходження перших байтів PCM-потоку (мінімізація затримки).
  * **Barge-in (перебивання голосом):** Моментальне очищення черги відтворення та замовкання К'ю, коли Silero VAD фіксує початок мовлення користувача.
* **Реалізація в коді К'ю:**
  * [tts_engine.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/tts_engine.py) — черга відтворення та генерація звуку пореченнєво.
  * [main.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/main.py) — обробка перебивання мовлення в циклі запису мікрофона.

### 2. [last30days-skill](https://github.com/mvanhorn/last30days-skill)
* **Запозичені концепції:**
  * **Стиснення контексту (TokenJuice):** Попередня обробка великих текстів (веб-сторінок, логів, відповідей RAG), очищення від тегів, дублікатів рядків та скорочення довгих URL-адрес для економії токенів у вікні контексту LLM.
* **Реалізація в коді К'ю:**
  * [token_juice.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/token_juice.py) — функція `compress_context`.
  * [main.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/main.py) — інтеграція з очищенням результатів пошуку.

### 3. [supervision](https://github.com/roboflow/supervision)
* **Запозичені концепції:**
  * **Анотування екрана (Screen Annotator):** Графічне виділення меж та координат активних вікон Windows на знімку екрана за допомогою рамкових анотаторів. Це дозволяє мультимодальній LLM (Gemini Vision) бачити точні координати для кліків та взаємодії.
* **Реалізація в коді К'ю:**
  * [screen_annotator.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/screen_annotator.py) — використання бібліотеки `supervision as sv` (`sv.Detections`, `sv.BoundingBoxAnnotator`, `sv.LabelAnnotator`) разом із `pyautogui` та `opencv`.

### 4. [tolaria](https://github.com/refactoringhq/tolaria)
* **Запозичені концепції:**
  * **Локальний Git-first RAG (база знань):** Робота з базою знань у форматі локальної папки з Markdown-файлами (`.md`) із автоматичним комітом будь-яких змін до локального Git-репозиторію для збереження повної історії та можливості синхронізації.
* **Реалізація в коді К'ю:**
  * [rag_manager.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/rag_manager.py) — індексування `.md` файлів та автоматичне виконання команд `git init`/`git add`/`git commit` при оновленні чи видаленні файлів.

### 5. [goose](https://github.com/aaif-goose/goose)
* **Запозичені концепції:**
  * **Гаряче перезавантаження плагінів (Hot-Reload) та LLM перемикач:** Можливість додавати нові системні функції (скілли) "на льоту" через автоперезавантаження Python-модулів та динамічне оновлення системного промпту, а також зручне перемикання між локальними (Ollama) та хмарними LLM-сервісами.
* **Реалізація в коді К'ю:**
  * [plugin_manager.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/plugin_manager.py) — відстеження змін у `dynamic_skills.py` та папці `plugins/`, автоперезавантаження через `importlib.reload` та автоматичний парсинг docstrings для `ai_agent.py`.
  * [gui.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/gui.py) — інтерфейс зміни провайдерів та моделей.

### 6. [jarvis](https://github.com/isair/jarvis)
* **Запозичені концепції:**
  * **Режим "Третя особа в кімнаті" (Third Person in the Room):** Фоновий запис кільцевого аудіобуфера розмов у кімнаті. Коли користувач звертається до асистента, буфер транскрибується для надання LLM контексту попереднього обговорення.
* **Реалізація в коді К'ю:**
  * [audio_stream_processor.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/audio_stream_processor.py) — фонове накопичення фреймів аудіо у буфер тривалістю 35-45 секунд.
  * [main.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/main.py) — злиття транскрипції фону з основним запитом при тригері.
