import json
import statistics
import time
from collections import Counter
from pathlib import Path

from app.agent.agent import Decision, ollama_decide

CASES = Path("evaluation/actions.jsonl")


def evaluate(cases: list[dict], decide=ollama_decide) -> dict:
    total, correct, seconds, wrong = Counter(), Counter(), [], []
    for case in cases:
        messages = [*case["history"], {"role": "user", "content": case["message"]}]
        start = time.perf_counter()
        try:
            actual = Decision.model_validate_json(decide(messages)).action
        except ValueError:
            actual = "invalid"
        seconds.append(time.perf_counter() - start)
        total[case["expected"]] += 1
        if actual == case["expected"]:
            correct[case["expected"]] += 1
        else:
            wrong.append((case["message"], case["expected"], actual))
    return {"total": total, "correct": correct, "seconds": seconds, "wrong": wrong}


def main() -> None:
    cases = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line.strip()]
    result = evaluate(cases)
    for action, count in result["total"].items():
        print(f"{action:14} {result['correct'][action]}/{count}")
    right = sum(result["correct"].values())
    print(f"\nTool selection accuracy: {right}/{len(cases)} = {right / len(cases):.2f}")
    print(f"Median decision time: {statistics.median(result['seconds']):.1f} s "
          f"(slowest {max(result['seconds']):.1f} s)")
    for message, expected, actual in result["wrong"]:
        print(f"WRONG: {message!r} expected {expected}, got {actual}")


if __name__ == "__main__":
    main()
