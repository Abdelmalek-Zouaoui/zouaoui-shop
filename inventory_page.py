import customtkinter as ctk
from app_theme import th, ACCENT, ACCENT_HV, is_light
from PIL import Image
import os

class InventoryPage(ctk.CTkFrame):
    def __init__(self, parent, db_manager, show_toast):
        super().__init__(parent, fg_color=th("BG_PAGE"))
        self.db = db_manager
        self.show_toast = show_toast
        
        self._build_header()
        self.grid_frame = ctk.CTkScrollableFrame(self, fg_color=th("BG_PAGE"))
        self.grid_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.refresh()

    def _build_header(self):
        header = ctk.CTkFrame(self, height=70, fg_color=th("BG_HEADER"))
        header.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(header, text="📦 Inventory Management", font=("Arial", 20, "bold")).pack(side="left", padx=20)
        
        ctk.CTkButton(header, text="+ Add Product", width=140, fg_color="#10b981", 
                      command=self._open_add).pack(side="right", padx=20)

    def _copy_bc(self, value, label):
        try:
            self.clipboard_clear()
            self.clipboard_append(value)
            label.configure(text="✔ Copied!", text_color=th("GREEN_FG"))
            self.after(1200, lambda: label.configure(
                text=f"🔖 {value}", text_color=th("FG_MUTED")))
        except Exception:
            pass

    def _open_add(self):
        from views.add_product_window import AddProductWindow
        # FIX 2: removed the stray `conn` argument — AddProductWindow no longer accepts it
        AddProductWindow(self, self.db, on_save_callback=self.refresh)

    def refresh(self):
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        
        # FIX 1: use the correct method name get_all_products() instead of get_all_products_with_stock()
        products = self.db.get_all_products()
        for i, (pid, name, cat, price, bc, img, stock) in enumerate(products):
            card = ctk.CTkFrame(self.grid_frame, width=200, height=250, fg_color=th("BG_CARD"))
            card.grid(row=i//4, column=i%4, padx=10, pady=10)
            
            ctk.CTkLabel(card, text=name, font=("Arial", 14, "bold"), text_color=th("FG_PRIMARY")).pack(pady=5)
            ctk.CTkLabel(card, text=f"{price} DA", text_color="#34d399").pack()
            ctk.CTkLabel(card, text=f"Stock: {int(stock)}", text_color=th("FG_MUTED")).pack()
            if bc:
                bc_lbl = ctk.CTkLabel(card, text=f"🔖 {bc}",
                                      font=("Arial", 10),
                                      text_color="#475569", cursor="hand2")
                bc_lbl.pack(pady=(2, 5))
                bc_lbl.bind("<Button-1>",
                            lambda _e, v=bc, lbl=bc_lbl: self._copy_bc(v, lbl))