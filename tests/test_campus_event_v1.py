"""
CampusEvent 初始版本核心验收用例测试 (覆盖指导书 3.5 节 C1~C10)
"""
import os
import tempfile
import pytest
from datetime import datetime, timedelta

from models import init_db, get_db_connection
from services import ActivityService, RegistrationService, NotificationService


@pytest.fixture
def db_path():
    """提供独立的临时 SQLite 数据库，避免文件锁"""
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
    return RegistrationService()


def get_future_time(days: int = 7) -> str:
    """获取未来时间字符串，确保活动未开始"""
    return (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")


def test_c1_create_direct_activity(db_path):
    """
    C1: 管理员创建直接报名活动，容量2
    预期结果：创建成功，可供学生报名
    """
    act_data = {
        "title": "人工智能前沿讲座",
        "category": "学术讲座",
        "start_at": get_future_time(5),
        "location": "图书馆报告厅",
        "capacity": 2,
        "policy_type": "DIRECT"
    }
    act_id = ActivityService.create_activity(act_data, db_path=db_path)
    assert act_id > 0

    act = ActivityService.get_activity_by_id(act_id, db_path=db_path)
    assert act is not None
    assert act["title"] == "人工智能前沿讲座"
    assert act["capacity"] == 2
    assert act["approved_count"] == 0
    assert act["remaining_capacity"] == 2
    assert not act["is_full"]


def test_c2_student_direct_registration(db_path, reg_service):
    """
    C2: 学生A报名直接报名活动
    预期结果：直接变为“已通过”并通知
    """
    act_id = ActivityService.create_activity({
        "title": "ACM算法竞赛宣讲会",
        "category": "竞赛宣讲",
        "start_at": get_future_time(3),
        "location": "教学楼101",
        "capacity": 2,
        "policy_type": "DIRECT"
    }, db_path=db_path)

    # 学生A (ID: 1001) 报名
    success, msg, reg_id = reg_service.register(student_id=1001, activity_id=act_id, db_path=db_path)
    assert success is True
    assert reg_id is not None

    # 验证状态为“已通过”
    regs = reg_service.list_registrations_by_student(1001, db_path=db_path)
    assert len(regs) == 1
    assert regs[0]["status"] == "已通过"

    # 验证生成了站内通知 (用例 C2: 并通知)
    messages = NotificationService.get_student_messages(1001, db_path=db_path)
    assert len(messages) >= 1
    assert "已通过" in messages[0]["content"]
    assert "ACM算法竞赛宣讲会" in messages[0]["content"]


def test_c3_prevent_duplicate_active_registration(db_path, reg_service):
    """
    C3: 学生A再次提交相同活动报名
    预期结果：拒绝重复有效报名
    """
    act_id = ActivityService.create_activity({
        "title": "Python开源实操工作坊",
        "category": "技术工坊",
        "start_at": get_future_time(4),
        "location": "机房302",
        "capacity": 5,
        "policy_type": "DIRECT"
    }, db_path=db_path)

    # 首次报名成功
    success1, _, _ = reg_service.register(1001, act_id, db_path=db_path)
    assert success1 is True

    # 再次提交报名 -> 必须被拒绝
    success2, msg2, reg_id2 = reg_service.register(1001, act_id, db_path=db_path)
    assert success2 is False
    assert reg_id2 is None
    assert "禁止重复" in msg2 or "已存在" in msg2


def test_c4_capacity_limit_rejection(db_path, reg_service):
    """
    C4: 学生B报名同一活动，名额已满后学生C再报名
    预期结果：B通过，C因名额不足失败
    """
    act_id = ActivityService.create_activity({
        "title": "精品辩论沙龙",
        "category": "人文社团",
        "start_at": get_future_time(2),
        "location": "学生活动中心",
        "capacity": 2,
        "policy_type": "DIRECT"
    }, db_path=db_path)

    # 学生A (1001) 占第 1 个名额
    success_a, _, _ = reg_service.register(1001, act_id, db_path=db_path)
    assert success_a is True

    # 学生B (1002) 占第 2 个名额 (满额)
    success_b, _, _ = reg_service.register(1002, act_id, db_path=db_path)
    assert success_b is True

    # 学生C (1003) 报名已满额活动 -> 必须失败
    success_c, msg_c, reg_id_c = reg_service.register(1003, act_id, db_path=db_path)
    assert success_c is False
    assert reg_id_c is None
    assert "名额已满" in msg_c

    # 验证统计：容量2，已通过2，剩余0
    stats = ActivityService.get_activity_statistics(act_id, db_path=db_path)
    assert stats["approved_count"] == 2
    assert stats["remaining_capacity"] == 0
    assert stats["is_full"] is True


def test_c5_audit_activity_registration(db_path, reg_service):
    """
    C5: 创建审核型活动，学生A申请
    预期结果：状态为“待审核”
    """
    act_id = ActivityService.create_activity({
        "title": "卓越工程师创新班选拔",
        "category": "竞赛培训",
        "start_at": get_future_time(10),
        "location": "创新中心505",
        "capacity": 1,
        "policy_type": "AUDIT"
    }, db_path=db_path)

    # 学生A 申请
    success, msg, reg_id = reg_service.register(1001, act_id, db_path=db_path)
    assert success is True
    assert "待审核" in msg

    regs = reg_service.list_registrations_by_student(1001, db_path=db_path)
    assert regs[0]["status"] == "待审核"

    # 验证统计：待审核暂不占用名额 (附录 B.2 规则3)
    stats = ActivityService.get_activity_statistics(act_id, db_path=db_path)
    assert stats["approved_count"] == 0
    assert stats["pending_count"] == 1
    assert stats["remaining_capacity"] == 1


def test_c6_admin_approve_registration(db_path, reg_service):
    """
    C6: 管理员批准A的待审核报名
    预期结果：变为“已通过”且生成通知
    """
    act_id = ActivityService.create_activity({
        "title": "海外交流夏令营面试",
        "category": "对外交流",
        "start_at": get_future_time(15),
        "location": "行政楼202",
        "capacity": 2,
        "policy_type": "AUDIT"
    }, db_path=db_path)

    _, _, reg_id = reg_service.register(1001, act_id, db_path=db_path)

    # 管理员执行批准
    ok, approve_msg = reg_service.approve(reg_id, db_path=db_path)
    assert ok is True

    # 验证状态变更为已通过
    regs = reg_service.list_registrations_by_student(1001, db_path=db_path)
    assert regs[0]["status"] == "已通过"

    # 验证生成通过站内信通知
    msgs = NotificationService.get_student_messages(1001, db_path=db_path)
    approve_notice = [m for m in msgs if "已批准" in m["content"] or "已通过" in m["content"]]
    assert len(approve_notice) > 0


def test_c7_admin_reject_registration(db_path, reg_service):
    """
    C7: 管理员拒绝另一待审核报名
    预期结果：变为“已拒绝”且生成通知
    """
    act_id = ActivityService.create_activity({
        "title": "重点实验室助管招募",
        "category": "勤工助学",
        "start_at": get_future_time(12),
        "location": "实验中心B座",
        "capacity": 2,
        "policy_type": "AUDIT"
    }, db_path=db_path)

    _, _, reg_id = reg_service.register(1002, act_id, db_path=db_path)

    # 管理员执行拒绝
    ok, reject_msg = reg_service.reject(reg_id, db_path=db_path)
    assert ok is True

    regs = reg_service.list_registrations_by_student(1002, db_path=db_path)
    assert regs[0]["status"] == "已拒绝"

    # 验证生成拒绝通知
    msgs = NotificationService.get_student_messages(1002, db_path=db_path)
    reject_notice = [m for m in msgs if "拒绝" in m["content"] or "未通过" in m["content"]]
    assert len(reject_notice) > 0


def test_c8_approval_capacity_overflow_prevention(db_path, reg_service):
    """
    C8: 批准操作时容量已满
    预期结果：批准失败，不超出人数上限
    """
    act_id = ActivityService.create_activity({
        "title": "无人机飞控体验课 (仅限1人)",
        "category": "科技创新",
        "start_at": get_future_time(8),
        "location": "操场南侧",
        "capacity": 1,  # 容量仅为 1
        "policy_type": "AUDIT"
    }, db_path=db_path)

    # 学生A、学生B 分别提交待审核申请
    _, _, reg_id_a = reg_service.register(1001, act_id, db_path=db_path)
    _, _, reg_id_b = reg_service.register(1002, act_id, db_path=db_path)

    # 批准学生A -> 成功，占满唯一的 1 个名额
    ok_a, _ = reg_service.approve(reg_id_a, db_path=db_path)
    assert ok_a is True

    # 再次批准学生B -> 必须失败，禁止超出人数上限
    ok_b, err_b = reg_service.approve(reg_id_b, db_path=db_path)
    assert ok_b is False
    assert "名额已满" in err_b or "无法再批准" in err_b

    # 验证人数依然严格为 1
    stats = ActivityService.get_activity_statistics(act_id, db_path=db_path)
    assert stats["approved_count"] == 1
    assert stats["approved_count"] <= stats["capacity"]


def test_c9_cancel_registration_and_update_statistics(db_path, reg_service):
    """
    C9: 学生取消待审核或已通过报名
    预期结果：状态“已取消”，统计同步变化
    """
    act_id = ActivityService.create_activity({
        "title": "青年志愿者敬老院服务",
        "category": "志愿公益",
        "start_at": get_future_time(6),
        "location": "校门口集合",
        "capacity": 3,
        "policy_type": "DIRECT"
    }, db_path=db_path)

    # 学生A 报名（已通过）
    _, _, reg_id = reg_service.register(1001, act_id, db_path=db_path)
    stats_before = ActivityService.get_activity_statistics(act_id, db_path=db_path)
    assert stats_before["approved_count"] == 1
    assert stats_before["remaining_capacity"] == 2

    # 学生A 取消报名
    ok_cancel, cancel_msg = reg_service.cancel(reg_id, student_id=1001, db_path=db_path)
    assert ok_cancel is True

    # 验证状态为已取消
    regs = reg_service.list_registrations_by_student(1001, db_path=db_path)
    assert regs[0]["status"] == "已取消"

    # 验证统计同步变化：名额释放回 3
    stats_after = ActivityService.get_activity_statistics(act_id, db_path=db_path)
    assert stats_after["approved_count"] == 0
    assert stats_after["remaining_capacity"] == 3


def test_c10_restart_persistence_consistency(db_path, reg_service):
    """
    C10: 重新启动服务，查询活动、报名、通知
    预期结果：数据仍一致
    """
    # 模拟第一阶段运行：创建活动、学生报名
    act_id = ActivityService.create_activity({
        "title": "持久化一致性测试活动",
        "category": "综合测试",
        "start_at": get_future_time(20),
        "location": "测试室",
        "capacity": 10,
        "policy_type": "DIRECT"
    }, db_path=db_path)
    reg_service.register(1001, act_id, db_path=db_path)

    # 模拟系统关闭并重启：新建 Service 实例并重新建立连接查询
    new_reg_service = RegistrationService()
    act = ActivityService.get_activity_by_id(act_id, db_path=db_path)
    assert act is not None
    assert act["title"] == "持久化一致性测试活动"

    regs = new_reg_service.list_registrations_by_student(1001, db_path=db_path)
    assert len(regs) == 1
    assert regs[0]["activity_id"] == act_id
    assert regs[0]["status"] == "已通过"

    msgs = NotificationService.get_student_messages(1001, db_path=db_path)
    assert len(msgs) >= 1
    assert "持久化一致性测试活动" in msgs[0]["content"]
