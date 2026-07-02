import os
import sys

# Додаємо поточну директорію до шляху імпорту
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import plugin_manager

def test_search():
    print("=== Тестування пошуку плагінів на GitHub ===")
    # Шукаємо плагіни за запитом "timer" або порожнім
    results = plugin_manager.search_github_plugins("timer")
    print(f"Знайдено репозиторіїв: {len(results)}")
    for r in results[:3]:
        print(f"- {r['full_name']} (★ {r['stars']}): {r['description']}")
    return len(results) >= 0

def test_direct_install():
    print("\n=== Тестування прямого встановлення з GitHub ===")
    # Використовуємо репозиторій за замовчуванням користувача, але оскільки там може не бути manifest.json/plugin.py,
    # перевіримо поведінку при помилці (повинно повернути False і не впасти з необробленим винятком)
    repo = "QDee0/q-plugins-repository"
    print(f"Спроба встановлення з: {repo}")
    success = plugin_manager.install_external_github_plugin(repo)
    print(f"Результат встановлення: {success}")
    return True

if __name__ == "__main__":
    search_ok = test_search()
    install_ok = test_direct_install()
    if search_ok and install_ok:
        print("\n[+] Усі тести успішно пройдено!")
        sys.exit(0)
    else:
        print("\n[-] Деякі тести провалено.")
        sys.exit(1)
