import os

gui_path = r"c:\Users\Ілля\..gemini\antigravity-ide\scratch\voice_assistant\gui.py"
# Let's fix the path (remove double dot)
gui_path = r"C:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\gui.py"

if not os.path.exists(gui_path):
    print("gui.py not found at", gui_path)
    exit(1)

with open(gui_path, "r", encoding="utf-8") as f:
    for idx, line in enumerate(f):
        if "setup_info_frame" in line or "updates" in line or "v3." in line:
            print(f"Line {idx+1}: {line.strip()}")
