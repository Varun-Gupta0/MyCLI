"""
mycli/tools/search_tool.py
Phase 3 - Regex/substring search across codebase.
"""

from __future__ import annotations

import re
from pathlib import Path

from mycli.tools.base_tool import BaseTool, ToolResult


class SearchTool(BaseTool):
    name = "search_files"
    description = "Search for a regex pattern within the project. Argument: the regex pattern."

    def execute(self, arg: str, safe_mode: bool = True) -> ToolResult:
        pattern = arg.strip()
        if not pattern:
            return ToolResult("Empty pattern.", is_error=True)

        try:
            regex = re.compile(pattern)
        except re.error as e:
            return ToolResult(f"Invalid regex: {e}", is_error=True)

        results = []
        root = Path.cwd()
        for filepath in root.rglob("*"):
            if filepath.is_dir() or any(p.startswith(".") for p in filepath.parts[len(root.parts):]):
                continue  # Skip hidden dirs like .git or .venv etc

            try:
                content = filepath.read_text(encoding="utf-8")
                matches = list(regex.finditer(content))
                if matches:
                    lines = content.splitlines()
                    for m in matches:
                        line_idx = content.count("\n", 0, m.start())
                        snippet = lines[line_idx].strip() if line_idx < len(lines) else ""
                        results.append(f"{filepath.relative_to(root)}:{line_idx+1}: {snippet}")
                        if len(results) >= 50:
                            break
            except (UnicodeDecodeError, OSError):
                pass
                
            if len(results) >= 50:
                results.append("... (results truncated at 50 matches)")
                break

        if not results:
            return ToolResult("No matches found.")

        return ToolResult("\n".join(results))
