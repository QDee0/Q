import os

with open("gui.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
    
for idx, line in enumerate(lines):
    if "def setup_info_frame" in line:
        print(f"Line {idx+1}: {line.strip()}")
        # print subsequent lines
        for j in range(idx+1, min(idx+100, len(lines))):
            print(f"  {j+1}: {lines[j].rstrip()}")
        break
