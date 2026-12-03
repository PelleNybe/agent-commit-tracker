from pathlib import Path

import aiosqlite
import pytest

from app.database import get_metrics, init_db, log_ai_commit


@pytest.mark.asyncio
async def test_database_roundtrip(isolated_env: Path) -> None:
    await init_db()

    await log_ai_commit(
        "test/repo",
        1,
        "opened",
        [{"conversation_type": "Bug", "instruction": "Fix crash"}],
    )
    await log_ai_commit(
        "test/repo",
        2,
        "opened",
        [{"conversation_type": "Enhancement", "instruction": "Add caching"}],
    )

    metrics = await get_metrics()
    assert metrics["total_prs_tracked"] == 2
    assert metrics["ai_types_breakdown"]["Bug"] == 1
    assert metrics["ai_types_breakdown"]["Enhancement"] == 1


@pytest.mark.asyncio
async def test_database_handles_malformed_json_gracefully(isolated_env: Path) -> None:
    await init_db()

    async with aiosqlite.connect(str(isolated_env)) as db:
        await db.execute(
            "INSERT INTO ai_commits (repo_full_name, pr_number, action, ai_contexts) "
            "VALUES (?, ?, ?, ?)",
            ("test/repo", 99, "opened", "not-valid-json{"),
        )
        await db.commit()

    metrics = await get_metrics()
    assert metrics["total_prs_tracked"] == 1
    assert metrics["ai_types_breakdown"] == {}
