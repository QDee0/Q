import json
import os

transcript_path = r"C:\Users\Ілля\.gemini\antigravity-ide\brain\f0b862a3-0671-4d41-8b16-7d7036b19d09\.system_generated\logs\transcript_full.jsonl"

if not os.path.exists(transcript_path):
    print("Transcript not found")
    exit(1)

with open(transcript_path, "r", encoding="utf-8") as f:
    for idx, line in enumerate(f):
        if "q_server.py" in line:
            try:
                data = json.loads(line)
                step_idx = data.get("step_index")
                step_type = data.get("type")
                tool_calls = data.get("tool_calls", [])
                tc_names = [tc.get("name") for tc in tool_calls]
                print(f"Row {idx} | Step {step_idx} | Type {step_type} | Tools: {tc_names}")
            except Exception as e:
                pass
