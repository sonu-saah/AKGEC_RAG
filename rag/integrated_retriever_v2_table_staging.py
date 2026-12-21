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