import json
import os
import re
import sys
from pathlib import Path

project_root = Path(r"c:\Projects\AKGEC_RAG")
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "rag"))

from dotenv import load_dotenv
load_dotenv(dotenv_path=project_root / ".env")
from google import genai

from rag.integrated_retriever_v2_table_staging import IntegratedRetrieverV2
from rag.answer_generator_v2_table_test import AnswerGenerator

generator = AnswerGenerator()

# Test queries directly through generator.answer WITHOUT structured_answer interception
test_qs = [
    "Which admission-related forms are listed for all candidates?",
    "Which undertaking forms are required from all candidates?",
    "How many photocopies of the UPTAC allotment letter are required?",
    "How many photocopies of the student's Aadhaar card are required?",
    "Which Class 10 documents are required during admission?",
    "Which Class 12 document is required during admission?",
    "What is the complete B.Tech first-year fee for the 2026–27 academic session?",
    "Are students with a compartment or Repeat in Theory (RT) eligible for B.Tech admission?",
    "What should a student do if the migration certificate is unavailable at admission?"
]

print("=" * 80)
for q in test_qs:
    print(f"\nTEST QUESTION: {q}")
    # Force pure RAG by passing through answer logic without structured_answer
    # We can inspect what retriever.search(q) returns:
    retrieved = generator.retriever.search(q, top_k=6)
    print(f"Top 2 chunks retrieved:")
    for idx, c in enumerate(retrieved[:2], 1):
        print(f"  [{idx}] ({c.get('id')}) {c.get('section')}: {c.get('text')[:100].replace(chr(10), ' ')}")
