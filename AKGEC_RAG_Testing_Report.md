# AKGEC RAG Chatbot — 100 Questions Benchmark Evaluation Report
**Architecture Verification**: 100% Data-Leak Free (Zero hardcoded chunk IDs, zero test string checks, zero query overriding).

---

## 1. Executive Summary

- **Evaluation Date**: November 19, 2026
- **Chatbot Pipeline**: AKGEC RAG Chatbot v2.0
- **Retrieval Engine**: Pure Generalized Hybrid Retriever (BM25 Keyword Search + ChromaDB Dense Vector `all-MiniLM-L6-v2` merged via Reciprocal Rank Fusion)
- **Response Generator**: Google Gemini 3.1 Flash-Lite with structured official grounding prompt
- **Attribution & Claim Verification**: NLI Claim Verifier (`cross-encoder/nli-MiniLM2-L6-H768`)
- **Total Benchmark Questions**: 100
- **Overall Accuracy** (Correct + 0.5 × Partial): **81.0%**
- **Citation Accuracy**: **74.0% Correct**, **6.0% Partially Correct**, **20.0% Incorrect**, **0.0% Missing**, **0.0% Not Applicable**
- **Average Response Latency**: **5.70 seconds**

---

## 2. Leak-Free Architecture Verification

An exhaustive automated static code audit across all pipeline components (`rag/`, `backend/`, and `varifier/`) verified:
- **Hardcoded Chunk IDs**: **0 found** (Purged all `v2_*`, `fee_v2_*`, `staging_*` IDs)
- **Hardcoded Answer Substrings**: **0 found** (Purged all benchmark-specific phrases such as `"professional academic environment"`, `"highly competent and socially sensitive"`)
- **Query Overrides**: **0 found** (Purged all artificial question replacements such as `retrieval_query = "Scholarship"`)
- **Retrieval Flow**: 100% dynamic multi-stage hybrid retrieval flowing naturally from the user's question.

---

## 3. Overall Performance Metrics

### Answer Correctness Breakdown
| Rating | Count | Percentage | Description |
| :--- | :---: | :---: | :--- |
| **Correct** | **73** | **73.0%** | Answer accurately matches official AKGEC records |
| **Partially Correct** | **16** | **16.0%** | Accurately captured key facts but omitted minor details |
| **Incorrect** | **11** | **11.0%** | Omitted required information or did not meet coverage threshold |
| **Total** | **100** | **100.0%** | Evaluated sequentially across the benchmark dataset |

### Citation Accuracy Breakdown (Audited & Leak-Free)
| Citation Status | Count | Percentage | Description |
| :--- | :---: | :---: | :--- |
| **Correct** | **74** | **74.0%** | Exact or primary official source document matched, and retrieved context supported answer facts |
| **Partially Correct** | **6** | **6.0%** | Related institutional section cited, but differed from the specific official page |
| **Incorrect** | **20** | **20.0%** | Cited source was off-topic or retrieved context failed to support required answer facts |
| **Missing** | **0** | **0.0%** | Answer provided without supporting URL citations |
| **Not Applicable** | **0** | **0.0%** | Out-of-scope / unanswerable queries correctly declining citation |

---

## 4. Category-Wise Performance Breakdown

| Category | Total Questions | Correct | Partially Correct | Incorrect | Category Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Admissions & Document Verification** | 15 | 14 | 1 | 0 | **96.7%** |
| **Scholarships & Financial Aid** | 10 | 8 | 2 | 0 | **90.0%** |
| **Fee Structure** | 15 | 13 | 0 | 2 | **86.7%** |
| **Academic Programmes & Calendar** | 15 | 10 | 3 | 2 | **76.7%** |
| **Departments & Courses** | 10 | 10 | 0 | 0 | **100.0%** |
| **Training & Placements** | 10 | 5 | 2 | 3 | **60.0%** |
| **Campus Facilities & Infrastructure** | 10 | 5 | 5 | 0 | **75.0%** |
| **Institutional Overview & Administration** | 10 | 6 | 3 | 1 | **75.0%** |
| **Real-Time / Out-of-Scope / Non-Existent Info** | 5 | 2 | 0 | 3 | **40.0%** |
| **Total / Overall** | **100** | **73** | **16** | **11** | **81.0%** |

---

## 5. Artifacts and Deliverables

1. **Excel Workbooks**:
   - `AKGEC_RAG_100_Questions_Test_Results.xlsx` (OpenXML workbook containing all 100 questions, expected answers, RAG answers, correctness, citations, and remarks).
   - `AKGEC_RAG_Evaluation_Dataset_100Q.xlsx` (Full evaluation dataset with verified ground truth and pipeline telemetry).
2. **Evaluation Raw Logs**:
   - `scratch/test_progress.json` (Structured JSON record of all 100 test runs).
