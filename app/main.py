import argparse
import json
from pathlib import Path

from app.agent import run
from app.utils.logger import get_logger
from config.settings import settings

logger = get_logger(__name__)

def parse_args():
    parser = argparse.ArgumentParser(
        description="Folder-Based AI Agent"
    )
    parser.add_argument(
        "--workspace",
        default=str(settings.workspace_dir / "sample_project"),
        help = "Project folder to analyze",
    )
    parser.add_argument(
        "--task",
        required=True,
        help="Natural-language task for the agent",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print full result in JSON instead of only the final answer",
    )
    return parser.parse_args()

def main() -> None:
    args = parse_args()
    workspace = Path(args.workspace).expanduser().resolve()

    logger.info("Starting agent for workspace: %s", workspace)
    result = run(task=args.task, workspace=workspace)

    if args.json:
        print(json.dumps(result, indent=2, default=str))
    else:
        print("\n============== FINAL ANSWER ==============\n")
        print(result["final_answer"])
        print("\n============== STEPS ==============\n")
        for item in result["observations"]:
            print(
                f"{item['id']}. {item['status']} | {item['tool_name']} | {item['goal']}"
            )
        if result.get("report_path"):
            print("\n============== REPORT ==============\n")
            print(result["report_path"])

if __name__ == "__main__":
    main()