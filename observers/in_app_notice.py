"""
具体观察者：站内信通知观察者 (InAppNotificationObserver)
将报名/审批动作转化为站内通知写入 messages 表 (附录 B.2 规则1/2/6)
"""
from models import get_db_connection
from .event import RegistrationObserver, RegistrationEvent


class InAppNotificationObserver(RegistrationObserver):
    """站内消息观察者：根据报名事件生成对应的站内信"""

    def on_registration_changed(self, event: RegistrationEvent, db_path: str) -> None:
        title = event.activity_title or f"活动#{event.activity_id}"

        # 根据不同动作和状态生成清晰的中文站内通知文案
        if event.action == "REGISTER":
            if event.new_status == "已通过":
                content = f"【报名成功通知】您报名的校园活动「{title}」已自动通过，状态为【已通过】！请准时参加。"
            else:
                content = f"【报名申请提交通知】您已提交「{title}」的报名申请，当前状态为【待审核】，管理员审批后将再次通知您。"
        elif event.action == "APPROVE":
            content = f"【审核通过通知】好消息！管理员已批准您参加校园活动「{title}」的申请，状态已变更为【已通过】！"
        elif event.action == "REJECT":
            content = f"【审核未通过通知】很遗憾，您对活动「{title}」的报名申请已被管理员拒绝，状态已变更为【已拒绝】。"
        elif event.action == "CANCEL":
            content = f"【取消报名确认】您已成功取消活动「{title}」的报名，原名额已释放。"
        else:
            content = f"【活动状态变更】您参与的活动「{title}」状态已变更为【{event.new_status}】。"

        # 写入数据库 (采用安全的 try...finally 结构)
        conn = get_db_connection(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO messages (student_id, activity_id, content, created_at, is_read)
                VALUES (?, ?, ?, ?, 0)
            """, (event.student_id, event.activity_id, content, event.timestamp))
            conn.commit()
        finally:
            conn.close()
