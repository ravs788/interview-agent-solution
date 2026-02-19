from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.session_state import SessionState


@dataclass(frozen=True)
class SessionSummary:
    session_id: str
    track: str
    turns: int
    avg_score: float | None
    per_bucket: list[dict[str, Any]]
    strengths: list[str]
    improvement_areas: list[str]


def summarize_session(session: SessionState) -> SessionSummary:
    """Create a lightweight summary of the session from stored turn history.

    No LLM usage here; the goal is deterministic and cheap.
    """
    turns = len(session.history)
    if turns == 0:
        avg = None
    else:
        avg = sum(t.score for t in session.history) / turns

    by_bucket: dict[str, list[int]] = {}
    for t in session.history:
        by_bucket.setdefault(t.bucket, []).append(t.score)

    per_bucket = []
    for bucket, scores in by_bucket.items():
        per_bucket.append(
            {
                "bucket": bucket,
                "turns": len(scores),
                "avg_score": round(sum(scores) / len(scores), 2),
            }
        )

    # Simple strengths/improvement extraction
    strengths = []
    improvement = []
    for bucket, scores in sorted(by_bucket.items(), key=lambda x: (sum(x[1]) / len(x[1])), reverse=True):
        avg_b = sum(scores) / len(scores)
        if avg_b >= 4:
            strengths.append(bucket)
        elif avg_b <= 3:
            improvement.append(bucket)

    return SessionSummary(
        session_id=session.session_id,
        track=session.track,
        turns=turns,
        avg_score=(round(avg, 2) if avg is not None else None),
        per_bucket=sorted(per_bucket, key=lambda x: x["bucket"]),
        strengths=strengths[:3],
        improvement_areas=improvement[:3],
    )
