with open("gui.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
with open("scratch/gui_sections_end.txt", "w", encoding="utf-8") as out:
    for j in range(2350, min(len(lines), 2475)):
        out.write(f"{j+1}: {lines[j]}\n")
print("Done")
