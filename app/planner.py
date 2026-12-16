import json
import re
from pathlib import Path
from typing import List, Optional

from app.llm import get_llm_client
from app.models import AgentTask
from app.utils.logger import get_logger

logger = get_logger(__name__)

SYSTEM_PROMPT = """
You are a planning module for a folder-based AI project assistant.

Turn the user task into a structured JSON plan.

Rules:
1. Only use tools from the provided tool list.
2. Prefer local file tools first.
3. Use MCPFS/docs tools only when external documentation is needed.
4. Do not invent file contents.
5. Never invent file paths. Only use paths from the provided workspace listing.
6. Keep the plan short (3 to 8 steps.)
7. Return ONLY valid JSON. No markdown. No explanation outside JSON.
""".strip()

def _extract_json(text: str) -> dict:
    text = text.strip()

    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fence:
        return json.loads(fence.group(1))

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError(f"No JSON object found in model response:\n{text}")

    return json.loads(text[start : end + 1])

def _build_prompt(task: str, workspace: Path, tools: List[dict], folder_listing: Optional[str] = None,) -> str: 
    tool_lines = []
    for tool in tools:
        tool_lines.append(
            f"- {tool['name']}: {tool['description']}\n"
            f"  schema: {json.dumps(tool['input_schema'])}"
        )
    tools_block = "\n".join(tool_lines)
    listing_block = folder_listing or "No folder listing provided yet."

    return f"""
User task:
{task}

Workspace folder:
{workspace}

Actual files currently in the workspace:
{listing_block}

Available tools:
{tools_block}

Rules for steps:
1. ONLY use file/folder path that appear in the listing above.
2. Do NOT invent paths like app/main.py or pyproject.toml unless they appear in the listing.
3. Prefer reading main.py, README.md, requirements.txt, and config/settings.py when they exist.
4. Keep the plan short (3 to 6 steps).

Return JSON with this exact shape:
{{
    "task": "original user task",
    "workspace": "{workspace}",
    "summary": "short understanding of the request",
    "actions": ["high_level_action_1", "high_level_action_2"],
    "steps": [
        {{
            "id": 1,
            "goal": "what this step should achieve",
            "tool_name": "one_tool_name_or_null",
            "arguments": {{}}
        }}
    ],
    "needs_mcpfs": false
}}
""".strip()

def create_plan(task: str, workspace: Path, tools: List[dict], folder_listing: Optional[str] = None,) -> AgentTask:
    """
    Ask the LLM to create an AgentTask plan for the given workspace.
    """
    workspace = Path(workspace).expanduser().resolve()
    if not workspace.exists() or not workspace.is_dir():
        raise FileNotFoundError(f"Workspace not found: {workspace}")

    llm = get_llm_client()
    prompt = _build_prompt(task=task, workspace=workspace, tools=tools, folder_listing=folder_listing,)

    logger.info("Creating plan for workspace: %s", workspace)
    raw = llm.complete(prompt=prompt, system_instruction=SYSTEM_PROMPT)
    data = _extract_json(raw)

    plan = AgentTask.model_validate(data)
    plan.workspace = str(workspace)
    plan.task = task
    return plan