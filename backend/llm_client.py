from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class LlmConfig:
    """Runtime configuration for the LLM provider (Ollama)."""

    base_url: str
    model: str
    timeout_s: float = 20.0
    max_retries: int = 2
    temperature: float = 0.3


class LlmClientError(RuntimeError):
    """Raised when the LLM request fails or returns an invalid response."""


class OllamaClient:
    """Minimal Ollama client wrapper with timeouts, retries, and strict JSON extraction.

    Uses Ollama's `POST /api/generate` endpoint.
    """

    def __init__(self, config: LlmConfig) -> None:
        self._config = config

    def generate_text(self, *, prompt: str) -> str:
        """Generate a completion for the given prompt.

        Returns the raw text response. Raises LlmClientError on failure.
        """
        last_err: Exception | None = None
        for attempt in range(self._config.max_retries + 1):
            try:
                return self._generate_text_once(prompt=prompt)
            except Exception as e:  # noqa: BLE001 - surfaced as domain error
                last_err = e
                if attempt >= self._config.max_retries:
                    break
        raise LlmClientError(f"Ollama request failed after retries: {last_err}") from last_err

    def generate_json(self, *, prompt: str) -> dict[str, Any]:
        """Generate a JSON object from the model.

        The prompt should instruct the model to output JSON only.
        This method extracts the first JSON object from the response text.
        """
        text = self.generate_text(prompt=prompt)
        return _extract_first_json_object(text)

    def _generate_text_once(self, *, prompt: str) -> str:
        url = f"{self._config.base_url.rstrip('/')}/api/generate"
        payload = {
            "model": self._config.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": self._config.temperature},
        }

        with httpx.Client(timeout=self._config.timeout_s) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()

        if not isinstance(data, dict) or "response" not in data:
            raise LlmClientError(f"Unexpected Ollama response shape: {data}")
        response = data.get("response")
        if not isinstance(response, str):
            raise LlmClientError(f"Ollama response is not a string: {type(response)}")
        return response.strip()


def _extract_first_json_object(text: str) -> dict[str, Any]:
    """Extract the first JSON object from text, raising if none found."""
    start = text.find("{")
    if start == -1:
        raise LlmClientError(f"No JSON object found in model output: {text[:200]}")
    # Try progressively larger substrings until json parses.
    for end in range(len(text), start + 1, -1):
        chunk = text[start:end].strip()
        if not chunk.endswith("}"):
            continue
        try:
            parsed = json.loads(chunk)
        except json.JSONDecodeError:
            continue
        if not isinstance(parsed, dict):
            raise LlmClientError("Parsed JSON is not an object")
        return parsed
    raise LlmClientError("Failed to parse a JSON object from model output")
