import os
import sqlite3
from app.database import init_db, log_ai_commit, get_metrics

def test_database():
    os.environ["DB_PATH"] = "test_metrics.db"
    import app.database
    app.database.DB_PATH = "test_metrics.db"

    if os.path.exists("test_metrics.db"):
        os.remove("test_metrics.db")

    init_db()

    log_ai_commit("test/repo", 1, "opened", [{"conversation_type": "Bug", "instruction": "Fix"}])
    log_ai_commit("test/repo", 2, "opened", [{"conversation_type": "Enhancement", "instruction": "Add"}])

    metrics = get_metrics()
    assert metrics["total_prs_tracked"] == 2
    assert metrics["ai_types_breakdown"]["Bug"] == 1
    assert metrics["ai_types_breakdown"]["Enhancement"] == 1

    os.remove("test_metrics.db")
