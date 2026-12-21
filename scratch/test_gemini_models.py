import time
import os
from google import genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

print("Testing gemini-3.1-flash-lite with retry...")
for i in range(5):
    try:
        t0 = time.time()
        resp = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents="Say 'OK' if you are online."
        )
        print(f"Attempt {i+1} succeeded in {time.time()-t0:.2f}s: {resp.text.strip()}")
        break
    except Exception as e:
        print(f"Attempt {i+1} failed: {e}")
        time.sleep(3)
