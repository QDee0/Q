import os
import shutil

src = r"c:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\history"
dst = r"C:\Users\Ілля\.gemini\antigravity\scratch\voice_assistant\history"

print(f"Syncing from {src} to {dst}")
if not os.path.exists(dst):
    os.makedirs(dst, exist_ok=True)

for root, dirs, files in os.walk(src):
    rel_path = os.path.relpath(root, src)
    if rel_path == ".":
        dst_dir = dst
    else:
        dst_dir = os.path.join(dst, rel_path)
    os.makedirs(dst_dir, exist_ok=True)
    
    for file in files:
        src_file = os.path.join(root, file)
        dst_file = os.path.join(dst_dir, file)
        shutil.copy2(src_file, dst_file)
        
print("Sync complete!")
