from datetime import datetime
from xml.sax.saxutils import escape
import pandas as pd
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable

HEAD = ["CN Number", "Customer Name", "City", "COD Amount", "Booking Date", "Status"]

def to_excel(df, path):
    out = df.set_axis(HEAD, axis=1)
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        out.to_excel(w, index=False, sheet_name="Parcels")
        ws = w.sheets["Parcels"]
        for letter, width in zip("ABCDEF", (22, 30, 18, 14, 14, 12)):
            ws.column_dimensions[letter].width = width
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="14213D")
        ws.freeze_panes = "A2"

def to_pdf(df, path, title):
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), leftMargin=28, rightMargin=28)
    story = [Paragraph(escape(title), styles["Title"]),
             Paragraph(f"Parcels: {len(df):,} &nbsp; | &nbsp; COD value: Rs. {df['cod'].sum():,.0f}"
                       f" &nbsp; | &nbsp; Generated: {datetime.now():%d %b %Y, %I:%M %p}", styles["Normal"]),
             Spacer(1, 12)]
    rows = [[r.cn[:26], r.name[:34], r.city[:20], f"{r.cod:,.0f}", r.date, r.status]
            for r in df.itertuples(index=False)]
    style = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14213D")),
             ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 8),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F4F8")]),
             ("ALIGN", (3, 0), (3, -1), "RIGHT")]
    for i in range(0, max(len(rows), 1), 1000):
        story.append(LongTable([HEAD] + rows[i:i + 1000], colWidths=[145, 200, 110, 80, 80, 70],
                               repeatRows=1, style=style))
    doc.build(story)
