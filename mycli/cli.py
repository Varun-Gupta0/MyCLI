"""
mycli/cli.py
Entry point for My CLI — Phase 1.

Commands:
    mycli chat "<message>"   — one-shot chat with Ollama
    mycli chat               — interactive REPL session
"""

from __future__ import annotations

import click
from rich.console import Console

from mycli.models.ollama_client import OllamaClient, OllamaError
from mycli.agents._registry import load_agent, UnknownAgentError
from mycli.ui import renderer
from mycli.config import OLLAMA_DEFAULT_MODEL

console = Console()


# -----------------------------------------------------------------------
# CLI group
# -----------------------------------------------------------------------

@click.group(invoke_without_command=True)
@click.version_option("0.1.0", prog_name="mycli")
@click.pass_context
def cli(ctx: click.Context) -> None:
    """
    \b
    ███╗   ███╗██╗   ██╗     ██████╗██╗     ██╗
    ████╗ ████║╚██╗ ██╔╝    ██╔════╝██║     ██║
    ██╔████╔██║ ╚████╔╝     ██║     ██║     ██║
    ██║╚██╔╝██║  ╚██╔╝      ██║     ██║     ██║
    ██║ ╚═╝ ██║   ██║       ╚██████╗███████╗██║
    ╚═╝     ╚═╝   ╚═╝        ╚═════╝╚══════╝╚═╝

    My CLI — local-first AI-powered command-line OS.
    """
    if ctx.invoked_subcommand is None:
        repl()


# -----------------------------------------------------------------------
# `agent` command (Phase 2)
# -----------------------------------------------------------------------

from mycli.core.session import Session
from mycli.core.orchestrator import Orchestrator

@cli.command()
@click.argument("name")
@click.argument("task")
@click.option(
    "--file", "-f", "files",
    multiple=True,
    help="Files to inject into the agent's context.",
)
@click.option(
    "--model", "-m",
    help="Override the agent's default model.",
)
@click.option(
    "--safe/--unsafe",
    default=True,
    help="Enable/disable safety confirmation prompts (True by default).",
)
def agent(name: str, task: str, files: tuple[str, ...], model: str | None, safe: bool) -> None:
    """
    Run a task with a specific agent.

    \b
    Example:
        mycli agent coder "write a python sort" -f main.py
        mycli agent architect "run all integration tests" --unsafe
    """
    renderer.info(f"[CLI] Received input for agent '{name}' with safe_mode={safe}")
    try:
        agent_instance = load_agent(name, model_override=model)
    except UnknownAgentError as exc:
        renderer.error(str(exc))
        raise SystemExit(1)

    # Check Ollama is running before starting the task
    if not agent_instance.client.is_available():
        renderer.error(
            "Ollama is not running. Start it with: [bold]ollama serve[/bold]"
        )
        raise SystemExit(1)

    session = Session()
    orchestrator = Orchestrator(session, safe_mode=safe)

    try:
        # Pass the task to the orchestrator
        orchestrator.run_task(agent_instance, task, files=list(files))
    except OllamaError as exc:
        renderer.error(str(exc))
        raise SystemExit(1)
    except KeyboardInterrupt:
        renderer.warning("\nAgent run aborted by user.")

@cli.command()
def doctor() -> None:
    """Check system health for debugging."""
    renderer.rule("My CLI — Doctor")
    renderer.info("[CLI] Checking connections...")
    
    # Check Ollama
    client = OllamaClient()
    if client.is_available():
        renderer.success("Ollama: Running")
    else:
        renderer.error("Ollama: Unreachable")
        
    # Check OpenRouter
    from mycli.models.openrouter_client import OpenRouterClient
    from mycli.memory.embeddings import HAS_RAG_DEPS
    orc = OpenRouterClient()
    if orc.is_available():
        renderer.success("OpenRouter: Configure (Key found)")
    else:
        renderer.warning("OpenRouter: Not configured (No key)")
        
    if HAS_RAG_DEPS:
        renderer.success("RAG Deps: sentence-transformers & chromadb found")
    else:
        renderer.warning("RAG Deps: Missing")
        
    renderer.info("Doctor check complete.")

@cli.command()
def test_tools() -> None:
    """Verify core tool registries independently."""
    renderer.rule("Testing Tools")
    from mycli.tools._registry import _core_tools
    for name, tool in _core_tools.items():
        renderer.info(f"Loaded: [bold]{name}[/bold] -> {tool.description}")
    renderer.success("Tool registry OK.")

@cli.command(name="chat-lite")
@click.argument("message")
def chat_lite(message: str) -> None:
    """
    Lite Mode: Direct model call, no orchestrator, no tools. Used for baseline debug.
    """
    renderer.info(f"[CLI] Lite Mode initialized for query '{message}'")
    client = OllamaClient(model=OLLAMA_DEFAULT_MODEL)
    if not client.is_available():
        renderer.error("Ollama is not running.")
        raise SystemExit(1)
        
    renderer.info(f"Calling model {OLLAMA_DEFAULT_MODEL} baseline...")
    try:
        token_iter = client.chat_stream([{"role": "user", "content": message}])
        renderer.stream_response(token_iter)
    except Exception as e:
        renderer.error(f"[Model] Error: {e}")

@cli.command()
def index() -> None:
    """Index the project for semantic search (RAG)."""
    from mycli.core.session import Session
    from mycli.memory.embeddings import HAS_RAG_DEPS

    if not HAS_RAG_DEPS:
        renderer.error("RAG dependencies not found. Please pip install chromadb sentence-transformers")
        raise SystemExit(1)
    
    session = Session()
    renderer.info(f"Indexing project: {session.project_root}")
    try:
        session.indexer.index_project()
        renderer.success("Project indexed successfully!")
    except Exception as e:
        renderer.error(f"Failed to index: {e}")


from prompt_toolkit import PromptSession
from prompt_toolkit.styles import Style as PTStyle
from prompt_toolkit.history import FileHistory

@cli.command(name="chat")
@click.argument("message", required=False)
@click.option("--model", "-m", help="Model to use.")
def chat_command(message: str | None, model: str | None) -> None:
    """Deprecated: Use the main 'mycli' command for interactive mode."""
    if message:
        renderer.info("Direct chat is deprecated. Spinning up a quick session...")
        session = Session()
        orchestrator = Orchestrator(session)
        agent_instance = load_agent("coder", model_override=model)
        orchestrator.run_task(agent_instance, message)
    else:
        repl()

@cli.command()
@click.argument("name")
@click.argument("task")
@click.option("--file", "-f", "files", multiple=True)
@click.option("--model", "-m", help="Override model.")
@click.option("--safe/--unsafe", default=True)
def agent(name: str, task: str, files: tuple[str, ...], model: str | None, safe: bool) -> None:
    """One-shot agent execution."""
    session = Session()
    orchestrator = Orchestrator(session, safe_mode=safe)
    try:
        agent_instance = load_agent(name, model_override=model)
        orchestrator.run_task(agent_instance, task, files=list(files))
    except Exception as e:
        renderer.error(str(e))

def repl():
    """Persistent REPL mode."""
    renderer.rule("My CLI — Interactive REPL")
    renderer.info("Type your request. Slash commands: [bold]/agent, /context, /run, /exit[/bold]\n")
    
    session = Session()
    current_agent_name = "coder"
    safe_mode = True
    
    pt_session = PromptSession(history=FileHistory(".mycli_history"))
    pt_style = PTStyle.from_dict({
        'prompt': 'bold #00ffff',
        'suffix': '#888888',
    })

    while True:
        try:
            # Render status bar/info before prompt
            ctx_count = len(session.context._file_context)
            prompt_text = [
                ('class:prompt', f"● {current_agent_name}"),
                ('class:suffix', f" [{ctx_count} files] › "),
            ]
            
            user_input = pt_session.prompt(prompt_text, style=PTStyle.from_dict({
                'prompt': 'bold cyan',
                'suffix': 'dim white',
            })).strip()
            
        except (KeyboardInterrupt, EOFError):
            renderer.info("\nGoodbye!")
            break

        if not user_input:
            continue

        # Slash Commands
        if user_input.startswith("/"):
            parts = user_input.split()
            cmd = parts[0].lower()
            
            if cmd == "/exit":
                break
            elif cmd == "/agent":
                if len(parts) > 1:
                    current_agent_name = parts[1]
                    renderer.success(f"Switched agent to: [bold]{current_agent_name}[/bold]")
                else:
                    renderer.info(f"Current agent: {current_agent_name}")
            elif cmd == "/context":
                if len(parts) > 1:
                    path = parts[1]
                    if session.context.inject_file(path):
                        renderer.success(f"Injected: {path}")
                    else:
                        renderer.error(f"Could not find file: {path}")
                else:
                    renderer.info(f"Context files: {session.context._file_context}")
            elif cmd == "/verbose":
                renderer.set_verbosity(True)
                renderer.success("Verbose mode enabled (showing all reasoning).")
            elif cmd == "/quiet" or cmd == "/clean":
                renderer.set_verbosity(False)
                renderer.success("Quiet mode enabled (hiding reasoning panels).")
            elif cmd == "/run":
                task = " ".join(parts[1:]) if len(parts) > 1 else "run tests"
                _execute_with_orchestrator(session, current_agent_name, task, safe_mode)
            else:
                renderer.error(f"Unknown command: {cmd}")
            continue

        # Default: treat as task
        _execute_with_orchestrator(session, current_agent_name, user_input, safe_mode)

def _execute_with_orchestrator(session, agent_name, task, safe_mode):
    orchestrator = Orchestrator(session, safe_mode=safe_mode)
    try:
        agent_instance = load_agent(agent_name)
        orchestrator.run_task(agent_instance, task)
    except Exception as e:
        renderer.error(f"Execution error: {e}")

# Entry point logic to allow `mycli` to start REPL
@click.command(cls=click.Group)
@click.pass_context
def main(ctx):
    if ctx.invoked_subcommand is None:
        repl()
    else:
        cli()

if __name__ == "__main__":
    repl()
