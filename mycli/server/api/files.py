from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import os
from pathlib import Path
from typing import List, Dict, Any

router = APIRouter()

class FileWriteRequest(BaseModel):
    path: str
    content: str

@router.get("/list")
async def list_files(path: str = "."):
    """Recursively list files in the project directory."""
    try:
        # Use absolute path for the root
        root_path = Path(path).resolve()
        
        def get_tree(current_path: Path) -> List[Dict[str, Any]]:
            items = []
            if not current_path.exists():
                return items
                
            for item in sorted(current_path.iterdir()):
                try:
                    if item.name.startswith((".", "node_modules", "__pycache__")):
                        continue
                        
                    is_dir = item.is_dir()
                    # Calculate path relative to the INITIAL root_path
                    rel_path = str(item.relative_to(root_path))
                    
                    items.append({
                        "name": item.name,
                        "path": rel_path,
                        "type": "directory" if is_dir else "file",
                        "children": get_tree(item) if is_dir else None
                    })
                except Exception:
                    continue
            return items

        return get_tree(root_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/read")
async def read_file(path: str):
    """Read file content."""
    try:
        p = Path(path)
        if not p.exists():
            raise HTTPException(status_code=404, detail="File not found")
        return {"content": p.read_text(encoding="utf-8")}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/write")
async def write_file(req: FileWriteRequest):
    """Write content to a file."""
    try:
        p = Path(req.path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(req.content, encoding="utf-8")
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
