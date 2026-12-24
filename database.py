import os, shutil, sqlite3, tempfile, zipfile, json
from contextlib import closing
from datetime import datetime
from pathlib import Path
import pandas as pd

BASE = (Path(os.environ.get("LOCALAPPDATA", Path.home())) if os.name == "nt"
        else Path.home() / ".local" / "share") / "ParcelMatcher"
DB = BASE / "parcel_tracker.db"
BACKUPS = BASE / "backups"
SCHEMA = """
CREATE TABLE IF NOT EXISTS parcels(cn TEXT PRIMARY KEY, name TEXT, city TEXT, cod REAL, date TEXT);
CREATE TABLE IF NOT EXISTS delivered(cn TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS returned(cn TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
"""

def connect(path=DB):
    return closing(sqlite3.connect(path, timeout=30))

def init():
    BACKUPS.mkdir(parents=True, exist_ok=True)
    with connect() as c:
        c.executescript(SCHEMA)

def healthy(path):
    try:
        with connect(path) as c:
            if c.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                return False
            names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            return {"parcels", "delivered", "returned", "settings"} <= names
    except sqlite3.Error:
        return False

def stamp():
    return datetime.now().strftime("%Y%m%d_%H%M%S_%f")

def backup(dest=None):
    BACKUPS.mkdir(parents=True, exist_ok=True)
    auto = dest is None
    dest = Path(dest) if dest else BACKUPS / f"auto_{stamp()}.db"
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "parcel_tracker.db"
        with connect() as src, connect(copy) as out:
            src.backup(out)
        if dest.suffix.lower() == ".zip":
            with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
                z.write(copy, copy.name)
        else:
            shutil.copy(copy, dest)
    if auto:
        for old in sorted(BACKUPS.glob("auto_*.db"))[:-15]:
            old.unlink()
    return dest

def list_backups():
    return sorted(BACKUPS.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True)

def restore(source):
    source = Path(source)
    with tempfile.TemporaryDirectory() as tmp:
        cand = Path(tmp) / "candidate.db"
        if source.suffix.lower() == ".zip":
            with zipfile.ZipFile(source) as z:
                names = [n for n in z.namelist() if n.lower().endswith(".db")]
                if not names:
                    raise ValueError("Zip file mein koi .db backup nahi mila.")
                cand.write_bytes(z.read(names[0]))
        else:
            shutil.copy(source, cand)
        if not healthy(cand):
            raise ValueError("Backup kharab hai ya is app ka nahi. Restore cancel kar diya.")
        if DB.exists():
            BACKUPS.mkdir(parents=True, exist_ok=True)
            shutil.copy(DB, BACKUPS / f"safety_{stamp()}.db")
        for extra in ("-journal", "-wal", "-shm"):
            Path(str(DB) + extra).unlink(missing_ok=True)
        shutil.copy(cand, DB)

def latest_healthy():
    return next((p for p in list_backups() if healthy(p)), None)

def get_mapping(slot):
    with connect() as c:
        row = c.execute("SELECT value FROM settings WHERE key=?", (f"map_{slot}",)).fetchone()
    return json.loads(row[0]) if row else {}

def save_mapping(slot, mapping):
    with connect() as c, c:
        c.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (f"map_{slot}", json.dumps(mapping)))

def save_batch(frames):
    """Each uploaded slot replaces its own table, in one transaction."""
    with connect() as c, c:
        for slot, df in frames.items():
            table = {"booking": "parcels", "delivered": "delivered", "return": "returned"}[slot]
            cols = ["cn", "name", "city", "cod", "date"] if slot == "booking" else ["cn"]
            c.execute(f"DELETE FROM {table}")
            c.executemany(f"INSERT INTO {table} VALUES({','.join('?' * len(cols))})",
                          df[cols].drop_duplicates("cn").itertuples(index=False, name=None))

def load_all():
    q = """SELECT p.*, CASE
      WHEN d.cn IS NOT NULL AND r.cn IS NOT NULL THEN 'Conflict'
      WHEN d.cn IS NOT NULL THEN 'Delivered'
      WHEN r.cn IS NOT NULL THEN 'Returned' ELSE 'Pending' END AS status
      FROM parcels p LEFT JOIN delivered d ON d.cn=p.cn LEFT JOIN returned r ON r.cn=p.cn"""
    with connect() as c:
        return pd.read_sql_query(q, c)
