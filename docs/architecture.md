# Interview Agent — Architecture & Technical Decisions

This document expands the project README with a concrete architecture, request/response flows, and explicit technical decision points. It is written to support a staged build: **text MVP first**, then **persistence**, then **voice**.

---

## 1) Goals and Non‑Goals

### Goals (MVP)
- Run a **text-only** interview session locally with minimal cost.
- Support **tracks** (e.g., Principal QA vs QA Manager).
- Maintain **session state** across turns.
- Ask **adaptive questions** by competency buckets.
- Provide **micro‑feedback** after each answer.
- Produce a **numeric score** (1–5) per answer to guide progression.
- Be easy to extend to:
  - better scoring rubric
  - persistence
  - voice I/O (TTS/STT) without changing core APIs

### Non‑Goals (initially)
- Real-time audio streaming.
- High-availability deployment / autoscaling.
- Complex multi-user auth.
- Full analytics dashboards.

---

## 2) System Overview

### Components
- **Frontend**: single-page static HTML/JS
  - Displays question + feedback
  - Captures candidate answer
  - Shows transcript (Q/A/feedback/score)
- **Backend**: Python FastAPI
  - `POST /start_session` — create session, return first question
  - `POST /answer` — submit answer, return feedback + next question
- **LLM Provider**: OpenAI/Anthropic/local (pluggable)
  - Generates *next question* + *micro-feedback*
- **State Store**:
  - MVP: in-memory dict
  - Optional: JSONL append-only log
  - Upgrade: SQLite for sessions + turns

---

## 3) High-Level Architecture Diagram

```mermaid
flowchart LR
  subgraph Client
    UI[Static HTML/JS UI]
  end

  subgraph Server
    API[FastAPI API]
    LOGIC[Interview Orchestrator\n(bucket engine + prompts)]
    SCORE[Scoring Engine\n(heuristic or LLM)]
    STORE[Session Store\n(in-memory/SQLite)]
  end

  subgraph External
    LLM[LLM Provider API]
  end

  UI -->|/start_session| API
  UI -->|/answer| API

  API --> STORE
  API --> LOGIC
  LOGIC --> SCORE
  LOGIC -->|prompt| LLM
  LLM -->|JSON: question + feedback| LOGIC

  LOGIC --> STORE
  API -->|question + feedback + score| UI
```

---

## 4) Domain Model (Session + Turn)

### SessionState (concept)
Fields you should maintain (in-memory or persisted):

- `session_id: str`
- `track: str` — `principal_qa` | `qa_manager`
- `round: int` — starts at 1
- `current_bucket: str`
- `asked_questions: list[str]` (or hashes)
- `coverage: dict[bucket -> { asked: int, avg_score: float }]`
- `history: list[Turn]`

### Turn (concept)
- `turn_id: int`
- `timestamp`
- `bucket`
- `question`
- `answer`
- `score: int (1..5)`
- `feedback: str`

---

## 5) API Contract

### `POST /start_session`
**Request**
```json
{
  "track": "principal_qa"
}
```

**Response**
```json
{
  "session_id": "uuid",
  "question": "First question...",
  "feedback": ""
}
```

### `POST /answer`
**Request**
```json
{
  "session_id": "uuid",
  "answer": "..."
}
```

**Response**
```json
{
  "session_id": "uuid",
  "bucket": "fundamentals",
  "score": 4,
  "feedback": "2 sentences max...",
  "question": "Next question..."
}
```

Notes:
- Returning `bucket` + `score` is useful for the UI transcript and debugging.
- The backend MUST treat the LLM output as *untrusted* and validate JSON shape.

---

## 6) Request/Response Flow (Sequence Diagrams)

### 6.1 Start Session

```mermaid
sequenceDiagram
  participant UI as Frontend UI
  participant API as FastAPI
  participant STORE as Session Store
  participant LLM as LLM Provider

  UI->>API: POST /start_session {track}
  API->>STORE: create session(track)
  API->>LLM: system prompt + "start" control (no prior answer)
  LLM-->>API: {"question": "...", "feedback": ""}
  API->>STORE: set current_question + bucket=fundamentals
  API-->>UI: {session_id, question, feedback:""}
```

### 6.2 Answer Turn

```mermaid
sequenceDiagram
  participant UI as Frontend UI
  participant API as FastAPI
  participant LOGIC as Orchestrator
  participant SCORE as Scoring Engine
  participant STORE as Session Store
  participant LLM as LLM Provider

  UI->>API: POST /answer {session_id, answer}
  API->>STORE: load session
  API->>LOGIC: submit_answer(session, answer)

  LOGIC->>SCORE: score(question, answer, bucket)
  SCORE-->>LOGIC: score=1..5

  LOGIC->>LLM: system prompt + user(answer + CONTROL note)
  LLM-->>LOGIC: {"question": "...", "feedback": "..."}

  LOGIC->>STORE: append turn(q,a,score,feedback); update bucket/coverage
  API-->>UI: {bucket, score, feedback, question}
```

---

## 7) Bucket Engine (Decision Logic)

Buckets for Round 1:
1) fundamentals
2) architecture/testability
3) quality engineering practices
4) technical depth
5) collaboration/influence

Decision rules (server-side):
- Keep `asked_in_bucket` counter.
- If `last_score <= 3`: ask follow-up in same bucket.
- If `last_score >= 4` AND `asked_in_bucket >= 1..2`: move to next bucket.
- Ensure you don't repeat the exact same question (track asked question IDs/hashes).

---

## 8) Prompting & Output Constraints

### Prompt structure
- **System**: track-specific interviewer instructions (JSON output constraint).
- **User**:
  - candidate answer text
  - appended CONTROL note:
    `CONTROL: {"last_bucket":"fundamentals","last_score":4,"asked_in_bucket":2}`

### Output format validation
Expect exactly:
```json
{
  "question": "...",
  "feedback": "..."
}
```

Validation recommendations:
- Parse JSON strictly.
- Reject if missing keys or extra keys (optional strictness).
- If invalid:
  - retry once with a "You MUST output valid JSON ..." repair prompt, or
  - fall back to a canned error question: "Please re-answer with more detail about ..."

---

## 9) Scoring Strategy (Technical Decision Points)

### Option A: Heuristic scoring (cheapest, quickest)
- Derive score from feedback keywords:
  - “unclear”, “missing”, “did not cover” → 2–3
  - “excellent”, “strong”, “good depth” → 4–5
Pros:
- Minimal LLM calls.
Cons:
- Fragile; depends on wording.

### Option B: Second LLM call for score (recommended)
- Prompt a scorer model with:
  - question, answer, bucket, short rubric
  - return JSON: `{ "score": 1..5, "reason": "1 sentence" }`
Pros:
- More stable and tunable via rubric.
Cons:
- 2x calls per turn.

### Option C: Local rubric + embeddings (later)
- Use embedding similarity to rubric exemplars and penalize omissions.
Pros:
- Predictable cost.
Cons:
- More engineering.

**Recommendation**:
- MVP: A (heuristic) for speed.
- Next: B for reliability.

---

## 10) Persistence (Decision Points)

### In-memory only
Pros:
- Fast to build.
Cons:
- Lose sessions on restart.

### JSONL append-only log
Pros:
- Minimal; easy to inspect.
Cons:
- Harder queries; compaction needed eventually.

### SQLite
Pros:
- Still simple, durable, queryable.
Cons:
- Slightly more schema work.

**Recommendation**:
- MVP: in-memory + optional JSONL logging.
- If you want “resume sessions”: SQLite.

---

## 11) Track Support (Decision Points)

Track impacts:
- System prompt (persona + bucket emphasis)
- Question bank or dynamic prompting constraints
- Scoring rubric

**Recommendation**:
- Implement prompt templates per track:
  - `prompts/principal_qa_round1.txt`
  - `prompts/qa_manager_round1.txt`

---

## 12) Voice Extension (Later, Minimal Change)

Key constraint from README:
- “No backend changes” for voice later.

Approach:
- Keep APIs returning text only.
- Add UI features:
  - TTS to read `question` + `feedback`
  - STT to populate the answer textarea

Decision points:
- Browser-native Web Speech API (quick) vs vendor STT/TTS (quality).
- Push-to-talk vs continuous dictation.

---

## 13) Security & Cost Controls

- API key only via environment variables (never commit).
- Add rate limits per session (max turns/minute).
- Add max tokens & max answer length to control spend.
- Validate inputs; avoid prompt injection by:
  - strict system role constraints
  - not exposing internal prompts in UI

---

## 14) Open Questions / Assumptions

- Which LLM provider to start with?
- Do we need multi-user auth now or single-user local?
- Should session persistence be mandatory from day 1?

---

## 15) Concrete Build Order (Implementation Roadmap)

1) Scaffold FastAPI app + session store
2) Implement orchestrator:
   - bucket engine
   - prompt construction
   - LLM call
3) Implement scoring (heuristic first)
4) Build static frontend + transcript
5) Add persistence (JSONL or SQLite)
6) Add Track 2 prompts + switching
7) Add tests + docs
