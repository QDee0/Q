with open("templates/gui.html", "r", encoding="utf-8") as f:
    content = f.read()

import re
tabs = re.findall(r'id=["\'](?:btn-tab-|page-)[^"\']*["\']', content)

# Find where sidebar is defined
sidebar_match = re.search(r'<div[^>]*class=["\'][^"\']*sidebar[^"\']*["\'][^>]*>', content)
sidebar_snippet = ""
if sidebar_match:
    start = sidebar_match.start()
    sidebar_snippet = content[start:start+2500]

# Write analysis results to a file
with open("scratch/sidebar_analysis.txt", "w", encoding="utf-8") as out:
    out.write("Found Element IDs:\n")
    for t in tabs:
        out.write(f"  {t}\n")
    out.write("\nSidebar Snippet:\n")
    out.write(sidebar_snippet)

print("Done. Saved to scratch/sidebar_analysis.txt")
