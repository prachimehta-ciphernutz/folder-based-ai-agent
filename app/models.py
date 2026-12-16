from typing import Any, List, Optional

from pydantic import BaseModel, Field

class PlanStep(BaseModel):
    """One step the agent plans to take."""

    id: int = Field(..., description="Step number starting from 1")
    goal: str = Field(..., description="What this step should achieve")
    tool_name: Optional[str] = Field(
        default=None,
        description="Tool to use for this step, if any",
    )
    arguments: dict[str, Any] = Field(
        default_factory=dict,
        description="Arguments for the selected tool",
    )

class AgentTask(BaseModel):
    """Structured understanding of a user request."""

    task: str = Field(..., description="Original user task")
    workspace: str = Field(..., description="Project folder to analyze")
    summary: str = Field(
        ...,
        description="Short explanation of what the agent understood",
    )
    actions: List[str] = Field(
        default_factory=list,
        description="High-level actions to perform",
    )
    steps: List[PlanStep] = Field(
        default_factory=list,
        description="Ordered plan steps",
    )
    needs_mcpfs: bool = Field(
        default=False,
        description="Whether external docs/MCP tools are likely needed.",
    )