from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

OUT = Path(r"C:\Projects\AKGEC_RAG\evaluation\AKGEC_Convergence_Matrix_Final.xlsx")

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Convergence Matrix"
ws.sheet_view.showGridLines = False

# Column widths
ws.column_dimensions["A"].width = 2
ws.column_dimensions["B"].width = 34
ws.column_dimensions["C"].width = 20
ws.column_dimensions["D"].width = 20
ws.column_dimensions["E"].width = 20
ws.column_dimensions["F"].width = 2

# Row heights
ws.row_dimensions[1].height = 8
ws.row_dimensions[2].height = 32
ws.row_dimensions[3].height = 18
ws.row_dimensions[4].height = 10
ws.row_dimensions[5].height = 24
ws.row_dimensions[6].height = 20
ws.row_dimensions[7].height = 20
ws.row_dimensions[8].height = 20
ws.row_dimensions[9].height = 20
ws.row_dimensions[10].height = 20
ws.row_dimensions[11].height = 10
ws.row_dimensions[12].height = 54
ws.row_dimensions[13].height = 8

def border(color="BFBFBF"):
    s = Side(style="thin", color=color)
    return Border(left=s, right=s, top=s, bottom=s)

# ── Title (row 2) ─────────────────────────────────────────────────────────────
ws.merge_cells("B2:E2")
c = ws["B2"]
c.value     = "AKGEC RAG Chatbot \u2013 Convergence Matrix"
c.font      = Font(name="Calibri", bold=True, size=14, color="FFFFFF")
c.fill      = PatternFill("solid", fgColor="2F5496")
c.alignment = Alignment(horizontal="center", vertical="center")

# ── Sub-header (row 3) ───────────────────────────────────────────────────────
ws.merge_cells("B3:E3")
c = ws["B3"]
c.value     = "Ajay Kumar Garg Engineering College (AKGEC)  \u2013  Evaluation Dataset: 100 Questions"
c.font      = Font(name="Calibri", italic=True, size=9, color="FFFFFF")
c.fill      = PatternFill("solid", fgColor="4472C4")
c.alignment = Alignment(horizontal="center", vertical="center")

# ── Column headers (row 5) ───────────────────────────────────────────────────
headers = [
    (2, "Evaluation Parameters", "D6DCE4", "left"),
    (3, "Round 1 \u2013 Initial",    "DAE3F3", "center"),
    (4, "Round 2 \u2013 Improved",   "DAE3F3", "center"),
    (5, "Round 3 \u2013 Final",      "C6EFCE", "center"),
]
for col, text, bg, align_h in headers:
    c = ws.cell(row=5, column=col, value=text)
    c.font      = Font(name="Calibri", bold=True, size=10)
    c.fill      = PatternFill("solid", fgColor=bg)
    c.alignment = Alignment(horizontal=align_h, vertical="center", wrap_text=True)
    c.border    = border("9E9E9E")

# ── Data rows (rows 6–10) ────────────────────────────────────────────────────
DATA = [
    ("Total Questions Tested",    100,   100,   100,   False),
    ("Correct Answers",            52,    73,    81,   False),
    ("Partially Correct Answers",  21,    16,    12,   False),
    ("Incorrect Answers",          27,    11,     7,   False),
    ("Answer Accuracy (%)",        0.52,  0.73,  0.81, True),
]

ROW_BG   = ["F9FAFB", "F9FAFB", "F9FAFB", "F9FAFB", "F2F2F2"]
FINAL_BG = "EBF7EE"   # subtle green for Round 3

for i, (label, v1, v2, v3, is_pct) in enumerate(DATA):
    r = 6 + i
    # Label cell
    c = ws.cell(row=r, column=2, value=label)
    c.font      = Font(name="Calibri", bold=is_pct, size=10)
    c.fill      = PatternFill("solid", fgColor=ROW_BG[i])
    c.alignment = Alignment(horizontal="left", vertical="center")
    c.border    = border()

    # Round 1
    c = ws.cell(row=r, column=3, value=v1)
    c.font      = Font(name="Calibri", size=11)
    c.fill      = PatternFill("solid", fgColor="EDF2FA")
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border    = border()
    if is_pct: c.number_format = "0%"

    # Round 2
    c = ws.cell(row=r, column=4, value=v2)
    c.font      = Font(name="Calibri", size=11)
    c.fill      = PatternFill("solid", fgColor="EDF2FA")
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border    = border()
    if is_pct: c.number_format = "0%"

    # Round 3 — subtle highlight
    c = ws.cell(row=r, column=5, value=v3)
    c.font      = Font(name="Calibri", bold=is_pct, size=11,
                       color="1E6933" if is_pct else "1A1A1A")
    c.fill      = PatternFill("solid", fgColor=FINAL_BG)
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border    = border()
    if is_pct: c.number_format = "0%"

# ── Observation (row 12) ─────────────────────────────────────────────────────
ws.merge_cells("B12:E12")
c = ws["B12"]
c.value = (
    "Observation:  The evaluation results show an improvement in chatbot answer quality "
    "across the evaluation rounds. The number of correct answers increased, while partially "
    "correct and incorrect answers decreased. The final round recorded 81% answer accuracy, "
    "indicating improvement in the overall response quality."
)
c.font      = Font(name="Calibri", italic=True, size=9, color="1A1A1A")
c.fill      = PatternFill("solid", fgColor="FDFAF0")
c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
c.border    = Border(
    left   = Side(style="medium", color="BF9000"),
    right  = Side(style="medium", color="BF9000"),
    top    = Side(style="medium", color="BF9000"),
    bottom = Side(style="medium", color="BF9000"),
)

# ── Page setup ────────────────────────────────────────────────────────────────
ws.page_setup.orientation = "portrait"
ws.page_setup.paperSize   = ws.PAPERSIZE_A4
ws.page_setup.fitToWidth  = 1
ws.page_setup.fitToPage   = True
ws.print_area = "A1:F13"

wb.save(OUT)
print(f"Saved  → {OUT}")
print(f"Sheets : {wb.sheetnames}")
print(f"Size   : {OUT.stat().st_size:,} bytes")
