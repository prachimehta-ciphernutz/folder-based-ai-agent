import json
from pathlib import Path
from typing import Any, Dict, List

from app.report_writer import write_report
from app.executor import execute_plan
from app.llm import get_llm_client
from app.memory.memory_manager import MemoryManager
from app.planner import create_plan
from app.tool_registry import create_tool_registry
from app.tools.local_files import list_files
from app.utils.logger import get_logger
from app.verifier import verify_observations

logger = get_logger(__name__)

SUMMARY_SYSTEM_PROMPT = """
You are a folder-based AI project assistant.

Using the original task, the pla, and the tool observations,
write a clear final answer for the user.

Rules:
1. Base the answer onlt on the observations.
2. Do not invent files or code that were not observed.
3. If some steps failed, say what could not be verified.
4. Keep it concise and useful.
""".strip()

def _build_summary_prompt(
    task: str,
    workspace: Path,
    plan_json: str,
    observations: List[Dict[str, Any]],
    verification: Dict[str, Any],
) -> str:
    obs_text = json.dumps(observations, indent=2, default=str)
    verification_text = json.dumps(verification, indent=2, default=str)
    return f"""
User task:
{task}

Workspace:
{workspace}

Plan:
{plan_json}

Tool observations:
{obs_text}

Verification:
{verification_text}

Write the final answer now.
""".strip()

def _folder_listing(workspace_path: Path) -> str:
    return json.dumps(
        list_files(str(workspace_path)),
        indent=2,
        default=str,
    )

def run(task: str, workspace: str | Path) -> Dict[str, Any]:
    """
    Full Phase 5 loop:
    1) create task record
    2)list workspace files
    3) create plan
    4) execute tools
    5) verify results
    6) retry once if paths were wrong
    7) summarize, save memory, write Markdown report
    """
    workspace_path = Path(workspace).expanduser().resolve()
    if not workspace_path.exists() or not workspace_path.is_dir():
        raise FileNotFoundError(f"Workspace not found: {workspace_path}")

    memory = MemoryManager()
    task_id = memory.create_task(task=task, workspace=str(workspace_path))

    try:
        registry = create_tool_registry()
        tools = registry.list_tools()
        listing = _folder_listing(workspace_path)

        plan = create_plan(task=task, workspace=workspace_path, tools=tools, folder_listing=listing,)
        logger.info("Plan created with %s steps", len(plan.steps))
        memory.save_plan(task_id, plan.model_dump())

        observations = execute_plan(registry, plan)
        for step in observations:
            memory.save_step(task_id, step)

        verification = verify_observations(task, observations)
        logger.info(
            "Verification decision=%s reason=%s",
            verification["decision"],
            verification["reason"],
        )

        # one retry if the planner used missing paths
        if verification["decision"] == "retry":
            logger.info("Retrying plan with refreshed folder listing")
            listing = _folder_listing(workspace_path)
            plan = create_plan(
                task=(
                    f"{task}\n\n"
                    "Previous plan used missing paths."
                    "Use ONLY paths from the listing"
                ),
                workspace=workspace_path,
                tools=tools,
                _folder_listing=listing,
            )
            memory.save_plan(task_id, plan.model_dump())

            observations = execute_plan(registry, plan)
            for step in observations:
                memory.save_step(task_id, step)

            verification = verify_observations(task, observations)
            logger.info(
                "Retry verification decision=%s reason=%s",
                verification["decision"],
                verification["reason"],
            )

        if verification["decision"] == "fail":
            reason = verification["reason"]
            memory.complete_task(
                task_id,
                final_answer="",
                status="failed",
                error=reason,
            )
            result = {
                "task_id": task_id,
                "task": task,
                "workspace": str(workspace_path),
                "plan": plan.model_dump(),
                "observations": observations,
                "verifications": verification,
                "final_answer": f"Agent failed: {reason}",
            }
            report_path = write_report(result)
            result["report_path"] = str(report_path)
            logger.info("Report written to %s", report_path)
            return result


        llm = get_llm_client()
        summary_prompt = _build_summary_prompt(
            task=task,
            workspace=workspace_path,
            plan_json=plan.model_dump_json(indent=2),
            observations=observations,
            verification=verification,
        )
        final_answer = llm.complete(
            prompt=summary_prompt,
            system_instruction=SUMMARY_SYSTEM_PROMPT,
        )

        memory.complete_task(task_id, final_answer=final_answer, status="completed")

        result = {
            "task_id": task_id,
            "task": task,
            "workspace": str(workspace_path),
            "plan": plan.model_dump(),
            "observations": observations,
            "verification": verification,
            "final_answer": final_answer,
        }
        report_path = write_report(result)
        result["report_path"] = str(report_path)
        logger.info("Report written to %s", report_path)
        return result

    except Exception as exc:
        memory.complete_task(
            task_id,
            final_answer="",
            status="failed",
            error=str(exc),
        )
        raise