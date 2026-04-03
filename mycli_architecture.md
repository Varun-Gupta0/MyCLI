# 🖥️ My CLI — Architecture Blueprint

> **Version:** 1.0 | **Date:** 2026-03-24  
> A local-first, AI-powered command-line operating system built for autonomous developer assistance.

---

## 1. High-Level Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLI Entry Point                         │
│                     (Click-based REPL/Shell)                    │
└───────────────────────────┬─────────────────────────────────────┘
                            │
            ┌───────────────▼───────────────┐
            │         Orchestrator          │
            │  (Task planner + loop engine) │
            └───┬───────────┬───────────────┘
                │           │
    ┌───────────▼──┐   ┌────▼──────────────┐
    │ Agent System │   │  Context Manager  │
    │  (per-task)  │   │ (memory + history)│
    └───────┬──────┘   └────────┬──────────┘
            │                   │
    ┌───────▼──────────────────▼──────┐
    │           Model Router          │
    │  Ollama → OpenRouter → HF APIs  │
    └───────────────┬─────────────────┘
                    │
    ┌───────────────▼─────────────────┐
    │           Tool System           │
    │  File I/O | Shell | Search | ...│
    └───────────────┬─────────────────┘
                    │
    ┌───────────────▼─────────────────┐
    │       Plugin / Skill System     │
    │  Loadable agents, tools, skills │
    └─────────────────────────────────┘
```

### Data Flow (per request)

1. User types command → CLI parses intent
2. Orchestrator selects agent(s) and plans task
3. Context Manager injects relevant memory + project state
4. Model Router picks best LLM for the agent/task
5. Agent generates response / tool calls
6. Tool System executes actions (file edits, shell, search)
7. Observation fed back → loop continues until task complete
8. Output rendered to terminal

---

## 2. Folder Structure

```
mycli/
│
├── cli.py                     # Entry point (Click app)
├── config.py                  # Global config loader (YAML/env)
├── pyproject.toml
├── requirements.txt
│
├── core/
│   ├── orchestrator.py        # Main task loop (plan→act→observe)
│   ├── context_manager.py     # Session memory, project state
│   ├── model_router.py        # LLM selection and fallback logic
│   └── session.py             # Active session state
│
├── agents/
│   ├── base_agent.py          # Abstract agent base class
│   ├── coder.py
│   ├── debugger.py
│   ├── architect.py
│   ├── researcher.py
│   ├── image_gen.py
│   └── _registry.py           # Agent loader/registry
│
├── tools/
│   ├── base_tool.py           # Abstract tool base class
│   ├── file_tool.py           # Read/write/edit files
│   ├── shell_tool.py          # Terminal command execution
│   ├── search_tool.py         # Codebase/web search
│   ├── patch_tool.py          # Apply unified diffs
│   └── _registry.py           # Tool loader/registry
│
├── models/
│   ├── ollama_client.py       # Ollama HTTP client wrapper
│   ├── openrouter_client.py   # OpenRouter API client
│   └── huggingface_client.py  # HF Inference API client
│
├── skills/
│   ├── base_skill.py          # Abstract skill class
│   ├── build_api.py
│   ├── optimize_code.py
│   └── _registry.py
│
├── plugins/
│   ├── README.md              # Plugin authoring guide
│   └── example_plugin/
│       ├── agent.py
│       ├── tool.py
│       └── manifest.json
│
├── memory/
│   ├── short_term.py          # In-session conversation window
│   ├── long_term.py           # File-based persistent notes
│   └── embeddings.py          # (Phase 4) RAG vector store
│
├── ui/
│   ├── renderer.py            # Rich-based terminal output
│   └── prompts.py             # Input prompts / spinners
│
├── config/
│   ├── default.yaml           # Default settings
│   └── agents/
│       ├── coder.yaml
│       ├── debugger.yaml
│       └── …
│
└── tests/
    ├── test_router.py
    ├── test_tools.py
    └── test_agents.py
```

---

## 3. Development Phases

### Phase 1 — Minimal Working Shell *(Week 1–2)*

**Goal:** A working CLI that can chat with a local Ollama model and run basic tools.

**Features:**
- Click-based CLI entry point with `chat`, `run`, `help` commands
- Single-agent loop (no orchestrator yet — direct prompt → response)
- Ollama integration (streaming responses)
- File read/write tool
- Shell execution tool (sandboxed)
- Basic `Rich`-powered terminal output

**Deliverable:** `mycli chat "explain this file"` works end-to-end.

---

### Phase 2 — Agent System + Model Router *(Week 3–4)*

**Goal:** Multiple named agents, each with their own config and model routing.

**Features:**
- `BaseAgent` class with system prompt, model, and tool list
- Agent registry + YAML-based agent configs
- Model Router: Ollama primary → OpenRouter fallback
- Orchestrator: basic plan → act → observe loop (3-step max)
- Context Manager: sliding window conversation history
- Coder and Debugger agents

**Deliverable:** `mycli agent coder "add auth to my Flask API"` executes autonomously.

---

### Phase 3 — Full Project Awareness + Advanced Tools *(Week 5–6)*

**Goal:** The system reads and understands entire codebases.

**Features:**
- Project indexer: scans files, builds a file tree + symbol map
- Context injection: relevant files auto-selected per task
- Patch tool: apply diffs cleanly
- Search tool: regex/semantic search across project
- Researcher agent + Architect agent
- Hugging Face client for embeddings (context retrieval prep)

**Deliverable:** `mycli agent architect "redesign the DB layer"` reads the whole project and proposes changes.

---

### Phase 4 — Memory + RAG Context *(Week 7–8)*

**Goal:** Persistent memory across sessions; semantic retrieval.

**Features:**
- Long-term memory: append-only notes per project
- Embedding-based retrieval (ChromaDB or FAISS, local)
- HuggingFace embeddings (`sentence-transformers`)
- Automatic context selection for each prompt
- Session resumption

**Deliverable:** Agent recalls previous tasks and decisions.

---

### Phase 5 — Plugin + Skill System *(Week 9–10)*

**Goal:** Fully extensible system with loadable capabilities.

**Features:**
- Plugin manifest spec (`manifest.json`)
- Dynamic plugin/agent/tool loading at runtime
- Skill system: reusable named procedures
- Image generation agent (via HF `diffusers` or `black-forest-labs/flux`)
- CLI plugin install command: `mycli plugin install <path>`

**Deliverable:** Third-party plugins can extend My CLI without changing core code.

---

## 4. Core Modules Breakdown

| Module | Purpose | Inputs | Outputs | Dependencies |
|---|---|---|---|---|
| `cli.py` | Entry point, command routing | CLI args | Dispatches to orchestrator | Click |
| `orchestrator.py` | Plan→act→observe loop | User task, agent ID | Final result | Agents, Tools, Context |
| `context_manager.py` | Maintain conversation + project state | Messages, file tree | Enriched prompt | Short/long-term memory |
| `model_router.py` | Select LLM based on task/cost/availability | Task type, agent config | LLM client | Ollama, OpenRouter, HF clients |
| `session.py` | Hold all runtime state | Init params | Session object | All core modules |
| `_registry.py` (agents) | Discover and load agents dynamically | Plugin paths, config | Agent instances | YAML configs, base classes |
| `_registry.py` (tools) | Same for tools | Plugin paths | Tool instances | base classes |
| `renderer.py` | Format and display outputs | Text, diffs, tables | Terminal output | `rich` |

---

## 5. Agent System Design

### Agent Definition

Each agent is defined by a **YAML config** + an optional **Python class override**:

```yaml
# config/agents/coder.yaml
name: coder
description: "Writes and edits code"
model:
  primary: ollama/codellama:13b
  fallback: openrouter/anthropic/claude-3.5-sonnet
system_prompt: |
  You are an expert software engineer. You write clean, efficient code.
  You use tools to read files before editing them.
tools:
  - file_read
  - file_write
  - shell_exec
  - patch_apply
max_iterations: 10
```

### Agent Lifecycle

```
load_agent(name)
    → reads YAML config
    → resolves model via router
    → injects tools
    → returns Agent instance

agent.run(task, context)
    → builds prompt (system + context + task)
    → calls LLM → parses response
    → if tool_call → execute → feed observation back
    → repeat until: done | max_iterations | error
    → return final output
```

### Agent Registry

- Scans `agents/` + `plugins/*/agent.py` at startup
- Agents registered by name
- Invoked via: `mycli agent <name> "<task>"`

---

## 6. Model Routing Strategy

### Routing Decision Tree

```
Is this a code/logic task?
  ├── YES → Try Ollama (codellama/deepseek-coder)
  │         └── Fail/timeout? → OpenRouter (claude-3.5-sonnet / gpt-4o)
  └── NO →
        Is this image gen?
          ├── YES → HuggingFace (FLUX / SDXL)
          └── NO →
                Is this embeddings/similarity?
                  ├── YES → HuggingFace (sentence-transformers)
                  └── NO → Ollama (mistral/llama3) → fallback OpenRouter
```

### Router Config (per agent)

```yaml
model:
  primary: ollama/llama3:8b        # cheap, local, fast
  fallback: openrouter/gpt-4o      # complex reasoning
  embedding: huggingface/all-MiniLM-L6-v2
  image: huggingface/black-forest-labs/FLUX.1-dev
```

### Fallback Triggers

| Condition | Action |
|---|---|
| Ollama not running / model missing | Auto-fallback to OpenRouter |
| Response quality too low (self-eval) | Retry with stronger model |
| Task explicitly marked `complex` | Skip Ollama, use OpenRouter direct |
| Task type = `image` | Route to HF only |
| Task type = `embedding` | Route to HF only |

---

## 7. Context Management Plan

### Phase 1–2: Simple Sliding Window

- Last N messages kept in memory (default N=20)
- No persistence across sessions
- Project state: current working directory + file tree (2 levels)

```python
context = {
  "history": [...last 20 messages],
  "cwd": "/path/to/project",
  "file_tree": "...",
  "task": "current user task"
}
```

### Phase 3: Project Indexing

- On session start, scan project root
- Build symbol map: classes, functions, file summaries (via LLM or AST)
- Inject only **relevant** files per task (keyword heuristic first)

### Phase 4: RAG-Based Retrieval

- Embed all project files with `sentence-transformers`
- Store in local **ChromaDB** collection per project
- On each task: embed the query → retrieve top-K relevant chunks
- Inject retrieved context into prompt automatically

```
query_embedding = embed(task)
relevant_chunks = chroma.query(query_embedding, n_results=5)
prompt = system_prompt + relevant_chunks + history + task
```

---

## 8. Tool System Design

### Tool Interface

```python
class BaseTool:
    name: str
    description: str
    parameters: dict  # JSON schema

    def execute(self, **kwargs) -> ToolResult:
        ...
```

### Core Tools

| Tool | Description | Safety |
|---|---|---|
| `file_read` | Read file contents | Safe (read-only) |
| `file_write` | Write/overwrite file | Requires confirmation if >100 lines changed |
| `file_edit` | Apply targeted line-level edits | Requires confirmation |
| `patch_apply` | Apply unified diff | Requires confirmation |
| `shell_exec` | Run terminal command | Sandboxed; blocklist dangerous cmds |
| `search_files` | Regex/glob search across codebase | Safe |
| `web_search` | Query search engine (future) | Safe |

### Shell Safety Layer

```
BLOCKED_COMMANDS = ["rm -rf /", "mkfs", "dd if=", ":(){:|:&};:", "shutdown", ...]

def safe_exec(cmd):
    if any(blocked in cmd for blocked in BLOCKED_COMMANDS):
        raise SecurityError("Blocked command")
    if not user_confirmed(cmd):  # for destructive ops
        raise AbortedError
    return subprocess.run(cmd, shell=True, capture_output=True, timeout=30)
```

### Tool Execution Flow

```
LLM response contains: {"tool": "shell_exec", "args": {"cmd": "pytest tests/"}}
  → ToolRegistry.get("shell_exec")
  → safety_check(cmd)
  → execute()
  → return stdout/stderr as observation
  → feed back into agent loop
```

---

## 9. Plugin / Extension System

### Plugin Structure

```
plugins/my_plugin/
├── manifest.json       # metadata + declared capabilities
├── agent.py            # (optional) custom Agent subclass
├── tool.py             # (optional) custom Tool subclass
└── skill.py            # (optional) Skill definition
```

### Manifest Schema

```json
{
  "name": "my_plugin",
  "version": "1.0.0",
  "description": "Does something useful",
  "provides": {
    "agents": ["my_agent"],
    "tools": ["my_tool"],
    "skills": ["my_skill"]
  },
  "requires": ["requests", "beautifulsoup4"]
}
```

### Plugin Loader

- On startup: scan `plugins/` dir + `~/.mycli/plugins/`
- Load each `manifest.json` → import declared Python modules
- Register agents/tools/skills into their respective registries
- `mycli plugin install <path|url>` copies plugin + installs deps

### Plugin Isolation

- Each plugin runs in the same process but with scoped config
- Future: subprocess isolation for untrusted plugins

---

## 10. Skill System Design

### What is a Skill?

A **Skill** is a named, reusable multi-step procedure that an agent can invoke — higher-level than a single tool call, lower-level than a full agent task.

Examples: `build_rest_api`, `write_unit_tests`, `optimize_for_production`, `add_docker`

### Skill Structure

```python
class BaseSkill:
    name: str
    description: str
    required_tools: list[str]

    def run(self, agent: BaseAgent, context: dict, **kwargs) -> str:
        """Execute multi-step procedure using agent + tools."""
        ...
```

### Skill Invocation

```
# User says: "add docker to this project"
→ Orchestrator detects skill keyword
→ Loads skill: add_docker
→ skill.run(agent=coder_agent, context=current_context)
    → Step 1: file_read("requirements.txt")
    → Step 2: LLM generates Dockerfile
    → Step 3: file_write("Dockerfile", content)
    → Step 4: file_write("docker-compose.yml", content)
    → Step 5: shell_exec("docker build .")
→ Returns summary of actions taken
```

### Skill Registry

- Skills live in `skills/` + plugins
- Discovered and loaded same as agents/tools
- Invokable by name: `mycli skill build_api`
- Skills are listed: `mycli skills list`

---

## 11. Tech Stack Decisions

| Layer | Choice | Reason |
|---|---|---|
| CLI Framework | **Click** | Clean, composable, well-documented |
| Terminal UI | **Rich** | Markdown, syntax highlighting, spinners |
| Local LLM | **Ollama** | Simple HTTP API, model management built-in |
| Remote LLM | **OpenRouter** | Multi-model, OpenAI-compatible API |
| Specialized ML | **HuggingFace Inference API** | Embeddings, image gen, pipelines |
| Embeddings/RAG | **ChromaDB** (Phase 4) | Local-first, no infra needed |
| Config format | **YAML** | Human-friendly, nested structure |
| Testing | **pytest** | Standard, composable |
| Packaging | **pyproject.toml** | Modern Python packaging |

---

## 12. Future Improvements (Post-MVP)

| Feature | Description |
|---|---|
| **Web Search Tool** | Integrate SerpAPI or DuckDuckGo for live research |
| **Browser Control** | Playwright-based web automation agent |
| **Voice Input** | Whisper-based speech-to-text for voice commands |
| **Multi-agent Tasks** | Orchestrate multiple parallel agents on sub-tasks |
| **Fine-tune Routing** | Self-evaluation of LLM outputs to auto-upgrade model |
| **Workflow Recorder** | Record and replay successful task sequences |
| **Task Queue** | Background async task execution |
| **Remote Sync** | Sync memory/context to cloud (optional, user-controlled) |
| **GUI Dashboard** | Optional web UI (FastAPI + React) alongside CLI |
| **MCP Integration** | Connect to Model Context Protocol servers as tool sources |

---

## Summary: Development Priority Order

```
Phase 1: Chat + file tools + shell  →  Working CLI
Phase 2: Agents + router            →  Multi-agent system
Phase 3: Project awareness          →  Codebase understanding
Phase 4: RAG memory                 →  Persistent intelligence
Phase 5: Plugins + skills           →  Extensible platform
```

> **Principle:** Every phase ships a working, usable system. Never break the shell for future features.
