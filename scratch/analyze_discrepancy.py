import json
import re
from pathlib import Path
from collections import Counter

ROOT = Path(r"C:\Projects\AKGEC_RAG")
RAW_RESULTS = ROOT / "evaluation" / "live_api_test_results_raw.json"
SERVER_LOG = ROOT / "evaluation" / "server_live_run.log"
EXCEL_BACKUP = ROOT / "evaluation" / "backups" / "AKGEC_RAG_100_Questions_Test_Results_ORIGINAL_BACKUP.xlsx"
MANUAL_PROGRESS = ROOT / "scratch" / "test_progress.json"

with open(RAW_RESULTS, "r", encoding="utf-8") as f:
    raw_data = json.load(f)

# 1. Unique questions status
total_questions = len(raw_data)
success_200 = {}
failed_500 = {}
other_status = {}

for qid, info in raw_data.items():
    st = info.get("status")
    http_st = info.get("http_status")
    if http_st == 200 and st == "success":
        success_200[qid] = info
    elif http_st == 500 or st == "failed":
        failed_500[qid] = info
    else:
        other_status[qid] = info

print(f"=== 1. UNIQUE QUESTION STATUSES IN LIVE BENCHMARK ===")
print(f"Total Unique Questions: {total_questions}")
print(f"Final HTTP 200 (Success): {len(success_200)}")
print(f"Final HTTP 500 / Failed: {len(failed_500)}")
print(f"Other Statuses: {len(other_status)}")

# Let's list the 26 questions that succeeded and the 74 that failed
print(f"\nHTTP 200 Question IDs ({len(success_200)}): {list(success_200.keys())}")
print(f"HTTP 500 Question IDs ({len(failed_500)}): {list(failed_500.keys())[:10]}... (total {len(failed_500)})")

# 2. Analyze server log for retries and errors
print(f"\n=== 2. SERVER LOG ANALYSIS ===")
log_lines = []
if SERVER_LOG.exists():
    with open(SERVER_LOG, "r", encoding="utf-8") as f:
        log_lines = f.readlines()
print(f"Total lines in server_live_run.log: {len(log_lines)}")

# Search for errors and tracebacks
error_types = Counter()
tracebacks = []
current_tb = []
in_tb = False

for line in log_lines:
    if "Traceback (most recent call last):" in line:
        in_tb = True
        current_tb = [line]
    elif in_tb:
        current_tb.append(line)
        if re.match(r"^[A-Za-z0-9_.]+(Error|Exception):", line):
            in_tb = False
            tb_str = "".join(current_tb)
            tracebacks.append(tb_str)
            err_line = line.strip()
            error_types[err_line.split(":")[0]] += 1
            current_tb = []

print(f"Unique Error Exceptions counted in server log:")
for err, cnt in error_types.items():
    print(f"  {err}: {cnt}")

print(f"\nTotal Tracebacks captured: {len(tracebacks)}")
if tracebacks:
    print("\n--- SAMPLE BACKEND TRACEBACK ---")
    print(tracebacks[0])

# 3. Analyze attempts in server log (POST /chat)
chat_requests = [line for line in log_lines if 'POST /chat' in line or '"POST /chat HTTP' in line]
print(f"\nTotal 'POST /chat' requests logged by server: {len(chat_requests)}")

# 4. Compare with manual test progress (test_progress.json)
print(f"\n=== 3. PREVIOUS MANUAL TESTING COMPARISON (test_progress.json) ===")
if MANUAL_PROGRESS.exists():
    with open(MANUAL_PROGRESS, "r", encoding="utf-8") as f:
        manual_data = json.load(f)
    print(f"Total questions in test_progress.json: {len(manual_data)}")
    corr_m = sum(1 for q, v in manual_data.items() if v.get("correctness") == "Correct")
    part_m = sum(1 for q, v in manual_data.items() if v.get("correctness") == "Partially Correct")
    inc_m = sum(1 for q, v in manual_data.items() if v.get("correctness") == "Incorrect")
    noans_m = sum(1 for q, v in manual_data.items() if v.get("correctness") == "No Answer")
    print(f"Manual Correct: {corr_m}")
    print(f"Manual Partially Correct: {part_m}")
    print(f"Manual Incorrect: {inc_m}")
    print(f"Manual No Answer / Failed: {noans_m}")
    print(f"Manual Near-correct or Correct (Correct + Partial): {corr_m + part_m}")

# 5. Check what happened to successful queries in benchmark vs manual
print(f"\n=== 4. EVALUATOR AUDIT ON COMPLETED (HTTP 200) RESPONSES ===")
corr_b = sum(1 for v in success_200.values() if v.get("correctness") == "Correct")
part_b = sum(1 for v in success_200.values() if v.get("correctness") == "Partially Correct")
inc_b = sum(1 for v in success_200.values() if v.get("correctness") == "Incorrect")
print(f"Of the 26 successful benchmark queries:")
print(f"  Correct: {corr_b} ({corr_b/26*100:.1f}%)")
print(f"  Partially Correct: {part_b} ({part_b/26*100:.1f}%)")
print(f"  Incorrect: {inc_b} ({inc_b/26*100:.1f}%)")
print(f"  Accuracy of successful responses: {(corr_b + 0.5*part_b)/26*100:.1f}%")
