"""Uses the installed app like a client would: Browse, pick an old .xls, save columns, process."""
import ctypes, os, sqlite3, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path
from PIL import ImageGrab
from pywinauto import Desktop, mouse
from pywinauto.keyboard import send_keys

APP = Path(os.environ["LOCALAPPDATA"]) / "Programs" / "ParcelTracker" / "ParcelTracker.exe"
DB = Path(os.environ["LOCALAPPDATA"]) / "ParcelMatcher" / "parcel_tracker.db"
SAMPLES = Path("tests/samples").resolve()
OUT = Path("shots"); OUT.mkdir(exist_ok=True)

def shot(name):
    ImageGrab.grab().save(OUT / f"{name}.png")

def window(title, wait=40):
    end = time.time() + wait
    while time.time() < end:
        for w in Desktop(backend="win32").windows(title_re=title, visible_only=True):
            return w
        time.sleep(0.3)
    shot("missing_window")
    sys.exit(f"Window not found: {title}")

def click(win, x, y):
    point = wintypes.POINT(x, y)
    ctypes.windll.user32.ClientToScreen(win.handle, ctypes.byref(point))
    mouse.click(coords=(point.x, point.y))
    time.sleep(1)

def choose(main, x, title, folder, name, save_y):
    click(main, x, 148)
    time.sleep(2)
    print("windows:", [w.window_text() for w in Desktop(backend="win32").windows(visible_only=True) if w.window_text()], flush=True)
    dialog = window(title)
    send_keys(str(folder) + "{ENTER}", with_spaces=True)
    time.sleep(3)
    shot(f"browse_{name.split('.')[0]}")
    send_keys(name + "{ENTER}", with_spaces=True)
    columns = window("Columns match karein.*")
    time.sleep(1.5)
    shot(f"columns_{name.split('.')[0]}")
    front = ctypes.windll.user32.GetForegroundWindow()
    assert front == columns.handle, "The columns window opened behind the app"
    click(columns, 333, save_y)

print("screen", ImageGrab.grab().size)
delivered = SAMPLES.parent / "delivered"
subprocess.Popen([str(APP)])
main = window("Parcel Matching.*", 90)
time.sleep(4)
main.set_focus()
shot("start")
rect = main.client_rect()
print("window", rect)
click(main, 74, 157)
shot("import_page")
choose(main, 364, "Booking file chunein", SAMPLES, "old_excel_title.xls", 252)
choose(main, 616, "Delivered file chunein", delivered, "delivered.xls", 76)
shot("ready")
click(main, 617, 243)
time.sleep(4)
shot("dashboard")
with sqlite3.connect(DB) as c:
    parcels = c.execute("SELECT cn, cod FROM parcels ORDER BY cn").fetchall()
    done = c.execute("SELECT cn FROM delivered").fetchall()
print(parcels, done)
assert parcels == [("001234567890123", 1500.0), ("PX-1002", 2250.0)]
assert done == [("PX-1002",)]
print("PASS")
