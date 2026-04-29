# utils/db_manager.py
"""
会话与消息持久化模块
使用 SQLite 数据库存储会话和聊天记录，支持聊天/工作模式分开存储
"""

import sqlite3
import uuid
import os
from typing import List, Dict, Optional
from contextlib import contextmanager
from utils.path_tool import get_abs_path

DB_PATH = get_abs_path("data/SQLite/conversations.db")
CONTEXT_MESSAGE_LIMIT = 8


@contextmanager
def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """初始化数据库表结构，若表已存在则添加缺失字段"""
    with get_db() as conn:
        # 创建 conversations 表
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                mode TEXT NOT NULL DEFAULT 'auto',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 创建 messages 表
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
            )
        """)

        # 检查并添加 actual_mode 列（若不存在）
        cursor = conn.execute("PRAGMA table_info(messages)")
        columns = [col[1] for col in cursor.fetchall()]
        if "actual_mode" not in columns:
            conn.execute("ALTER TABLE messages ADD COLUMN actual_mode TEXT")

        conn.commit()


# ==================== 会话操作 ====================

def create_conversation(title: str = "新对话", mode: str = "auto") -> str:
    conv_id = str(uuid.uuid4())
    with get_db() as conn:
        conn.execute(
            "INSERT INTO conversations (id, title, mode) VALUES (?, ?, ?)",
            (conv_id, title, mode)
        )
        conn.commit()
    return conv_id


def get_all_conversations() -> List[Dict]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, title, mode, updated_at FROM conversations ORDER BY updated_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def update_conversation(conv_id: str, title: Optional[str] = None, mode: Optional[str] = None):
    with get_db() as conn:
        if title is not None:
            conn.execute(
                "UPDATE conversations SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (title, conv_id)
            )
        if mode is not None:
            conn.execute(
                "UPDATE conversations SET mode = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (mode, conv_id)
            )
        conn.commit()


def delete_conversation(conv_id: str):
    with get_db() as conn:
        conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        conn.commit()


# ==================== 消息操作 ====================

def add_message(conv_id: str, role: str, content: str, actual_mode: Optional[str] = None):
    """
    添加消息，可选记录实际生效的模式（用于 auto 模式下的子模式追踪）
    """
    with get_db() as conn:
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content, actual_mode) VALUES (?, ?, ?, ?)",
            (conv_id, role, content, actual_mode)
        )
        conn.execute(
            "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (conv_id,)
        )
        conn.commit()


def get_messages_by_conversation(conv_id: str) -> List[Dict]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT role, content, timestamp, actual_mode FROM messages WHERE conversation_id = ? ORDER BY timestamp",
            (conv_id,)
        ).fetchall()
    return [dict(row) for row in rows]


def get_context_messages_by_conversation(
        conv_id: str,
        mode: str,
        limit: int = CONTEXT_MESSAGE_LIMIT,
) -> List[Dict]:
    """
    获取可传入模型的历史上下文。
    chat/work 只读取相同实际模式的历史；auto 在路由完成前不读取历史，避免串库。
    """
    if mode not in ("chat", "work"):
        return []

    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT role, content, timestamp, actual_mode
            FROM messages
            WHERE conversation_id = ?
              AND role IN ('user', 'assistant')
              AND COALESCE(actual_mode, ?) = ?
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (conv_id, mode, mode, limit)
        ).fetchall()

    return [dict(row) for row in reversed(rows)]
