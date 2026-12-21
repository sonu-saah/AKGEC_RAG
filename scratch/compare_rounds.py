import json
from pathlib import Path

f1 = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\test_progress_v1_backup.json")
f2 = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\test_progress.json")

with open(f1, "r", encoding="utf-8") as fp:
    d1 = json.load(fp)

with open(f2, "r", encoding="utf-8") as fp:
    d2 = json.load(fp)

print("=== ROUND 1 (BACKUP) ===")
print("Total questions:", len(d1))
corr1 = sum(1 for v in d1.values() if v.get("correctness") == "Correct")
part1 = sum(1 for v in d1.values() if v.get("correctness") == "Partially Correct")
inc1 = sum(1 for v in d1.values() if v.get("correctness") == "Incorrect")
print(f"Correctness: {corr1} Correct, {part1} Partial, {inc1} Incorrect (Score: {(corr1 + 0.5*part1)/len(d1)*100:.1f}%)")

cit1 = {}
for v in d1.values():
    c = v.get("citation_accuracy")
    cit1[c] = cit1.get(c, 0) + 1
print("Citations:", cit1)

print("\n=== ROUND 2 (PREVIOUS EVALUATION IN PROGRESS) ===")
print("Total questions:", len(d2))
corr2 = sum(1 for v in d2.values() if v.get("correctness") == "Correct")
part2 = sum(1 for v in d2.values() if v.get("correctness") == "Partially Correct")
inc2 = sum(1 for v in d2.values() if v.get("correctness") == "Incorrect")
print(f"Correctness: {corr2} Correct, {part2} Partial, {inc2} Incorrect (Score: {(corr2 + 0.5*part2)/len(d2)*100:.1f}%)")

cit2 = {}
for v in d2.values():
    c = v.get("citation_accuracy")
    cit2[c] = cit2.get(c, 0) + 1
print("Citations:", cit2)

# Check sample difference between d1 and d2
print("\nSample Q006 in Round 1 vs Round 2:")
print("Round 1 ans:", d1.get("Q006", {}).get("rag_answer")[:150])
print("Round 1 corr:", d1.get("Q006", {}).get("correctness"))
print("Round 2 ans:", d2.get("Q006", {}).get("rag_answer")[:150])
print("Round 2 corr:", d2.get("Q006", {}).get("correctness"))
