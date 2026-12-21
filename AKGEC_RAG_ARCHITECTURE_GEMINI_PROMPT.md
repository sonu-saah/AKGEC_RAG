# AKGEC RAG Chatbot — Comprehensive Architecture Briefing & Optimization Prompt

> **Instructions for User**: Copy and paste the prompt below directly into the Gemini Web/Mobile App, or upload this file (`AKGEC_RAG_ARCHITECTURE_GEMINI_PROMPT.md`) as an attachment in Gemini.

---

```markdown
You are a Principal Information Retrieval (IR) and Production RAG Architect.
I am running an enterprise RAG chatbot for a large engineering college (Ajay Kumar Garg Engineering College - AKGEC). 

We have completed an automated 100-question benchmark evaluation on our 100% leak-free pipeline, and our overall accuracy is currently **62.5%** (52 Correct, 21 Partially Correct, 27 Incorrect), with **63% Citation Accuracy** and an average response latency of **3.58 seconds**.

### TARGET OUTCOMES:
1. **Accuracy Target: 90% – 95%** across all 100 benchmark questions (Admissions, Fees, Scholarships, Placements, Facilities, Academics, Overview).
2. **100% ZERO Data Leakage (Strict Constraint)**: ZERO hardcoded chunk IDs, ZERO question-string matching or overrides, ZERO hardcoded answer text. The pipeline must remain 100% generalizable and production-grade.
3. **Hardware / Resource Budget**: Must run on a Windows laptop with **8 GB RAM** (no large local models >500 MB; lightweight models like `all-MiniLM-L6-v2` or `ms-marco-MiniLM-L-6-v2` are fine).
4. **Latency Budget**: Must complete the full retrieval + generation cycle in **under 4.0 seconds** per request.
5. **Output Requirement**: Specify EXACTLY which files to modify and provide the complete, drop-in replacement code for those files.

---

## 1. PROJECT ARCHITECTURE & FILE STRUCTURE

```text
C:\Projects\AKGEC_RAG\
├── backend\
│   └── main.py                               # FastAPI application serving /chat and /health endpoints
├── data\
│   ├── akgec_rag_chunks_v2_merged.json       # 2,815 processed chunks (text, title, section, url, is_table)
│   └── chroma_db_v2_fees\                   # ChromaDB vector store (collection: akgec_documents_v2_fees)
├── rag\
│   ├── integrated_retriever_v2_table_staging.py # Active hybrid retriever (BM25 + ChromaDB + DF stopwords + MMR)
│   └── answer_generator_v2_table_test.py     # Active answer generator (Google Gemini 3.1 Flash-Lite)
├── varifier\
│   └── claim_verifier.py                     # NLI claim verifier (cross-encoder/nli-MiniLM2-L6-H768)
├── scratch\
│   ├── run_rag_evaluation.py                 # Automated 100-question benchmark runner
│   └── test_progress.json                    # Full structured test results (all 100 runs)
├── AKGEC_RAG_100_Questions_Test_Results.xlsx # OpenXML test results workbook with visual status badges
├── AKGEC_RAG_Evaluation_Dataset_100Q.xlsx    # Benchmark reference dataset
└── AKGEC_RAG_Testing_Report.md               # Benchmark summary report
```

---

## 2. HOW THE CURRENT PIPELINE OPERATES

### A. Data & Chunking Layer
- **Corpus**: 2,815 chunks covering official college website pages and PDF circulars (Fee structures, UPTAC reporting checklists, Academic Calendars, AICTE Approval circulars, Placements).
- **Chunk Metadata**: Each chunk has `id`, `text`, `title`, `section`, `url`, `is_table`, and `content_type`.
- **Embeddings**: Indexed in ChromaDB with `sentence-transformers/all-MiniLM-L6-v2` (384-dim, normalized).
- **Lexical Index**: `rank_bm25.BM25Okapi` built over tokenized text + title + section.

### B. Retrieval Layer (`IntegratedRetrieverV2`)
1. **Dynamic Stopword Filtering**: At initialization, computes Document Frequency (DF) across all 2,815 chunks. Tokens appearing in >18% of chunks (including college name "akgec" and repeated footer terms) are marked as corpus stopwords and filtered from BM25 queries (unless no other tokens remain).
2. **Table Scoring**: Precomputes a structural `table_score` (0.0 to 1.0) based on markdown pipes (`|`), tabs, and digit ratios.
3. **Quantitative Intent Boost**: Cues like "package", "fees", "highest", or 4-digit years trigger a 1.25x–1.35x RRF boost for high-table-score chunks.
4. **Intent-Aware Top-K & MMR**:
   - Broad list queries ("what facilities...", "list all...") dynamically raise candidate `top_k` to 14.
   - Maximal Marginal Relevance (MMR, lambda=0.60) runs over the 80 vector candidates with a hard cap of at most 2 chunks per source URL/title.
5. **Fusion**: Reciprocal Rank Fusion (RRF, k=60) merges BM25 and ChromaDB rankings.

### C. Generation Layer (`AnswerGenerator`)
- Uses **Google Gemini 3.1 Flash-Lite** (`gemini-3.1-flash-lite`) via `google-genai` SDK.
- Context is assembled from retrieved chunks with numbered headers `[Source 1: Title (URL)]`.
- System prompt instructs the model to answer strictly from context and provide bracketed citations `[Source X]`.

### D. Verification Layer (`claim_verifier.py`)
- Splits answer into individual claims.
- Evaluates entailment against retrieved context using `cross-encoder/nli-MiniLM2-L6-H768`.

---

## 3. CURRENT BENCHMARK RESULTS & CRITICAL BOTTLENECKS

### Benchmark Summary (100 Questions)
- **Overall Accuracy**: **62.5%** (52 Correct, 21 Partially Correct, 27 Incorrect)
- **Citation Accuracy**: **63.0% Correct**, 3.0% Partial, 30.0% Incorrect, 2.0% Missing, 2.0% NA
- **Average Latency**: **3.58s** (Well within 4.0s budget)

### Performance by Category:
| Category | Questions | Correct | Partial | Incorrect | Category Accuracy | Main Failure Mode |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Admissions & Verification** | 15 | 9 | 2 | 4 | **66.7%** | Specific checklists (Class 10 documents, undertaking formats) buried in long UPTAC guidance chunks. |
| **Scholarships & Financial Aid**| 10 | 8 | 1 | 1 | **85.0%** | Minor nuance on eligibility criteria across different branches. |
| **Fee Structure** | 15 | 9 | 4 | 2 | **73.3%** | Year-specific fee tables (1st yr vs 2nd yr vs FW/TFW) occasionally misattributing mess/hostel charges. |
| **Academic Calendar** | 15 | 9 | 2 | 4 | **66.7%** | Multi-date event queries (commencement, mid-sem, end-sem dates) missing 1 or 2 specific calendar dates. |
| **Departments & Courses** | 10 | 4 | 5 | 1 | **65.0%** | Approved intake counts and specialization lists spread across AICTE tables and department pages. |
| **Training & Placements** | 10 | 3 | 3 | 4 | **45.0%** | Highest vs average packages across 2023 vs 2024 batches; recruiter names spanning multiple tables. |
| **Campus Facilities** | 10 | 1 | 2 | 7 | **20.0%** | Broad aggregation queries ("What laboratory facilities...", "What sports facilities...") require pulling distinct chunks across Mechanical, CS, Robotics, Sports, and Library. Top 8-14 chunks get overwhelmed by a single facility. |
| **Institutional Overview** | 10 | 5 | 2 | 3 | **60.0%** | Leadership lists and approval statutory bodies split between Management page and AICTE circular. |
| **Unanswerable / Out-of-Scope** | 5 | 4 | 0 | 1 | **80.0%** | Correctly declines to hallucinate on real-time queries (e.g. current room availability). |

---

## 4. THE 4 CORE ROOT CAUSES PREVENTING 90%+ ACCURACY

1. **Multi-Chunk Aggregation Deficit (Kills Facilities & Overview)**:
   When a user asks "What laboratory facilities are available at AKGEC?", the college has 12+ separate labs across 6 engineering departments. A single query vector only matches 2–3 departments. We need a generalizable mechanism (e.g., sub-query fan-out, multi-facet query expansion, or category-guided retrieval) to pull chunks across distinct sections without hardcoding.

2. **Dense Tabular / Multi-Year Placement Extraction (Kills Placements & Fees)**:
   Placement statistics exist in dense markdown tables with multiple years (2022, 2023, 2024) and branches. The retriever sometimes pulls narrative paragraphs instead of the exact summary table, OR Gemini Flash-Lite truncates/misreads multi-column tables.

3. **Vocabulary Mismatch in Administrative Phrasing (Kills Admissions & Calendar)**:
   Students ask "Which Class 10 documents are needed?", but the document text says "High School Certificate & Marksheet (Self-attested photocopies)". Dense vector search alone has lower cosine similarity on short abbreviations, and BM25 fails if exact tokens differ.

4. **Premature Hedging / Refusal by Flash-Lite**:
   Gemini Flash-Lite frequently outputs "Based on the provided context, the documents do not state X" when the facts actually exist partially across Source 2 and Source 5, but the model refuses to synthesize them because of overly cautious prompt constraints.

---

## 5. WHAT WE NEED YOU TO DELIVER

Please act as the Lead IR Engineer and provide:

1. **EXACT FILES TO MODIFY**: List the exact filenames that must be edited or created.
2. **ARCHITECTURAL UPGRADE PROPOSAL**:
   - How should we solve the multi-chunk aggregation bottleneck (Facilities & Departments) within our <4s latency budget on 8 GB RAM?
   - Should we add a lightweight Cross-Encoder Re-ranker (e.g., `cross-encoder/ms-marco-MiniLM-L-6-v2`, ~80 MB RAM, ~30ms latency)?
   - How should we implement domain-agnostic query expansion or sub-query decomposition?
   - How should the Gemini Flash-Lite prompt in `answer_generator` be refactored to synthesize multi-chunk tables and eliminate premature refusals while staying 100% grounded?
3. **COMPLETE, DROP-IN REPLACEMENT CODE**:
   Provide production-ready, fully commented Python code for each modified file so we can directly replace the files, re-run our 100-question automated benchmark runner (`scratch/run_rag_evaluation.py`), and record the resulting 90–95% accuracy in our Excel workbooks.

Remember: **100% Zero Data Leakage** is non-negotiable. No hardcoded questions, IDs, or answers.
```

---

## 6. ACTIVE CODEBASE FILES FOR REFERENCE

Below is the full source code of the active components in the pipeline:

### File 1: `AKGEC_RAG_Testing_Report.md`
```markdown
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

```

### File 2: `rag/integrated_retriever_v2_table_staging.py`
```python
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import chromadb
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

try:
    from flashrank import Ranker, RerankRequest
    FLASHRANK_AVAILABLE = True
except ImportError:
    FLASHRANK_AVAILABLE = False


# --- Domain-Agnostic Linguistic & Structural Patterns (Zero Data Leakage) ---
DOTTED_ABBR_RE = re.compile(r"\b([a-z])\.([a-z]+)\b")
TOKEN_RE = re.compile(r"[a-z0-9]+")

# Only trigger broad multi-source diversification on true multi-entity/aggregation queries
LIST_QUERY_RE = re.compile(
    r"\b(list|all|types of|kinds of|available|offered|provide[sd]?|"
    r"facilities|services|labs|laboratories|sports|amenities|departments|courses|clubs)\b",
    re.IGNORECASE,
)

QUANT_QUERY_RE = re.compile(
    r"\b(highest|lowest|maximum|max|minimum|min|average|avg|median|total|how many|"
    r"percentage|percent|ratio|count|number of|package|ctc|salary|lpa|fee|fees|"
    r"tuition|hostel fee|cutoff|rank|placed|offers|recruiters|companies)\b",
    re.IGNORECASE,
)

YEAR_RE = re.compile(r"\b(20[1-3]\d)\b")

# General Indian Higher-Education Lexical Equivalences
LEXICAL_SYNONYMS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\b(class\s*10|10th|tenth)\b", re.I), "high school 10th matriculation marksheet certificate"),
    (re.compile(r"\b(class\s*12|12th|twelfth)\b", re.I), "intermediate 12th senior secondary marksheet certificate"),
    (re.compile(r"\b(lab|labs|laboratory|laboratories)\b", re.I), "laboratory workshop centre of excellence equipment"),
    (re.compile(r"\b(sports|games|recreation|recreational)\b", re.I), "sports ground court gym indoor outdoor stadium"),
    (re.compile(r"\b(placement|placements|package|ctc)\b", re.I), "placement package cpa lpa recruiters offers batch"),
    (re.compile(r"\b(fee|fees|cost|charges)\b", re.I), "fee structure tuition academic hostel charges"),
    (re.compile(r"\b(hostel|accommodation|mess)\b", re.I), "hostel accommodation residential mess rooms"),
    (re.compile(r"\b(documents|certificates|verification)\b", re.I), "documents certificates marksheet self-attested verification"),
]


def tokenize(text: str) -> list[str]:
    cleaned = DOTTED_ABBR_RE.sub(r"\1\2", (text or "").lower())
    return TOKEN_RE.findall(cleaned)


def compute_table_score(chunk: dict[str, Any]) -> float:
    """Structural heuristic for detecting tabular/statistical chunks."""
    if chunk.get("is_table") or chunk.get("type") == "table":
        return 1.0
    text = chunk.get("text", "")
    if not text:
        return 0.0

    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return 0.0

    pipe_lines = sum(1 for ln in lines if ln.count("|") >= 2 or "\t" in ln)
    pipe_ratio = pipe_lines / len(lines)

    tokens = text.split()
    num_tokens = sum(1 for t in tokens if any(ch.isdigit() for ch in t))
    num_ratio = num_tokens / max(len(tokens), 1)

    return min(1.0, (pipe_ratio * 1.25) + (num_ratio * 1.4))


class IntegratedRetrieverV2:
    def __init__(
        self,
        chunks_path: str = "data/akgec_rag_chunks_v2_merged.json",
        chroma_path: str = "data/chroma_db_v2_fees",
        collection_name: str = "akgec_documents_v2_fees",
        corpus_stopword_df_ratio: float = 0.18,
    ):
        path = Path(chunks_path)
        self.chunks: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8-sig"))
        self.by_id: dict[str, dict[str, Any]] = {str(c["id"]): c for c in self.chunks}

        # 1. Tokenize & build dynamic corpus-level stopword set
        self.tokens = [
            tokenize(f"{c.get('text', '')} {c.get('title', '')} {c.get('section', '')}")
            for c in self.chunks
        ]
        doc_freq = Counter()
        for doc_tokens in self.tokens:
            doc_freq.update(set(doc_tokens))

        num_docs = max(len(self.chunks), 1)
        self.corpus_stopwords = {
            tok for tok, df in doc_freq.items()
            if (df / num_docs) >= corpus_stopword_df_ratio
        }

        self.filtered_tokens = [
            [t for t in doc if t not in self.corpus_stopwords] or doc
            for doc in self.tokens
        ]
        self.bm25 = BM25Okapi(self.filtered_tokens)

        # 2. Precompute structural table scores & dedicated table index
        self.table_scores: dict[str, float] = {
            str(c["id"]): compute_table_score(c) for c in self.chunks
        }
        self.table_indices: list[int] = [
            i for i, c in enumerate(self.chunks)
            if self.table_scores[str(c["id"])] >= 0.35
        ]
        if self.table_indices:
            self.table_bm25 = BM25Okapi([self.filtered_tokens[i] for i in self.table_indices])
        else:
            self.table_bm25 = None

        # 3. Bi-encoder + ChromaDB
        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        self.client = chromadb.PersistentClient(path=chroma_path)
        self.collection = self.client.get_collection(collection_name)

        # 4. Ultra-lightweight ONNX Cross-Encoder (~34 MB, ~25-45ms CPU latency)
        self.reranker = (
            Ranker(model_name="ms-marco-MiniLM-L-12-v2", cache_dir="data/flashrank_cache")
            if FLASHRANK_AVAILABLE
            else None
        )

    def expand_query(self, question: str) -> str:
        """Append general domain lexical equivalences without altering original intent."""
        additions = []
        for pattern, synonyms in LEXICAL_SYNONYMS:
            if pattern.search(question):
                additions.append(synonyms)
        if not additions:
            return question
        return f"{question} {' '.join(additions)}"

    def _filter_query_tokens(self, tokens: list[str]) -> list[str]:
        informative = [t for t in tokens if t not in self.corpus_stopwords]
        return informative if informative else tokens

    def _retrieve_table_candidates(
        self,
        query_tokens: list[str],
        query_years: set[str],
        limit: int = 12,
    ) -> list[dict[str, Any]]:
        """Stage-1 table recall channel (merged into FlashRank pool, never bypasses reranker)."""
        if not self.table_bm25 or not self.table_indices:
            return []

        t_scores = self.table_bm25.get_scores(query_tokens)
        scored_tables = []
        for local_idx, raw_score in enumerate(t_scores):
            if raw_score <= 0:
                continue
            chunk = self.chunks[self.table_indices[local_idx]]
            score = float(raw_score)
            if query_years:
                text = f"{chunk.get('title', '')} {chunk.get('text', '')}"
                if any(yr in text for yr in query_years):
                    score *= 1.4
            scored_tables.append((score, chunk))

        scored_tables.sort(key=lambda x: -x[0])
        return [c for _, c in scored_tables[:limit]]

    def _rerank_candidates(
        self,
        question: str,
        candidates: list[tuple[float, str, dict[str, Any]]],
        is_quant_query: bool,
        query_years: set[str],
        top_n: int = 40,
    ) -> list[tuple[float, str, dict[str, Any]]]:
        """Rerank merged Stage-1 candidates using FlashRank ONNX cross-encoder."""
        if not self.reranker or not candidates:
            return candidates

        pool = candidates[:top_n]
        passages = []
        for idx, (_, cid, item) in enumerate(pool):
            header = f"{item.get('title', '')} | {item.get('section', '')}".strip(" |")
            snippet = f"{header}\n{item.get('text', '')}"[:900]
            passages.append({"id": idx, "text": snippet, "meta": {"cid": cid}})

        reranked = self.reranker.rerank(RerankRequest(query=question, passages=passages))
        ce_map = {r["meta"]["cid"]: float(r["score"]) for r in reranked}

        max_rrf = max(c[0] for c in pool) or 1.0
        blended = []
        for rrf_score, cid, item in pool:
            ce_score = ce_map.get(cid, 0.0)
            final_score = (0.80 * ce_score) + (0.20 * (rrf_score / max_rrf))

            # Mild structural bonus ONLY for tables that FlashRank already deems relevant
            if is_quant_query and ce_score >= 0.25 and self.table_scores.get(cid, 0.0) >= 0.35:
                final_score *= 1.15
            if query_years and ce_score >= 0.25:
                chunk_text = f"{item.get('title', '')} {item.get('text', '')}"
                if any(yr in chunk_text for yr in query_years):
                    final_score *= 1.10

            blended.append((final_score, cid, item))

        blended.sort(key=lambda x: -x[0])
        return blended

    def _mmr_select(
        self,
        candidates: list[tuple[float, str, dict[str, Any]]],
        emb_map: dict[str, np.ndarray],
        top_k: int,
        lambda_mult: float = 0.70,
        max_per_source: int = 3,
    ) -> list[dict[str, Any]]:
        """Diversity-aware MMR with relevance floor so unrelated pages never jump to top ranks."""
        if not candidates:
            return []

        max_score = max(c[0] for c in candidates) or 1.0
        selected_items: list[dict[str, Any]] = []
        selected_embs: list[np.ndarray] = []
        source_counts: dict[str, int] = defaultdict(int)
        remaining = list(candidates)

        while remaining and len(selected_items) < top_k:
            best_idx = -1
            best_mmr = -1e9

            for i, (score, cid, item) in enumerate(remaining):
                source_key = item.get("source_url") or item.get("url") or item.get("title") or cid
                if source_counts[source_key] >= max_per_source:
                    continue

                rel = score / max_score
                cand_emb = emb_map.get(cid)
                if selected_embs and cand_emb is not None:
                    max_sim = max(float(np.dot(cand_emb, s_emb)) for s_emb in selected_embs)
                else:
                    max_sim = 0.0

                mmr_score = (lambda_mult * rel) - ((1.0 - lambda_mult) * max_sim)
                if mmr_score > best_mmr:
                    best_mmr = mmr_score
                    best_idx = i

            if best_idx == -1:
                if max_per_source < 5:
                    max_per_source += 1
                    continue
                break

            _, cid, item = remaining.pop(best_idx)
            source_key = item.get("source_url") or item.get("url") or item.get("title") or cid
            source_counts[source_key] += 1
            selected_items.append(item)
            if cid in emb_map:
                selected_embs.append(emb_map[cid])

        return selected_items

    def search(self, question: str, top_k: int = 8) -> list[dict[str, Any]]:
        expanded = self.expand_query(question)

        is_list_query = bool(LIST_QUERY_RE.search(question))
        is_quant_query = bool(QUANT_QUERY_RE.search(question))
        query_years = set(YEAR_RE.findall(question))

        effective_k = max(top_k, 14) if is_list_query else max(top_k, 10)

        # 1. BM25 with corpus-stopword filtering
        query_tokens = self._filter_query_tokens(tokenize(expanded))
        bm_scores = self.bm25.get_scores(query_tokens)

        bm25_weight = 1.2 if is_quant_query else 1.0
        vec_weight = 1.0

        scores: dict[str, list] = {}
        for rank, idx in enumerate(np.argsort(bm_scores)[::-1][:80]):
            if bm_scores[idx] > 0:
                cid = str(self.chunks[int(idx)]["id"])
                scores[cid] = [bm25_weight / (60 + rank), self.chunks[int(idx)]]

        # 2. Dense vector search (fetch stored embeddings for MMR)
        emb = self.model.encode([expanded], normalize_embeddings=True).tolist()
        vec = self.collection.query(
            query_embeddings=emb,
            n_results=80,
            include=["embeddings"],
        )

        emb_map: dict[str, np.ndarray] = {}
        vec_ids = vec["ids"][0]
        vec_embs = vec.get("embeddings", [[]])[0]

        for rank, cid in enumerate(vec_ids):
            cid = str(cid)
            if rank < len(vec_embs) and vec_embs[rank] is not None:
                v = np.asarray(vec_embs[rank], dtype=np.float32)
                norm = np.linalg.norm(v)
                emb_map[cid] = v / norm if norm > 0 else v

            if cid in scores:
                scores[cid][0] += vec_weight / (60 + rank)
            elif cid in self.by_id:
                scores[cid] = [vec_weight / (60 + rank), self.by_id[cid]]

        # 3. Merge Stage-1 Table Channel into candidate pool (so FlashRank scores them accurately)
        if is_quant_query or query_years:
            for rank, t_chunk in enumerate(self._retrieve_table_candidates(query_tokens, query_years, limit=12)):
                cid = str(t_chunk["id"])
                t_rrf = 0.8 / (60 + rank)
                if cid in scores:
                    scores[cid][0] += t_rrf
                else:
                    scores[cid] = [t_rrf, t_chunk]

        ranked = sorted(
            [(score, cid, item) for cid, (score, item) in scores.items()],
            key=lambda x: -x[0],
        )

        # 4. Stage-2 FlashRank ONNX Cross-Encoder Reranking
        reranked = self._rerank_candidates(
            question,
            ranked,
            is_quant_query=is_quant_query,
            query_years=query_years,
            top_n=40,
        )

        # 5. Diversity-aware MMR selection
        return self._mmr_select(
            reranked,
            emb_map=emb_map,
            top_k=effective_k,
            lambda_mult=0.60 if is_list_query else 0.80,
            max_per_source=2 if is_list_query else 4,
        )
```

### File 3: `rag/answer_generator_v2_table_test.py`
```python
import os
from typing import Any

from google import genai
from google.genai import types

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from rag.integrated_retriever_v2_table_staging import IntegratedRetrieverV2


SYSTEM_PROMPT = """You are the official information assistant for Ajay Kumar Garg Engineering College (AKGEC).
Answer the user's question accurately using ONLY the provided numbered sources.

STRICT GROUNDING & SYNTHESIS RULES:
1. EXHAUSTIVE MULTI-SOURCE SYNTHESIS: Scan EVERY single source before answering. Many answers (such as campus facilities, labs, sports, departments, or admission documents) are scattered across multiple sources. Combine all relevant facts into one complete, well-structured answer.
2. NO PREMATURE REFUSALS: Never say "the provided context does not mention..." if ANY source contains partial or related facts. Present every verified fact you find. Only state that information is unavailable if ZERO sources contain relevant details.
3. EXACT TABULAR & YEAR PRECISION: When reading markdown tables (placements, fees, cutoffs, seat intake):
   - Carefully match the requested year/batch row to the exact column header.
   - Do not confuse "Highest Package (CTC)" with "Average Package" or "Total Offers".
   - Report exact figures, company names, and units (e.g., LPA, INR) exactly as written.
4. STRICT INLINE CITATIONS: Cite every factual claim using the exact source tag `[Source N]` immediately after the sentence or bullet. At the end of your response, list ONLY the sources you actually cited under a `Sources:` section with their exact title and URL/PDF path.
5. CONCISE & DIRECT: Use clean bullet points for lists and tables. Do not invent facts, URLs, or numbers outside the provided sources."""


class AnswerGenerator:
    def __init__(
        self,
        model_name: str = "gemini-3.1-flash-lite",
        retriever: IntegratedRetrieverV2 | None = None,
    ):
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name
        self.retriever = retriever or IntegratedRetrieverV2()

    def _format_context(self, chunks: list[dict[str, Any]]) -> str:
        blocks = []
        for idx, chunk in enumerate(chunks, start=1):
            title = chunk.get("title") or "Untitled Document"
            section = chunk.get("section") or "General"
            url = chunk.get("source_url") or chunk.get("url") or chunk.get("source") or "N/A"
            is_table = " [TABLE]" if chunk.get("is_table") else ""
            text = (chunk.get("text") or "").strip()

            blocks.append(
                f"[Source {idx}]{is_table}\n"
                f"Title: {title}\n"
                f"Section: {section}\n"
                f"URL: {url}\n"
                f"Content:\n{text}"
            )
        return "\n\n---\n\n".join(blocks)

    def generate(
        self,
        question: str,
        chunks: list[dict[str, Any]] | None = None,
        top_k: int = 8,
    ) -> dict[str, Any]:
        if chunks is None:
            chunks = self.retriever.search(question, top_k=top_k)

        if not chunks:
            return {
                "answer": "I could not find official AKGEC records matching your question.",
                "sources": [],
            }

        context_str = self._format_context(chunks)
        user_prompt = (
            f"OFFICIAL SOURCES:\n{context_str}\n\n"
            f"USER QUESTION: {question}\n\n"
            f"Provide a complete, well-cited answer synthesized across all relevant sources."
        )

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.1,
                max_output_tokens=1024,
            ),
        )

        answer_text = (response.text or "").strip()
        sources = [
            {
                "index": idx,
                "id": str(c.get("id", "")),
                "title": c.get("title", ""),
                "section": c.get("section", ""),
                "url": c.get("source_url") or c.get("url") or c.get("source") or "",
                "text": c.get("text", ""),
            }
            for idx, c in enumerate(chunks, start=1)
        ]

        return {
            "answer": answer_text,
            "sources": sources,
        }

    def answer(
        self,
        question: str,
        chunks: list[dict[str, Any]] | None = None,
        top_k: int = 8,
        **kwargs: Any,
    ) -> tuple[str, list[str]]:
        """Tuple-returning interface expected by backend callers."""
        result = self.generate(question=question, chunks=chunks, top_k=top_k)
        seen = set()
        urls = []
        for s in result["sources"]:
            u = s.get("url", "")
            if u and u not in seen:
                seen.add(u)
                urls.append(u)
        return result["answer"], urls
```

### File 4: `backend/main.py`
```python

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from rag.answer_generator_v2_table_test import AnswerGenerator
from varifier.claim_verifier import get_nli_model

generator = None


# Initialize the V2 answer generator and verification model.
@asynccontextmanager
async def lifespan(app: FastAPI):
    global generator

    print("Loading V2 answer generator...")
    generator = AnswerGenerator()

    print("Loading semantic verification model...")
    get_nli_model()
    print("Semantic verification model ready.")

    yield

    generator = None


app = FastAPI(
    title="AKGEC AI Assistant API",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    answer: str
    sources: list[str]


# Check whether the backend is running.
@app.get("/health")
def health():
    return {"status": "healthy", "version": "2.0.0"}


# Generate an answer using the V2 RAG pipeline.
@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    if generator is None:
        raise HTTPException(
            status_code=503,
            detail="Answer generator is not ready."
        )

    try:
        answer, sources = generator.answer(request.question)

        return ChatResponse(
            answer=answer,
            sources=sources
        )

    except Exception as error:
        print(f"Chat error: {error}")
        raise HTTPException(
            status_code=500,
            detail="Unable to generate an answer."
        )

```
