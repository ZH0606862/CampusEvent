"""
活动管理业务服务 (ActivityService)
负责活动的创建、修改、软删除及名额统计 (P2-F01, P2-F02, P2-F08)
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from models import get_db_connection, DEFAULT_DB_PATH


class ActivityService:

    @staticmethod
    def create_activity(data: Dict[str, Any], db_path: str = DEFAULT_DB_PATH) -> int:
        """创建新活动"""
        title = data["title"].strip()
        category = data["category"].strip()
        start_at = data["start_at"].strip()
        location = data["location"].strip()
        capacity = int(data["capacity"])
        policy_type = data["policy_type"].strip()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO activities (title, category, start_at, location, capacity, policy_type, is_deleted, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 0, ?)
            """, (title, category, start_at, location, capacity, policy_type, now_str))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    @staticmethod
    def get_activity_by_id(activity_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
        """获取单个活动详情（包含实时名额统计）"""
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM activities WHERE activity_id = ? AND is_deleted = 0", (activity_id,))
            row = cursor.fetchone()
            if not row:
                return None
            activity = dict(row)
        finally:
            conn.close()

        stats = ActivityService.get_activity_statistics(activity_id, db_path)
        activity.update(stats)
        return activity

    @staticmethod
    def update_activity(activity_id: int, data: Dict[str, Any], db_path: str = DEFAULT_DB_PATH) -> bool:
        """更新活动信息"""
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE activities
                SET title = ?, category = ?, start_at = ?, location = ?, capacity = ?, policy_type = ?
                WHERE activity_id = ? AND is_deleted = 0
            """, (
                data["title"].strip(),
                data["category"].strip(),
                data["start_at"].strip(),
                data["location"].strip(),
                int(data["capacity"]),
                data["policy_type"].strip(),
                activity_id
            ))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    @staticmethod
    def delete_activity(activity_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
        """
        软删除活动 (附录 B.2 规则7：保留历史报名一致性)
        """
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("UPDATE activities SET is_deleted = 1 WHERE activity_id = ?", (activity_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    @staticmethod
    def list_activities(keyword: Optional[str] = None, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
        """浏览活动列表，支持按标题关键字筛选 (P2-F02)"""
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            if keyword and keyword.strip():
                cursor.execute("""
                    SELECT * FROM activities
                    WHERE is_deleted = 0 AND (title LIKE ? OR category LIKE ?)
                    ORDER BY start_at ASC, activity_id DESC
                """, (f"%{keyword.strip()}%", f"%{keyword.strip()}%"))
            else:
                cursor.execute("""
                    SELECT * FROM activities
                    WHERE is_deleted = 0
                    ORDER BY start_at ASC, activity_id DESC
                """)
            rows = cursor.fetchall()
            activities = [dict(r) for r in rows]
        finally:
            conn.close()

        for act in activities:
            stats = ActivityService.get_activity_statistics(act["activity_id"], db_path)
            act.update(stats)

        return activities

    @staticmethod
    def get_activity_statistics(activity_id: int, db_path: str = DEFAULT_DB_PATH) -> Dict[str, Any]:
        """
        统计活动名额与状态 (附录 B.2 规则3)
        规则：名额统计按“已通过”报名计算；待审核报名暂不占用名额。
        """
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            # 获取活动容量
            cursor.execute("SELECT capacity FROM activities WHERE activity_id = ?", (activity_id,))
            act_row = cursor.fetchone()
            capacity = act_row["capacity"] if act_row else 0

            # 统计已通过人数 (占用名额)
            cursor.execute("""
                SELECT COUNT(*) AS approved_count FROM registrations
                WHERE activity_id = ? AND status = '已通过'
            """, (activity_id,))
            approved_count = cursor.fetchone()["approved_count"]

            # 统计待审核人数 (暂不占用名额)
            cursor.execute("""
                SELECT COUNT(*) AS pending_count FROM registrations
                WHERE activity_id = ? AND status = '待审核'
            """, (activity_id,))
            pending_count = cursor.fetchone()["pending_count"]
        finally:
            conn.close()

        remaining_capacity = max(0, capacity - approved_count)
        is_full = approved_count >= capacity

        return {
            "capacity": capacity,
            "approved_count": approved_count,
            "pending_count": pending_count,
            "remaining_capacity": remaining_capacity,
            "is_full": is_full
        }
