import os
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')
urls = [
    "mascot-speech-demo",
    "last30days-skill",
    "supervision",
    "tolaria",
    "goose",
    "jarvis"
]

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
                        for url in urls:
                            if url in line:
                                try:
                                    data = json.loads(line)
                                    content = data.get("content", "")
                                    tool_calls = data.get("tool_calls", [])
                                    if tool_calls:
                                        for tc in tool_calls:
                                            args = tc.get("args", {})
                                            args_str = json.dumps(args, ensure_ascii=False)
                                            if url in args_str:
                                                out_lines.append(f"[{folder}] Line {line_num}: Tool {tc.get('name')} args contains {url}")
                                    else:
                                        if any(x in content.lower() for x in ["copy", "cp", "clone", "запозич", "копіюва", "http"]):
                                            out_lines.append(f"[{folder}] Line {line_num}: Text contains {url}: {content[:150]}")
                                except Exception:
                                    pass
            except Exception:
                pass

with open(r"c:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\scratch\url_search_results.txt", "w", encoding="utf-8") as out:
    for line in out_lines:
        out.write(line + "\n")

print(f"Done! Written {len(out_lines)} lines.")
