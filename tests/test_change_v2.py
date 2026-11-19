"""
CampusEvent 需求变更扩展用例与回归测试 (Change Request v2)
测试 CR-01 (门槛准入策略) 与 CR-02 (审计日志观察者)
"""
import os
import tempfile
import pytest
from datetime import datetime, timedelta

from models import init_db
from services import ActivityService, RegistrationService, NotificationService
from observers import AuditLogObserver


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
    # 注册 CR-02 审计观察者
    service.event_publisher.register_observer(AuditLogObserver())
    return service


def get_future_time(days: int = 5) -> str:
    return (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")


def test_cr1_credit_threshold_success(db_path, reg_service):
    """
    CR-01 测试：积分达标学生报名门槛活动 (学生A积分95 >= 80)
    预期结果：评估通过，直接进入“已通过”状态
    """
    act_id = ActivityService.create_activity({
        "title": "全国大学生数学建模特训班 (积分门槛80)",
        "category": "学科竞赛",
        "start_at": get_future_time(7),
        "location": "理科楼A301",
        "capacity": 3,
        "policy_type": "THRESHOLD"
    }, db_path=db_path)

    # 学生A (积分 95)
    success, msg, reg_id = reg_service.register(student_id=1001, activity_id=act_id, db_path=db_path)
    assert success is True
    assert reg_id is not None
    assert "达标" in msg

    regs = reg_service.list_registrations_by_student(1001, db_path=db_path)
    assert regs[0]["status"] == "已通过"


def test_cr1_credit_threshold_rejected_low_score(db_path, reg_service):
    """
    CR-01 测试：积分未达标学生报名门槛活动 (学生C积分65 < 80)
    预期结果：被门槛阻断拦截，提示积分不足
    """
    act_id = ActivityService.create_activity({
        "title": "人工智能科研创新领航计划 (积分门槛80)",
        "category": "学术科研",
        "start_at": get_future_time(10),
        "location": "创新工场",
        "capacity": 5,
        "policy_type": "THRESHOLD"
    }, db_path=db_path)

    # 学生C (积分 65)
    success, msg, reg_id = reg_service.register(student_id=1003, activity_id=act_id, db_path=db_path)
    assert success is False
    assert reg_id is None
    assert "积分未达到" in msg or "准入门槛" in msg


def test_cr2_audit_log_observer_tracking(db_path, reg_service):
    """
    CR-02 测试：安全审计观察者自动记录业务流水
    预期结果：报名和取消操作均自动在 audit_logs 表留痕
    """
    act_id = ActivityService.create_activity({
        "title": "审计追踪测试活动",
        "category": "综合测试",
        "start_at": get_future_time(5),
        "location": "测试室",
        "capacity": 2,
        "policy_type": "DIRECT"
    }, db_path=db_path)

    # 1. 执行报名
    _, _, reg_id = reg_service.register(1001, act_id, db_path=db_path)

    # 2. 执行取消
    reg_service.cancel(reg_id, 1001, db_path=db_path)

    # 3. 验证审计日志记录
    logs = AuditLogObserver.get_audit_logs(db_path)
    assert len(logs) >= 2
    actions = [log["action"] for log in logs]
    assert "REGISTER" in actions
    assert "CANCEL" in actions
