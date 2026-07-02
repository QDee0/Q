import re

with open('history/comprehensive_development_log.md', 'r', encoding='utf-8') as f:
    content = f.read()

# Regex to find sessions and capture all text between them
sessions = re.findall(r'(##\s+📅\s+Сесія\s+№(\d+).*?)(?=\n##\s+📅\s+Сесія|\Z)', content, re.DOTALL)

changelog_data = []

for session_text, num in sessions:
    title_match = re.search(r'##\s+📅\s+Сесія\s+№\d+\s+\(ID:\s+`([a-f0-9-]+)`\)', session_text)
    session_id = title_match.group(1) if title_match else f"session-{num}"
    
    # Extract requests
    requests_section = ""
    req_match = re.search(r'###\s+💬\s+Запити корисувача:\s*\n(.*?)(?=\n###|\Z)', session_text, re.DOTALL)
    if req_match:
        requests_section = req_match.group(1).strip()
        
    # Extract changes
    changes_section = ""
    changes_match = re.search(r'###\s+🛠️\s+Змінені/створені робочі файли:\s*\n(.*?)(?=\n###|\Z)', session_text, re.DOTALL)
    if not changes_match:
        # Fallback to general modified section
        changes_match = re.search(r'###\s+.*?Змінені.*?\n(.*?)(?=\n###|\Z)', session_text, re.DOTALL)
    if changes_match:
        changes_section = changes_match.group(1).strip()

    # Summarize this session programmatically
    changelog_data.append({
        "num": num,
        "id": session_id,
        "requests": requests_section,
        "changes": changes_section
    })

# Format a readable log in Ukrainian
formatted_log = []
for data in changelog_data:
    formatted_log.append(f"Session {data['num']} (ID: {data['id']}):")
    formatted_log.append("Requests:")
    formatted_log.append(data['requests'])
    formatted_log.append("Changes:")
    formatted_log.append(data['changes'])
    formatted_log.append("-" * 50)

with open('scratch/raw_changelog_data.txt', 'w', encoding='utf-8') as out:
    out.write('\n'.join(formatted_log))

print(f"Changelog parser finished. Found {len(changelog_data)} sessions.")
