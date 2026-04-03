"""
mycli/memory/long_term.py
Phase 4 - Persistent memory file per project.
"""

from __future__ import annotations

from pathlib import Path


class LongTermMemory:
    def __init__(self, project_root: str | Path) -> None:
        self.project_root = Path(project_root).resolve()
        self.memory_file = self.project_root / ".mycli" / "memory.md"

    def add_note(self, content: str) -> None:
        self.memory_file.parent.mkdir(parents=True, exist_ok=True)
        with self.memory_file.open("a", encoding="utf-8") as f:
            f.write(f"\n- {content}")

    def get_notes(self) -> str:
        if self.memory_file.exists():
            return self.memory_file.read_text(encoding="utf-8")
        return ""
