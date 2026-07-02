import os
import shutil

src_dirs = [
    r"C:\Users\Ілля\.gemini\antigravity\brain",
    r"C:\Users\Ілля\.gemini\antigravity-ide\brain"
]

dest_root = r"c:\Users\Ілля\.gemini\antigravity-ide\scratch\voice_assistant\history"

plans_dir = os.path.join(dest_root, "plans")
analyses_dir = os.path.join(dest_root, "analyses")
readmes_dir = os.path.join(dest_root, "external_readmes")

# Create directories
os.makedirs(plans_dir, exist_ok=True)
os.makedirs(analyses_dir, exist_ok=True)
os.makedirs(readmes_dir, exist_ok=True)

copied_count = 0

for base in src_dirs:
    if not os.path.exists(base):
        continue
    for folder in os.listdir(base):
        folder_path = os.path.join(base, folder)
        if not os.path.isdir(folder_path):
            continue
        
        try:
            # Walk through the files in this brain session folder
            for file in os.listdir(folder_path):
                file_path = os.path.join(folder_path, file)
                if not os.path.isfile(file_path):
                    continue
                if not file.endswith(".md"):
                    continue
                
                # 1. Implementation plans, tasks, walkthroughs
                if file in ["implementation_plan.md", "task.md", "walkthrough.md"]:
                    shutil.copy2(file_path, os.path.join(plans_dir, f"{folder}_{file}"))
                    copied_count += 1
                    
                # 2. Readmes
                elif "readme" in file.lower():
                    shutil.copy2(file_path, os.path.join(readmes_dir, f"{folder}_{file}"))
                    copied_count += 1
                    
                # 3. Any other design/analysis/note markdown document
                else:
                    shutil.copy2(file_path, os.path.join(analyses_dir, f"{folder}_{file}"))
                    copied_count += 1
        except Exception:
            pass

# Also copy current active files from our workspace brain folder if any are missed
current_brain = r"C:\Users\Ілля\.gemini\antigravity-ide\brain\f0b862a3-0671-4d41-8b16-7d7036b19d09"
if os.path.exists(current_brain):
    for file in os.listdir(current_brain):
        file_path = os.path.join(current_brain, file)
        if os.path.isfile(file_path) and file.endswith(".md"):
            if file in ["implementation_plan.md", "task.md", "walkthrough.md"]:
                shutil.copy2(file_path, os.path.join(plans_dir, f"current_{file}"))
                copied_count += 1
            elif "readme" in file.lower():
                shutil.copy2(file_path, os.path.join(readmes_dir, f"current_{file}"))
                copied_count += 1
            else:
                shutil.copy2(file_path, os.path.join(analyses_dir, f"current_{file}"))
                copied_count += 1

print(f"Successfully gathered {copied_count} history files into Q's workspace history/ directory!")
