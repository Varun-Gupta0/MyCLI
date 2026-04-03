# My CLI — Phase 1

> Local-first AI-powered command-line OS

## Requirements
- Python 3.10+
- [Ollama](https://ollama.com) running locally (`ollama serve`)
- A pulled model, e.g. `ollama pull llama3:8b`

## Install

```bash
pip install -e .
```

## Usage

```bash
# One-shot chat
mycli chat "explain recursion in simple terms"

# Use a specific model
mycli chat --model mistral:7b "write a Python quicksort"

# Interactive REPL
mycli chat
```
