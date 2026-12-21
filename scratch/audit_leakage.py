import re
from pathlib import Path

files = [
    Path("rag/integrated_retriever_v2_table_staging.py"),
    Path("rag/answer_generator_v2_table_test.py"),
    Path("backend/main.py")
]

for f in files:
    print("\n" + "="*80)
    print("FILE:", f)
    text = f.read_text(encoding="utf-8")
    
    # Find hardcoded chunk IDs
    chunk_ids = re.findall(r'["\'](v2_\d+_\d+_\d+_\d+|fee_v2_\d+|staging_\w+)["\']', text)
    print("Hardcoded chunk IDs:", set(chunk_ids))
    
    # Find hardcoded specific text strings inside logic
    specific_texts = re.findall(r'in\s+item\.get\([\'"]text[\'"].*?\).*?["\'](.*?)["\']', text)
    print("Specific text checks:", specific_texts)
    
    # Check for query overrides
    overrides = re.findall(r'retrieval_query\s*=.*', text)
    print("Query overrides:", overrides)
