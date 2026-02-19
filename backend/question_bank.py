from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BucketQuestions:
    questions: list[str]
    follow_ups: list[str]


class QuestionBank:
    """Loads a static question bank from JSON.

    Expected format (current):
    {
      "<track_key>": {
        "<bucket_key>": {
          "questions": [...],
          "follow_ups": [...]
        }
      }
    }
    """

    def __init__(self, data: dict) -> None:
        self._data = data

    @classmethod
    def load(cls, path: str | Path) -> "QuestionBank":
        p = Path(path)
        raw = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("Question bank root must be a JSON object")
        return cls(raw)

    def tracks(self) -> list[str]:
        return sorted(self._data.keys())

    def buckets(self, track: str) -> list[str]:
        t = self._data.get(track)
        if not isinstance(t, dict):
            raise KeyError(f"Unknown track: {track}")
        return list(t.keys())

    def get_bucket(self, track: str, bucket: str) -> BucketQuestions:
        t = self._data.get(track)
        if not isinstance(t, dict):
            raise KeyError(f"Unknown track: {track}")

        b = t.get(bucket)
        if not isinstance(b, dict):
            raise KeyError(f"Unknown bucket '{bucket}' for track '{track}'")

        questions = b.get("questions", [])
        follow_ups = b.get("follow_ups", [])

        if not isinstance(questions, list) or not all(isinstance(x, str) for x in questions):
            raise ValueError(f"Invalid questions list for track={track} bucket={bucket}")
        if not isinstance(follow_ups, list) or not all(isinstance(x, str) for x in follow_ups):
            raise ValueError(f"Invalid follow_ups list for track={track} bucket={bucket}")

        return BucketQuestions(questions=questions, follow_ups=follow_ups)
