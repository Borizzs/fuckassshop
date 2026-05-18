"""
seller_views.py - Seller dashboard tracking performance metrics and listings
"""

import tkinter as tk
from tkinter import messagebox, ttk
import database as db
import theme as t


class SellerView(tk.Frame):

    def __init__(self, parent, app):
        super().__init__(parent, bg=t.COLORS["bg"])
        self.app = app
        self._build()

    def _build(self):
        sidebar = tk.Frame(self, bg=t.COLORS["surface"], width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="🏪 Merchant Hub", font=t.FONTS["h3"], bg=t.COLORS["surface"], fg=t.COLORS["accent2"], pady=20).pack(fill="x")
        t.separator(sidebar).pack(fill="x")

        self._tab_btns = {}
        tabs = [
            ("dashboard", "📊 Analytics Overview"),
            ("products",  "📦 My Listings"),
        ]
        for key, label in tabs:
            btn = tk.Button(
                sidebar, text=label, font=t.FONTS["body"], bg=t.COLORS["surface"], fg=t.COLORS["text2"],
                activebackground=t.COLORS["surface2"], activeforeground=t.COLORS["text"],
                relief="flat", bd=0, padx=16, pady=12, anchor="w", cursor="hand2",
                command=lambda k=key: self._switch_tab(k),
            )
            btn.pack(fill="x")
            self._tab_btns[key] = btn

        self._main = tk.Frame(self, bg=t.COLORS["bg"])
        self._main.pack(side="right", fill="both", expand=True)
        self._switch_tab("dashboard")

    def _switch_tab(self, key):
        for k, b in self._tab_btns.items():
            b.config(bg=t.COLORS["accent2"] if k == key else t.COLORS["surface"],
                     fg=t.COLORS["white"] if k == key else t.COLORS["text2"])
        for w in self._main.winfo_children():
            w.destroy()
        if key == "dashboard":
            self._build_dashboard()
        elif key == "products":
            self._build_products()

    def _build_dashboard(self):
        outer, inner, _ = t.scrollable_frame(self._main)
        outer.pack(fill="both", expand=True)
        content = tk.Frame(inner, bg=t.COLORS["bg"], padx=24, pady=20)
        content.pack(fill="both", expand=True)

        t.label(content, "My Store Analytics", "h2").pack(anchor="w", pady=(0, 20))

        stats = db.seller_get_stats(self.app.user["id"])
        stat_items = [
            ("💰 Gross Revenue",   f"${stats['revenue']:,.2f}", t.COLORS["success"]),
            ("💳 Wallet Balance",   f"${stats['wallet_balance']:,.2f}", t.COLORS["accent"]),
            ("📦 Total Units Sold", str(stats["units_sold"]),    t.COLORS["accent2"]),
            ("🛍️ Active Items",    str(stats["products_listed"]), t.COLORS["warning"]),
        ]

        cards_row = tk.Frame(content, bg=t.COLORS["bg"])
        cards_row.pack(fill="x", pady=(0, 24))
        for title, value, color in stat_items:
            card = tk.Frame(cards_row, bg=t.COLORS["surface"], highlightbackground=color, highlightthickness=2, padx=20, pady=16)
            card.pack(side="left", expand=True, fill="x", padx=6)
            tk.Label(card, text=value, font=("Segoe UI", 24, "bold"), fg=color, bg=t.COLORS["surface"]).pack(anchor="w")
            t.label(card, title, "body", t.COLORS["text2"], bg=t.COLORS["surface"]).pack(anchor="w")

        t.label(content, "Recent Store Sales History", "h3").pack(anchor="w", pady=(0, 10))
        self._draw_sales_table(content, stats["raw_orders"])

    def _draw_sales_table(self, parent, orders):
        if not orders:
            t.label(parent, "No sales recorded yet.", "body", t.COLORS["text3"]).pack(pady=20)
            return

        hrow = tk.Frame(parent, bg=t.COLORS["surface2"], pady=8)
        hrow.pack(fill="x")
        headers = ["Order ID", "Item Name", "Qty Sold", "Price Payout", "Order Status"]
        widths   = [10,        25,          10,         12,             22]
        
        for h, w in zip(headers, widths):
            tk.Label(hrow, text=h, font=t.FONTS["h4"], fg=t.COLORS["text2"], bg=t.COLORS["surface2"], width=w, anchor="w").pack(side="left", padx=4)

        for o in orders:
            for item in o.get("items", []):
                if item.get("seller_id") == str(self.app.user["id"]):
                    row = tk.Frame(parent, bg=t.COLORS["surface"], highlightbackground=t.COLORS["border"], highlightthickness=1)
                    row.pack(fill="x", pady=3)
                    
                    data_points = [
                        f"#{o['id']}", item["name"], str(item["quantity"]), 
                        f"${(item['price'] * item['quantity']):.2f}", f"{o['created_at'][:10]} [{o['status'].upper()}]"
                    ]
                    for val, w in zip(data_points, widths):
                        tk.Label(row, text=val, font=t.FONTS["body"], fg=t.COLORS["text"], bg=t.COLORS["surface"], width=w, anchor="w").pack(side="left", padx=4, pady=8)

    def _build_products(self):
        header = tk.Frame(self._main, bg=t.COLORS["surface"], pady=12, padx=16)
        header.pack(fill="x")
        t.label(header, "📦 Listed Inventory Items", "h3", bg=t.COLORS["surface"]).pack(side="left")
        t.StyledButton(header, "+ List New Product", self._add_product_dialog, "accent2", font_key="btn_sm").pack(side="right")

        outer, inner, _ = t.scrollable_frame(self._main)
        outer.pack(fill="both", expand=True, padx=16, pady=12)

        products = db.seller_get_products(self.app.user["id"])
        if not products:
            t.label(inner, "You haven't posted any products for sale yet.", "h3", t.COLORS["text3"]).pack(pady=40)
            return

        hrow = tk.Frame(inner, bg=t.COLORS["surface2"], pady=8)
        hrow.pack(fill="x", pady=(0, 4))
        for text, w in [("", 4), ("Product Name", 30), ("Retail Price", 12), ("Stock Units", 12), ("Actions", 16)]:
            tk.Label(hrow, text=text, font=t.FONTS["h4"], fg=t.COLORS["text2"], bg=t.COLORS["surface2"], width=w, anchor="w").pack(side="left", padx=4)

        for prod in products:
            row = tk.Frame(inner, bg=t.COLORS["surface"], highlightbackground=t.COLORS["border"], highlightthickness=1)
            row.pack(fill="x", pady=3)

            img = t.product_image_widget(row, prod, (40, 40), t.COLORS["surface"])
            img.pack(side="left", padx=8, pady=8)

            info = tk.Frame(row, bg=t.COLORS["surface"])
            info.pack(side="left", fill="y", pady=8, expand=True)
            t.label(info, prod["name"], "h4", bg=t.COLORS["surface"]).pack(anchor="w")

            t.label(row, f"${prod['price']:.2f}", "body", t.COLORS["accent"], bg=t.COLORS["surface"]).pack(side="left", padx=16)

            sc = t.COLORS["success"] if prod["stock"] > 0 else t.COLORS["danger"]
            t.label(row, str(prod["stock"]), "body", sc, bg=t.COLORS["surface"]).pack(side="left", padx=16)

            btns = tk.Frame(row, bg=t.COLORS["surface"])
            btns.pack(side="right", padx=12, pady=8)
            t.StyledButton(btns, "Edit", lambda pid=prod["id"]: self._edit_product_dialog(pid), "ghost", font_key="btn_sm", padx=10, pady=4).pack(side="left", padx=2)
            t.StyledButton(btns, "Delete", lambda pid=prod["id"]: self._delete_product(pid), "danger", font_key="btn_sm", padx=10, pady=4).pack(side="left", padx=2)

    def _product_form_dialog(self, title, defaults=None):
        d = defaults or {}
        win = tk.Toplevel()
        win.title(title)
        win.configure(bg=t.COLORS["bg"])
        win.geometry("480x580")
        win.grab_set()

        t.label(win, title, "h3").pack(pady=(20, 10))
        form = tk.Frame(win, bg=t.COLORS["bg"], padx=30, pady=16)
        form.pack(fill="both", expand=True)

        vars_ = {}
        fields = [
            ("Name", "name"), ("Description", "description"),
            ("Price", "price"), ("Stock Quantity", "stock"), ("Emoji Icon Fallback", "image_emoji")
        ]
        for lbl, key in fields:
            t.label(form, lbl, "body_sm", t.COLORS["text2"]).pack(anchor="w")
            v = tk.StringVar(value=str(d.get(key, "")))
            e = tk.Entry(form, textvariable=v, font=t.FONTS["body"], bg=t.COLORS["surface2"], fg=t.COLORS["text"], width=40)
            e.pack(pady=(4, 12), ipady=4)
            vars_[key] = v

        t.label(form, "Category Select", "body_sm", t.COLORS["text2"]).pack(anchor="w")
        cats = db.get_categories()
        cat_names = [c["name"] for c in cats]
        cat_ids   = [c["id"]   for c in cats]
        cat_var = tk.StringVar()
        if d.get("category_id") in cat_ids:
            cat_var.set(cat_names[cat_ids.index(d.get("category_id"))])
        elif cat_names:
            cat_var.set(cat_names[0])
        
        cb = ttk.Combobox(form, textvariable=cat_var, values=cat_names, state="readonly", width=38)
        cb.pack(pady=(4, 16), ipady=4)

        result = {}

        def on_save():
            try:
                price = float(vars_["price"].get())
                stock = int(vars_["stock"].get())
            except ValueError:
                messagebox.showwarning("Input Error", "Price must be float, Stock must be integer numbers only.", parent=win)
                return
            result.update({
                "name": vars_["name"].get().strip(),
                "description": vars_["description"].get().strip(),
                "price": price,
                "stock": stock,
                "image_emoji": vars_["image_emoji"].get().strip() or "🛍️",
                "category_id": cat_ids[cat_names.index(cat_var.get())] if cat_var.get() in cat_names else None
            })
            win.destroy()

        btn_row = tk.Frame(win, bg=t.COLORS["bg"])
        btn_row.pack(pady=(0, 20))
        t.StyledButton(btn_row, "Publish Listing", on_save, "accent2").pack(side="left", padx=8)
        t.StyledButton(btn_row, "Cancel", win.destroy, "ghost").pack(side="left", padx=8)

        win.wait_window()
        return result if result else None

    def _add_product_dialog(self):
        data = self._product_form_dialog("Add Marketplace Listing")
        if data:
            db.admin_add_product(data["name"], data["description"], data["price"],
                                 data["stock"], data["category_id"], data["image_emoji"], self.app.user["id"])
            t.toast(self.app.root, "Item posted to store catalog!", "success")
            self._switch_tab("products")

    def _edit_product_dialog(self, product_id):
        prod = db.get_product(product_id)
        if not prod: return
        data = self._product_form_dialog("Modify Listing Configuration", prod)
        if data:
            db.admin_update_product(product_id, data["name"], data["description"],
                                    data["price"], data["stock"], data["category_id"], data["image_emoji"])
            t.toast(self.app.root, "Listing logs altered successfully!", "success")
            self._switch_tab("products")

    def _delete_product(self, product_id):
        if messagebox.askyesno("Confirm Action", "Permanently remove your storefront item? This cannot be reversed."):
            db.admin_delete_product(product_id)
            t.toast(self.app.root, "Item permanently trashed", "warning")
            self._switch_tab("products")