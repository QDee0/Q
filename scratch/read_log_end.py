with open("history/comprehensive_development_log.md", "r", encoding="utf-8") as f:
    lines = f.readlines()
    
print("Total lines:", len(lines))
start = max(0, len(lines) - 50)
for idx in range(start, len(lines)):
    print(f"{idx+1}: {lines[idx]}", end="")
