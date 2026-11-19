"""
需求变更扩展观察者：安全审计日志观察者 (AuditLogObserver - CR-02)
体现观察者模式在新增多渠道/日志审计时的解耦特性
"""
import sqlite3
from typing import List, Dict, Any
from models import get_db_connection
from .event import RegistrationObserver, RegistrationEvent


class AuditLogObserver(RegistrationObserver):
    """安全审计观察者：将所有报名、审批、取消等关键业务动作写入审计流水表"""

    def on_registration_changed(self, event: RegistrationEvent, db_path: str) -> None:
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            # 自动确保审计日志表存在
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    registration_id INTEGER,
                    student_id INTEGER,
                    activity_id INTEGER,
                    action TEXT,
                    old_status TEXT,
                    new_status TEXT,
                    timestamp TEXT
                )
            """)

            cursor.execute("""
                INSERT INTO audit_logs (registration_id, student_id, activity_id, action, old_status, new_status, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                event.registration_id,
                event.student_id,
                event.activity_id,
                event.action,
                event.old_status,
                event.new_status,
                event.timestamp
            ))
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def get_audit_logs(db_path: str) -> List[Dict[str, Any]]:
        """获取所有审计流水记录"""
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT name FROM sqlite_master WHERE type='table' AND name='audit_logs'
            """)
            if not cursor.fetchone():
                return []
            cursor.execute("SELECT * FROM audit_logs ORDER BY log_id DESC")
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()
