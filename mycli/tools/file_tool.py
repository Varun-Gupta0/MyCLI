"""
mycli/tools/file_tool.py
Phase 3 — Read and Write files.
"""

from __future__ import annotations

import os
from pathlib import Path

from mycli.tools.base_tool import BaseTool, ToolResult


class FileReadTool(BaseTool):
    name = "file_read"
    description = "Read the contents of a file. Argument: file path."

    def execute(self, arg: str, safe_mode: bool = True) -> ToolResult:
        path = arg.strip()
        if not os.path.exists(path):
            return ToolResult(f"File not found: {path}", is_error=True)
        
        try:
            content = Path(path).read_text(encoding="utf-8")
            return ToolResult(content)
        except Exception as exc:
            return ToolResult(f"Failed to read file: {exc}", is_error=True)


import click
from mycli.ui import renderer

class FileWriteTool(BaseTool):
    name = "file_write"
    description = "Write text to a file. Argument format: filepath\\ncontent"

    def execute(self, arg: str, safe_mode: bool = True) -> ToolResult:
        if "\n" not in arg:
            return ToolResult("Format error. Provide filepath and content separated by newline.", is_error=True)
        
        filepath, content = arg.split("\n", 1)
        filepath = filepath.strip()
        
        if safe_mode:
            old_content = ""
            if os.path.exists(filepath):
                try:
                    old_content = Path(filepath).read_text(encoding="utf-8")
                except: pass
            
            renderer.render_diff(filepath, old_content, content)
            
            if not renderer.confirm(f"Apply changes to {filepath}?"):
                return ToolResult("File writing aborted by user.", is_error=True)
                
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
            Path(filepath).write_text(content, encoding="utf-8")
            return ToolResult(f"Successfully wrote to {filepath}")
        except Exception as exc:
            return ToolResult(f"Failed to write file: {exc}", is_error=True)
