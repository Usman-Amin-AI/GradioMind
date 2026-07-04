import sqlite3
import threading
from typing import Dict, List, Optional

from config import DATABASE_PATH

Message = Dict[str, str]

DB_PATH = DATABASE_PATH

class ChatPersistence:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._ensure_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        return connection

    def _ensure_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    sequence INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id)"
            )
            conn.commit()

    def create_session(self, session_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO messages (session_id, sequence, role, content) VALUES (?, 0, 'system', '')",
                (session_id,),
            )
            conn.commit()

    def get_messages(self, session_id: str) -> List[Message]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT role, content FROM messages WHERE session_id = ? AND sequence > 0 ORDER BY sequence ASC",
                (session_id,),
            ).fetchall()
            return [{"role": row["role"], "content": row["content"]} for row in rows]

    def append_message(self, session_id: str, role: str, content: str) -> None:
        with self._lock, self._connect() as conn:
            last_sequence = conn.execute(
                "SELECT IFNULL(MAX(sequence), 0) FROM messages WHERE session_id = ?",
                (session_id,),
            ).fetchone()[0]
            next_sequence = int(last_sequence) + 1
            conn.execute(
                "INSERT INTO messages (session_id, sequence, role, content) VALUES (?, ?, ?, ?)",
                (session_id, next_sequence, role, content),
            )
            conn.commit()

    def delete_last_assistant_response(self, session_id: str) -> bool:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM messages WHERE session_id = ? AND role = 'assistant' ORDER BY sequence DESC LIMIT 1",
                (session_id,),
            ).fetchone()
            if row is None:
                return False
            conn.execute("DELETE FROM messages WHERE id = ?", (row["id"],))
            conn.commit()
            return True

    def delete_session(self, session_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            conn.commit()

    def session_exists(self, session_id: str) -> bool:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM messages WHERE session_id = ? LIMIT 1",
                (session_id,),
            ).fetchone()
            return row is not None
