from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from backend.session_state import SessionState, Turn


@dataclass(frozen=True)
class SqliteConfig:
    db_path: str = "data/interview_agent.db"


class SqliteSessionStore:
    """SQLite-backed session store.

    Design goals:
    - single local file
    - minimal schema
    - durable sessions + turns across restarts
    """

    def __init__(self, cfg: SqliteConfig = SqliteConfig()) -> None:
        self._cfg = cfg
        Path(self._cfg.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._cfg.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    track TEXT NOT NULL,
                    round INTEGER NOT NULL,
                    current_bucket TEXT NOT NULL,
                    asked_in_bucket INTEGER NOT NULL,
                    last_question TEXT,
                    started_at_utc TEXT NOT NULL,
                    ended_at_utc TEXT
                );

                CREATE TABLE IF NOT EXISTS turns (
                    session_id TEXT NOT NULL,
                    turn_id INTEGER NOT NULL,
                    timestamp_utc TEXT NOT NULL,
                    bucket TEXT NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    feedback TEXT NOT NULL,
                    PRIMARY KEY (session_id, turn_id),
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id)
                );
                """
            )

    def create(self, track: str) -> SessionState:
        # SessionState is still used as the in-app structure.
        import uuid

        session_id = str(uuid.uuid4())
        session = SessionState(session_id=session_id, track=track)

        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (
                    session_id, track, round, current_bucket, asked_in_bucket, last_question,
                    started_at_utc, ended_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL)
                """,
                (
                    session.session_id,
                    session.track,
                    session.round,
                    session.current_bucket,
                    session.asked_in_bucket,
                    session.last_question,
                    now,
                ),
            )
        return session

    def get(self, session_id: str) -> SessionState:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,)).fetchone()
            if row is None:
                raise KeyError(f"Unknown session_id: {session_id}")

            session = SessionState(
                session_id=row["session_id"],
                track=row["track"],
                round=row["round"],
                current_bucket=row["current_bucket"],
                asked_in_bucket=row["asked_in_bucket"],
                last_question=row["last_question"],
            )

            turns = conn.execute(
                "SELECT * FROM turns WHERE session_id = ? ORDER BY turn_id ASC",
                (session_id,),
            ).fetchall()

            for t in turns:
                session.history.append(
                    Turn(
                        turn_id=t["turn_id"],
                        timestamp_utc=t["timestamp_utc"],
                        bucket=t["bucket"],
                        question=t["question"],
                        answer=t["answer"],
                        score=t["score"],
                        feedback=t["feedback"],
                    )
                )
                session.asked_questions.add(t["question"])

            # last_question might not be in turns yet (e.g., just started)
            if session.last_question:
                session.asked_questions.add(session.last_question)

            return session

    def save_session(self, session: SessionState) -> None:
        """Persist mutable session fields after updates."""
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE sessions
                SET round = ?, current_bucket = ?, asked_in_bucket = ?, last_question = ?
                WHERE session_id = ?
                """,
                (
                    session.round,
                    session.current_bucket,
                    session.asked_in_bucket,
                    session.last_question,
                    session.session_id,
                ),
            )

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
        turn_id = len(session.history) + 1
        ts = datetime.now(timezone.utc).isoformat()
        turn = Turn(
            turn_id=turn_id,
            timestamp_utc=ts,
            bucket=bucket,
            question=question,
            answer=answer,
            score=score,
            feedback=feedback,
        )

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO turns (
                    session_id, turn_id, timestamp_utc, bucket, question, answer, score, feedback
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (session_id, turn_id, ts, bucket, question, answer, score, feedback),
            )

        # Keep asked-question de-dup logic working across requests by persisting last_question.
        session.last_question = question
        self.save_session(session)

        return turn

    def delete(self, session_id: str) -> None:
        # logical delete: mark ended
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            res = conn.execute(
                "UPDATE sessions SET ended_at_utc = ? WHERE session_id = ? AND ended_at_utc IS NULL",
                (now, session_id),
            )
            if res.rowcount == 0:
                # could be unknown session OR already ended
                exists = conn.execute("SELECT 1 FROM sessions WHERE session_id = ?", (session_id,)).fetchone()
                if exists is None:
                    raise KeyError(f"Unknown session_id: {session_id}")
