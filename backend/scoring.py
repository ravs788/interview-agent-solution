from __future__ import annotations

import re


def heuristic_score(answer: str) -> int:
    """Very small MVP scoring heuristic (1..5).

    This intentionally stays simple:
    - Longer, structured answers score higher.
    - Presence of concrete signals (examples/metrics/tools) boosts score.
    - Extremely short/vague answers score low.
    """
    a = (answer or "").strip()
    if len(a) < 20:
        return 2
    if len(a) < 60:
        return 3

    score = 3

    if re.search(r"\b(example|for example|e\.g\.)\b", a, flags=re.I):
        score += 1
    if re.search(r"\b(metric|kpi|slo|sli|error budget|latency|throughput)\b", a, flags=re.I):
        score += 1
    if re.search(r"\b(ci|cd|pipeline|contract test|integration test|unit test|e2e|observability)\b", a, flags=re.I):
        score += 1

    return max(1, min(5, score))


def micro_feedback(answer: str) -> str:
    """Generate a deterministic 1-2 sentence feedback without an LLM."""
    score = heuristic_score(answer)
    if score <= 2:
        return "Answer is too high-level. Add a concrete example and explain your decision criteria."
    if score == 3:
        return "Good start. Improve by adding specifics: risks, environments/data, and how you measure outcomes."
    if score == 4:
        return "Strong answer with useful detail. Improve by adding one concrete metric and a trade-off you made."
    return "Excellent depth and specificity. Improve by briefly calling out constraints and how you would validate them."
