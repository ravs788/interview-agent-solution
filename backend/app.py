from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.interviewer_logic import Interviewer
from backend.llm_interviewer import LlmFollowUpGenerator
from backend.llm_scoring import LlmScorer
from backend.question_bank import QuestionBank
from backend.scoring import heuristic_score, micro_feedback
from backend.session_state import InMemorySessionStore
from backend.sqlite_store import SqliteSessionStore
from backend.summary import summarize_session

app = FastAPI(title="Interview Agent", version="0.1.0")

# Allow local dev frontends (file://, http.server, etc.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MVP single-process dependencies
# NOTE: switched to SQLite-backed store so sessions survive restarts.
STORE = SqliteSessionStore()
BANK = QuestionBank.load("backend/question_bank.json")
BUCKET_ORDERS: dict[str, list[str]] = {
    "principal_engineer": [
        "fundamentals",
        "automation_architecture",
        "architecture_and_testability",
        "quality_engineering_and_non_functional",
        "technical_problem_solving",
        "cross_team_influence",
    ],
    "qa_manager": [
        "people_leadership_and_team_building",
        "test_planning_execution_and_portfolio_management",
        "process_metrics_and_quality_governance",
        "stakeholder_management_and_communication",
        "change_management_and_quality_culture",
        "automation_strategy_and_technical_depth",
        "delivery_pressure_and_risk_tradeoffs",
    ],
}


class StartSessionRequest(BaseModel):
    track: str = "principal_engineer"


class StartSessionResponse(BaseModel):
    session_id: str
    greeting: str
    question: str
    feedback: str = ""


class AnswerRequest(BaseModel):
    session_id: str
    answer: str


class AnswerResponse(BaseModel):
    session_id: str
    bucket: str
    score: int
    feedback: str
    question: str
    strengths: list[str] = []
    improvements: list[str] = []
    rubric_notes: str = ""


class StopSessionRequest(BaseModel):
    session_id: str


class StopSessionResponse(BaseModel):
    session_id: str
    goodbye: str


class SessionSummaryResponse(BaseModel):
    session_id: str
    track: str
    turns: int
    avg_score: float | None
    per_bucket: list[dict]
    strengths: list[str]
    improvement_areas: list[str]


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/start_session", response_model=StartSessionResponse)
def start_session(req: StartSessionRequest) -> StartSessionResponse:
    try:
        session = STORE.create(track=req.track)
        bucket_order = BUCKET_ORDERS.get(req.track)
        if not bucket_order:
            raise KeyError(f"Unknown track: {req.track}")

        interviewer = Interviewer(bank=BANK, bucket_order=bucket_order)

        session.current_bucket = interviewer.initial_bucket()
        session.asked_in_bucket = 0

        next_q = interviewer.choose_next_question(session=session, track=req.track, last_score=None)
        session.current_bucket = next_q.bucket
        session.last_question = next_q.question
        session.asked_questions.add(next_q.question)
        session.asked_in_bucket += 1

        greeting = (
            f"Welcome! We'll run a short interview for track '{req.track}'. "
            "Answer in as much detail as you can; I'll adapt based on your responses."
        )

        return StartSessionResponse(
            session_id=session.session_id,
            greeting=greeting,
            question=next_q.question,
            feedback="",
        )
    except KeyError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/answer", response_model=AnswerResponse)
def answer(req: AnswerRequest) -> AnswerResponse:
    try:
        session = STORE.get(req.session_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # Score + feedback for the *previous* answer
    last_bucket = session.current_bucket
    last_question = session.last_question or ""

    strengths: list[str] = []
    improvements: list[str] = []
    rubric_notes = ""

    # Prefer LLM scoring; fall back to deterministic heuristic scoring.
    try:
        llm_scorer = LlmScorer()
        s = llm_scorer.score(
            track=session.track,
            bucket=last_bucket,
            question=last_question,
            answer=req.answer,
        )
        score = s["score"]
        strengths = s["strengths"]
        improvements = s["improvements"]
        rubric_notes = s["rubric_notes"]
        feedback = " ".join(f"- {b}" for b in s["feedback"])
    except Exception:
        score = heuristic_score(req.answer)
        feedback = micro_feedback(req.answer)

    # Persist turn
    STORE.append_turn(
        session.session_id,
        bucket=last_bucket,
        question=last_question,
        answer=req.answer,
        score=score,
        feedback=feedback,
    )

    bucket_order = BUCKET_ORDERS.get(session.track)
    if not bucket_order:
        raise HTTPException(status_code=400, detail=f"Unknown track: {session.track}")
    interviewer = Interviewer(bank=BANK, bucket_order=bucket_order)

    # Decide the next bucket using existing deterministic progression rules.
    next_q = interviewer.choose_next_question(session=session, track=session.track, last_score=score)

    # Update session bucket & counts
    if next_q.bucket != session.current_bucket:
        session.current_bucket = next_q.bucket
        session.asked_in_bucket = 0

    # Use LLM to generate an adaptive follow-up question.
    # If Ollama isn't available / fails, fall back to question bank selection.
    generated_question = next_q.question
    try:
        llm = LlmFollowUpGenerator()
        generated_question = llm.next_question(
            track=session.track,
            last_question=last_question,
            last_answer=req.answer,
            bucket=session.current_bucket,
        )
    except Exception:
        generated_question = next_q.question

    session.last_question = generated_question
    session.asked_questions.add(generated_question)
    session.asked_in_bucket += 1
    STORE.save_session(session)

    return AnswerResponse(
        session_id=session.session_id,
        bucket=last_bucket,
        score=score,
        feedback=feedback,
        question=generated_question,
        strengths=strengths,
        improvements=improvements,
        rubric_notes=rubric_notes,
    )


@app.get("/session_summary/{session_id}", response_model=SessionSummaryResponse)
def session_summary(session_id: str) -> SessionSummaryResponse:
    try:
        session = STORE.get(session_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))

    s = summarize_session(session)
    return SessionSummaryResponse(
        session_id=s.session_id,
        track=s.track,
        turns=s.turns,
        avg_score=s.avg_score,
        per_bucket=s.per_bucket,
        strengths=s.strengths,
        improvement_areas=s.improvement_areas,
    )


@app.post("/stop_session", response_model=StopSessionResponse)
def stop_session(req: StopSessionRequest) -> StopSessionResponse:
    try:
        session = STORE.get(req.session_id)
        STORE.delete(req.session_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))

    goodbye = (
        f"Thanks for interviewing on track '{session.track}'. "
        "If you want, start a new session and try giving more concrete examples and metrics."
    )
    return StopSessionResponse(session_id=req.session_id, goodbye=goodbye)
