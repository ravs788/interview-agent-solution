# Interview Agent — Plan & Progress Tracker

This file is the single place to track the end-to-end plan and progress (high level).  
For detailed architecture/decisions, see `docs/architecture.md`.  
For milestone history, see `activity.txt`.

---

## Current Status (as of 2026-02-20)

Working MVP capabilities:
- FastAPI backend:
  - `POST /start_session` (now includes a start greeting)
  - `POST /answer` (heuristic scoring + deterministic micro-feedback)
  - `POST /stop_session` (end greeting + deletes session)
  - `GET /session_summary/{session_id}` (lightweight deterministic summary)
- Frontend:
  - Start/Stop buttons, greeting display, transcript
  - Tracks: `principal_engineer`, `qa_manager`
- Question bank:
  - `backend/question_bank.json` contains both tracks

---

## Plan (High-Level)

### Phase 0 — Project hygiene (minimal)
- [x] Add high-level architecture doc with diagrams (`docs/architecture.md`)
- [x] Add high-level activity tracker (`activity.txt`)
- [x] Add `requirements.txt` for backend dependencies
- [x] Add start scripts for backend/frontend (`scripts/`)

### Phase 1 — Text MVP (question bank driven, no live LLM)
- [x] Load static question bank from JSON
- [x] In-memory sessions (UUID) with turn history
- [x] Bucket progression rules + avoid repeats
- [x] Start greeting + stop session endpoint with goodbye
- [x] Fix CORS for local frontend use
- [x] Wire QA Manager track with per-track bucket ordering
- [x] Add session summary endpoint

### Phase 2 — Persist sessions (survive restarts)
- [x] Choose persistence mode
  - Option A: JSONL append-only log (fastest)
  - Option B: SQLite (recommended if you want querying / reporting)
- [x] Implement persistence adapter (store sessions + turns)
- [x] Add “resume session” behavior (load session_id back into UI)
- [x] Update summary endpoint to work from persisted data

### Phase 3 — Live LLM interview (adaptive question generation)
- [ ] Pick provider (OpenAI / Anthropic / local) and env var configuration
- [ ] Implement LLM client wrapper (timeouts, retries, strict JSON parsing)
- [ ] Add track-specific system prompts in `prompts/`
- [ ] Switch interviewer logic:
  - Use question bank as “seed” questions
  - Use LLM to generate follow-ups / deeper probing
- [ ] Add LLM-based scoring (optional but recommended)

### Phase 4 — UX + Reporting polish
- [ ] Add final “session report” view in UI (strengths/improvements + per-bucket score)
- [ ] Add export (JSON) for a completed interview
- [ ] Add basic unit tests (bucket progression, session store, summary)

### Phase 5 — Voice (optional, no backend changes)
- [ ] Add TTS for question + feedback
- [ ] Add STT to fill answer textbox
- [ ] Add push-to-talk UX

---

## How to Update This File
- When you finish a meaningful milestone, tick one checkbox.
- Keep items outcome-focused (avoid too much detail).
