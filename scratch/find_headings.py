with open("history/comprehensive_development_log.md", "r", encoding="utf-8") as f:
    lines = f.readlines()

headings = []
for idx, line in enumerate(lines):
    if line.startswith("#"):
        headings.append(f"Line {idx+1}: {line.strip()}")

with open("scratch/headings.txt", "w", encoding="utf-8") as out:
    for h in headings[-20:]:  # Last 20 headings
        out.write(h + "\n")
