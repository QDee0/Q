import os
import json
import datetime

src_dirs = [
    r"C:\Users\Ілля\.gemini\antigravity\brain",
    r"C:\Users\Ілля\.gemini\antigravity-ide\brain"
]

dest_file = r"c:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\history\comprehensive_development_log.md"

sessions_data = []

# Gather raw session logs
for base in src_dirs:
    if not os.path.exists(base):
        continue
    for folder in os.listdir(base):
        folder_path = os.path.join(base, folder)
        if not os.path.isdir(folder_path):
            continue
        
        tp = os.path.join(folder_path, '.system_generated', 'logs', 'transcript.jsonl')
        if os.path.exists(tp):
            session_time = None
            user_inputs = []
            file_changes = set()
            commands_run = []
            
            # Read creation time if possible
            try:
                stat = os.stat(tp)
                session_time = datetime.datetime.fromtimestamp(stat.st_mtime)
            except Exception:
                session_time = datetime.datetime.min
                
            try:
                with open(tp, 'r', encoding='utf-8', errors='ignore') as f:
                    for line in f:
                        try:
                            data = json.loads(line)
                            
                            # Extract session starting time from step timestamp if available
                            t_str = data.get("timestamp") or data.get("created_at") or data.get("completed_at")
                            if t_str and session_time == datetime.datetime.min:
                                try:
                                    session_time = datetime.datetime.fromisoformat(t_str.replace("Z", "+00:00"))
                                except Exception:
                                    pass
                                    
                            # User input extraction
                            if data.get("source") == "USER_EXPLICIT" or data.get("type") == "USER_INPUT":
                                content = data.get("content", "").strip()
                                if content and content not in user_inputs:
                                    user_inputs.append(content)
                                    
                            # Tool calls (file changes and commands)
                            tool_calls = data.get("tool_calls", [])
                            for tc in tool_calls:
                                name = tc.get("name")
                                args = tc.get("args", {})
                                
                                # File writes and replacements
                                if name in ["write_to_file", "replace_file_content", "multi_replace_file_content"]:
                                    tf = args.get("TargetFile") or args.get("AbsolutePath")
                                    if tf:
                                        tf = tf.strip('"\'')
                                        basename = os.path.basename(tf)
                                        # Only track code files in voice_assistant folder
                                        if "voice_assistant" in tf.lower() and basename.endswith((".py", ".json", ".html", ".bat")):
                                            file_changes.add(basename)
                                            
                                # Command execution
                                elif name == "run_command":
                                    cmd = args.get("CommandLine", "")
                                    if cmd and cmd not in commands_run:
                                        commands_run.append(cmd)
                        except Exception:
                            pass
            except Exception:
                pass
            
            if user_inputs or file_changes or commands_run:
                sessions_data.append({
                    "id": folder,
                    "time": session_time or datetime.datetime.min,
                    "user_inputs": user_inputs,
                    "file_changes": list(file_changes),
                    "commands_run": commands_run
                })

# Sort sessions chronologically
sessions_data.sort(key=lambda x: x["time"])

# Format output as markdown
md_content = []
md_content.append("# 📖 Всеохоплюючий журнал проектування та розробки Q Assistant")
md_content.append(f"Цей документ згенеровано автоматично {datetime.date.today().strftime('%d %B %Y')} р. Він містить хронологічний літопис усіх сеансів розробки, запитів користувача, змінених файлів та запущених команд.")
md_content.append("")
md_content.append("---")
md_content.append("")

for idx, session in enumerate(sessions_data, 1):
    time_str = session["time"].strftime("%d.%m.%Y %H:%M:%S") if session["time"] != datetime.datetime.min else "Невідомий час"
    md_content.append(f"## 📅 Сесія №{idx} (ID: `{session['id']}`)")
    md_content.append(f"* **Час сесії (приблизно):** {time_str}")
    md_content.append("")
    
    md_content.append("### 💬 Запити користувача:")
    if session["user_inputs"]:
        for ui in session["user_inputs"]:
            # Clean up formatting, replace triple backticks inside code quotes if needed
            ui_clean = ui.replace("\n", "\n  > ")
            md_content.append(f"- > {ui_clean}")
    else:
        md_content.append("*Немає прямих текстових запитів (можливо, продовження таски)*")
    md_content.append("")
    
    md_content.append("### 🛠️ Змінені/створені робочі файли:")
    if session["file_changes"]:
        for fc in sorted(session["file_changes"]):
            md_content.append(f"- `[{fc}](file:///c:/Users/Ілля/.gemini/antigravity-ide/scratch/voice_assistant/{fc})`")
    else:
        md_content.append("*Жодних файлів коду не було змінено*")
    md_content.append("")
    
    md_content.append("### 🖥️ Ключові команди терміналу:")
    if session["commands_run"]:
        for cmd in session["commands_run"][:15]: # Cap at 15 to avoid bloat
            md_content.append(f"- `{cmd}`")
        if len(session["commands_run"]) > 15:
            md_content.append(f"- *...та ще {len(session['commands_run']) - 15} команд*")
    else:
        md_content.append("*Команди не запускалися*")
    
    md_content.append("")
    md_content.append("---")
    md_content.append("")

with open(dest_file, "w", encoding="utf-8") as out:
    out.write("\n".join(md_content))

print(f"Compilation complete! Structured {len(sessions_data)} sessions into comprehensive_development_log.md")
