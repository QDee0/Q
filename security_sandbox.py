import os
import re
import docker
import subprocess
from tkinter import messagebox

# Blocklist of suspicious/dangerous commands
POWERSHELL_BLOCKLIST = [
    r"remove-item", r"\bdel\b", r"\brm\b", r"rmdir", 
    r"reg\s+delete", r"net\s+user", r"net\s+localgroup",
    r"format-volume", r"format-disk", r"shutdown", 
    r"stop-computer", r"restart-computer"
]

PYTHON_BLOCKLIST = [
    r"os\.remove", r"os\.unlink", r"os\.rmdir", 
    r"shutil\.rmtree", r"os\.system", r"sys\.exit"
]

def analyze_powershell(code):
    """Checks PowerShell code for suspicious patterns."""
    for pattern in POWERSHELL_BLOCKLIST:
        if re.search(pattern, code, re.IGNORECASE):
            return False, pattern
    return True, None

def analyze_python(code):
    """Checks Python code for suspicious patterns."""
    for pattern in PYTHON_BLOCKLIST:
        if re.search(pattern, code, re.IGNORECASE):
            return False, pattern
    return True, None

def run_in_docker(code_content):
    """Runs a python script in a sandboxed Docker container (python:alpine) with state retention."""
    try:
        client = docker.from_env()
        client.ping() # Check if Docker is running
    except Exception as e:
        return False, f"Docker Daemon не запущений: {e}"
        
    workspace_dir = os.path.abspath("sandbox_workspace")
    os.makedirs(workspace_dir, exist_ok=True)
    
    # Prepend state restoring logic
    state_file = "sandbox_state.pkl"
    prepended_code = f"""import pickle, os
if os.path.exists('/app/{state_file}'):
    try:
        with open('/app/{state_file}', 'rb') as f:
            globals().update(pickle.load(f))
    except:
        pass
"""
    # Append state saving logic
    appended_code = f"""
import pickle
state = {{}}
for k, v in list(globals().items()):
    if not k.startswith("__") and k not in ["pickle", "os", "sys", "state"]:
        try:
            pickle.dumps(v)
            state[k] = v
        except:
            pass
try:
    with open('/app/{state_file}', 'wb') as f:
        pickle.dump(state, f)
except:
    pass
"""
    full_code = prepended_code + "\n" + code_content + "\n" + appended_code
    
    temp_file = os.path.join(workspace_dir, "temp_sandbox.py")
    with open(temp_file, "w", encoding="utf-8") as f:
        f.write(full_code)
        
    base_name = os.path.basename(temp_file)
    container = None
    try:
        container = client.containers.run(
            image="python:alpine",
            command=f"python /app/{base_name}",
            volumes={workspace_dir: {"bind": "/app", "mode": "rw"}},
            working_dir="/app",
            detach=True,
            mem_limit="256m",
            nano_cpus=1000000000, # Max 1 CPU core
        )
        
        # Wait for completion (timeout 10s)
        status = container.wait(timeout=10)
        logs = container.logs().decode("utf-8", errors="ignore")
        container.remove()
        
        if os.path.exists(temp_file):
            os.remove(temp_file)
            
        return True, logs
    except Exception as e:
        if container:
            try:
                container.kill()
                container.remove()
            except:
                pass
        if os.path.exists(temp_file):
            os.remove(temp_file)
        return False, f"Помилка виконання в пісочниці: {e}"

def ask_user_approval(code, warning_msg):
    """Prompts the user via tkinter messagebox for execution approval."""
    prompt = f"УВАГА: Script Guard виявив підозрілий вираз: '{warning_msg}'\n\nКод:\n{code}\n\nВи впевнені, що хочете виконати цей код?"
    return messagebox.askyesno("Script Guard ⚠️", prompt)
