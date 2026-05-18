"""
main.py - Entry point for the ShopVerse Tkinter E-Commerce App
Run this file: python main.py
"""

import tkinter as tk
from tkinter import messagebox
import os, sys

sys.path.insert(0, os.path.dirname(__file__))

import database as db
import theme as t
from auth_views import AuthView
from shop_views import CatalogView, ProductDetailView, CartView, CheckoutView, OrdersView, WishlistView
from admin_views import AdminView
from seller_view import SellerView


class ShopVerseApp:

    def __init__(self):
        db.init_db()

        self.root = tk.Tk()
        self.root.title("ShopVerse 🛒")
        self.root.geometry("1250x750")
        self.root.minsize(950, 600)
        self.root.configure(bg=t.COLORS["bg"])

        t.apply_theme()

        self.user = None
        self._pages = {}
        self._current_page = None

        self._show_auth()
        self.root.mainloop()

    def _show_auth(self):
        for w in self.root.winfo_children():
            w.destroy()
        self._pages = {}
        AuthView(self.root, self._on_login)

    def _on_login(self, user: dict):
        self.user = user
        self._build_shell()
        
        user_role = str(user.get("role", "")).strip().lower()
        if user_role == "seller":
            self.show_page("seller")
        else:
            self.show_page("catalog")

    def _build_shell(self):
        for w in self.root.winfo_children():
            w.destroy()

        navbar = tk.Frame(self.root, bg=t.COLORS["surface"], highlightbackground=t.COLORS["border"], highlightthickness=1)
        navbar.pack(fill="x", side="top")

        tk.Label(navbar, text="🛒 ShopVerse Marketplace", font=("Segoe UI", 16, "bold"), bg=t.COLORS["surface"], fg=t.COLORS["accent"], padx=20, pady=12).pack(side="left")

        # ── Core Navigation Configuration ──
        nav_links = []
        user_role = str(self.user.get("role", "")).strip().lower()
        
        # FIXED: Enforces strict role parsing parameters to prevent vanished button errors
        if user_role == "seller":
            nav_links.append(("🏪 Merchant Panel", "seller"))
            
        nav_links.extend([
            ("🛍️ Browse Marketplace", "catalog"),
            ("❤️ My Wishlist", "wishlist"),
            ("📦 Order History", "orders")
        ])
            
        if user_role == "admin":
            nav_links.append(("⚙️ Global Admin", "admin"))

        self._nav_btns = {}
        for label, page in nav_links:
            btn = tk.Button(
                navbar, text=label, font=t.FONTS["body"], bg=t.COLORS["surface"], fg=t.COLORS["text2"],
                activebackground=t.COLORS["surface2"], activeforeground=t.COLORS["accent"],
                relief="flat", bd=0, padx=14, pady=14, cursor="hand2",
                command=lambda p=page: self.show_page(p),
            )
            btn.pack(side="left")
            self._nav_btns[page] = btn

        right = tk.Frame(navbar, bg=t.COLORS["surface"])
        right.pack(side="right", padx=16)

        self._cart_btn_frame = tk.Frame(right, bg=t.COLORS["surface"])
        self._cart_btn_frame.pack(side="left", padx=8)
        self._cart_main_btn = tk.Button(
            self._cart_btn_frame, text="🛒", font=("Segoe UI Emoji", 16),
            bg=t.COLORS["surface"], fg=t.COLORS["text"], relief="flat", bd=0,
            cursor="hand2", command=lambda: self.show_page("cart"),
        )
        self._cart_main_btn.pack(side="left")
        self._cart_badge = tk.Label(self._cart_btn_frame, text="", font=t.FONTS["caption"], fg=t.COLORS["white"], bg=t.COLORS["accent2"], padx=5, pady=1)
        self._cart_badge.pack(side="left")
        self.update_cart_badge()
        t.separator(right, orient="vertical").pack(side="left", fill="y", padx=8)

        role_label = f" ({self.user['role'].capitalize()})" if user_role != 'customer' else ""
        tk.Label(right, text=f"👤 {self.user['full_name'].split()[0]}{role_label}", font=t.FONTS["body"], bg=t.COLORS["surface"], fg=t.COLORS["text2"]).pack(side="left", padx=6)

        tk.Button(right, text="Sign Out", font=t.FONTS["btn_sm"], bg=t.COLORS["danger"], fg=t.COLORS["white"], relief="flat", bd=0, padx=12, pady=6, cursor="hand2", command=self._logout).pack(side="left", pady=8)

        self._content = tk.Frame(self.root, bg=t.COLORS["bg"])
        self._content.pack(fill="both", expand=True)

    def show_page(self, name: str):
        user_role = str(self.user.get("role", "")).strip().lower()

        # Fix the highlight loop logic cleanly
        for pg, btn in self._nav_btns.items():
            is_active = (pg == name)
            btn.config(
                bg=t.COLORS["surface2"] if is_active else t.COLORS["surface"],
                fg=t.COLORS["accent"] if is_active else t.COLORS["text2"]
            )

        for w in self._content.winfo_children():
            w.destroy()

        self._current_page = name

        # Explicit routing for every page regardless of general role restriction 
        if name == "catalog":
            CatalogView(self._content, self).pack(fill="both", expand=True)
        elif name == "seller" and user_role == "seller":
            SellerView(self._content, self).pack(fill="both", expand=True)
        elif name == "cart":
            CartView(self._content, self).pack(fill="both", expand=True)
        elif name == "wishlist":
            WishlistView(self._content, self).pack(fill="both", expand=True)
        elif name == "orders":
            OrdersView(self._content, self).pack(fill="both", expand=True)
        elif name == "admin" and user_role == "admin":
            AdminView(self._content, self).pack(fill="both", expand=True)
        else:
            # Safe catch-all fallback if someone forces an unauthorized layout route
            CatalogView(self._content, self).pack(fill="both", expand=True)

    def open_product(self, product_id: int):
        for w in self._content.winfo_children():
            w.destroy()
        ProductDetailView(self._content, self, product_id, on_back=lambda: self.show_page("catalog")).pack(fill="both", expand=True)

    def show_checkout(self):
        for w in self._content.winfo_children():
            w.destroy()
        CheckoutView(self._content, self, on_success=self._on_order_placed).pack(fill="both", expand=True)

    def _on_order_placed(self, order_id: int):
        self.update_cart_badge()
        for w in self._content.winfo_children():
            w.destroy()

        frame = tk.Frame(self._content, bg=t.COLORS["bg"])
        frame.pack(fill="both", expand=True)
        box = tk.Frame(frame, bg=t.COLORS["bg"])
        box.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(box, text="🎉", font=("Segoe UI Emoji", 72), bg=t.COLORS["bg"]).pack()
        t.label(box, "Order Placed!", "h1", t.COLORS["success"]).pack(pady=(10, 6))
        t.label(box, f"Order #{order_id} has been processed.", "h3", t.COLORS["text2"]).pack()
        t.label(box, "Thank you for shopping with ShopVerse!", "body", t.COLORS["text2"]).pack(pady=(4, 24))

        btn_row = tk.Frame(box, bg=t.COLORS["bg"])
        btn_row.pack()
        t.StyledButton(btn_row, "📦 View My Orders", lambda: self.show_page("orders"), "primary").pack(side="left", padx=8)
        t.StyledButton(btn_row, "🏪 Continue Shopping", lambda: self.show_page("catalog"), "ghost").pack(side="left", padx=8)

    def update_cart_badge(self):
        count = db.get_cart_count(self.user["id"])
        self._cart_badge.config(text=str(count) if count else "")

    def _logout(self):
        if messagebox.askyesno("Sign Out", "Are you sure you want to sign out?"):
            self.user = None
            self._show_auth()


if __name__ == "__main__":
    ShopVerseApp()