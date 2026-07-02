import os
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')
keywords = ['copy', 'cp ', 'shutil', 'clone', 'plugins', 'science', 'android', 'firebase', 'devtools']
for base in [r'C:\Users\Ілля\.gemini\antigravity\brain', r'C:\Users\Ілля\.gemini\antigravity-ide\brain']:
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
                        if any(k in line.lower() for k in keywords):
                            try:
                                d = json.loads(line)
                                for tc in d.get('tool_calls', []):
                                    name = tc.get('name')
                                    args = tc.get('args', {})
                                    cmd = args.get('CommandLine', '') or args.get('TargetFile', '') or args.get('AbsolutePath', '') or args.get('Target', '')
                                    if any(k in str(cmd).lower() for k in keywords):
                                        print(f"[{folder}] Line {line_num}: {name} -> {cmd}")
                            except Exception as e:
                                pass
            except Exception as e:
                print(f"Error reading {tp}: {e}")
