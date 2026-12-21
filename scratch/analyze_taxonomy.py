import json
from pathlib import Path
from collections import defaultdict

f1 = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\test_progress_v1_backup.json")
f2 = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\test_progress.json")
f3 = Path(r"C:\Projects\AKGEC_RAG\evaluation\live_api_test_results_raw.json")

with open(f1, "r", encoding="utf-8") as fp:
    r1 = json.load(fp)
with open(f2, "r", encoding="utf-8") as fp:
    r2 = json.load(fp)
with open(f3, "r", encoding="utf-8") as fp:
    r3 = json.load(fp)

print("Loaded Round 1, Round 2, and Round 3 records.")

# Let's inspect failures in Round 2 (the refactored pipeline where all 100 completed successfully)
# and compare with Round 1 failures that were resolved
resolved = []
persistent_fail = []
new_fail = []
partial_cases = []

for qid in sorted(r2.keys()):
    c1 = r1.get(qid, {}).get("correctness")
    c2 = r2.get(qid, {}).get("correctness")
    
    if c1 != "Correct" and c2 == "Correct":
        resolved.append((qid, r2[qid]["question"], c1, c2))
    elif c2 == "Incorrect":
        persistent_fail.append((qid, r2[qid]["question"], c1, c2, r2[qid].get("remarks", "")))
    elif c2 == "Partially Correct":
        partial_cases.append((qid, r2[qid]["question"], c1, c2, r2[qid].get("remarks", "")))

print(f"\nTotal Resolved (from Incorrect/Partial in R1 to Correct in R2): {len(resolved)}")
print(f"Total Persistent/Remaining Incorrect in R2: {len(persistent_fail)}")
print(f"Total Partially Correct in R2: {len(partial_cases)}")

print("\n--- Remaining 11 Incorrect Questions in Round 2 ---")
for item in persistent_fail:
    print(f"[{item[0]}] ({item[2]} -> {item[3]}) {item[1][:60]}")
    print(f"    Remarks: {item[4]}")

print("\n--- Sample 5 Partially Correct Questions in Round 2 ---")
for item in partial_cases[:5]:
    print(f"[{item[0]}] ({item[2]} -> {item[3]}) {item[1][:60]}")
    print(f"    Remarks: {item[4]}")
