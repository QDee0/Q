# Інтеграційний план розробки Q Assistant (К'ю) — Фаза 3: Преміальний GUI, Хмара та Інтеграція акаунтів (Q Cloud)

Цей документ описує детальний план проектування та реалізації третьої фази голосового та візуального асистента **К'ю (Q Assistant)**. Основна мета — вивести взаємодію з користувачем на рівень преміальних десктопних додатків та забезпечити віддалене керування комп'ютером за допомогою веб-інтерфейсу на FastAPI.

---

## 🏗️ Архітектура К'ю у Фазі 3 (Client-Server Split)

У Фазі 3 асистент розділяється на дві частини для забезпечення віддаленого доступу та масштабованості:

```mermaid
graph TD
    subgraph Client System (PC Windows)
        A[Q Daemon: q_daemon.py] -->|1. Виконує локальні команди| B[ОС Windows / PowerShell / Python]
        A -->|2. Запис звуку та скріншотів| C[Silero VAD / Screen Capture]
        D[HUD Widget: hud_widget.py] <-->|3. Локальна взаємодія| A
    end
    
    subgraph Web App / Cloud Server
        E[FastAPI Web Server: q_server.py] <-->|4. WebSocket Connection| A
        F[Мобільний телефон / Браузер] <-->|5. HTTP / WS / Web UI| E
        E -->|6. LLM: Gemini / Grok / Ollama| G[ШІ Моделі]
    end
```

---

## 📊 Покрокова дорожня карта (Фаза 3)

### 1. Інтерактивний HUD-віджет (Heads-Up Display)
* **[Крок 24.1]** Створення безрамкового прозорого вікна `hud_widget.py` на базі `CTkToplevel` (Always on Top, можливість перетягування мишкою).
* **[Крок 24.2]** Малювання преміального аудіо-візуалізатора (синусоїдальна хвиля на `tk.Canvas` з анімацією коливання):
  * *Sleeping* — тонка пряма лінія;
  * *Listening* — низькоамплітудна жива хвиля;
  * *Thinking* — кругова або плавна зміна фази;
  * *Speaking* — високоамплітудна хвиля, синхронізована за таймером.
* **[Крок 24.3]** Створення спливаючих бульбашок відповідей (Notification Bubbles), які з'являються поруч із HUD-віджетом та плавно зникають через 5 секунд.

### 2. Стиснення контексту (TokenJuice)
* **[Крок 25.1]** Створення модуля `token_juice.py` для очищення системних логів, консольних виводів та файлів бази знань перед відправкою до LLM:
  * Видалення повторюваних рядків (наприклад, дублікати варнінгів докера).
  * HTML/XML очищення (видалення непотрібних тегів).
  * Скорочення довгих URL-адрес до вигляду `<domain>...`.
* **[Крок 25.2]** Інтеграція `token_juice.py` у `ai_agent.py` при формувому промпту та RAG-контексту.

### 3. Локальна база знань Obsidian-Style
* **[Крок 26.1]** Додавання підтримки `.md` (Markdown) файлів до `rag_manager.py`.
* **[Крок 26.2]** Реалізація автоматичного відстеження версій через локальний Git:
  * При створенні/редагуванні файлів у `knowledge_base/` автоматично виконується: `git init`, `git add .` та `git commit -m "Auto commit: <filename> updated"`.
  * Реалізація стійкого до помилок виконання (якщо Git відсутній у PATH, операція пропускається без збоїв асистента).

### 4. Інтеграція акаунтів (Gmail, Discord, Steam)
* **[Крок 27.1]** Створення `integrations_manager.py`:
  * **Gmail**: надсилання швидких листів через `smtplib` (SSL/TLS) та отримання кількості непрочитаних через `imaplib`.
  * **Discord**: надсилання системних звітів/скріншотів через Webhook.
  * **Steam**: керування налаштуваннями запуску та локальними шляхами ігор.
* **[Крок 27.2]** Створення нової вкладки **"🔑 Інтеграції"** у `gui.py` для зручного введення облікових даних користувача.

### 5. Перехід на Клієнт-Сервер FastAPI (Q Cloud)
* **[Крок 28.1]** Створення веб-сервера `q_server.py` на базі FastAPI. Сервер:
  * Обробляє сесії користувачів;
  * Тримає активний WebSocket-канал з локальним демоном;
  * Направляє запити до LLM та надсилає системні команди демону.
* **[Крок 28.2]** Створення `q_daemon.py` — локального фонового клієнта, який підключається по WebSocket до `q_server.py`, транслює звук, робить скріншоти та виконує PowerShell/Python скрипти локально на ПК.

### 6. Преміальний Веб-інтерфейс (FastAPI UI)
* **[Крок 29.1]** Створення `templates/index.html` — адаптивного сучасного UI у стилі Glassmorphism (HTML, Vanilla CSS, JS).
* **[Крок 29.2]** Реалізація функцій: віддалений перегляд скріншоту робочого столу, статус системи, історія чату, швидкі кнопки (Power Off, Play/Pause Music, Lock PC).

---

## 📂 Пропоновані зміни по файлах

### [NEW] [hud_widget.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/hud_widget.py)
* Створення класу `HUDWidget`, що відображає напівпрозору інтерактивну сферу з анімацією звукової хвилі.

### [NEW] [token_juice.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/token_juice.py)
* Методи `compress_logs(text)`, `clean_html(text)`, `shorten_urls(text)`.

### [NEW] [integrations_manager.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/integrations_manager.py)
* SMTP/IMAP клієнт для Gmail, Discord Webhook клієнт.

### [NEW] [q_server.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/q_server.py)
* FastAPI сервер для віддаленого керування, маршрути WebSocket, збереження історії чату.

### [NEW] [q_daemon.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/q_daemon.py)
* Локальний WebSocket клієнт, що слухає серверні RPC-команди та транслює VAD-аудіо.

### [NEW] [index.html](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/templates/index.html)
* Фронтенд веб-інтерфейсу з Glassmorphism дизайном.

### [MODIFY] [rag_manager.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/rag_manager.py)
* Додати парсинг `.md` файлів та викликати `git` версіонування при додаванні/видаленні.

### [MODIFY] [gui.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/gui.py)
* Додати вкладку "🔑 Інтеграції" (налаштування SMTP Gmail, Webhook Discord) та додати кнопку "HUD-віджет" для запуску/приховання віджета.

### [MODIFY] [main.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/main.py)
* Інтеграція нових модулів, запуск WebSocket сервера або клієнта в залежності від режиму.

---

## 🛡️ План верифікації

### Автоматичні тести
- Валідація синтаксису та компіляції всіх нових та модифікованих файлів:
  ```bash
  python -c "import main; import ai_agent; import hud_widget; import token_juice; import integrations_manager; import q_server; import q_daemon; print('Compilation validated successfully!')"
  ```

### Мануальна перевірка
1. **Перевірка HUD-віджета:** Натиснути кнопку HUD у додатку — перевірити появу безрамкової плаваючої сфери та анімацію хвилі при зміні стану (Listening/Thinking/Speaking).
2. **Перевірка інтеграцій:** Надіслати тестове повідомлення в Discord Webhook через GUI та перевірити пошту на наявність нових листів Gmail.
3. **Перевірка FastAPI Web UI:** Запустити `q_server.py`, зайти з телефону або іншого пристрою в локальній мережі на `http://<ip-адреса>:8000` — перевірити відображення чату та роботу віддаленого запуску команд.
