import os

# Read the content of gui.py
with open("gui.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Replace __init__ section of App class
init_target = """    def __init__(self):
        super().__init__()
        self.title("Q Assistant")
        self.geometry("730x550")
        
        self.protocol("WM_DELETE_WINDOW", self.hide_window)
        
        self.core = AssistantCore()
        self.hud_widget = None
        self.is_active = False
        
        # Сітка: 2 колонки
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        
        # 1. Бокова панель (Sidebar)
        self.sidebar_frame = ctk.CTkFrame(self, width=150, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(10, weight=1) # Spacer row configured to push service buttons down
        
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Q Assistant", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 30))
        
        self.btn_nav_chat = ctk.CTkButton(self.sidebar_frame, text="💬 Чат / Управління", anchor="w", command=lambda: self.select_frame("chat"))
        self.btn_nav_chat.grid(row=1, column=0, padx=10, pady=5)
        
        self.btn_nav_settings = ctk.CTkButton(self.sidebar_frame, text="⚙️ Налаштування", anchor="w", command=lambda: self.select_frame("settings"))
        self.btn_nav_settings.grid(row=2, column=0, padx=10, pady=5)
        
        self.btn_nav_shortcuts = ctk.CTkButton(self.sidebar_frame, text="⚡ Власні команди", anchor="w", command=lambda: self.select_frame("shortcuts"))
        self.btn_nav_shortcuts.grid(row=3, column=0, padx=10, pady=5)
        
        self.btn_nav_memory = ctk.CTkButton(self.sidebar_frame, text="🧠 Пам'ять (Команди)", anchor="w", command=lambda: self.select_frame("memory"))
        self.btn_nav_memory.grid(row=4, column=0, padx=10, pady=5)
        
        self.btn_nav_console = ctk.CTkButton(self.sidebar_frame, text="📜 Логи (Консоль)", anchor="w", command=lambda: self.select_frame("console"))
        self.btn_nav_console.grid(row=5, column=0, padx=10, pady=5)
        
        self.btn_nav_rag = ctk.CTkButton(self.sidebar_frame, text="📚 База Знань", anchor="w", command=lambda: self.select_frame("rag"))
        self.btn_nav_rag.grid(row=6, column=0, padx=10, pady=5)
        
        self.btn_nav_telegram = ctk.CTkButton(self.sidebar_frame, text="✈️ Telegram керування", anchor="w", command=lambda: self.select_frame("telegram"))
        self.btn_nav_telegram.grid(row=7, column=0, padx=10, pady=5)
        
        self.btn_nav_integrations = ctk.CTkButton(self.sidebar_frame, text="🔑 Інтеграції", anchor="w", command=lambda: self.select_frame("integrations"))
        self.btn_nav_integrations.grid(row=8, column=0, padx=10, pady=5)
        
        self.btn_nav_info = ctk.CTkButton(self.sidebar_frame, text="ℹ️ Функціонал (Довідка)", anchor="w", command=lambda: self.select_frame("info"))
        self.btn_nav_info.grid(row=9, column=0, padx=10, pady=5)
        
        self.btn_full_restart = ctk.CTkButton(self.sidebar_frame, text="🔄 Перезапуск", fg_color="#1f538d", hover_color="#2b6cb0", command=self.restart_app)
        self.btn_full_restart.grid(row=11, column=0, padx=10, pady=(20, 5), sticky="s")
        
        self.btn_full_exit = ctk.CTkButton(self.sidebar_frame, text="❌ Повний вихід", fg_color="darkred", hover_color="#8B0000", command=self.quit_window_from_btn)
        self.btn_full_exit.grid(row=12, column=0, padx=10, pady=(5, 20), sticky="s")
        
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
        self.setup_info_frame()"""

# Normalize the target string for exact matching (replacing potential carriage returns)
init_target_norm = init_target.replace("\r\n", "\n")

init_replacement = """    def __init__(self):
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
        
        # Сітка: 2 колонки
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        
        # 1. Бокова панель (Sidebar)
        self.sidebar_frame = ctk.CTkFrame(self, width=180, corner_radius=0, fg_color=self.BG_SIDEBAR, border_width=1, border_color=self.BORDER_COLOR)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_propagate(False)
        self.sidebar_frame.grid_rowconfigure(11, weight=1) # Spacer row configured to push service buttons down
        
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Q Assistant", font=("Segoe UI", 20, "bold"), text_color=self.COLOR_ACCENT)
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 2))
        
        self.logo_sub = ctk.CTkLabel(self.sidebar_frame, text="SYSTEM OS ENGINE", font=("Segoe UI", 9, "bold"), text_color=self.COLOR_TEXT_MUTED)
        self.logo_sub.grid(row=1, column=0, padx=20, pady=(0, 20))
        
        btn_kwargs = {
            "fg_color": "transparent",
            "text_color": self.COLOR_TEXT_MUTED,
            "hover_color": self.BORDER_COLOR,
            "anchor": "w",
            "corner_radius": 8,
            "font": ("Segoe UI", 12, "bold"),
            "height": 36,
            "width": 160
        }
        
        self.btn_nav_chat = ctk.CTkButton(self.sidebar_frame, text="💬 Чат / Управління", command=lambda: self.select_frame("chat"), **btn_kwargs)
        self.btn_nav_chat.grid(row=2, column=0, padx=10, pady=4)
        
        self.btn_nav_settings = ctk.CTkButton(self.sidebar_frame, text="⚙️ Налаштування", command=lambda: self.select_frame("settings"), **btn_kwargs)
        self.btn_nav_settings.grid(row=3, column=0, padx=10, pady=4)
        
        self.btn_nav_shortcuts = ctk.CTkButton(self.sidebar_frame, text="⚡ Власні команди", command=lambda: self.select_frame("shortcuts"), **btn_kwargs)
        self.btn_nav_shortcuts.grid(row=4, column=0, padx=10, pady=4)
        
        self.btn_nav_memory = ctk.CTkButton(self.sidebar_frame, text="🧠 Пам'ять (Команди)", command=lambda: self.select_frame("memory"), **btn_kwargs)
        self.btn_nav_memory.grid(row=5, column=0, padx=10, pady=4)
        
        self.btn_nav_console = ctk.CTkButton(self.sidebar_frame, text="📜 Логи (Консоль)", command=lambda: self.select_frame("console"), **btn_kwargs)
        self.btn_nav_console.grid(row=6, column=0, padx=10, pady=4)
        
        self.btn_nav_rag = ctk.CTkButton(self.sidebar_frame, text="📚 База Знань", command=lambda: self.select_frame("rag"), **btn_kwargs)
        self.btn_nav_rag.grid(row=7, column=0, padx=10, pady=4)
        
        self.btn_nav_telegram = ctk.CTkButton(self.sidebar_frame, text="✈️ Telegram керування", command=lambda: self.select_frame("telegram"), **btn_kwargs)
        self.btn_nav_telegram.grid(row=8, column=0, padx=10, pady=4)
        
        self.btn_nav_integrations = ctk.CTkButton(self.sidebar_frame, text="🔑 Інтеграції", command=lambda: self.select_frame("integrations"), **btn_kwargs)
        self.btn_nav_integrations.grid(row=9, column=0, padx=10, pady=4)
        
        self.btn_nav_info = ctk.CTkButton(self.sidebar_frame, text="ℹ️ Довідка", command=lambda: self.select_frame("info"), **btn_kwargs)
        self.btn_nav_info.grid(row=10, column=0, padx=10, pady=4)
        
        self.btn_full_restart = ctk.CTkButton(
            self.sidebar_frame, 
            text="🔄 Перезапуск", 
            fg_color=self.COLOR_ACCENT, 
            hover_color=self.COLOR_ACCENT_HOVER, 
            font=("Segoe UI", 12, "bold"),
            corner_radius=8,
            height=34,
            width=160,
            command=self.restart_app
        )
        self.btn_full_restart.grid(row=12, column=0, padx=10, pady=(20, 5), sticky="s")
        
        self.btn_full_exit = ctk.CTkButton(
            self.sidebar_frame, 
            text="❌ Повний вихід", 
            fg_color=self.COLOR_RED, 
            hover_color=self.COLOR_RED_HOVER, 
            font=("Segoe UI", 12, "bold"),
            corner_radius=8,
            height=34,
            width=160,
            command=self.quit_window_from_btn
        )
        self.btn_full_exit.grid(row=13, column=0, padx=10, pady=(5, 20), sticky="s")
        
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
        self.setup_info_frame()"""

content_norm = content.replace("\r\n", "\n")

if init_target_norm in content_norm:
    content_norm = content_norm.replace(init_target_norm, init_replacement)
    print("App.__init__ replaced successfully!")
else:
    print("App.__init__ target not found!")

with open("gui.py", "w", encoding="utf-8") as f:
    f.write(content_norm)
