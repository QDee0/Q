import time
import threading
import pyautogui
from io import BytesIO
from PIL import Image
import collections

class QScreenMemory:
    def __init__(self, interval_seconds=20, max_minutes=10):
        self.interval = interval_seconds
        self.max_len = int((max_minutes * 60) / interval_seconds)
        # Buffer stores tuples of (timestamp, BytesIO_jpeg_data)
        self.buffer = collections.deque(maxlen=self.max_len)
        self.is_running = False
        self.thread = None
        self.lock = threading.Lock()

    def start(self):
        """Starts the background screenshot buffering loop."""
        if self.is_running:
            return
        self.is_running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
        print(f"[Пам'ять екрана] Службу буферизації запущено (інтервал: {self.interval} сек, буфер: {self.max_len} кадрів).")

    def stop(self):
        """Stops the screenshot buffering loop."""
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=2.0)
            self.thread = None
        print("[Пам'ять екрана] Службу буферизації зупинено.")

    def _capture_loop(self):
        while self.is_running:
            try:
                # Capture screen
                screenshot = pyautogui.screenshot()
                
                # Resize to conserve RAM and upload bandwidth (1024x576 is standard 16:9 ratio)
                screenshot.thumbnail((1024, 576))
                
                # Compress to JPEG and store in memory bytes buffer
                buffered = BytesIO()
                screenshot.save(buffered, format="JPEG", quality=65)
                jpeg_bytes = buffered.getvalue()
                
                with self.lock:
                    self.buffer.append((time.time(), jpeg_bytes))
                    
            except Exception as e:
                print(f"[Пам'ять екрана] Помилка захоплення екрана: {e}")
                
            time.sleep(self.interval)

    def get_recent_frames(self, minutes_ago=5):
        """Retrieves PIL Image objects of screenshots taken within the last N minutes."""
        now = time.time()
        start_time = now - (minutes_ago * 60)
        frames = []
        
        with self.lock:
            for ts, jpeg_bytes in list(self.buffer):
                if ts >= start_time:
                    try:
                        img = Image.open(BytesIO(jpeg_bytes))
                        frames.append((ts, img))
                    except Exception as e:
                        print(f"Error loading image from bytes: {e}")
        return frames

    def get_as_multimodal_parts(self, minutes_ago=3):
        """Converts recent buffered screenshots to Gemini-compatible parts."""
        frames = self.get_recent_frames(minutes_ago)
        parts = []
        for ts, img in frames:
            local_time_str = time.strftime('%H:%M:%S', time.localtime(ts))
            parts.append(f"[Знімок екрана користувача о {local_time_str}]:")
            parts.append(img)
        return parts

# Global instance
screen_memory_instance = QScreenMemory()
