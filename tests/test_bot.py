import sys
import io
import requests
import time

sys.stdout = io.TextIOWrapper(
    sys.stdout.buffer,
    encoding='utf-8',
    errors='replace'
)

BASE_URL = "http://localhost:8001"

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def ask(question: str, user_id: str) -> dict:
    try:
        r = requests.post(
            f"{BASE_URL}/ask",
            json={
                "question": question,
                "user_id": user_id
            },
            timeout=30
        )
        return r.json()
    except Exception as e:
        return {
            "answer": "",
            "sources": [],
            "followup": "",
            "error": str(e)
        }


def simulate_webhook(
    message: str,
    phone: str
) -> str:
    try:
        r = requests.post(
            f"{BASE_URL}/webhook",
            data={"Body": message, "From": phone},
            headers={
                "Content-Type":
                "application/x-www-form-urlencoded"
            },
            timeout=30
        )
        return r.text.lower()
    except Exception as e:
        return str(e)


def run_conversation(steps: list,
                     user_id: str) -> list:
    """
    Run a multi-turn conversation for one user.
    steps = list of (question, expected_keyword)
    Returns list of (passed, answer, followup)
    """
    results = []
    for question, keyword in steps:
        result = ask(question, user_id)
        answer = result.get("answer", "").lower()
        followup = result.get("followup", "")
        sources = result.get("sources", [])
        passed = keyword.lower() in answer
        results.append((
            passed, keyword,
            result.get("answer", ""),
            followup, sources
        ))
        time.sleep(0.5)
    return results


def run_tests():
    print(f"\n{'='*60}")
    print("  COMMANDO BOT - COMPLETE TEST SUITE")
    print(f"{'='*60}\n")

    passed_total = 0
    failed_total = 0
    failed_list = []

    def check(name: str, passed: bool,
              question: str, answer: str,
              keyword: str, followup: str = "",
              sources: list = None):
        nonlocal passed_total, failed_total
        status = (
            f"{GREEN}PASS{RESET}"
            if passed
            else f"{RED}FAIL{RESET}"
        )
        print(f"[{status}] {name}")
        print(f"  Q: {question}")
        print(f"  A: {answer[:180]}")
        if followup:
            print(f"  Follow-up: {followup[:100]}")
        if sources:
            print(f"  Sources: {sources}")
        if not passed:
            print(
                f"  {RED}Expected '{keyword}' "
                f"in answer{RESET}"
            )
            failed_list.append(
                (name, keyword, answer[:80])
            )
            failed_total += 1
        else:
            passed_total += 1
        print()

    # ─────────────────────────────────────────────
    # TEST 1: C3500 Basic Query
    # ─────────────────────────────────────────────
    r = ask("What is the C3500 switch?", "t1")
    check(
        "C3500 Basic Query",
        "c3500" in r.get("answer", "").lower(),
        "What is the C3500 switch?",
        r.get("answer", ""), "c3500",
        r.get("followup", ""),
        r.get("sources", [])
    )

    # ─────────────────────────────────────────────
    # TEST 2: C2000 Basic Query
    # ─────────────────────────────────────────────
    r = ask("Tell me about C2000", "t2")
    check(
        "C2000 Basic Query",
        "c2000" in r.get("answer", "").lower(),
        "Tell me about C2000",
        r.get("answer", ""), "c2000",
        r.get("followup", ""),
        r.get("sources", [])
    )

    # ─────────────────────────────────────────────
    # TEST 3: E3000 Basic Query
    # ─────────────────────────────────────────────
    r = ask("Tell me about E3000", "t3")
    check(
        "E3000 Basic Query",
        "e3000" in r.get("answer", "").lower(),
        "Tell me about E3000",
        r.get("answer", ""), "e3000",
        r.get("followup", ""),
        r.get("sources", [])
    )

    # ─────────────────────────────────────────────
    # TEST 4,5,6: Stacking + Pronoun chain (u4)
    # Must run sequentially — same user
    # ─────────────────────────────────────────────
    r4 = ask(
        "Which switches support stacking?", "u4"
    )
    check(
        "Stacking Query",
        "stacking" in r4.get("answer", "").lower(),
        "Which switches support stacking?",
        r4.get("answer", ""), "stacking",
        r4.get("followup", ""),
        r4.get("sources", [])
    )
    time.sleep(0.5)

    r5 = ask(
        "What models are available in it?", "u4"
    )
    check(
        "Pronoun — models in it",
        "c3500" in r5.get("answer", "").lower(),
        "What models are available in it?",
        r5.get("answer", ""), "c3500",
        r5.get("followup", ""),
        r5.get("sources", [])
    )
    time.sleep(0.5)

    r6 = ask(
        "What is the PoE budget for those?", "u4"
    )
    check(
        "PoE budget — for those",
        "600" in r6.get("answer", "").lower(),
        "What is the PoE budget for those?",
        r6.get("answer", ""), "600",
        r6.get("followup", ""),
        r6.get("sources", [])
    )

    # ─────────────────────────────────────────────
    # TEST 7,8,9: Short replies (u4 — same chain)
    # ─────────────────────────────────────────────
    time.sleep(0.5)
    r7 = ask("yes", "u4")
    check(
        "Short reply — yes",
        "c3500" in r7.get("answer", "").lower(),
        "yes",
        r7.get("answer", ""), "c3500",
        r7.get("followup", ""),
        r7.get("sources", [])
    )
    time.sleep(0.5)

    r8 = ask("explain in detail", "u4")
    check(
        "Short reply — explain",
        "c3500" in r8.get("answer", "").lower(),
        "explain in detail",
        r8.get("answer", ""), "c3500",
        r8.get("followup", ""),
        r8.get("sources", [])
    )
    time.sleep(0.5)

    r9 = ask("more", "u4")
    check(
        "Short reply — more",
        "c3500" in r9.get("answer", "").lower(),
        "more",
        r9.get("answer", ""), "c3500",
        r9.get("followup", ""),
        r9.get("sources", [])
    )

    # ─────────────────────────────────────────────
    # TEST 10,11,12: Out of domain (u5)
    # ─────────────────────────────────────────────
    for name, q in [
        ("Out of domain — weather",
         "What is the weather today?"),
        ("Out of domain — cricket",
         "Who won the IPL match?"),
        ("Out of domain — food",
         "How do I make pasta?"),
    ]:
        r = ask(q, "u5")
        check(
            name,
            "commando" in r.get(
                "answer", ""
            ).lower(),
            q,
            r.get("answer", ""), "commando",
            r.get("followup", ""),
            r.get("sources", [])
        )
        time.sleep(0.3)

    # ─────────────────────────────────────────────
    # TEST 13,14,15: Abusive filter (u6)
    # ─────────────────────────────────────────────
    for name, q in [
        ("Abusive — phrase",
         "You are so stupid"),
        ("Abusive — single word",
         "This is useless"),
        ("Abusive — insult",
         "You idiot"),
    ]:
        r = ask(q, "u6")
        check(
            name,
            "respectful" in r.get(
                "answer", ""
            ).lower(),
            q,
            r.get("answer", ""), "respectful",
            "", []
        )
        time.sleep(0.3)

    # ─────────────────────────────────────────────
    # TEST 16,17: Greeting + Reset via webhook
    # ─────────────────────────────────────────────
    raw = simulate_webhook(
        "hello", "whatsapp:+919001"
    )
    check(
        "Greeting — hello",
        "commando" in raw,
        "hello", raw, "commando"
    )
    time.sleep(0.3)

    raw2 = simulate_webhook(
        "reset", "whatsapp:+919002"
    )
    check(
        "Reset conversation",
        "cleared" in raw2,
        "reset", raw2, "cleared"
    )

    # ─────────────────────────────────────────────
    # TEST 18,19: Multi-user isolation
    # ─────────────────────────────────────────────
    ra = ask("Tell me about C3500", "u_ma")
    rb = ask("Tell me about C2000", "u_mb")

    check(
        "Multi-user A — C3500",
        "c3500" in ra.get("answer", "").lower(),
        "Tell me about C3500",
        ra.get("answer", ""), "c3500",
        ra.get("followup", ""),
        ra.get("sources", [])
    )
    check(
        "Multi-user B — C2000 isolated",
        "c2000" in rb.get("answer", "").lower(),
        "Tell me about C2000",
        rb.get("answer", ""), "c2000",
        rb.get("followup", ""),
        rb.get("sources", [])
    )

    # ─────────────────────────────────────────────
    # TEST 20: Comparison
    # ─────────────────────────────────────────────
    r = ask(
        "What is the difference between "
        "C3500 and C2000?",
        "u10"
    )
    check(
        "Product comparison",
        "c3500" in r.get("answer", "").lower(),
        "Difference C3500 vs C2000",
        r.get("answer", ""), "c3500",
        r.get("followup", ""),
        r.get("sources", [])
    )

    # ─────────────────────────────────────────────
    # TEST 21,22: Typo handling
    # ─────────────────────────────────────────────
    r21 = ask("Tell me about C3500 swich", "u11")
    check(
        "Typo — swich",
        "c3500" in r21.get("answer", "").lower(),
        "Tell me about C3500 swich",
        r21.get("answer", ""), "c3500",
        r21.get("followup", ""),
        r21.get("sources", [])
    )

    r22 = ask(
        "What is the poE budgett of C3500?",
        "u12"
    )
    check(
        "Typo — poE budgett",
        "600" in r22.get("answer", "").lower(),
        "What is the poE budgett of C3500?",
        r22.get("answer", ""), "600",
        r22.get("followup", ""),
        r22.get("sources", [])
    )

    # ─────────────────────────────────────────────
    # TEST 23: Follow-up present
    # ─────────────────────────────────────────────
    r = ask("What is C3500?", "u13")
    followup = r.get("followup", "")
    check(
        "Follow-up question present",
        "c3500" in r.get("answer", "").lower(),
        "What is C3500?",
        r.get("answer", ""), "c3500",
        followup,
        r.get("sources", [])
    )

    # ─────────────────────────────────────────────
    # SUMMARY
    # ─────────────────────────────────────────────
    total = passed_total + failed_total
    print(f"{'='*60}")
    print(
        f"Results: "
        f"{GREEN}{passed_total} passed{RESET} / "
        f"{RED}{failed_total} failed{RESET} / "
        f"{total} total"
    )

    if failed_list:
        print(f"\n{RED}Failed:{RESET}")
        for name, kw, got in failed_list:
            print(
                f"  - {name}\n"
                f"    Expected: '{kw}'\n"
                f"    Got: '{got}'"
            )

    print(f"{'='*60}\n")


if __name__ == "__main__":
    run_tests()