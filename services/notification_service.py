"""
站内通知业务服务 (NotificationService)
负责消息的查询、已读标记 (P2-F07)
"""
from typing import List, Dict, Any
from models import get_db_connection, DEFAULT_DB_PATH


class NotificationService:

    @staticmethod
    def get_student_messages(student_id: int, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
        """获取学生的所有站内信"""
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT m.*, a.title AS activity_title
                FROM messages m
                LEFT JOIN activities a ON m.activity_id = a.activity_id
                WHERE m.student_id = ?
                ORDER BY m.created_at DESC
            """, (student_id,))
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def mark_all_as_read(student_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
        """标记全部消息为已读"""
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("UPDATE messages SET is_read = 1 WHERE student_id = ?", (student_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    @staticmethod
    def get_unread_count(student_id: int, db_path: str = DEFAULT_DB_PATH) -> int:
        """获取未读消息数"""
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) AS unread FROM messages WHERE student_id = ? AND is_read = 0", (student_id,))
            return cursor.fetchone()["unread"]
        finally:
            conn.close()
