import subprocess
import time
import urllib.request
import json
import sys
import os
from pathlib import Path

ROOT = Path(r"C:\Projects\AKGEC_RAG")
VENV_PY = ROOT / "venv" / "Scripts" / "python.exe"

print("Starting uvicorn backend.main:app...")
env = os.environ.copy()
env["PYTHONUNBUFFERED"] = "1"

server_proc = subprocess.Popen(
    [str(VENV_PY), "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
    cwd=str(ROOT),
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
    env=env
)

time.sleep(3)
healthy = False
for attempt in range(30):
    try:
        req = urllib.request.Request("http://127.0.0.1:8000/health", method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            if resp.status == 200:
                print("Server is UP and HEALTHY!")
                healthy = True
                break
    except Exception:
        pass
    print(f"Waiting for server... ({attempt+1}/30)")
    time.sleep(2)

if not healthy:
    print("Server failed to become healthy. Server output:")
    try:
        out, _ = server_proc.communicate(timeout=5)
        print(out)
    except Exception as e:
        print("Error reading output:", e)
    server_proc.kill()
    sys.exit(1)

# Now test /chat
print("Testing /chat endpoint with Q001...")
test_req = json.dumps({"question": "Which admission-related forms are listed for all candidates?"}).encode()
req = urllib.request.Request(
    "http://127.0.0.1:8000/chat",
    data=test_req,
    headers={"Content-Type": "application/json"},
    method="POST"
)

t0 = time.time()
with urllib.request.urlopen(req, timeout=60) as resp:
    res = json.loads(resp.read().decode())
    latency = time.time() - t0
    print(f"Chat response received in {latency:.2f}s:")
    print("Answer snippet:", res.get("answer", "")[:200])
    print("Sources:", res.get("sources", []))

# Let's check server stdout
server_proc.terminate()
try:
    server_out, _ = server_proc.communicate(timeout=5)
    print("\n--- Server Log Output ---")
    print(server_out[:1000])
except Exception:
    pass

print("Test complete!")
