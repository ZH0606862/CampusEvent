"""
依据《实验二教师专用材料：隐藏需求变更》编写的专用测试集
严格对照 CR1-01~05 与 CR2-01~05 验收标准
"""
import os
import tempfile
import pytest
from datetime import datetime, timedelta

from models import init_db, get_db_connection
from services import ActivityService, RegistrationService, NotificationService
from observers import EmailNotificationObserver, MockEmailSender, InAppNotificationObserver


@pytest.fixture
def db_path():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    init_db(path)
    yield path
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


@pytest.fixture
def reg_service():
    service = RegistrationService()
    # 注册 CR-02 邮件观察者 (原有站内信 InAppNotificationObserver 继续运行)
    service.event_publisher.register_observer(EmailNotificationObserver())
    # 重置 Mock 失败标志
    MockEmailSender.simulate_network_failure = False
    return service


def get_future_time(days: int = 5) -> str:
    return (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")


# =========================================================================
# 一、CR-01 变更测试集 (CR1-01 ~ CR1-05)
# =========================================================================

def test_cr1_01_sophomore_registration(db_path, reg_service):
    """CR1-01: 大二学生报名年级限定活动 -> 期望：通过"""
    act_id = ActivityService.create_activity({
        "title": "全国大学生数学建模校内选拔赛 (限大二大三)",
        "category": "学科竞赛",
        "start_at": get_future_time(5),
        "location": "理科楼201",
        "capacity": 3,
        "policy_type": "GRADE_LIMIT"
    }, db_path=db_path)

    # 1001 是大二学生 (grade=2)
    success, msg, reg_id = reg_service.register(student_id=1001, activity_id=act_id, db_path=db_path)
    assert success is True
    assert reg_id is not None
    assert "通过" in msg

    regs = reg_service.list_registrations_by_student(1001, db_path=db_path)
    assert regs[0]["status"] == "已通过"


def test_cr1_02_junior_registration(db_path, reg_service):
    """CR1-02: 大三学生报名年级限定活动 -> 期望：通过"""
    act_id = ActivityService.create_activity({
        "title": "软件体系结构前沿实训营 (限大二大三)",
        "category": "专业实践",
        "start_at": get_future_time(5),
        "location": "软件大楼",
        "capacity": 3,
        "policy_type": "GRADE_LIMIT"
    }, db_path=db_path)

    # 242806010109 是大三学生李哲涵 (grade=3)
    success, msg, reg_id = reg_service.register(student_id=242806010109, activity_id=act_id, db_path=db_path)
    assert success is True
    assert reg_id is not None
    assert "通过" in msg

    regs = reg_service.list_registrations_by_student(242806010109, db_path=db_path)
    assert regs[0]["status"] == "已通过"


def test_cr1_03_freshman_rejection(db_path, reg_service):
    """CR1-03: 大一学生报名年级限定活动 -> 期望：拒绝并显示原因"""
    act_id = ActivityService.create_activity({
        "title": "高年级学科竞赛研讨班",
        "category": "学科竞赛",
        "start_at": get_future_time(5),
        "location": "301会议室",
        "capacity": 3,
        "policy_type": "GRADE_LIMIT"
    }, db_path=db_path)

    # 1002 是大一学生 (grade=1)
    success, msg, reg_id = reg_service.register(student_id=1002, activity_id=act_id, db_path=db_path)
    assert success is False
    assert reg_id is None
    assert "仅面向大二、大三" in msg
    assert "大一" in msg


def test_cr1_04_senior_rejection(db_path, reg_service):
    """CR1-04: 大四学生报名年级限定活动 -> 期望：拒绝并显示原因"""
    act_id = ActivityService.create_activity({
        "title": "中低年级基础实训",
        "category": "创新创业",
        "start_at": get_future_time(5),
        "location": "活动中心",
        "capacity": 3,
        "policy_type": "GRADE_LIMIT"
    }, db_path=db_path)

    # 1003 是大四学生 (grade=4)
    success, msg, reg_id = reg_service.register(student_id=1003, activity_id=act_id, db_path=db_path)
    assert success is False
    assert reg_id is None
    assert "仅面向大二、大三" in msg
    assert "大四" in msg


# =========================================================================
# 二、CR-02 变更测试集 (CR2-01 ~ CR2-04)
# =========================================================================

def test_cr2_01_direct_registration_dual_notification(db_path, reg_service):
    """CR2-01: 直接报名通过 -> 期望：站内消息和模拟邮件均有记录"""
    act_id = ActivityService.create_activity({
        "title": "Python性能优化沙龙",
        "category": "学术讲座",
        "start_at": get_future_time(5),
        "location": "图书馆",
        "capacity": 2,
        "policy_type": "DIRECT"
    }, db_path=db_path)

    success, _, _ = reg_service.register(1001, act_id, db_path=db_path)
    assert success is True

    # 1. 验证站内消息
    msgs = NotificationService.get_student_messages(1001, db_path=db_path)
    assert len(msgs) >= 1
    assert "已通过" in msgs[0]["content"]

    # 2. 验证模拟邮件日志
    emails = MockEmailSender.get_all_logs(db_path)
    matching_emails = [e for e in emails if e["student_id"] == 1001 and e["activity_id"] == act_id]
    assert len(matching_emails) == 1
    assert matching_emails[0]["status"] == "SUCCESS"
    assert "报名成功确认函" in matching_emails[0]["subject"]


def test_cr2_02_approval_rejection_dual_notification(db_path, reg_service):
    """CR2-02: 审核批准或拒绝 -> 期望：两种渠道记录对应结果"""
    act_id = ActivityService.create_activity({
        "title": "国家重点实验室实习生招募",
        "category": "科研实践",
        "start_at": get_future_time(10),
        "location": "实验大楼",
        "capacity": 2,
        "policy_type": "AUDIT"
    }, db_path=db_path)

    _, _, reg_id_a = reg_service.register(1001, act_id, db_path=db_path)
    _, _, reg_id_b = reg_service.register(1002, act_id, db_path=db_path)

    # 管理员批准 1001
    reg_service.approve(reg_id_a, db_path=db_path)
    # 管理员拒绝 1002
    reg_service.reject(reg_id_b, db_path=db_path)

    # 验证批准：站内信 + 邮件
    msgs_a = NotificationService.get_student_messages(1001, db_path=db_path)
    assert any("已批准" in m["content"] or "已通过" in m["content"] for m in msgs_a)
    emails = MockEmailSender.get_all_logs(db_path)
    assert any(e["student_id"] == 1001 and "审核通过通知" in e["subject"] for e in emails)

    # 验证拒绝：站内信 + 邮件
    msgs_b = NotificationService.get_student_messages(1002, db_path=db_path)
    assert any("拒绝" in m["content"] or "未通过" in m["content"] for m in msgs_b)
    assert any(e["student_id"] == 1002 and "审核未通过通知" in e["subject"] for e in emails)


def test_cr2_03_email_failure_isolation(db_path, reg_service):
    """
    CR2-03: 模拟邮件发送失败
    期望：报名状态正确、错误有日志，且绝不错误回滚已成功提交的报名
    """
    act_id = ActivityService.create_activity({
        "title": "前沿算法公开课",
        "category": "公开课程",
        "start_at": get_future_time(5),
        "location": "阶梯教室",
        "capacity": 5,
        "policy_type": "DIRECT"
    }, db_path=db_path)

    # 开启邮件发送故障模拟 (模拟网络挂掉)
    MockEmailSender.simulate_network_failure = True

    # 执行报名 -> 报名本身必须成功！(异常被观察者捕获隔离，不回滚事务)
    success, msg, reg_id = reg_service.register(1001, act_id, db_path=db_path)
    assert success is True
    assert reg_id is not None

    # 验证报名持久化状态依然为“已通过”
    regs = reg_service.list_registrations_by_student(1001, db_path=db_path)
    assert regs[0]["status"] == "已通过"

    # 验证错误留痕日志
    emails = MockEmailSender.get_all_logs(db_path)
    failed_logs = [e for e in emails if e["status"] == "FAILED"]
    assert len(failed_logs) >= 1
    assert "网络连接超时" in failed_logs[0]["error_message"]

    # 恢复故障模拟
    MockEmailSender.simulate_network_failure = False


def test_cr2_04_prevent_duplicate_email_notifications(db_path, reg_service):
    """CR2-04: 重复提交同一业务动作 -> 期望：不应重复生成多份相同通知"""
    act_id = ActivityService.create_activity({
        "title": "防重通知验证活动",
        "category": "测试类别",
        "start_at": get_future_time(5),
        "location": "测试室",
        "capacity": 3,
        "policy_type": "DIRECT"
    }, db_path=db_path)

    # 正常报名成功，发送第 1 次邮件
    reg_service.register(1001, act_id, db_path=db_path)
    logs_first = [e for e in MockEmailSender.get_all_logs(db_path) if e["student_id"] == 1001]
    assert len(logs_first) == 1

    # 再次尝试报名同一活动 (被系统拦截)
    reg_service.register(1001, act_id, db_path=db_path)

    # 验证邮件日志数量没有重复增加
    logs_second = [e for e in MockEmailSender.get_all_logs(db_path) if e["student_id"] == 1001]
    assert len(logs_second) == 1
