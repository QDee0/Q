with open("templates/gui.html", "r", encoding="utf-8") as f:
    lines = f.readlines()
for i, line in enumerate(lines):
    if "list-container" in line:
        print(f"Line {i+1}: {line.strip()}")
