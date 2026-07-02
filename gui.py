import os
import sys
import threading
import tkinter as tk
import customtkinter as ctk
from PIL import Image
import pystray

from main import AssistantCore
from app_config import load_config, save_config
from shortcuts_manager import load_shortcuts, save_shortcuts
from memory_manager import load_memorized_commands, save_memorized_commands, add_memorized_command
from rag_manager import rag_instance

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class CollapsibleFrame(ctk.CTkFrame):
    def __init__(self, parent, title="", **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.is_expanded = False
        
        self.header_btn = ctk.CTkButton(
            self, 
            text="▶  " + title, 
            anchor="w", 
            fg_color="#161622", 
            hover_color="#2b2b3d", 
            text_color="#f8fafc",
            font=("Segoe UI", 12, "bold"),
            height=34,
            corner_radius=8,
            command=self.toggle
        )
        self.header_btn.pack(fill="x", padx=2, pady=2)
        
        self.content_frame = ctk.CTkFrame(self, fg_color="#0f0f15", border_width=1, border_color="#2b2b3d", corner_radius=8)
        
    def toggle(self):
        if self.is_expanded:
            self.content_frame.pack_forget()
            self.header_btn.configure(text=self.header_btn.cget("text").replace("▼", "▶"))
            self.is_expanded = False
        else:
            self.content_frame.pack(fill="x", expand=True, padx=5, pady=3)
            self.header_btn.configure(text=self.header_btn.cget("text").replace("▶", "▼"))
            self.is_expanded = True

class TextRedirector(object):
    def __init__(self, widget):
        self.widget = widget
        try:
            with open("session.log", "w", encoding="utf-8") as f:
                f.write("=== LOG SESSION START ===\r\n")
        except:
            pass

    def write(self, str_data):
        self.widget.after(0, self._append_text, str_data)
        try:
            with open("session.log", "a", encoding="utf-8") as f:
                f.write(str_data)
        except:
            pass

    def flush(self):
        pass

    def isatty(self):
        return False
        
    def _append_text(self, text):
        self.widget.configure(state="normal")
        self.widget.insert("end", text)
        self.widget.see("end")
        self.widget.configure(state="disabled")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Q Assistant")
        self.geometry("800x600")
        
        self.protocol("WM_DELETE_WINDOW", self.hide_window)
        
        self.core = AssistantCore()
        self.hud_widget = None
        self.is_active = False
        
        # Color Theme Constants (Glassmorphism & Cyberpunk)
        self.BG_MAIN = "#0f0f15"          # Глибокий вугільно-чорний
        self.BG_SIDEBAR = "#161622"       # Темний слейт
        self.BG_CARD = "#1c1c28"          # Картковий/контейнерний фон
        self.BORDER_COLOR = "#2b2b3d"     # Колір рамок
        
        self.COLOR_ACCENT = "#6366f1"     # Indigo
        self.COLOR_ACCENT_HOVER = "#4f46e5"
        
        self.COLOR_GREEN = "#10b981"      # Emerald green
        self.COLOR_GREEN_HOVER = "#059669"
        
        self.COLOR_RED = "#ef4444"        # Rose red
        self.COLOR_RED_HOVER = "#dc2626"
        
        self.COLOR_PURPLE = "#8b5cf6"     # Violet
        self.COLOR_PURPLE_HOVER = "#7c3aed"
        
        self.COLOR_TEXT_PRIMARY = "#f8fafc"
        self.COLOR_TEXT_MUTED = "#94a3b8"
        
        self.configure(fg_color=self.BG_MAIN)
        try:
            import pywinstyles
            pywinstyles.apply_style(self, "mica")
        except Exception as e:
            print(f"[Система] Не вдалося застосувати ефект Acrylic: {e}")
        
        # Сітка: 2 колонки
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        
        # 1. Бокова панель (Sidebar)
        self.sidebar_frame = ctk.CTkFrame(self, width=80, corner_radius=0, fg_color="transparent", border_width=1, border_color=self.BORDER_COLOR)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_propagate(False)
        self.sidebar_frame.grid_rowconfigure(11, weight=1) # Spacer row configured to push service buttons down
        
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Q", font=("Segoe UI", 28, "bold"), text_color=self.COLOR_ACCENT)
        self.logo_label.grid(row=0, column=0, padx=10, pady=(15, 2))
        
        self.logo_sub = ctk.CTkLabel(self.sidebar_frame, text="OS ENGINE", font=("Segoe UI", 8, "bold"), text_color=self.COLOR_TEXT_MUTED)
        self.logo_sub.grid(row=1, column=0, padx=10, pady=(0, 15))
        
        btn_kwargs = {
            "fg_color": "transparent",
            "text_color": self.COLOR_TEXT_MUTED,
            "hover_color": self.BORDER_COLOR,
            "anchor": "center",
            "corner_radius": 8,
            "font": ("Segoe UI", 10),
            "height": 44,
            "width": 68
        }
        
        self.btn_nav_chat = ctk.CTkButton(self.sidebar_frame, text="💬\nЧат", command=lambda: self.select_frame("chat"), **btn_kwargs)
        self.btn_nav_chat.grid(row=2, column=0, padx=6, pady=3)
        
        self.btn_nav_settings = ctk.CTkButton(self.sidebar_frame, text="⚙️\nОпції", command=lambda: self.select_frame("settings"), **btn_kwargs)
        self.btn_nav_settings.grid(row=3, column=0, padx=6, pady=3)
        
        self.btn_nav_shortcuts = ctk.CTkButton(self.sidebar_frame, text="⚡\nКмд", command=lambda: self.select_frame("shortcuts"), **btn_kwargs)
        self.btn_nav_shortcuts.grid(row=4, column=0, padx=6, pady=3)
        
        self.btn_nav_memory = ctk.CTkButton(self.sidebar_frame, text="🧠\nПам", command=lambda: self.select_frame("memory"), **btn_kwargs)
        self.btn_nav_memory.grid(row=5, column=0, padx=6, pady=3)
        
        self.btn_nav_console = ctk.CTkButton(self.sidebar_frame, text="📜\nЛог", command=lambda: self.select_frame("console"), **btn_kwargs)
        self.btn_nav_console.grid(row=6, column=0, padx=6, pady=3)
        
        self.btn_nav_rag = ctk.CTkButton(self.sidebar_frame, text="📚\nRAG", command=lambda: self.select_frame("rag"), **btn_kwargs)
        self.btn_nav_rag.grid(row=7, column=0, padx=6, pady=3)
        
        self.btn_nav_telegram = ctk.CTkButton(self.sidebar_frame, text="✈️\nTG", command=lambda: self.select_frame("telegram"), **btn_kwargs)
        self.btn_nav_telegram.grid(row=8, column=0, padx=6, pady=3)
        
        self.btn_nav_integrations = ctk.CTkButton(self.sidebar_frame, text="🔑\nМод", command=lambda: self.select_frame("integrations"), **btn_kwargs)
        self.btn_nav_integrations.grid(row=9, column=0, padx=6, pady=3)
        
        self.btn_nav_info = ctk.CTkButton(self.sidebar_frame, text="ℹ️\nІнфо", command=lambda: self.select_frame("info"), **btn_kwargs)
        self.btn_nav_info.grid(row=10, column=0, padx=6, pady=3)
        
        self.btn_full_restart = ctk.CTkButton(
            self.sidebar_frame, 
            text="🔄\nРест", 
            fg_color=self.COLOR_ACCENT, 
            hover_color=self.COLOR_ACCENT_HOVER, 
            font=("Segoe UI", 9, "bold"),
            corner_radius=8,
            height=40,
            width=68,
            command=self.restart_app
        )
        self.btn_full_restart.grid(row=12, column=0, padx=6, pady=(15, 3), sticky="s")
        
        self.btn_full_exit = ctk.CTkButton(
            self.sidebar_frame, 
            text="❌\nВих", 
            fg_color=self.COLOR_RED, 
            hover_color=self.COLOR_RED_HOVER, 
            font=("Segoe UI", 9, "bold"),
            corner_radius=8,
            height=40,
            width=68,
            command=self.quit_window_from_btn
        )
        self.btn_full_exit.grid(row=13, column=0, padx=6, pady=(3, 15), sticky="s")
        
        # 2. Головний контейнер для Екранів
        self.main_container = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_container.grid(row=0, column=1, sticky="nsew")
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)
        
        # Екрани
        self.frame_chat = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.frame_settings = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.frame_shortcuts = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.frame_memory = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.frame_console = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.frame_rag = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.frame_telegram = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.frame_integrations = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.frame_info = ctk.CTkFrame(self.main_container, fg_color="transparent")
        
        # Для того, щоб вони займали весь простір і перекривали один одного:
        for f in [self.frame_chat, self.frame_settings, self.frame_shortcuts, self.frame_memory, self.frame_console, self.frame_rag, self.frame_telegram, self.frame_integrations, self.frame_info]:
            f.grid(row=0, column=0, sticky="nsew")
        
        # Налаштування кожного екрану
        self.setup_chat_frame()
        self.setup_settings_frame()
        self.setup_shortcuts_frame()
        self.setup_memory_frame()
        self.setup_console_frame()
        self.setup_rag_frame()
        self.setup_telegram_frame()
        self.setup_integrations_frame()
        self.setup_info_frame()
        
        self.tray_icon = None
        
        # Link chat callback
        self.core.chat_callback = self.add_chat_bubble
        self.current_hud_state = "sleeping"
        self.core.hud_status_callback = self.update_hud_state
        
        # Початкове вікно встановлюємо як "Чат"
        self.select_frame("chat")
        
        # Гарантуємо роботу гарячих клавіш копіювання/вставки для кириличної розкладки
        self.setup_clipboard_bindings()
        
        cfg = load_config()
        if cfg.get("auto_listen", False):
            self.after(1000, self.toggle_assistant)

    def setup_autostart(self, enable):
        try:
            startup_dir = os.path.join(os.getenv('APPDATA'), r"Microsoft\Windows\Start Menu\Programs\Startup")
            vbs_path = os.path.join(startup_dir, "Q_Assistant.vbs")
            if enable:
                bat_path = os.path.abspath("start_q.bat")
                vbs_content = f'Set WshShell = CreateObject("WScript.Shell")\r\nWshShell.Run chr(34) & "{bat_path}" & chr(34), 0\r\nSet WshShell = Nothing'
                with open(vbs_path, "w", encoding="utf-16") as f:
                    f.write(vbs_content)
            else:
                if os.path.exists(vbs_path):
                    os.remove(vbs_path)
        except Exception as e:
            print(f"[Система] Помилка налаштування автозапуску: {e}")

    def select_frame(self, frame_name):
        # Відновлюємо кольори всіх навігаційних кнопок:
        for btn in [
            self.btn_nav_chat, self.btn_nav_settings, self.btn_nav_shortcuts,
            self.btn_nav_memory, self.btn_nav_console, self.btn_nav_rag,
            self.btn_nav_telegram, self.btn_nav_integrations, self.btn_nav_info
        ]:
            btn.configure(fg_color="transparent", text_color=self.COLOR_TEXT_MUTED)
        
        # Відображаємо відповідний фрейм та виділяємо активну кнопку:
        if frame_name == "chat":
            self.frame_chat.tkraise()
            self.btn_nav_chat.configure(fg_color=self.COLOR_ACCENT, text_color=self.COLOR_TEXT_PRIMARY)
        elif frame_name == "settings":
            self.frame_settings.tkraise()
            self.btn_nav_settings.configure(fg_color=self.COLOR_ACCENT, text_color=self.COLOR_TEXT_PRIMARY)
        elif frame_name == "shortcuts":
            self.frame_shortcuts.tkraise()
            self.btn_nav_shortcuts.configure(fg_color=self.COLOR_ACCENT, text_color=self.COLOR_TEXT_PRIMARY)
        elif frame_name == "memory":
            self.frame_memory.tkraise()
            self.btn_nav_memory.configure(fg_color=self.COLOR_ACCENT, text_color=self.COLOR_TEXT_PRIMARY)
        elif frame_name == "console":
            self.frame_console.tkraise()
            self.btn_nav_console.configure(fg_color=self.COLOR_ACCENT, text_color=self.COLOR_TEXT_PRIMARY)
        elif frame_name == "rag":
            self.frame_rag.tkraise()
            self.btn_nav_rag.configure(fg_color=self.COLOR_ACCENT, text_color=self.COLOR_TEXT_PRIMARY)
        elif frame_name == "telegram":
            self.frame_telegram.tkraise()
            self.btn_nav_telegram.configure(fg_color=self.COLOR_ACCENT, text_color=self.COLOR_TEXT_PRIMARY)
        elif frame_name == "integrations":
            self.frame_integrations.tkraise()
            self.btn_nav_integrations.configure(fg_color=self.COLOR_ACCENT, text_color=self.COLOR_TEXT_PRIMARY)
        elif frame_name == "info":
            self.frame_info.tkraise()
            self.btn_nav_info.configure(fg_color=self.COLOR_ACCENT, text_color=self.COLOR_TEXT_PRIMARY)

    def setup_chat_frame(self):
        # Верхня панель (Статус і кнопки)
        self.top_frame = ctk.CTkFrame(self.frame_chat, fg_color=self.BG_SIDEBAR, border_width=1, border_color=self.BORDER_COLOR, corner_radius=12)
        self.top_frame.pack(fill="x", pady=(15, 10), padx=20, ipady=4)
        
        lbl_title = ctk.CTkLabel(self.top_frame, text="Chat with Q Assistant", font=("Segoe UI", 16, "bold"), text_color=self.COLOR_TEXT_PRIMARY)
        lbl_title.pack(side="left", padx=(15, 8), pady=8)
        
        self.lbl_status = ctk.CTkLabel(self.top_frame, text="● Вимкнено", font=("Segoe UI", 13, "bold"), text_color=self.COLOR_RED)
        self.lbl_status.pack(side="left", padx=8, pady=8)
        
        self.btn_stop_action = ctk.CTkButton(
            self.top_frame, 
            text="🛑", 
            fg_color=self.COLOR_RED, 
            hover_color=self.COLOR_RED_HOVER, 
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 14),
            corner_radius=17,
            height=34,
            width=34,
            command=self.core.stop_current_task
        )
        self.btn_stop_action.pack(side="right", padx=(4, 15), pady=8)
        
        self.btn_hud = ctk.CTkButton(
            self.top_frame, 
            text="🔮", 
            command=self.toggle_hud, 
            fg_color=self.BG_CARD, 
            hover_color=self.BORDER_COLOR, 
            border_width=1, 
            border_color=self.BORDER_COLOR, 
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 14),
            corner_radius=17,
            height=34,
            width=34
        )
        self.btn_hud.pack(side="right", padx=4, pady=8)
        
        self.btn_gestures = ctk.CTkButton(
            self.top_frame, 
            text="👋", 
            command=self.toggle_gestures, 
            fg_color=self.BG_CARD, 
            hover_color=self.BORDER_COLOR, 
            border_width=1, 
            border_color=self.BORDER_COLOR, 
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 14),
            corner_radius=17,
            height=34,
            width=34
        )
        self.btn_gestures.pack(side="right", padx=4, pady=8)
        
        self.btn_toggle = ctk.CTkButton(
            self.top_frame, 
            text="▶", 
            command=self.toggle_assistant, 
            fg_color=self.COLOR_GREEN, 
            hover_color=self.COLOR_GREEN_HOVER, 
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 14),
            corner_radius=17,
            height=34,
            width=34
        )
        self.btn_toggle.pack(side="right", padx=4, pady=8)
        
        # Вікно чату
        self.chat_history = ctk.CTkScrollableFrame(self.frame_chat, fg_color=self.BG_MAIN, border_width=1, border_color=self.BORDER_COLOR, corner_radius=12)
        self.chat_history.pack(fill="both", expand=True, padx=20, pady=(5, 5))
        
        # Рядок швидких дій (плитки)
        self.quick_actions_frame = ctk.CTkFrame(self.frame_chat, fg_color="transparent", height=32)
        self.quick_actions_frame.pack(fill="x", padx=20, pady=2)
        self.quick_actions_scroll = ctk.CTkFrame(self.quick_actions_frame, fg_color="transparent")
        self.quick_actions_scroll.pack(fill="both", expand=True)
        self.load_quick_actions()
        
        # Звукова хвиля (Canvas)
        self.wave_canvas = tk.Canvas(self.frame_chat, height=44, bg=self.BG_MAIN, highlightthickness=0)
        self.wave_canvas.pack(fill="x", padx=20, pady=2)
        self.wave_phase = 0.0
        self.wave_running = True
        self.animate_wave()
        
        # Ввід
        input_container = ctk.CTkFrame(self.frame_chat, fg_color=self.BG_CARD, border_width=1, border_color=self.BORDER_COLOR, corner_radius=20)
        input_container.pack(fill="x", pady=(5, 15), padx=20)
        
        self.txt_input = ctk.CTkEntry(
            input_container, 
            placeholder_text="Введіть команду або запитайте К'ю...", 
            fg_color="transparent", 
            border_width=0,
            text_color=self.COLOR_TEXT_PRIMARY,
            placeholder_text_color=self.COLOR_TEXT_MUTED,
            font=("Segoe UI", 12),
            height=38
        )
        self.txt_input.pack(side="left", fill="x", expand=True, padx=(15, 5), pady=2)
        self.txt_input.bind("<Return>", self.send_text_command)
        self.txt_input.bind("<KeyRelease>", self.on_input_key_release)
        
        self.btn_send = ctk.CTkButton(
            input_container, 
            text="🎤", 
            command=self.handle_send_or_mic, 
            fg_color=self.COLOR_ACCENT, 
            hover_color=self.COLOR_ACCENT_HOVER, 
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 16),
            height=32,
            width=32,
            corner_radius=16
        )
        self.btn_send.pack(side="right", padx=(5, 8), pady=2)
        
        self.add_chat_bubble("Система", "Вітаю! К'ю готовий до роботи. Натисніть 'Увімкнути К'ю' або введіть команду.", "system")

    def load_quick_actions(self):
        # Очищення попередніх віджетів
        for widget in self.quick_actions_scroll.winfo_children():
            widget.destroy()
            
        import json
        actions_file = "quick_actions.json"
        
        default_actions = [
            {"label": "🎮 Discord", "command": "запусти Discord"},
            {"label": "🎵 Spotify", "command": "запусти Spotify"},
            {"label": "🧹 Очистити", "command": "очистити чат"},
            {"label": "📷 Скріншот", "command": "зроби скріншот"}
        ]
        
        if not os.path.exists(actions_file):
            try:
                with open(actions_file, "w", encoding="utf-8") as f:
                    json.dump(default_actions, f, ensure_ascii=False, indent=4)
            except Exception as e:
                print(f"[Помилка] Створення quick_actions.json: {e}")
                
        actions = default_actions
        if os.path.exists(actions_file):
            try:
                with open(actions_file, "r", encoding="utf-8") as f:
                    actions = json.load(f)
            except Exception as e:
                print(f"[Помилка] Читання quick_actions.json: {e}")
                
        # Відображення плиток
        for act in actions:
            lbl = act["label"]
            cmd = act["command"]
            btn = ctk.CTkButton(
                self.quick_actions_scroll,
                text=lbl,
                fg_color=self.BG_CARD,
                hover_color=self.COLOR_ACCENT,
                border_color=self.BORDER_COLOR,
                border_width=1,
                text_color=self.COLOR_TEXT_PRIMARY,
                font=("Segoe UI", 11, "bold"),
                height=26,
                corner_radius=12,
                command=lambda c=cmd: self.on_quick_action_click(c)
            )
            btn.pack(side="left", padx=4)
            # Bind right click for deletion
            btn.bind("<Button-3>", lambda event, l=lbl: self.on_quick_action_right_click(event, l))
            
        # Кнопка додавання плитки
        btn_add = ctk.CTkButton(
            self.quick_actions_scroll,
            text="➕",
            fg_color="transparent",
            hover_color=self.BORDER_COLOR,
            border_color=self.BORDER_COLOR,
            border_width=1,
            text_color=self.COLOR_ACCENT,
            font=("Segoe UI", 12, "bold"),
            height=26,
            width=26,
            corner_radius=13,
            command=self.show_add_quick_action_dialog
        )
        btn_add.pack(side="left", padx=8)

    def save_quick_actions(self, actions):
        import json
        try:
            with open("quick_actions.json", "w", encoding="utf-8") as f:
                json.dump(actions, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"[Помилка] Збереження quick_actions.json: {e}")

    def on_quick_action_click(self, cmd):
        self.txt_input.delete(0, "end")
        self.txt_input.insert(0, cmd)
        self.send_text_command()

    def on_quick_action_right_click(self, event, label):
        from tkinter import messagebox
        if messagebox.askyesno("Видалення плитки", f"Ви дійсно бажаєте видалити плитку '{label}'?"):
            import json
            actions_file = "quick_actions.json"
            if os.path.exists(actions_file):
                try:
                    with open(actions_file, "r", encoding="utf-8") as f:
                        actions = json.load(f)
                    # Фільтруємо
                    actions = [a for a in actions if a["label"] != label]
                    self.save_quick_actions(actions)
                    self.load_quick_actions()
                except Exception as e:
                    print(f"Помилка видалення плитки: {e}")

    def show_add_quick_action_dialog(self):
        # Створення модального вікна CTkToplevel
        dialog = ctk.CTkToplevel(self)
        dialog.title("Додати швидку дію")
        dialog.geometry("320x180")
        dialog.resizable(False, False)
        dialog.configure(fg_color=self.BG_MAIN)
        dialog.wm_attributes("-topmost", True)
        
        # Центрування
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() // 2) - 160
        y = self.winfo_y() + (self.winfo_height() // 2) - 90
        dialog.geometry(f"+{x}+{y}")
        
        lbl_info = ctk.CTkLabel(dialog, text="Створення нової плитки", font=("Segoe UI", 13, "bold"), text_color=self.COLOR_TEXT_PRIMARY)
        lbl_info.pack(pady=(10, 5))
        
        entry_lbl = ctk.CTkEntry(dialog, placeholder_text="Назва плитки (напр., 🎮 Discord)", fg_color=self.BG_CARD, border_color=self.BORDER_COLOR, width=280)
        entry_lbl.pack(pady=4)
        
        entry_cmd = ctk.CTkEntry(dialog, placeholder_text="Команда (напр., запусти Discord)", fg_color=self.BG_CARD, border_color=self.BORDER_COLOR, width=280)
        entry_cmd.pack(pady=4)
        
        def save():
            lbl_val = entry_lbl.get().strip()
            cmd_val = entry_cmd.get().strip()
            if lbl_val and cmd_val:
                import json
                actions_file = "quick_actions.json"
                actions = []
                if os.path.exists(actions_file):
                    try:
                        with open(actions_file, "r", encoding="utf-8") as f:
                            actions = json.load(f)
                    except:
                        pass
                actions.append({"label": lbl_val, "command": cmd_val})
                self.save_quick_actions(actions)
                self.load_quick_actions()
                dialog.destroy()
                
        btn_save = ctk.CTkButton(dialog, text="Зберегти", fg_color=self.COLOR_ACCENT, hover_color=self.COLOR_ACCENT_HOVER, text_color=self.COLOR_TEXT_PRIMARY, width=100, command=save)
        btn_save.pack(side="left", padx=(30, 10), pady=12)
        
        btn_cancel = ctk.CTkButton(dialog, text="Скасувати", fg_color="gray", hover_color="darkgray", text_color=self.COLOR_TEXT_PRIMARY, width=100, command=dialog.destroy)
        btn_cancel.pack(side="right", padx=(10, 30), pady=12)

    def on_input_key_release(self, event):
        val = self.txt_input.get().strip()
        if val:
            self.btn_send.configure(text="✈️")
        else:
            self.btn_send.configure(text="🎤")

    def handle_send_or_mic(self):
        val = self.txt_input.get().strip()
        if val:
            self.send_text_command()
            self.btn_send.configure(text="🎤")
        else:
            if not self.is_active:
                self.toggle_assistant()
            else:
                import threading
                threading.Thread(target=self.core.on_hotkey, daemon=True).start()

    def update_hud_state(self, state):
        self.current_hud_state = state
        if self.hud_widget and self.hud_widget.winfo_exists():
            try:
                self.hud_widget.set_state(state)
            except:
                pass

    def animate_wave(self):
        if not hasattr(self, "wave_canvas") or not self.wave_canvas.winfo_exists():
            return
            
        self.wave_canvas.delete("all")
        
        # Отримання стану
        import pygame
        try:
            is_speaking = pygame.mixer.Channel(1).get_busy()
        except:
            is_speaking = False
            
        hud_state = getattr(self, "current_hud_state", "sleeping")
        
        # Визначаємо поточний стан асистента
        if not self.is_active:
            wave_state = "inactive"
        elif is_speaking:
            wave_state = "speaking"
        elif hud_state == "thinking":
            wave_state = "thinking"
        elif hud_state == "listening":
            wave_state = "listening"
        else:
            wave_state = "inactive"
            
        # Отримання ширини та висоти полотна
        w = self.wave_canvas.winfo_width()
        h = self.wave_canvas.winfo_height()
        if w < 10: w = 600
        if h < 10: h = 44
        
        center_y = h / 2
        
        if wave_state == "inactive":
            # Малюємо пряму тьмяну лінію
            self.wave_canvas.create_line(10, center_y, w - 10, center_y, fill=self.BORDER_COLOR, width=2)
            self.wave_phase += 0.02
        elif wave_state == "listening":
            # Хвилі Siri-style (Cyan / Blue)
            import math
            self._draw_wave_canvas(center_y, w, 8, 0.02, self.wave_phase, "#6366f1", 2)
            self._draw_wave_canvas(center_y, w, 12, 0.015, self.wave_phase * 1.3, "#00bfff", 2.5)
            self._draw_wave_canvas(center_y, w, 6, 0.025, self.wave_phase * 0.8, "#a2cffe", 1.5)
            self.wave_phase += 0.1
        elif wave_state == "thinking":
            # Зелені плавні хвилі роздумів
            import math
            self._draw_wave_canvas(center_y, w, 10, 0.03, self.wave_phase, "#10b981", 3)
            self._draw_wave_canvas(center_y, w, 5, 0.02, self.wave_phase * 1.5, "#059669", 1.5)
            self.wave_phase += 0.08
        elif wave_state == "speaking":
            # Рожево-фіолетові динамічні хвилі мовлення
            import math
            amp = 14 + 8 * math.sin(self.wave_phase * 2)
            self._draw_wave_canvas(center_y, w, amp, 0.025, self.wave_phase, "#ff007f", 3)
            self._draw_wave_canvas(center_y, w, amp * 0.7, 0.02, self.wave_phase * 1.4, "#8b5cf6", 2)
            self._draw_wave_canvas(center_y, w, amp * 0.4, 0.03, self.wave_phase * 0.7, "#ffffff", 1)
            self.wave_phase += 0.2
            
        self.after(30, self.animate_wave)

    def _draw_wave_canvas(self, center_y, width, max_amp, freq, phase, color, thickness):
        points = []
        start_x, end_x = 10, width - 10
        import math
        # Малюємо лінію з плавним спаданням на кінцях
        for x in range(start_x, end_x, 4):
            envelope = math.sin(math.pi * (x - start_x) / (end_x - start_x))
            amp = max_amp * envelope
            y = center_y + amp * math.sin(freq * x + phase)
            points.append((x, y))
        if len(points) > 1:
            self.wave_canvas.create_line(points, fill=color, width=thickness, smooth=True)

    def add_chat_bubble(self, sender, text, msg_type="system"):
        self.after(0, self._add_chat_bubble_ui, sender, text, msg_type)
        
    def _add_chat_bubble_ui(self, sender, text, msg_type):
        bubble_frame = ctk.CTkFrame(self.chat_history, fg_color="transparent")
        bubble_frame.pack(fill="x", pady=4)
        
        inner_color = self.BG_CARD
        text_color = self.COLOR_TEXT_PRIMARY
        border_width = 1
        border_color = self.BORDER_COLOR
        align = "w"
        
        if msg_type == "user":
            inner_color = self.COLOR_ACCENT
            border_width = 0
            align = "e"
        elif msg_type == "q":
            inner_color = self.BG_CARD
            border_width = 1
            border_color = self.BORDER_COLOR
        elif msg_type == "system":
            inner_color = "transparent"
            border_width = 0
            text_color = self.COLOR_TEXT_MUTED
            
        container = ctk.CTkFrame(bubble_frame, fg_color="transparent")
        if align == "e": 
            container.pack(side="right", padx=10, fill="y")
        else: 
            container.pack(side="left", padx=10, fill="y")
            
        if msg_type != "system":
            lbl_sender = ctk.CTkLabel(
                container, 
                text=sender, 
                font=("Segoe UI", 9, "bold"), 
                text_color=self.COLOR_TEXT_MUTED
            )
            lbl_sender.pack(anchor=align, pady=(0, 2))
            
        bubble = ctk.CTkFrame(
            container, 
            fg_color=inner_color, 
            border_width=border_width, 
            border_color=border_color, 
            corner_radius=12
        )
        bubble.pack(anchor=align)
        
        lbl_msg = ctk.CTkLabel(
            bubble, 
            text=text, 
            text_color=text_color, 
            font=("Segoe UI", 11),
            wraplength=450, 
            justify="left" if align=="w" else "right"
        )
        lbl_msg.pack(padx=14, pady=8)
        
        self.chat_history._parent_canvas.yview_moveto(1.0)
        
        # Notify HUD if active
        if self.hud_widget and self.hud_widget.winfo_exists():
            if msg_type in ["q", "system"] and sender != "Ви":
                import re
                clean_text = re.sub(r'\[.*?\]', '', text).strip()
                if clean_text:
                    self.hud_widget.show_notification(clean_text)

    def setup_settings_frame(self):
        cfg = load_config()
        
        # 1. Tabview for grouping settings
        self.settings_tabview = ctk.CTkTabview(
            self.frame_settings,
            segmented_button_selected_color=self.COLOR_ACCENT,
            segmented_button_selected_hover_color=self.COLOR_ACCENT_HOVER,
            segmented_button_unselected_color=self.BG_SIDEBAR,
            segmented_button_unselected_hover_color=self.BORDER_COLOR,
            fg_color=self.BG_CARD,
            border_width=1,
            border_color=self.BORDER_COLOR
        )
        self.settings_tabview.pack(fill="both", expand=True, padx=15, pady=(15, 5))
        
        tab_general = self.settings_tabview.add("Основні")
        tab_debug = self.settings_tabview.add("Відладка / Чутливість")
        
        inner_frame_general = ctk.CTkScrollableFrame(tab_general, fg_color="transparent")
        inner_frame_general.pack(fill="both", expand=True)
        
        inner_frame_debug = ctk.CTkScrollableFrame(tab_debug, fg_color="transparent")
        inner_frame_debug.pack(fill="both", expand=True)

        # ----------------- Основні Налаштування (General Tab) -----------------
        ctk.CTkLabel(inner_frame_general, text="Імена (через кому):").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.entry_names = ctk.CTkEntry(inner_frame_general, width=300)
        self.entry_names.grid(row=0, column=1, padx=10, pady=10)
        self.entry_names.insert(0, ", ".join(cfg.get("wake_words", [])))
        
        ctk.CTkLabel(inner_frame_general, text="Гаряча клавіша:").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.entry_hotkey = ctk.CTkEntry(inner_frame_general, width=150)
        self.entry_hotkey.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        self.entry_hotkey.insert(0, cfg.get("hotkey", "ctrl+shift+q"))
        
        ctk.CTkLabel(inner_frame_general, text="ШІ Модель:").grid(row=2, column=0, padx=10, pady=10, sticky="w")
        self.combo_engine = ctk.CTkComboBox(inner_frame_general, values=["gemini", "grok", "groq", "ollama", "ollama-medium", "ollama-fast", "gemma4:e4b", "gpt-oss:20b"])
        self.combo_engine.grid(row=2, column=1, padx=10, pady=10, sticky="w")
        self.combo_engine.set(cfg.get("ai_engine", "gemini"))
        
        ctk.CTkLabel(inner_frame_general, text="Рушій STT:").grid(row=3, column=0, padx=10, pady=10, sticky="w")
        self.combo_stt = ctk.CTkComboBox(inner_frame_general, values=["Google Cloud", "Local Whisper"])
        self.combo_stt.grid(row=3, column=1, padx=10, pady=10, sticky="w")
        self.combo_stt.set("Local Whisper" if cfg.get("stt_engine", "google") == "local_whisper" else "Google Cloud")

        ctk.CTkLabel(inner_frame_general, text="Модель Whisper:").grid(row=4, column=0, padx=10, pady=10, sticky="w")
        self.combo_whisper_size = ctk.CTkComboBox(inner_frame_general, values=["tiny", "base", "small", "medium", "large-v3", "large-v3-turbo"])
        self.combo_whisper_size.grid(row=4, column=1, padx=10, pady=10, sticky="w")
        self.combo_whisper_size.set(cfg.get("whisper_model_size", "base"))

        # Fetch audio devices dynamically (filtering for only active/openable ones)
        import sounddevice as sd
        input_devs = ["default"]
        output_devs = ["default"]
        try:
            devices = sd.query_devices()
            for i, d in enumerate(devices):
                if d['max_input_channels'] > 0:
                    try:
                        s = sd.InputStream(device=i, channels=1, samplerate=int(d['default_samplerate'] or 16000))
                        s.close()
                        input_devs.append(f"{d['name']} ({i})")
                    except Exception:
                        pass
                if d['max_output_channels'] > 0:
                    try:
                        s = sd.OutputStream(device=i, channels=1, samplerate=int(d['default_samplerate'] or 16000))
                        s.close()
                        output_devs.append(f"{d['name']} ({i})")
                    except Exception:
                        pass
        except Exception as e:
            print(f"Помилка отримання списку пристроїв: {e}")

        # Select current mic with name-matching to handle shifted indices
        saved_mic = cfg.get("input_device", "default")
        matched_mic = "default"
        if saved_mic != "default":
            best_score = 0
            import re
            clean_saved = re.sub(r'\s*\(\d+\)$', '', saved_mic).strip().lower()
            clean_saved_clean = clean_saved.replace("микрофон гарнитуры", "").replace("микрофон", "").strip(" -()")
            words_saved = set(re.findall(r'\w+', clean_saved_clean))
            
            for item in input_devs:
                if item == "default": continue
                clean_item = re.sub(r'\s*\(\d+\)$', '', item).strip().lower()
                words_item = set(re.findall(r'\w+', clean_item))
                overlap = words_saved.intersection(words_item)
                overlap = {w for w in overlap if w not in ["device", "sound", "audio", "virtual", "input", "output"]}
                if overlap and len(overlap) > best_score:
                    best_score = len(overlap)
                    matched_mic = item
            if best_score == 0 and saved_mic in input_devs:
                matched_mic = saved_mic
                
        ctk.CTkLabel(inner_frame_general, text="Мікрофон:").grid(row=5, column=0, padx=10, pady=10, sticky="w")
        self.combo_mic = ctk.CTkComboBox(inner_frame_general, values=input_devs, width=300)
        self.combo_mic.grid(row=5, column=1, padx=10, pady=10, sticky="w")
        self.combo_mic.set(matched_mic)

        # Select current speaker with name-matching to handle shifted indices
        saved_speaker = cfg.get("output_device", "default")
        matched_speaker = "default"
        if saved_speaker != "default":
            best_score = 0
            import re
            clean_saved = re.sub(r'\s*\(\d+\)$', '', saved_speaker).strip().lower()
            clean_saved_clean = clean_saved.replace("динамики", "").replace("динамик", "").replace("громкоговоритель", "").strip(" -()")
            words_saved = set(re.findall(r'\w+', clean_saved_clean))
            
            for item in output_devs:
                if item == "default": continue
                clean_item = re.sub(r'\s*\(\d+\)$', '', item).strip().lower()
                words_item = set(re.findall(r'\w+', clean_item))
                overlap = words_saved.intersection(words_item)
                overlap = {w for w in overlap if w not in ["device", "sound", "audio", "virtual", "input", "output"]}
                if overlap and len(overlap) > best_score:
                    best_score = len(overlap)
                    matched_speaker = item
            if best_score == 0 and saved_speaker in output_devs:
                matched_speaker = saved_speaker

        ctk.CTkLabel(inner_frame_general, text="Динамік / Вивід:").grid(row=6, column=0, padx=10, pady=10, sticky="w")
        self.combo_speaker = ctk.CTkComboBox(inner_frame_general, values=output_devs, width=300)
        self.combo_speaker.grid(row=6, column=1, padx=10, pady=10, sticky="w")
        self.combo_speaker.set(matched_speaker)

        self.switch_autostart = ctk.CTkSwitch(inner_frame_general, text="Запускати разом з Windows")
        self.switch_autostart.grid(row=7, column=0, padx=10, pady=10, sticky="w")
        if cfg.get("autostart", False): self.switch_autostart.select()
        else: self.switch_autostart.deselect()
        
        self.switch_autolisten = ctk.CTkSwitch(inner_frame_general, text="Слухати при старті")
        self.switch_autolisten.grid(row=7, column=1, padx=10, pady=10, sticky="w")
        if cfg.get("auto_listen", False): self.switch_autolisten.select()
        else: self.switch_autolisten.deselect()

        ctk.CTkLabel(inner_frame_general, text="FastAPI Хост:").grid(row=8, column=0, padx=10, pady=10, sticky="w")
        self.entry_server_host = ctk.CTkEntry(inner_frame_general, width=150)
        self.entry_server_host.grid(row=8, column=1, padx=10, pady=10, sticky="w")
        self.entry_server_host.insert(0, cfg.get("server_host", "0.0.0.0"))

        ctk.CTkLabel(inner_frame_general, text="FastAPI Порт:").grid(row=9, column=0, padx=10, pady=10, sticky="w")
        self.entry_server_port = ctk.CTkEntry(inner_frame_general, width=100)
        self.entry_server_port.grid(row=9, column=1, padx=10, pady=10, sticky="w")
        self.entry_server_port.insert(0, str(cfg.get("server_port", 8000)))

        # ----------------- Відладка та Чутливість (Debug Tab) -----------------
        # Розділ 1: Керування функціями в реальному часі
        lbl_funcs_title = ctk.CTkLabel(inner_frame_debug, text="Активні функції асистента (реальний час):", font=("Arial", 13, "bold"), text_color="#1f538d")
        lbl_funcs_title.grid(row=0, column=0, columnspan=2, padx=10, pady=(10, 5), sticky="w")
        
        self.switch_debug_assistant = ctk.CTkSwitch(inner_frame_debug, text="Асистент К'ю (активний)", command=self.toggle_assistant)
        self.switch_debug_assistant.grid(row=1, column=0, padx=10, pady=5, sticky="w")
        if self.is_active: self.switch_debug_assistant.select()
        else: self.switch_debug_assistant.deselect()
        
        self.switch_debug_gestures = ctk.CTkSwitch(inner_frame_debug, text="Жест-контроль (камера)", command=self.toggle_gestures)
        self.switch_debug_gestures.grid(row=1, column=1, padx=10, pady=5, sticky="w")
        try:
            from gesture_control import gesture_controller_instance
            if gesture_controller_instance.is_running: self.switch_debug_gestures.select()
            else: self.switch_debug_gestures.deselect()
        except:
            self.switch_debug_gestures.deselect()
            
        self.switch_debug_hud = ctk.CTkSwitch(inner_frame_debug, text="HUD віджет", command=self.toggle_hud)
        self.switch_debug_hud.grid(row=2, column=0, padx=10, pady=5, sticky="w")
        if self.hud_widget and self.hud_widget.winfo_exists(): self.switch_debug_hud.select()
        else: self.switch_debug_hud.deselect()
        
        self.switch_debug_telegram = ctk.CTkSwitch(inner_frame_debug, text="Telegram керування", command=self.toggle_telegram)
        self.switch_debug_telegram.grid(row=2, column=1, padx=10, pady=5, sticky="w")
        if cfg.get("telegram_enabled", False): self.switch_debug_telegram.select()
        else: self.switch_debug_telegram.deselect()
        
        # Розділ 2: Параметри та додаткові функції
        lbl_params_title = ctk.CTkLabel(inner_frame_debug, text="Додаткові налаштування:", font=("Arial", 13, "bold"), text_color="#1f538d")
        lbl_params_title.grid(row=3, column=0, columnspan=2, padx=10, pady=(15, 5), sticky="w")
        
        self.switch_vision = ctk.CTkSwitch(inner_frame_debug, text="Зір (бачити екран)")
        self.switch_vision.grid(row=4, column=0, padx=10, pady=10, sticky="w")
        if cfg.get("vision_enabled", False): self.switch_vision.select()
        else: self.switch_vision.deselect()
        
        self.switch_sandbox = ctk.CTkSwitch(inner_frame_debug, text="Пісочниця Docker (Sandbox)")
        self.switch_sandbox.grid(row=4, column=1, padx=10, pady=10, sticky="w")
        if cfg.get("sandbox_enabled", True): self.switch_sandbox.select()
        else: self.switch_sandbox.deselect()
            
        self.switch_third_person = ctk.CTkSwitch(inner_frame_debug, text="Контекст кімнати (Третя особа)")
        self.switch_third_person.grid(row=5, column=0, padx=10, pady=10, sticky="w")
        if cfg.get("third_person_enabled", True): self.switch_third_person.select()
        else: self.switch_third_person.deselect()
        
        # Розділ 3: Гучність та чутливість
        lbl_sens_title = ctk.CTkLabel(inner_frame_debug, text="Параметри звуку та чутливості VAD:", font=("Arial", 13, "bold"), text_color="#1f538d")
        lbl_sens_title.grid(row=6, column=0, columnspan=2, padx=10, pady=(15, 5), sticky="w")
        
        vol_val = float(cfg.get("voice_volume", 1.0))
        self.lbl_volume = ctk.CTkLabel(inner_frame_debug, text=f"Гучність голосу: {int(vol_val*100)}%")
        self.lbl_volume.grid(row=7, column=0, padx=10, pady=10, sticky="w")
        def on_vol_change(val):
            self.lbl_volume.configure(text=f"Гучність голосу: {int(float(val)*100)}%")
        self.slider_volume = ctk.CTkSlider(inner_frame_debug, from_=0.0, to=1.0, command=on_vol_change)
        self.slider_volume.grid(row=7, column=1, padx=10, pady=10, sticky="w")
        self.slider_volume.set(vol_val)
 
        gain_val = float(cfg.get("mic_gain", 5.0))
        self.lbl_mic_gain = ctk.CTkLabel(inner_frame_debug, text=f"Підсилення мікрофона (Gain): {gain_val:.1f}")
        self.lbl_mic_gain.grid(row=8, column=0, padx=10, pady=10, sticky="w")
        def on_gain_change(val):
            self.lbl_mic_gain.configure(text=f"Підсилення мікрофона (Gain): {float(val):.1f}")
        self.slider_mic_gain = ctk.CTkSlider(inner_frame_debug, from_=1.0, to=25.0, number_of_steps=24, command=on_gain_change)
        self.slider_mic_gain.grid(row=8, column=1, padx=10, pady=10, sticky="w")
        self.slider_mic_gain.set(gain_val)
 
        vad_val = float(cfg.get("speech_threshold", 0.25))
        self.lbl_vad_threshold = ctk.CTkLabel(inner_frame_debug, text=f"Поріг VAD (чутливість): {vad_val:.2f}")
        self.lbl_vad_threshold.grid(row=9, column=0, padx=10, pady=10, sticky="w")
        def on_vad_change(val):
            self.lbl_vad_threshold.configure(text=f"Поріг VAD (чутливість): {float(val):.2f}")
        self.slider_vad_threshold = ctk.CTkSlider(inner_frame_debug, from_=0.05, to=0.95, number_of_steps=18, command=on_vad_change)
        self.slider_vad_threshold.grid(row=9, column=1, padx=10, pady=10, sticky="w")
        self.slider_vad_threshold.set(vad_val)
 
        ctk.CTkLabel(inner_frame_debug, text="Тиша до кінця (сек):").grid(row=10, column=0, padx=10, pady=10, sticky="w")
        self.entry_pause = ctk.CTkEntry(inner_frame_debug, width=100)
        self.entry_pause.grid(row=10, column=1, padx=10, pady=10, sticky="w")
        self.entry_pause.insert(0, str(cfg.get("pause_threshold", 0.7)))
 
        ctk.CTkLabel(inner_frame_debug, text="Очікування команди (сек):").grid(row=11, column=0, padx=10, pady=10, sticky="w")
        self.entry_follow_up = ctk.CTkEntry(inner_frame_debug, width=100)
        self.entry_follow_up.grid(row=11, column=1, padx=10, pady=10, sticky="w")
        self.entry_follow_up.insert(0, str(cfg.get("follow_up_time", 5)))

        # ----------------- Кнопка Збереження -----------------
        self.btn_save_cfg = ctk.CTkButton(
            self.frame_settings, 
            text="Зберегти налаштування", 
            command=self.save_settings,
            fg_color=self.COLOR_ACCENT,
            hover_color=self.COLOR_ACCENT_HOVER,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 12, "bold"),
            corner_radius=8,
            height=36,
            width=200
        )
        self.btn_save_cfg.pack(pady=15)

    def setup_shortcuts_frame(self):
        inner_frame = ctk.CTkFrame(self.frame_shortcuts, fg_color=self.BG_CARD, border_width=1, border_color=self.BORDER_COLOR, corner_radius=12)
        inner_frame.pack(pady=20, padx=20, fill="both", expand=True, ipady=10)
        
        inner_frame.grid_columnconfigure(0, weight=1)
        inner_frame.grid_columnconfigure(1, weight=3)

        ctk.CTkLabel(inner_frame, text="Фраза (напр. 'браузер'):", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, padx=15, pady=8, sticky="e")
        self.entry_sc_key = ctk.CTkEntry(
            inner_frame, 
            width=200,
            fg_color=self.BG_MAIN,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_PRIMARY,
            placeholder_text="голос_команда",
            font=("Segoe UI", 12),
            corner_radius=8
        )
        self.entry_sc_key.grid(row=0, column=1, padx=15, pady=8, sticky="w")
        
        ctk.CTkLabel(inner_frame, text="Шлях до exe:", font=("Segoe UI", 11, "bold")).grid(row=1, column=0, padx=15, pady=8, sticky="e")
        self.entry_sc_val = ctk.CTkEntry(
            inner_frame, 
            width=300,
            fg_color=self.BG_MAIN,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_PRIMARY,
            placeholder_text="C:/Path/to/app.exe",
            font=("Segoe UI", 12),
            corner_radius=8
        )
        self.entry_sc_val.grid(row=1, column=1, padx=15, pady=8, sticky="w")
        
        self.btn_add_sc = ctk.CTkButton(
            inner_frame, 
            text="Додати / Оновити", 
            command=self.add_shortcut,
            fg_color=self.COLOR_ACCENT,
            hover_color=self.COLOR_ACCENT_HOVER,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 12, "bold"),
            corner_radius=8,
            height=34,
            width=150
        )
        self.btn_add_sc.grid(row=2, column=0, columnspan=2, pady=15)
        
        self.textbox_sc = ctk.CTkTextbox(
            inner_frame, 
            width=450, 
            height=200,
            fg_color=self.BG_MAIN,
            border_color=self.BORDER_COLOR,
            border_width=1,
            text_color=self.COLOR_TEXT_MUTED,
            font=("Consolas", 11),
            corner_radius=8
        )
        self.textbox_sc.grid(row=3, column=0, columnspan=2, pady=10, padx=15, sticky="nsew")
        inner_frame.grid_rowconfigure(3, weight=1)
        self.refresh_shortcuts_list()

    def setup_memory_frame(self):
        inner_frame = ctk.CTkFrame(self.frame_memory, fg_color="transparent")
        inner_frame.pack(pady=15, padx=20, fill="both", expand=True)
        
        inner_frame.grid_columnconfigure(0, weight=3)
        inner_frame.grid_columnconfigure(1, weight=2)
        inner_frame.grid_rowconfigure(0, weight=1)
        
        # ЛІВА КОЛОНКА: Збережені команди
        self.memory_left_panel = ctk.CTkFrame(inner_frame, fg_color="transparent")
        self.memory_left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.memory_left_panel.grid_columnconfigure(0, weight=1)
        self.memory_left_panel.grid_rowconfigure(1, weight=1)
        
        lbl = ctk.CTkLabel(self.memory_left_panel, text="🧠 Запам'ятовані команди та навички", font=("Segoe UI", 13, "bold"), text_color=self.COLOR_TEXT_PRIMARY)
        lbl.grid(row=0, column=0, pady=(0, 5), sticky="w")
        
        self.scroll_memory = ctk.CTkScrollableFrame(
            self.memory_left_panel, 
            width=350, 
            height=140,
            fg_color=self.BG_CARD,
            border_width=1,
            border_color=self.BORDER_COLOR,
            corner_radius=12
        )
        self.scroll_memory.grid(row=1, column=0, pady=5, sticky="nsew")
        
        # Форма для додавання/редагування
        form_frame = ctk.CTkFrame(self.memory_left_panel, fg_color=self.BG_CARD, border_width=1, border_color=self.BORDER_COLOR, corner_radius=12)
        form_frame.grid(row=2, column=0, pady=5, sticky="ew")
        form_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(form_frame, text="Оригінальна фраза:", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, padx=10, pady=4, sticky="w")
        self.entry_mem_text = ctk.CTkEntry(
            form_frame, 
            fg_color=self.BG_MAIN,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 11),
            corner_radius=8,
            height=28
        )
        self.entry_mem_text.grid(row=0, column=1, padx=10, pady=4, sticky="ew")
        
        ctk.CTkLabel(form_frame, text="Ключові слова:", font=("Segoe UI", 10, "bold")).grid(row=1, column=0, padx=10, pady=4, sticky="w")
        self.entry_mem_kw = ctk.CTkEntry(
            form_frame, 
            fg_color=self.BG_MAIN,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 11),
            corner_radius=8,
            height=28
        )
        self.entry_mem_kw.grid(row=1, column=1, padx=10, pady=4, sticky="ew")
        
        ctk.CTkLabel(form_frame, text="Тип дії:", font=("Segoe UI", 10, "bold")).grid(row=2, column=0, padx=10, pady=4, sticky="w")
        self.combo_mem_type = ctk.CTkComboBox(
            form_frame, 
            values=["powershell", "python_exec", "text", "change_name", "python_skill"],
            fg_color=self.BG_MAIN,
            border_color=self.BORDER_COLOR,
            button_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 11),
            corner_radius=8,
            height=28
        )
        self.combo_mem_type.grid(row=2, column=1, padx=10, pady=4, sticky="w")
        
        ctk.CTkLabel(form_frame, text="Код / Payload:", font=("Segoe UI", 10, "bold")).grid(row=3, column=0, padx=10, pady=4, sticky="nw")
        self.txt_mem_payload = ctk.CTkTextbox(
            form_frame, 
            height=40,
            fg_color=self.BG_MAIN,
            border_color=self.BORDER_COLOR,
            border_width=1,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Consolas", 10),
            corner_radius=8
        )
        self.txt_mem_payload.grid(row=3, column=1, padx=10, pady=4, sticky="ew")
        
        btn_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        btn_frame.grid(row=4, column=0, columnspan=2, pady=8)
        
        btn_kw = {
            "font": ("Segoe UI", 10, "bold"),
            "corner_radius": 8,
            "height": 28
        }
        
        self.btn_add_mem = ctk.CTkButton(
            btn_frame, 
            text="Зберегти", 
            command=self.save_memory_item,
            fg_color=self.COLOR_ACCENT,
            hover_color=self.COLOR_ACCENT_HOVER,
            text_color=self.COLOR_TEXT_PRIMARY,
            **btn_kw
        )
        self.btn_add_mem.pack(side="left", padx=5)
        
        self.btn_del_mem = ctk.CTkButton(
            btn_frame, 
            text="Видалити", 
            fg_color=self.COLOR_RED, 
            hover_color=self.COLOR_RED_HOVER, 
            text_color=self.COLOR_TEXT_PRIMARY,
            command=self.delete_memory_item,
            **btn_kw
        )
        self.btn_del_mem.pack(side="left", padx=5)
        
        self.btn_clear_mem_form = ctk.CTkButton(
            btn_frame, 
            text="Очистити", 
            fg_color=self.BG_MAIN, 
            hover_color=self.BORDER_COLOR,
            border_width=1,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_MUTED,
            command=self.clear_memory_form,
            **btn_kw
        )
        self.btn_clear_mem_form.pack(side="left", padx=5)
        
        self.refresh_memory_list()

        # ПРАВА КОЛОНКА: Панель Q-Brain ШІ
        self.qbrain_right_panel = ctk.CTkFrame(inner_frame, fg_color=self.BG_CARD, border_width=1, border_color=self.BORDER_COLOR, corner_radius=12)
        self.qbrain_right_panel.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=(20, 0))
        self.qbrain_right_panel.grid_columnconfigure(0, weight=1)
        
        lbl_qb = ctk.CTkLabel(self.qbrain_right_panel, text="🧠 ШІ-модуль Q-Brain", font=("Segoe UI", 13, "bold"), text_color=self.COLOR_ACCENT)
        lbl_qb.pack(pady=(15, 5), padx=15, anchor="w")
        
        self.status_frame = ctk.CTkFrame(self.qbrain_right_panel, fg_color="transparent")
        self.status_frame.pack(fill="x", padx=15, pady=5)
        
        self.lbl_qbrain_status = ctk.CTkLabel(self.status_frame, text="", font=("Segoe UI", 11, "bold"))
        self.lbl_qbrain_status.pack(side="left")
        self.update_qbrain_status_ui()
        
        desc_lbl = ctk.CTkLabel(
            self.qbrain_right_panel, 
            text="Архітектура: MLP (131 -> 64 -> 32 -> 15)\nВхід: Текст (djb2) + Тональність (Gemini/GPT/Grok)\nВихід: Команда Windows + Шаблон відповіді", 
            font=("Segoe UI", 9), 
            text_color=self.COLOR_TEXT_MUTED, 
            justify="left"
        )
        desc_lbl.pack(pady=5, padx=15, anchor="w")
        
        self.btn_edit_dataset = ctk.CTkButton(
            self.qbrain_right_panel, 
            text="📝 Редагувати програму навчання", 
            command=self.edit_training_dataset, 
            fg_color="transparent", 
            border_width=1, 
            border_color=self.BORDER_COLOR, 
            text_color=self.COLOR_TEXT_PRIMARY, 
            font=("Segoe UI", 11, "bold"), 
            height=32
        )
        self.btn_edit_dataset.pack(fill="x", padx=15, pady=5)
        
        self.btn_train_qbrain = ctk.CTkButton(
            self.qbrain_right_panel, 
            text="⚡ Запустити фонове навчання", 
            command=self.start_qbrain_training, 
            fg_color=self.COLOR_ACCENT, 
            hover_color=self.COLOR_ACCENT_HOVER, 
            text_color=self.COLOR_TEXT_PRIMARY, 
            font=("Segoe UI", 11, "bold"), 
            height=34
        )
        self.btn_train_qbrain.pack(fill="x", padx=15, pady=5)
        
        self.txt_qbrain_log = ctk.CTkTextbox(
            self.qbrain_right_panel, 
            height=140, 
            fg_color=self.BG_MAIN, 
            border_width=1, 
            border_color=self.BORDER_COLOR, 
            font=("Consolas", 10), 
            text_color=self.COLOR_GREEN
        )
        self.txt_qbrain_log.pack(fill="both", expand=True, padx=15, pady=(5, 15))

    def update_qbrain_status_ui(self):
        weights_exist = os.path.exists("model_weights.json") or os.path.exists("scratch/ai_trainer/model_weights.json")
        if weights_exist:
            self.lbl_qbrain_status.configure(text="● Q-Brain: Активний", text_color=self.COLOR_GREEN)
        else:
            self.lbl_qbrain_status.configure(text="● Q-Brain: Не навчений", text_color=self.COLOR_RED)

    def edit_training_dataset(self):
        editor_win = ctk.CTkToplevel(self)
        editor_win.title("Редактор програми навчання (training_dataset.json)")
        editor_win.geometry("600x500")
        editor_win.grab_set()
        
        desc = ctk.CTkLabel(editor_win, text="Редагуйте JSON конфігурацію програми навчання Q-Brain:", font=("Segoe UI", 11, "bold"), text_color=self.COLOR_TEXT_PRIMARY)
        desc.pack(pady=10, padx=15, anchor="w")
        
        text_box = ctk.CTkTextbox(editor_win, font=("Consolas", 11), fg_color=self.BG_MAIN, border_width=1, border_color=self.BORDER_COLOR)
        text_box.pack(fill="both", expand=True, padx=15, pady=5)
        
        path = "scratch/ai_trainer/training_dataset.json"
        if not os.path.exists(path):
            path = "training_dataset.json"
            
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            text_box.insert("1.0", content)
        except Exception as e:
            text_box.insert("1.0", f"Помилка читання файлу: {e}")
            
        def save_dataset():
            try:
                raw_text = text_box.get("1.0", "end-1c")
                json.loads(raw_text)
                
                write_path = "scratch/ai_trainer/training_dataset.json"
                with open(write_path, "w", encoding="utf-8") as f:
                    f.write(raw_text)
                if os.path.exists("training_dataset.json"):
                    with open("training_dataset.json", "w", encoding="utf-8") as f:
                        f.write(raw_text)
                        
                tk.messagebox.showinfo("Успіх", "Програму навчання успішно збережено!")
                editor_win.destroy()
            except Exception as ex:
                tk.messagebox.showerror("Помилка JSON", f"Некоректний формат JSON:\n{ex}")
                
        btn_save = ctk.CTkButton(editor_win, text="Зберегти та закрити", command=save_dataset, fg_color=self.COLOR_ACCENT, hover_color=self.COLOR_ACCENT_HOVER, text_color=self.COLOR_TEXT_PRIMARY, font=("Segoe UI", 11, "bold"), height=32)
        btn_save.pack(pady=15)

    def start_qbrain_training(self):
        self.btn_train_qbrain.configure(state="disabled", text="Навчання...")
        self.txt_qbrain_log.delete("1.0", "end")
        self.txt_qbrain_log.insert("end", "[Система] Запуск фонового навчання Q-Brain...\n")
        
        threading.Thread(target=self._qbrain_training_worker, daemon=True).start()
        
    def _qbrain_training_worker(self):
        try:
            import subprocess
            cmd = [sys.executable, "scratch/ai_trainer/train_rl.py"]
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            while True:
                line = process.stdout.readline()
                if not line and process.poll() is not None:
                    break
                if line:
                    self.txt_qbrain_log.insert("end", line)
                    self.txt_qbrain_log.see("end")
                    
            return_code = process.wait()
            if return_code == 0:
                self.txt_qbrain_log.insert("end", "\n[Система] Навчання завершено успішно!\n")
                self.update_qbrain_status_ui()
                tk.messagebox.showinfo("Q-Brain", "Навчання Q-Brain завершено успішно!\nЛокальна нейромережа тепер активна.")
            else:
                self.txt_qbrain_log.insert("end", f"\n[Помилка] Процес завершився з кодом помилки: {return_code}\n")
                tk.messagebox.showerror("Помилка", f"Не вдалося завершити навчання Q-Brain (Код: {return_code})")
        except Exception as e:
            self.txt_qbrain_log.insert("end", f"\n[Помилка] Виник збій: {e}\n")
            tk.messagebox.showerror("Збій", f"Помилка виконання скрипту навчання: {e}")
        finally:
            self.btn_train_qbrain.configure(state="normal", text="⚡ Запустити фонове навчання")

    def setup_console_frame(self):
        lbl = ctk.CTkLabel(
            self.frame_console, 
            text="📜 Системна консоль логування (Режим розробника):", 
            font=("Segoe UI", 13, "bold"),
            text_color=self.COLOR_TEXT_PRIMARY
        )
        lbl.pack(pady=(15, 5), padx=20, anchor="w")
        
        self.console_textbox = ctk.CTkTextbox(
            self.frame_console, 
            wrap="word", 
            state="disabled",
            fg_color="#09090b",
            text_color=self.COLOR_GREEN,
            font=("Consolas", 11),
            border_width=1,
            border_color=self.BORDER_COLOR,
            corner_radius=12
        )
        self.console_textbox.pack(padx=20, pady=(5, 20), fill="both", expand=True)
        
        # Перенаправлення print виводів
        sys.stdout = TextRedirector(self.console_textbox)
        sys.stderr = sys.stdout

    def setup_rag_frame(self):
        lbl = ctk.CTkLabel(self.frame_rag, text="📚 База Знань (Читання та аналіз документів)", font=("Segoe UI", 14, "bold"), text_color=self.COLOR_TEXT_PRIMARY)
        lbl.pack(pady=(15, 10), padx=20, anchor="w")
        
        btn_frame = ctk.CTkFrame(self.frame_rag, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=5)
        
        self.btn_add_doc = ctk.CTkButton(
            btn_frame, 
            text="➕ Додати документ (PDF, DOCX, TXT)", 
            command=self.add_rag_document,
            fg_color=self.COLOR_ACCENT,
            hover_color=self.COLOR_ACCENT_HOVER,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 12, "bold"),
            corner_radius=8,
            height=34
        )
        self.btn_add_doc.pack(side="left", padx=(0, 10))
        
        self.btn_refresh_doc = ctk.CTkButton(
            btn_frame, 
            text="🔄 Оновити", 
            fg_color=self.BG_CARD,
            hover_color=self.BORDER_COLOR,
            border_width=1,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_MUTED,
            command=self.refresh_rag_list,
            font=("Segoe UI", 12, "bold"),
            corner_radius=8,
            height=34
        )
        self.btn_refresh_doc.pack(side="left")
        
        self.scroll_rag = ctk.CTkScrollableFrame(
            self.frame_rag,
            fg_color=self.BG_CARD,
            border_width=1,
            border_color=self.BORDER_COLOR,
            corner_radius=12
        )
        self.scroll_rag.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.refresh_rag_list()

    def add_rag_document(self):
        import tkinter.filedialog as fd
        filepath = fd.askopenfilename(title="Оберіть документ", filetypes=[("Documents", "*.pdf *.docx *.txt")])
        if filepath:
            if rag_instance.add_file(filepath):
                self.add_chat_bubble("Система", f"Документ {os.path.basename(filepath)} додано до Бази Знань.", "system")
            else:
                self.add_chat_bubble("Система", "Помилка додавання документа.", "system")
            self.refresh_rag_list()

    def delete_rag_document(self, filename):
        if rag_instance.remove_file(filename):
            self.refresh_rag_list()

    def refresh_rag_list(self):
        for widget in self.scroll_rag.winfo_children():
            widget.destroy()
            
        files = rag_instance.get_files()
        if not files:
            lbl = ctk.CTkLabel(self.scroll_rag, text="База знань порожня. Додайте файли для аналізу.", text_color="gray")
            lbl.pack(pady=20)
            return
            
        for f in files:
            frame = ctk.CTkFrame(self.scroll_rag)
            frame.pack(fill="x", pady=2, padx=2)
            
            btn_del = ctk.CTkButton(frame, text="Видалити", width=80, fg_color="red", hover_color="darkred", command=lambda name=f: self.delete_rag_document(name))
            btn_del.pack(side="right", padx=5, pady=5)
            
            lbl = ctk.CTkLabel(frame, text=f, anchor="w")
            lbl.pack(side="left", fill="both", expand=True, padx=10, pady=5)

    def add_shortcut(self):
        k = self.entry_sc_key.get().strip()
        v = self.entry_sc_val.get().strip()
        if k and v:
            sc = load_shortcuts()
            sc[k] = v
            save_shortcuts(sc)
            self.refresh_shortcuts_list()
            self.entry_sc_key.delete(0, 'end')
            self.entry_sc_val.delete(0, 'end')

    def refresh_shortcuts_list(self):
        self.textbox_sc.configure(state="normal")
        self.textbox_sc.delete("1.0", "end")
        sc = load_shortcuts()
        for k, v in sc.items():
            self.textbox_sc.insert("end", f"{k}  ->  {v}\r\n")
        self.textbox_sc.configure(state="disabled")

    def refresh_memory_list(self):
        for widget in self.scroll_memory.winfo_children():
            widget.destroy()
            
        cmds = load_memorized_commands()
        for i, cmd in enumerate(cmds):
            text = cmd.get("original_text", "")
            kw = ", ".join(cmd.get("keywords", []))
            
            frame = ctk.CTkFrame(self.scroll_memory)
            frame.pack(fill="x", pady=2, padx=2)
            
            btn_edit = ctk.CTkButton(frame, text="Редагувати", width=80, command=lambda c=cmd: self.load_memory_into_form(c))
            btn_edit.pack(side="right", padx=5, pady=5)
            
            lbl = ctk.CTkLabel(frame, text=f"{text}  |  [{kw}]", anchor="w", justify="left", wraplength=380)
            lbl.pack(side="left", fill="both", expand=True, padx=5, pady=5)
            
    def load_memory_into_form(self, cmd):
        self.clear_memory_form()
        self.entry_mem_text.insert(0, cmd.get("original_text", ""))
        self.entry_mem_kw.insert(0, ", ".join(cmd.get("keywords", [])))
        self.combo_mem_type.set(cmd.get("action_type", "powershell"))
        self.txt_mem_payload.insert("1.0", cmd.get("payload", ""))
        
    def clear_memory_form(self):
        self.entry_mem_text.delete(0, 'end')
        self.entry_mem_kw.delete(0, 'end')
        self.txt_mem_payload.delete("1.0", "end")
        
    def save_memory_item(self):
        original = self.entry_mem_text.get().strip()
        kw_str = self.entry_mem_kw.get().strip()
        a_type = self.combo_mem_type.get()
        payload = self.txt_mem_payload.get("1.0", "end").strip()
        
        if not original: return
        
        kw_list = [k.strip() for k in kw_str.split(",") if k.strip()]
        add_memorized_command(original, kw_list, a_type, payload)
        self.refresh_memory_list()
        self.clear_memory_form()
        
    def delete_memory_item(self):
        original = self.entry_mem_text.get().strip()
        if not original: return
        
        cmds = load_memorized_commands()
        cmds = [c for c in cmds if c.get("original_text") != original]
        save_memorized_commands(cmds)
        
        self.refresh_memory_list()
        self.clear_memory_form()

    def save_settings(self):
        cfg = load_config()
        cfg["wake_words"] = [w.strip() for w in self.entry_names.get().split(",")]
        try: cfg["pause_threshold"] = float(self.entry_pause.get())
        except: pass
        cfg["hotkey"] = self.entry_hotkey.get().strip()
        cfg["ai_engine"] = self.combo_engine.get()
        cfg["stt_engine"] = "local_whisper" if self.combo_stt.get() == "Local Whisper" else "google"
        cfg["whisper_model_size"] = self.combo_whisper_size.get()
        cfg["vision_enabled"] = bool(self.switch_vision.get())
        cfg["sandbox_enabled"] = bool(self.switch_sandbox.get())
        cfg["third_person_enabled"] = bool(self.switch_third_person.get())
        cfg["speech_threshold"] = float(self.slider_vad_threshold.get())
        cfg["voice_volume"] = float(self.slider_volume.get())
        cfg["mic_gain"] = float(self.slider_mic_gain.get())
        cfg["autostart"] = bool(self.switch_autostart.get())
        cfg["auto_listen"] = bool(self.switch_autolisten.get())
        try: cfg["follow_up_time"] = int(self.entry_follow_up.get())
        except: pass
        cfg["input_device"] = self.combo_mic.get()
        cfg["output_device"] = self.combo_speaker.get()
        cfg["server_host"] = self.entry_server_host.get().strip()
        try: cfg["server_port"] = int(self.entry_server_port.get().strip())
        except: cfg["server_port"] = 8000
        
        # Також зберігаємо статус Telegram з перемикача відладки
        if hasattr(self, "switch_debug_telegram"):
            cfg["telegram_enabled"] = bool(self.switch_debug_telegram.get())
            if hasattr(self, "switch_tg_enabled"):
                self.switch_tg_enabled.deselect()
                if cfg["telegram_enabled"]:
                    self.switch_tg_enabled.select()
                    
        save_config(cfg)
        self.setup_autostart(cfg["autostart"])
        
        print("\r\n[Система] Налаштування збережено.")
        
        if self.is_active:
            self.core.stop()
            self.core.start()
            print("[Система] Перезапущено фонові служби з новими налаштуваннями.")

    def toggle_gestures(self):
        try:
            from gesture_control import gesture_controller_instance
            if gesture_controller_instance.is_running:
                gesture_controller_instance.stop()
                self.btn_gestures.configure(text="👋", fg_color=self.BG_CARD, hover_color=self.BORDER_COLOR, border_width=1, border_color=self.BORDER_COLOR)
                self.add_chat_bubble("Система", "Жест-контроль вимкнено.", "system")
                if hasattr(self, "switch_debug_gestures"):
                    self.switch_debug_gestures.deselect()
            else:
                success, msg = gesture_controller_instance.start(self.core, show_preview=True, gui_app=self)
                if success:
                    self.btn_gestures.configure(text="👋", fg_color=self.COLOR_GREEN, hover_color=self.COLOR_GREEN_HOVER, border_width=0)
                    self.add_chat_bubble("Система", "Жест-контроль увімкнено. Відкрито вікно камери.", "system")
                    if hasattr(self, "switch_debug_gestures"):
                        self.switch_debug_gestures.select()
                else:
                    self.add_chat_bubble("Система", f"Помилка запуску жестів: {msg}", "system")
                    if hasattr(self, "switch_debug_gestures"):
                        self.switch_debug_gestures.deselect()
        except Exception as e:
            print(f"Помилка жестів: {e}")
            self.add_chat_bubble("Система", f"Помилка: {e}", "system")

    def toggle_hud(self):
        try:
            from hud_widget import HUDWidget
            if self.hud_widget and self.hud_widget.winfo_exists():
                self.hud_widget.close()
                self.hud_widget = None
                self.btn_hud.configure(text="🔮", fg_color=self.BG_CARD, hover_color=self.BORDER_COLOR, border_width=1, border_color=self.BORDER_COLOR)
                self.core.hud_status_callback = self.update_hud_state
                if hasattr(self, "switch_debug_hud"):
                    self.switch_debug_hud.deselect()
            else:
                def on_hud_double_click():
                    if self.hud_widget:
                        self.hud_widget.show_notification("Я К'ю - ваш голосовий асистент!")
                
                self.hud_widget = HUDWidget(on_click_callback=on_hud_double_click)
                self.btn_hud.configure(text="🔮", fg_color=self.COLOR_GREEN, hover_color=self.COLOR_GREEN_HOVER, border_width=0)
                self.core.hud_status_callback = self.update_hud_state
                if self.is_active:
                    self.hud_widget.set_state("sleeping")
                if hasattr(self, "switch_debug_hud"):
                    self.switch_debug_hud.select()
        except Exception as e:
            print(f"Помилка HUD: {e}")

    def toggle_assistant(self):
        if self.is_active:
            self.core.stop()
            self.lbl_status.configure(text="● Вимкнено", text_color=self.COLOR_RED)
            self.btn_toggle.configure(text="▶", fg_color=self.COLOR_GREEN, hover_color=self.COLOR_GREEN_HOVER)
            self.is_active = False
            print("\r\n[Система] Асистент вимкнено.")
            self.add_chat_bubble("Система", "Асистент вимкнено.", "system")
            if self.hud_widget and self.hud_widget.winfo_exists():
                self.hud_widget.set_state("sleeping")
            if hasattr(self, "switch_debug_assistant"):
                self.switch_debug_assistant.deselect()
        else:
            self.core.start()
            self.lbl_status.configure(text="● Працює", text_color=self.COLOR_GREEN)
            self.btn_toggle.configure(text="⏸", fg_color=self.COLOR_RED, hover_color=self.COLOR_RED_HOVER)
            self.is_active = True
            print("\r\n[Система] Асистент увімкнено.")
            self.add_chat_bubble("Система", "Асистент увімкнено. Я слухаю...", "system")
            if self.hud_widget and self.hud_widget.winfo_exists():
                self.hud_widget.set_state("sleeping")
            if hasattr(self, "switch_debug_assistant"):
                self.switch_debug_assistant.select()
                
            # Start FastAPI Web Server & local Client Daemon once
            if not getattr(self, "services_started", False):
                self.services_started = True
                def start_services():
                    try:
                        import q_server
                        import q_daemon
                        import time
                        
                        print("[Система] Запуск віддаленого веб-сервера...")
                        threading.Thread(target=q_server.run_server, daemon=True).start()
                        
                        # Wait for server to bind
                        time.sleep(1.5)
                        
                        print("[Система] Підключення фонового веб-клієнта (daemon)...")
                        threading.Thread(target=q_daemon.run_daemon, args=(self.core,), daemon=True).start()
                    except Exception as e:
                        print(f"[Помилка Сервісів] Не вдалося запустити FastAPI/Daemon: {e}")
                        
                threading.Thread(target=start_services, daemon=True).start()

    def toggle_telegram(self):
        cfg = load_config()
        new_state = not cfg.get("telegram_enabled", False)
        cfg["telegram_enabled"] = new_state
        save_config(cfg)
        
        if hasattr(self, "switch_tg_enabled"):
            if new_state: self.switch_tg_enabled.select()
            else: self.switch_tg_enabled.deselect()
            
        if hasattr(self, "switch_debug_telegram"):
            if new_state: self.switch_debug_telegram.select()
            else: self.switch_debug_telegram.deselect()
            
        print(f"\r\n[Система] Telegram керування {'увімкнено' if new_state else 'вимкнено'}.")
        
        # Перезапускаємо ядро, якщо воно активне, щоб оновити статус бота
        if self.is_active:
            self.core.stop()
            self.core.start()
            print("[Система] Перезапущено асистента для оновлення Telegram бота.")

    def send_text_command(self, event=None):
        text = self.txt_input.get().strip()
        if text:
            print(f"\r\n[Ви] (Текст): {text}")
            self.txt_input.delete(0, 'end')
            threading.Thread(target=self.core.process_text_input, args=(text,), daemon=True).start()

    def quit_window(self, icon, item):
        try:
            from gesture_control import gesture_controller_instance
            gesture_controller_instance.stop()
        except: pass
        if self.hud_widget and self.hud_widget.winfo_exists():
            try: self.hud_widget.close()
            except: pass
        icon.stop()
        self.core.stop()
        self.destroy()
        os._exit(0)

    def quit_window_from_btn(self):
        try:
            from gesture_control import gesture_controller_instance
            gesture_controller_instance.stop()
        except: pass
        if self.hud_widget and self.hud_widget.winfo_exists():
            try: self.hud_widget.close()
            except: pass
        if self.tray_icon:
            try: self.tray_icon.stop()
            except: pass
        self.core.stop()
        self.destroy()
        os._exit(0)

    def restart_app(self):
        try:
            from gesture_control import gesture_controller_instance
            gesture_controller_instance.stop()
        except: pass
        if self.hud_widget and self.hud_widget.winfo_exists():
            try: self.hud_widget.close()
            except: pass
        if self.tray_icon:
            try: self.tray_icon.stop()
            except: pass
        self.core.stop()
        
        import sys
        import subprocess
        print("\r\n[Система] Перезапуск програми...")
        subprocess.Popen([sys.executable] + sys.argv)
        self.destroy()
        os._exit(0)

    def show_window(self, icon, item):
        icon.stop()
        self.after(0, self.deiconify)

    def hide_window(self):
        self.withdraw()
        image = Image.new('RGB', (64, 64), color=(0, 120, 215))
        menu = pystray.Menu(
            pystray.MenuItem('Відкрити', self.show_window),
            pystray.MenuItem('Вийти (Повністю)', self.quit_window)
        )
        self.tray_icon = pystray.Icon("Q Assistant", image, "Q", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def setup_telegram_frame(self):
        # Title
        lbl = ctk.CTkLabel(self.frame_telegram, text="✈️ Керування через Telegram Bot", font=("Segoe UI", 16, "bold"), text_color=self.COLOR_TEXT_PRIMARY)
        lbl.pack(pady=(15, 5), padx=20, anchor="w")
        
        # Outer Frame
        outer_frame = ctk.CTkScrollableFrame(self.frame_telegram, fg_color="transparent")
        outer_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Switch to enable Telegram Control
        self.switch_tg_enabled = ctk.CTkSwitch(
            outer_frame, 
            text="Увімкнути віддалене керування через Telegram",
            font=("Segoe UI", 12, "bold")
        )
        self.switch_tg_enabled.pack(anchor="w", padx=15, pady=10)
        
        # Bot Token Input
        ctk.CTkLabel(outer_frame, text="Токен Telegram бота (отриманий від @BotFather):", font=("Segoe UI", 11, "bold"), text_color=self.COLOR_TEXT_MUTED).pack(anchor="w", padx=15, pady=(10, 2))
        self.entry_tg_token = ctk.CTkEntry(
            outer_frame, 
            width=450, 
            placeholder_text="Введіть ваш Bot Token...",
            fg_color=self.BG_CARD,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_PRIMARY,
            placeholder_text_color=self.COLOR_TEXT_MUTED,
            font=("Segoe UI", 12),
            corner_radius=8,
            height=34
        )
        self.entry_tg_token.pack(anchor="w", padx=15, pady=(0, 10))
        
        # Connection Auth Key Info
        key_frame = ctk.CTkFrame(outer_frame, fg_color=self.BG_CARD, border_width=1, border_color=self.BORDER_COLOR, corner_radius=12)
        key_frame.pack(fill="x", padx=15, pady=15)
        
        self.lbl_tg_key = ctk.CTkLabel(key_frame, text="Ключ підключення: Q-XXXXXX", font=("Segoe UI", 13, "bold"), text_color=self.COLOR_ACCENT)
        self.lbl_tg_key.pack(side="left", padx=15, pady=10)
        
        btn_regen_key = ctk.CTkButton(
            key_frame, 
            text="🔄 Оновити ключ", 
            width=120, 
            command=self.regenerate_tg_key,
            fg_color=self.BG_MAIN,
            hover_color=self.BORDER_COLOR,
            border_width=1,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_MUTED,
            font=("Segoe UI", 11, "bold"),
            corner_radius=8,
            height=28
        )
        btn_regen_key.pack(side="right", padx=15, pady=10)
        
        # Action Buttons (Save Settings)
        btn_save_tg = ctk.CTkButton(
            outer_frame, 
            text="💾 Зберегти налаштування Telegram", 
            command=self.save_telegram_settings, 
            fg_color=self.COLOR_GREEN, 
            hover_color=self.COLOR_GREEN_HOVER,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 12, "bold"),
            corner_radius=8,
            height=34
        )
        btn_save_tg.pack(anchor="w", padx=15, pady=10)
        
        # List of Authorized Chats Section
        ctk.CTkLabel(outer_frame, text="Authorized Devices (Спарені акаунти):", font=("Segoe UI", 13, "bold"), text_color=self.COLOR_TEXT_PRIMARY).pack(anchor="w", padx=15, pady=(20, 5))
        
        # Scrollable container for chats list
        self.scroll_tg_chats = ctk.CTkScrollableFrame(
            outer_frame, 
            height=120,
            fg_color=self.BG_CARD,
            border_width=1,
            border_color=self.BORDER_COLOR,
            corner_radius=12
        )
        self.scroll_tg_chats.pack(fill="x", padx=15, pady=5)
        
        btn_reset_all = ctk.CTkButton(
            outer_frame, 
            text="❌ Скинути всі підключення", 
            command=self.reset_all_tg_pairs, 
            fg_color=self.COLOR_RED, 
            hover_color=self.COLOR_RED_HOVER,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 11, "bold"),
            corner_radius=8,
            height=32
        )
        btn_reset_all.pack(anchor="w", padx=15, pady=10)
        
        # Help Guide / Instructions
        help_frame = ctk.CTkFrame(outer_frame, fg_color="transparent")
        help_frame.pack(fill="x", padx=15, pady=20)
        
        help_lbl = ctk.CTkLabel(
            help_frame, 
            text=(
                "💡 Інструкція з налаштування:\r\n"
                "1. Відкрийте Telegram і знайдіть бота @BotFather.\r\n"
                "2. Створіть нового бота за допомогою /newbot, виберіть назву та username.\r\n"
                "3. Скопіюйте отриманий HTTP API Token та вставте його у поле вище.\r\n"
                "4. Увімкніть перемикач, натисніть 'Зберегти налаштування Telegram'.\r\n"
                "5. Знайдіть вашого бота в Telegram, натисніть /start і відправте команду:\r\n"
                "   /auth <ваш_ключ_підключення>\r\n"
                "6. Після цього ваш акаунт авторизується і ви зможете писати ШІ команди!"
            ),
            justify="left",
            wraplength=450,
            text_color="gray"
        )
        help_lbl.pack(padx=10, pady=10)
        
        # Initialize display contents
        self.refresh_telegram_tab()

    def save_telegram_settings(self):
        cfg = load_config()
        cfg["telegram_enabled"] = bool(self.switch_tg_enabled.get())
        cfg["telegram_token"] = self.entry_tg_token.get().strip()
        
        save_config(cfg)
        print("\r\n[Система] Налаштування Telegram збережено.")
        
        # Оновлюємо перемикач на вкладці відладки
        if hasattr(self, "switch_debug_telegram"):
            if cfg["telegram_enabled"]:
                self.switch_debug_telegram.select()
            else:
                self.switch_debug_telegram.deselect()
        
        # Restart core to reload the Telegram bot
        if self.core.is_running:
            self.core.stop()
            self.core.start()
            print("[Система] Перезапущено асистента для оновлення Telegram бота.")
        self.refresh_telegram_tab()

    def refresh_telegram_tab(self):
        cfg = load_config()
        self.switch_tg_enabled.deselect()
        if cfg.get("telegram_enabled", False):
            self.switch_tg_enabled.select()
            
        if hasattr(self, "switch_debug_telegram"):
            if cfg.get("telegram_enabled", False):
                self.switch_debug_telegram.select()
            else:
                self.switch_debug_telegram.deselect()
            
        self.entry_tg_token.delete(0, 'end')
        self.entry_tg_token.insert(0, cfg.get("telegram_token", ""))
        
        self.lbl_tg_key.configure(text=f"Ключ підключення: {cfg.get('telegram_auth_key', 'Q-XXXXXX')}")
        
        # Display authorized chats
        for widget in self.scroll_tg_chats.winfo_children():
            widget.destroy()
            
        chats = cfg.get("telegram_authorized_chats", [])
        if not chats:
            lbl = ctk.CTkLabel(self.scroll_tg_chats, text="Немає підключених пристроїв / акаунтів", text_color="gray")
            lbl.pack(pady=10)
        else:
            for chat in chats:
                frame = ctk.CTkFrame(self.scroll_tg_chats)
                frame.pack(fill="x", pady=2, padx=2)
                
                lbl = ctk.CTkLabel(frame, text=f"ID чату: {chat}", anchor="w")
                lbl.pack(side="left", padx=10, pady=5)
                
                # Delete pair button
                btn_del = ctk.CTkButton(
                    frame, 
                    text="Відключити", 
                    width=80, 
                    fg_color="red", 
                    hover_color="darkred", 
                    command=lambda c=chat: self.delete_tg_pair(c)
                )
                btn_del.pack(side="right", padx=5, pady=5)

    def delete_tg_pair(self, chat_id):
        cfg = load_config()
        chats = cfg.get("telegram_authorized_chats", [])
        if chat_id in chats:
            chats.remove(chat_id)
            cfg["telegram_authorized_chats"] = chats
            save_config(cfg)
            print(f"[Система] Відключено Telegram Chat ID: {chat_id}")
            # If bot is running, notify them that they have been disconnected
            if self.core.telegram_manager and self.core.telegram_manager.bot:
                try:
                    self.core.telegram_manager.bot.send_message(chat_id, "🔒 Ваш акаунт було відключено від цього ПК.")
                except:
                    pass
        self.refresh_telegram_tab()

    def regenerate_tg_key(self):
        from app_config import generate_auth_key
        cfg = load_config()
        new_key = generate_auth_key()
        cfg["telegram_auth_key"] = new_key
        save_config(cfg)
        print(f"[Система] Згенеровано новий ключ: {new_key}")
        self.refresh_telegram_tab()

    def reset_all_tg_pairs(self):
        cfg = load_config()
        chats = cfg.get("telegram_authorized_chats", [])
        # Notify all
        if self.core.telegram_manager and self.core.telegram_manager.bot:
            for chat_id in chats:
                try:
                    self.core.telegram_manager.bot.send_message(chat_id, "🔒 Всі пристрої було відключено від цього ПК.")
                except:
                    pass
    def setup_integrations_frame(self):
        # Title
        lbl = ctk.CTkLabel(self.frame_integrations, text="🔑 Інтеграції акаунтів (Gmail & Discord)", font=("Segoe UI", 16, "bold"), text_color=self.COLOR_TEXT_PRIMARY)
        lbl.pack(pady=(15, 5), padx=20, anchor="w")
        
        # Outer Frame
        outer_frame = ctk.CTkScrollableFrame(self.frame_integrations, fg_color="transparent")
        outer_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        cfg = load_config()
        
        # --- Gmail Section ---
        ctk.CTkLabel(outer_frame, text="📧 Налаштування Gmail (SMTP / IMAP)", font=("Segoe UI", 13, "bold"), text_color=self.COLOR_ACCENT).pack(anchor="w", padx=15, pady=(15, 5))
        
        gmail_frame = ctk.CTkFrame(outer_frame, fg_color=self.BG_CARD, border_width=1, border_color=self.BORDER_COLOR, corner_radius=12)
        gmail_frame.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkLabel(gmail_frame, text="Gmail Email:", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, padx=15, pady=10, sticky="w")
        self.entry_gmail_user = ctk.CTkEntry(
            gmail_frame, 
            width=280, 
            placeholder_text="yourname@gmail.com",
            fg_color=self.BG_MAIN,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 12),
            corner_radius=8,
            height=32
        )
        self.entry_gmail_user.grid(row=0, column=1, padx=15, pady=10, sticky="w")
        self.entry_gmail_user.insert(0, cfg.get("gmail_username", ""))
        
        ctk.CTkLabel(gmail_frame, text="App Password:", font=("Segoe UI", 11, "bold")).grid(row=1, column=0, padx=15, pady=10, sticky="w")
        self.entry_gmail_pass = ctk.CTkEntry(
            gmail_frame, 
            width=280, 
            show="*", 
            placeholder_text="16-значний пароль додатку...",
            fg_color=self.BG_MAIN,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 12),
            corner_radius=8,
            height=32
        )
        self.entry_gmail_pass.grid(row=1, column=1, padx=15, pady=10, sticky="w")
        self.entry_gmail_pass.insert(0, cfg.get("gmail_password", ""))
        
        # Gmail Test buttons
        gmail_btn_frame = ctk.CTkFrame(outer_frame, fg_color="transparent")
        gmail_btn_frame.pack(fill="x", padx=15, pady=5)
        
        btn_test_smtp = ctk.CTkButton(
            gmail_btn_frame, 
            text="Тест SMTP (Надіслати собі)", 
            width=180, 
            command=self.test_gmail_smtp,
            fg_color=self.BG_CARD,
            hover_color=self.BORDER_COLOR,
            border_width=1,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_MUTED,
            font=("Segoe UI", 11, "bold"),
            corner_radius=8,
            height=30
        )
        btn_test_smtp.pack(side="left", padx=(0, 10))
        
        btn_test_imap = ctk.CTkButton(
            gmail_btn_frame, 
            text="Тест IMAP (Непрочитані)", 
            width=180, 
            command=self.test_gmail_imap,
            fg_color=self.BG_CARD,
            hover_color=self.BORDER_COLOR,
            border_width=1,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_MUTED,
            font=("Segoe UI", 11, "bold"),
            corner_radius=8,
            height=30
        )
        btn_test_imap.pack(side="left")
        
        # --- Discord Section ---
        ctk.CTkLabel(outer_frame, text="💬 Налаштування Discord Webhook", font=("Segoe UI", 13, "bold"), text_color=self.COLOR_ACCENT).pack(anchor="w", padx=15, pady=(20, 5))
        
        discord_frame = ctk.CTkFrame(outer_frame, fg_color=self.BG_CARD, border_width=1, border_color=self.BORDER_COLOR, corner_radius=12)
        discord_frame.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkLabel(discord_frame, text="Webhook URL:", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, padx=15, pady=10, sticky="w")
        self.entry_discord_url = ctk.CTkEntry(
            discord_frame, 
            width=280, 
            placeholder_text="https://discord.com/api/webhooks/...",
            fg_color=self.BG_MAIN,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 12),
            corner_radius=8,
            height=32
        )
        self.entry_discord_url.grid(row=0, column=1, padx=15, pady=10, sticky="w")
        self.entry_discord_url.insert(0, cfg.get("discord_webhook_url", ""))
        
        discord_btn_frame = ctk.CTkFrame(outer_frame, fg_color="transparent")
        discord_btn_frame.pack(fill="x", padx=15, pady=5)
        
        btn_test_discord = ctk.CTkButton(
            discord_btn_frame, 
            text="Тест Discord Webhook", 
            width=180, 
            command=self.test_discord_webhook,
            fg_color=self.BG_CARD,
            hover_color=self.BORDER_COLOR,
            border_width=1,
            border_color=self.BORDER_COLOR,
            text_color=self.COLOR_TEXT_MUTED,
            font=("Segoe UI", 11, "bold"),
            corner_radius=8,
            height=30
        )
        btn_test_discord.pack(side="left")
        
        # Status message
        self.lbl_integrations_status = ctk.CTkLabel(outer_frame, text="", text_color=self.COLOR_TEXT_MUTED, font=("Segoe UI", 12))
        self.lbl_integrations_status.pack(anchor="w", padx=15, pady=10)
        
        # Save button
        btn_save = ctk.CTkButton(
            outer_frame, 
            text="💾 Зберегти налаштування інтеграцій", 
            command=self.save_integrations, 
            fg_color=self.COLOR_GREEN, 
            hover_color=self.COLOR_GREEN_HOVER,
            text_color=self.COLOR_TEXT_PRIMARY,
            font=("Segoe UI", 12, "bold"),
            corner_radius=8,
            height=34
        )
        btn_save.pack(anchor="w", padx=15, pady=10)

    def save_integrations(self):
        cfg = load_config()
        cfg["gmail_username"] = self.entry_gmail_user.get().strip()
        cfg["gmail_password"] = self.entry_gmail_pass.get().strip()
        cfg["discord_webhook_url"] = self.entry_discord_url.get().strip()
        save_config(cfg)
        self.lbl_integrations_status.configure(text="Налаштування інтеграцій збережено!", text_color="green")
        print("[Інтеграції] Налаштування збережено.")

    def test_gmail_smtp(self):
        from integrations_manager import send_gmail
        user = self.entry_gmail_user.get().strip()
        pwd = self.entry_gmail_pass.get().strip()
        if not user or not pwd:
            self.lbl_integrations_status.configure(text="Будь ласка, введіть Email та Пароль!", text_color="red")
            return
        self.lbl_integrations_status.configure(text="Надсилання тестового листа...", text_color="orange")
        def run_test():
            success, msg = send_gmail(user, pwd, user, "Тест Q Assistant SMTP", "Привіт! Це тестовий лист від вашого голосового асистента К'ю.")
            color = "green" if success else "red"
            self.after(0, lambda: self.lbl_integrations_status.configure(text=msg, text_color=color))
        threading.Thread(target=run_test, daemon=True).start()

    def test_gmail_imap(self):
        from integrations_manager import get_gmail_unread_count
        user = self.entry_gmail_user.get().strip()
        pwd = self.entry_gmail_pass.get().strip()
        if not user or not pwd:
            self.lbl_integrations_status.configure(text="Будь ласка, введіть Email та Пароль!", text_color="red")
            return
        self.lbl_integrations_status.configure(text="Перевірка пошти...", text_color="orange")
        def run_test():
            success, result = get_gmail_unread_count(user, pwd)
            if success:
                msg = f"Успішно! Непрочитаних листів: {result}"
                color = "green"
            else:
                msg = str(result)
                color = "red"
            self.after(0, lambda: self.lbl_integrations_status.configure(text=msg, text_color=color))
        threading.Thread(target=run_test, daemon=True).start()

    def test_discord_webhook(self):
        from integrations_manager import send_discord_webhook
        url = self.entry_discord_url.get().strip()
        if not url:
            self.lbl_integrations_status.configure(text="Будь ласка, введіть Webhook URL!", text_color="red")
            return
        self.lbl_integrations_status.configure(text="Надсилання повідомлення в Discord...", text_color="orange")
        def run_test():
            success, msg = send_discord_webhook(url, "🚀 Тестове повідомлення від Q Assistant!")
            color = "green" if success else "red"
            self.after(0, lambda: self.lbl_integrations_status.configure(text=msg, text_color=color))
        threading.Thread(target=run_test, daemon=True).start()

    def setup_info_frame(self):
        # Заголовок вкладки
        lbl_title = ctk.CTkLabel(self.frame_info, text="ℹ️ Довідка та Функціонал К'ю", font=("Segoe UI", 20, "bold"), text_color=self.COLOR_ACCENT)
        lbl_title.pack(pady=(15, 2))
        
        lbl_subtitle = ctk.CTkLabel(self.frame_info, text="Детальний опис усіх можливостей та історія оновлень вашого асистента", font=("Segoe UI", 12, "italic"), text_color=self.COLOR_TEXT_MUTED)
        lbl_subtitle.pack(pady=(0, 5))
        
        # Tabview для розділення Опису та Changelog
        self.info_tabview = ctk.CTkTabview(
            self.frame_info,
            segmented_button_selected_color=self.COLOR_ACCENT,
            segmented_button_selected_hover_color=self.COLOR_ACCENT_HOVER,
            segmented_button_unselected_color=self.BG_SIDEBAR,
            segmented_button_unselected_hover_color=self.BORDER_COLOR,
            fg_color=self.BG_CARD,
            border_width=1,
            border_color=self.BORDER_COLOR
        )
        self.info_tabview.pack(fill="both", expand=True, padx=15, pady=(5, 10))
        
        try:
            self.info_tabview._segmented_button.configure(font=("Segoe UI", 12, "bold"))
        except:
            pass
            
        tab_features = self.info_tabview.add("🚀 Функції")
        tab_commands = self.info_tabview.add("💬 Голосові команди")
        tab_changelog = self.info_tabview.add("📜 Журнал оновлень")
        
        # Скрол-контейнери
        scroll_features = ctk.CTkScrollableFrame(tab_features, fg_color="transparent")
        scroll_features.pack(fill="both", expand=True, padx=5, pady=5)
        
        scroll_commands = ctk.CTkScrollableFrame(tab_commands, fg_color="transparent")
        scroll_commands.pack(fill="both", expand=True, padx=5, pady=5)
        
        scroll_changelog = ctk.CTkScrollableFrame(tab_changelog, fg_color="transparent")
        scroll_changelog.pack(fill="both", expand=True, padx=5, pady=5)
        
        # ----------------- 1. Вкладка ФУНКЦІЙ (COLLAPSIBLE ACCORDION) -----------------
        sections = INFO_SECTIONS
        
        for sec in sections:
            collapsible = CollapsibleFrame(scroll_features, title=sec["title"])
            collapsible.pack(fill="x", pady=4, padx=5)
            try:
                collapsible.header_btn.configure(text_color=sec["color"])
            except:
                pass
            
            lbl_sec_content = ctk.CTkLabel(
                collapsible.content_frame, 
                text=sec["content"], 
                font=("Segoe UI", 12), 
                text_color=self.COLOR_TEXT_PRIMARY, 
                justify="left", 
                anchor="w", 
                wraplength=440
            )
            lbl_sec_content.pack(fill="x", padx=14, pady=10)
            
        # ----------------- 1.5. Вкладка ГОЛОСОВИХ КОМАНД (COLLAPSIBLE ACCORDION) -----------------
        for cat in INFO_COMMANDS:
            collapsible = CollapsibleFrame(scroll_commands, title=cat["category"])
            collapsible.pack(fill="x", pady=4, padx=5)
            try:
                collapsible.header_btn.configure(text_color=cat["color"])
            except:
                pass
            
            for cmd in cat["commands"]:
                frame_cmd = ctk.CTkFrame(collapsible.content_frame, fg_color="transparent")
                frame_cmd.pack(fill="x", padx=10, pady=4)
                
                lbl_phrase = ctk.CTkLabel(
                    frame_cmd, 
                    text=f"» \"{cmd['phrase']}\"", 
                    font=("Consolas", 11, "bold"),
                    text_color=self.COLOR_ACCENT, 
                    anchor="w"
                )
                lbl_phrase.pack(fill="x")
                
                lbl_desc = ctk.CTkLabel(
                    frame_cmd, 
                    text=cmd["desc"], 
                    font=("Segoe UI", 11),
                    text_color=self.COLOR_TEXT_MUTED, 
                    anchor="w",
                    justify="left",
                    wraplength=420
                )
                lbl_desc.pack(fill="x", padx=(10, 0))
            
        # ----------------- 2. Вкладка CHANGELOG (COLLAPSIBLE ACCORDION) -----------------
        updates = INFO_UPDATES
        
        for upd in updates:
            collapsible = CollapsibleFrame(scroll_changelog, title=f"{upd['version']}  —  {upd['date']}")
            collapsible.pack(fill="x", pady=4, padx=5)
            
            lbl_desc = ctk.CTkLabel(
                collapsible.content_frame, 
                text=upd["details"], 
                font=("Segoe UI", 13), 
                text_color=self.COLOR_TEXT_PRIMARY,
                justify="left", 
                anchor="w", 
                wraplength=430
            )
            lbl_desc.pack(padx=15, pady=12, fill="both")

    def setup_clipboard_bindings(self):
        # Макетно-незалежні гарячі клавіші для буфера обміну (Windows keycodes)
        self.bind_all("<Control-KeyPress>", self.handle_control_key)

    def handle_control_key(self, event):
        # 86 = V (Paste), 67 = C (Copy), 88 = X (Cut), 65 = A (Select All)
        # Коди віртуальних клавіш на Windows стабільні і не залежать від мови вводу
        if event.keycode == 86:
            return self.global_paste(event)
        elif event.keycode == 67:
            return self.global_copy(event)
        elif event.keycode == 88:
            return self.global_cut(event)
        elif event.keycode == 65:
            return self.global_select_all(event)

    def _get_real_widget(self, widget):
        """Отримує справжній tk.Entry або tk.Text з CTkEntry/CTkTextbox обгортки."""
        import tkinter as tk
        if isinstance(widget, (tk.Entry, tk.Text)):
            return widget
        # CTkEntry містить внутрішній tk.Entry у атрибуті _entry
        if hasattr(widget, '_entry') and isinstance(widget._entry, tk.Entry):
            return widget._entry
        # CTkTextbox містить внутрішній tk.Text у атрибуті _textbox
        if hasattr(widget, '_textbox') and isinstance(widget._textbox, tk.Text):
            return widget._textbox
        return widget

    def global_paste(self, event):
        """Вставка: використовуємо focus_get() для надійного визначення активного поля."""
        import tkinter as tk
        focused = self.focus_get()
        if focused is None:
            return "break"
        widget = self._get_real_widget(focused)
        try:
            text = self.clipboard_get(type="STRING")
            if isinstance(widget, tk.Entry):
                try:
                    widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
                except tk.TclError:
                    pass
                widget.insert(widget.index(tk.INSERT), text)
            elif isinstance(widget, tk.Text):
                try:
                    widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
                except tk.TclError:
                    pass
                widget.insert(tk.INSERT, text)
        except tk.TclError:
            try:
                text = self.clipboard_get()
                if isinstance(widget, tk.Entry):
                    try:
                        widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
                    except tk.TclError:
                        pass
                    widget.insert(widget.index(tk.INSERT), text)
                elif isinstance(widget, tk.Text):
                    try:
                        widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
                    except tk.TclError:
                        pass
                    widget.insert(tk.INSERT, text)
            except tk.TclError:
                pass
        return "break"

    def global_copy(self, event):
        """Копіювання: використовуємо focus_get() для надійного визначення активного поля."""
        import tkinter as tk
        focused = self.focus_get()
        if focused is None:
            return "break"
        widget = self._get_real_widget(focused)
        try:
            if isinstance(widget, tk.Entry):
                selected = widget.selection_get()
                self.clipboard_clear()
                self.clipboard_append(selected)
            elif isinstance(widget, tk.Text):
                selected = widget.get(tk.SEL_FIRST, tk.SEL_LAST)
                self.clipboard_clear()
                self.clipboard_append(selected)
        except tk.TclError:
            pass
        return "break"

    def global_cut(self, event):
        """Вирізання: використовуємо focus_get() для надійного визначення активного поля."""
        import tkinter as tk
        focused = self.focus_get()
        if focused is None:
            return "break"
        widget = self._get_real_widget(focused)
        try:
            if isinstance(widget, tk.Entry):
                selected = widget.selection_get()
                self.clipboard_clear()
                self.clipboard_append(selected)
                widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
            elif isinstance(widget, tk.Text):
                selected = widget.get(tk.SEL_FIRST, tk.SEL_LAST)
                self.clipboard_clear()
                self.clipboard_append(selected)
                widget.delete(tk.SEL_FIRST, tk.SEL_LAST)
        except tk.TclError:
            pass
        return "break"

    def global_select_all(self, event):
        """Виділити все: використовуємо focus_get() для надійного визначення активного поля."""
        import tkinter as tk
        focused = self.focus_get()
        if focused is None:
            return "break"
        widget = self._get_real_widget(focused)
        try:
            if isinstance(widget, tk.Entry):
                widget.select_range(0, tk.END)
                widget.icursor(tk.END)
            elif isinstance(widget, tk.Text):
                widget.tag_add(tk.SEL, "1.0", tk.END)
                widget.mark_set(tk.INSERT, tk.END)
        except Exception:
            pass
        return "break"

if __name__ == "__main__":
    app = App()
    app.mainloop()


# Глобальні змінні довідки та оновлень для використання у веб-інтерфейсі
INFO_SECTIONS = [
    {
        "title": "🎙️ 1. Голос та Активація (VAD & Hotkeys)",
        "color": "#3b82f6",
        "content": (
            "• Що це та як допомагає: Система інтелектуальної активації К'ю розроблена для того, щоб ви могли повністю керувати асистентом без рук або за допомогою швидких комбінацій клавіш. Вона значно спрощує взаємодію, дозволяючи викликати асистента в будь-який момент.\r\n"
            "• Як користуватися:\r\n"
            "  - Локальний VAD (Silero ONNX): Просто почніть говорити. К'ю фоново слухає мікрофон і за допомогою нейромережевого детектора активності мови точно відокремлює ваш голос від подиху, фонового шуму комп'ютера, клацання клавіатури чи миші.\r\n"
            "  - Wake Words (Слова активації): Вимовте одне з налаштованих слів (наприклад, 'к'ю', 'кю', 'q', 'привіт к'ю').\r\n"
            "  - Головна гаряча клавіша: Натисніть 'Ctrl+Shift+Q' для негайного виклику асистента.\r\n"
            "  - Режим рації (Alt+Q): Затисніть та утримуйте 'Alt+Q' для швидкого диктування. Запис завершиться автоматично, щойно ви відпустите клавішу (ідеально для коротких команд).\r\n"
            "  - Barge-in (Перебивання): Якщо К'ю озвучує відповідь, а ви почнете говорити нову команду, асистент миттєво замовкне і перейде у режим слухання.\r\n"
            "  - Екстрена зупинка (Ctrl+Shift+A): Миттєво зупиняє поточне виконання скриптів, процесів або синтезу мовлення."
        )
    },
    {
        "title": "🧠 2. Штучний Інтелект та Синтез (AI, STT & TTS)",
        "color": "#a855f7",
        "content": (
            "• Що це та як допомагає: Це ядро обробки інформації та генерації відповідей. Воно поєднує локальні та хмарні нейромережі для миттєвого виконання команд та дружнього діалогу.\r\n"
            "• Як користуватися:\r\n"
            "  - Локальний ШІ Q-Brain: MLP нейромережа з 131 входом, яка працює на 100% локально та офлайн (час інференсу < 1 мс). Вона автоматично розпізнає ваші команди та формує відповіді.\r\n"
            "  - Три розмовні стилі: Q-Brain навчається стилям відповідей від трьох вчителів: Gemini (сухий/технічний), GPT (ввічливий/емпатичний) та Grok (неформальний/з гумором).\r\n"
            "  - Вибір ШІ Моделей (LLM): У вкладці 'Опції' налаштуйте Gemini API (Flash), xAI (Grok), Groq або локальну Ollama для загальних складних запитів.\r\n"
            "  - STT & TTS: Faster-Whisper розпізнає ваш голос офлайн, а Edge-TTS синтезує природне українське мовлення з високою інтонаційною чіткістю."
        )
    },
    {
        "title": "📺 3. Зір та Аналіз Екрана (Vision & Screen Memory)",
        "color": "#10b981",
        "content": (
            "• Що це та як допомагає: Дозволяє К'ю бачити те, що відбувається на вашому моніторі, та згадувати історію для контексту. Це незамінно для вирішення помилок, аналізу коду чи запитань щодо зображень на екрані.\r\n"
            "• Як користуватися:\r\n"
            "  - Аналіз екрана (Ctrl+Alt+Q): Натисніть цю комбінацію або додайте '[force_vision]' до запиту. К'ю зробить знімок екрана та автоматично проаналізує його.\r\n"
            "  - Supervision Annotator: Автоматично розпізнає межі та координати відкритих вікон додатків Windows на скріншоті. Завдяки цьому модель ШІ може бачити точне розташування кнопок та здійснювати точні кліки.\r\n"
            "  - Screen Memory (Time Machine): Фоновий процес кожні 20 секунд зберігає кадри екрана в оперативну пам'ять (останні 10 хвилин). Ви можете спитати: 'Що я робив 3 хвилини тому?' або 'Яка помилка виникла на екрані хвилину тому?', і К'ю проаналізує кадри з пам'яті."
        )
    },
    {
        "title": "🔊 4. Звук та SteelSeries Sonar (Audio & Routing)",
        "color": "#f97316",
        "content": (
            "• Що це та як допомагає: Система швидкого голосового керування звуком вашого комп'ютера та аудіо-пристроями. Дозволяє миттєво регулювати рівні звуку без відкриття системних мікшерів.\r\n"
            "• Як користуватися:\r\n"
            "  - Системна гучність: Скажіть 'гучність на 50' чи 'вимкни звук'.\r\n"
            "  - SteelSeries Sonar: К'ю інтегрований з віртуальними аудіоканалами Sonar. Ви можете окремо змінювати гучність для гри, робочого чату Discord, медіа (браузера/музики), мікрофона та допоміжного каналу (AUX). Наприклад: 'зменш звук гри на 20%', 'вимкни звук чату'.\r\n"
            "  - Ротація пристроїв: Швидко перемикайте аудіовиходи (наприклад, з колонок на навушники і навпаки) фразами типу 'перемкни динаміки на інші' або 'зміни мікрофон на інший'. Обробка відбувається локально за мілісекунди без залучення важкого ШІ."
        )
    },
    {
        "title": "🎵 5. Медіа-плеєр та YouTube (SoundCLI & Spotify)",
        "color": "#ec4899",
        "content": (
            "• Що це та як допомагає: Перетворює К'ю на вашого персонального ді-джея. Дозволяє слухати локальну медіатеку, завантажувати треки або транслювати звук прямо з інтернет-ресурсів.\r\n"
            "• Як користуватися:\r\n"
            "  - Власний медіа-плеєр: Скажіть 'увімкни музику', 'пауза', 'наступний трек'. Програма програє файли з папки 'Music/Q_Library'.\r\n"
            "  - YouTube Downloader (yt-dlp): Голосова команда 'завантаж [назва пісні]' знайде відео на YouTube, конвертує його в MP3, автоматично заповнить теги та обкладинку й збереже в бібліотеку.\r\n"
            "  - YouTube Стрімінг: Фраза 'увімкни/програй [назва]' запустить пряме онлайн-відтворення звуку без збереження файлу на жорсткий диск.\r\n"
            "  - Spotify-керування: Якщо локальний плеєр не запущено, К'ю перенаправляє медіа-команди (наступний трек, попередня, пауза) безпосередньо в Spotify за допомогою емуляції системних клавіш."
        )
    },
    {
        "title": "🔒 6. Безпека та Виконання Коду (Sandbox & Script Guard)",
        "color": "#ef4444",
        "content": (
            "• Що це та як допомагає: Система безпеки вашого комп'ютера. Вона захищає операційну систему від випадкового виконання шкідливого коду, який може згенерувати ШІ.\r\n"
            "• Як користуватися:\r\n"
            "  - Script Guard: Працює повністю автоматично у фоні. Якщо ШІ пропонує виконати PowerShell або Python-код, Script Guard аналізує його на вміст небезпечних інструкцій (як-от видалення файлів, зміна реєстру, вимкнення ПК). При виявленні загрози виконання блокується, а в інтерфейсі з'являється вимога вашого ручного підтвердження.\r\n"
            "  - Docker Sandbox: Якщо функція активована в налаштуваннях, усі Python-скрипти, які генерує К'ю для розрахунків (і які не потребують взаємодії з вікнами Windows), запускаються в ізольованому контейнері Docker (python:alpine) без доступу до ваших дисків."
        )
    },
    {
        "title": "📚 7. Obsidian-Style RAG та База Знань",
        "color": "#f59e0b",
        "content": (
            "• Що це та як допомагає: Дозволяє завантажувати власні текстові документи, інструкції чи конспекти в базу знань К'ю. Асистент зможе відповідати на запитання, використовуючи інформацію з цих документів (Retrieval-Augmented Generation).\r\n"
            "• Як користуватися:\r\n"
            "  - Додавання документів: Перейдіть на вкладку 'RAG' і натисніть 'Додати документ' (підтримуються формати PDF, DOCX, TXT, MD). Файли зберігаються у папці 'knowledge_base/'.\r\n"
            "  - Версіонування (Git): Додавання або видалення файлів автоматично ініціює локальний Git-коміт у репозиторії бази знань. Це зберігає повну історію редагувань і дозволяє відкочуватися до попередніх версій документів.\r\n"
            "  - TokenJuice: Перед відправкою тексту до моделі ШІ К'ю автоматично стискає великі документи (видаляє зайві теги, дублікати літер, оптимізує посилання), заощаджуючи до 40% ліміту токенів вашого API."
        )
    },
    {
        "title": "✈️ 8. Telegram та Веб-інтерфейс (Telegram Bot & Q Cloud)",
        "color": "#06b6d4",
        "content": (
            "• Що це та як допомагає: Дозволяє віддалено керувати вашим комп'ютером з будь-якої точки світу через мобільний додаток Telegram або зручний веб-інтерфейс у браузері.\r\n"
            "• Як користуватися:\r\n"
            "  - Telegram Bot: Увімкніть його в налаштуваннях і вкажіть API токен бота від @BotFather. Знайдіть свого бота в Telegram, введіть `/auth [ваш ключ з налаштувань]` і ви зможете відправляти будь-який текст (як команди для ПК), запитувати скріншоти екрана та перевіряти стан.\r\n"
            "  - Q Cloud Web UI: Запускає локальний веб-сервер FastAPI на вказаному порті. Відкривши сторінку в браузері, ви отримаєте повноцінне Glassmorphism-меню.\r\n"
            "  - Безпека: Доступ до веб-панелі захищено екраном блокування, що вимагає авторизації через ваш персональний Telegram-ключ. Трансляція екрана працює лише тоді, коли сторінка відкрита в браузері, заощаджуючи ресурси ПК."
        )
    },
    {
        "title": "🔌 9. Інтеграція Акаунтів (Gmail & Discord Webhook)",
        "color": "#14b8a6",
        "content": (
            "• Gmail SMTP/IMAP: Надсилання листів собі чи іншим контактам за допомогою голосу, а також перевірка "
            "кількості непрочитаних повідомлень у поштовій скриньці.\r\n"
            "• Discord Webhook: Надсилання сповіщень та текстових повідомлень у вибрані канали Discord прямо через запити."
        )
    },
    {
        "title": "👋 10. Безконтактне Керування Жестами та Віртуальна клавіатура (Camera Gestures)",
        "color": "#84cc16",
        "content": (
            "• Що це та як допомагає: Інноваційна система безконтактного керування комп'ютером за допомогою жестів рук перед веб-камерою на базі технології MediaPipe Hands. Дозволяє керувати мишкою та вводити текст за допомогою віртуальної клавіатури без фізичного контакту.\r\n"
            "• Як користуватися:\r\n"
            "  - Увімкнення: Натисніть кнопку 👋 у верхній панелі керування або перейдіть на вкладку 'Камера'.\r\n"
            "  - Віртуальна клавіатура ЙЦУКЕН: Має два режими: 'На столі' (проекція паперу на віртуальну сітку за допомогою перспективного перетворення та 4-точкового dwell-калібрування) та 'У повітрі' (малювання сітки по центру кадру).\r\n"
            "  - Введення літер: Утримуйте вказівний палець над потрібною клавішею сітки протягом 0.8 секунд для її друку (підтверджується звуковим sfx та прогрес-індикатором навколо пальця).\r\n"
            "  - Список доступних жестів:\r\n"
            "    1. 👆 Рух вказівного + середнього пальців разом (Cursor Mode): Плавне переміщення курсора миші по екрану. Рух відстежується в межах активної зони камери з автоматичним програмним згладжуванням (smooth factor = 4.0) для уникнення дрижання рук.\r\n"
            "    2. 👌 Зведення пальців разом / Тап (Index Tap / Click): Імітує лівий клік миші. Коли відстань між кінчиками вказівного та середнього пальців менша за поріг (dist < 0.045), асистент здійснює клік (з дебаунс-захистом 1.5 сек).\r\n"
            "    3. ✊ Кулак / Всі пальці стиснуті (Fist / Pause): Миттєво ставить відтворення медіа-плеєра (або Spotify) на паузу.\r\n"
            "    4. ✋ Відкрита долоня / Всі пальці розчепірені (Open Palm / Play): Продовжує відтворення музики в плеєрі.\r\n"
            "    5. 👋 Власні жести (Custom Gestures): Ви можете самостійно записати будь-яке положення руки перед камерою та призначити йому виконання текстової голосової команди К'ю або імітацію клавіші Windows у вкладці 'Камера'."
        )
    },
    {
        "title": "🎨 11. Преміум-інтерфейс (Cyberpunk Glassmorphism)",
        "color": "#6366f1",
        "content": (
            "• Obsidian Тематика: Глибокий вугільно-чорний та слейтовий колір фону із яскравими фіолетовими (Indigo) та лавандовими градієнтними рамками карток.\r\n"
            "• Сучасна бічна панель: Компактна бічна панель навігації (шириною 90px) зі світлодіодною індиго-підсвіткою активної вкладки.\r\n"
            "• Розумний статус: Динамічний світлодіодний індикатор стану (● Вимкнено / ● Працює) у верхньому заголовку.\r\n"
            "• Хакерська консоль: Чорний лог-термінал зі шрифтом Consolas та зеленим текстом для зручного відстеження та відлагодження процесів у реальному часі."
        )
    },
    {
        "title": "🧩 12. Q Mod Hub та Менеджер плагінів (Plugins & Modding)",
        "color": "#c084fc",
        "content": (
            "• Що це та як допомагає: Повноцінний вбудований маркетплейс та менеджер плагінів у стилі програми Windhawk. Дозволяє користувачеві розширювати можливості асистента новими голосовими командами з багатьох джерел GitHub.\r\n"
            "• Як користуватися:\r\n"
            "  - Джерела моніторингу: Ви можете додавати кілька репозиторіїв GitHub (наприклад, 'власник/репозиторій') до списку моніторингу. К'ю постійно відстежує їх і завантажує нові плагіни автоматично.\r\n"
            "  - ШІ-перекладач описів: Всі сторонні плагіни автоматично перекладаються українською мовою за допомогою ШІ-ядра К'ю із виділенням суті, функціоналу та впливу на асистента.\r\n"
            "  - Встановлення та Керування: Встановлюйте будь-які плагіни в 1 клік, вмикайте або вимикайте їх за допомогою перемикачів без перезапуску ядра."
        )
    }
]

INFO_COMMANDS = [
    {
        "category": "🔊 Керування звуком та SteelSeries Sonar",
        "color": "#f97316",
        "commands": [
            {"phrase": "гучність на [0-100] / звук на [0-100]", "desc": "Встановити загальну системну гучність на вказаний відсоток."},
            {"phrase": "вимкни звук / вимкни гучність", "desc": "Повністю приглушити системний звук (рівень 0%)."},
            {"phrase": "увімкни звук / включи звук", "desc": "Повернути звук на середній рівень (50%)."},
            {"phrase": "встанови гучність [канал] на [0-100]", "desc": "Встановити гучність для каналу SteelSeries Sonar (гра, чат, медіа, мікрофон, допоміжний, навушники, колонки)."},
            {"phrase": "вимкни звук [канал] / вимкни гучність [канал]", "desc": "Приглушити окремий аудіоканал Sonar."},
            {"phrase": "увімкни звук [канал] / включи звук [канал]", "desc": "Ввімкнути звук на окремому каналі Sonar (рівень 50%)."},
            {"phrase": "перемкни мікрофон на інший / зміни мікрофон", "desc": "Миттєво перемкнути активний пристрій запису на наступний доступний у системі мікрофон."},
            {"phrase": "перемкни динамік на інший / зміни динаміки", "desc": "Перемкнути active пристрій відтворення на колонки/навушники."}
        ]
    },
    {
        "category": "🎵 Керування медіа-плеєром та YouTube/Spotify",
        "color": "#ec4899",
        "commands": [
            {"phrase": "грай / продовж / увімкни музику", "desc": "Продовжити відтворення локального медіа-плеєра."},
            {"phrase": "пауза / постав на паузу / зупини музику", "desc": "Призупинити відтворення музики."},
            {"phrase": "зупини відтворення / вимкни музику", "desc": "Повністю зупинити локальний плеєр."},
            {"phrase": "наступна / наступний трек / next", "desc": "Перемкнути на наступну пісню."},
            {"phrase": "попередня / попередній трек / prev", "desc": "Перемкнути на попередню пісню."},
            {"phrase": "запусти спотіфай / увімкни музику в spotify", "desc": "Відкрити додаток Spotify та запустити відтворення музики."},
            {"phrase": "завантаж [назва пісні]", "desc": "Знайти та завантажити аудіотрек з YouTube у папку 'Music/Q_Library' з метаданими та обкладинкою."},
            {"phrase": "увімкни / програй [назва пісні]", "desc": "Увімкнути онлайн-стрімінг вибраної пісні безпосередньо з YouTube."}
        ]
    },
    {
        "category": "🐋 Керування контейнерами Docker",
        "color": "#ef4444",
        "commands": [
            {"phrase": "список контейнерів / покажи контейнери", "desc": "Вивести список усіх запущених та зупинених Docker-контейнерів на ПК."},
            {"phrase": "запусти [ім'я контейнера] / старт [ім'я]", "desc": "Запустити вибраний контейнер Docker."},
            {"phrase": "зупини [ім'я контейнера] / стоп [ім'я]", "desc": "Зупинити активний контейнер Docker."},
            {"phrase": "логи [ім'я контейнера] / покажи логи [ім'я]", "desc": "Показати останні 40 рядків журналів (логів) вибраного контейнера Docker."},
            {"phrase": "статус [ім'я контейнера] / інфо [ім'я]", "desc": "Перевірити працездатність та поточний статус (health check) контейнера."}
        ]
    },
    {
        "category": "✈️ Робота з Telegram та Discord",
        "color": "#06b6d4",
        "commands": [
            {"phrase": "відкрий чат з [ім'я контакту]", "desc": "Запустити Telegram та автоматично перейти до діалогу з вказаним користувачем."},
            {"phrase": "відкрий в телеграмі чат [ім'я контакту]", "desc": "Альтернативний запит для пошуку діалогу в Telegram."},
            {"phrase": "відключись від дзвінка / вийди з войсу", "desc": "Здійснити автоматичний вихід з голосового чи відеоканалу Discord (або закрити поточний месенджер для завершення виклику)."}
        ]
    },
    {
        "category": "🖥️ Системне керування та запуск додатків",
        "color": "#3b82f6",
        "commands": [
            {"phrase": "запусти [назва програми] / відкрий [назва]", "desc": "Відкрити будь-яку стандартну програму Windows (напр. Discord, Steam, Google Chrome) або ваш ярлик з вкладки 'Ярлики'."},
            {"phrase": "запусти counter-strike 2 / кс2", "desc": "Спеціальна інтеграція для швидкого запуску гри CS2."},
            {"phrase": "закрий [назва програми] / вимкни [програму]", "desc": "Швидко завершити процес запущеної програми в ОС (через PowerShell Stop-Process)."}
        ]
    },
    {
        "category": "🤖 ШІ Функції, Зір та Time Machine",
        "color": "#8b5cf6",
        "commands": [
            {"phrase": "що ти бачиш на екрані? / подивись на екран", "desc": "Зробити знімок екрана, накласти рамки вікон і дати ШІ проаналізувати поточне зображення."},
            {"phrase": "прочитай текст на екрані / знайди [елемент]", "desc": "Використати Vision-модель для виявлення тексту чи елементів інтерфейсу на робочому столі."},
            {"phrase": "що я робив [X] хвилин тому? / що було на екрані", "desc": "Активувати Screen Memory (Time Machine) для аналізу кадрів історії робочого столу за останні 10 хвилин."},
            {"phrase": "[будь-яке запитання або задача]", "desc": "Вільне спілкування з ШІ: генерація коду, пошук інформації в інтернеті, робота з базою знань RAG, переклад тощо."}
        ]
    },
    {
        "category": "🧩 Команди встановлених плагінів (Q Mod Hub)",
        "color": "#c084fc",
        "commands": [
            {"phrase": "встанови яскравість екрана на [0-100]% / зроби екран яскравішим", "desc": "Змінити яскравість монітора комп'ютера (потребує плагін 'Яскравість екрана')."},
            {"phrase": "яка погода у [місто]? / яка зараз температура у [місто]?", "desc": "Отримати поточний звіт про погоду та швидкість вітру для будь-якого міста світу (потребує плагін 'Прогноз погоди')."},
            {"phrase": "конвертуй [сума] [валюта] в [валюта] / скільки буде [сума] [валюта] в [валюта]", "desc": "Перевести грошові кошти за поточним ринковим курсом (потребує плагін 'Конвертер валют')."}
        ]
    }
]

INFO_UPDATES = [
    {
        "version": "v4.6 (Локальний ШІ Q-Brain, фонове навчання та три стилі відповідей)",
        "date": "01.07.2026, 16:00",
        "details": (
            "• Інтерактивне керування Q-Brain: Додано преміум-панель керування ШІ-модулем у вкладку 'Пам'ять' з LED-індикатором активності ваг.\r\n"
            "• Фонове навчання: Реалізовано фоновий запуск навчання моделі на PyTorch з трансляцією логу в реальному часі.\r\n"
            "• Редактор програми навчання: Впроваджено вбудований модальний редактор JSON-датасету з перевіркою коректності формату.\r\n"
            "• Три розмовні стилі: Навчено модель адаптувати свої відповіді під Gemini (структурований), GPT (ввічливий) та Grok (неформальний/з гумором)."
        )
    },
    {
        "version": "v4.5 (Гібридний ШІ-агент та локальний інференс-класифікатор)",
        "date": "01.07.2026, 15:45",
        "details": (
            "• Гібридна архітектура: Спроектовано систему Triple-Teacher RLAIF для навчання ШІ-учня на базі переваг Gemini, GPT та Grok.\r\n"
            "• Швидкий інференс: Реалізовано локальний класифікатор намірів (IntentModel) на PyTorch з експортом ваг та сумісним C++ і Python інференсом.\r\n"
            "• Миттєве виконання: Інтегровано offline intent-класифікатор у ядро К'ю (ai_agent.py) для миттєвого відпрацювання базових системних команд (час виконання < 1 мс)."
        )
    },
    {
        "version": "v4.4 (Edge-triggered жести та користувацькі жести перед веб-камерою)",
        "date": "01.07.2026, 14:15",
        "details": (
            "• Edge-triggered логіка: Усунуто ефект 'залипання' (sticky gestures) за допомогою стабілізації кадрів та спрацювання подій лише при зміні стану жесту.\r\n"
            "• Власні користувацькі жести: Додано інтерактивну систему запису та розпізнавання нових жестів користувача без програмування.\r\n"
            "• Призначення дій: Записаним жестам можна призначати виконання текстових голосових команд К'ю або імітацію натискань гарячих клавіш Windows."
        )
    },
    {
        "version": "v4.3 (Мульти-моніторинг джерел плагінів та ШІ-переклад описів)",
        "date": "Червень 2026",
        "details": (
            "• Моніторинг багатьох джерел: Додано підтримку постійного відстеження та завантаження плагінів з кількох репозиторіїв GitHub одночасно (як репозиторіїв-каталогів з plugins.json, так і окремих плагінів-репозиторіїв з manifest.json).\r\n"
            "• Асинхронний ШІ-перекладач: Інтегровано інтелектуальний переклад описів сторонніх плагінів українською мовою з автоматичним виділенням суті, функціоналу та впливу на роботу К'ю за допомогою локального/хмарного ШІ-ядра.\r\n"
            "• Кешування перекладів: Усі згенеровані переклади зберігаються у локальному файлі-кеші для миттєвого відображення при наступних запусках.\r\n"
            "• Посилання на джерела: У картках плагінів додано прямі посилання на GitHub-репозиторії розробників для зручного ознайомлення з кодом."
        )
    },
    {
        "version": "v4.2 (Пошук та автоматичне встановлення плагінів з GitHub)",
        "date": "Червень 2026",
        "details": (
            "• Пошук плагінів: Реалізовано інтерактивний пошук по GitHub-репозиторіях з топіком q-assistant-plugin прямо з меню Q Mod Hub.\r\n"
            "• Пряма інсталяція: Додано встановлення в один клік сторонніх плагінів за адресою репозиторію (у форматі 'власник/назва').\r\n"
            "• Автоматизація: К'ю самостійно завантажує manifest.json та plugin.py, створює структуру папок та миттєво активує розширення без перезапуску."
        )
    },
    {
        "version": "v4.1 (Покращення зв'язку з GitHub та UX в Q Mod Hub)",
        "date": "Червень 2026",
        "details": (
            "• Налаштування репозиторію: Додано можливість вказувати власний GitHub-репозиторій для завантаження плагінів безпосередньо з налаштувань хабу.\r\n"
            "• Індикатор підключення: Впроваджено інтерактивний badge-статус зв'язку з GitHub (Connected / 404 Not Found / Connection Error).\r\n"
            "• Виправлення встановлення: Виправлено критичну помилку інсталяції плагінів, завантажених динамічно з GitHub.\r\n"
            "• Оптимізація списків (UX): Збільшено максимальну висоту списків плагінів для уникнення надмірного стиснення карток."
        )
    },
    {
        "version": "v4.0 (Q Mod Hub — Інтегрований маркетплейс та менеджер плагінів)",
        "date": "Червень 2026",
        "details": (
            "• Менеджер плагінів: Реалізовано вбудований хаб модів Q Mod Hub у стилі програми Windhawk для легкого встановлення, ввімкнення/вимкнення та видалення плагінів.\r\n"
            "• Рекомендовані моди: Інтегровано 3 вбудованих плагіни для миттєвого встановлення в 1 клік: 'Яскравість екрана' (WMI регулювання), 'Прогноз погоди' (Open-Meteo API) та 'Конвертер валют' (ER-API).\r\n"
            "• Гаряче перезавантаження (Hot-Reloading): Реалізовано динамічне ввімкнення та вимкнення плагінів на льоту без перезапуску асистента шляхом очищення кешу sys.modules та оновлення системного промпту LLM.\r\n"
            "• Перегляд деталей та вихідного коду: Додано Glassmorphic модальне вікно перегляду повних деталей плагіна з табами опису, вихідного коду мода та журналу змін."
        )
    },
    {
        "version": "v3.9 (Виправлення 5 критичних багів асистента)",
        "date": "Червень 2026",
        "details": (
            "• HUD-віджет: Виправлено життєвий цикл віджета, додано безпечний after-виклик для уникнення збоїв.\r\n"
            "• Docker Sandbox: Додано автоматичний fallback у локальне середовище у разі відсутності запущеного демона Docker.\r\n"
            "• TTS Engine: Впроваджено thread-lock для безпечного пореченнєвого відтворення синтезу без накладання звуку.\r\n"
            "• Media Player: Додано повне очищення завантажених тимчасових YouTube-файлів для запобігання переповненню диска.\r\n"
            "• COM API: Усі COM-операції керування аудіо пристроями винесено в окремі STA-потоки із викликом CoInitialize."
        )
    },
    {
        "version": "v3.8 (Виправлення рендерингу кирилиці та жестів у фоні)",
        "date": "Червень 2026",
        "details": (
            "• Відображення літер: Виправлено відображення знаків питання '??' на кадрах веб-камери. "
            "Малювання літер розкладки ЙЦУКЕН та тексту калібрування тепер виконується через Pillow TrueType шрифт Arial.\r\n"
            "• Фоновий жест-контроль: Додано автоматичний запуск жестів у фоні при увімкненні трансляції камери у веб-інтерфейсі.\r\n"
            "• Оптимізація вікон: Запобігання показу та автоматичне закриття додаткового вікна OpenCV 'Q Gesture Feed' при стрімінгу камери у веб-інтерфейс."
        )
    },
    {
        "version": "v3.7 (Інтеграція камери та віртуальної ЙЦУКЕН клавіатури)",
        "date": "Червень 2026",
        "details": (
            "• Візуальна клавіатура: Додано два режими введення — 'На столі' (проектування паперової клавіатури через Homography калібрування) та 'У повітрі' (наекранна сітка ЙЦУКЕН).\r\n"
            "• Жест-калібрування: Реалізовано інтерактивне калібрування 4-х кутів за допомогою утримання пальця (1.5 сек) з dwell-time індикатором та звуковим sfx-підтвердженням.\r\n"
            "• Стрімінг камери: Впроваджено передачу кадрів у реальному часі через evaluate_js з JPEG-якістю 55 для збереження продуктивності.\r\n"
            "• Автоматична зупинка: Камера автоматично вимикається при перемиканні на іншу вкладку для економії ресурсів системи."
        )
    },
    {
        "version": "v3.6 (Оптимізація та inline-архітектура веб-сервера)",
        "date": "Червень 2026",
        "details": (
            "• Усунення q_daemon.py: Повністю видалено локальний клієнт-демон, що створював зайве навантаження на процесор та диски.\r\n"
            "• Оптимізація q_server.py: Веб-сервер переведено на inline-режим. Захоплення скріншотів (PIL.ImageGrab) та виконання команд (core.process_text_input) тепер відбуваються безпосередньо у сервері.\r\n"
            "• Захист від регресій: У правила розробника .agents/AGENTS.md додано вимогу зберігати оптимізовану inline-архітектуру та усувати ризики повторного впровадження демон-клієнтів."
        )
    },
    {
        "version": "v3.5 (Відновлення віддаленого веб-керування ПК)",
        "date": "Червень 2026",
        "details": (
            "• Відновлено q_daemon.py: Повернуто відсутній у робочій директорії файл локального фонового клієнта (daemon), що транслює екран хоста та приймає віддалені команди.\r\n"
            "• Виправлено q_server.py: Повернуто вебсокет-endpoint '/ws/daemon' та відповідну логіку комунікації сервера з демоном. Це повністю відновило працездатність віддаленого веб-керування через Інтернет / локальну мережу.\r\n"
            "• Безпека та тунелювання: Веб-інтерфейс віддаленого доступу тепер надійно підключається та транслює знімки екрана хоста користувачу з авторизацією за кодом доступу."
        )
    },
    {
        "version": "v3.4 (Виправлення автозапуску та повторного прослуховування)",
        "date": "Червень 2026",
        "details": (
            "• Автозапуск прослуховування: Виправлено роботу опції 'Слухати при старті' у веб-інтерфейсі (тепер прослуховування коректно активується при старті програми).\r\n"
            "• Покращене повторне прослуховування (Follow-up): Реалізовано повне очищення аудіо-буферів і RNN-стану Silero VAD після завершення промови асистента. Це усуває помилкові спрацювання від динаміків та покращує розпізнавання другого запиту.\r\n"
            "• Синхронізація HUD: Додано автоматичне перемикання статусу HUD на 'Listening' під час вікна очікування follow-up та повернення до сну ('Sleeping') при таймауті."
        )
    },
    {
        "version": "v3.3 (Розширена довідка та Голосові команди)",
        "date": "Червень 2026",
        "details": (
            "• Голосові команди: Додано абсолютно нову підвкладку в розділі Інфо з повним списком усіх голосових команд, розділених на 6 логічних блоків (аудіо, медіа, докер, TG/Discord, системні та ШІ).\r\n"
            "• Акордеони функцій: Опис функцій на вкладці Інфо перетворено на зручні акордеони (collapsible cards), що згортаються та розгортаються при натисканні.\r\n"
            "• Розширений опис: Значно збільшено обсяг та інформативність кожного розділу довідки (призначення, спосіб використання, користь).\r\n"
            "• Детальний жест-контроль: У пункті 10 довідки розписано повний список жестів камери (рух курсора, клік миші, пауза та відтворення) та принципи їх роботи."
        )
    },
    {
        "version": "v3.2 (Керування та редагування пам'яті Q)",
        "date": "Червень 2026",
        "details": (
            "• Редагування пам'яті: Додано повноцінну інтерактивну форму під списком у вкладці 'Пам'ять' для додавання, оновлення, видалення та очищення голосових команд.\r\n"
            "• Кнопка Редагувати: Навпроти кожної команди у списку додано кнопку 'Редагувати', що миттєво заповнює форму обраними даними.\r\n"
            "• Покращений API JSBridge: Розширено backend-методами get_memory_commands, save_memory_item та delete_memory_item для динамічної синхронізації з JSON-файлом."
        )
    },
    {
        "version": "v1.7 (Преміум-редизайн GUI)",
        "date": "Червень 2026",
        "details": (
            "• Glassmorphism & Cyberpunk: Повністю перероблено кольорову гаму інтерфейсу. Впроваджено глибокий вугільно-чорний фон, затишні картки з рамками та яскраві Indigo акценти.\r\n"
            "• Оновлення статусів: Замінено текстовий статус на динамічний LED-індикатор з крапкою ● (червоний/зелений).\r\n"
            "• Стильна консоль: Консоль логування стилізована під термінал розробника (чорний фон, зелений шрифт Consolas).\r\n"
            "• Покращені картки та списки: Вкладки RAG, Telegram, Пам'ять та Власні команди отримали сучасний вигляд з заокругленими межами та плоскими кнопками."
        )
    },
    {
        "version": "v1.6 (Швидке перемикання аудіо-пристроїв)",
        "date": "Червень 2026",
        "details": (
            "• Детерміноване перемикання: Додано швидке розпізнавання команд перемикання пристроїв вводу/виводу у try_parse_audio_control. "
            "Асистент автоматично ротує активні мікрофони або пристрої відтворення за командами 'переключи мікрофон на інший', 'зміни пристрій виводу' тощо.\r\n"
            "• Потокобезпечність COM: Огорнуто виклики PyCaw у CoInitialize/CoUninitialize для усунення попереджень або збоїв COM при керуванні звуком з фонових потоків."
        )
    },
    {
        "version": "v1.5 (SteelSeries Sonar & Стабільність)",
        "date": "Червень 2026",
        "details": (
            "• Спліт-мікшер Sonar: Реалізовано детерміноване перехоплення команд встановлення гучності для віртуальних аудіоканалів (гра, чат, медіа, мікрофон, aux) до передачі в LLM.\r\n"
            "• Запобігання помилкам: Виправлено баг, через який фраза 'вимкни звук гри' помилково сприймалася як команда закрити гру. "
            "Парсер закриття додатків тепер ігнорує слова, пов'язані з гучністю."
        )
    },
    {
        "version": "v1.4 (Швидкість та Довідка)",
        "date": "Червень 2026",
        "details": (
            "• Ліниві імпорти (Lazy loading): Оптимізовано імпорт важких бібліотек (pyglet, pygame, docx, fitz, openai, google.generativeai, tts_engine). Це дозволило скоротити час холодного старту асистента з 7 секунд до майже миттєвого!\r\n"
            "• Миттєвий вихід: Завершення фонових потоків та системного трею тепер відбувається примусово через os._exit(0), скоротивши час закриття програми з 2 секунд до миттєвого.\r\n"
            "• Асинхронне завантаження пристроїв: Сканування мікрофонів та динаміків перенесено у фоновий потік при відкритті вкладки налаштувань, що усунуло фризи інтерфейсу при старті.\r\n"
            "• Вкладка Функціонал/Довідка: Створено нову сторінку з розділенням на опис систем та хронологічний журнал оновлень.\r\n"
            "• Збір історії: Написано інструмент gather_history.py для автоматичного аналізу та архівування звітів розробки."
        )
    },
    {
        "version": "v1.3 (Автоналаштування мікрофона та дослідження)",
        "date": "Червень 2026",
        "details": (
            "• find_working_mic.py: Розроблено автономну утиліту для автовизначення та вибору робочого індексу мікрофона в разі збоїв у реєстрі Windows.\r\n"
            "• Тюнінг VAD: Оптимізовано чутливість детектора тиші та таймінг очікування follow-up команд (за замовчуванням 5 секунд).\r\n"
            "• Дослідження заліза: Проведено аналіз збоїв графічної підсистеми Windows (Shift+Ctrl+Win+B), підготовлено огляд продуктивності серії відеокарт RTX 5000 та розраховано бюджетні конфігурації ПК на ринку Польщі (у злотих)."
        )
    },
    {
        "version": "v1.2 (Ера VAD, Безпека та Звукові Канали)",
        "date": "Червень 2026",
        "details": (
            "• Голосовий датчик Silero VAD (ONNX): Впроваджено локальне фонове прослуховування мікрофона для повного ігнорування фонового шуму ПК та кліків миші.\r\n"
            "• Docker Sandbox: Захищено хост-систему за допомогою запуску стороннього Python коду в ізольованому контейнері alpine.\r\n"
            "• Script Guard: Реалізовано перевірку скриптів на деструктивні команди (del, rm, shutdown) з вимогою ручного підтвердження у GUI.\r\n"
            "• SteelSeries Sonar мікшер: Інтегровано голосове керування каналами Sonar (Game, Chat, Media, Aux, Mic).\r\n"
            "• Рушії STT/TTS: Інтегровано Faster-Whisper (cuda/cpu int8) та Edge-TTS для локального розпізнавання та озвучення."
        )
    },
    {
        "version": "v1.1 (Керування Додатками та Виправлення)",
        "date": "Травень 2026",
        "details": (
            "• Запуск софту: Реалізовано систему запуску та ярликів для Discord, Steam, Spotify, CS2 тощо.\r\n"
            "• Стабільність батників: Виправлено баг з миттєвим закриттям консолі при старті start_q.bat.\r\n"
            "• Перехоплення порожніх фраз: Якщо користувач промовив лише wake-word без команди, асистент автоматично активує режим слухання, не завершуючи потік."
        )
    },
    {
        "version": "v1.0 (Перший Реліз)",
        "date": "Травень 2026",
        "details": (
            "• Ядро Q Assistant: Написано головний потік керування main.py та інтегровано Gemini 2.5 Flash, Grok та Groq ШІ провайдери.\r\n"
            "• Графічний інтерфейс: Створено CustomTkinter вікно з навігацією, логами консолі, налаштуваннями чутливості та гарячими клавішами.\r\n"
            "• Telegram Bot: Реалізовано бот telegram_bot.py з авторизацією /auth та можливістю трансляції скріншотів робочого столу.\r\n"
            "• Clipboard Fix: Додано Windows keycodes bindings для стабільного копіювання/вставки кириличного тексту в GUI."
        )
    }
]
