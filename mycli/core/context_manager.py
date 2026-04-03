"""
mycli/core/context_manager.py
Phase 2 — Simple sliding-window context manager.

Responsibilities:
  - Maintain conversation history (role/content pairs)
  - Read project files on demand and inject them into the prompt
  - Cap history to a max token window via message count
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from mycli.core.session import Session

# Max number of messages kept in the sliding window (user+assistant pairs)
MAX_HISTORY_MESSAGES = 20


class ContextManager:
    """
    Manages conversation history and optional file context.

    Usage:
        ctx = ContextManager()
        ctx.add_user("explain this file")
        ctx.inject_file("src/main.py")
        messages = ctx.build_messages(system_prompt="You are a coder.")
    """

    def __init__(self, session: "Session" | None = None) -> None:
        self.session = session
        self._history: list[dict] = []
        self._file_context: list[str] = []  # injected file contents

    # ------------------------------------------------------------------
    # History management
    # ------------------------------------------------------------------

    def add_user(self, content: str) -> None:
        """Append a user message."""
        self._history.append({"role": "user", "content": content})
        self._trim()

    def add_assistant(self, content: str) -> None:
        """Append an assistant message."""
        self._history.append({"role": "assistant", "content": content})
        self._trim()

    def _trim(self) -> None:
        """Keep only the last MAX_HISTORY_MESSAGES messages."""
        if len(self._history) > MAX_HISTORY_MESSAGES:
            self._history = self._history[-MAX_HISTORY_MESSAGES:]

    def clear(self) -> None:
        """Reset history and file context."""
        self._history.clear()
        self._file_context.clear()

    # ------------------------------------------------------------------
    # File injection
    # ------------------------------------------------------------------

    def inject_file(self, path: str | Path) -> bool:
        """
        Read a file and stage its content to be injected into the next prompt.

        Returns True if the file was read, False if not found / unreadable.
        """
        if self.session:
            p = self.session.resolve_path(path)
        else:
            p = Path(path)
            
        if not p.exists():
            return False
        try:
            content = p.read_text(encoding="utf-8", errors="replace")
            rel = os.path.relpath(p, start=self.session.project_root if self.session else os.getcwd())
            snippet = f"### File: {rel}\n```\n{content}\n```"
            self._file_context.append(snippet)
            return True
        except OSError:
            return False

    def clear_file_context(self) -> None:
        """Remove staged file context (called after each LLM turn)."""
        self._file_context.clear()

    def filter_context(self, query: str, max_files: int = 5) -> None:
        """Filter and keep only the top `max_files` relevant to the query based on keyword overlap."""
        if len(self._file_context) <= max_files:
            return
            
        from mycli.ui import renderer
        
        query_words = set(query.lower().split())
        
        def score_snippet(snippet: str) -> int:
            snippet_lower = snippet.lower()
            return sum(1 for w in query_words if len(w) > 3 and w in snippet_lower)
            
        ranked = sorted(self._file_context, key=score_snippet, reverse=True)
        self._file_context = ranked[:max_files]
        
        # Log selected files (parse the "### File: <path>" out for logging)
        selected_paths = []
        for s in self._file_context:
            first_line = s.split("\n", 1)[0]
            if first_line.startswith("### File: "):
                selected_paths.append(first_line.replace("### File: ", "").strip())
            elif first_line.startswith("### Semantic Search Result: "):
                selected_paths.append(first_line.replace("### Semantic Search Result: ", "").strip())
        
        renderer.info(f"[ContextFiles] Filtered top {max_files}: {', '.join(selected_paths) if selected_paths else 'Unknown'}")

    # ------------------------------------------------------------------
    # Build prompt
    # ------------------------------------------------------------------

    def build_messages(self, system_prompt: str = "") -> list[dict]:
        """
        Construct the full messages list to send to the LLM.

        Layout:
            [system]  → system_prompt + any injected files
            [history] → trimmed conversation history
        """
        messages: list[dict] = []

        # Interject Long-Term Memory
        if self.session and hasattr(self.session, "long_term"):
            notes = self.session.long_term.get_notes()
            if notes:
                system_prompt += f"\n\n## Long-Term Memory Notes\n{notes}"

        # System message
        system_text = system_prompt
        if self._file_context:
            # Context truncation: restrict to max ~20,000 chars total explicitly to prevent model token limits
            max_chars = 20000
            file_block = ""
            current_len = 0
            for file_content in self._file_context:
                if current_len + len(file_content) > max_chars:
                    file_block += f"\n... [Context truncated due to size limits] ..."
                    from mycli.ui import renderer
                    renderer.warning(f"[Context] File context truncated. Max size ({max_chars} chars) reached.")
                    break
                file_block += file_content + "\n\n"
                current_len += len(file_content)

            system_text = (
                f"{system_prompt}\n\n"
                f"## Context Files\n\n{file_block.strip()}"
            )
        if system_text:
            messages.append({"role": "system", "content": system_text})

        # History
        messages.extend(self._history)
        return messages
