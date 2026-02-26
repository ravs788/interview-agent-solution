from __future__ import annotations

from pathlib import Path

from backend.config import config
from backend.llm_client import LlmConfig, OllamaClient


def _load_prompt(track: str) -> str:
    if track == "principal_engineer":
        path = Path("backend/prompts/principal_engineer_system.txt")
    elif track == "qa_manager":
        path = Path("backend/prompts/qa_manager_system.txt")
    else:
        raise KeyError(f"Unknown track: {track}")
    return path.read_text(encoding="utf-8").strip()


class LlmFollowUpGenerator:
    """Generates an adaptive follow-up question from the last turn.

    Contract:
    - returns a single next_question string (no additional formatting)
    - uses strict JSON output from the model
    """

    def __init__(self) -> None:
        self._client = OllamaClient(config.llm)

    def next_question(self, *, track: str, last_question: str, last_answer: str, bucket: str) -> str:
        system = _load_prompt(track)
        prompt = (
            f"{system}\n\n"
            "Context:\n"
            f'- Bucket: "{bucket}"\n'
            f'- Last question: "{last_question}"\n'
            f'- Candidate answer: "{last_answer}"\n\n'
            "Return STRICT JSON only.\n"
        )
        data = self._client.generate_json(prompt=prompt)
        q = data.get("next_question")
        if not isinstance(q, str) or not q.strip():
            raise ValueError(f"Model JSON missing next_question: {data}")
        return q.strip()
