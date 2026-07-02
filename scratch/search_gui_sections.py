with open("gui.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
for i, line in enumerate(lines):
    if "INFO_SECTIONS = [" in line:
        with open("scratch/gui_sections.txt", "w", encoding="utf-8") as out:
            out.write(f"INFO_SECTIONS found at line {i+1}\n")
            for j in range(max(0, i-2), min(len(lines), i+120)):
                out.write(f"{j+1}: {lines[j]}\n")
print("Done")
