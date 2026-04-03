from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import json
import asyncio
from typing import Any

from mycli.core.session import Session
from mycli.core.orchestrator import Orchestrator
from mycli.agents._registry import load_agent
from mycli.ui import renderer

router = APIRouter()

@router.websocket("/ws")
async def agent_socket(websocket: WebSocket):
    await websocket.accept()
    
    session = Session()
    orchestrator = Orchestrator(session) # Pass session to orchestrator
    
    def ws_callback(event_type: str, content: Any):
        try:
            asyncio.create_task(websocket.send_json({
                "type": event_type,
                "content": content
            }))
        except: pass

    renderer.register_callback(ws_callback)
    
    try:
        while True:
            data = await websocket.receive_text()
            request = json.loads(data)
            
            # Handle user approval for file edits
            if request.get("type") == "approval":
                renderer.INTERACTIVE_REPLY_QUEUE.put(request.get("content", False))
                continue

            task = request.get("task")
            agent_name = request.get("agent", "coder")
            context_file = request.get("contextFile") # Path of currently open file
            context_content = request.get("contextContent") # Content of currently open file
            
            if not task:
                continue
            
            # Inject context if provided
            if context_file and context_content:
                # Mock a file read if necessary or just inject into context
                session.context.add_user(f"[Context] User is currently looking at `{context_file}`.")
                session.context.add_user(f"Current content of `{context_file}`:\n```\n{context_content}\n```")

            # Load the agent object
            agent = load_agent(agent_name)
            
            loop = asyncio.get_running_loop()
            # Run the agent task
            await loop.run_in_executor(None, orchestrator.run_task, agent, task)
            
            await websocket.send_json({"type": "done", "content": "Task completed."})
            
    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "content": str(e)})
        except: pass
    finally:
        renderer.unregister_callback(ws_callback)
