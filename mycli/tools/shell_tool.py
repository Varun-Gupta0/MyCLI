"""
mycli/tools/shell_tool.py
Phase 3 — Safe shell execution.
"""

from __future__ import annotations

import subprocess

from mycli.tools.base_tool import BaseTool, ToolResult

BLOCKED_COMMANDS = [
    "rm -rf /",
    "mkfs",
    "dd if=",
    ":(){:|:&};:",
    "shutdown",
    "reboot",
]

import click
from mycli.ui import renderer

class ShellTool(BaseTool):
    name = "shell_exec"
    description = "Execute a terminal command. Argument: the command string."

    def execute(self, arg: str, safe_mode: bool = True) -> ToolResult:
        cmd = arg.strip()
        
        # Simple safety check
        if any(blocked in cmd for blocked in BLOCKED_COMMANDS):
            return ToolResult(f"Blocked dangerous command: {cmd}", is_error=True)
            
        if safe_mode:
            renderer.warning(f"[Safe Mode] Tool 'shell_exec' wants to execute:\n  {cmd}")
            try:
                if not click.confirm("Allow this command to run?", default=False):
                    return ToolResult("Command execution aborted by user.", is_error=True)
            except click.Abort:
                return ToolResult("Command execution aborted by user.", is_error=True)

            
        try:
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            output = result.stdout.strip()
            if result.stderr.strip():
                output += f"\nSTDERR:\n{result.stderr.strip()}"
                
            if result.returncode != 0:
                return ToolResult(
                    f"Command failed with exit code {result.returncode}:\n{output}",
                    is_error=True
                )
                
            return ToolResult(output or "Command executed successfully (no output).")
            
        except subprocess.TimeoutExpired:
            return ToolResult("Command timed out after 30 seconds.", is_error=True)
        except Exception as exc:
            return ToolResult(f"Error executing command: {exc}", is_error=True)
