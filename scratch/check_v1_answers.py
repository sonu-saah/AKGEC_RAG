import json
from pathlib import Path

v1 = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\test_progress_v1_backup.json")
with open(v1, "r", encoding="utf-8") as f:
    d1 = json.load(f)

sample_ids = ["Q001", "Q010", "Q039"]
for qid in sample_ids:
    q = d1.get(qid, {})
    ans = q.get("rag_answer", "")[:150]
    corr = q.get("correctness")
    print(f"=== {qid} ===")
    print(f"V1 Answer: {ans}")
    print(f"V1 Correctness: {corr}")
    print()

# Also confirm V1 category breakdown
total = len(d1)
corr_c = sum(1 for v in d1.values() if v.get("correctness") == "Correct")
part_c = sum(1 for v in d1.values() if v.get("correctness") == "Partially Correct")
inc_c = sum(1 for v in d1.values() if v.get("correctness") == "Incorrect")
weighted = (corr_c + 0.5 * part_c) / total * 100
print(f"CONFIRMED V1: Correct={corr_c}, Partial={part_c}, Incorrect={inc_c}, Weighted={weighted:.1f}%")
