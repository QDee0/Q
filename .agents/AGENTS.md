# AI Assistant Rules for Q Assistant Workspace

## Language & Communication Style
- Always output all responses, code comments, and technical plans in **Ukrainian** (українська мова).

## Help and Documentation Management
1. **Adding New Features to Help Tab ("Functions")**:
   - Whenever you implement a new feature or change significant behavior in Q Assistant, you MUST automatically and independently edit the `setup_info_frame` function in [gui.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/gui.py).
   - Add a brief bullet point describing the new feature to the relevant section (or add a new section if appropriate) inside the `sections` list.
   - Do this proactively, without asking the user.

2. **Changelog Management**:
   - Every 10 modifications or updates in Q, or when reaching a new minor/patch version, you must record all accumulated changes into the "📜 Журнал оновлень" (Changelog) tab inside `setup_info_frame` in [gui.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/gui.py).
   - Add a new collapsible frame description block at the top of the `updates` list in `setup_info_frame` containing version number, date, and description bullet points in Ukrainian.
   - Perform this update proactively without reminders.

3. **Session Cleanup & History Compilation**:
   - Before completing your turn or exiting, you MUST run:
     `python history/compile_full_log.py`
     and then:
     `python history/gather_history.py`
   - You MUST synchronize the entire `history/` folder of the workspace to the mirror backup path:
     `C:\Users\Ілля\.gemini\antigravity\scratch\voice_assistant\history`
   - Perform this update automatically and proactively, without asking the user.

4. **Voice Commands Synchronization**:
   - Whenever new voice commands are added or modified in Q Assistant, you MUST automatically and proactively document them in the `INFO_COMMANDS` list in [gui.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/gui.py).
   - Add them to the corresponding existing category or create a new category if necessary.
   - Do this automatically without asking the user.

## Development Process & Analysis
1. **Обов'язковий попередній глибокий аналіз та аудит**:
   - Перед внесенням будь-яких змін до коду, створенням планів впровадження, оновленням конфігурацій, або **коли користувач просить проаналізувати К'ю чи перевірити його на помилки/баги (та при будь-яких інших запитах на аналіз системи)**, ви ПОВИННІ провести повний глибокий і всебічний аналіз **усього робочого каталогу без винятків (усіх файлів та папок повністю, тобто всієї папки `voice_assistant`, без обмеження вибірковими фрагментами)**.
   - Ви ПОВИННІ детально проаналізувати всю історію розробки (доступну в каталозі `history/`, особливо скомпільований лог `comprehensive_development_log.md` та звіти попередніх сесій), щоб чітко розуміти логіку минулих рішень, деталі реалізації та архітектурні паттерни.
   - Цей глибокий аналіз є обов'язковим для запобігання регресіям, конфліктам коду, багам, витокам пам'яті та для забезпечення узгодженості стилю й логіки проекту.


2. **Збереження оптимізованої архітектури (Anti-Regression)**:
   - Під час налагодження, усунення багів або модифікації системи, ви повинні переконуватися, що зміни не повертають старі, неоптимальні рішення (наприклад, окремий демон `q_daemon.py` або подвійну WebSocket-петлю), які були прибрані з метою оптимізації продуктивності.
   - Завжди перевіряйте історію оптимізацій у `comprehensive_development_log.md` та `plans/`, щоб розуміти причини видалення або спрощення окремих компонентів.

