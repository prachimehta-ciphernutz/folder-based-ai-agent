from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.agent import run
from app.memory.memory_manager import MemoryManager
from app.tools.local_files import list_files
from config.settings import settings

app = FastAPI(
    title="Folder-Based AI Agent",
    description="Analyze a project folder with local tools and MCPFS docs tools.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TaskRequest(BaseModel):
    task: str = Field(..., min_length=1, description="Natural-language task")
    workspace: Optional[str] = Field(
        default=None,
        description="Project folder path. Defaults to sample_project."
    )

class TaskCreateResponse(BaseModel):
    task_id: str
    status: str
    workspace: str
    final_answer: str
    report_path: Optional[str] = None

@app.get("/")
def root() -> Dict[str, str]:
    return {
        "message": "Folder-Based AI Agent API",
        "docs": "/docs"
    }

@app.post("/tasks", response_model=TaskCreateResponse)
def create_task(request: TaskRequest) -> TaskCreateResponse:
    """
    Run the agent on a task (synchronous for this phase).
    """
    workspace = request.workspace or str(
        settings.workspace_dir / "sample_project"
    )
    workspace_path = Path(workspace).expanduser().resolve()

    if not workspace_path.exists() or not workspace_path.is_dir():
        raise HTTPException(
            status_code=400,
            detail=f"Workspace not found: {workspace_path}",
        )

    try:
        result = run(task=request.task, workspace=workspace_path)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return TaskCreateResponse(
        task_id=result["task_id"],
        status="completed",
        workspace=result["workspace"],
        final_answer=result["final_answer"],
        report_path=result.get("report_path"),
    )

@app.get("/tasks/{task_id}")
def get_task_status(task_id: str) -> Dict[str, Any]:
    """
    Return task status and basic metadata from SQLite memory.
    """
    memory = MemoryManager()
    task = memory.get_task(task_id)

    if task is None:
        raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")

    return {
        "task_id": task["id"],
        "task": task["task"],
        "workspace": task["workspace"],
        "status": task["status"],
        "created_at": task["created_at"],
        "updated_at": task["updated_at"],
        "error": task.get("error"),
    }

@app.get("/tasks/{task_id}/result")
def get_task_result(task_id: str) -> Dict[str, Any]:
    """
    Return final answer, steps, and related saved data.
    """
    memory = MemoryManager()
    task = memory.get_task(task_id)

    if task is None:
        raise HTTPException(status_code=404, detail=f"Task not found: {task_id}")

    return {
        "task_id": task["id"],
        "task": task["task"],
        "workspace": task["workspace"],
        "status": task["status"],
        "summary": task.get("summary"),
        "final_answer": task.get("final_answer"),
        "error": task.get("error"),
        "steps": task.get("steps", []),
        "plan_json": task.get("plan_json"),
    }

@app.get("/workspace/files")
def list_workspace_files(
    workspace: Optional[str] = None,
) -> Dict[str, Any]:
    """
    List files in a workspace folder.
    """
    workspace_path = Path(
        workspace or str(settings.workspace_dir / "sample_project")
    ).expanduser().resolve()

    if not workspace_path.exists() or not workspace_path.is_dir():
        raise HTTPException(
            status_code=400,
            detail=f"Workspace not found: {workspace_path}",
        )

    try:
        files = list_files(str(workspace_path))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "workspace": str(workspace_path),
        "files": files,
    }