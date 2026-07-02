with open("templates/gui.html", "r", encoding="utf-8") as f:
    content = f.read()

import re
matches = re.finditer(r'function\s+switchPage\s*\(', content)
for m in matches:
    start = m.start()
    print("switchPage starts at", start)
    with open("scratch/page_switch_analysis.txt", "w", encoding="utf-8") as out:
        out.write("switchPage function:\n")
        out.write(content[start:start+1500])
    break
