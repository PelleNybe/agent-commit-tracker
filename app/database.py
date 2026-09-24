import sqlite3
import json
import os
from typing import Dict, List

DB_PATH = os.environ.get("DB_PATH", "metrics.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ai_commits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            repo_full_name TEXT,
            pr_number INTEGER,
            action TEXT,
            ai_contexts TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def log_ai_commit(repo_full_name: str, pr_number: int, action: str, ai_contexts: List[Dict[str, str]]):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO ai_commits (repo_full_name, pr_number, action, ai_contexts)
        VALUES (?, ?, ?, ?)
    ''', (repo_full_name, pr_number, action, json.dumps(ai_contexts)))
    conn.commit()
    conn.close()

def get_metrics() -> dict:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Total commits tracked
    cursor.execute('SELECT COUNT(*) FROM ai_commits')
    total_tracked = cursor.fetchone()[0]

    # Most active AI prompts/types (simplified aggregation)
    cursor.execute('SELECT ai_contexts FROM ai_commits')
    rows = cursor.fetchall()

    types_count = {}
    for row in rows:
        try:
            contexts = json.loads(row[0])
            for ctx in contexts:
                c_type = ctx.get('conversation_type', 'Unknown')
                types_count[c_type] = types_count.get(c_type, 0) + 1
        except:
            pass

    conn.close()

    return {
        "total_prs_tracked": total_tracked,
        "ai_types_breakdown": types_count
    }
