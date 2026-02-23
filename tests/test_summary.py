from backend.session_state import SessionState, Turn
from backend.summary import summarize_session


def test_summary_empty_session():
    session = SessionState(session_id="s", track="t")
    s = summarize_session(session)
    assert s.turns == 0
    assert s.avg_score is None
    assert s.per_bucket == []


def test_summary_per_bucket_and_strengths():
    session = SessionState(session_id="s", track="t")
    session.history = [
        Turn(
            turn_id=1,
            timestamp_utc="2026-01-01T00:00:00Z",
            bucket="b1",
            question="q1",
            answer="a1",
            score=5,
            feedback="fb",
        ),
        Turn(
            turn_id=2,
            timestamp_utc="2026-01-01T00:00:01Z",
            bucket="b2",
            question="q2",
            answer="a2",
            score=2,
            feedback="fb",
        ),
    ]

    s = summarize_session(session)
    assert s.turns == 2
    assert s.avg_score == 3.5
    buckets = {x["bucket"]: x for x in s.per_bucket}
    assert buckets["b1"]["avg_score"] == 5.0
    assert buckets["b2"]["avg_score"] == 2.0
    assert "b1" in s.strengths
    assert "b2" in s.improvement_areas
