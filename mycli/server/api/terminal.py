from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import subprocess
import os

router = APIRouter()

class CommandRequest(BaseModel):
    command: str
    cwd: str = "."

@router.post("/run")
async def run_command(request: CommandRequest):
    try:
        # Resolve path
        cwd = os.path.abspath(request.cwd)
        
        # Execute command
        result = subprocess.run(
            request.command,
            shell=True,
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=30 # Safety timeout
        )
        
        return {
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exitCode": result.returncode
        }
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="Command timed out after 30 seconds.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
