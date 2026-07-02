import tkinter as tk
import customtkinter as ctk
import math
import random
import threading

class NotificationBubble(ctk.CTkToplevel):
    def __init__(self, parent, text, x, y):
        super().__init__(parent)
        self.overrideredirect(True)
        self.wm_attributes("-topmost", True)
        
        # Transparent background trick on Windows
        self.transparent_color = "#010101"
        self.wm_attributes("-transparentcolor", self.transparent_color)
        self.configure(fg_color=self.transparent_color)
        
        # Frame with glassmorphism-like card look
        self.card = ctk.CTkFrame(
            self, 
            fg_color="#1e1e24", 
            border_color="#3a7ebf", 
            border_width=2,
            corner_radius=15
        )
        self.card.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.label = ctk.CTkLabel(
            self.card, 
            text=text, 
            text_color="white", 
            font=("Arial", 12, "bold"),
            wraplength=230,
            justify="left"
        )
        self.label.pack(padx=15, pady=10)
        
        # Adjust geometry
        self.update_idletasks()
        w = self.label.winfo_reqwidth() + 40
        h = self.label.winfo_reqheight() + 30
        w = max(150, min(260, w))
        h = max(50, min(150, h))
        
        self.geometry(f"{w}x{h}+{x}+{y}")
        
        # Auto-destroy and fade-out
        self.opacity = 1.0
        self.after(4000, self.start_fade)
        
    def start_fade(self):
        self.fade()
        
    def fade(self):
        if self.opacity > 0.05:
            self.opacity -= 0.1
            self.attributes("-alpha", self.opacity)
            self.after(50, self.fade)
        else:
            self.destroy()

class HUDWidget(ctk.CTkToplevel):
    def __init__(self, parent=None, on_click_callback=None):
        if parent is None:
            self.root_owner = ctk.CTk()
            self.root_owner.withdraw()
            super().__init__(self.root_owner)
        else:
            self.root_owner = None
            super().__init__(parent)
            
        self.title("Q HUD")
        self.geometry("200x200+100+100")
        
        # Remove borders & titlebar
        self.overrideredirect(True)
        self.wm_attributes("-topmost", True)
        
        # Transparent background configuration
        self.transparent_color = "#010101"
        self.wm_attributes("-transparentcolor", self.transparent_color)
        self.configure(fg_color=self.transparent_color)
        
        # Canvas for premium visualizer drawing
        self.canvas = tk.Canvas(
            self, 
            width=200, 
            height=200, 
            bg=self.transparent_color, 
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)
        
        # Drag support variables
        self._drag_start_x = 0
        self._drag_start_y = 0
        
        # Bind mouse drag
        self.canvas.bind("<Button-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.drag)
        
        if on_click_callback:
            self.canvas.bind("<Double-Button-1>", lambda e: on_click_callback())
            
        # Assistant states: "sleeping", "listening", "thinking", "speaking"
        self.state = "sleeping"
        self.phase = 0.0
        self.orb_scale = 1.0
        self.orb_grow = True
        self.speaking_amplitude = 0.0
        
        # Active notification tracking
        self.active_bubble = None
        
        # Start animation loop
        self.is_running = True
        self.animate()
        
    def start_drag(self, event):
        self._drag_start_x = event.x
        self._drag_start_y = event.y
        
    def drag(self, event):
        dx = event.x - self._drag_start_x
        dy = event.y - self._drag_start_y
        new_x = self.winfo_x() + dx
        new_y = self.winfo_y() + dy
        self.geometry(f"+{new_x}+{new_y}")
        
    def set_state(self, state):
        """Changes the animation state of the HUD widget."""
        if state in ["sleeping", "listening", "thinking", "speaking"]:
            self.state = state
            
    def show_notification(self, text):
        """Displays a fading notification bubble next to the widget."""
        # Dismiss existing bubble
        if self.active_bubble and self.active_bubble.winfo_exists():
            self.active_bubble.destroy()
            
        # Calculate position: to the right and slightly above the HUD
        hud_x = self.winfo_x()
        hud_y = self.winfo_y()
        
        # Place it 210px to the right, slightly shifted up
        bubble_x = hud_x + 205
        bubble_y = hud_y + 40
        
        # Create new bubble safely on Main Thread
        self.after(0, lambda: self._create_bubble_ui(text, bubble_x, bubble_y))
        
    def _create_bubble_ui(self, text, x, y):
        try:
            self.active_bubble = NotificationBubble(self, text, x, y)
        except Exception as e:
            print(f"[HUD] Помилка створення сповіщення: {e}")
            
    def animate(self):
        if not self.is_running:
            return
            
        try:
            self.canvas.delete("all")
            
            # Check speaking status automatically using pygame voice channel (1)
            import pygame
            try:
                is_speaking = pygame.mixer.Channel(1).get_busy()
            except:
                is_speaking = False
                
            active_state = self.state
            if is_speaking:
                active_state = "speaking"
            elif self.state == "speaking":
                self.state = "sleeping"
                active_state = "sleeping"
                
            # Draw visual elements based on current state
            center_x, center_y = 100, 100
            
            # 1. Base Glassmorphic Orb
            self.canvas.create_oval(
                center_x - 35, center_y - 35,
                center_x + 35, center_y + 35,
                fill="#151821", outline="#252a37", width=2
            )
            
            if active_state == "sleeping":
                # Sleeping State: Flat breathing line and dim cyan glow
                # A subtle pulse
                if self.orb_grow:
                    self.orb_scale += 0.005
                    if self.orb_scale >= 1.08: self.orb_grow = False
                else:
                    self.orb_scale -= 0.005
                    if self.orb_scale <= 0.95: self.orb_grow = True
                    
                glow_r = 30 * self.orb_scale
                self.canvas.create_oval(
                    center_x - glow_r, center_y - glow_r,
                    center_x + glow_r, center_y + glow_r,
                    outline="#00bfff", width=1
                )
                
                # A almost flat sine wave in the middle of the orb
                points = []
                for x in range(65, 135, 2):
                    y = center_y + 2 * math.sin(0.1 * x + self.phase)
                    points.append((x, y))
                self.canvas.create_line(points, fill="#00ffff", width=2, smooth=True)
                self.phase += 0.05
                
            elif active_state == "listening":
                # Listening State: Active living waves (Siri style)
                # Outer pulse
                if self.orb_grow:
                    self.orb_scale += 0.01
                    if self.orb_scale >= 1.15: self.orb_grow = False
                else:
                    self.orb_scale -= 0.01
                    if self.orb_scale <= 0.95: self.orb_grow = True
                
                # Draw outer glow
                glow_r = 38 * self.orb_scale
                self.canvas.create_oval(
                    center_x - glow_r, center_y - glow_r,
                    center_x + glow_r, center_y + glow_r,
                    outline="#3a7ebf", width=2
                )
                
                # Draw three overlapping waves with different colors & phase shifts
                self._draw_wave(center_y, 7, 0.08, self.phase, "#1f538d", 1)
                self._draw_wave(center_y, 11, 0.06, self.phase * 1.3, "#00bfff", 2)
                self._draw_wave(center_y, 5, 0.09, self.phase * 0.8, "#a2cffe", 1.5)
                
                self.phase += 0.15
                
            elif active_state == "thinking":
                # Thinking State: Rotating glowing circles / loading sphere
                if self.orb_grow:
                    self.orb_scale += 0.015
                    if self.orb_scale >= 1.12: self.orb_grow = False
                else:
                    self.orb_scale -= 0.015
                    if self.orb_scale <= 0.88: self.orb_grow = True
                
                # Dynamic glowing circle
                r = 35 * self.orb_scale
                self.canvas.create_oval(
                    center_x - r, center_y - r,
                    center_x + r, center_y + r,
                    outline="#00ff7f", width=3
                )
                
                # Thinking spinner dots or arc
                start_angle = (self.phase * 50) % 360
                self.canvas.create_arc(
                    center_x - r - 8, center_y - r - 8,
                    center_x + r + 8, center_y + r + 8,
                    start=start_angle, extent=90,
                    outline="#00ff7f", width=2, style="arc"
                )
                self.canvas.create_arc(
                    center_x - r - 8, center_y - r - 8,
                    center_x + r + 8, center_y + r + 8,
                    start=start_angle + 180, extent=90,
                    outline="#00bfff", width=2, style="arc"
                )
                self.phase += 0.1
                
            elif active_state == "speaking":
                # Speaking State: High dynamic soundwaves
                self.speaking_amplitude = 18 + 12 * math.sin(self.phase * 2)
                
                # Pulse central orb rapidly
                r = 35 + 5 * math.sin(self.phase * 3)
                self.canvas.create_oval(
                    center_x - r, center_y - r,
                    center_x + r, center_y + r,
                    outline="#ff007f", width=1
                )
                
                # High energy wave layers
                self._draw_wave(center_y, self.speaking_amplitude, 0.07, self.phase, "#ff007f", 2.5)
                self._draw_wave(center_y, self.speaking_amplitude * 0.7, 0.05, self.phase * 1.5, "#a2cffe", 2)
                self._draw_wave(center_y, self.speaking_amplitude * 0.4, 0.09, self.phase * 0.7, "#ffffff", 1)
                
                self.phase += 0.25
                
            # Draw Q Logo in the very center
            self.canvas.create_text(
                center_x, center_y,
                text="Q", fill="#ffffff",
                font=("Outfit", 26, "bold")
            )
            
        except Exception as e:
            print(f"[HUD Window Animation Error]: {e}")
            
        self.after(30, self.animate)
        
    def _draw_wave(self, center_y, max_amp, freq, phase, color, thickness):
        points = []
        # Draw wave constrained within canvas bounds, blending it out at edges (fade envelope)
        start_x, end_x = 40, 160
        for x in range(start_x, end_x, 2):
            # Sigmoid/Gaussian envelope to taper the wave at the edges
            dist_from_center = abs(x - 100)
            envelope = math.exp(-(dist_from_center ** 2) / 1100.0) # Fades out near 40 and 160
            
            y = center_y + max_amp * envelope * math.sin(freq * x + phase)
            points.append((x, y))
            
        if len(points) > 1:
            self.canvas.create_line(points, fill=color, width=thickness, smooth=True)

    def close(self):
        self.is_running = False
        if self.active_bubble and self.active_bubble.winfo_exists():
            self.active_bubble.destroy()
        self.destroy()
        if self.root_owner:
            try:
                self.root_owner.destroy()
            except:
                pass

if __name__ == "__main__":
    app = ctk.CTk()
    app.geometry("400x400")
    app.title("HUD Test Parent")
    
    # State switcher buttons
    hud = None
    
    def toggle_hud():
        global hud
        if hud is None:
            hud = HUDWidget(on_click_callback=lambda: hud.show_notification(f"Привіт! Мій статус: {hud.state}"))
        else:
            hud.close()
            hud = None
            
    btn = ctk.CTkButton(app, text="Toggle HUD", command=toggle_hud)
    btn.pack(pady=10)
    
    ctk.CTkButton(app, text="State: Sleeping", command=lambda: hud.set_state("sleeping") if hud else None).pack(pady=5)
    ctk.CTkButton(app, text="State: Listening", command=lambda: hud.set_state("listening") if hud else None).pack(pady=5)
    ctk.CTkButton(app, text="State: Thinking", command=lambda: hud.set_state("thinking") if hud else None).pack(pady=5)
    ctk.CTkButton(app, text="State: Speaking", command=lambda: hud.set_state("speaking") if hud else None).pack(pady=5)
    ctk.CTkButton(app, text="Show Notification", command=lambda: hud.show_notification("Це дуже крутий віджет К'ю у стилі Glassmorphism!") if hud else None).pack(pady=5)
    
    app.mainloop()
