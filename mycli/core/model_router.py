"""
mycli/core/model_router.py
Phase 4 — Model routing + Fallback + Task Type Detection.
"""

from __future__ import annotations

import re
from typing import Iterator

from mycli.models.ollama_client import OllamaClient, OllamaError
from mycli.models.openrouter_client import OpenRouterClient, OpenRouterError
from mycli.ui import renderer

# Configuration
MAX_COST_PER_TASK = 0.05  # We could pull this from config.py later

class ModelRouter:
    """Routes generation requests between Ollama and OpenRouter based on task type and availability."""
    
    def __init__(self, default_local: str = "llama3:8b", default_remote: str = "anthropic/claude-3.5-sonnet"):
        self.local_client = OllamaClient(model=default_local)
        self.remote_client = OpenRouterClient(model=default_remote)

    def detect_task(self, user_input: str) -> tuple[str, str]:
        """Classify task and complexity. Returns (type, complexity)."""
        input_lower = user_input.lower()
        
        # Task Type
        task_type = "chat"
        if any(w in input_lower for w in ["write", "code", "function", "bug", "refactor", "implement"]):
            task_type = "code"
        elif any(w in input_lower for w in ["debug", "error", "trace", "exception", "failed"]):
            task_type = "debug"
        elif any(w in input_lower for w in ["design", "architecture", "structure", "plan", "system"]):
            task_type = "architecture"
        elif any(w in input_lower for w in ["image", "picture", "photo", "render"]):
            task_type = "image"
        elif any(w in input_lower for w in ["system", "os", "kernel", "config"]):
            task_type = "system"
            
        # Complexity
        complexity = "low"
        if len(user_input) > 200 or any(w in input_lower for w in ["refactor", "entire", "architect"]):
            complexity = "high"
        elif len(user_input) > 100 or task_type in ["code", "debug", "architecture"]:
            complexity = "medium"
            
        return task_type, complexity

    def route_stream(self, messages: list[dict], user_task: str, model_override: str | None = None) -> Iterator[str]:
        """
        Stream a response.
        Logic:
          - Use OpenRouter as primary (strong/fast depending on complexity)
          - Use HuggingFace APIs for images
          - Fallback: OpenRouter -> Retry Once -> Ollama
        """
        task_type, complexity = self.detect_task(user_task)
        
        target_model = self.remote_client.model # default

        # 1. Routing Decision
        if model_override:
            if model_override.startswith("openrouter/"):
                target_model = model_override.split("openrouter/")[1]
            elif model_override.startswith("huggingface/"):
                target_model = model_override
            else:
                target_model = model_override
        else:
            if complexity == "high" or task_type in ["code", "architecture", "debug"]:
                target_model = "anthropic/claude-3.5-sonnet" # Strong OpenRouter model
            elif task_type == "image":
                target_model = "huggingface/stabilityai/stable-diffusion-xl-base-1.0" # HF integration
            else:
                target_model = "meta-llama/llama-3.1-8b-instruct" # Fast OpenRouter model
                
        renderer.info(f"[TaskType] {task_type.upper()}")
        renderer.info(f"[Complexity] {complexity.upper()}")
        renderer.info(f"[ModelSelected] {target_model}")

        # 2. Execution & Fallback Chain
        is_remote = ("/" in target_model) and not target_model.startswith("ollama")
        
        if not is_remote:
            # Forced local override
            if self.local_client.is_available():
                yield from self._guarded_local_stream(messages, target_model)
                return
            else:
                renderer.error("[Router] Local model unavailable.")
                raise SystemExit(1)

        # Remote Primary (OpenRouter/HuggingFace) -> Retry -> Ollama
        try:
            yield from self._guarded_remote_stream(messages, target_model)
        except OpenRouterError as e1:
            renderer.warning(f"[Router] Attempt 1 failed ({e1}). Retrying...")
            try:
                yield from self._guarded_remote_stream(messages, target_model)
            except OpenRouterError as e2:
                renderer.warning(f"[Router] Retry failed ({e2}). Falling back to Ollama.")
                if self.local_client.is_available():
                    renderer.info(f"[ModelSelected] {self.local_client.model} (Fallback)")
                    yield from self._guarded_local_stream(messages, self.local_client.model)
                else:
                    renderer.error("[Router] All models exhausted.")
                    raise SystemExit(1)
        
    def _guarded_local_stream(self, messages: list[dict], model: str) -> Iterator[str]:
        gen = self.local_client.chat_stream(messages, model=model)
        try:
            first_chunk = next(gen)
            yield first_chunk
        except StopIteration:
            return
        except OllamaError as exc:
            raise exc
        yield from gen

    def _guarded_remote_stream(self, messages: list[dict], model: str) -> Iterator[str]:
        gen = self.remote_client.chat_stream(messages, model=model)
        try:
            first_chunk = next(gen)
            yield first_chunk
        except StopIteration:
            return
        except OpenRouterError as exc:
            raise exc
        yield from gen
