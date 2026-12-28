import sys

# Build test: open the packaged app and read every sample file with it
if "--selftest" in sys.argv:
    try:
        import tempfile
        from pathlib import Path
        import database, exporter, processor
        database.BASE = Path(tempfile.mkdtemp())
        database.DB, database.BACKUPS = database.BASE / "test.db", database.BASE / "backups"
        database.connect.__defaults__ = (database.DB,)
        database.init()
        from ui.app import App
        app = App()
        app.update()
        app.destroy()
        files = sorted(Path(sys.argv[sys.argv.index("--selftest") + 1]).iterdir())
        assert files
        for f in files:
            df = processor.read_file(str(f))
            data = processor.prepare(df, processor.autodetect(df.columns))
            assert list(data["cn"]) == ["001234567890123", "PX-1002"], (f.name, list(data["cn"]))
            assert list(data["cod"]) == [1500.0, 2250.0], (f.name, list(data["cod"]))
    except BaseException:
        import traceback
        with open("selftest_error.txt", "w", encoding="utf-8") as out:
            traceback.print_exc(file=out)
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
