import urllib.request
import json

def convert_currency(amount, from_val, to_val):
    """Конвертує грошову суму з однієї валюти в іншу.
    Приклад: convert_currency(100, 'USD', 'UAH')
    """
    try:
        amount = float(amount)
        from_val = from_val.strip().upper()
        to_val = to_val.strip().upper()
        
        # Free public API (no key required)
        url = f"https://open.er-api.com/v6/latest/{from_val}"
        with urllib.request.urlopen(url, timeout=5) as response:
            rates_data = json.loads(response.read().decode('utf-8'))
            
        if rates_data.get('result') != 'success':
            return "Не вдалося завантажити курси валют."
            
        rates = rates_data.get('rates', {})
        if to_val not in rates:
            return f"Валюта {to_val} не підтримується."
            
        rate = rates[to_val]
        converted = amount * rate
        return f"{amount} {from_val} = {converted:.2f} {to_val} (курс: {rate:.4f})"
    except Exception as e:
        return f"Помилка конвертації: {e}"
