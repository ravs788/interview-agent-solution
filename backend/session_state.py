from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import uuid


@dataclass
class Turn:
    """A single question/answer exchange within a session."""

    turn_id: int
    timestamp_utc: str
    bucket: str
    question: str
    answer: str
    score: int
    feedback: str


@dataclass
class SessionState:
    """In-memory session state for an interview run.

    MVP scope:
    - Keep state in-process only (lost on restart)
    - Track asked counts per bucket to drive bucket progression
    """

    session_id: str
    track: str
    round: int = 1

    current_bucket: str = "fundamentals"
    asked_in_bucket: int = 0

    last_question: str | None = None
    history: list[Turn] = field(default_factory=list)

    asked_questions: set[str] = field(default_factory=set)
    coverage: dict[str, dict[str, Any]] = field(default_factory=dict)


class InMemorySessionStore:
    """Simple session store for local development."""

    def __init__(self) -> None:
        self._sessions: dict[str, SessionState] = {}

    def create(self, track: str) -> SessionState:
        session_id = str(uuid.uuid4())
        session = SessionState(session_id=session_id, track=track)
        self._sessions[session_id] = session
        return session

    def get(self, session_id: str) -> SessionState:
        session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"Unknown session_id: {session_id}")
        return session

    def delete(self, session_id: str) -> None:
        if session_id not in self._sessions:
            raise KeyError(f"Unknown session_id: {session_id}")
        del self._sessions[session_id]

    def append_turn(
        self,
        session_id: str,
        *,
        bucket: str,
        question: str,
        answer: str,
        score: int,
        feedback: str,
    ) -> Turn:
        session = self.get(session_id)
        turn = Turn(
            turn_id=len(session.history) + 1,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            bucket=bucket,
            question=question,
            answer=answer,
            score=score,
            feedback=feedback,
        )
        session.history.append(turn)
        session.last_question = question
        session.asked_questions.add(question)
        return turn
