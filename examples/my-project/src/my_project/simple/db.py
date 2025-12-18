import sqlite3
from pathlib import Path
from typing import List, Dict, Any


def save_user_records(db_path: Path, rows: List[Dict[str, Any]]) -> int:
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS users (id TEXT, name TEXT)")
        cur.executemany("INSERT INTO users (id, name) VALUES (?, ?)",
                        [(r.get("id"), r.get("name")) for r in rows])
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()