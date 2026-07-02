with open("gui.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
for i, line in enumerate(lines):
    if "INFO_SECTIONS = [" in line or "INFO_UPDATES = [" in line:
        print(f"Found {line.strip()} at line {i+1}")
        with open("scratch/gui_globals.txt", "w", encoding="utf-8") as out:
            for j in range(max(0, i-2), min(len(lines), i+120)):
                out.write(f"{j+1}: {lines[j]}\n")
print("Done")
