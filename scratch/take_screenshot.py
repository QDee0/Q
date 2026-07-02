import os
import time
import pyautogui
from PIL import ImageGrab

def main():
    print("Чекаємо 2 секунди, щоб вікно відобразилося...")
    time.time()
    
    # Спробуємо зробити скріншот всього екрану через pyautogui
    try:
        print("Робимо скріншот через pyautogui...")
        screenshot = pyautogui.screenshot()
        artifact_path = r"C:\Users\Ілля\.gemini\antigravity-ide\brain\f0b862a3-0671-4d41-8b16-7d7036b19d09\real_ui_screenshot.png"
        screenshot.save(artifact_path)
        print(f"Скріншот збережено за шляхом: {artifact_path}")
    except Exception as e:
        print(f"Помилка pyautogui: {e}")
        try:
            print("Пробуємо через ImageGrab...")
            screenshot = ImageGrab.grab()
            artifact_path = r"C:\Users\Ілля\.gemini\antigravity-ide\brain\f0b862a3-0671-4d41-8b16-7d7036b19d09\real_ui_screenshot.png"
            screenshot.save(artifact_path)
            print(f"Скріншот збережено за шляхом (ImageGrab): {artifact_path}")
        except Exception as e2:
            print(f"Помилка ImageGrab: {e2}")

if __name__ == "__main__":
    main()
