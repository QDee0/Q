import json
import os

transcript_path = r"C:\Users\Ілля\.gemini\antigravity-ide\brain\f0b862a3-0671-4d41-8b16-7d7036b19d09\.system_generated\logs\transcript.jsonl"
output_path = r"C:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\scratch\transcript_search_results.txt"

if not os.path.exists(transcript_path):
    print("Transcript not found at", transcript_path)
    exit(1)

results = []

with open(transcript_path, "r", encoding="utf-8") as f:
    for idx, line in enumerate(f):
        # Look for delete operations or optimizations involving q_daemon or daemon
        if any(keyword in line for keyword in ["q_daemon", "Remove-Item", "daemon"]):
            try:
                data = json.loads(line)
                step_idx = data.get("step_index")
                step_type = data.get("type")
                content = str(data.get("content", ""))
                
                # Check tool calls
                tool_calls_str = ""
                tool_calls = data.get("tool_calls", [])
                if tool_calls:
                    tool_calls_str = " | Tool Calls: " + ", ".join([tc.get("name", "") for tc in tool_calls])
                
                results.append(f"Row {idx} | Step {step_idx} | Type {step_type}{tool_calls_str} | Snippet: {content[:200].strip()}...")
            except Exception as e:
                results.append(f"Row {idx} error parsing JSON: {e}")

with open(output_path, "w", encoding="utf-8") as out:
    for r in results:
        out.write(r + "\n")

print(f"Done. Wrote {len(results)} matches to {output_path}")
