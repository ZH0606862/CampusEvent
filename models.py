"""
CampusEvent 数据访问与模型持久化层 (v2.0 变更版)
新增 Student.grade (1~4) 与 email_logs 表 (CR-01, CR-02)
"""
import sqlite3
import os
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

DEFAULT_DB_PATH = "campusevent.db"


def get_db_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """初始化数据库表结构 (附录 B.1 & CR-01, CR-02 变更要求)"""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()

        # 1. 学生表 (CR-01 变更：新增 grade 字段，值为 1~4)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (
                student_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                score INTEGER NOT NULL DEFAULT 100,
                grade INTEGER NOT NULL DEFAULT 3
            )
        """)

        # 检查是否已有 grade 字段（兼容老库热迁移）
        cursor.execute("PRAGMA table_info(students)")
        columns = [col["name"] for col in cursor.fetchall()]
        if "grade" not in columns:
            cursor.execute("ALTER TABLE students ADD COLUMN grade INTEGER NOT NULL DEFAULT 3")

        # 2. 活动表 (容量为正整数，支持软删除 is_deleted)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activities (
                activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                start_at TEXT NOT NULL,
                location TEXT NOT NULL,
                capacity INTEGER NOT NULL,
                policy_type TEXT NOT NULL,
                is_deleted INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

        # 3. 报名表 (状态受限于：待审核 / 已通过 / 已拒绝 / 已取消)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS registrations (
                registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (activity_id) REFERENCES activities (activity_id),
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        """)

        # 4. 站内信通知表 (CR-02 保持运行)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                message_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                activity_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        """)

        # 5. 模拟邮件通知表 (CR-02 变更要求：记录收件人、主题、内容、状态与时间)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS email_logs (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipient TEXT NOT NULL,
                student_id INTEGER NOT NULL,
                activity_id INTEGER NOT NULL,
                subject TEXT NOT NULL,
                content TEXT NOT NULL,
                status TEXT NOT NULL,
                error_message TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        """)

        # 预置四位年级各异的学生演示账号 (涵盖大一至大四，方便验收 CR1-01~04)
        cursor.execute("SELECT COUNT(*) AS count FROM students")
        if cursor.fetchone()["count"] == 0:
            cursor.executemany("""
                INSERT INTO students (student_id, name, score, grade) VALUES (?, ?, ?, ?)
            """, [
                (242806010109, "李哲涵", 100, 3),   # 大三学生 (符合年级限定)
                (1001, "学生A (大二)", 95, 2),       # 大二学生 (符合年级限定 CR1-01)
                (1002, "学生B (大一)", 90, 1),       # 大一学生 (应被拒绝 CR1-03)
                (1003, "学生C (大四)", 65, 4)        # 大四学生 (应被拒绝 CR1-04)
            ])

        # 自动预置初始活动（涵盖直接报名、审核报名以及年级限定直接报名）
        cursor.execute("SELECT COUNT(*) AS count FROM activities")
        if cursor.fetchone()["count"] == 0:
            now = datetime.now()
            demo_acts = [
                ("第十四届全国大学生数学建模校内邀请赛 (限大二/大三)", "学科竞赛", (now + timedelta(days=6)).strftime("%Y-%m-%d 14:00:00"), "创新大楼 A302", 2, "GRADE_LIMIT", 0, now.strftime("%Y-%m-%d %H:%M:%S")),
                ("全国大学生算法设计与编程竞赛校内选拔赛", "学科竞赛", (now + timedelta(days=5)).strftime("%Y-%m-%d 14:00:00"), "计算机实验大楼 B402", 3, "DIRECT", 0, now.strftime("%Y-%m-%d %H:%M:%S")),
                ("大模型与Agent系统前沿学术沙龙", "学术讲座", (now + timedelta(days=7)).strftime("%Y-%m-%d 19:00:00"), "图书馆一楼学术报告厅", 2, "AUDIT", 0, now.strftime("%Y-%m-%d %H:%M:%S")),
                ("社区智慧助老与数字反诈公益志愿服务", "志愿公益", (now + timedelta(days=4)).strftime("%Y-%m-%d 08:30:00"), "校东门广场集合乘车", 5, "AUDIT", 0, now.strftime("%Y-%m-%d %H:%M:%S"))
            ]
            cursor.executemany("""
                INSERT INTO activities (title, category, start_at, location, capacity, policy_type, is_deleted, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, demo_acts)

            # 预置李哲涵的初始报名演示记录
            cursor.execute("""
                INSERT INTO registrations (activity_id, student_id, status, created_at, updated_at)
                VALUES (2, 242806010109, '已通过', ?, ?)
            """, (now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d %H:%M:%S")))

            cursor.execute("""
                INSERT INTO messages (student_id, activity_id, content, created_at, is_read)
                VALUES (242806010109, 2, '【报名成功通知】您报名的校园活动「全国大学生算法设计与编程竞赛校内选拔赛」已自动通过，状态为【已通过】！', ?, 0)
            """, (now.strftime("%Y-%m-%d %H:%M:%S"),))

            cursor.execute("""
                INSERT INTO email_logs (recipient, student_id, activity_id, subject, content, status, error_message, created_at)
                VALUES ('242806010109@stu.edu.cn', 242806010109, 2, '【CampusEvent】活动报名成功确认函', '李哲涵同学，您报名的活动已通过审核。', 'SUCCESS', NULL, ?)
            """, (now.strftime("%Y-%m-%d %H:%M:%S"),))
        else:
            # 确保即使已有旧数据，也自动补齐 CR-01 年级限定活动
            cursor.execute("SELECT COUNT(*) AS count FROM activities WHERE policy_type = 'GRADE_LIMIT'")
            if cursor.fetchone()["count"] == 0:
                now = datetime.now()
                cursor.execute("""
                    INSERT INTO activities (title, category, start_at, location, capacity, policy_type, is_deleted, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, ("第十四届全国大学生数学建模校内邀请赛 (限大二/大三)", "学科竞赛", (now + timedelta(days=6)).strftime("%Y-%m-%d 14:00:00"), "创新大楼 A302", 2, "GRADE_LIMIT", 0, now.strftime("%Y-%m-%d %H:%M:%S")))

        conn.commit()
    finally:
        conn.close()
