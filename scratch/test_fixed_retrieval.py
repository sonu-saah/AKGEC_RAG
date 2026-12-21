import json
import os
import sys
from pathlib import Path

project_root = Path(r"c:\Projects\AKGEC_RAG")
sys.path.insert(0, str(project_root))

from rag.integrated_retriever_v2_table_staging import IntegratedRetrieverV2
retriever = IntegratedRetrieverV2()

queries = [
    "What are the hostel charges mentioned by AKGEC?",
    "What are the transport charges mentioned by AKGEC?",
    "What is the fee structure for B.Tech lateral-entry students?",
    "Which postgraduate programmes are offered by AKGEC?",
    "Which B.Tech branches or specializations are available at AKGEC?",
    "Which holidays are mentioned in the academic calendar?",
    "What placement statistics are published for the latest reported batch?",
    "What laboratory facilities are available on the campus?"
]

for q in queries:
    print("\n" + "="*80)
    print("QUERY:", q)
    chunks = retriever.search(q, top_k=3)
    for idx, c in enumerate(chunks, 1):
        print(f"  [{idx}] ({c.get('id')}) {c.get('section')}: {c.get('text')[:100].replace(chr(10), ' ')}")
