import re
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

def read_file(path):
    if path.lower().endswith(".csv"):
        try:
            df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        except UnicodeDecodeError:
            df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="latin-1")
    elif path.lower().endswith(".xlsx"):
        df = pd.read_excel(path, dtype=str, engine="openpyxl").fillna("")
    else:
        raise ValueError("Sirf .xlsx ya .csv file chalegi.")
    df.columns = [str(c).strip() for c in df.columns]
    return df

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
    out["name"] = col("name").str.strip()
    out["city"] = col("city").str.strip().str.title()
    money = col("cod").str.replace(r"(?i)rs\.?|pkr|/-|,|\s", "", regex=True)
    out["cod"] = pd.to_numeric(money, errors="coerce").fillna(0.0)
    out["date"] = parse_dates(col("date")).dt.strftime("%Y-%m-%d").fillna("")
    return out[~out["cn"].isin(["", "NAN"])]
