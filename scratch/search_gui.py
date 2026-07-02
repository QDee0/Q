with open("templates/gui.html", "r", encoding="utf-8") as f:
    lines = f.readlines()
with open("scratch/search_results.txt", "w", encoding="utf-8") as out:
    for i, line in enumerate(lines):
        if any(w in line for w in ["loadMods", "mods", "Mod", "плагін", "plugin"]):
            out.write(f"{i+1}: {line.strip()}\n")
print("Done")
