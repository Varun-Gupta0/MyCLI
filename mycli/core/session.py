"""
mycli/core/session.py
Phase 3 - Handles runtime state, active project directory, and context.
"""

from __future__ import annotations

import os
from pathlib import Path

from mycli.core.context_manager import ContextManager


from mycli.memory.embeddings import ProjectIndexer
from mycli.memory.long_term import LongTermMemory


class Session:
    """
    Holds the state for the current user interaction session.
    """

    def __init__(self, project_root: str | Path | None = None) -> None:
        self.project_root = Path(project_root or os.getcwd()).resolve()
        self.context = ContextManager(self)
        self.indexer = ProjectIndexer(self.project_root)
        self.long_term = LongTermMemory(self.project_root)

    def resolve_path(self, path: str | Path) -> Path:
        """Resolve a project path safely against the project root."""
        p = Path(path)
        if p.is_absolute():
            return p
        return (self.project_root / p).resolve()
