import os
import shutil

src_dir = r"c:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\history"
dest_dir = r"C:\Users\Ілля\.gemini\antigravity\scratch\voice_assistant\history"

print(f"Mirroring history from {src_dir} to {dest_dir}...")
count = 0
for root, dirs, files in os.walk(src_dir):
    for file in files:
        src_path = os.path.join(root, file)
        rel_path = os.path.relpath(src_path, src_dir)
        dest_path = os.path.join(dest_dir, rel_path)
        
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        shutil.copy2(src_path, dest_path)
        count += 1

print(f"History mirroring completed! Copied {count} files.")
