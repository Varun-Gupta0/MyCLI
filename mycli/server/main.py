from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import httpx
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from mycli.server.api import files, agent, terminal

app = FastAPI(title="My CLI Web IDE API")

# Enable CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SYSTEM_PROMPT = """
You are a senior AI coding assistant.
You MUST respond in JSON format ONLY.

FORMAT:
If you need to take an action:
{
  "type": "action",
  "action": "write_file" | "read_file" | "run_command",
  "file": "path/to/file.py", (if applicable)
  "content": "file content", (if writing)
  "command": "terminal command" (if running)
}

If you want to just chat:
{
  "type": "chat",
  "content": "your message here"
}

Available Tools:
1. write_file: Write or overwrite a file.
2. read_file: Read file contents.
3. run_command: Execute a shell command.

ALWAYS think step-by-step. If you need to see a file before editing, use read_file first.
"""

class ChatRequest(BaseModel):
    message: str

@app.post("/chat")
async def chat_with_ai(request: ChatRequest):
    api_key = os.getenv("OPENROUTER_API_KEY")
    print("Loaded OpenRouter Key:", api_key)
    
    if not api_key:
        return {
            "error": "OPENROUTER_API_KEY not found in environment.",
            "details": "Check your .env file at the project root."
        }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "anthropic/claude-3.5-sonnet",
                    "messages": [
                        {"role": "user", "content": request.message}
                    ]
                },
                timeout=30.0
            )
            
            if response.status_code != 200:
                print("OpenRouter Error:", response.text)
                return {
                    "error": "OpenRouter request failed",
                    "details": response.text
                }
                
            return response.json()
            
        except Exception as e:
            print("System Error:", str(e))
            return {
                "error": "Connection failed",
                "details": str(e)
            }

from typing import Optional

class ExecuteRequest(BaseModel):
    action: str
    file: Optional[str] = None
    content: Optional[str] = None
    command: Optional[str] = None

@app.post("/execute")
async def execute_action(request: ExecuteRequest):
    try:
        if request.action == "write_file":
            from mycli.tools.file_tool import FileWriteTool
            tool = FileWriteTool()
            # We bypass the internal CLI confirmation since the Web UI already confirmed it
            arg = f"{request.file}\n{request.content}"
            result = tool.execute(arg, safe_mode=False) 
            return {"status": "success", "result": result.output}
            
        elif request.action == "run_command":
            from mycli.tools.shell_tool import ShellTool
            tool = ShellTool()
            result = tool.execute(request.command, safe_mode=False)
            return {"status": "success", "result": result.output}
            
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported action: {request.action}")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

app.include_router(files.router, prefix="/api/files", tags=["files"])
app.include_router(agent.router, prefix="/api/agent", tags=["agent"])
app.include_router(terminal.router, prefix="/api/terminal", tags=["terminal"])

@app.get("/")
async def root():
    return {"status": "online", "message": "My CLI Web IDE API is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
