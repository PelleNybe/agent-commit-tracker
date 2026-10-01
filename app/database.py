import aiosqlite
import json
import os
from typing import Dict, List
import asyncio
import sqlite3

DB_PATH = os.environ.get("DB_PATH", "metrics.db")

def init_db():
    # Sync init for startup since we do it in lifespan (which is async, but sqlite3 connect is fine here)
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

async def log_ai_commit(repo_full_name: str, pr_number: int, action: str, ai_contexts: List[Dict[str, str]]):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            INSERT INTO ai_commits (repo_full_name, pr_number, action, ai_contexts)
            VALUES (?, ?, ?, ?)
        ''', (repo_full_name, pr_number, action, json.dumps(ai_contexts)))
        await db.commit()

async def get_metrics() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute('SELECT COUNT(*) FROM ai_commits') as cursor:
            row = await cursor.fetchone()
            total_tracked = row[0] if row else 0

        async with db.execute('SELECT ai_contexts FROM ai_commits') as cursor:
            rows = await cursor.fetchall()

        types_count = {}
        for row in rows:
            try:
                contexts = json.loads(row[0])
                for ctx in contexts:
                    c_type = ctx.get('conversation_type', 'Unknown')
                    types_count[c_type] = types_count.get(c_type, 0) + 1
            except:
                pass

        return {
            "total_prs_tracked": total_tracked,
            "ai_types_breakdown": types_count
        }
