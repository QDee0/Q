import os

filepath = "gesture_control.py"
with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
    text = f.read()

# Виправляємо відступ
text = text.replace("                self.debug_mode = False", "        self.debug_mode = False")

with open(filepath, "w", encoding="utf-8") as f:
    f.write(text)

print("Відступи виправлено!")
