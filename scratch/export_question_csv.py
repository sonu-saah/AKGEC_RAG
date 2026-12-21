import csv
import json
from pathlib import Path

ROOT = Path(r"C:\Projects\AKGEC_RAG")
EVAL_DIR = ROOT / "evaluation"

q_file = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\questions_data.json")
f1 = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\test_progress_v1_backup.json")
f2 = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\test_progress.json")
f3 = EVAL_DIR / "live_api_test_results_raw.json"

with open(q_file, "r", encoding="utf-8") as fp:
    questions = json.load(fp)
with open(f1, "r", encoding="utf-8") as fp:
    r1 = json.load(fp)
with open(f2, "r", encoding="utf-8") as fp:
    r2 = json.load(fp)
with open(f3, "r", encoding="utf-8") as fp:
    r3 = json.load(fp)

csv_path = EVAL_DIR / "Question_Level_Results.csv"

fieldnames = [
    "Question_ID", "Category", "Question", "Expected_Answer", "Official_URL", "Page_Location",
    "Round1_Correctness", "Round1_Citation_Accuracy", "Round1_Latency", "Round1_Answer",
    "Round2_Correctness", "Round2_Citation_Accuracy", "Round2_Latency", "Round2_Answer",
    "Round3_Live_HTTP", "Round3_Correctness", "Round3_Citation_Accuracy", "Round3_Latency", "Round3_Live_Answer",
    "Verifier_Status", "Convergence_State", "Remarks"
]

with open(csv_path, "w", encoding="utf-8-sig", newline="") as cf:
    writer = csv.DictWriter(cf, fieldnames=fieldnames)
    writer.writeheader()
    for q in questions:
        qid = q["id"]
        i1 = r1.get(qid, {})
        i2 = r2.get(qid, {})
        i3 = r3.get(qid, {})

        c1 = i1.get("correctness", "Not Tested")
        c2 = i2.get("correctness", "Not Tested")
        c3 = i3.get("correctness", "Not Tested")

        if c1 != "Correct" and c2 == "Correct":
            trend = "Converged (+Gain)"
        elif c1 == "Correct" and c2 == "Correct":
            trend = "Consistently Correct"
        elif c2 == "Partially Correct":
            trend = "Partial Convergence"
        elif c1 == "Correct" and c2 != "Correct":
            trend = "Regressed in R2"
        else:
            trend = "Persistent Failure"

        row = {
            "Question_ID": qid,
            "Category": q.get("category", ""),
            "Question": q.get("question", ""),
            "Expected_Answer": q.get("answer", ""),
            "Official_URL": q.get("url", ""),
            "Page_Location": q.get("page", ""),
            "Round1_Correctness": c1,
            "Round1_Citation_Accuracy": i1.get("citation_accuracy", "Not Tested"),
            "Round1_Latency": i1.get("latency", ""),
            "Round1_Answer": (i1.get("rag_answer", "") or "").replace("\n", " "),
            "Round2_Correctness": c2,
            "Round2_Citation_Accuracy": i2.get("citation_accuracy", "Not Tested"),
            "Round2_Latency": i2.get("latency", ""),
            "Round2_Answer": (i2.get("rag_answer", "") or "").replace("\n", " "),
            "Round3_Live_HTTP": i3.get("http_status", ""),
            "Round3_Correctness": c3,
            "Round3_Citation_Accuracy": i3.get("citation_accuracy", "Not Tested"),
            "Round3_Latency": i3.get("latency", ""),
            "Round3_Live_Answer": (i3.get("rag_answer", "") or "").replace("\n", " "),
            "Verifier_Status": "Decoupled from Live Route",
            "Convergence_State": trend,
            "Remarks": i2.get("remarks", "")
        }
        writer.writerow(row)

print(f"Wrote CSV to {csv_path} ({csv_path.stat().st_size} bytes)")
