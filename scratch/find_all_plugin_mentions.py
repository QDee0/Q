import os
import json
import sys

plugin_keywords = ['science', 'android', 'firebase', 'devtools', 'modern-web', 'antigravity-sdk', 'plugins']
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
                        if any(pk in line.lower() for pk in plugin_keywords):
                            try:
                                data = json.loads(line)
                                content = data.get("content", "")
                                tool_calls = data.get("tool_calls", [])
                                if tool_calls:
                                    for tc in tool_calls:
                                        name = tc.get("name")
                                        args = tc.get("args", {})
                                        args_str = json.dumps(args, ensure_ascii=False)
                                        if any(pk in args_str.lower() for pk in plugin_keywords):
                                            out_lines.append(f"[{folder}] Line {line_num}: Tool {name} args={args_str[:300]}")
                                else:
                                    if any(k in content.lower() for k in ["copy", "cp", "clone", "запозич", "копіюва"]):
                                        out_lines.append(f"[{folder}] Line {line_num}: Text mentions plugins and copy: {content[:200]}")
                            except Exception as e:
                                pass
            except Exception as e:
                pass

with open(r"c:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\scratch\plugin_mentions.txt", "w", encoding="utf-8") as out:
    for line in out_lines:
        out.write(line + "\n")

print(f"Done! Written {len(out_lines)} lines.")
