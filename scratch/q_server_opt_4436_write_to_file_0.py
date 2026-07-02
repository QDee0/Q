import os
import json
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from app_config import load_config

app = FastAPI(title="Q Assistant Web Server")

# Global connections state
active_daemon_websocket = None
connected_web_websockets = []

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
            # Replace placeholder passcode info
            content = content.replace("{{PASSCODE}}", PASSCODE)
            return HTMLResponse(content=content)
    return HTMLResponse(content="<h1>Помилка: Файл templates/index.html не знайдено!</h1>", status_code=404)

@app.websocket("/ws/daemon")
async def websocket_daemon(websocket: WebSocket):
    """WebSocket endpoint for the local PC client (q_daemon.py)."""
    global active_daemon_websocket
    await websocket.accept()
    active_daemon_websocket = websocket
    print("[Server] Локальний демон Q підключився!")
    
    # Notify daemon about current web clients count to control screenshot feed
    await websocket.send_json({
        "type": "web_clients_count",
        "count": len(connected_web_websockets)
    })
    
    try:
        while True:
            # Receive messages from local daemon
            data = await websocket.receive_text()
            msg = json.loads(data)
            
            # Broadcast daemon logs, screenshots, and replies to all web browsers
            dead_sockets = []
            for ws in connected_web_websockets:
                try:
                    await ws.send_text(data)
                except Exception:
                    dead_sockets.append(ws)
            
            # Clean up disconnected web clients
            for ws in dead_sockets:
                if ws in connected_web_websockets:
                    connected_web_websockets.remove(ws)
                    
    except WebSocketDisconnect:
        print("[Server] Локальний демон Q відключився!")
    finally:
        active_daemon_websocket = None

@app.websocket("/ws/web")
async def websocket_web(websocket: WebSocket):
    """WebSocket endpoint for the remote Web UI dashboard."""
    global active_daemon_websocket
    await websocket.accept()
    connected_web_websockets.append(websocket)
    print(f"[Server] Веб-клієнт підключився! Всього веб-клієнтів: {len(connected_web_websockets)}")
    
    # Notify daemon of the connection so it starts sending screenshot feeds
    if active_daemon_websocket:
        try:
            await active_daemon_websocket.send_json({
                "type": "web_clients_count",
                "count": len(connected_web_websockets)
            })
        except Exception:
            pass
            
    try:
        while True:
            # Receive command messages from the Web UI dashboard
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
                
            # Forward action to daemon
            if active_daemon_websocket:
                try:
                    await active_daemon_websocket.send_text(data)
                except Exception as e:
                    print(f"[Server] Помилка надсилання команди демону: {e}")
                    await websocket.send_json({
                        "type": "system_error",
                        "message": "Демон не відповідає."
                    })
            else:
                await websocket.send_json({
                    "type": "system_error",
                    "message": "Локальний демон Q офлайн."
                })
                
    except WebSocketDisconnect:
        print("[Server] Веб-клієнт відключився.")
    finally:
        if websocket in connected_web_websockets:
            connected_web_websockets.remove(websocket)
        print(f"[Server] Клієнт відключився. Залишилось веб-клієнтів: {len(connected_web_websockets)}")
        
        # Notify daemon to stop screenshots if no web clients are active
        if active_daemon_websocket:
            try:
                await active_daemon_websocket.send_json({
                    "type": "web_clients_count",
                    "count": len(connected_web_websockets)
                })
            except Exception:
                pass

def run_server(core=None):
    # core argument is kept for compatibility with GUI startup calls
    cfg = load_config()
    host = cfg.get("server_host", "0.0.0.0")
    port = cfg.get("server_port", 8000)
    print(f"[Server] Запуск FastAPI сервера на {host}:{port}")
    print(f"[Server] Ключ доступу Web UI: {PASSCODE}")
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    run_server()
