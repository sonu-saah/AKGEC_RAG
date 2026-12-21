import urllib.request
import json

try:
    with urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=3) as resp:
        print("Status code:", resp.status)
        data = json.loads(resp.read().decode())
        print("Response:", data)
except Exception as e:
    print("Server NOT running:", e)
