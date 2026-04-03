"""
mycli/ui/renderer.py
Rich-based terminal renderer.
Phase 1 — stream tokens, print status messages.
"""

from __future__ import annotations
from typing import Iterator, Any

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text
from rich.live import Live
from rich.syntax import Syntax
from rich.table import Table
import queue

console = Console()
VERBOSE_MODE = True
REGISTERED_CALLBACKS = []
INTERACTIVE_REPLY_QUEUE = queue.Queue()

def register_callback(callback: Callable[[str, Any], None]):
    """Register a function to receive all rendering events (for WebSockets, etc.)"""
    REGISTERED_CALLBACKS.append(callback)

def unregister_callback(callback: Callable[[str, Any], None]):
    """Remove a registered callback."""
    if callback in REGISTERED_CALLBACKS:
        REGISTERED_CALLBACKS.remove(callback)

def _dispatch(event_type: str, content: Any):
    for cb in REGISTERED_CALLBACKS:
        try:
            cb(event_type, content)
        except:
            pass

def confirm(prompt: str) -> bool:
    """Prompt the user for confirmation. Works in terminal and web."""
    _dispatch("confirm", prompt)
    
    # If we have registered callbacks (Web mode), wait for the queue
    if REGISTERED_CALLBACKS:
        try:
            # Wait for a response from the WebSocket handler via the global queue
            # Timeout after 5 minutes to prevent forever-hangs
            return INTERACTIVE_REPLY_QUEUE.get(timeout=300)
        except queue.Empty:
            return False
            
    # Fallback to terminal input (CLI mode)
    import click
    return click.confirm(f"\n{prompt}", default=False)

def set_verbosity(verbose: bool) -> None:
    global VERBOSE_MODE
    VERBOSE_MODE = verbose

def render_panel(content: str, title: str, style: str = "cyan") -> None:
    """Render a content block inside a primary panel."""
    _dispatch("panel", {"title": title, "content": content})
    if not VERBOSE_MODE and title in ["Plan", "Reflection", "Next Step"]:
        return
    # Convert text to Markdown if it looks like it
    md = Markdown(content)
    panel = Panel(md, title=f"[bold]{title}[/bold]", border_style=style, padding=(1, 2))
    console.print(panel)

def render_diff(filepath: str, old_content: str, new_content: str) -> None:
    """Render a unified diff preview using Rich."""
    _dispatch("diff", {"path": filepath, "old": old_content, "new": new_content})
    import difflib
    diff = difflib.unified_diff(
        old_content.splitlines(),
        new_content.splitlines(),
        fromfile=f"a/{filepath}",
        tofile=f"b/{filepath}",
        lineterm=""
    )
    diff_text = "\n".join(list(diff))
    if not diff_text:
        info(f"No changes detected for {filepath}")
        return
        
    syntax = Syntax(diff_text, "diff", theme="monokai", background_color="default")
    panel = Panel(syntax, title=f"[bold yellow]Diff Preview: {filepath}[/bold yellow]", border_style="yellow")
    console.print(panel)

def status_bar(message: str = "Thinking..."):
    """Context manager for the status bar."""
    _dispatch("status", message)
    return console.status(f"[bold cyan]{message}[/bold cyan]", spinner="dots")

# ------------------------------------------------------------------
# Token streaming
# ------------------------------------------------------------------

def stream_response(token_iter: Iterator[str]) -> str:
    """
    Print streaming tokens in a 'Live' block to ensure smooth rendering.
    Automatically detects ReAct tags ([Plan], [Reflection], etc.) to apply styling.
    """
    full_response = ""
    
    # We use Live to prevent flickering and handle ANSI better
    with Live(Text(""), console=console, refresh_per_second=20, vertical_overflow="visible") as live:
        for token in token_iter:
            full_response += token
            _dispatch("token", token)
            # We don't want to render Markdown until the end because it flickers, 
            # but we can print the raw text with a distinct style
            display_text = Text(full_response, style="italic dim")
            live.update(display_text)
            
    # Final render: Parse for ReAct blocks and render panels
    console.print()
    clean_response(full_response)
    return full_response

def clean_response(text: str) -> None:
    """Splits the full response into [Tag] sections and renders them as panels."""
    import re
    # Match blocks like [Plan] ... until the next [Tag]
    pattern = r"\[(Plan|Reflection|Next Step|Action|Observation)\](.*?)(?=\[(?:Plan|Reflection|Next Step|Action|Observation)\]|$)"
    matches = re.findall(pattern, text, re.DOTALL)
    
    if not matches:
        # Fallback to plain markdown if no tags found
        render_markdown(text)
        return

    for tag, content in matches:
        style = "cyan"
        if tag == "Plan": style = "blue"
        elif tag == "Action": style = "magenta"
        elif tag == "Reflection": style = "yellow"
        elif tag == "Observation": style = "green"
        
        content = content.strip()
        if content:
            render_panel(content, tag, style=style)

# ------------------------------------------------------------------
# Status / info helpers
# ------------------------------------------------------------------

def info(message: str) -> None:
    console.print(f"[bold blue]ℹ[/bold blue] {message}")

def success(message: str) -> None:
    console.print(f"[bold green]✔[/bold green] {message}")

def warning(message: str) -> None:
    console.print(f"[bold yellow]⚠[/bold yellow] {message}")

def error(message: str) -> None:
    console.print(f"[bold red]✖[/bold red] {message}")

def render_markdown(text: str, title: str = "") -> None:
    """Render text as Markdown inside a panel."""
    md = Markdown(text)
    panel = Panel(md, title=title, border_style="cyan", padding=(1, 2))
    console.print(panel)

def rule(title: str = "") -> None:
    console.rule(title, style="dim cyan")
