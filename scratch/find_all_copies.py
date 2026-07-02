import os
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')
search_dirs = [
    r"C:\Users\Ілля\.gemini\antigravity\brain",
    r"C:\Users\Ілля\.gemini\antigravity-ide\brain"
]

out_lines = []

for base in search_dirs:
    if not os.path.exists(base):
        continue
    for folder in os.listdir(base):
        folder_path = os.path.join(base, folder)
        if not os.path.isdir(folder_path):
            continue
        tp = os.path.join(folder_path, '.system_generated', 'logs', 'transcript.jsonl')
        if os.path.exists(tp):
            try:
                with open(tp, 'r', encoding='utf-8', errors='ignore') as f:
                    for line_num, line in enumerate(f, 1):
                        if any(x in line.lower() for x in ['copy', 'shutil', 'cp ', 'xcopy', 'robocopy', 'clone', 'git']):
                            try:
                                data = json.loads(line)
                                tool_calls = data.get("tool_calls", [])
                                if tool_calls:
                                    for tc in tool_calls:
                                        name = tc.get("name")
                                        args = tc.get("args", {})
                                        cmd = str(args.get('CommandLine', '')) or str(args.get('TargetFile', '')) or str(args.get('AbsolutePath', '')) or str(args.get('Target', ''))
                                        if any(x in cmd.lower() for x in ['copy', 'shutil', 'cp ', 'xcopy', 'robocopy', 'clone', 'git']):
                                            out_lines.append(f"[{folder}] Line {line_num}: Tool {name} -> {cmd}")
                            except Exception:
                                pass
            except Exception:
                pass

with open(r"c:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\scratch\all_copy_operations.txt", "w", encoding="utf-8") as out:
    for line in out_lines:
        out.write(line + "\n")

print(f"Done! Written {len(out_lines)} lines.")
