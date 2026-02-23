from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypedDict

from backend.llm_client import LlmConfig, OllamaClient


class LlmScoreResult(TypedDict):
    score: int
    strengths: list[str]
    improvements: list[str]
    feedback: list[str]
    follow_up_question: str
    rubric_notes: str


@dataclass(frozen=True)
class LlmScoringConfig:
    base_url: str = "http://localhost:11434"
    model: str = "mistral"


class LlmScorer:
    """Scores an answer using an LLM and returns structured feedback.

    If the model output is malformed, callers should fall back to heuristic scoring.
    """

    def __init__(self, cfg: LlmScoringConfig = LlmScoringConfig()) -> None:
        self._cfg = cfg
        self._client = OllamaClient(LlmConfig(base_url=cfg.base_url, model=cfg.model))

    def score(
        self,
        *,
        track: str,
        bucket: str,
        question: str,
        answer: str,
    ) -> LlmScoreResult:
        system = Path("backend/prompts/scoring_system.txt").read_text(encoding="utf-8").strip()
        prompt = (
            f"{system}\n\n"
            "Input:\n"
            f'- Track: "{track}"\n'
            f'- Bucket: "{bucket}"\n'
            f'- Question: "{question}"\n'
            f'- Candidate answer: "{answer}"\n\n'
            "Return STRICT JSON only.\n"
        )

        data = self._client.generate_json(prompt=prompt)
        return _validate_score_result(data)


def _validate_score_result(data: dict[str, Any]) -> LlmScoreResult:
    score = data.get("score")
    if not isinstance(score, int) or score < 1 or score > 5:
        raise ValueError(f"Invalid score: {score}")

    strengths = data.get("strengths")
    improvements = data.get("improvements")
    feedback = data.get("feedback")
    follow_up_question = data.get("follow_up_question")
    rubric_notes = data.get("rubric_notes")

    if not (isinstance(strengths, list) and all(isinstance(x, str) and x.strip() for x in strengths)):
        raise ValueError("Invalid strengths[]")
    if not (isinstance(improvements, list) and all(isinstance(x, str) and x.strip() for x in improvements)):
        raise ValueError("Invalid improvements[]")
    if not (isinstance(feedback, list) and all(isinstance(x, str) and x.strip() for x in feedback)):
        raise ValueError("Invalid feedback[]")
    if not (isinstance(follow_up_question, str) and follow_up_question.strip()):
        raise ValueError("Invalid follow_up_question")
    if not (isinstance(rubric_notes, str) and rubric_notes.strip()):
        raise ValueError("Invalid rubric_notes")

    return {
        "score": score,
        "strengths": [x.strip() for x in strengths][:5],
        "improvements": [x.strip() for x in improvements][:5],
        "feedback": [x.strip() for x in feedback][:5],
        "follow_up_question": follow_up_question.strip(),
        "rubric_notes": rubric_notes.strip(),
    }
