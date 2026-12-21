import pandas as pd
from pathlib import Path

ROOT = Path(r"C:\Projects\AKGEC_RAG")
excel_path = ROOT / "evaluation" / "backups" / "AKGEC_RAG_100_Questions_Test_Results_ORIGINAL_BACKUP.xlsx"
df = pd.read_excel(excel_path)

print("Sample Remarks from Original Excel:")
for i in range(15):
    row = df.iloc[i]
    print(f"[{row['Question ID']}] Correctness: {row['Answer Correctness']} | Verifier: {row['Verifier Result']} | Citation: {row['Citation Accuracy']}")
    print(f"  Remarks: {row['Remarks']}")

print("\n--- Check how remarks are structured across all 100 rows ---")
remarks = df['Remarks'].dropna().tolist()
has_coverage_keyword = sum(1 for r in remarks if "keyword coverage" in str(r).lower() or "coverage:" in str(r).lower())
has_exact_match = sum(1 for r in remarks if "exact" in str(r).lower())
has_sem_match = sum(1 for r in remarks if "semantic" in str(r).lower())
has_supported = sum(1 for r in remarks if "supported" in str(r).lower())

print(f"Remarks mentioning 'keyword coverage' or 'coverage:': {has_coverage_keyword}")
print(f"Remarks mentioning 'supported': {has_supported}")

# Show value distributions
print("\nUnique values in Verifier Result:")
print(df['Verifier Result'].value_counts())
