"""
mycli/tools/base_tool.py
Phase 3 — Abstract base class for all tools.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class ToolResult:
    """Wrapper for tool execution results."""
    def __init__(self, output: str, is_error: bool = False):
        self.output = output
        self.is_error = is_error

    def __str__(self) -> str:
        return f"{'ERROR: ' if self.is_error else ''}{self.output}"


class BaseTool(ABC):
    """
    Abstract base tool.
    Subclasses must define a name, description, and an execute() method.
    """
    name: str = ""
    description: str = ""
    
    # We pass a simple string argument to execute and a safe_mode flag
    @abstractmethod
    def execute(self, arg: str, safe_mode: bool = True) -> ToolResult:
        """Run the tool with the given string argument."""
        ...
