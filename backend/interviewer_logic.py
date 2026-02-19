from __future__ import annotations

import random
from dataclasses import dataclass

from backend.question_bank import QuestionBank
from backend.session_state import SessionState


@dataclass(frozen=True)
class NextQuestion:
    bucket: str
    question: str


class Interviewer:
    """Selects questions from a static bank using simple bucket progression rules.

    Rules:
    - Start in the first bucket.
    - If last_score <= 3: stay in current bucket and prefer follow-ups.
    - If last_score >= 4 and asked_in_bucket >= 2: move to next bucket.
    - Avoid repeating exact question text within a session.
    """

    def __init__(self, *, bank: QuestionBank, bucket_order: list[str]) -> None:
        self._bank = bank
        self._bucket_order = bucket_order

    def initial_bucket(self) -> str:
        return self._bucket_order[0]

    def _next_bucket(self, current: str) -> str:
        try:
            idx = self._bucket_order.index(current)
        except ValueError:
            return self._bucket_order[0]
        if idx + 1 >= len(self._bucket_order):
            return current
        return self._bucket_order[idx + 1]

    def choose_next_question(
        self,
        *,
        session: SessionState,
        track: str,
        last_score: int | None,
    ) -> NextQuestion:
        # Decide bucket
        bucket = session.current_bucket or self.initial_bucket()

        if last_score is not None:
            if last_score >= 4 and session.asked_in_bucket >= 2:
                bucket = self._next_bucket(bucket)
            elif last_score <= 3:
                bucket = bucket  # stay

        bq = self._bank.get_bucket(track, bucket)

        # Prefer follow-up when score is low
        prefer_follow_up = last_score is not None and last_score <= 3 and len(bq.follow_ups) > 0

        candidates: list[str] = []
        if prefer_follow_up:
            candidates = list(bq.follow_ups) + list(bq.questions)
        else:
            candidates = list(bq.questions) + list(bq.follow_ups)

        # Filter out asked questions
        candidates = [q for q in candidates if q not in session.asked_questions]
        if not candidates:
            # Fall back to allowing repeats
            candidates = list(bq.questions) + list(bq.follow_ups)

        question = random.choice(candidates) if candidates else "Tell me about a recent quality challenge you solved."

        return NextQuestion(bucket=bucket, question=question)
