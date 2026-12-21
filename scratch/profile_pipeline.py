import json
import os
import re
import sys
import time
import ctypes
from ctypes import wintypes
from pathlib import Path

project_root = Path(r"c:\Projects\AKGEC_RAG")
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "rag"))

from dotenv import load_dotenv
load_dotenv(dotenv_path=project_root / ".env")
from google import genai
import chromadb
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from rag.integrated_retriever_v2_table_staging import IntegratedRetrieverV2, tokenize
from varifier.claim_verifier import verify_answer, get_nli_model

class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ('cb', wintypes.DWORD),
        ('PageFaultCount', wintypes.DWORD),
        ('PeakWorkingSetSize', ctypes.c_size_t),
        ('WorkingSetSize', ctypes.c_size_t),
        ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
        ('QuotaPagedPoolUsage', ctypes.c_size_t),
        ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
        ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
        ('PagefileUsage', ctypes.c_size_t),
        ('PeakPagefileUsage', ctypes.c_size_t),
    ]

def get_ram_mb():
    try:
        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        handle = ctypes.windll.kernel32.GetCurrentProcess()
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return counters.WorkingSetSize / (1024 * 1024)
    except Exception:
        pass
    return 0.0

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)
MODEL_NAME = "gemini-3.5-flash-lite"

test_questions = [
    "What is the full form of AKGEC and where is it located?",
    "What is the complete B.Tech first-year fee for the 2026–27 academic session?",
    "What documents are required from candidates during the B.Tech first-year admission process?",
    "admission ke time kya documents lagenge?",
    "What scholarships are available for B.Tech students based on JEE Main rank?"
]

print("Initializing Retriever and Pre-loading Models...")
t_init_start = time.perf_counter()
retriever = IntegratedRetrieverV2()
t_retriever_init = time.perf_counter() - t_init_start

t_nli_start = time.perf_counter()
get_nli_model()
t_nli_init = time.perf_counter() - t_nli_start

mem_mb = get_ram_mb()
print(f"Retriever Init: {t_retriever_init:.3f}s | NLI Init: {t_nli_init:.3f}s | RAM used: {mem_mb:.1f} MB")
print("=" * 80)

profiling_results = []

for q_idx, question in enumerate(test_questions, start=1):
    is_cold = (q_idx == 1)
    status_label = "COLD START" if is_cold else "WARM"
    print(f"\n[{q_idx}/5] ({status_label}) Testing: '{question}'")
    
    t_total_start = time.perf_counter()
    timings = {}
    
    # 1. Query preprocessing and language handling
    t0 = time.perf_counter()
    expanded = retriever.expand_query(question)
    query_tokens = tokenize(expanded)
    q_lower = question.lower()
    timings["1_query_preprocessing_ms"] = (time.perf_counter() - t0) * 1000
    
    # 2. Query embedding generation
    t0 = time.perf_counter()
    embedding = retriever.model.encode([expanded], normalize_embeddings=True).tolist()
    timings["2_embedding_generation_ms"] = (time.perf_counter() - t0) * 1000
    
    # 3. ChromaDB vector search
    t0 = time.perf_counter()
    vector = retriever.collection.query(query_embeddings=embedding, n_results=80)
    timings["3_chromadb_search_ms"] = (time.perf_counter() - t0) * 1000
    
    # 4. Keyword/BM25 retrieval
    t0 = time.perf_counter()
    bm_scores = retriever.bm25.get_scores(query_tokens)
    timings["4_bm25_retrieval_ms"] = (time.perf_counter() - t0) * 1000
    
    # 5. Hybrid retrieval and result merging
    t0 = time.perf_counter()
    scores = {}
    def add(item, value):
        key = item["id"]
        if key not in scores:
            scores[key] = [0.0, item]
        scores[key][0] += value

    for rank, idx in enumerate(np.argsort(bm_scores)[::-1][:80]):
        if bm_scores[idx] > 0:
            add(retriever.chunks[int(idx)], 2.0 / (60 + rank))

    for rank, chunk_id in enumerate(vector["ids"][0]):
        item = retriever.by_id.get(str(chunk_id))
        if item:
            add(item, 1.0 / (60 + rank))
    timings["5_hybrid_merge_ms"] = (time.perf_counter() - t0) * 1000
    
    # 6. Reranking & filtering
    t0 = time.perf_counter()
    ranked = sorted(scores.values(), key=lambda pair: -pair[0])
    top_k = 5
    results = [pair[1] for pair in ranked[:top_k]]
    timings["6_reranking_ms"] = (time.perf_counter() - t0) * 1000
    
    # 7. Context preparation and prompt construction
    t0 = time.perf_counter()
    context_parts = []
    unique_urls = []
    url_to_number = {}
    for item in results:
        source_url = item.get("source_url", "")
        title = item.get("title", "Unknown")
        if source_url:
            if source_url not in url_to_number:
                unique_urls.append(source_url)
                url_to_number[source_url] = len(unique_urls)
            source_number = url_to_number[source_url]
            citation_label = f"[Source {source_number}]"
        else:
            citation_label = "[Uncited Context]"
        context_parts.append(f"{citation_label}\nTitle: {title}\nURL: {source_url}\nContent: {item['text']}")
    context = "\n\n".join(context_parts)
    
    prompt = f"""You are an official-information assistant for Ajay Kumar Garg Engineering College (AKGEC).
Answer the user's question using ONLY the provided context.
Rules:
1. Do not invent information.
2. If information is missing, clearly say it is not available.
3. Cite supporting context using [Source 1], [Source 2], etc.
4. Give concise and helpful answers.

CONTEXT:
{context}

QUESTION:
{question}

ANSWER:
"""
    timings["7_prompt_construction_ms"] = (time.perf_counter() - t0) * 1000
    
    # 8. LLM API request and response generation
    t0 = time.perf_counter()
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config={"thinking_config": {"thinking_level": "MINIMAL"}}
        )
        answer_text = response.text or "No answer generated."
    except Exception as e:
        answer_text = f"LLM Error: {str(e)}"
    timings["8_llm_api_s"] = (time.perf_counter() - t0)
    
    # 9. Answer verification / NLI
    t0 = time.perf_counter()
    verification = None
    claims_count = 0
    supported_count = 0
    try:
        verification = verify_answer(answer_text, results)
        claims_count = verification.get("total_claims", 0)
        supported_count = verification.get("candidate_supported_claims", 0)
    except Exception as e:
        print(f"Verification error: {e}")
    timings["9_verification_nli_s"] = (time.perf_counter() - t0)
    
    # 10. Citation processing and final formatting
    t0 = time.perf_counter()
    citation_matches = re.findall(r"\[Source\s+(\d+(?:,\s*Source\s+\d+)*)\]", answer_text, flags=re.IGNORECASE)
    import html
    answer_text = html.unescape(answer_text).replace("\\xa0", " ").strip()
    timings["10_citation_formatting_ms"] = (time.perf_counter() - t0) * 1000
    
    total_time_s = time.perf_counter() - t_total_start
    timings["total_response_time_s"] = total_time_s
    
    current_mem_mb = get_ram_mb()
    timings["ram_used_mb"] = current_mem_mb
    timings["claims_evaluated"] = claims_count
    
    retrieval_ms = (timings['1_query_preprocessing_ms'] + timings['2_embedding_generation_ms'] + timings['3_chromadb_search_ms'] + timings['4_bm25_retrieval_ms'] + timings['5_hybrid_merge_ms'] + timings['6_reranking_ms'])
    print(f"  -> Total: {total_time_s:.2f}s | Retrieval: {retrieval_ms/1000:.3f}s | LLM: {timings['8_llm_api_s']:.2f}s | NLI Verifier: {timings['9_verification_nli_s']:.2f}s (Claims: {claims_count}) | RAM: {current_mem_mb:.1f} MB")
    
    profiling_results.append({
        "question": question,
        "is_cold": is_cold,
        "timings": timings,
        "answer_snippet": answer_text[:120].replace("\n", " ")
    })

out_file = project_root / "scratch" / "profiling_data.json"
with open(out_file, "w", encoding="utf-8") as f:
    json.dump(profiling_results, f, indent=2)

print("\nProfiling finished! Saved to scratch/profiling_data.json")
