import json
import sys

def main():
    path = r'C:\Users\Ілля\.gemini\antigravity-ide\brain\f0b862a3-0671-4d41-8b16-7d7036b19d09\.system_generated\logs\transcript.jsonl'
    try:
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line)
                step = data.get('step_index')
                if step and 1250 <= step <= 1310:
                    tool_calls = data.get('tool_calls', [])
                    for tc in tool_calls:
                        print(f"Step {step}: Tool={tc.get('name')}")
                        args = tc.get('args', {})
                        for k, v in args.items():
                            if k in ['CommandLine', 'TargetFile', 'Instruction']:
                                print(f"  {k}: {v}")
                            if k == 'ReplacementContent':
                                print("  ReplacementContent Preview:", v[:400] + "...")
                            if k == 'ReplacementChunks':
                                for chunk in v:
                                    print("  Chunk Target:", chunk.get('TargetContent'))
                                    print("  Chunk Replacement Preview:", chunk.get('ReplacementContent')[:400] + "...")
    except Exception as e:
        print("Error:", e)

if __name__ == '__main__':
    main()
