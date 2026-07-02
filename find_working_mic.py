import sounddevice as sd
import numpy as np
import time
import sys

def test_device(device_index, name):
    print(f"Тестуємо пристрій [{device_index}]: {name}")
    print("Говоріть або шуміть у мікрофон...")
    
    sample_rate = 16000
    duration = 1.5  # seconds
    
    try:
        recording = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1, dtype='float32', device=device_index)
        sd.wait()
        
        rms = np.sqrt(np.mean(recording**2))
        max_val = np.max(np.abs(recording))
        
        # Draw a visual level bar
        bar_len = int(min(30, rms * 150))
        bar = "=" * bar_len + " " * (30 - bar_len)
        
        print(f"  -> Рівень RMS: {rms:.4f} | Пік: {max_val:.4f} | [{bar}]")
        return rms, max_val
    except Exception as e:
        print(f"  -> Помилка тестування пристрою: {e}")
        return 0, 0

def main():
    print("==================================================")
    print("   ШУКАЄМО РОБОЧИЙ МІКРОФОН СЕРЕД ДОСТУПНИХ ДЛЯ Q  ")
    print("==================================================")
    
    try:
        devices = sd.query_devices()
    except Exception as e:
        print(f"Не вдалося отримати пристрої: {e}")
        return
        
    input_devices = []
    for i, d in enumerate(devices):
        if d['max_input_channels'] > 0:
            input_devices.append((i, d['name']))
            
    if not input_devices:
        print("Вхідних пристроїв не знайдено!")
        return
        
    print(f"Знайдено {len(input_devices)} пристроїв введення.")
    print("Будь ласка, говоріть безперервно під час тесту, щоб ми побачили зміну рівня гучності!\n")
    
    results = []
    for idx, name in input_devices:
        rms, max_val = test_device(idx, name)
        results.append((idx, name, rms, max_val))
        time.sleep(0.5)
        
    print("\n==================================================")
    print("                 ПІДСУМОК ТЕСТУ                   ")
    print("==================================================")
    
    # Sort by RMS volume
    results.sort(key=lambda x: x[2], reverse=True)
    
    print("Рейтинг пристроїв за рівнем сигналу (від найгучнішого):")
    for idx, name, rms, max_val in results:
        status = "[РОБОЧИЙ СИГНАЛ]" if rms > 0.01 else "[ТИША/ШУМ]"
        print(f"  [{idx}] {name} -> RMS: {rms:.4f} ({status})")
        
    best = results[0]
    if best[2] > 0.01:
        print(f"\n[Рекомендація]: Схоже, найкращим пристроєм є [{best[0]}] {best[1]}.")
        print(f"Будь ласка, оберіть його в Налаштуваннях GUI (він буде підписаний з індексом {best[0]} в кінці).")
    else:
        print("\n[Увага] Усі пристрої видали тишу. Перевірте, чи не вимкнено мікрофон у налаштуваннях Windows (Конфіденційність або повзунок гучності).")

if __name__ == "__main__":
    main()
