with open("gui.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

for idx, line in enumerate(lines):
    if "class App" in line or "ctk.set_appearance_mode" in line or "ctk.set_default_color_theme" in line:
        print(f"Line {idx+1}: {line.strip()}")
        
print("\n--- Methods in App class ---")
for idx, line in enumerate(lines):
    if "def " in line and idx > 100:
        # Check if it's inside App class
        if line.startswith("    def "):
            print(f"Line {idx+1}: {line.strip()}")
