import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import plugin_manager
import json
res = plugin_manager.list_plugins_manifests()
with open("scratch/test_list_plugins_output.json", "w", encoding="utf-8") as f:
    json.dump(res, f, indent=4, ensure_ascii=False)
print("Success")
