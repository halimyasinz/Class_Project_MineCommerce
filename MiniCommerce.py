import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

# -------------------------
# Helpers / Formatting
# -------------------------
def tl(amount):
    """Türk Lirası biçimi: ₺12.345,67"""
    s = f"{amount:,.2f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"₺{s}"

# Basit ürün datası (kategori ikonları ile)
PRODUCTS = [
    {"id": 1, "name": "Laptop",      "category": "Electronics", "icon": "💻", "price": 15000},
    {"id": 2, "name": "Mouse",       "category": "Electronics", "icon": "🖱️", "price": 300},
    {"id": 3, "name": "T-shirt",     "category": "Clothing",    "icon": "👕", "price": 200},
    {"id": 4, "name": "Jeans",       "category": "Clothing",    "icon": "👖", "price": 400},
    {"id": 5, "name": "Coffee Mug",  "category": "Home",        "icon": "☕", "price": 120},
    {"id": 6, "name": "Book",        "category": "Books",       "icon": "📚", "price": 80},
]

# -------------------------
# Theme
# -------------------------
THEMES = {
    "light": {
        "bg": "#f7f7f7", "fg": "#222",
        "card_bg": "#ffffff", "card_border": "#e0e0e0",
        "accent": "#4C7CF3", "accent_hover": "#3a67d6",
        "success": "#43A047", "success_hover": "#388E3C",
        "danger": "#E53935", "danger_hover": "#C62828",
        "warn": "#FB8C00", "warn_hover": "#EF6C00",
        "muted": "#9E9E9E", "muted_hover": "#8D8D8D",
        "highlight": "#FFD54F", "table_bg": "#ffffff", "table_alt": "#f4f4f4"
    },
    "dark": {
        "bg": "#121212", "fg": "#EAEAEA",
        "card_bg": "#1E1E1E", "card_border": "#2a2a2a",
        "accent": "#5C9BFF", "accent_hover": "#4A86E0",
        "success": "#6DCB75", "success_hover": "#58B861",
        "danger": "#FF6B6B", "danger_hover": "#E35656",
        "warn": "#FFB74D", "warn_hover": "#FF9F1C",
        "muted": "#BDBDBD", "muted_hover": "#A0A0A0",
        "highlight": "#665C00", "table_bg": "#1E1E1E", "table_alt": "#242424"
    }
}

# -------------------------
# Data Model
# -------------------------
class CartItem:
    def __init__(self, product, quantity=1):
        self.product = product
        self.quantity = quantity
    @property
    def total(self):
        return self.product["price"] * self.quantity

# -------------------------
# Main App
# -------------------------
class ShopApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🛒 Cheap Shop – CRAP Aligned GUI (Tkinter)")
        self.root.geometry("1080x640")
        self.root.minsize(980, 560)

        # State
        self.theme_key = "light"
        self.theme = THEMES[self.theme_key]
        self.cart = []

        # Build UI
        self._build_layout()
        self._apply_theme()
        self._load_products()
        self._update_cart_view()
        self._update_checkout_state()

    # ---------------------
    # UI Construction
    # ---------------------
    def _build_layout(self):
        self.root.configure(bg=self.theme["bg"])
        # Top bar
        topbar = tk.Frame(self.root, bd=0, highlightthickness=0)
        topbar.pack(side=tk.TOP, fill=tk.X, padx=12, pady=(10, 0))
        self.topbar = topbar

        # Left: Filters
        filters = tk.Frame(topbar, bd=0, highlightthickness=0)
        filters.pack(side=tk.LEFT, padx=0, pady=0)

        self.category_var = tk.StringVar()
        categories = ["All"] + sorted({p["category"] for p in PRODUCTS})
        self.category_cb = ttk.Combobox(filters, textvariable=self.category_var, values=categories, state="readonly", width=16)
        self.category_cb.current(0)
        self.category_cb.bind("<<ComboboxSelected>>", lambda e: self._load_products())

        self.search_var = tk.StringVar()
        # ttk.Entry kullanıyoruz; renkler ttk.Style ile verilecek
        self.search_entry = ttk.Entry(filters, textvariable=self.search_var, width=24)

        self.search_btn = self._button(filters, "🔍 Search", self._load_products, role="accent")

        tk.Label(filters, text="Category:", anchor="w").grid(row=0, column=0, padx=(0, 6))
        self.category_cb.grid(row=0, column=1, padx=(0, 12))
        tk.Label(filters, text="Search:", anchor="w").grid(row=0, column=2, padx=(0, 6))
        self.search_entry.grid(row=0, column=3, padx=(0, 12))
        self.search_btn.grid(row=0, column=4)

        # Right: Actions
        actions = tk.Frame(topbar, bd=0, highlightthickness=0)
        actions.pack(side=tk.RIGHT)

        self.theme_btn = self._button(actions, "🌗 Dark Mode", self._toggle_theme, role="muted")
        self.theme_btn.grid(row=0, column=0, padx=6)

        self.coupon_btn = self._button(actions, "🏷 Apply Coupon", self._apply_coupon, role="warn")
        self.clear_btn  = self._button(actions, "🧹 Clear Cart", self._clear_cart, role="danger")
        self.checkout_btn = self._button(actions, "💳 Checkout", self._checkout, role="success")

        self.coupon_btn.grid(row=0, column=1, padx=6)
        self.clear_btn.grid(row=0, column=2, padx=6)
        self.checkout_btn.grid(row=0, column=3, padx=(6, 0))

        # Content split
        content = tk.Frame(self.root, bd=0, highlightthickness=0)
        content.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=12, pady=12)
        self.content = content

        # Left card (Products)
        self.products_card = self._card(content)
        self.products_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        header_left = tk.Frame(self.products_card, bd=0, highlightthickness=0)
        header_left.pack(side=tk.TOP, fill=tk.X, padx=12, pady=(10, 0))
        tk.Label(header_left, text="📦 Products", font=("Arial", 13, "bold")).pack(side=tk.LEFT)

        # Products table (ttk)
        self.product_table = ttk.Treeview(self.products_card, columns=("icon", "name", "category", "price"), show="headings")
        self.product_table.heading("icon", text="")
        self.product_table.heading("name", text="Name")
        self.product_table.heading("category", text="Category")
        self.product_table.heading("price", text="Price")
        self.product_table.column("icon", width=30, anchor="center")
        self.product_table.column("name", width=240)
        self.product_table.column("category", width=120, anchor="center")
        self.product_table.column("price", width=120, anchor="e")
        self.product_table.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        self.product_table.bind("<Double-1>", self._add_to_cart_event)

        # Right card (Cart)
        self.cart_card = self._card(content)
        self.cart_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=False, padx=(8, 0))
        self.cart_card.configure(width=420)

        header_right = tk.Frame(self.cart_card, bd=0, highlightthickness=0)
        header_right.pack(side=tk.TOP, fill=tk.X, padx=12, pady=(10, 0))
        tk.Label(header_right, text="🛍 Cart", font=("Arial", 13, "bold")).pack(side=tk.LEFT)

        self.cart_table = ttk.Treeview(self.cart_card, columns=("name", "qty", "price", "total"), show="headings", height=12)
        for col, title, w, anchor in [
            ("name", "Name", 170, "w"),
            ("qty", "Qty", 50, "center"),
            ("price", "Price", 90, "e"),
            ("total", "Total", 100, "e"),
        ]:
            self.cart_table.heading(col, text=title)
            self.cart_table.column(col, width=w, anchor=anchor)
        self.cart_table.pack(fill=tk.BOTH, expand=True, padx=12, pady=(12, 8))

        cart_ctrl = tk.Frame(self.cart_card, bd=0, highlightthickness=0)
        cart_ctrl.pack(fill=tk.X, padx=12, pady=(0, 8))
        self.inc_btn = self._button(cart_ctrl, "➕ Increase", self._increase_qty, role="accent")
        self.dec_btn = self._button(cart_ctrl, "➖ Decrease", self._decrease_qty, role="danger")
        self.rem_btn = self._button(cart_ctrl, "❌ Remove", self._remove_from_cart, role="muted")

        self.inc_btn.pack(side=tk.LEFT, padx=(0, 6))
        self.dec_btn.pack(side=tk.LEFT, padx=6)
        self.rem_btn.pack(side=tk.LEFT, padx=6)

        total_bar = tk.Frame(self.cart_card, bd=0, highlightthickness=0)
        total_bar.pack(fill=tk.X, padx=12, pady=(0, 12))
        self.total_var = tk.StringVar(value="Total: ₺0,00")
        self.total_label = tk.Label(total_bar, textvariable=self.total_var, font=("Arial", 14, "bold"), padx=10, pady=6)
        self.total_label.pack(side=tk.LEFT)

    # ---------------------
    # Theming / Styling
    # ---------------------
    def _apply_theme(self):
        t = self.theme
        self.root.configure(bg=t["bg"])

        # Containers
        for frm in [self.topbar, self.content]:
            frm.configure(bg=t["bg"])
        self._style_card(self.products_card)
        self._style_card(self.cart_card)

        # Topbar text labels only (tk.Label). ttk widget'lar style ile boyanır.
        for child in self.topbar.winfo_children():
            if isinstance(child, tk.Frame):
                child.configure(bg=t["bg"])
                for w in child.winfo_children():
                    if isinstance(w, tk.Label):
                        w.configure(bg=t["bg"], fg=t["fg"])
                    # tk.Button renkleri _button ile veriliyor (hover da dahil)

        # Headings inside cards
        for frame in (self.products_card, self.cart_card):
            for w in frame.winfo_children():
                if isinstance(w, tk.Frame):
                    w.configure(bg=self.theme["card_bg"])
                    for c in w.winfo_children():
                        if isinstance(c, tk.Label):
                            c.configure(bg=self.theme["card_bg"], fg=t["fg"])

        # Total label bar
        self.total_label.configure(
            bg=t["highlight"] if self.theme_key == "light" else t["card_bg"],
            fg=t["fg"]
        )

        # ttk Styles
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            style.theme_use("default")

        # Treeview
        style.configure("Treeview",
                        background=t["table_bg"],
                        fieldbackground=t["table_bg"],
                        foreground=t["fg"],
                        rowheight=26)
        style.map("Treeview",
                  background=[("selected", t["accent"])],
                  foreground=[("selected", "#FFFFFF")])
        style.configure("Treeview.Heading",
                        background=t["card_bg"],
                        foreground=t["fg"],
                        relief="flat",
                        font=("Arial", 10, "bold"))
        style.map("Treeview.Heading",
                  background=[("active", t["card_bg"])])

        # Alt satır rengi
        self.product_table.tag_configure("alt", background=t["table_alt"])
        self.cart_table.tag_configure("alt", background=t["table_alt"])

        # ttk.Entry / ttk.Combobox alan rengi
        entry_bg = "#FFFFFF" if self.theme_key == "light" else "#2a2a2a"
        style.configure("Custom.TEntry", fieldbackground=entry_bg, foreground=t["fg"])
        style.configure("Custom.TCombobox", fieldbackground=entry_bg, foreground=t["fg"])

        # Bu instance'lara uygula
        try:
            self.search_entry.configure(style="Custom.TEntry")
        except Exception:
            pass
        try:
            self.category_cb.configure(style="Custom.TCombobox")
        except Exception:
            pass

        # Theme toggle buton metni
        self.theme_btn.configure(text="🌞 Light Mode" if self.theme_key == "dark" else "🌗 Dark Mode")

    def _card(self, parent):
        frame = tk.Frame(parent, bd=1, highlightthickness=1)
        return frame

    def _style_card(self, frame):
        t = self.theme
        frame.configure(bg=t["card_bg"], highlightbackground=t["card_border"], highlightcolor=t["card_border"])

    def _button(self, parent, text, command, role="accent"):
        """Factory: themed button with hover effect."""
        t = self.theme
        colors = {
            "accent": (t["accent"], t["accent_hover"]),
            "success": (t["success"], t["success_hover"]),
            "danger": (t["danger"], t["danger_hover"]),
            "warn": (t["warn"], t["warn_hover"]),
            "muted": (t["muted"], t["muted_hover"]),
        }
        normal, hover = colors.get(role, (t["accent"], t["accent_hover"]))
        btn = tk.Button(parent, text=text, command=command, bd=0, relief="flat",
                        bg=normal, fg="#fff", activebackground=hover, activeforeground="#fff",
                        padx=12, pady=6, cursor="hand2")
        def on_enter(e): btn.configure(bg=hover)
        def on_leave(e): btn.configure(bg=normal)
        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        return btn

    def _toggle_theme(self):
        self.theme_key = "dark" if self.theme_key == "light" else "light"
        self.theme = THEMES[self.theme_key]
        self._apply_theme()

    # ---------------------
    # Products
    # ---------------------
    def _load_products(self):
        # Clear
        for iid in self.product_table.get_children():
            self.product_table.delete(iid)
        category = getattr(self, "category_var", tk.StringVar(value="All")).get()
        search = getattr(self, "search_var", tk.StringVar(value="")).get().lower()

        # Insert rows
        alt = False
        for p in PRODUCTS:
            if category != "All" and p["category"] != category:
                continue
            if search and search not in p["name"].lower():
                continue
            vals = (p["icon"], p["name"], p["category"], tl(p["price"]))
            tag = ("alt",) if alt else ()
            self.product_table.insert("", tk.END, values=vals, tags=tag)
            alt = not alt

    def _add_to_cart_event(self, _):
        selected = self.product_table.focus()
        if not selected:
            return
        values = self.product_table.item(selected, "values")
        name = values[1]
        product = next((p for p in PRODUCTS if p["name"] == name), None)
        if product:
            self._add_to_cart(product)

    def _add_to_cart(self, product):
        for item in self.cart:
            if item.product["id"] == product["id"]:
                item.quantity += 1
                self._update_cart_view()
                return
        self.cart.append(CartItem(product))
        self._update_cart_view()

    # ---------------------
    # Cart
    # ---------------------
    def _update_cart_view(self):
        for iid in self.cart_table.get_children():
            self.cart_table.delete(iid)
        total = 0
        alt = False
        for item in self.cart:
            self.cart_table.insert("", tk.END, values=(
                item.product["name"],
                item.quantity,
                tl(item.product["price"]),
                tl(item.total)
            ), tags=("alt",) if alt else ())
            total += item.total
            alt = not alt
        self.total_var.set(f"Total: {tl(total)}")
        self._update_checkout_state()

    def _get_selected_cart_item(self):
        iid = self.cart_table.focus()
        if not iid:
            return None
        name = self.cart_table.item(iid, "values")[0]
        for item in self.cart:
            if item.product["name"] == name:
                return item
        return None

    def _increase_qty(self):
        item = self._get_selected_cart_item()
        if not item: return
        item.quantity += 1
        self._update_cart_view()

    def _decrease_qty(self):
        item = self._get_selected_cart_item()
        if not item: return
        if item.quantity > 1:
            item.quantity -= 1
        else:
            self.cart.remove(item)
        self._update_cart_view()

    def _remove_from_cart(self):
        item = self._get_selected_cart_item()
        if not item: return
        self.cart.remove(item)
        self._update_cart_view()

    def _clear_cart(self):
        if not self.cart: return
        if messagebox.askyesno("Clear Cart", "Remove all items from the cart?"):
            self.cart.clear()
            self._update_cart_view()

    def _apply_coupon(self):
        if not self.cart:
            messagebox.showwarning("No Items", "Add some items before applying a coupon.")
            return
        code = simpledialog.askstring("Coupon", "Enter coupon code (e.g., DISCOUNT10):")
        if not code:
            return
        total = sum(item.total for item in self.cart)
        if code.strip().upper() == "DISCOUNT10":
            discount = round(total * 0.10, 2)
            messagebox.showinfo("Coupon Applied", f"You saved {tl(discount)}!")
        else:
            messagebox.showwarning("Invalid Coupon", "This coupon code is not valid.")

    def _checkout(self):
        if not self.cart:
            return
        total = sum(item.total for item in self.cart)
        if messagebox.askyesno("Checkout", f"Confirm purchase?\n\n{self._summary_text()}"):
            messagebox.showinfo("Order Complete", f"Thank you for shopping!\n\nCharged: {tl(total)}")
            self.cart.clear()
            self._update_cart_view()

    def _summary_text(self):
        lines = []
        for item in self.cart:
            lines.append(f"- {item.product['name']} x{item.quantity} = {tl(item.total)}")
        lines.append(f"\nTotal = {tl(sum(i.total for i in self.cart))}")
        return "\n".join(lines)

    def _update_checkout_state(self):
        state = tk.NORMAL if self.cart else tk.DISABLED
        self.checkout_btn.configure(state=state)

# -------------------------
# Run
# -------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = ShopApp(root)
    root.mainloop()
