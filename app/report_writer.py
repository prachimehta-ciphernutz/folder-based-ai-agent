from datetime import datetime, timezone
from pathlib import Path 
from typing import Any, Dict, List

from config.settings import settings

def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

def _reports_dir() -> Path:
    """
    Store reports in the project reports/ folder
    (Folder-Based_AI-Agent/reports on Mac, /mnt/mac-project/reports in Ubuntu).

    The folder must already exists on the MAc share.
    """
    path = settings.reports_dir
    if not path.exists():
        raise FileNotFoundError(
            f"Reports folder not found: {path}."
        )
    return path

def _collect_files(observations: List[Dict[str, Any]]) -> List[str]:
    files: List[str] = []
    for step in observations:
        if step.get("status") != "ok":
            continue
        args = step.get("arguments") or {}
        for key in ("file_path", "folder_path"):
            value = args.get(key)
            if isinstance(value, str) and value not in files:
                files.append(value)

    return files

def _collect_mcp_tools(observations: List[Dict[str, Any]]) -> List[str]:
    local = {"list_files", "get_file_info", "read_file", "search_files"}
    names: List[str] = []

    for step in observations:
        name = step.get("tool_name")
        if name and name not in local and name not in names:
            names.append(name)
    return names

def write_report(result: Dict[str, Any]) -> Path:
    """
    Write a Markdown report for one agent run and return its path.
    """
    task_id = result.get("task_id", "unknown")
    task = result.get("task", "")
    workspace = result.get("workspace", "")
    final_answer = result.get("final_answer", "")
    observations = result.get("observations", [])
    verification = result.get("verification", {})
    plan = result.get("plan", {})

    files = _collect_files(observations)
    mcp_tools = _collect_mcp_tools(observations)

    steps_lines = []
    for step in observations:
        steps_lines.append(
            f"- Step {step.get('id')}: `{step.get('status')}` | "
            f"`{step.get('tool_name')}` | {step.get('goal')}"
        )
    steps_block = "\n".join(steps_lines) if steps_lines else "- None"

    files_block = "\n".join(f"- `{path}`" for path in files) if files else "- None"
    mcp_block = (
        "\n".join(f"- `{name}`" for name in mcp_tools) if mcp_tools else "- None"
    )

    status = "completed"
    if verification.get("decision") == "fail":
        status = "failed"

    content = f"""# Project Analysis Report

## Task objective
{task}

## Workspace
`{workspace}`

## Task ID
`{task_id}`

## Status
`{status}`

## Plan summary
{plan.get("summary", "No plan summary available.")}

## Files analyzed
{files_block}

## MCPFS tools used
{mcp_block}

## Execution steps
{steps_block}

## Verification
- Decision: `{verification.get("decision", "n/a")}`
- Reason: {verification.get("reason" "n/a")}

## Findings
{final_answer}

## Recommendations
- Review the findings above against the project goals.
- Fix any failed steps noted in execution if more detail is needed.
- Re-run the agent after major code changes for an updated report.

## Generated at
`{datetime.now(timezone.utc).isoformat()}`
"""

    report_path = _reports_dir() / f"project_analysis_{_utc_stamp()}.md"
    report_path.write_text(content, encoding="utf-8")
    return report_path