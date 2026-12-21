import json
from pathlib import Path
from collections import defaultdict

ROOT = Path(r"C:\Projects\AKGEC_RAG")
SERVER_LOG = ROOT / "evaluation" / "server_live_run.log"
RAW_RESULTS = ROOT / "evaluation" / "live_api_test_results_raw.json"
MANUAL_TEST = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\test_progress.json")
ORIGINAL_EXCEL_DATA = ROOT / "scratch" / "questions_data.json"

with open(SERVER_LOG, "r", encoding="utf-8") as f:
    log_text = f.read()

# Let's count status codes in server log
lines = log_text.splitlines()
post_chat_lines = [l for l in lines if "POST /chat" in l]
print(f"Total 'POST /chat' requests in server log: {len(post_chat_lines)}")

status_counts = defaultdict(int)
for l in post_chat_lines:
    if " 200 " in l:
        status_counts[200] += 1
    elif " 500 " in l:
        status_counts[500] += 1
    elif " 503 " in l:
        status_counts[503] += 1
    else:
        status_counts["other"] += 1

print(f"Server log status distribution for POST /chat:")
for k, v in status_counts.items():
    print(f"  HTTP {k}: {v}")

# Count Gemini upstream calls
gemini_calls = [l for l in lines if "generativelanguage.googleapis.com" in l]
print(f"\nTotal upstream calls to Google Gemini API: {len(gemini_calls)}")
gemini_503 = [l for l in gemini_calls if "503 Service Unavailable" in l]
gemini_200 = [l for l in gemini_calls if "200 OK" in l]
print(f"  Gemini 503 Service Unavailable: {len(gemini_503)}")
print(f"  Gemini 200 OK: {len(gemini_200)}")

# Check manual testing data
with open(MANUAL_TEST, "r", encoding="utf-8") as f:
    manual = json.load(f)

print(f"\nManual test entries in test_progress.json: {len(manual)}")
m_corr = sum(1 for v in manual.values() if v.get("correctness") == "Correct")
m_part = sum(1 for v in manual.values() if v.get("correctness") == "Partially Correct")
m_inc = sum(1 for v in manual.values() if v.get("correctness") == "Incorrect")
m_noans = sum(1 for v in manual.values() if v.get("correctness") == "No Answer")
print(f"Manual breakdown: {m_corr} Correct, {m_part} Partially Correct, {m_inc} Incorrect, {m_noans} No Answer")
print(f"Manual total correct + near-correct: {m_corr + m_part} (Correct: {m_corr}, Near-correct/Partial: {m_part})")
print(f"Manual total incorrect: {m_inc}")

# Check original Excel sheet evaluation
# Let's inspect original Excel backup
import pandas as pd
excel_path = ROOT / "evaluation" / "backups" / "AKGEC_RAG_100_Questions_Test_Results_ORIGINAL_BACKUP.xlsx"
df = pd.read_excel(excel_path)
print(f"\nOriginal Excel rows: {len(df)}")
print(f"Columns: {list(df.columns)}")
if "Answer Correctness" in df.columns:
    print("Original Excel 'Answer Correctness' value counts:")
    print(df["Answer Correctness"].value_counts())
if "Citation Accuracy" in df.columns:
    print("Original Excel 'Citation Accuracy' value counts:")
    print(df["Citation Accuracy"].value_counts())
