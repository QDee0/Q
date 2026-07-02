import customtkinter as ctk
import pywinstyles

class TestApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.geometry("400x300")
        self.title("Mica Test")
        
        # Застосовуємо стиль mica замість acrylic
        try:
            pywinstyles.apply_style(self, "mica")
        except Exception as e:
            print(f"Error: {e}")
        
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        lbl = ctk.CTkLabel(frame, text="Hello Mica Glassmorphism!", font=("Segoe UI", 16, "bold"), text_color="white")
        lbl.pack(pady=40)
        
        btn = ctk.CTkButton(frame, text="Close", command=self.destroy)
        btn.pack(pady=20)

if __name__ == "__main__":
    app = TestApp()
    app.mainloop()
