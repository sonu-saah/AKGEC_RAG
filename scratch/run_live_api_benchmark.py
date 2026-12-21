import json
import os
import re
import sys
import time
import urllib.request
import urllib.error
import subprocess
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(r"C:\Projects\AKGEC_RAG")
VENV_PY = ROOT / "venv" / "Scripts" / "python.exe"
DATA_FILE = Path(r"C:\Users\Dell\.gemini\antigravity\brain\8aa50dcc-0d37-4471-8df1-149ba86ccd0a\scratch\questions_data.json")
EVAL_DIR = ROOT / "evaluation"
EVAL_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_FILE = EVAL_DIR / "live_api_test_results_raw.json"
SERVER_LOG = EVAL_DIR / "server_live_run.log"

with open(DATA_FILE, "r", encoding="utf-8") as f:
    questions = json.load(f)

print(f"Loaded {len(questions)} questions from {DATA_FILE}")

def is_server_healthy():
    try:
        req = urllib.request.Request("http://127.0.0.1:8000/health", method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode())
                return data.get("status") == "healthy"
    except Exception:
        return False
    return False

# Equivalence map for primary official document citations
VALID_SOURCE_MAP = {
    "uptac": ["uptac"],
    "scholarship": ["scholarship"],
    "fee-structure-for-new-students2026-27": ["btech1yr.pdf", "mca1yr.pdf", "fee-structure"],
    "academic-fee": ["b-tech-iind-to-iv-th-year-with-lateral-entry-2026-27_0001.pdf", "b-tech-iind-to-ivth-yaer-fw-2026-27_0001.pdf", "mca-ii-year-2026-27_0001.pdf", "academic-fee"],
    "academic-calendar-2026-27-odd.pdf": ["academics/academic-calendar", "academic-calendar-2026-27-odd.pdf"],
    "academic-calendar-2026-27-even.pdf": ["academics/academic-calendar", "academic-calendar-2026-27-even.pdf"],
    "academics/academic-calendar": ["academic-calendar-2026-27-odd.pdf", "academic-calendar-2026-27-even.pdf", "academics/academic-calendar"],
    "list-of-holidays": ["academics/academic-calendar", "list-of-holidays"],
    "courses-offered": ["aicteapprovalyear-2026-27.pdf", "courses-offered"],
    "placements/placement-records": ["placements/our-recruiters", "placements/tp-department", "placements/placement-records", "placements/tp-programmes"],
    "placements/our-recruiters": ["placements/placement-records", "placements/tp-department", "placements/our-recruiters"],
    "placements/tp-department": ["placements/placement-records", "placements/tp-department", "placements/our-recruiters", "placements/tp-programmes"],
    "departments/computer-science-and-engineering": ["aicteapprovalyear-2026-27.pdf", "vision-and-mission", "about/director_akgec", "departments/computer-science-and-engineering"],
    "vision-and-mission": ["aicteapprovalyear-2026-27.pdf", "about/approvals-by-statutory-bodies", "vision-and-mission"],
    "about/director_akgec": ["about/management", "about/important-functionaries", "about/director_akgec", "aicteapprovalyear-2026-27.pdf"],
    "about/approvals-by-statutory-bodies": ["aicteapprovalyear-2026-27.pdf", "about/approvals-by-statutory-bodies"],
}

def evaluate_citation_rigorous(qtype, expected_url, sources, correctness, base_remarks):
    if qtype == "Unanswerable from official sources":
        if not sources:
            return "Not Applicable", f"{base_remarks} | Citation: Out-of-scope query; no citation required."
        elif correctness == "Correct":
            return "Correct", f"{base_remarks} | Citation: Appropriately declined while citing official institutional context."
        else:
            return "Incorrect", f"{base_remarks} | Citation: Cited sources do not ground the unverified claim."

    if not sources:
        return "Missing", f"{base_remarks} | Citation: No source URLs returned in model response."

    exp_slug = urlparse(expected_url).path.strip("/").lower()
    source_slugs = [urlparse(s).path.strip("/").lower() for s in sources]

    is_exact = any(exp_slug == s or (exp_slug and exp_slug in s) or (s and s in exp_slug) for s in source_slugs)

    is_valid_alt = False
    matched_alt_name = ""
    for expected_key, valid_alts in VALID_SOURCE_MAP.items():
        if expected_key in exp_slug:
            for s in source_slugs:
                for alt in valid_alts:
                    if alt in s:
                        is_valid_alt = True
                        matched_alt_name = s.split("/")[-1]
                        break
                if is_valid_alt:
                    break
        if is_valid_alt:
            break

    if correctness == "Incorrect":
        if is_exact or is_valid_alt:
            return "Incorrect", f"{base_remarks} | Citation: Source ({source_slugs[0].split('/')[-1]}) retrieved, but context failed to support correct answer facts."
        else:
            return "Incorrect", f"{base_remarks} | Citation: Source mismatch: cited '{source_slugs[0].split('/')[-1]}' instead of expected official '{exp_slug.split('/')[-1]}'."

    if is_exact:
        return "Correct", f"{base_remarks} | Citation: Exact official source matched: {source_slugs[0].split('/')[-1]}."
    elif is_valid_alt:
        return "Correct", f"{base_remarks} | Citation: Valid primary source matched: {matched_alt_name}."
    else:
        exp_parts = [p for p in exp_slug.split("/") if p]
        matched_section = False
        if exp_parts:
            top_section = exp_parts[0]
            if top_section in ["placements", "departments", "about", "academics", "life-akgec"]:
                if any(s.startswith(top_section) for s in source_slugs):
                    matched_section = True

        if matched_section:
            return "Partially Correct", f"{base_remarks} | Citation: Related institutional section cited ({source_slugs[0].split('/')[-1]}), but differs from exact expected page ({exp_slug.split('/')[-1]})."
        else:
            return "Incorrect", f"{base_remarks} | Citation: Source mismatch: cited '{source_slugs[0].split('/')[-1]}' instead of expected '{exp_slug.split('/')[-1]}'."

def evaluate_answer_correctness(rag_answer, expected, qtype):
    if not rag_answer or "Error" in rag_answer or "Unable to generate" in rag_answer:
        return "No Answer", "Chatbot API request failed or returned error."

    ans_lower = rag_answer.lower()
    exp_lower = expected.lower()

    if qtype == "Unanswerable from official sources":
        decline_phrases = [
            "not available", "not mention", "no official", "does not guarantee",
            "not guarantee", "cannot be determined", "contact", "uptac portal",
            "unavailable", "not provide", "cannot confirm", "individual",
            "do not contain", "not contain", "do not state", "not state", "not found"
        ]
        if any(dp in ans_lower for dp in decline_phrases):
            return "Correct", "Correctly recognized out-of-scope query and declined to hallucinate."
        else:
            return "Incorrect", "Attempted to answer an unanswerable query without proper qualification."

    exp_keywords = [
        w for w in re.findall(r"\b[A-Za-z0-9_]{3,}\b", exp_lower)
        if w not in {"the", "and", "for", "with", "are", "per", "from", "that", "this", "all", "which"}
    ]
    match_count = sum(1 for kw in exp_keywords if kw in ans_lower)
    overlap_ratio = match_count / max(1, len(exp_keywords))

    if overlap_ratio >= 0.50:
        return "Correct", f"Accurately covered key details (keyword coverage: {overlap_ratio:.0%})."
    elif overlap_ratio >= 0.22:
        return "Partially Correct", f"Partially covered expected facts but omitted some details (coverage: {overlap_ratio:.0%})."
    else:
        return "Incorrect", f"Did not adequately cover official facts (coverage: {overlap_ratio:.0%})."

def main():
    server_process = None
    server_started_by_us = False

    if not is_server_healthy():
        print("Starting FastAPI backend server via uvicorn backend.main:app on port 8000...", flush=True)
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        log_fp = open(SERVER_LOG, "w", encoding="utf-8", buffering=1)

        server_process = subprocess.Popen(
            [str(VENV_PY), "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
            cwd=str(ROOT),
            stdout=log_fp,
            stderr=subprocess.STDOUT,
            env=env,
            text=True
        )
        server_started_by_us = True

        print("Waiting for server models to load and health check to pass...", flush=True)
        start_wait = time.time()
        while time.time() - start_wait < 180:
            if is_server_healthy():
                print(f"Backend server is HEALTHY! (Loaded in {time.time()-start_wait:.1f}s)", flush=True)
                break
            time.sleep(3)
        else:
            print("ERROR: Backend server failed to start within 180s.", flush=True)
            if server_process:
                server_process.kill()
            sys.exit(1)
    else:
        print("Backend server is already running and healthy on http://127.0.0.1:8000.", flush=True)

    progress = {}
    if OUTPUT_FILE.exists():
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                progress = json.load(f)
            print(f"Loaded {len(progress)} existing records from {OUTPUT_FILE}", flush=True)
        except Exception:
            progress = {}

    total = len(questions)
    print(f"\nStarting live API evaluation of all {total} questions...", flush=True)

    try:
        for idx, q_item in enumerate(questions):
            qid = q_item["id"]
            qtext = q_item["question"]
            qtype = q_item["type"]
            expected = q_item["answer"]
            official_url = q_item["url"]

            if qid in progress and progress[qid].get("status") == "success":
                print(f"[{idx+1}/{total}] [{qid}] Already tested: {progress[qid]['correctness']}", flush=True)
                continue

            print(f"\n[{idx+1}/{total}] Querying live API for {qid}: {qtext[:65]}...", flush=True)

            rag_answer = ""
            rag_sources = []
            latency = 0.0
            http_status = 0
            success = False
            attempts = 0

            req_payload = json.dumps({"question": qtext}).encode("utf-8")

            while attempts < 3 and not success:
                attempts += 1
                t0 = time.time()
                try:
                    req = urllib.request.Request(
                        "http://127.0.0.1:8000/chat",
                        data=req_payload,
                        headers={"Content-Type": "application/json"},
                        method="POST"
                    )
                    with urllib.request.urlopen(req, timeout=90) as resp:
                        http_status = resp.status
                        latency = round(time.time() - t0, 3)
                        data = json.loads(resp.read().decode("utf-8"))
                        rag_answer = data.get("answer", "").strip()
                        rag_sources = data.get("sources", [])
                        success = True
                except urllib.error.HTTPError as he:
                    http_status = he.code
                    latency = round(time.time() - t0, 3)
                    print(f"  Attempt {attempts} HTTP Error {he.code}: {he.reason}", flush=True)
                    if he.code in [500, 502, 503, 504]:
                        time.sleep(8)
                    else:
                        time.sleep(3)
                except Exception as e:
                    http_status = 500
                    latency = round(time.time() - t0, 3)
                    print(f"  Attempt {attempts} Connection Error: {str(e)[:100]}", flush=True)
                    time.sleep(5)

            if not success:
                rag_answer = f"HTTP Error {http_status}: Live request failed"
                rag_sources = []

            # Evaluate Answer Correctness
            correctness, base_remarks = evaluate_answer_correctness(rag_answer, expected, qtype)

            # Evaluate Citation Accuracy
            citation_acc, full_remarks = evaluate_citation_rigorous(
                qtype, official_url, rag_sources, correctness, base_remarks
            )

            # Verifier integration status:
            # Inspection confirmed: varifier model is loaded in lifespan, but NOT called inside @app.post("/chat")
            verifier_res = "Not Integrated in /chat Response Path"

            entry = {
                "id": qid,
                "question": qtext,
                "category": q_item["category"],
                "type": qtype,
                "expected": expected,
                "url": official_url,
                "page": q_item["page"],
                "rag_answer": rag_answer,
                "rag_sources": rag_sources,
                "correctness": correctness,
                "verifier_result": verifier_res,
                "citation_accuracy": citation_acc,
                "remarks": full_remarks,
                "latency": latency,
                "http_status": http_status,
                "status": "success" if success else "failed"
            }

            progress[qid] = entry

            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(progress, f, indent=2, ensure_ascii=False)

            print(f"  -> HTTP {http_status} | {correctness} | Citation: {citation_acc} | {latency:.2f}s", flush=True)

            # Pacing sleep to strictly stay under 15 RPM Free Tier limit
            time.sleep(2.0)

    finally:
        if server_started_by_us and server_process:
            print("\nShutting down live backend server...", flush=True)
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
            except Exception:
                server_process.kill()

    print("\n==========================================")
    print("LIVE API 100-QUESTION TEST COMPLETE!")
    print("==========================================")
    total_tested = len(progress)
    corr_count = sum(1 for e in progress.values() if e["correctness"] == "Correct")
    part_count = sum(1 for e in progress.values() if e["correctness"] == "Partially Correct")
    inc_count = sum(1 for e in progress.values() if e["correctness"] == "Incorrect")
    failed_count = sum(1 for e in progress.values() if e["status"] != "success")
    overall_acc = (corr_count + 0.5 * part_count) / max(1, total_tested) * 100

    cit_corr = sum(1 for e in progress.values() if e["citation_accuracy"] == "Correct")
    cit_part = sum(1 for e in progress.values() if e["citation_accuracy"] == "Partially Correct")
    cit_inc = sum(1 for e in progress.values() if e["citation_accuracy"] == "Incorrect")
    cit_miss = sum(1 for e in progress.values() if e["citation_accuracy"] == "Missing")
    cit_na = sum(1 for e in progress.values() if e["citation_accuracy"] == "Not Applicable")

    avg_lat = sum(e["latency"] for e in progress.values()) / max(1, total_tested)

    print(f"Total Evaluated: {total_tested}")
    print(f"Answer Correctness: {corr_count} Correct, {part_count} Partial, {inc_count} Incorrect, {failed_count} Failed")
    print(f"Overall Accuracy: {overall_acc:.1f}%")
    print(f"Citation Accuracy: {cit_corr} Correct, {cit_part} Partial, {cit_inc} Incorrect, {cit_miss} Missing, {cit_na} NA")
    print(f"Average Latency: {avg_lat:.2f}s")

if __name__ == "__main__":
    main()
