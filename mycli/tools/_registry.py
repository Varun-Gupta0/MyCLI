"""
mycli/tools/_registry.py
Phase 3 — Registry for dynamically loading tools.
"""

from __future__ import annotations

from mycli.tools.base_tool import BaseTool
from mycli.tools.file_tool import FileReadTool, FileWriteTool
from mycli.tools.shell_tool import ShellTool
from mycli.tools.search_tool import SearchTool
from mycli.tools.patch_tool import PatchTool

# Pre-registered core tools
_core_tools: dict[str, BaseTool] = {
    "file_read": FileReadTool(),
    "file_write": FileWriteTool(),
    "shell_exec": ShellTool(),
    "search_files": SearchTool(),
    "patch_apply": PatchTool(),
}

def load_tool(name: str) -> BaseTool | None:
    """Return an instantiated tool by name, or None if not found."""
    return _core_tools.get(name)

def get_tool_descriptions(tool_names: list[str]) -> str:
    """Get a formatted list of tool descriptions for the system prompt."""
    lines = []
    for name in tool_names:
        tool = load_tool(name)
        if tool:
            lines.append(f"- {tool.name}: {tool.description}")
    return "\n".join(lines)
