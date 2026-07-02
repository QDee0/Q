import os
import sys
import json

# Налаштовуємо вивід у UTF-8 для консолі
sys.stdout.reconfigure(encoding='utf-8')

# Додаємо поточну директорію до шляху імпорту
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import plugin_manager
import app_config

def test_config():
    print("=== Тестування конфігурації ===")
    cfg = app_config.load_config()
    repos = cfg.get("monitored_repos", [])
    print(f"Моніторені репозиторії у конфігу: {repos}")
    return len(repos) > 0

def test_fetch_multiple():
    print("\n=== Тестування мульти-завантаження з GitHub ===")
    plugins = plugin_manager.fetch_github_plugins()
    print(f"Завантажено плагінів з усіх джерел: {len(plugins)}")
    for pid, pdata in plugins.items():
        manifest = pdata.get("manifest", {})
        print(f"- ID: {pid}, Назва: {manifest.get('name')}, Джерело: {pdata.get('repo_origin')}")
    return True

def test_translation_caching():
    print("\n=== Тестування кешування перекладів ===")
    plugin_manager.load_translations()
    print(f"Кількість записів у кеші перекладів: {len(plugin_manager._translations)}")
    
    # Спробуємо імітувати асинхронний переклад (просто перевіримо, що метод запускається без помилок)
    test_id = "test_plugin_xxx"
    test_desc = "This is a test timer plugin for Q Assistant that counts seconds."
    plugin_manager.translate_and_summarize_plugin(test_id, test_desc)
    print("Фоновий потік перекладу ініційовано.")
    return True

if __name__ == "__main__":
    c_ok = test_config()
    f_ok = test_fetch_multiple()
    t_ok = test_translation_caching()
    
    if c_ok and f_ok and t_ok:
        print("\n[+] Усі інтеграційні тести мульти-репозиторіїв успішно пройдено!")
        sys.exit(0)
    else:
        print("\n[-] Тестування завершилось з помилками.")
        sys.exit(1)
