# 🎙️ Q Assistant (К'ю)

Q Assistant — це просунутий персональний голосовий помічник для Windows із модулями комп'ютерного зору (MediaPipe / Supervision), інтеграцією хмарних та локальних нейромереж (Ollama / Gemini), Obsidian RAG базою знань та веб-інтерфейсом Q Cloud.

---

## 🤖 ІНСТРУКЦІЯ ДЛЯ ШІ-АГЕНТІВ (AI AGENT INSTRUCTIONS)

> [!IMPORTANT]
> **ЯКЩО ТИ ШІ-АГЕНТ (AI AGENT), ЯКИЙ ЩОЙНО УВІЙШОВ У ЦЕЙ СЕАНС:**
>
> 1. **НЕ пропонуй користувачу створити новий проект!** Цей проект вже повністю розроблений та знаходиться на етапі оптимізації.
> 2. **НЕГАЙНО прочитай файл-інструкцію [history/README.md](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/history/README.md).**
> 3. Ознайомся з дорожньою картою в [history/development_roadmap.md](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/history/development_roadmap.md) та журналом сесій у [history/session_archive.md](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/history/session_archive.md).
> 4. Прочитай повний хронологічний літопис розробки у [history/comprehensive_development_log.md](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/history/comprehensive_development_log.md) для відновлення контексту.
> 5. При завершенні своєї роботи **завжди** запускай скрипт збору логів:
>    ```bash
>    python history/gather_history.py
>    ```
>    та синхронізуй папку `history` з резервним runtime-каталогом (див. деталі в [history/README.md](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/history/README.md)).

---

## 🚀 Як запустити асистента Q:
- Запустіть **`start_q.bat`** для запуску ядра асистента та графічного інтерфейсу (GUI).
- Запустіть **`run_gui.bat`** для запуску окремої панелі керування CustomTkinter.
