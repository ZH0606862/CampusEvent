"""
校园活动初始数据填充脚本 (Demo Data Seeder)
"""
from datetime import datetime, timedelta
from models import init_db, DEFAULT_DB_PATH
from services import ActivityService, RegistrationService

def seed_data(db_path: str = DEFAULT_DB_PATH):
    init_db(db_path)
    reg_service = RegistrationService()

    now = datetime.now()
    demo_activities = [
        {
            "title": "全国大学生算法设计与编程竞赛校内选拔赛",
            "category": "学科竞赛",
            "start_at": (now + timedelta(days=5)).strftime("%Y-%m-%d 14:00:00"),
            "location": "计算机实验大楼 B402",
            "capacity": 3,
            "policy_type": "DIRECT"
        },
        {
            "title": "大模型与Agent系统前沿学术沙龙",
            "category": "学术讲座",
            "start_at": (now + timedelta(days=7)).strftime("%Y-%m-%d 19:00:00"),
            "location": "图书馆一楼学术报告厅",
            "capacity": 2,
            "policy_type": "AUDIT"
        },
        {
            "title": "2026届华为技术与开源实训营",
            "category": "创新创业",
            "start_at": (now + timedelta(days=10)).strftime("%Y-%m-%d 09:30:00"),
            "location": "大学生活动中心 201",
            "capacity": 4,
            "policy_type": "DIRECT"
        },
        {
            "title": "社区智慧助老与数字反诈公益志愿服务",
            "category": "志愿公益",
            "start_at": (now + timedelta(days=4)).strftime("%Y-%m-%d 08:30:00"),
            "location": "校东门广场集合乘车",
            "capacity": 5,
            "policy_type": "AUDIT"
        }
    ]

    for item in demo_activities:
        act_id = ActivityService.create_activity(item, db_path=db_path)

    # 预置李哲涵的一条直接报名记录 (已通过)
    reg_service.register(student_id=242806010109, activity_id=1, db_path=db_path)
    # 预置李哲涵的一条审核申请记录 (待审核)
    reg_service.register(student_id=242806010109, activity_id=2, db_path=db_path)

    print("CampusEvent 演示数据填充成功！")

if __name__ == "__main__":
    seed_data()
