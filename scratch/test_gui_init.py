import sys
import os
sys.path.insert(0, os.getcwd())

print("Testing App initialization...")
from gui import App

try:
    app = App()
    print("App instantiated successfully!")
    print("Testing window update (one tick)...")
    app.update()
    print("Tick successful!")
    print("Testing window destruction...")
    app.destroy()
    print("App destroyed successfully! All init checks passed.")
except BaseException as e:
    print(f"Error during App initialization: {type(e)} - {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
