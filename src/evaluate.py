from src.assistant import MusicAssistant
from src.main import setup_logging

CASES = [
    {"query": "I need something to lift weights to at the gym", "expect_mood": "intense"},
    {"query": "chill music for studying for my exam", "expect_genre": "lofi"},
    {"query": "sad songs after a breakup", "expect_genre": "blues"},
    {"query": "romantic dinner date", "expect_genre": "r&b"},
    {"query": "help me fall asleep", "expect_genre": "classical"},
    {"query": "party with friends tonight", "expect_genre": "edm"},
    {"query": "long night drive on the highway", "expect_genre": "synthwave"},
    {"query": "happy pop", "expect_genre": "pop"},
    {"query": "", "expect_error": True},
    {"query": "12345", "expect_error": True},
    {"query": "asdfgh qwerty", "expect_error": True},
    {"query": "x" * 400, "expect_error": True},
]


def check(case: dict, result: dict) -> bool:
    if case.get("expect_error"):
        return not result["ok"]
    if not result["ok"]:
        return False
    top = result["recommendations"][0][0]
    if "expect_genre" in case:
        return top["genre"] == case["expect_genre"]
    return top["mood"] == case["expect_mood"]


def run(assistant: MusicAssistant, label: str) -> None:
    print(f"=== {label} ===")
    print(f"{'Query':<48} {'Top pick':<22} {'Conf':>5}  Result")
    passed, confidences = 0, []
    for case in CASES:
        result = assistant.ask(case["query"])
        ok = check(case, result)
        passed += ok
        top = result["recommendations"][0][0]["title"] if result["ok"] else "(rejected)"
        if result["ok"]:
            confidences.append(result["confidence"])
        shown = case["query"] if len(case["query"]) <= 45 else case["query"][:42] + "..."
        print(f"{repr(shown):<48} {top:<22} {result['confidence']:>5.2f}  {'PASS' if ok else 'FAIL'}")
    avg = sum(confidences) / len(confidences) if confidences else 0.0
    print(f"Summary: {passed}/{len(CASES)} passed, average confidence {avg:.2f}\n")


def main() -> None:
    setup_logging()
    run(MusicAssistant(knowledge_path=None), "Baseline (no retrieval)")
    run(MusicAssistant(), "VibeFinder 2.0 (RAG)")


if __name__ == "__main__":
    main()
