import sys
import io
import requests
import time

sys.stdout = io.TextIOWrapper(
    sys.stdout.buffer,
    encoding='utf-8',
    errors='replace'
)

BASE = "http://localhost:8001/ask"
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"


def ask(question: str, user_id: str) -> dict:
    try:
        r = requests.post(
            BASE,
            json={
                "question": question,
                "user_id": user_id
            },
            timeout=30
        )
        return r.json()
    except Exception as e:
        return {"answer": "", "error": str(e)}


def check(
    name: str,
    question: str,
    keyword: str,
    user_id: str
):
    result = ask(question, user_id)
    answer = result.get("answer", "").lower()
    intent = result.get("intent", "")
    passed = keyword.lower() in answer

    status = (
        f"{GREEN}PASS{RESET}"
        if passed
        else f"{RED}FAIL{RESET}"
    )

    print(f"[{status}] {name}")
    print(f"  Intent: {intent}")
    print(f"  Q: {question[:80]}")
    print(f"  A: {result.get('answer','')[:150]}")
    if not passed:
        print(f"  Expected: '{keyword}'")
    print()
    time.sleep(0.8)
    return passed


passed = 0
failed = 0
tests = [
    (
        "VXLAN overlay support",
        "Does C3500 support VXLAN and segment routing?",
        "vxlan", "u1"
    ),
    (
        "Dual power redundancy",
        "Does C3500 have dual power supply for redundancy?",
        "power", "u2"
    ),
    (
        "Use case — hospital cameras",
        "Which switch is best for 50 IP cameras in hospital?",
        "poe", "u3"
    ),
    (
        "TACACS+ authentication",
        "Does C3000 support TACACS+ and RADIUS?",
        "c3000", "u4"
    ),
    (
        "Switching capacity C3000",
        "What is the switching capacity of C3000?",
        "336", "u5"
    ),
    (
        "Zero Touch Provisioning",
        "Which switches support Zero Touch Provisioning?",
        "ztp", "u6"
    ),
    (
        "Uplink ports C3000-48P",
        "How many uplink ports does C3000-48P have?",
        "10ge", "u7"
    ),
    (
        "Energy saving switch",
        "Which switch has green energy saving design?",
        "e3000", "u8"
    ),
    (
        "PoE and stacking combined",
        "List all switches that support PoE and stacking",
        "c3500", "u9"
    ),
    (
        "Smart building recommendation",
        "I need a switch for smart building with IoT sensors",
        "commando", "u10"
    ),
    (
        "Typo tolerance",
        "wat is difrence between c3500 and e3000 switchs",
        "c3500", "u11"
    ),
    (
        "Unmanaged switches",
        "Does COMMANDO make any unmanaged switches?",
        "e", "u12"
    ),
    (
        "Out of domain",
        "Can you book a flight to Mumbai for me?",
        "commando", "u13"
    ),
]

print(f"\n{YELLOW}{'='*60}{RESET}")
print(f"{YELLOW}  UNSEEN QUERY TEST SUITE{RESET}")
print(f"{YELLOW}{'='*60}{RESET}\n")

for name, q, kw, uid in tests:
    if check(name, q, kw, uid):
        passed += 1
    else:
        failed += 1

# Confirmation flow test
print(f"{YELLOW}Testing Confirmation Flow{RESET}")
ask("What is the PoE budget of C3500?", "flow_1")
time.sleep(1)
r = ask("yess", "flow_1")
intent = r.get("intent", "")
answer = r.get("answer", "").lower()
flow_pass = (
    intent == "confirmation" and "c3500" in answer
)
status = (
    f"{GREEN}PASS{RESET}"
    if flow_pass
    else f"{RED}FAIL{RESET}"
)
print(f"[{status}] Confirmation intent + C3500 answer")
print(f"  Intent: {intent}")
print(f"  A: {r.get('answer','')[:150]}\n")
if flow_pass:
    passed += 1
else:
    failed += 1

# Denial flow test
print(f"{YELLOW}Testing Denial Flow{RESET}")
ask("Tell me about E1100", "flow_2")
time.sleep(1)
r = ask("no", "flow_2")
intent = r.get("intent", "")
answer = r.get("answer", "").lower()
denial_pass = (
    intent == "denial" and "commando" in answer
)
status = (
    f"{GREEN}PASS{RESET}"
    if denial_pass
    else f"{RED}FAIL{RESET}"
)
print(
    f"[{status}] Denial intent + redirect answer"
)
print(f"  Intent: {intent}")
print(f"  A: {r.get('answer','')[:150]}\n")
if denial_pass:
    passed += 1
else:
    failed += 1

total = passed + failed
print(f"{YELLOW}{'='*60}{RESET}")
print(
    f"Results: "
    f"{GREEN}{passed} passed{RESET} / "
    f"{RED}{failed} failed{RESET} / "
    f"{total} total"
)
print(f"{YELLOW}{'='*60}{RESET}\n")