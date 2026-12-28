from pathlib import Path
from tkinter import TclError, filedialog, messagebox
import customtkinter as ctk
import database as db
import processor

SLOTS = {"booking": ("Booking file", "#0F766E"), "delivered": ("Delivered file", "#15803D"),
         "return": ("Return file", "#B91C1C")}
NONE = "(none)"
FILE_TYPES = [("Excel / CSV files", ("*.xlsx", "*.xls", "*.xlsm", "*.xlsb", "*.csv")), ("All files", "*.*")]

class MappingDialog(ctk.CTkToplevel):
    def __init__(self, master, slot, df, on_ok):
        super().__init__(master)
        self.title(f"Columns match karein: {SLOTS[slot][0]}")
        top = master.winfo_toplevel()
        self.geometry(f"470x380+{top.winfo_rootx() + 260}+{top.winfo_rooty() + 90}")
        self.transient(top)
        fields = processor.FIELDS if slot == "booking" else {"cn": "CN Number"}
        saved, guess = db.get_mapping(slot), processor.autodetect(df.columns)
        menus = {}
        for row, (key, label) in enumerate(fields.items()):
            ctk.CTkLabel(self, text=label).grid(row=row, column=0, padx=20, pady=8, sticky="w")
            menu = ctk.CTkOptionMenu(self, values=[NONE, *df.columns], width=250)
            value = saved.get(key) if saved.get(key) in df.columns else guess.get(key, NONE)
            menu.set(value)
            menu.grid(row=row, column=1, padx=10, pady=8)
            menus[key] = menu

        def ok():
            mapping = {k: m.get() for k, m in menus.items() if m.get() != NONE}
            if "cn" not in mapping:
                messagebox.showerror("CN zaroori hai", "CN Number wala column select karein.", parent=self)
                return
            db.save_mapping(slot, mapping)
            self.destroy()
            on_ok(mapping)

        ctk.CTkButton(self, text="Save columns", command=ok).grid(row=len(fields), column=1, pady=18, sticky="e")
        # customtkinter hides and re-shows new windows on Windows, so come to the front after that
        self.after(300, self.bring_front)

    def bring_front(self):
        if not self.winfo_exists():
            return
        self.deiconify()
        self.lift()
        self.focus_force()
        try:
            self.grab_set()
        except TclError:
            self.after(200, self.bring_front)

class ImportPanel(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app, self.staged, self.labels = app, {}, {}
        self.grid_columnconfigure((0, 1, 2), weight=1, uniform="slot")
        for i, (slot, (title, color)) in enumerate(SLOTS.items()):
            card = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color=color)
            card.grid(row=0, column=i, padx=8, pady=8, sticky="nsew")
            ctk.CTkLabel(card, text=title, font=app.font(18, "bold")).pack(pady=(30, 6))
            label = ctk.CTkLabel(card, text="Excel ya CSV file chunein", wraplength=220)
            label.pack(pady=6, padx=10)
            ctk.CTkButton(card, text="Browse file", fg_color=color,
                          command=lambda s=slot: self.browse(s)).pack(pady=(8, 30))
            self.labels[slot] = label
        ctk.CTkButton(self, text="Process files", height=46, font=app.font(15, "bold"),
                      command=self.process).grid(row=1, column=0, columnspan=3, pady=20, padx=8, sticky="ew")

    def browse(self, slot):
        path = filedialog.askopenfilename(parent=self.winfo_toplevel(), title=f"{SLOTS[slot][0]} chunein",
                                          filetypes=FILE_TYPES)
        if not path:
            return
        def loaded(df):
            def mapped(mapping):
                data = processor.prepare(df, mapping)
                if data.empty:
                    messagebox.showerror("Khali file", "Is column mein koi CN nahi mila.")
                    return
                self.staged[slot] = data
                self.labels[slot].configure(text=f"{Path(path).name}\n{len(data):,} rows ready")
            MappingDialog(self, slot, df, mapped)
        self.app.run_bg("File parh rahe hain...", lambda: processor.read_file(path), loaded)

    def process(self):
        if not self.staged:
            messagebox.showinfo("Files", "Pehle kam az kam ek file chunein.")
            return
        frames = dict(self.staged)
        if "booking" in frames:
            count = int(frames["booking"]["cn"].duplicated().sum())
            if count:
                first = messagebox.askyesnocancel("Duplicate CNs",
                    f"{count:,} duplicate rows mile.\n\nYes = pehli entry rakhein\nNo = aakhri entry rakhein")
                if first is None:
                    return
                frames["booking"] = frames["booking"].drop_duplicates("cn", keep="first" if first else "last")

        def work():
            db.backup()
            db.save_batch(frames)

        def done(_):
            self.staged.clear()
            for label in self.labels.values():
                label.configure(text="Excel ya CSV file chunein")
            self.app.refresh(show="Dashboard")

        self.app.run_bg("Matching ho rahi hai...", work, done)
