import json
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

# 1. Check questions_data.json
data_file = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\questions_data.json")
with open(data_file, "r", encoding="utf-8") as f:
    questions = json.load(f)

print(f"Total questions in questions_data.json: {len(questions)}")
print("Sample item 0:", json.dumps(questions[0], indent=2))

# 2. Check test_progress.json
progress_file = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\test_progress.json")
if progress_file.exists():
    with open(progress_file, "r", encoding="utf-8") as f:
        prog = json.load(f)
    print(f"\nTotal questions in test_progress.json: {len(prog)}")
    q1 = list(prog.values())[0]
    print("Sample progress item 0 keys:", list(q1.keys()))
    print("Sample progress item 0:", json.dumps({k: v for k, v in q1.items() if k != "rag_answer"}, indent=2))

# 3. Check test_progress_v1_backup.json
backup_file = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\test_progress_v1_backup.json")
if backup_file.exists():
    with open(backup_file, "r", encoding="utf-8") as f:
        prog_v1 = json.load(f)
    print(f"\nTotal questions in test_progress_v1_backup.json: {len(prog_v1)}")
