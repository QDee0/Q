with open("templates/gui.html", "r", encoding="utf-8") as f:
    content = f.read()

import re

# Find where page containers are located
matches = re.finditer(r'<div[^>]*id=["\']page-info["\'][^>]*>', content)
for m in matches:
    start = m.start()
    print("Page-info definition starts at index", start)
    # Print 500 characters after start
    # Let's save this output to a file instead of print
    with open("scratch/page_info_analysis.txt", "w", encoding="utf-8") as out:
        out.write("Found page-info container definition:\n")
        out.write(content[start-500:start+2500])
    print("Saved page snippet to scratch/page_info_analysis.txt")
    break
