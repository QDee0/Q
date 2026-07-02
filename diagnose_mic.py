import os
import sys
import time
import numpy as np
import sounddevice as sd
from app_config import load_config
from vad_detector import VADDetector

def main():
    print("==================================================")
    print("      ДІАГНОСТИКА МІКРОФОНУ ДЛЯ Q ASSISTANT      ")
    print("==================================================")
    
    # 1. Load config
    cfg = load_config()
    device_str = cfg.get("input_device", "default")
    print(f"[Налаштування] Конфігурований пристрій: {device_str}")
    
    # 2. Get sounddevice inputs list
    try:
        devices = sd.query_devices()
        print("\n[Аудіосистема] Знайдено аудіо пристрої:")
        for i, d in enumerate(devices):
            if d['max_input_channels'] > 0:
                is_default = " (За замовчуванням)" if i == sd.default.device[0] else ""
                print(f"  [{i}] {d['name']}{is_default}")
    except Exception as e:
        print(f"[-] Помилка сканування пристроїв: {e}")
        sys.exit(1)
        
    # 3. Resolve configured index
    if device_str == "default":
        device_index = None
        device_name = "За замовчуванням"
    else:
        try:
            device_index = int(device_str.split("(")[-1].replace(")", ""))
            device_name = devices[device_index]['name']
        except:
            device_index = None
            device_name = "За замовчуванням (резервний)"
            
    print(f"\n[Пристрій] Використовуємо: ID={device_index if device_index is not None else 'default'} ({device_name})")
    
    # 4. Load VAD
    try:
        vad = VADDetector()
        print("[VAD] Silero VAD завантажено успішно.")
    except Exception as e:
        print(f"[-] Помилка завантаження Silero VAD: {e}")
        sys.exit(1)
        
    # 5. Start testing
    print("\n[Тест] ЗАПУСК 5-СЕКУНДНОГО ЗАПИСУ.")
    print("Говоріть у мікрофон, щоб перевірити чутливість...")
    print("--------------------------------------------------")
    print(" Гучність RMS | Рівень сигналу | Ймовірність мовлення")
    print("--------------------------------------------------")
    
    sample_rate = 16000
    chunk_size = 512
    
    max_volume = 0.0
    total_volume = 0.0
    frames_count = 0
    speech_detected_count = 0
    speech_max_prob = 0.0
    
    # Audio callback
    def audio_callback(indata, frames, time_info, status):
        nonlocal max_volume, total_volume, frames_count, speech_detected_count, speech_max_prob
        
        audio_frame = indata[:, 0].copy()
        
        # Calculate volume metrics
        rms = np.sqrt(np.mean(audio_frame**2))
        if rms > max_volume:
            max_volume = rms
        total_volume += rms
        frames_count += 1
        
        # Calculate speech probability
        prob = vad.get_speech_probability(audio_frame, sample_rate)
        if prob > speech_max_prob:
            speech_max_prob = prob
            
        if prob >= 0.45:
            speech_detected_count += 1
            
        # Draw volume bar
        bar_len = int(min(30, rms * 150))
        bar = "=" * bar_len + " " * (30 - bar_len)
        
        # Print stats (clear line carriage return)
        sys.stdout.write(f"\r  {rms:.4f}     | [{bar}] | {prob:.2%}")
        sys.stdout.flush()

    try:
        # Open stream
        stream = sd.InputStream(
            device=device_index,
            channels=1,
            samplerate=sample_rate,
            blocksize=chunk_size,
            dtype='float32',
            callback=audio_callback
        )
        with stream:
            time.sleep(5)
    except Exception as e:
        print(f"\n[-] Не вдалося відкрити аудіопотік: {e}")
        print("\n💡 ПОРАДА: Спробуйте зайти в налаштування Q Assistant у GUI та обрати інший мікрофон.")
        sys.exit(1)
        
    print("\n--------------------------------------------------")
    print("                  РЕЗУЛЬТАТИ ТЕСТУ                ")
    print("--------------------------------------------------")
    
    avg_volume = total_volume / max(1, frames_count)
    print(f"Максимальна гучність (RMS): {max_volume:.4f}")
    print(f"Середня гучність (RMS): {avg_volume:.4f}")
    print(f"Пікова ймовірність мовлення (VAD): {speech_max_prob:.2%}")
    print(f"Кількість кадрів з мовленням: {speech_detected_count} (з {frames_count})")
    
    print("\n[ДІАГНОСТИКА] РЕЗУЛЬТАТ:")
    
    if max_volume == 0.0:
        print("[ПОМИЛКА]: СИГНАЛ ПОВНІСТЮ ВІДСУТНІЙ (нульова амплітуда).")
        print(" Можливі причини:")
        print("  1. Ваша операційна система блокує доступ до мікрофона (перевірте параметри конфіденційності мікрофона у Windows).")
        print("  2. Мікрофон вимкнено фізичною кнопкою (Mute) на самому пристрої або кабелі.")
        print("  3. Обрано неправильний пристрій введення в налаштуваннях К'ю.")
        
    elif max_volume < 0.003:
        print("[ПОПЕРЕДЖЕННЯ]: ЗВУК ЗАНАДТО ТИХИЙ.")
        print(" Можливі причини:")
        print("  1. Рівень чутливості мікрофона в налаштуваннях Windows встановлено на мінімум.")
        print("  2. Неправильно вибрано пристрій (наприклад, віртуальний аудіокабель замість фізичного мікрофона).")
        print(" [ПОРАДА] Порада: Збільшіть гучність мікрофона в системних налаштуваннях звуку Windows до 80-100%.")
        
    elif speech_max_prob < 0.45:
        print("[ПОПЕРЕДЖЕННЯ]: ЗВУК ЗАПИСАНО, АЛЕ VAD НЕ РОЗПІЗНАВ ГОЛОСУ.")
        print(" Можливі причини:")
        print("  1. Забагато стороннього фонового шуму (гул, вентилятор).")
        print("  2. Ви говорили занадто далеко від мікрофона.")
        print("  3. Мікрофон записує спотворений звук або перешкоди.")
        
    else:
        print("[ОК] ВСЕ ПРАЦЮЄ ЧУДОВО! Мікрофон успішно захоплює звук, а нейромережа Silero VAD розпізнає ваш голос.")
        print(" Якщо К'ю все одно не реагує, перевірте:")
        print("  1. Чи активовано К'ю в GUI (статус повинен бути 'Працює (Слухає у фоні)' зеленим кольором).")
        print("  2. Чи правильно ви вимовляєте wake word (за замовчуванням 'к'ю' або 'кю').")
        print("  3. Чи налаштовано гарячу клавішу (наприклад, натисніть Ctrl+Shift+Q та почніть говорити без виклику імені).")
        
    print("==================================================")

if __name__ == "__main__":
    main()
