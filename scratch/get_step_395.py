import json
import os

transcript_path = r"C:\Users\Ілля\.gemini\antigravity-ide\brain\f0b862a3-0671-4d41-8b16-7d7036b19d09\.system_generated\logs\transcript_full.jsonl"
output_path = r"C:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\scratch\step_395_details.txt"

if not os.path.exists(transcript_path):
    print("Transcript not found at", transcript_path)
    exit(1)

found = False
with open(transcript_path, "r", encoding="utf-8") as f:
    for idx, line in enumerate(f):
        # We need row 389 in transcript_full.jsonl
        # Let's search by checking if 'q_server.py' and 'q_daemon' are inside and step_index around 395
        try:
            data = json.loads(line)
            step_idx = data.get("step_index")
            if step_idx == 395:
                content = data.get("content", "")
                with open(output_path, "w", encoding="utf-8") as out:
                    out.write(content)
                print(f"Wrote Step 395 (Row {idx}) content to {output_path}")
                found = True
                break
        except Exception as e:
            pass

if not found:
    print("Step 395 not found by step_index, let's dump row 389 directly")
    with open(transcript_path, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            if idx == 389:
                try:
                    data = json.loads(line)
                    content = data.get("content", "")
                    with open(output_path, "w", encoding="utf-8") as out:
                        out.write(content)
                    print(f"Wrote row 389 content to {output_path}")
                    found = True
                except Exception as e:
                    print(f"Error parsing row 389: {e}")
                break
