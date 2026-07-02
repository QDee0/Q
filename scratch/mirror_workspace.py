import os
import shutil

src_dir = r"c:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant"
dest_dir = r"C:\Users\Ілля\.gemini\antigravity\scratch\voice_assistant"

exclude_files = ["output.log", "session.log"]
exclude_dirs = ["__pycache__", ".git", "scratch", "scratch_jarvis", "history"]

print(f"Mirroring files from {src_dir} to {dest_dir}...")
count = 0
for root, dirs, files in os.walk(src_dir):
    # Filter directories in place
    dirs[:] = [d for d in dirs if d not in exclude_dirs]
    for file in files:
        if any(ex in file for ex in exclude_files):
            continue
        if file.startswith("temp_voice_") and file.endswith(".mp3"):
            continue
        if file.endswith(".pyc"):
            continue
            
        src_path = os.path.join(root, file)
        rel_path = os.path.relpath(src_path, src_dir)
        dest_path = os.path.join(dest_dir, rel_path)
        
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        shutil.copy2(src_path, dest_path)
        count += 1

print(f"Mirroring completed! Copied {count} files.")
