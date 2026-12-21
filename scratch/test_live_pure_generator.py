import json
import os
import sys
from pathlib import Path

project_root = Path(r"c:\Projects\AKGEC_RAG")
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv(dotenv_path=project_root / ".env")

from rag.answer_generator_v2_table_test import AnswerGenerator

generator = AnswerGenerator()

queries = [
    "Which admission-related forms are listed for all candidates?",
    "What is the complete B.Tech first-year fee for the 2026–27 academic session?",
    "Are students with a compartment or Repeat in Theory (RT) eligible for B.Tech admission?"
]

for q in queries:
    print("\n" + "="*80)
    print("QUERY:", q)
    ans, sources = generator.answer(q)
    print("\nANSWER:")
    print(ans)
    print("\nSOURCES:")
    for s in sources:
        print(" -", s)
