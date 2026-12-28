import threading, traceback
from datetime import datetime
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
import customtkinter as ctk
import database as db
import exporter
import processor
from ui.import_panel import ImportPanel

INK, MUTED = "#14213D", "#8C9BB5"
CARD = ("#FFFFFF", "#1C2638")
TABS = {"⏳ In Process": "Pending", "📥 All Bookings": None, "✅ Delivered": "Delivered",
        "↩️ Returned": "Returned", "⚠️ Conflicts": "Conflict"}
PAGE = 100

class App(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        super().__init__()
        self.title("Parcel Matching & Tracking Management System")
        self.fit_screen()
        self.configure(fg_color=("#EEF1F6", "#111827"))
        self.data = self.view = None
        self.page, self.busy = 0, False
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        side = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color=INK)
        side.grid(row=0, column=0, rowspan=2, sticky="ns")
        side.pack_propagate(False)
        ctk.CTkLabel(side, text="📦 ParcelTracker", text_color="white",
                     font=self.font(20, "bold")).pack(pady=(28, 30))
        self.nav = {}
        for name in ("Dashboard", "Import Files", "Backup & Recovery"):
            b = ctk.CTkButton(side, text=name, anchor="w", height=42, fg_color="transparent",
                              hover_color="#24375F", command=lambda n=name: self.show(n))
            b.pack(fill="x", padx=14, pady=3)
            self.nav[name] = b
        self.dark = ctk.CTkSwitch(side, text="Dark mode", text_color="white", command=self.theme)
        self.dark.pack(side="bottom", pady=24)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=0, column=1, sticky="nsew", padx=18, pady=14)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)
        self.pages = {"Dashboard": self.dashboard(body), "Import Files": ImportPanel(body, self),
                      "Backup & Recovery": self.backup_page(body)}
        for p in self.pages.values():
            p.grid(row=0, column=0, sticky="nsew")

        bar = ctk.CTkFrame(self, fg_color="transparent", height=28)
        bar.grid(row=1, column=1, sticky="ew", padx=18, pady=(0, 8))
        self.status = ctk.CTkLabel(bar, text="Ready", text_color=MUTED)
        self.status.pack(side="left")
        self.progress = ctk.CTkProgressBar(bar, mode="indeterminate", width=220)
        self.progress.set(0)
        self.progress.pack(side="right")
        self.style_table()
        self.show("Dashboard")
        self.after(100, self.refresh)

    def fit_screen(self):
        """Keep the whole window on screen on small or zoomed (125%, 150%) laptops."""
        scale = self._get_window_scaling()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1240, int(sw / scale) - 10), min(760, int(sh / scale) - 125)
        self.minsize(min(1000, w), min(560, h))
        self.geometry(f"{w}x{h}+{max(0, int((sw - w * scale) / 2))}+{max(0, int((sh - h * scale) / 2 - 50 * scale))}")

    def report_callback_exception(self, kind, error, trace):
        """The installed app has no console, so show errors instead of losing them."""
        text = "".join(traceback.format_exception(kind, error, trace))
        try:
            with open(db.BASE / "error_log.txt", "a", encoding="utf-8") as f:
                f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\n{text}\n")
        except OSError:
            pass
        messagebox.showerror("Masla hua", f"{error}\n\nTafseel is file mein hai:\n{db.BASE / 'error_log.txt'}")

    def font(self, size, weight="normal"):
        return ctk.CTkFont("Segoe UI", size, weight)

    def run_bg(self, message, work, done):
        if self.busy:
            messagebox.showinfo("Ruk jaiye", "Pehla kaam abhi chal raha hai.")
            return
        self.busy, box = True, {}
        self.status.configure(text=message)
        self.progress.start()

        def task():
            try:
                box["ok"] = work()
            except Exception as e:
                box["err"] = e

        thread = threading.Thread(target=task, daemon=True)
        thread.start()

        def poll():
            if thread.is_alive():
                self.after(80, poll)
                return
            self.busy = False
            self.progress.stop()
            self.progress.set(0)
            self.status.configure(text="Ready")
            if "err" in box:
                messagebox.showerror("Masla hua", str(box["err"]))
            else:
                done(box["ok"])
        poll()

    def show(self, name):
        self.pages[name].tkraise()
        for n, b in self.nav.items():
            b.configure(fg_color="#2F6FED" if n == name else "transparent")
        if name == "Backup & Recovery":
            self.list_backups()

    def dashboard(self, parent):
        page = ctk.CTkFrame(parent, fg_color=("#EEF1F6", "#111827"))
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(3, weight=1)
        cards = ctk.CTkFrame(page, fg_color="transparent")
        cards.grid(row=0, column=0, sticky="ew")
        self.cards = []
        for i, (title, color) in enumerate((("Total booked", "#2F6FED"), ("Delivered", "#15803D"),
                                            ("Returned", "#B91C1C"), ("In process", "#D97706"))):
            cards.grid_columnconfigure(i, weight=1, uniform="card")
            card = ctk.CTkFrame(cards, fg_color=CARD, corner_radius=12)
            card.grid(row=0, column=i, sticky="ew", padx=5)
            ctk.CTkFrame(card, height=5, fg_color=color).pack(fill="x", padx=14, pady=(10, 0))
            ctk.CTkLabel(card, text=title, text_color=MUTED).pack(anchor="w", padx=16)
            big = ctk.CTkLabel(card, text="0", font=self.font(30, "bold"))
            big.pack(anchor="w", padx=16)
            sub = ctk.CTkLabel(card, text="", text_color=color, font=self.font(13, "bold"))
            sub.pack(anchor="w", padx=16, pady=(0, 10))
            self.cards.append((big, sub))

        filters = ctk.CTkFrame(page, fg_color=CARD, corner_radius=12)
        filters.grid(row=1, column=0, sticky="ew", padx=5, pady=10)
        self.search = ctk.CTkEntry(filters, placeholder_text="Search CN ya customer name", width=150)
        self.city = ctk.CTkOptionMenu(filters, values=["All cities"], width=105, command=lambda _: self.apply())
        self.start = ctk.CTkEntry(filters, placeholder_text="From DD-MM-YYYY", width=126)
        self.end = ctk.CTkEntry(filters, placeholder_text="To DD-MM-YYYY", width=126)
        for w in (self.search, self.city, self.start, self.end):
            w.pack(side="left", padx=6, pady=10)
        self.timer = None
        def typed(_):
            if self.timer:
                self.after_cancel(self.timer)
            self.timer = self.after(350, self.apply)
        for w in (self.search, self.start, self.end):
            w.bind("<KeyRelease>", typed)
        for kind in ("pdf", "xlsx"):
            ctk.CTkButton(filters, text=f"Export {'PDF' if kind == 'pdf' else 'Excel'}", width=88,
                          command=lambda k=kind: self.export(k)).pack(side="right", padx=6)

        self.tabs = ctk.CTkSegmentedButton(page, values=list(TABS), height=36, command=lambda _: self.apply())
        self.tabs.set("⏳ In Process")
        self.tabs.grid(row=2, column=0, sticky="w", padx=5)

        box = ctk.CTkFrame(page, fg_color=CARD)
        box.grid(row=3, column=0, sticky="nsew", padx=5, pady=8)
        cols = exporter.HEAD
        self.table = ttk.Treeview(box, columns=cols, show="headings", style="P.Treeview")
        for c, w in zip(cols, (150, 165, 100, 95, 95, 80)):
            self.table.heading(c, text=c)
            self.table.column(c, width=w, anchor="e" if c == "COD Amount" else "w")
        scroll = ctk.CTkScrollbar(box, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True, padx=8, pady=8)

        nav = ctk.CTkFrame(page, fg_color="transparent")
        nav.grid(row=4, column=0, sticky="ew", padx=5)
        ctk.CTkButton(nav, text="Next", width=90, command=lambda: self.turn(1)).pack(side="right")
        ctk.CTkButton(nav, text="Previous", width=90, command=lambda: self.turn(-1)).pack(side="right", padx=8)
        self.pager = ctk.CTkLabel(nav, text="")
        self.pager.pack(side="left")
        return page

    def style_table(self):
        dark = ctk.get_appearance_mode() == "Dark"
        bg, fg, head = ("#1C2638", "#E5E9F0", "#26334B") if dark else ("#FFFFFF", INK, "#E3E8F1")
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("P.Treeview", background=bg, fieldbackground=bg, foreground=fg,
                    rowheight=30, borderwidth=0, font=("Segoe UI", 10))
        s.configure("P.Treeview.Heading", background=head, foreground=fg, relief="flat",
                    font=("Segoe UI", 10, "bold"), padding=8)
        s.map("P.Treeview", background=[("selected", "#2F6FED")], foreground=[("selected", "white")])

    def theme(self):
        ctk.set_appearance_mode("dark" if self.dark.get() else "light")
        self.style_table()

    def refresh(self, show=None):
        def done(df):
            self.data = df
            self.city.configure(values=["All cities", *sorted(c for c in df["city"].unique() if c)])
            self.city.set("All cities")
            total = len(df)
            part = {s: df[df["status"] == s] for s in ("Delivered", "Returned", "Pending")}
            rate = lambda s: len(part[s]) / total * 100 if total else 0
            values = [(total, f"Value: Rs. {df['cod'].sum():,.0f}"),
                      (len(part["Delivered"]), f"Delivery rate: {rate('Delivered'):.1f}%"),
                      (len(part["Returned"]), f"Return rate: {rate('Returned'):.1f}%"),
                      (len(part["Pending"]), f"Pending: Rs. {part['Pending']['cod'].sum():,.0f}")]
            for (big, sub), (n, text) in zip(self.cards, values):
                big.configure(text=f"{n:,}")
                sub.configure(text=text)
            self.apply()
            if show:
                self.show(show)
        self.run_bg("Data load ho raha hai...", db.load_all, done)

    def apply(self):
        if self.data is None:
            return
        df, status = self.data, TABS[self.tabs.get()]
        mask = df["status"] == status if status else df["status"].notna()
        text = self.search.get().strip()
        if text:
            mask &= (df["cn"].str.contains(text, case=False, regex=False)
                     | df["name"].str.contains(text, case=False, regex=False))
        if self.city.get() != "All cities":
            mask &= df["city"] == self.city.get()
        for entry, is_start in ((self.start, True), (self.end, False)):
            raw = entry.get().strip()
            if len(raw) < 8:
                continue
            day = processor.parse_dates(processor.pd.Series([raw]))[0]
            if processor.pd.notna(day):
                iso = day.strftime("%Y-%m-%d")
                mask &= (df["date"] != "") & (df["date"] >= iso if is_start else df["date"] <= iso)
        self.view, self.page = df[mask], 0
        self.draw()

    def draw(self):
        self.table.delete(*self.table.get_children())
        pages = max(1, -(-len(self.view) // PAGE))
        for r in self.view.iloc[self.page * PAGE:(self.page + 1) * PAGE].itertuples(index=False):
            self.table.insert("", "end", values=(r.cn, r.name, r.city, f"{r.cod:,.0f}", r.date, r.status))
        self.pager.configure(text=f"{len(self.view):,} parcels, page {self.page + 1} of {pages}"
                             if len(self.view) else "Koi record nahi. Import Files se data load karein.")

    def turn(self, step):
        if self.view is not None and 0 <= self.page + step <= (len(self.view) - 1) // PAGE:
            self.page += step
            self.draw()

    def export(self, kind):
        if self.view is None or self.view.empty:
            messagebox.showinfo("Export", "Export karne ke liye koi record nahi.")
            return
        folder = Path.home() / "Documents" / "ParcelMatcher Reports"
        folder.mkdir(parents=True, exist_ok=True)
        path = filedialog.asksaveasfilename(initialdir=folder, defaultextension=f".{kind}",
            initialfile=f"parcels_{datetime.now():%Y%m%d_%H%M}.{kind}", filetypes=[(kind.upper(), f"*.{kind}")])
        if not path:
            return
        df, title = self.view.copy(), f"Parcel report: {self.tabs.get().split(' ', 1)[1]}"
        work = (lambda: exporter.to_pdf(df, path, title)) if kind == "pdf" else (lambda: exporter.to_excel(df, path))
        self.run_bg("Export ho raha hai...", work, lambda _: messagebox.showinfo("Ho gaya", f"Saved:\n{path}"))

    def backup_page(self, parent):
        page = ctk.CTkFrame(parent, fg_color=("#EEF1F6", "#111827"))
        ctk.CTkLabel(page, text="Backup & Recovery", font=self.font(24, "bold")).pack(anchor="w", pady=(0, 10))
        row = ctk.CTkFrame(page, fg_color="transparent")
        row.pack(anchor="w")
        ctk.CTkButton(row, text="Export backup", command=self.export_backup).pack(side="left")
        ctk.CTkButton(row, text="Browse backup file", command=self.browse_backup).pack(side="left", padx=10)
        self.backups = ctk.CTkScrollableFrame(page, fg_color=CARD, label_text="Automatic local backups")
        self.backups.pack(fill="both", expand=True, pady=12)
        return page

    def list_backups(self):
        for w in self.backups.winfo_children():
            w.destroy()
        for p in db.list_backups()[:30]:
            info = p.stat()
            row = ctk.CTkFrame(self.backups, fg_color="transparent")
            row.pack(fill="x", pady=3)
            kind = "Safety copy" if p.name.startswith("safety") else "Auto backup"
            ctk.CTkLabel(row, text=f"{datetime.fromtimestamp(info.st_mtime):%d %b %Y, %I:%M:%S %p}"
                         f"     {info.st_size / 1024:,.0f} KB     {kind}").pack(side="left", padx=8)
            ctk.CTkButton(row, text="Restore", width=90, command=lambda x=p: self.restore(x)).pack(side="right")

    def export_backup(self):
        path = filedialog.asksaveasfilename(defaultextension=".zip",
            initialfile=f"ParcelBackup_{datetime.now():%Y%m%d}.zip",
            filetypes=[("Zip", "*.zip"), ("Database", "*.db")])
        if path:
            self.run_bg("Backup ban raha hai...", lambda: db.backup(path),
                        lambda _: messagebox.showinfo("Ho gaya", f"Backup saved:\n{path}"))

    def browse_backup(self):
        path = filedialog.askopenfilename(parent=self, title="Backup file chunein",
                                          filetypes=[("Backup", ("*.db", "*.zip")), ("All files", "*.*")])
        if path:
            self.restore(path)

    def restore(self, path):
        if messagebox.askyesno("Restore", "Mojooda data is backup se replace hoga. Jari rakhein?"):
            self.run_bg("Restore ho raha hai...", lambda: db.restore(path),
                        lambda _: (self.list_backups(), self.refresh(show="Dashboard")))
