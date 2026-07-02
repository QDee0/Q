import urllib.request
import json
import sys

# Налаштовуємо вивід у UTF-8 для консолі
sys.stdout.reconfigure(encoding='utf-8')

def search_github():
    print("=== Пошук репозиторіїв QDee0 на GitHub ===")
    url_user = "https://api.github.com/users/QDee0/repos"
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        req = urllib.request.Request(url_user, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as response:
            repos = json.loads(response.read().decode('utf-8'))
            print(f"Знайдено репозиторіїв користувача QDee0: {len(repos)}")
            for r in repos:
                desc = r.get('description') or 'Немає опису'
                print(f"- {r['full_name']} (stars: {r['stargazers_count']}): {desc}")
    except Exception as e:
        print(f"Помилка пошуку репозиторіїв користувача: {e}")

    print("\n=== Загальний пошук q-assistant на GitHub ===")
    url_search = "https://api.github.com/search/repositories?q=q-assistant"
    try:
        req = urllib.request.Request(url_search, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as response:
            res = json.loads(response.read().decode('utf-8'))
            items = res.get('items', [])
            print(f"Знайдено репозиторіїв з q-assistant: {len(items)}")
            for r in items[:5]:
                desc = r.get('description') or 'Немає опису'
                print(f"- {r['full_name']} (stars: {r['stargazers_count']}): {desc}")
    except Exception as e:
        print(f"Помилка загального пошуку: {e}")

if __name__ == "__main__":
    search_github()
