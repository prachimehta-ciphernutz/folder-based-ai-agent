from typing import Any, Dict, List, Literal

from app.utils.logger import get_logger

logger = get_logger(__name__)

Decision = Literal["continue", "retry", "finish", "fail"]

def verify_observations(
    task: str,
    observations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Check tool results and decide what the agent should do next.
    """
    if not observations:
        return {
            "decision": "fail",
            "reason": "No tool observations were produced.",
            "failed_steps": [],
            "ok_steps": [],
        }

    failed_steps = [
        step for step in observations
        if step.get("status") == "error"
    ]

    ok_steps = [
        step for step in observations
        if step.get("status") == "ok"
    ]

    skipped_steps = [
        step for step in observations
        if step.get("status") == "skipped"
    ]

    # hard fail: eveything failed
    if failed_steps and not ok_steps:
        return {
            "decision": "fail",
            "reason": "All tools steps failed",
            "failed_steps": failed_steps,
            "ok_steps": ok_steps,
        }

    # partial failure: some tools worked, some didn't 
    if failed_steps and ok_steps:
        missing_paths = []
        for step in failed_steps:
            error = (step.get("error") or step.get("observation") or "").lower()
            if "not found" in error:
                missing_paths.append(step)

        if missing_paths:
            decision: Decision = "retry"
            reason = (
                "Some steps used missing paths."
                "Retry planning using only discovered files."
            )
        else:
            decision = "continue"
            reason = (
                "Some steps failed, but enough successful observations exists "
                "to continue and summarize."
            )

        logger.info("Verifier decision=%s reason=%s", decision, reason)
        return {
            "decision": decision,
            "reason": reason,
            "failed_steps": failed_steps,
            "ok_steps": ok_steps,
            "skipped_steps": skipped_steps,
        }

    # all good
    return {
        "decision": "finish",
        "reason": "All tool steps completed successfully.",
        "failed_steps": [],
        "ok_steps": ok_steps,
        "skipped_steps": skipped_steps,
    }