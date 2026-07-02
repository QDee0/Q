# План архітектури: Двокомпонентний Q-Brain з Portable Ollama Manager (v4.7)

Цей план передбачає повну інтеграцію локального розмовного ШІ (**Q-Brain Talk**) з автоматичним розгортанням портативної (portable) версії **Ollama** безпосередньо всередині робочого каталогу К'ю.

---

## 📐 Архітектура "Ollama Portable" та конфігурація ПК

Ваш ПК (процесор **Intel Core i5-12400F** та **32 ГБ DDR4 3600MHz RAM**) має чудову продуктивність процесора. Оскільки відеокарта **AMD RX 580** базується на архітектурі Polaris (яка офіційно не підтримується ROCm під Windows), Ollama буде виконувати обчислення на **CPU з AVX2**.

Завдяки великому обсягу швидкої оперативної пам'яті (32 ГБ), легкі моделі (наприклад, **`qwen2.5:0.5b-instruct`** або **`qwen2.5:1.5b-instruct`**) будуть генерувати текст миттєво (20-40 токенів/сек).

### Схема ізоляції моделей
Всі бінарні файли та моделі зберігатимуться локально у вашій папці проекту:
`voice_assistant/models/ollama/`
* `ollama.exe` — портативний запуск сервера.
* `models_cache/` — директорія зберігання моделей (замість стандартного `C:\Users\Ілля\.ollama`).

При перенесенні папки проекту на будь-який інший комп'ютер Windows, ШІ запуститься автоматично без додаткових інсталяцій.

---

## Proposed Changes

### 1. Модуль керування портативною Ollama
#### [NEW] [ollama_manager.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/ollama_manager.py)
* Реалізує автоматичне скачування портативної версії `ollama.exe` (з офіційного релізу GitHub) у разі її відсутності.
* Керує запуском локального сервера Ollama у фоні через `subprocess.Popen` зі встановленням локальних змінних оточення:
  - `OLLAMA_HOST=127.0.0.1:11434`
  - `OLLAMA_MODELS=models/ollama/models_cache`
* Забезпечує API-запити на завантаження моделей (`pull`) та перевірку статусу працездатності сервера.

### 2. Оновлення конфігураційного файлу
#### [MODIFY] [config.json](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/config.json)
* Додавання налаштувань для локального розмовного ШІ:
  - `"ollama_model": "qwen2.5:1.5b-instruct"`
  - `"ollama_portable_enabled": true`

### 3. Автоматичний конвеєр фонового навчання
#### [NEW] [prompt_generator.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/scratch/ai_trainer/prompt_generator.py)
#### [NEW] [teacher_collector.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/scratch/ai_trainer/teacher_collector.py)
#### [NEW] [consensus_builder.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/scratch/ai_trainer/consensus_builder.py)
* Інфраструктура збору відповідей від вчителів (GPT/Gemini/Grok) для нашого датасету.

### 4. Інтеграція в інтерфейс
#### [MODIFY] [gui.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/gui.py)
* Додавання до панелі **Q-Brain** LED-індикатора статусу сервера Ollama (Червоний: Вимкнено, Жовтий: Скачування моделі, Зелений: Сервер активний).
* Додавання кнопки **«Запустити локальний сервер Ollama»**.

### 5. Інтеграція в ядро асистента
#### [MODIFY] [ai_agent.py](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/ai_agent.py)
* Якщо локальний класифікатор визначає запит як "розмовний/діалог" (індекс команди 0), запит автоматично перенаправляється на локальний сервер Ollama.

---

## Verification Plan

### Automated Tests
* Перевірити збірку коду:
  `python -m py_compile ollama_manager.py gui.py ai_agent.py`

### Manual Verification
1. Перейменувати тимчасово глобальну Ollama (якщо є), щоб перевірити автоматичне скачування портативної версії.
2. Запустити К'ю, перейти на вкладку «Пам'ять» та натиснути «Запустити локальний сервер Ollama». Переконатися, що бінарник завантажився та запустився.
3. Надіслати запит: *"Привіт, хто ти?"*, переконатися, що відповідь згенерована локальною моделлю Qwen.
