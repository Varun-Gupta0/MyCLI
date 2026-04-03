"""
mycli/agents/_registry.py
Phase 2 — Agent registry: discover, load, and return agent instances.

Loads agent configs from config/agents/*.yaml.
Returns a ready-to-use BaseAgent subclass instance.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from mycli.agents.base_agent import AgentConfig, BaseAgent
from mycli.models.ollama_client import OllamaClient

# Resolve config directory relative to the project root
_CONFIG_DIR = Path(__file__).parent.parent.parent / "config" / "agents"


class UnknownAgentError(Exception):
    """Raised when an agent name is not found in the registry."""


# -----------------------------------------------------------------------
# Concrete agent class (generic — works for all YAML-defined agents)
# -----------------------------------------------------------------------

class _GenericAgent(BaseAgent):
    """A concrete agent instantiated purely from YAML config."""


# -----------------------------------------------------------------------
# Registry
# -----------------------------------------------------------------------

def list_agents() -> list[str]:
    """Return names of all available agents (from YAML files)."""
    if not _CONFIG_DIR.exists():
        return []
    return [p.stem for p in _CONFIG_DIR.glob("*.yaml")]


def load_agent(name: str, model_override: str | None = None) -> BaseAgent:
    """
    Load and return an agent instance by name.

    Args:
        name:           Agent name matching a YAML file in config/agents/
        model_override: If set, overrides the model in the YAML config.

    Raises:
        UnknownAgentError: If no YAML config found for `name`.
    """
    config_path = _CONFIG_DIR / f"{name}.yaml"
    if not config_path.exists():
        available = ", ".join(list_agents()) or "none"
        raise UnknownAgentError(
            f"Agent '{name}' not found. Available: {available}"
        )

    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))

    config = AgentConfig(
        name=raw["name"],
        description=raw.get("description", ""),
        system_prompt=raw.get("system_prompt", ""),
        model=model_override or raw.get("model", "llama3:8b"),
        tools=raw.get("tools", []),
    )

    client = OllamaClient(model=config.model)
    return _GenericAgent(config=config, client=client)
