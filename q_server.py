import os
import io
import json
import base64
import asyncio
import threading
import pyautogui
from PIL import ImageGrab
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from app_config import load_config

app = FastAPI(title="Q Assistant Web Server")

# Global connections state
connected_web_websockets = []
core_instance = None
server_loop = None
screenshot_task = None

# Load auth key as server passcode
config = load_config()
PASSCODE = config.get("telegram_auth_key", "Q-ADMIN")

@app.get("/", response_class=HTMLResponse)
async def get_index():
    """Serves the remote web control dashboard."""
    template_path = os.path.join("templates", "index.html")
    if os.path.exists(template_path):
        with open(template_path, "r", encoding="utf-8") as f:
            content = f.read()
            # Replace passcode dynamically
            content = content.replace("{{PASSCODE}}", PASSCODE)
            return HTMLResponse(content=content)
    return HTMLResponse(content="<h1>Помилка: Файл templates/index.html не знайдено!</h1>", status_code=404)

def capture_screenshot_base64():
    """Captures desktop screen, scales down for speed, and converts to base64 JPEG."""
    try:
        img = ImageGrab.grab()
        # Scale down for efficient network transfer
        img.thumbnail((800, 450))
        
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=60)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")
    except Exception as e:
        print(f"[Server] Помилка знімка екрана: {e}")
        return ""

async def screenshot_sender_loop():
    """Periodically captures and sends screenshots directly to all connected web clients."""
    print("[Server] Запуск циклу трансляції екрана хоста.")
    while len(connected_web_websockets) > 0:
        try:
            img_data = capture_screenshot_base64()
            if img_data:
                msg = json.dumps({
                    "type": "screenshot",
                    "data": img_data
                })
                dead_sockets = []
                for ws in connected_web_websockets:
                    try:
                        await ws.send_text(msg)
                    except Exception:
                        dead_sockets.append(ws)
                for ws in dead_sockets:
                    if ws in connected_web_websockets:
                        connected_web_websockets.remove(ws)
        except Exception as e:
            print(f"[Server] Помилка циклу скріншотів: {e}")
        # Capture screen every 1.5 seconds to conserve CPU
        await asyncio.sleep(1.5)
    print("[Server] Цикл трансляції екрана зупинено (немає глядачів).")

@app.websocket("/ws/web")
async def websocket_web(websocket: WebSocket):
    """WebSocket endpoint for the remote Web UI dashboard."""
    global screenshot_task
    await websocket.accept()
    connected_web_websockets.append(websocket)
    print(f"[Server] Веб-клієнт підключився! Всього веб-клієнтів: {len(connected_web_websockets)}")
    
    # Start screen capture loop if this is the first client
    if len(connected_web_websockets) == 1:
        if screenshot_task is None or screenshot_task.done():
            screenshot_task = asyncio.create_task(screenshot_sender_loop())
            
    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            
            # Verify Web Passcode for security
            client_passcode = msg.get("passcode")
            if client_passcode != PASSCODE:
                await websocket.send_json({
                    "type": "auth_error",
                    "message": "Неправильний ключ доступу!"
                })
                continue
                
            msg_type = msg.get("type")
            if msg_type == "command":
                text_cmd = msg.get("text")
                print(f"[Server] Отримано команду від Web UI: {text_cmd}")
                if core_instance:
                    # Run processing in a separate daemon thread to avoid blocking FastAPI event loop
                    threading.Thread(
                        target=core_instance.process_text_input,
                        args=(text_cmd,),
                        daemon=True
                    ).start()
                else:
                    await websocket.send_json({
                        "type": "system_error",
                        "message": "Ядро Q не ініціалізовано."
                    })
                    
            elif msg_type == "action":
                action = msg.get("action")
                print(f"[Server] Отримано системну дію: {action}")
                try:
                    if action == "lock":
                        os.system("rundll32.exe user32.dll,LockWorkStation")
                    elif action == "shutdown":
                        os.system("shutdown /s /t 5")
                    elif action == "play_pause":
                        pyautogui.press('playpause')
                    elif action == "volume_up":
                        pyautogui.press('volumeup')
                    elif action == "volume_down":
                        pyautogui.press('volumedown')
                    elif action == "mute":
                        pyautogui.press('volumemute')
                    elif action == "stop":
                        if core_instance:
                            core_instance.stop_current_task()
                except Exception as action_err:
                    print(f"[Server] Помилка виконання системної дії {action}: {action_err}")
                    
    except WebSocketDisconnect:
        print("[Server] Веб-клієнт відключився.")
    finally:
        if websocket in connected_web_websockets:
            connected_web_websockets.remove(websocket)
        print(f"[Server] Клієнт відключився. Залишилось веб-клієнтів: {len(connected_web_websockets)}")

@app.on_event("startup")
async def startup_event():
    global server_loop
    server_loop = asyncio.get_running_loop()
    print("[Server] Event loop сервера збережено.")

def web_chat_reply_callback(sender, content, msg_type):
    """Callback linked to core.chat_callback. Redirects all chat updates to remote web clients."""
    if not server_loop:
        return
    msg = json.dumps({
        "type": "chat",
        "sender": sender,
        "text": content,
        "msg_type": msg_type
    })
    
    async def send_to_all():
        dead_sockets = []
        for ws in connected_web_websockets:
            try:
                await ws.send_text(msg)
            except Exception:
                dead_sockets.append(ws)
        for ws in dead_sockets:
            if ws in connected_web_websockets:
                connected_web_websockets.remove(ws)
                
    asyncio.run_coroutine_threadsafe(send_to_all(), server_loop)

def run_server(core=None):
    global core_instance
    if core:
        core_instance = core
        # Register the web sync callback to capture and broadcast core's speech/chat log
        core_instance.chat_callback = web_chat_reply_callback
        if not core_instance.is_running:
            core_instance.start()
            
    cfg = load_config()
    host = cfg.get("server_host", "0.0.0.0")
    port = cfg.get("server_port", 8000)
    print(f"[Server] Запуск FastAPI сервера на {host}:{port} в inline-режимі")
    print(f"[Server] Ключ доступу Web UI: {PASSCODE}")
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    run_server()
