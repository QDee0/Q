with open("templates/gui.html", "r", encoding="utf-8") as f:
    lines = f.readlines()
for i, line in enumerate(lines):
    if "function loadMods" in line or "function toggleMod" in line:
        print(f"{i+1}: {line.strip()}")
