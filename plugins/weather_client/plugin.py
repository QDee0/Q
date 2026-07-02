import urllib.request
import urllib.parse
import json

def get_weather(city_name):
    """Отримує поточну погоду для вказаного міста.
    Приклад: get_weather('Київ')
    """
    try:
        # 1. Geocoding
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(city_name)}&count=1&language=uk"
        with urllib.request.urlopen(geo_url, timeout=5) as response:
            geo_data = json.loads(response.read().decode('utf-8'))
            
        if not geo_data.get('results'):
            return f"Місто '{city_name}' не знайдено."
            
        loc = geo_data['results'][0]
        lat, lon = loc['latitude'], loc['longitude']
        resolved_name = loc.get('name', city_name)
        country = loc.get('country', '')
        
        # 2. Fetch weather
        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        with urllib.request.urlopen(weather_url, timeout=5) as response:
            w_data = json.loads(response.read().decode('utf-8'))
            
        cur = w_data.get('current_weather')
        if not cur:
            return "Не вдалося отримати дані про погоду."
            
        temp = cur.get('temperature')
        wind = cur.get('windspeed')
        
        return f"Зараз у місті {resolved_name} ({country}): {temp}°C, швидкість вітру {wind} км/год."
    except Exception as e:
        return f"Помилка отримання погоди: {e}"
