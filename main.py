import sys

# Build test: make sure every library loads inside the packaged app
if "--selftest" in sys.argv:
    try:
        import database, exporter, processor, ui.app
    except BaseException:
        sys.exit(1)
    sys.exit(0)

from tkinter import Tk, messagebox
import database as db
from ui.app import App

def startup():
    db.BACKUPS.mkdir(parents=True, exist_ok=True)
    if db.DB.exists() and not db.healthy(db.DB):
        root = Tk()
        root.withdraw()
        good = db.latest_healthy()
        if good and messagebox.askyesno("Database kharab hai",
                                        f"Latest sahi backup se recover karein?\n{good.name}"):
            db.restore(good)
        elif not good and messagebox.askyesno("Database kharab hai",
                                              "Koi backup nahi mila. Nayi database banayein?"):
            db.DB.rename(db.BASE / f"corrupt_{db.stamp()}.bak")
        else:
            sys.exit(1)
        root.destroy()
    existed = db.DB.exists()
    db.init()
    if existed:
        db.backup()

if __name__ == "__main__":
    try:
        startup()
    except Exception as e:
        Tk().withdraw()
        messagebox.showerror("App start nahi hui", str(e))
        sys.exit(1)
    App().mainloop()
