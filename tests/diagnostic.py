import requests
import time

BASE = "http://localhost:8001"
uid = "diag_001"

questions = [
    "Which switches support stacking?",
    "What models are available in it?",
    "What is the PoE budget for those?",
]

for q in questions:
    try:
        r = requests.post(
            f"{BASE}/ask",
            json={"question": q, "user_id": uid},
            timeout=60
        )
        print(f"Status: {r.status_code}")
        print(f"Raw response: {r.text[:200]}")
        
        if r.status_code == 200:
            data = r.json()
            print(f"Q: {q}")
            print(f"A: {data.get('answer','')[:150]}")
            print(f"Sources: {data.get('sources',[])}")
        print()
        time.sleep(2)
        
    except requests.exceptions.Timeout:
        print(f"TIMEOUT for: {q}")
    except Exception as e:
        print(f"ERROR: {e}")
    print("-"*40)