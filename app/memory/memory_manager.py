import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from config.settings import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

class MemoryManager:
    """
    Simple SQLite memry for tasks and steps history.
    """

    def __init__(self, db_path: Optional[Path] = None):
        default_path = Path.home() / "folder-agent-data" / "agent_memory.db"
        self.db_path = Path(db_path) if db_path else default_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    task TEXT NOT NULL,
                    workspace TEXT NOT NULL,
                    status TEXT NOT NULL,
                    summary TEXT,
                    final_answer TEXT,
                    plan_json TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS steps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL,
                    step_id INTEGER NOT NULL,
                    goal TEXT,
                    tool_name TEXT,
                    arguments_json TEXT,
                    status TEXT NOT NULL,
                    observation TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(id)
                )
                """
            )
            conn.commit()

    def create_task(self,task: str, workspace: str) -> str:
        task_id = str(uuid.uuid4())
        now = _utc_now()

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tasks (
                    id, task, workspace, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (task_id, task, workspace, "running", now, now),
            )
            conn.commit()

        logger.info("Created task %s", task_id)
        return task_id

    def save_plan(self, task_id: str, plan: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE tasks
                SET plan_json = ?, summary = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    json.dumps(plan, default=str),
                    plan.get("summary"),
                    _utc_now(),
                    task_id,
                ),
            )
            conn.commit()

    def save_step(self, task_id: str, step: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO steps (
                    task_id, step_id, goal, tool_name, arguments_json, status, observation, error, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id,
                    step.get("id"),
                    step.get("goal"),
                    step.get("tool_name"),
                    json.dumps(step.get("arguments", {}), default=str),
                    step.get("status", "unknown"),
                    step.get("observation"),
                    step.get("error"),
                    _utc_now()
                ),
            )
            conn.commit()

    def complete_task(
        self,
        task_id: str,
        final_answer: str,
        status: str = "completed",
        error: Optional[str] = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE tasks
                SET status = ?, final_answer = ?, error = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, final_answer, error, _utc_now(), task_id),
            )
            conn.commit()
        logger.info("Task %s marked as %s", task_id, status)

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()

            if row is None:
                return None

            steps = conn.execute(
                """
                SELECT step_id, goal, tool_name, arguments_json, status, observation, error, created_at
                FROM steps
                WHERE task_id = ?
                ORDER BY step_id ASC, id ASC
                """,
                (task_id,),
            ).fetchall()
        task_data = dict(row)
        task_data["steps"] = [dict(step) for step in steps]
        return task_data

    def list_tasks(self, limit: int=20) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, task, workspace, status, created_at, updated_at
                FROM tasks
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]