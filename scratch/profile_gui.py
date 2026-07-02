with open("gui.py", "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        if any(k in line.lower() for k in ["quit_window", "exit", "destroy", "close"]):
            print(f"gui.py:{i+1} {line.strip().encode('ascii', 'backslashreplace').decode('ascii')}")
