import os
import cv2
import numpy as np
import pyautogui
import supervision as sv

def get_annotated_screenshot():
    """Takes a screenshot of the user's desktop, queries active window positions,
    and draws colored bounding boxes and coordinates using the supervision library.
    Returns the absolute file path of the annotated image.
    """
    try:
        # 1. Take screen capture
        screenshot = pyautogui.screenshot()
        img = np.array(screenshot)
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        h, w, c = img.shape
        
        # 2. Query all active windows on screen via pyautogui
        windows = pyautogui.getAllWindows()
        xyxy_list = []
        labels = []
        
        for win in windows:
            # We filter out minimized, invisible or empty-titled background processes
            # Also ignore the taskbar or desktop itself if they span the whole screen without useful inputs
            if win.title and win.width > 100 and win.height > 100:
                if win.title.lower() in ["program manager", "desktop", "пуск", "start"]:
                    continue
                
                left = max(0, win.left)
                top = max(0, win.top)
                right = min(w, win.left + win.width)
                bottom = min(h, win.top + win.height)
                
                if right > left and bottom > top:
                    xyxy_list.append([left, top, right, bottom])
                    # Label contains shortened title and coordinates (useful for AI clicking)
                    short_title = win.title[:25]
                    labels.append(f"{short_title} ({left},{top})")
                    
        # 3. Apply bounding boxes and labels via supervision
        if xyxy_list:
            xyxy = np.array(xyxy_list, dtype=np.float32)
            detections = sv.Detections(xyxy=xyxy)
            
            # Using supervision's BoundingBoxAnnotator
            box_annotator = sv.BoundingBoxAnnotator(
                color=sv.Color.from_hex("#1f538d"),  # Q Assistant accent color
                thickness=2
            )
            # Using supervision's LabelAnnotator for text overlay
            label_annotator = sv.LabelAnnotator(
                color=sv.Color.from_hex("#1f538d"),
                text_color=sv.Color.WHITE,
                text_scale=0.5,
                text_thickness=1
            )
            
            annotated_img = box_annotator.annotate(scene=img, detections=detections)
            annotated_img = label_annotator.annotate(scene=annotated_img, detections=detections, labels=labels)
        else:
            annotated_img = img
            
        # 4. Save file for preview and LLM sending
        temp_path = os.path.abspath("temp_screenshot_annotated.jpg")
        cv2.imwrite(temp_path, annotated_img)
        print(f"[Зір] Створено анотований скріншот екрану: {temp_path}")
        return temp_path
        
    except Exception as e:
        print(f"[Зір] Помилка анотування скріншоту: {e}")
        # Fallback to plain screenshot
        try:
            temp_path = os.path.abspath("temp_screenshot_plain.jpg")
            pyautogui.screenshot(temp_path)
            return temp_path
        except:
            return None
