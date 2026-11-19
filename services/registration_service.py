"""
报名业务服务 (RegistrationService)
使用策略模式处理多变报名规则，使用观察者模式解耦通知 (设计任务 B, C)
"""
from typing import Dict, Any, Tuple, Optional, List
from datetime import datetime
from models import get_db_connection, DEFAULT_DB_PATH
from policies import PolicyFactory, PolicyResult
from observers import EventPublisher, RegistrationEvent, InAppNotificationObserver
from .activity_service import ActivityService


class RegistrationService:
    def __init__(self, event_publisher: Optional[EventPublisher] = None):
        if event_publisher is None:
            self.event_publisher = EventPublisher()
            # 默认注册站内信通知观察者
            self.event_publisher.register_observer(InAppNotificationObserver())
        else:
            self.event_publisher = event_publisher

    def get_student(self, student_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM students WHERE student_id = ?", (student_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def register(self, student_id: int, activity_id: int, db_path: str = DEFAULT_DB_PATH) -> Tuple[bool, str, Optional[int]]:
        """
        学生报名主流程 (用例 C1, C2, C3, C4, C5)
        :return: (is_success, message, registration_id)
        """
        # 1. 查询学生和活动基本信息
        student = self.get_student(student_id, db_path)
        if not student:
            return False, "学生信息不存在", None

        activity = ActivityService.get_activity_by_id(activity_id, db_path)
        if not activity or activity.get("is_deleted"):
            return False, "活动不存在或已被管理员下架", None

        # 2. 检查活动是否已开始 (附录 B.2 规则5: 活动开始后不允许新增报名)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if activity["start_at"] <= now_str:
            return False, "该活动已经开始，报名通道已关闭", None

        # 3. 检查重复有效报名 (附录 B.2 规则4 / 用例 C3)
        # 同一学生对同一活动不得存在两条状态为“待审核”或“已通过”的有效报名
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM registrations
                WHERE student_id = ? AND activity_id = ? AND status IN ('待审核', '已通过')
            """, (student_id, activity_id))
            active_reg = cursor.fetchone()
            if active_reg:
                return False, f"您已存在状态为【{active_reg['status']}】的有效报名，禁止重复提交！", None
        finally:
            conn.close()

        # 4. 获取当前名额上下文
        stats = ActivityService.get_activity_statistics(activity_id, db_path)
        context = {
            "approved_count": stats["approved_count"],
            "pending_count": stats["pending_count"]
        }

        # 5. 调用策略工厂分发具体报名策略进行规则评估 (策略模式 - 设计任务 B)
        try:
            policy = PolicyFactory.get_policy(activity["policy_type"])
        except ValueError as e:
            return False, str(e), None

        result: PolicyResult = policy.evaluate(student, activity, context)
        if not result.can_proceed:
            return False, result.message, None

        # 6. 持久化报名记录
        initial_status = result.initial_status
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO registrations (activity_id, student_id, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
            """, (activity_id, student_id, initial_status, now_str, now_str))
            conn.commit()
            reg_id = cursor.lastrowid
        finally:
            conn.close()

        # 7. 触发领域事件，由观察者广播通知 (观察者模式 - 设计任务 C)
        event = RegistrationEvent(
            registration_id=reg_id,
            student_id=student_id,
            activity_id=activity_id,
            activity_title=activity["title"],
            old_status=None,
            new_status=initial_status,
            action="REGISTER",
            timestamp=now_str
        )
        self.event_publisher.publish(event, db_path)

        return True, result.message, reg_id

    def cancel(self, registration_id: int, student_id: int, db_path: str = DEFAULT_DB_PATH) -> Tuple[bool, str]:
        """
        学生主动取消报名 (附录 B.2 规则5 / 用例 C9)
        规则：学生可以取消自己的“待审核”或“已通过”报名
        """
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT r.*, a.title AS activity_title
                FROM registrations r
                JOIN activities a ON r.activity_id = a.activity_id
                WHERE r.registration_id = ?
            """, (registration_id,))
            reg = cursor.fetchone()
            if not reg:
                return False, "报名记录不存在"

            if reg["student_id"] != student_id:
                return False, "无权取消他人的报名记录"

            if reg["status"] not in ("待审核", "已通过"):
                return False, f"当前状态为【{reg['status']}】，不可取消"

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            old_status = reg["status"]

            cursor.execute("""
                UPDATE registrations
                SET status = '已取消', updated_at = ?
                WHERE registration_id = ?
            """, (now_str, registration_id))
            conn.commit()
        finally:
            conn.close()

        # 广播取消事件
        event = RegistrationEvent(
            registration_id=registration_id,
            student_id=student_id,
            activity_id=reg["activity_id"],
            activity_title=reg["activity_title"],
            old_status=old_status,
            new_status="已取消",
            action="CANCEL",
            timestamp=now_str
        )
        self.event_publisher.publish(event, db_path)

        return True, "已成功取消报名，名额已释放！"

    def approve(self, registration_id: int, db_path: str = DEFAULT_DB_PATH) -> Tuple[bool, str]:
        """
        管理员审批通过申请 (附录 B.2 规则2, 3 / 用例 C6, C8)
        规则：批准时必须再次检查剩余名额；满员后不得再批准新报名
        """
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT r.*, a.title AS activity_title, a.capacity
                FROM registrations r
                JOIN activities a ON r.activity_id = a.activity_id
                WHERE r.registration_id = ?
            """, (registration_id,))
            reg = cursor.fetchone()
            if not reg:
                return False, "报名记录不存在"

            if reg["status"] != "待审核":
                return False, f"该申请当前状态为【{reg['status']}】，不能进行审批操作"

            activity_id = reg["activity_id"]
            capacity = reg["capacity"]
            student_id = reg["student_id"]
            activity_title = reg["activity_title"]
        finally:
            conn.close()

        # 审批时容量二次严格检查 (用例 C8 防超员)
        stats = ActivityService.get_activity_statistics(activity_id, db_path)
        if stats["approved_count"] >= capacity:
            return False, f"批准失败：该活动名额已满（上限 {capacity} 人，已通过 {stats['approved_count']} 人），无法再批准新的报名！"

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE registrations
                SET status = '已通过', updated_at = ?
                WHERE registration_id = ?
            """, (now_str, registration_id))
            conn.commit()
        finally:
            conn.close()

        # 广播审批通过事件
        event = RegistrationEvent(
            registration_id=registration_id,
            student_id=student_id,
            activity_id=activity_id,
            activity_title=activity_title,
            old_status="待审核",
            new_status="已通过",
            action="APPROVE",
            timestamp=now_str
        )
        self.event_publisher.publish(event, db_path)

        return True, "已成功批准该学生的报名申请！"

    def reject(self, registration_id: int, db_path: str = DEFAULT_DB_PATH) -> Tuple[bool, str]:
        """
        管理员审批拒绝申请 (用例 C7)
        """
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT r.*, a.title AS activity_title
                FROM registrations r
                JOIN activities a ON r.activity_id = a.activity_id
                WHERE r.registration_id = ?
            """, (registration_id,))
            reg = cursor.fetchone()
            if not reg:
                return False, "报名记录不存在"

            if reg["status"] != "待审核":
                return False, f"该申请当前状态为【{reg['status']}】，不能进行审批操作"

            activity_id = reg["activity_id"]
            student_id = reg["student_id"]
            activity_title = reg["activity_title"]
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                UPDATE registrations
                SET status = '已拒绝', updated_at = ?
                WHERE registration_id = ?
            """, (now_str, registration_id))
            conn.commit()
        finally:
            conn.close()

        # 广播审批拒绝事件
        event = RegistrationEvent(
            registration_id=registration_id,
            student_id=student_id,
            activity_id=activity_id,
            activity_title=activity_title,
            old_status="待审核",
            new_status="已拒绝",
            action="REJECT",
            timestamp=now_str
        )
        self.event_publisher.publish(event, db_path)

        return True, "已拒绝该学生的报名申请。"

    def list_registrations_by_student(self, student_id: int, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
        """获取某学生的所有报名记录列表"""
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT r.*, a.title AS activity_title, a.category, a.start_at, a.location, a.capacity
                FROM registrations r
                JOIN activities a ON r.activity_id = a.activity_id
                WHERE r.student_id = ?
                ORDER BY r.created_at DESC
            """, (student_id,))
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def list_pending_registrations(self, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
        """获取所有待审批的报名列表（供管理员使用）"""
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT r.*, s.name AS student_name, s.score AS student_score,
                       a.title AS activity_title, a.capacity, a.policy_type
                FROM registrations r
                JOIN students s ON r.student_id = s.student_id
                JOIN activities a ON r.activity_id = a.activity_id
                WHERE r.status = '待审核' AND a.is_deleted = 0
                ORDER BY r.created_at ASC
            """)
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
