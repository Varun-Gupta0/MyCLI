"""
mycli/tools/patch_tool.py
Phase 3 - Simple search and replace tool for patching files.
"""

from __future__ import annotations

from pathlib import Path

from mycli.tools.base_tool import BaseTool, ToolResult


class PatchTool(BaseTool):
    name = "patch_apply"
    description = (
        "Replace a string in a file. Format:\n"
        "filepath\n"
        "---SEARCH---\n"
        "exact_text_to_find\n"
        "---REPLACE---\n"
        "replacement_text"
    )

    def execute(self, arg: str, safe_mode: bool = True) -> ToolResult:
        parts = arg.split("---SEARCH---")
        if len(parts) != 2 or "---REPLACE---" not in parts[1]:
            return ToolResult(
                "Invalid format. Use filepath\\n---SEARCH---\\n...\\n---REPLACE---\\n...", 
                is_error=True
            )

        filepath = parts[0].strip()
        search_replace = parts[1].split("---REPLACE---")
        
        # Keep internal whitespace exactly as-is. Strip the leading/trailing newlines added by format separation.
        search_text = search_replace[0].strip("\n")
        replace_text = search_replace[1].strip("\n")

        import click
        from mycli.ui import renderer

        path = Path(filepath).resolve()
        if not path.exists():
            return ToolResult(f"File not found: {filepath}", is_error=True)

        try:
            content = path.read_text(encoding="utf-8")
            if search_text not in content:
                return ToolResult("Search text not found exactly in file.", is_error=True)

            new_content = content.replace(search_text, replace_text, 1)

            if safe_mode:
                renderer.render_diff(filepath, content, new_content)
                if not renderer.confirm(f"Apply patch to {filepath}?"):
                    return ToolResult("Patching aborted by user.", is_error=True)

            path.write_text(new_content, encoding="utf-8")
            return ToolResult(f"Successfully patched {filepath}")
        except Exception as e:
            return ToolResult(f"Failed to patch file: {e}", is_error=True)
