"""
mycli/models/ollama_client.py
HTTP client for the Ollama local model API.
Phase 1 — streaming chat only.
"""

from __future__ import annotations

import json
from typing import Iterator

import requests

from mycli.config import OLLAMA_BASE_URL, OLLAMA_DEFAULT_MODEL, OLLAMA_STREAM


class OllamaError(Exception):
    """Raised when the Ollama API returns an error or is unreachable."""


class OllamaClient:
    """Thin wrapper around the Ollama /api/chat endpoint."""

    def __init__(
        self,
        base_url: str = OLLAMA_BASE_URL,
        model: str = OLLAMA_DEFAULT_MODEL,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    # ------------------------------------------------------------------
    # Health
    # ------------------------------------------------------------------

    def is_available(self) -> bool:
        """Return True if Ollama is reachable."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=3)
            return resp.status_code == 200
        except requests.exceptions.ConnectionError:
            return False

    # ------------------------------------------------------------------
    # Chat
    # ------------------------------------------------------------------

    def chat_stream(
        self,
        messages: list[dict],
        model: str | None = None,
    ) -> Iterator[str]:
        """
        Stream a chat completion from Ollama.

        Yields text chunks as they arrive.

        Args:
            messages: OpenAI-style list of {"role": ..., "content": ...}
            model:    Override the default model for this call.

        Raises:
            OllamaError: If the server is unreachable or returns an error.
        """
        target_model = model or self.model
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": OLLAMA_STREAM,
        }

        try:
            with requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                stream=True,
                timeout=120,
            ) as resp:
                if resp.status_code != 200:
                    raise OllamaError(
                        f"Ollama returned HTTP {resp.status_code}: {resp.text[:200]}"
                    )

                for raw_line in resp.iter_lines():
                    if not raw_line:
                        continue
                    try:
                        chunk = json.loads(raw_line)
                    except json.JSONDecodeError:
                        continue

                    # Each chunk: {"message": {"content": "..."}, "done": bool}
                    content = chunk.get("message", {}).get("content", "")
                    if content:
                        yield content

                    if chunk.get("done"):
                        break

        except requests.exceptions.ConnectionError as exc:
            raise OllamaError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Is Ollama running? Try: ollama serve"
            ) from exc
        except requests.exceptions.Timeout as exc:
            raise OllamaError("Ollama request timed out.") from exc

    def chat(
        self,
        messages: list[dict],
        model: str | None = None,
    ) -> str:
        """
        Non-streaming chat — collects the full response and returns it.
        """
        return "".join(self.chat_stream(messages, model=model))
