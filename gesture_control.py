import os
import io
import json
import base64
import time
import threading
import pyautogui
import numpy as np
from PIL import ImageGrab, Image, ImageDraw, ImageFont
from app_config import load_config, save_config

# Fix Windows Unicode (cyrillic) paths for MediaPipe C++ core loaders
import sys
if sys.platform == "win32":
    try:
        import ctypes
        def get_short_path(long_path):
            buf = ctypes.create_unicode_buffer(500)
            ctypes.windll.kernel32.GetShortPathNameW(long_path, buf, 500)
            return buf.value if buf.value else long_path
        sys.path = [get_short_path(p) for p in sys.path]
    except Exception as e:
        print(f"[Зір] Попередження: Не вдалося скоригувати шляхи DOS: {e}")

class QGestureController:
    def __init__(self):
        self.mp_hands = None
        self.mp_draw = None
        self.hands = None
        
        self.cap = None
        self.is_running = False  # Controls capture loop thread
        self.thread = None
        self.show_preview = False
        
        # Screen size resolution
        self.screen_w, self.screen_h = pyautogui.size()
        
        # Mouse smoothing variables
        self.prev_mx, self.prev_my = 0, 0
        self.smooth_factor = 4.0  # Higher = smoother but slower
        
        # Debounce and State settings
        self.last_click_time = 0
        self.last_pause_time = 0
        self.last_play_time = 0
        self.debounce_interval = 1.5  # Seconds between same gesture triggers
        self.last_gesture = "None"
        
        # Stability tracking for edge-triggered gestures
        self.gesture_history = []
        self.stability_threshold = 4  # Frames of stable detection required
        
        # Custom gestures settings
        self.custom_gestures_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plugins", "custom_gestures.json")
        self.custom_gestures = {}
        self.load_custom_gestures()
        
        # Gesture Recording State
        self.record_gesture_name = None
        self.record_gesture_action_type = None
        self.record_gesture_action_value = None
        
        # Cursor control active region (webcam normalized coordinates)
        self.x_min, self.x_max = 0.2, 0.8
        self.y_min, self.y_max = 0.2, 0.8
 
        # --- Virtual Keyboard & Camera Stream Variables ---
        self.core = None
        self.gui_app = None
        self.camera_streaming = False
        self.is_running_gestures = False
        self.virtual_keyboard_enabled = False
        self.keyboard_mode = "desk"  # "desk" (desk projection) or "air" (onscreen)
        self.debug_mode = False
        
        # Calibration corners (normalized coordinates x, y)
        # Default starting box in center
        self.calibration_points = [
            [0.25, 0.35],  # Top Left
            [0.75, 0.35],  # Top Right
            [0.75, 0.75],  # Bottom Right
            [0.25, 0.75]   # Bottom Left
        ]
        
        # Load saved calibration from config if exists
        try:
            cfg = load_config()
            saved_pts = cfg.get("keyboard_calibration_points")
            if saved_pts and len(saved_pts) == 4:
                self.calibration_points = saved_pts
        except:
            pass
            
        self.calibrating = False
        self.calib_step = 0
        self.calib_timer_start = 0
        self.last_calib_check_pos = (0, 0)
        
        # Typing state
        self.hover_key = None
        self.hover_start_time = 0
        self.last_typed_key = None
        self.last_typed_time = 0
        self.type_delay = 0.8  # Seconds to hold finger to type
        self.type_cooldown = 1.5  # Prevent rapid duplicate typing

    def start(self, core_instance, show_preview=False, gui_app=None):
        """Starts the hand tracking and gesture controller."""
        self.core = core_instance
        self.gui_app = gui_app
        self.is_running_gestures = True
        self.show_preview = show_preview if not self.camera_streaming else False
        
        return self._start_capture_thread()

    def stop(self):
        """Stops the gesture control analysis but keeps camera thread if streaming."""
        self.is_running_gestures = False
        print("[Зір] Службу жестів деактивовано.")
        
        # If camera stream is also inactive, stop the capture thread
        if not self.camera_streaming:
            self._stop_capture_thread()
        return True, "Службу жестів зупинено."

    def start_camera_stream(self, core_instance, gui_app):
        """Starts streaming camera frames to the web interface."""
        self.core = core_instance
        self.gui_app = gui_app
        self.camera_streaming = True
        self.is_running_gestures = True  # Enable background gesture control during stream
        self.show_preview = False  # Hide local CV2 window since we stream to Web UI
        
        success, msg = self._start_capture_thread()
        print("[Зір] Стрімінг камери активовано.")
        return success, msg

    def stop_camera_stream(self):
        """Stops streaming camera frames."""
        self.camera_streaming = False
        print("[Зір] Стрімінг камери деактивовано.")
        
        # If gestures are also inactive, stop the capture thread
        if not self.is_running_gestures:
            self._stop_capture_thread()
        return True, "Трансляцію камери вимкнено."

    def set_keyboard_enabled(self, enabled):
        self.virtual_keyboard_enabled = enabled
        # Reset typing state when toggled
        self.hover_key = None
        self.hover_start_time = 0
        status = "увімкнено" if enabled else "вимкнено"
        print(f"[Зір] Віртуальну клавіатуру {status}.")

    def set_keyboard_mode(self, mode):
        if mode in ["desk", "air"]:
            self.keyboard_mode = mode
            self.hover_key = None
            self.hover_start_time = 0
            print(f"[Зір] Змінено режим клавіатури на: {mode}")

    def set_debug_mode(self, enabled):
        self.debug_mode = enabled
        print(f"[Зір] Дебаг режим камери: {enabled}")

    def start_calibration(self):
        if not self.is_running or not self.virtual_keyboard_enabled:
            return False, "Увімкніть камеру та клавіатуру перед калібруванням!"
        
        self.calibrating = True
        self.calib_step = 0
        self.calib_timer_start = time.time()
        self.hover_key = None
        self.hover_start_time = 0
        print("[Зір] Запущено жест-калібрування клавіатури.")
        if self.gui_app:
            self.gui_app.add_system_message("🎯 Початок калібрування. Торкніться вказівним пальцем ВЕРХНЬОГО ЛІВОГО кутка клавіатури.")
        return True, "Калібрування запущено."

    def _start_capture_thread(self):
        if self.is_running:
            return True, "Камера вже працює."
            
        import cv2
        import mediapipe as mp
        
        try:
            if not self.hands:
                self.mp_hands = mp.solutions.hands
                self.mp_draw = mp.solutions.drawing_utils
                self.hands = self.mp_hands.Hands(
                    max_num_hands=1,
                    min_detection_confidence=0.7,
                    min_tracking_confidence=0.7
                )
                
            self.cap = cv2.VideoCapture(0)
            if not self.cap or not self.cap.isOpened():
                return False, "Не вдалося відкрити веб-камеру."
                
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            self.is_running = True
            self.thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.thread.start()
            return True, "Камеру активовано."
        except Exception as e:
            return False, f"Помилка ініціалізації OpenCV/MediaPipe: {e}"

    def _stop_capture_thread(self):
        import cv2
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=1.5)
            self.thread = None
            
        if self.cap:
            self.cap.release()
            self.cap = None
            
        cv2.destroyAllWindows()
        print("[Зір] Камеру вимкнено.")
            
    def _draw_unicode_texts(self, img, texts):
        """Draws a list of unicode texts on the OpenCV image using PIL in a single pass."""
        if not texts:
            return
            
        from PIL import Image, ImageDraw, ImageFont
        import cv2
        
        # Convert BGR to RGB PIL
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(img_rgb)
        draw = ImageDraw.Draw(pil_img)
        
        # Cache fonts to avoid reloading them for each text item
        fonts_cache = {}
        
        for text, (x, y), size, color in texts:
            if size not in fonts_cache:
                try:
                    # Windows contains arial.ttf by default
                    fonts_cache[size] = ImageFont.truetype("arial.ttf", size)
                except Exception as font_err:
                    print(f"[Зір] Попередження: Не вдалося завантажити arial.ttf, використовується шрифт за замовчуванням: {font_err}")
                    fonts_cache[size] = ImageFont.load_default()
            
            font = fonts_cache[size]
            draw.text((x, y), text, font=font, fill=color)
            
        # Convert back to BGR OpenCV
        img_bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        np.copyto(img, img_bgr)

    def _capture_loop(self):
        import cv2
        pyautogui.FAILSAFE = False
        was_showing_preview = False
        
        while self.is_running and self.cap and self.cap.isOpened():
            success, img = self.cap.read()
            if not success:
                time.sleep(0.03)
                continue
                
            # Flip image horizontally for natural mirroring
            img = cv2.flip(img, 1)
            h, w, c = img.shape
            self.texts_to_draw = []
            
            # Convert to RGB for MediaPipe
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = self.hands.process(img_rgb)
            
            gesture_detected = "None"
            finger_tip = None  # Coordinates (x, y) of index finger tip
            
            if results.multi_hand_landmarks:
                for hand_lms in results.multi_hand_landmarks:
                    if self.debug_mode or self.show_preview:
                        self.mp_draw.draw_landmarks(img, hand_lms, self.mp_hands.HAND_CONNECTIONS)
                        
                    lms = hand_lms.landmark
                    
                    # Determine finger states
                    index_open = lms[8].y < lms[6].y
                    mid_open = lms[12].y < lms[10].y
                    ring_open = lms[16].y < lms[14].y
                    pinky_open = lms[20].y < lms[18].y
                    
                    # Store Index finger tip coordinates in pixels
                    finger_tip = (int(lms[8].x * w), int(lms[8].y * h))
                    
                    # --- Gestures Recognition Loop (Only if enabled) ---
                    if self.is_running_gestures and not self.virtual_keyboard_enabled:
                        raw_gesture = "None"
                        
                        # A. Check custom gesture recording first
                        if self.record_gesture_name:
                            try:
                                norm_lms = self._normalize_landmarks(lms)
                                name = self.record_gesture_name
                                self.custom_gestures[name] = {
                                    "landmarks": norm_lms,
                                    "action_type": self.record_gesture_action_type,
                                    "action_value": self.record_gesture_action_value
                                }
                                self.save_custom_gestures()
                                if self.gui_app:
                                    self.gui_app.add_system_message(f"🎉 Жест '{name}' успішно зафіксовано та збережено!")
                                    try:
                                        self.gui_app.window.evaluate_js("onCustomGestureRecorded()")
                                    except Exception as js_err:
                                        print(f"[Зір] Не вдалося викликати js-коллбек: {js_err}")
                            except Exception as e:
                                print(f"[Зір] Помилка фіксації жесту: {e}")
                            self.record_gesture_name = None
                            self.record_gesture_action_type = None
                            self.record_gesture_action_value = None
                        
                        # B. Fist Gesture (All closed)
                        if not index_open and not mid_open and not ring_open and not pinky_open:
                            raw_gesture = "Fist (Pause)"
                            
                        # C. Open Palm Gesture (All open)
                        elif index_open and mid_open and ring_open and pinky_open:
                            raw_gesture = "Open Palm (Play)"
                            
                        # D. Cursor Mode
                        elif index_open and mid_open and not ring_open and not pinky_open:
                            raw_gesture = "Cursor Mode"
                            
                            # Tap Click check
                            dist = np.hypot(lms[8].x - lms[12].x, lms[8].y - lms[12].y)
                            if dist < 0.045:
                                raw_gesture = "Index Tap (Click)"
                                self._trigger_click()
                            else:
                                # Normal cursor movement
                                raw_x, raw_y = lms[8].x, lms[8].y
                                norm_x = max(0.0, min(1.0, (raw_x - self.x_min) / (self.x_max - self.x_min)))
                                norm_y = max(0.0, min(1.0, (raw_y - self.y_min) / (self.y_max - self.y_min)))
                                
                                target_mx = int(norm_x * self.screen_w)
                                target_my = int(norm_y * self.screen_h)
                                
                                mx = int(self.prev_mx + (target_mx - self.prev_mx) / self.smooth_factor)
                                my = int(self.prev_my + (target_my - self.prev_my) / self.smooth_factor)
                                
                                pyautogui.moveTo(mx, my)
                                self.prev_mx, self.prev_my = mx, my
                        
                        # E. Check Custom Gestures from config
                        else:
                            try:
                                norm_lms = self._normalize_landmarks(lms)
                                best_dist = 999.0
                                best_name = None
                                d_threshold = 0.18
                                
                                for gname, gdata in self.custom_gestures.items():
                                    saved_lms = gdata.get("landmarks")
                                    if saved_lms:
                                        d = self._calculate_gesture_distance(norm_lms, saved_lms)
                                        if d < d_threshold and d < best_dist:
                                            best_dist = d
                                            best_name = gname
                                            
                                if best_name:
                                    raw_gesture = f"Custom:{best_name}"
                            except Exception as e_custom:
                                print(f"[Зір] Помилка порівняння користувацьких жестів: {e_custom}")

                        # Stability queue logic
                        self.gesture_history.append(raw_gesture)
                        if len(self.gesture_history) > self.stability_threshold:
                            self.gesture_history.pop(0)

                        # Check if gesture is stable
                        if len(self.gesture_history) == self.stability_threshold and len(set(self.gesture_history)) == 1:
                            stable_gesture = self.gesture_history[0]
                        else:
                            stable_gesture = self.last_gesture

                        # Trigger events on state change (edge-triggered)
                        if stable_gesture != self.last_gesture:
                            print(f"[Зір] [Жест] Перехід стану: {self.last_gesture} -> {stable_gesture}")
                            
                            if stable_gesture == "Fist (Pause)":
                                self._trigger_pause()
                            elif stable_gesture == "Open Palm (Play)":
                                self._trigger_play()
                            elif stable_gesture.startswith("Custom:"):
                                gname = stable_gesture.split("Custom:")[1]
                                self._trigger_custom_gesture(gname)
                                
                            self.last_gesture = stable_gesture
                            
                        gesture_detected = stable_gesture
            else:
                # No hands detected, reset state instantly
                self.gesture_history.clear()
                if self.last_gesture != "None":
                    print(f"[Зір] [Жест] Перехід стану: {self.last_gesture} -> None")
                    self.last_gesture = "None"

            # --- Virtual Keyboard Overlay & Input Processing ---
            if self.virtual_keyboard_enabled:
                self._process_virtual_keyboard(img, w, h, finger_tip)

            # --- Append gesture text to draw list if preview active ---
            if self.show_preview:
                color_rgb = (0, 255, 0) if gesture_detected != "None" else (255, 0, 0)
                self.texts_to_draw.append((f"Gesture: {gesture_detected}", (10, 10), 20, color_rgb))

            # --- Draw accumulated Unicode texts ---
            if hasattr(self, "texts_to_draw") and self.texts_to_draw:
                self._draw_unicode_texts(img, self.texts_to_draw)

            # --- Stream Video to GUI JS API (base64) ---
            if self.camera_streaming and self.gui_app:
                try:
                    # Compress and encode frame
                    _, buffer = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 55])
                    img_base64 = base64.b64encode(buffer).decode('utf-8')
                    # Call JS to update image element asynchronously
                    self.gui_app.window.evaluate_js(f"updateCameraFrame('data:image/jpeg;base64,{img_base64}')")
                except Exception as stream_err:
                    print(f"[Зір] Помилка відправки кадру: {stream_err}")
            
            # Maintain cv2 window if active
            if self.show_preview:
                try:
                    cv2.imshow("Q Gesture Feed (Press ESC to close)", img)
                    was_showing_preview = True
                    key = cv2.waitKey(1) & 0xFF
                    if key == 27:  # ESC
                        self.show_preview = False
                except Exception as e:
                    print(f"[Зір] Помилка відображення прев'ю: {e}")
                    self.show_preview = False
            else:
                if was_showing_preview:
                    try:
                        cv2.destroyAllWindows()
                        for _ in range(4):
                            cv2.waitKey(1)
                    except:
                        pass
                    was_showing_preview = False
                cv2.waitKey(1)
                
        # Cleanup
        if self.cap:
            self.cap.release()
            self.cap = None
        cv2.destroyAllWindows()

    def _process_virtual_keyboard(self, img, w, h, finger_tip):
        """Handles visual keyboard grids, gesture calibration, and key detection."""
        import cv2
        
        # Grid layout Ukrainian ЙЦУКЕН (row -> columns)
        keyboard_layout = [
            ["Й", "Ц", "У", "К", "Е", "Н", "Г", "Ш", "Щ", "З", "Х", "Ї"],
            ["Ф", "І", "В", "А", "П", "Р", "О", "Л", "Д", "Ж", "Є"],
            ["Я", "Ч", "С", "М", "И", "Т", "Ь", "Б", "Ю"]
        ]
        
        # Coordinates of corners (in pixels)
        p0 = (int(self.calibration_points[0][0] * w), int(self.calibration_points[0][1] * h))
        p1 = (int(self.calibration_points[1][0] * w), int(self.calibration_points[1][1] * h))
        p2 = (int(self.calibration_points[2][0] * w), int(self.calibration_points[2][1] * h))
        p3 = (int(self.calibration_points[3][0] * w), int(self.calibration_points[3][1] * h))
        
        # Helper to interpolate grid coordinates bilinear style
        def get_grid_point(u, v):
            # Bilinear interpolation
            tx = p0[0] + u * (p1[0] - p0[0])
            ty = p0[1] + u * (p1[1] - p0[1])
            bx = p3[0] + u * (p2[0] - p3[0])
            by = p3[1] + u * (p2[1] - p3[1])
            x = tx + v * (bx - tx)
            y = ty + v * (by - ty)
            return int(x), int(y)

        # 1. Draw Keyboard Mesh / Overlay
        if self.debug_mode or self.keyboard_mode == "desk":
            # Draw boundary polygon
            pts = np.array([p0, p1, p2, p3], np.int32)
            cv2.polylines(img, [pts], True, (0, 255, 255), 2)
            
            # Draw keys inside the warped quad
            for r_idx, row in enumerate(keyboard_layout):
                cols = len(row)
                for c_idx, key in enumerate(row):
                    u1 = c_idx / cols
                    u2 = (c_idx + 1) / cols
                    v1 = r_idx / 3
                    v2 = (r_idx + 1) / 3
                    
                    # Key polygon corners
                    kp0 = get_grid_point(u1, v1)
                    kp1 = get_grid_point(u2, v1)
                    kp2 = get_grid_point(u2, v2)
                    kp3 = get_grid_point(u1, v2)
                    
                    # Draw semi-transparent key boxes
                    kpts = np.array([kp0, kp1, kp2, kp3], np.int32)
                    overlay = img.copy()
                    cv2.fillPoly(overlay, [kpts], (139, 92, 246))  # Indigo background
                    cv2.addWeighted(overlay, 0.25, img, 0.75, 0, img)
                    
                    cv2.polylines(img, [kpts], True, (255, 255, 255), 1)
                    
                    # Put label text in center of key
                    cx = int((kp0[0] + kp2[0]) / 2)
                    cy = int((kp0[1] + kp2[1]) / 2)
                    self.texts_to_draw.append((key, (cx - 6, cy - 8), 14, (255, 255, 255)))

        elif self.keyboard_mode == "air":
            # Direct central 2D grid in the air
            kx_start, ky_start = int(w * 0.15), int(h * 0.3)
            kw, kh = int(w * 0.7), int(h * 0.5)
            
            cv2.rectangle(img, (kx_start, ky_start), (kx_start + kw, ky_start + kh), (0, 255, 255), 2)
            
            for r_idx, row in enumerate(keyboard_layout):
                cols = len(row)
                rh = kh / 3
                for c_idx, key in enumerate(row):
                    key_w = kw / cols
                    x1 = int(kx_start + c_idx * key_w)
                    y1 = int(ky_start + r_idx * rh)
                    x2 = int(x1 + key_w)
                    y2 = int(y1 + rh)
                    
                    overlay = img.copy()
                    cv2.rectangle(overlay, (x1, y1), (x2, y2), (139, 92, 246), -1)
                    cv2.addWeighted(overlay, 0.25, img, 0.75, 0, img)
                    
                    cv2.rectangle(img, (x1, y1), (x2, y2), (255, 255, 255), 1)
                    cx = int((x1 + x2) / 2)
                    cy = int((y1 + y2) / 2)
                    self.texts_to_draw.append((key, (cx - 6, cy - 8), 14, (255, 255, 255)))

        # 2. Handle Calibration Mode
        if self.calibrating:
            self._handle_calibration(img, w, h, finger_tip, get_grid_point)
            return

        # 3. Detect Finger Location and Typing
        if finger_tip:
            fx, fy = finger_tip
            detected_key = None
            
            if self.keyboard_mode == "desk":
                # Project raw fingertip coordinates to flat desk quad using Homography
                try:
                    pts1 = np.float32([p0, p1, p2, p3])
                    pts2 = np.float32([[0, 0], [800, 0], [800, 400], [0, 400]])
                    M = cv2.getPerspectiveTransform(pts1, pts2)
                    
                    finger_pt = np.array([[[fx, fy]]], dtype=np.float32)
                    transformed_pt = cv2.perspectiveTransform(finger_pt, M)
                    tx, ty = transformed_pt[0][0]
                    
                    u = tx / 800.0
                    v = ty / 400.0
                    
                    if 0.0 <= u <= 1.0 and 0.0 <= v <= 1.0:
                        row_idx = int(v * 3)
                        row_idx = max(0, min(2, row_idx))
                        row = keyboard_layout[row_idx]
                        cols = len(row)
                        col_idx = int(u * cols)
                        col_idx = max(0, min(cols - 1, col_idx))
                        detected_key = row[col_idx]
                except Exception as pe:
                    pass
                    
            elif self.keyboard_mode == "air":
                # Air 2D grid coordinates
                kx_start, ky_start = int(w * 0.15), int(h * 0.3)
                kw, kh = int(w * 0.7), int(h * 0.5)
                
                if kx_start <= fx <= kx_start + kw and ky_start <= fy <= ky_start + kh:
                    u = (fx - kx_start) / kw
                    v = (fy - ky_start) / kh
                    row_idx = int(v * 3)
                    row_idx = max(0, min(2, row_idx))
                    row = keyboard_layout[row_idx]
                    cols = len(row)
                    col_idx = int(u * cols)
                    col_idx = max(0, min(cols - 1, col_idx))
                    detected_key = row[col_idx]

            # 4. Handle Typing Dwell Time
            if detected_key:
                # Visual feed feedback: highlight hover finger tip
                cv2.circle(img, finger_tip, 8, (0, 255, 0), -1)
                self.texts_to_draw.append((detected_key, (fx - 12, fy - 35), 24, (0, 255, 0)))
                
                if detected_key == self.hover_key:
                    elapsed = time.time() - self.hover_start_time
                    progress = min(1.0, elapsed / self.type_delay)
                    
                    # Draw progress circle around finger tip
                    angle = int(progress * 360)
                    cv2.ellipse(img, finger_tip, (15, 15), 0, 0, angle, (0, 255, 0), 2)
                    
                    # Check for trigger typing
                    if progress >= 1.0:
                        now = time.time()
                        cooldown_ok = True
                        if self.last_typed_key == detected_key:
                            cooldown_ok = (now - self.last_typed_time) > self.type_cooldown
                            
                        if cooldown_ok:
                            print(f"[Зір] [Клавіатура] Набрано літеру: {detected_key}")
                            import keyboard
                            keyboard.write(detected_key.lower())
                            
                            if self.core:
                                self.core.play_sfx("notification")
                                
                            self.last_typed_key = detected_key
                            self.last_typed_time = now
                            
                        # Reset hover to prevent multi-trigger
                        self.hover_key = None
                        self.hover_start_time = 0
                else:
                    self.hover_key = detected_key
                    self.hover_start_time = time.time()
            else:
                self.hover_key = None
                self.hover_start_time = 0

    def _handle_calibration(self, img, w, h, finger_tip, get_grid_point):
        """Displays calibration prompts and checks fingertip stability to save corners."""
        import cv2
        
        prompts = [
            "1. ВЕРХНІЙ ЛІВИЙ кут",
            "2. ВЕРХНІЙ ПРАВИЙ кут",
            "3. НИЖНІЙ ПРАВИЙ кут",
            "4. НИЖНІЙ ЛІВИЙ кут"
        ]
        
        # Current calibration step target default point
        target_norm = self.calibration_points[self.calib_step]
        tx, ty = int(target_norm[0] * w), int(target_norm[1] * h)
        
        # Highlight targeted corner on feed
        cv2.circle(img, (tx, ty), 15, (0, 0, 255), 2)
        cv2.circle(img, (tx, ty), 5, (0, 0, 255), -1)
        
        # Display overlay text instructions
        cv2.rectangle(img, (10, h - 80), (w - 10, h - 10), (0, 0, 0), -1)
        self.texts_to_draw.append((f"КАЛІБРУВАННЯ: {prompts[self.calib_step]}", (20, h - 60), 16, (255, 255, 255)))
        self.texts_to_draw.append(("Наведіть вказівний палець на кут та тримайте нерухомо", (20, h - 30), 13, (255, 255, 0)))
                    
        if finger_tip:
            fx, fy = finger_tip
            cv2.circle(img, finger_tip, 8, (0, 0, 255), -1)
            
            # Check proximity to check position (stability)
            last_x, last_y = self.last_calib_check_pos
            is_stable = np.hypot(fx - last_x, fy - last_y) < 15
            
            if is_stable:
                elapsed = time.time() - self.calib_timer_start
                progress = min(1.0, elapsed / 1.5)
                
                # Draw loading circle around finger tip
                cv2.ellipse(img, finger_tip, (15, 15), 0, 0, int(progress * 360), (0, 255, 255), 2)
                
                if progress >= 1.0:
                    # Save point coordinates
                    self.calibration_points[self.calib_step] = [fx / w, fy / h]
                    print(f"[Зір] Зафіксовано кут {self.calib_step + 1}: {self.calibration_points[self.calib_step]}")
                    
                    if self.core:
                        self.core.play_sfx("thinking")
                        
                    self.calib_step += 1
                    self.calib_timer_start = time.time()
                    
                    if self.gui_app:
                        if self.calib_step < 4:
                            self.gui_app.add_system_message(f"🎯 Кут {self.calib_step} збережено. Тепер торкніться кута {prompts[self.calib_step]}")
                        else:
                            self.gui_app.add_system_message("🎉 Калібрування завершено! Віртуальна клавіатура готова до роботи на столі.")
                            
                    # End calibration
                    if self.calib_step == 4:
                        self.calibrating = False
                        # Save to file config
                        try:
                            cfg = load_config()
                            cfg["keyboard_calibration_points"] = self.calibration_points
                            save_config(cfg)
                        except Exception as conf_err:
                            print(f"[Зір] Помилка збереження конфігурації: {conf_err}")
            else:
                self.calib_timer_start = time.time()
                self.last_calib_check_pos = (fx, fy)
        else:
            # Finger lost, reset timer
            self.calib_timer_start = time.time()

    def _trigger_click(self):
        """Triggers a left click with debounce protection."""
        now = time.time()
        if now - self.last_click_time > self.debounce_interval:
            self.last_click_time = now
            print("[Зір] [Жест] Клік миші (Index Tap)")
            pyautogui.click()

    def _trigger_pause(self):
        """Pauses the media player with debounce protection."""
        now = time.time()
        if now - self.last_pause_time > self.debounce_interval:
            self.last_pause_time = now
            print("[Зір] [Жест] Пауза музики (Fist)")
            from media_player import media_player_instance
            media_player_instance.pause()

    def _trigger_play(self):
        """Resumes the media player with debounce protection."""
        now = time.time()
        if now - self.last_play_time > self.debounce_interval:
            self.last_play_time = now
            print("[Зір] [Жест] Відтворення музики (Open Palm)")
            from media_player import media_player_instance
            media_player_instance.play()

# --- Методи роботи з користувацькими жестами ---
    def load_custom_gestures(self):
        """Завантажує користувацькі жести з файлу JSON. Якщо файл відсутній, створює порожній словник."""
        try:
            if os.path.exists(self.custom_gestures_file):
                with open(self.custom_gestures_file, "r", encoding="utf-8") as f:
                    self.custom_gestures = json.load(f)
            else:
                self.custom_gestures = {}
        except Exception as e:
            print(f"[Зір] Помилка завантаження користувацьких жестів: {e}")
            self.custom_gestures = {}

    def save_custom_gestures(self):
        """Зберігає поточний словник користувацьких жестів у файл JSON."""
        try:
            os.makedirs(os.path.dirname(self.custom_gestures_file), exist_ok=True)
            with open(self.custom_gestures_file, "w", encoding="utf-8") as f:
                json.dump(self.custom_gestures, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"[Зір] Помилка збереження користувацьких жестів: {e}")

    def _normalize_landmarks(self, lms):
        """Нормалізує позначки руки: переносить у систему координат, де зап’ястя (0) — центр, і масштабує так, щоб максимальна відстань до зап’ястя дорівнювала 1."""
        # Перетворюємо у numpy масив
        pts = np.array([[lm.x, lm.y] for lm in lms], dtype=np.float32)
        wrist = pts[0]
        # Зміщення щодо зап’ястя
        pts -= wrist
        # Масштабування
        max_dist = np.max(np.linalg.norm(pts, axis=1))
        if max_dist > 0:
            pts /= max_dist
        return pts.tolist()

    def _calculate_gesture_distance(self, a, b):
        """Обчислює середньоквадратичну помилку між двома нормалізованими наборами позначок."""
        a_arr = np.array(a, dtype=np.float32)
        b_arr = np.array(b, dtype=np.float32)
        return float(np.mean((a_arr - b_arr) ** 2))

    def _trigger_custom_gesture(self, name):
        """Виконує дію, прив’язану до користувацького жесту."""
        gdata = self.custom_gestures.get(name)
        if not gdata:
            print(f"[Зір] Не знайдено користувацький жест: {name}")
            return
        action_type = gdata.get("action_type")
        action_value = gdata.get("action_value")
        if action_type == "voice":
            # Виконуємо голосову команду через ядро
            if self.core:
                print(f"[Зір] Виконання голосової команди з жесту '{name}': {action_value}")
                self.core.process_text_input(action_value)
        elif action_type == "key":
            # Імітуємо натискання клавіші/комбінації
            try:
                print(f"[Зір] Виконання клавіатурної дії з жесту '{name}': {action_value}")
                # Підтримка комбінацій типу 'ctrl+shift+a'
                parts = action_value.split('+')
                if len(parts) > 1:
                    pyautogui.hotkey(*parts)
                else:
                    pyautogui.press(action_value)
            except Exception as e:
                print(f"[Зір] Помилка виконання клавіатурної дії: {e}")
        else:
            print(f"[Зір] Невідома тип дії '{action_type}' для жесту '{name}'")

# Global instance
gesture_controller_instance = QGestureController()
