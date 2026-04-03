"""
mycli/agents/base_agent.py
Phase 2 — Abstract base class for all agents.

Every agent has:
    - name          : identifier used in CLI + logs
    - system_prompt : injected as system message each turn
    - model         : Ollama model string (overridable per-call)
    - tools         : (Phase 3+) list of tool names; empty for now
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import json
import re

from mycli.models.ollama_client import OllamaClient
from mycli.tools._registry import get_tool_descriptions


@dataclass
class AgentConfig:
    """Loaded from YAML; holds all agent settings."""
    name: str
    description: str
    system_prompt: str
    model: str
    tools: list[str] = field(default_factory=list)


class BaseAgent(ABC):
    """
    Abstract agent base.
    """

    config: AgentConfig

    def __init__(self, config: AgentConfig, client: OllamaClient) -> None:
        self.config = config
        self.client = client

    def _build_system_prompt(self) -> str:
        """Inject tool descriptions into the system prompt if tools are available."""
        prompt = self.config.system_prompt
        if self.config.tools:
            tool_desc = get_tool_descriptions(self.config.tools)
            prompt += f"\n\n## Tools Available\nYou can use the following tools:\n{tool_desc}\n\n"
            prompt += (
                "## Execution Format\n"
                "You must strictly follow this format for your responses. Do not hallucinate tools or output bare text.\n\n"
                "[Plan]\n"
                "(Break the task into steps. What are you trying to achieve?)\n\n"
                "[Reflection]\n"
                "(Evaluate previous step: did it succeed? Is the task closer? Do I need a different approach?)\n\n"
                "[Next Step]\n"
                "(What are you going to do exactly right now?)\n\n"
                "[Action]\n"
                "```json\n"
                "{\n"
                '  "tool": "tool_name",\n'
                '  "arg": "tool_argument"\n'
                "}\n"
                "```\n"
                "If the task is fully complete and no more tools are needed, omit the [Action] block and write [DONE].\n"
                "\n## Loop & Failure Discipline:\n"
                "- If a tool fails or output is invalid, do NOT repeat the same action. Try an alternative approach.\n"
                "- Only output ONE action json block at a time. The system will reply with an [Observation].\n"
                "- Read files before editing. Use tools only when necessary.\n"
            )
        return prompt

