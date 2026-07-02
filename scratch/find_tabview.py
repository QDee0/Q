with open("gui.py", "r", encoding="utf-8") as f:
    for idx, line in enumerate(f):
        if "CTkTabview" in line:
            print(f"Line {idx+1}: {line.strip()}")
