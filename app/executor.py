import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.models import AgentTask, PlanStep
from app.tool_registry import ToolRegistry
from app.utils.logger import get_logger

logger = get_logger(__name__)

MAX_STEPS = 15
MAX_OBSERVATION_CHARS = 4000

def _truncate(value: Any, limit: int = MAX_OBSERVATION_CHARS) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...[truncated]..."

def _is_inside_workspace(path: Path, workspace: Path) -> bool:
    try:
        path.resolve().relative_to(workspace.resolve())
        return True
    except ValueError:
        return False

def _validate_local_paths(tool_name: str, arguments: dict, workspace: Path) -> None:
    """
    Keep local file tools inside the selected workspace.
    """
    if tool_name not in {"list_files", "get_file_info", "read_file", "search_files"}:
        return 

    path_keys = []
    if "folder_path" in arguments:
        path_keys.append("folder_path")
    if "file_path" in arguments:
        path_keys.append("file_path")

    for key in path_keys:
        raw = arguments.get(key)
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError(f"{tool_name} requires a valid {key}.")

        path = Path(raw).expanduser().resolve()
        if not _is_inside_workspace(path, workspace):
            raise ValueError(
                f"Path escapes workspace for {tool_name}: {path}"
                f"(workspace={workspace})"
            )

def execute_step(
    registry: ToolRegistry,
    step: PlanStep,
    workspace: Path,
) -> Dict[str, Any]:
    """
    Run one planned step through the tool registry.
    """
    result: Dict[str, Any] = {
        "id": step.id,
        "goal": step.goal,
        "tool_name": step.tool_name,
        "arguments": step.arguments,
        "status": "skipped",
        "observation": None,
        "error": None,
    }

    if not step.tool_name:
        result["status"] = "skipped"
        result["observation"] = "No tool selected for this steps."
        return result

    try:
        _validate_local_paths(step.tool_name, step.arguments, workspace)
        logger.info("Executing steps %s with tool %s", step.id, step.tool_name)
        observation = registry.execute_tool(step.tool_name, step.arguments)
        result["status"] = "ok"
        result["observation"] = _truncate(observation)
    except Exception as exc:
        logger.warning("Step %s failed: %s", step.id, exc)
        result["status"] = "error"
        result["error"] = str(exc)
        result["observation"] = f"ERROR: {exc}"

    return result

def execute_plan(
    registry: ToolRegistry,
    plan: AgentTask,
    max_steps: int = MAX_STEPS,
) -> List[Dict[str, Any]]:
    """
    Execute planned steps in order and return observations.
    """
    workspace = Path(plan.workspace).expanduser().resolve()
    results: List[Dict[str, Any]] = []

    steps = plan.steps[:max_steps]
    for step in steps:
        results.append(execute_step(registry, step, workspace))

    return results