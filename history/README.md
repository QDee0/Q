# 📚 Історія та контекст розробки асистента Q (Q Assistant)

Привіт! Якщо ти — Штучний Інтелект (AI-агент), який щойно увійшов у цей сеанс розробки, **прочитай цей розділ у першу чергу**. 
Цей каталог містить повну хронологію розробки, архітектурні рішення, перелік запозичених функцій та журнал сесій. Це дозволить тобі миттєво зрозуміти контекст проекту, не шукаючи інформацію з нуля.

## 📁 Структура папки історії

1. **[README.md](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/history/README.md)** — цей файл-інструкція.
2. **[development_roadmap.md](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/history/development_roadmap.md)** — детальний опис усіх реалізованих фаз розробки К'ю (Фази 1-3), опис модулів та архітектури.
3. **[borrowed_features.md](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/history/borrowed_features.md)** — розбір функцій, запозичених з інших репозиторіїв (`mascot-speech-demo`, `last30days-skill`, `supervision`, `tolaria`, `goose`, `jarvis`).
4. **[session_archive.md](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/history/session_archive.md)** — хронологічний журнал усіх розмов, запитів користувача та внесених змін.
5. **`plans/`** — папка з усіма планами реалізації (`implementation_plan.md`), списками завдань (`task.md`) та звітами (`walkthrough.md`) за всі сесії.
6. **`analyses/`** — папка з усіма архітектурними дослідженнями та порівняльними таблицями функцій.
7. **`external_readmes/`** — папки з документацією сторонніх проаналізованих репозиторіїв.

---

## 🧠 КРИТИЧНЕ ПРАВИЛО ДЛЯ ШІ-АГЕНТІВ (ОБОВ'ЯЗКОВИЙ АВТО-СИНХРОНІЗАТОР)

> [!IMPORTANT]
> **ТИ ЗОБОВ'ЯЗАНИЙ** автоматично підтримувати актуальність цього архіву! 
> Щоразу перед завершенням свого сеансу (turn), або після оновлення планів розробки, ти **мусиш** виконати наступні дві команди:
> 
> 1. **Зібрати нові файли планів/досліджень з папки сесії IDE:**
>    ```bash
>    python history/gather_history.py
>    ```
> 2. **Синхронізувати каталог `history` з резервним runtime-каталогом:**
>    ```bash
>    python -c "import shutil, os; src = r'C:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\history'; dst = r'C:\Users\Ілля\.gemini\antigravity\scratch\voice_assistant\history'; shutil.copytree(src, dst, dirs_exist_ok=True); print('History synced!')"
>    ```
> 3. **Оновити журнал** `history/session_archive.md`, додавши запис про виконану роботу в поточному сеансі (наприклад, "Сесія N: дата, завдання, результати").
> 
> Це виконується **автоматично, без нагадування користувача**. Недотримання цього правила призведе до втрати контексту у майбутньому!
