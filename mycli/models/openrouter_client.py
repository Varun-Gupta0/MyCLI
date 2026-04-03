"""
mycli/models/openrouter_client.py
Phase 4 — OpenRouter fallback client for complex tasks.
"""

from __future__ import annotations

import json
import os
from typing import Iterator

import requests

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")

class OpenRouterError(Exception):
    pass


class OpenRouterClient:
    """Wrapper around OpenRouter chat completions API."""

    def __init__(self, model: str = "anthropic/claude-3.5-sonnet") -> None:
        self.base_url = "https://openrouter.ai/api/v1"
        self.model = model

    def is_available(self) -> bool:
        return bool(OPENROUTER_API_KEY)

    def chat_stream(
        self,
        messages: list[dict],
        model: str | None = None,
    ) -> Iterator[str]:
        """Stream response from OpenRouter."""
        if not self.is_available():
            raise OpenRouterError("OPENROUTER_API_KEY environment variable is missing.")

        target_model = model or self.model
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": True,
        }
        
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "HTTP-Referer": "https://github.com/mycli/mycli",
            "X-Title": "My CLI"
        }

        try:
            with requests.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
                stream=True,
                timeout=120,
            ) as resp:
                if resp.status_code != 200:
                    raise OpenRouterError(f"OpenRouter HTTP {resp.status_code}: {resp.text[:200]}")

                for raw_line in resp.iter_lines():
                    if not raw_line:
                        continue
                    line = raw_line.decode('utf-8')
                    if line.startswith("data: "):
                        line = line[len("data: "):]
                    if line == "[DONE]":
                        break
                    
                    try:
                        chunk = json.loads(line)
                        content = chunk.get("choices", [{}])[0].get("delta", {}).get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

        except requests.exceptions.RequestException as exc:
            raise OpenRouterError(f"OpenRouter network error: {exc}") from exc
