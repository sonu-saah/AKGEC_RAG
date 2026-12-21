import json
import sys
from pathlib import Path

project_root = Path(r"c:\Projects\AKGEC_RAG")
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "rag"))

from rag.integrated_retriever_v2_table_staging import IntegratedRetrieverV2

retriever = IntegratedRetrieverV2()

test_questions = [
    "What is the complete B.Tech first-year fee for the 2026–27 academic session?",
    "Are students with a compartment or Repeat in Theory (RT) eligible for B.Tech admission?",
    "What should a student do if the migration certificate is unavailable at admission?",
    "What is the approved intake for the different B.Tech branches?",
    "Who are the key institutional leaders mentioned in the official information?"
]

print("=" * 80)
for q in test_questions:
    print(f"\nQUERY: {q}")
    results = retriever.search(q, top_k=3)
    print(f"Results returned: {len(results)}")
    for i, r in enumerate(results, 1):
        title = r.get("title", "")
        sec = r.get("section", "")
        cid = r.get("id", "")
        score = r.get("retrieval_score", 0.0)
        text_snippet = r.get("text", "")[:130].replace("\n", " ")
        print(f"  [{i}] ({cid} | Score: {score}) Sec: '{sec}' | Snippet: {text_snippet}")
