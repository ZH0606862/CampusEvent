"""
CampusEvent 数据访问与模型持久化层
"""
import sqlite3
import os
from typing import Dict, Any, List, Optional

DEFAULT_DB_PATH = "campusevent.db"


def get_db_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """初始化数据库表结构 (附录 B.1)"""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()

        # 1. 学生表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (
                student_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                score INTEGER NOT NULL DEFAULT 100
            )
        """)

        # 2. 活动表 (容量为正整数，支持软删除 is_deleted)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activities (
                activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                start_at TEXT NOT NULL,
                location TEXT NOT NULL,
                capacity INTEGER NOT NULL,
                policy_type TEXT NOT NULL,
                is_deleted INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

        # 3. 报名表 (状态受限于：待审核 / 已通过 / 已拒绝 / 已取消)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS registrations (
                registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (activity_id) REFERENCES activities (activity_id),
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        """)

        # 4. 站内信通知表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                message_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                activity_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        """)

        # 初始化默认学生演示账号 (学生A, 学生B, 学生C)
        cursor.execute("SELECT COUNT(*) AS count FROM students")
        if cursor.fetchone()["count"] == 0:
            cursor.executemany("""
                INSERT INTO students (student_id, name, score) VALUES (?, ?, ?)
            """, [
                (242806010109, "李哲涵", 100),
                (1001, "学生A", 95),
                (1002, "学生B", 90),
                (1003, "学生C", 65)
            ])

        conn.commit()
    finally:
        conn.close()
