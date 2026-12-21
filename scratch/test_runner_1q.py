import sys
from pathlib import Path

ROOT = Path(r"C:\Projects\AKGEC_RAG")
sys.path.insert(0, str(ROOT))

import scratch.run_live_api_benchmark as runner

# Temporarily test with 1 question
original_questions = runner.questions
runner.questions = original_questions[:1]

print("Testing live API runner on Q001...")
runner.main()
print("Single question test finished successfully!")
