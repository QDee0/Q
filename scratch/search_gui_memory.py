import re

with open("gui.py", "r", encoding="utf-8") as f:
    content = f.read()

# Let's find any occurrences of add_memorized_command or memorized or memory frame
for m in re.finditer(r"(add_memorized_command|setup_memory_frame|def .*memory.*)", content, re.IGNORECASE):
    start = max(0, m.start() - 100)
    end = min(len(content), m.end() + 200)
    print(f"Match at position {m.start()}:")
    print(content[start:end])
    print("-" * 50)
