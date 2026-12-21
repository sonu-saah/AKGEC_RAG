import traceback
import sys
from pathlib import Path

ROOT = Path(r"C:\Projects\AKGEC_RAG")
sys.path.insert(0, str(ROOT))

try:
    from rag.answer_generator_v2_table_test import AnswerGenerator
    print("Initializing AnswerGenerator...")
    g = AnswerGenerator()
    print("Testing answer()...")
    ans, srcs = g.answer("Which admission-related forms are listed for all candidates?")
    print("Success!")
    print("Answer:", ans[:100])
    print("Sources:", srcs[:3])
except Exception as e:
    print("Caught Exception:")
    traceback.print_exc()
