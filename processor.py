import csv, io, re
import pandas as pd

FIELDS = {"cn": "CN Number", "name": "Customer Name", "city": "City",
          "cod": "COD Amount", "date": "Booking Date"}
ALIASES = {
    "cn": ["cnnumber", "cn", "cnno", "consignmentno", "consignmentnumber", "trackingnumber",
           "trackingno", "trackingid", "shipmentno", "couriertrackingid"],
    "name": ["consigneename", "customername", "consignee", "customer", "receivername", "name"],
    "city": ["destinationcity", "consigneecity", "deliverycity", "city", "destination"],
    "cod": ["codamount", "cod", "invoicepayment", "collectionamount", "invoiceamount", "amount"],
    "date": ["bookingdate", "bookeddate", "pickupdate", "orderdate", "date"],
}

def excel_tables(path):
    """Every sheet as rows of text. Handles .xlsx, .xlsm, .xlsb, .xls and .ods."""
    try:
        sheets = pd.read_excel(path, sheet_name=None, header=None, dtype=str,
                               keep_default_na=False, engine="calamine")
    except PermissionError:
        raise
    except Exception as e:
        raise ValueError("Yeh Excel file khul nahi saki. Agar is par password hai to password hata kar "
                         "dobara save karein, phir chunein.") from e
    return [df.fillna("").values.tolist() for df in sheets.values()]

def html_tables(raw):
    """Many courier portals save a web page and call it .xls."""
    from lxml import html
    page = html.fromstring(raw)
    return [[[" ".join(c.text_content().split()) for c in tr.xpath("./td|./th")] for tr in t.iter("tr")]
            for t in page.iter("table")]

def text_tables(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin-1")
    sample = text[:20000]
    sep = max(",;\t|", key=sample.count)
    return [list(csv.reader(io.StringIO(text, newline=""), delimiter=sep))]

def find_header(rows):
    """Row number of the column names, skipping report titles above them."""
    best, score = None, 0
    for i, row in enumerate(rows[:30]):
        names = list(dict.fromkeys(str(c).strip() for c in row if str(c).strip()))
        found = autodetect(names)
        if "cn" in found and len(found) > score:
            best, score = i, len(found)
    return best, score

def build(rows, head):
    width = max(len(r) for r in rows)
    rows = [[str(c).strip() for c in r] + [""] * (width - len(r)) for r in rows]
    names, seen = [], {}
    for i, name in enumerate(rows[head]):
        name = name or f"Column {i + 1}"
        seen[name] = seen.get(name, 0) + 1
        names.append(name if seen[name] == 1 else f"{name} ({seen[name]})")
    df = pd.DataFrame([r for r in rows[head + 1:] if any(r)], columns=names, dtype=str)
    return df[[c for i, c in enumerate(names) if rows[head][i] or (df.iloc[:, i] != "").any()]]

def read_file(path):
    try:
        with open(path, "rb") as f:
            start = f.read(4096)
            if start[:2] == b"PK" or start[:4] == b"\xd0\xcf\x11\xe0":
                raw = None
            else:
                raw = start + f.read()
        if raw is None:
            tables = excel_tables(path)
        elif not raw.strip():
            raise ValueError("Yeh file khali hai.")
        elif re.search(rb"<(html|table)[\s>]", start, re.I):
            tables = html_tables(raw)
        elif b"\x00" in start and start[:2] not in (b"\xff\xfe", b"\xfe\xff"):
            raise ValueError("Yeh Excel ya CSV file nahi hai.")
        elif b"urn:schemas-microsoft-com:office:spreadsheet" in start:
            raise ValueError("Is file ko Excel mein khol kar 'Excel Workbook (.xlsx)' mein save karein, phir chunein.")
        else:
            tables = text_tables(raw)
    except PermissionError as e:
        raise ValueError("Yeh file khul nahi rahi. Agar Excel mein khuli hai to Excel band karein, "
                         "phir dobara chunein.") from e
    tables = [[r for r in t if any(str(c).strip() for c in r)] for t in tables]
    tables = [t for t in tables if t]
    if not tables:
        raise ValueError("File mein koi data nahi mila.")
    rows, (head, _) = max(((t, find_header(t)) for t in tables), key=lambda x: x[1][1])
    return build(rows, head or 0)

def autodetect(columns):
    keys = {c: re.sub(r"[^a-z0-9]", "", c.lower()) for c in columns}
    found = {}
    for field, names in ALIASES.items():
        hit = next((c for n in names for c, k in keys.items() if k == n), None)
        hit = hit or next((c for n in names if len(n) > 4 for c, k in keys.items() if n in k), None)
        if hit:
            found[field] = hit
    return found

def parse_dates(s):
    s = s.astype(str).str.strip()
    iso = s.str.match(r"\d{4}-\d{1,2}-\d{1,2}")
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    out[iso] = pd.to_datetime(s[iso].str[:10], errors="coerce", format="%Y-%m-%d")
    out[~iso] = pd.to_datetime(s[~iso], errors="coerce", dayfirst=True, format="mixed")
    return out

def prepare(df, mapping):
    def col(field):
        name = mapping.get(field)
        return df[name].astype(str) if name in df.columns else pd.Series("", index=df.index)
    out = pd.DataFrame(index=df.index)
    out["cn"] = (col("cn").str.strip().str.replace(r"\s+", " ", regex=True)
                 .str.upper().str.replace(r"\.0$", "", regex=True))
    broken = int(out["cn"].str.fullmatch(r"\d(\.\d+)?E\+\d+").sum())
    if broken:
        raise ValueError(f"{broken:,} CN numbers Excel ne kharab kar diye hain (jaise 1.23E+14). "
                         "Courier se asal file dobara download karein aur Excel mein save kiye baghair chunein.")
    out["name"] = col("name").str.strip()
    out["city"] = col("city").str.strip().str.title()
    money = col("cod").str.replace(r"(?i)rs\.?|pkr|/-|,|\s", "", regex=True)
    out["cod"] = pd.to_numeric(money, errors="coerce").fillna(0.0)
    out["date"] = parse_dates(col("date")).dt.strftime("%Y-%m-%d").fillna("")
    return out[~out["cn"].isin(["", "NAN"])]
