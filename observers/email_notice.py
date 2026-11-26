"""
需求变更单 CR-02 实现：模拟邮件发送与观察者 (EmailNotificationObserver)
规则要求：
- 在站内消息之外，同步向报名学生发送模拟邮件通知
- 模拟发送器 MockEmailSender 记录收件人、主题、内容、状态与时间
- 邮件发送故障必须记录错误，但不得错误回滚已成功提交的报名 (CR2-03)
- 应避免同一业务事件被重复发送两次 (CR2-04 防重控制)
- 审核批准、审核拒绝、直接报名通过均生成邮件 (CR2-01, CR2-02)
"""
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from models import get_db_connection
from .event import RegistrationObserver, RegistrationEvent

logger = logging.getLogger(__name__)


class MockEmailSender:
    """模拟邮件发送器 (按变更单要求无需真实网络连接)"""
    simulate_network_failure: bool = False  # 用于测试 CR2-03 模拟故障

    @classmethod
    def send_email(
        cls,
        recipient: str,
        student_id: int,
        activity_id: int,
        subject: str,
        content: str,
        db_path: str
    ) -> bool:
        """执行模拟邮件投递并落库留痕"""
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if cls.simulate_network_failure:
            # 记录故障日志到数据库与系统日志
            error_msg = "SMTP_CONNECTION_TIMEOUT: 模拟邮件服务器网络连接超时"
            logger.error(f"[MockEmailSender] 邮件发送失败: {error_msg}")
            cls._record_log(
                recipient=recipient,
                student_id=student_id,
                activity_id=activity_id,
                subject=subject,
                content=content,
                status="FAILED",
                error_message=error_msg,
                created_at=now_str,
                db_path=db_path
            )
            # 抛出异常以验证观察者能否稳健捕获而不影响主事务
            raise ConnectionError(error_msg)

        # 模拟成功发送并持久化
        cls._record_log(
            recipient=recipient,
            student_id=student_id,
            activity_id=activity_id,
            subject=subject,
            content=content,
            status="SUCCESS",
            error_message=None,
            created_at=now_str,
            db_path=db_path
        )
        return True

    @classmethod
    def _record_log(
        cls,
        recipient: str,
        student_id: int,
        activity_id: int,
        subject: str,
        content: str,
        status: str,
        error_message: Optional[str],
        created_at: str,
        db_path: str
    ) -> None:
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO email_logs (recipient, student_id, activity_id, subject, content, status, error_message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (recipient, student_id, activity_id, subject, content, status, error_message, created_at))
            conn.commit()
        finally:
            conn.close()

    @classmethod
    def get_all_logs(cls, db_path: str) -> List[Dict[str, Any]]:
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM email_logs ORDER BY log_id DESC")
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()


class EmailNotificationObserver(RegistrationObserver):
    """
    邮件通知观察者 (CR-02)
    遵循观察者模式设计，与 InAppNotificationObserver 独立并列运行
    """

    def on_registration_changed(self, event: RegistrationEvent, db_path: str) -> None:
        # 只针对：直接报名通过、审核批准、审核拒绝 生成邮件 (CR2-01, CR2-02)
        if event.action == "REGISTER" and event.new_status != "已通过":
            # 待审核暂不发邮件，只在审核出结果或直接通过时发送
            return

        title = event.activity_title or f"活动#{event.activity_id}"
        recipient = f"{event.student_id}@stu.university.edu.cn"

        if event.action == "REGISTER" and event.new_status == "已通过":
            subject = f"【校园活动】「{title}」报名成功确认函"
            content = f"同学您好，您报名的活动「{title}」已确认通过，请准时参加活动。"
        elif event.action == "APPROVE":
            subject = f"【校园活动】「{title}」申请审核通过通知"
            content = f"同学您好，管理员已审核批准您参加「{title}」的申请，状态变更为【已通过】。"
        elif event.action == "REJECT":
            subject = f"【校园活动】「{title}」申请审核未通过通知"
            content = f"同学您好，很遗憾通知您，您对活动「{title}」的报名申请未获批准。"
        else:
            return

        # 防重复发送校验 (CR2-04)
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) AS count FROM email_logs
                WHERE student_id = ? AND activity_id = ? AND subject = ? AND status = 'SUCCESS'
            """, (event.student_id, event.activity_id, subject))
            if cursor.fetchone()["count"] > 0:
                logger.info(f"检测到重复业务动作，忽略重复邮件投递: {subject}")
                return
        finally:
            conn.close()

        # 执行投递 (如果失败由外部 EventPublisher 保护，绝不回滚报名主事务 CR2-03)
        MockEmailSender.send_email(
            recipient=recipient,
            student_id=event.student_id,
            activity_id=event.activity_id,
            subject=subject,
            content=content,
            db_path=db_path
        )
