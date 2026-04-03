"""
mycli/core/orchestrator.py
Phase 3 - Coordinates agents, tools, and the plan -> act -> observe loop.
"""

from __future__ import annotations

import json
import re

from mycli.core.session import Session
from mycli.agents.base_agent import BaseAgent
from mycli.tools._registry import load_tool
from mycli.ui import renderer


class Orchestrator:
    """
    The main driver loop for autonomous agents.
    """

    def __init__(self, session: Session, safe_mode: bool = True) -> None:
        self.session = session
        self.safe_mode = safe_mode

    def run_task(self, agent: BaseAgent, task: str, files: list[str] | None = None) -> str:
        """
        Execute a task with the given agent.
        """
        renderer.info(f"[Orchestrator] Starting task '{task}' with Agent: {agent.config.name} (Safe Mode: {self.safe_mode})")

        if files:
            for f in files:
                ok = self.session.context.inject_file(f)
                if ok:
                    renderer.info(f"[Context] Injected initial file: {f}")
                else:
                    renderer.warning(f"[Context] Failed to find file: {f}")

        # Seed the context
        self.session.context.add_user(task)

        # Auto-inject RAG context before the first iteration
        if hasattr(self.session, "indexer"):
            try:
                snippets = self.session.indexer.query(task)
                for snippet in snippets:
                    self.session.context._file_context.append(snippet)
                if snippets:
                    renderer.info(f"[Context] Auto-injected {len(snippets)} relevant snippets via RAG.")
            except Exception as e:
                renderer.warning(f"[RAG] Search failed or disabled: {e}")

        # Filter and rank all injected files down to the top 5
        self.session.context.filter_context(task, max_files=5)

        system_prompt = agent._build_system_prompt()
        max_iterations = getattr(agent.config, "max_iterations", 6)

        response = ""
        previous_tool_call = None
        consecutive_same_tools = 0

        for iteration in range(max_iterations):
            messages = self.session.context.build_messages(system_prompt=system_prompt)

            with renderer.status_bar(f"Agent '{agent.config.name}' is thinking... (Step {iteration+1})"):
                try:
                    token_iter = agent.client.chat_stream(messages, model=agent.config.model)
                    response = renderer.stream_response(token_iter)
                except Exception as e:
                    renderer.error(f"Model communication failed: {e}")
                    break

            self.session.context.add_assistant(response)
            self.session.context.clear_file_context()
            
            # Check for early exit
            if "[DONE]" in response or "Task complete" in response:
                renderer.success(f"[Orchestrator] Task marked as [DONE] by {agent.config.name}.")
                break

            # Attempt to extract tool call
            tool_call, parse_error = self._extract_tool_call(response)
            
            if tool_call:
                # Loop detection:
                if tool_call == previous_tool_call:
                    consecutive_same_tools += 1
                else:
                    consecutive_same_tools = 0
                previous_tool_call = tool_call
                
                if consecutive_same_tools >= 2:
                    renderer.warning("[Orchestrator] Agent is stuck in a loop. Aborting task early.")
                    self.session.context.add_user("[Observation]\nYou are stuck in a loop repeating the same action. Try a different approach or output [DONE].")
                    continue
                    
                self._execute_tool(tool_call)
            elif parse_error:
                # The model tried to use a tool but fumbled the JSON syntax
                renderer.warning(f"[Orchestrator] Found malformed JSON: {parse_error}")
                self.session.context.add_user(f"[Observation]\nYour JSON format is invalid: {parse_error}. Please use ```json ... ``` exactly.")
            else:
                renderer.info(f"[Orchestrator] No tool action detected. Agent is pausing.")
                self.session.context.add_user("[Observation]\nYou didn't supply an [Action] block. If you are finished, output [DONE].")
                
        return response

    def _extract_tool_call(self, text: str) -> tuple[dict | None, str | None]:
        """Returns (parsed_dict, error_string)"""
        match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(1))
                if isinstance(data, dict) and "tool" in data:
                    return data, None
                else:
                    return None, "JSON parsed successfully, but missing 'tool' field."
            except json.JSONDecodeError as e:
                return None, f"JSONDecodeError: {str(e)}"
        return None, None

    def _execute_tool(self, tool_call: dict) -> None:
        tool_name = tool_call.get("tool", "")
        tool_arg = str(tool_call.get("arg", ""))
        
        tool_instance = load_tool(tool_name)
        if tool_instance:
            renderer.info(f"[Tool:{tool_name}] Executing with arg: {repr(tool_arg)[:50]}...")
            result = tool_instance.execute(tool_arg, safe_mode=self.safe_mode)
            observation = f"[Observation]\nTool '{tool_name}' returned:\n{result.output}"
        else:
            observation = f"[Observation]\nTool '{tool_name}' not found. Check your tools list."
            result = None
            
        if result and result.is_error:
            renderer.error(f"[Result] Error: {result.output}")
        elif result:
            renderer.success(f"[Result] Success")
            
        self.session.context.add_user(observation)
