import webview
import pywinstyles
import threading
import time

def apply_blur(window):
    # Wait for the window to be created and active
    time.sleep(1.5)
    try:
        # Find window HWND
        hwnd = window.native
        print(f"Native window handle (HWND): {hwnd}")
        
        # Apply mica or acrylic style
        pywinstyles.apply_style(hwnd, "mica")
        print("Successfully applied Mica style to WebView2 window!")
    except Exception as e:
        print(f"Error applying style: {e}")

html_content = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body {
            background: rgba(15, 15, 21, 0.4);
            margin: 0;
            padding: 20px;
            font-family: 'Segoe UI', sans-serif;
            color: white;
            overflow: hidden;
            height: 100vh;
        }
        .card {
            background: rgba(30, 30, 40, 0.35);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 16px;
            padding: 20px;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        }
    </style>
</head>
<body>
    <div class="card">
        <h2>Q Assistant Web View Test</h2>
        <p>This is a transparent web view with Acrylic/Mica backdrop.</p>
    </div>
</body>
</html>
"""

if __name__ == "__main__":
    # Create webview window
    # easy_drag=True makes the whole window draggable when clicking on background
    window = webview.create_window(
        "Q Assistant Web Test", 
        html=html_content,
        width=600, 
        height=400,
        transparent=True
    )
    
    # Run style applier in a background thread
    threading.Thread(target=apply_blur, args=(window,), daemon=True).start()
    
    # Start webview
    webview.start()
