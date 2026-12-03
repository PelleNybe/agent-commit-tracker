import json
import logging
from pathlib import Path
from typing import Any

import aiosqlite

from app.config import get_settings

logger = logging.getLogger(__name__)


def _get_db_path() -> str:
    return get_settings().db_path


async def init_db(db_path: str | None = None) -> None:
    """Initialize SQLite schema asynchronously with WAL mode and indexes."""
    path = db_path or _get_db_path()
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(path, timeout=10.0) as db:
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute("PRAGMA synchronous=NORMAL;")
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_commits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                repo_full_name TEXT NOT NULL,
                pr_number INTEGER NOT NULL,
                action TEXT NOT NULL,
                ai_contexts TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_ai_commits_repo_pr
            ON ai_commits (repo_full_name, pr_number)
            """
        )
        await db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_ai_commits_timestamp
            ON ai_commits (timestamp)
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS marketplace_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                delivery_id TEXT NOT NULL,
                action TEXT NOT NULL,
                account_id INTEGER NOT NULL,
                account_login TEXT NOT NULL,
                account_type TEXT NOT NULL,
                plan_id INTEGER NOT NULL,
                plan_name TEXT NOT NULL,
                effective_date TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_marketplace_account
            ON marketplace_events (account_id, timestamp)
            """
        )
        await db.commit()


async def log_ai_commit(
    repo_full_name: str,
    pr_number: int,
    action: str,
    ai_contexts: list[dict[str, str]],
    db_path: str | None = None,
) -> None:
    """Persist a tracked AI-assisted PR event asynchronously."""
    path = db_path or _get_db_path()
    async with aiosqlite.connect(path, timeout=10.0) as db:
        await db.execute(
            """
            INSERT INTO ai_commits (repo_full_name, pr_number, action, ai_contexts)
            VALUES (?, ?, ?, ?)
            """,
            (repo_full_name, pr_number, action, json.dumps(ai_contexts)),
        )
        await db.commit()


async def log_marketplace_event(
    delivery_id: str,
    action: str,
    account_id: int,
    account_login: str,
    account_type: str,
    plan_id: int,
    plan_name: str,
    effective_date: str | None = None,
    db_path: str | None = None,
) -> None:
    """Persist a GitHub Marketplace purchase/plan lifecycle event."""
    path = db_path or _get_db_path()
    async with aiosqlite.connect(path, timeout=10.0) as db:
        await db.execute(
            """
            INSERT INTO marketplace_events (
                delivery_id,
                action,
                account_id,
                account_login,
                account_type,
                plan_id,
                plan_name,
                effective_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                delivery_id,
                action,
                account_id,
                account_login,
                account_type,
                plan_id,
                plan_name,
                effective_date,
            ),
        )
        await db.commit()


async def get_metrics(db_path: str | None = None) -> dict[str, Any]:
    """Return aggregated metrics for tracked AI-assisted Pull Requests."""
    path = db_path or _get_db_path()
    async with aiosqlite.connect(path, timeout=10.0) as db:
        async with db.execute("SELECT COUNT(*) FROM ai_commits") as cursor:
            row = await cursor.fetchone()
            total_tracked = int(row[0]) if row else 0

        types_count: dict[str, int] = {}
        async with db.execute("SELECT ai_contexts FROM ai_commits") as cursor:
            async for (raw_contexts,) in cursor:
                try:
                    contexts = json.loads(raw_contexts)
                    if not isinstance(contexts, list):
                        continue
                    for ctx in contexts:
                        if isinstance(ctx, dict):
                            raw_type = str(ctx.get("conversation_type", "Unknown")).strip()
                            c_type = raw_type or "Unknown"
                            types_count[c_type] = types_count.get(c_type, 0) + 1
                except (json.JSONDecodeError, TypeError) as exc:
                    logger.warning("Skipping malformed ai_contexts row in database: %s", exc)

        return {
            "total_prs_tracked": total_tracked,
            "ai_types_breakdown": types_count,
        }


async def get_repo_tracked_count(repo_full_name: str, db_path: str | None = None) -> int:
    """Return the count of tracked AI-assisted PR events for a specific owner/repo."""
    path = db_path or _get_db_path()
    query = (
        "SELECT COUNT(DISTINCT pr_number) FROM ai_commits WHERE LOWER(repo_full_name) = LOWER(?)"
    )
    async with (
        aiosqlite.connect(path, timeout=10.0) as db,
        db.execute(query, (repo_full_name,)) as cursor,
    ):
        row = await cursor.fetchone()
        return int(row[0]) if row else 0
