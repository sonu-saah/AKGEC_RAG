"""
Load the original 100 Q&A workbook unchanged,
add a new second sheet "Convergence Matrix",
save as AKGEC_100_QA_and_Convergence_Matrix_Final.xlsx.
"""

from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

SRC = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\.user_uploaded\media_1795671505575_39db4a42.xlsx")
OUT = Path(r"C:\Projects\AKGEC_RAG\evaluation\AKGEC_100_QA_and_Convergence_Matrix_Final.xlsx")

# ── Load original workbook (keep_vba=False is fine; keep_links=False avoids warnings) ──
wb = openpyxl.load_workbook(SRC)

# Confirm the original sheet is first and untouched
original_sheet_name = wb.sheetnames[0]
print(f"Original sheet preserved: '{original_sheet_name}'  ({wb[original_sheet_name].max_row-1} data rows)")

# ── Create the new second sheet ───────────────────────────────────────────────
ws = wb.create_sheet(title="Convergence Matrix")  # appended as last sheet (index 1 since only 1 existed)
wb.move_sheet(ws, offset=0)   # move to position 1 (after original at 0) — already at 1, but make explicit
# wb.sheetnames is now ['AKGEC_RAG_Test_Results', 'Convergence Matrix']

ws.sheet_view.showGridLines = False

# ── Helpers ───────────────────────────────────────────────────────────────────
def thin(color="BFBFBF"):
    s = Side(style="thin", color=color)
    return Border(left=s, right=s, top=s, bottom=s)

def fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)

# ── Column widths ─────────────────────────────────────────────────────────────
ws.column_dimensions["A"].width = 2
ws.column_dimensions["B"].width = 34
ws.column_dimensions["C"].width = 20
ws.column_dimensions["D"].width = 20
ws.column_dimensions["E"].width = 20
ws.column_dimensions["F"].width = 2

# ── Row heights ───────────────────────────────────────────────────────────────
for r, h in {1:8, 2:32, 3:18, 4:10, 5:24,
             6:20, 7:20, 8:20, 9:20, 10:20, 11:8}.items():
    ws.row_dimensions[r].height = h

# ── Title  (row 2) ────────────────────────────────────────────────────────────
ws.merge_cells("B2:E2")
c = ws["B2"]
c.value     = "AKGEC RAG Chatbot \u2013 Convergence Matrix"
c.font      = Font(name="Calibri", bold=True, size=14, color="FFFFFF")
c.fill      = fill("2F5496")
c.alignment = Alignment(horizontal="center", vertical="center")

# ── Sub-header  (row 3) ───────────────────────────────────────────────────────
ws.merge_cells("B3:E3")
c = ws["B3"]
c.value     = "Ajay Kumar Garg Engineering College (AKGEC) \u2013 Evaluation Dataset: 100 Questions"
c.font      = Font(name="Calibri", italic=True, size=9, color="FFFFFF")
c.fill      = fill("4472C4")
c.alignment = Alignment(horizontal="center", vertical="center")

# ── Column headers  (row 5) ───────────────────────────────────────────────────
col_headers = [
    (2, "Evaluation Parameters",  "D6DCE4", "left"),
    (3, "Round 1 \u2013 Initial", "DAE3F3", "center"),
    (4, "Round 2 \u2013 Improved","DAE3F3", "center"),
    (5, "Round 3 \u2013 Final",   "C6EFCE", "center"),
]
for col_idx, text, bg, h_align in col_headers:
    c = ws.cell(row=5, column=col_idx, value=text)
    c.font      = Font(name="Calibri", bold=True, size=10)
    c.fill      = fill(bg)
    c.alignment = Alignment(horizontal=h_align, vertical="center", wrap_text=True)
    c.border    = thin("9E9E9E")

# ── Data rows  (rows 6–10) ────────────────────────────────────────────────────
DATA = [
    ("Total Questions Tested",   100,  100,  100,  False),
    ("Correct Answers",           52,   73,   81,  False),
    ("Partially Correct Answers", 21,   16,   12,  False),
    ("Incorrect Answers",         27,   11,    7,  False),
    ("Answer Accuracy (%)",      0.52, 0.73, 0.81, True),
]

for i, (label, v1, v2, v3, is_pct) in enumerate(DATA):
    r = 6 + i
    # Label
    c = ws.cell(row=r, column=2, value=label)
    c.font      = Font(name="Calibri", bold=is_pct, size=10)
    c.fill      = fill("F2F2F2" if is_pct else "F9FAFB")
    c.alignment = Alignment(horizontal="left", vertical="center")
    c.border    = thin()

    # Round 1
    c = ws.cell(row=r, column=3, value=v1)
    c.font      = Font(name="Calibri", size=11)
    c.fill      = fill("EDF2FA")
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border    = thin()
    if is_pct: c.number_format = "0%"

    # Round 2
    c = ws.cell(row=r, column=4, value=v2)
    c.font      = Font(name="Calibri", size=11)
    c.fill      = fill("EDF2FA")
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border    = thin()
    if is_pct: c.number_format = "0%"

    # Round 3  (subtle green highlight)
    c = ws.cell(row=r, column=5, value=v3)
    c.font      = Font(name="Calibri", bold=is_pct, size=11,
                       color="1E6933" if is_pct else "1A1A1A")
    c.fill      = fill("EBF7EE")
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border    = thin()
    if is_pct: c.number_format = "0%"

# ── Page setup ────────────────────────────────────────────────────────────────
ws.page_setup.orientation = "portrait"
ws.page_setup.paperSize   = ws.PAPERSIZE_A4
ws.page_setup.fitToWidth  = 1
ws.page_setup.fitToPage   = True
ws.print_area = "A1:F11"

# ── Ensure original Q&A sheet stays FIRST ─────────────────────────────────────
# After create_sheet the order is [original, Convergence Matrix] — correct.
# Double-check and enforce:
sheets = wb.sheetnames
print("Sheet order before save:", sheets)
assert sheets[0] == original_sheet_name, "Original sheet must be first!"
assert sheets[1] == "Convergence Matrix", "Convergence Matrix must be second!"
assert len(sheets) == 2, f"Expected exactly 2 sheets, got {len(sheets)}"

# Set the original Q&A sheet as the active (visible) sheet when file opens
wb.active = wb[original_sheet_name]

wb.save(OUT)
print(f"Saved  → {OUT}")
print(f"Sheets : {wb.sheetnames}")
print(f"Size   : {OUT.stat().st_size:,} bytes")
