import json
import os

transcript_path = r"C:\Users\Ілля\.gemini\antigravity-ide\brain\f0b862a3-0671-4d41-8b16-7d7036b19d09\.system_generated\logs\transcript_full.jsonl"
output_path_prefix = r"C:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\scratch\q_server_opt_"

if not os.path.exists(transcript_path):
    print("Transcript not found at", transcript_path)
    exit(1)

with open(transcript_path, "r", encoding="utf-8") as f:
    for idx, line in enumerate(f):
        if "q_server.py" in line and ("write_to_file" in line or "replace_file_content" in line or "multi_replace" in line):
            try:
                data = json.loads(line)
                step_idx = data.get("step_index")
                tool_calls = data.get("tool_calls", [])
                for tc_idx, tc in enumerate(tool_calls):
                    tool_name = tc.get("name")
                    args = tc.get("args", {})
                    target = args.get("TargetFile", "")
                    if "q_server.py" in target:
                        content = args.get("CodeContent", "") or args.get("ReplacementContent", "")
                        if content:
                            out_file = f"{output_path_prefix}{step_idx}_{tool_name}_{tc_idx}.py"
                            with open(out_file, "w", encoding="utf-8") as out:
                                out.write(content)
                            print(f"Extracted q_server.py to {out_file} at Step {step_idx}")
            except Exception as e:
                pass
