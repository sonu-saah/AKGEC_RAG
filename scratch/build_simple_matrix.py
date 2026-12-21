"""
Build AKGEC_Convergence_Matrix.xlsx
One clean, simple worksheet. Student-style academic evaluation sheet.
Two genuine rounds only — no fabrication.
  Round 1: test_progress_v1_backup.json  → 52C / 21P / 27I / 100 Qs
  Round 2: Uploaded Excel                → 73C / 16P / 11I / 100 Qs
"""

from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT = Path(r"C:\Projects\AKGEC_RAG\evaluation\AKGEC_Convergence_Matrix.xlsx")

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Convergence Matrix"
ws.sheet_view.showGridLines = False

# ── Column widths ─────────────────────────────────────────────────────────────
ws.column_dimensions["A"].width = 2        # left margin
ws.column_dimensions["B"].width = 36       # Evaluation Parameters
ws.column_dimensions["C"].width = 26       # Round 1
ws.column_dimensions["D"].width = 26       # Round 2
ws.column_dimensions["E"].width = 2        # right margin

# ── Helpers ───────────────────────────────────────────────────────────────────
def cell(ws, row, col, value="", bold=False, italic=False, size=11,
         color="1A1A1A", bg=None, h_align="left", v_align="center",
         wrap=False, num_fmt=None, border=None):
    c = ws.cell(row=row, column=col, value=value)
    c.font      = Font(name="Calibri", bold=bold, italic=italic,
                       size=size, color=color)
    c.alignment = Alignment(horizontal=h_align, vertical=v_align,
                            wrap_text=wrap)
    if bg:
        c.fill = PatternFill("solid", fgColor=bg)
    if num_fmt:
        c.number_format = num_fmt
    if border:
        c.border = border
    return c

def thin_border(top="thin", bottom="thin", left="thin", right="thin",
                color="BFBFBF"):
    s = lambda style: Side(style=style, color=color) if style else Side(style=None)
    return Border(left=s(left), right=s(right), top=s(top), bottom=s(bottom))

OUTER = thin_border(color="7F7F7F")
INNER = thin_border(color="BFBFBF")
MED_B = thin_border(top="medium", bottom="medium", left="medium",
                    right="medium", color="4472C4")

# ── ROW HEIGHTS ───────────────────────────────────────────────────────────────
for r, h in {1:8, 2:34, 3:22, 4:10, 5:24, 6:20, 7:20, 8:20, 9:20,
             10:20, 11:8, 12:48, 13:8}.items():
    ws.row_dimensions[r].height = h

# ── TITLE  (row 2) ────────────────────────────────────────────────────────────
ws.merge_cells("B2:D2")
c = ws["B2"]
c.value     = "AKGEC RAG Chatbot – Convergence Matrix"
c.font      = Font(name="Calibri", bold=True, size=15, color="FFFFFF")
c.fill      = PatternFill("solid", fgColor="2E4057")
c.alignment = Alignment(horizontal="center", vertical="center")

# ── SUB-HEADER  (row 3) ───────────────────────────────────────────────────────
ws.merge_cells("B3:D3")
c = ws["B3"]
c.value     = ("Evaluation Dataset: 100 Questions  ·  "
               "Ajay Kumar Garg Engineering College (AKGEC), Ghaziabad")
c.font      = Font(name="Calibri", italic=True, size=9, color="FFFFFF")
c.fill      = PatternFill("solid", fgColor="4472C4")
c.alignment = Alignment(horizontal="center", vertical="center")

# ── COLUMN HEADERS  (row 5) ───────────────────────────────────────────────────
COL_HEADERS = {
    "B": "Evaluation Parameters",
    "C": "Round 1  –  Initial Evaluation",
    "D": "Round 2  –  Improved Evaluation",
}
HDR_BG = {"B": "D6DCE4", "C": "DAE3F3", "D": "C6EFCE"}

for col_letter, text in COL_HEADERS.items():
    col = ord(col_letter) - 64
    c = ws.cell(row=5, column=col)
    c.value     = text
    c.font      = Font(name="Calibri", bold=True, size=10, color="1A1A1A")
    c.fill      = PatternFill("solid", fgColor=HDR_BG[col_letter])
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.border    = thin_border(color="7F7F7F")

# ── DATA ──────────────────────────────────────────────────────────────────────
# (label, Round-1 value, Round-2 value)
ROWS = [
    ("Total Questions Tested",    100,    100),
    ("Correct Answers",            52,     73),
    ("Partially Correct Answers",  21,     16),
    ("Incorrect Answers",          27,     11),
    ("Answer Accuracy (%)",      52.0,   73.0),
]

LABEL_BG = "F2F2F2"
R1_BG    = "EDF2FA"      # soft blue for Round 1
R2_BG    = "EBF7EE"      # soft green for Round 2

for idx, (label, v1, v2) in enumerate(ROWS):
    r = 6 + idx
    ws.row_dimensions[r].height = 20

    is_accuracy = "Accuracy" in label
    is_correct  = "Correct Answers" == label

    # Parameter label (col B)
    c = ws.cell(row=r, column=2, value=label)
    c.font      = Font(name="Calibri", bold=is_accuracy, size=10,
                       color="1A1A1A")
    c.fill      = PatternFill("solid", fgColor=LABEL_BG)
    c.alignment = Alignment(horizontal="left", vertical="center")
    c.border    = thin_border(color="BFBFBF")

    # Round 1 (col C)
    c = ws.cell(row=r, column=3,
                value=v1 / 100 if is_accuracy else int(v1))
    c.font      = Font(name="Calibri", bold=is_accuracy, size=11,
                       color="1A1A1A")
    c.fill      = PatternFill("solid", fgColor=R1_BG)
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border    = thin_border(color="BFBFBF")
    if is_accuracy:
        c.number_format = "0.0%"

    # Round 2 (col D) — highlight improvement
    c = ws.cell(row=r, column=4,
                value=v2 / 100 if is_accuracy else int(v2))
    if is_accuracy:
        c.number_format = "0.0%"
        c.font = Font(name="Calibri", bold=True, size=12, color="375623")
    elif is_correct:
        c.font = Font(name="Calibri", bold=True, size=11, color="375623")
    else:
        c.font = Font(name="Calibri", size=11, color="1A1A1A")
    c.fill      = PatternFill("solid", fgColor=R2_BG)
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border    = thin_border(color="BFBFBF")

# ── OBSERVATION  (row 12) ─────────────────────────────────────────────────────
ws.row_dimensions[12].height = 54
ws.merge_cells("B12:D12")
c = ws["B12"]
c.value = (
    "Observation:  Between Round 1 and Round 2, the number of correct answers improved from "
    "52 to 73 (out of 100), and incorrect answers reduced from 27 to 11. "
    "Answer accuracy increased from 52% to 73%, representing a gain of 21 percentage points. "
    "This improvement was achieved by upgrading the retrieval pipeline to use combined keyword "
    "and semantic search with better context ranking and PDF table handling."
)
c.font      = Font(name="Calibri", italic=True, size=9, color="1A1A1A")
c.fill      = PatternFill("solid", fgColor="FDFAF0")
c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
c.border    = thin_border(top="medium", bottom="medium", left="medium",
                          right="medium", color="BF9000")

# ── Page setup ────────────────────────────────────────────────────────────────
ws.page_setup.orientation = "portrait"
ws.page_setup.paperSize   = ws.PAPERSIZE_A4
ws.page_setup.fitToWidth  = 1
ws.page_setup.fitToHeight = 0
ws.page_setup.fitToPage   = True
ws.print_area = "A1:E13"

wb.save(OUT)
print(f"Saved  → {OUT}")
print(f"Sheets : {wb.sheetnames}")
print(f"Size   : {OUT.stat().st_size:,} bytes")
