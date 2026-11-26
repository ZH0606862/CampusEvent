"""
CampusEvent Web 应用程序入口 (Flask MVC)
"""
import os
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort

from models import init_db, get_db_connection, DEFAULT_DB_PATH
from services import ActivityService, RegistrationService, NotificationService
from policies import PolicyFactory
from observers import AuditLogObserver, EmailNotificationObserver, MockEmailSender

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "campusevent-secret-key-2026")
app.config["DATABASE"] = os.environ.get("CAMPUSEVENT_DB", DEFAULT_DB_PATH)

reg_service = RegistrationService()
# CR-02 变更：注册模拟邮件通知观察者 (原有站内信继续运行)
reg_service.event_publisher.register_observer(EmailNotificationObserver())
# 注册审计流水观察者
reg_service.event_publisher.register_observer(AuditLogObserver())


def get_current_db() -> str:
    return app.config.get("DATABASE", DEFAULT_DB_PATH)


@app.before_request
def ensure_db_and_session():
    init_db(get_current_db())
    if "current_user_type" not in session:
        session["current_user_type"] = "STUDENT"  # "STUDENT" | "ADMIN"
        session["current_student_id"] = 242806010109
        session["current_student_name"] = "李哲涵"


@app.context_processor
def inject_global_vars():
    db_path = get_current_db()
    student_id = session.get("current_student_id", 242806010109)
    unread_count = NotificationService.get_unread_count(student_id, db_path) if session.get("current_user_type") == "STUDENT" else 0
    return {
        "current_user_type": session.get("current_user_type", "STUDENT"),
        "current_student_id": student_id,
        "current_student_name": session.get("current_student_name", "李哲涵"),
        "unread_msg_count": unread_count
    }


@app.route("/")
def index():
    """活动列表与筛选页 (P2-F02)"""
    db_path = get_current_db()
    keyword = request.args.get("keyword", "").strip()
    activities = ActivityService.list_activities(keyword if keyword else None, db_path=db_path)
    return render_template("index.html", activities=activities, keyword=keyword)


@app.route("/activities/<int:activity_id>")
def activity_detail(activity_id: int):
    """活动详情查看"""
    db_path = get_current_db()
    activity = ActivityService.get_activity_by_id(activity_id, db_path=db_path)
    if not activity:
        abort(404, description="活动不存在或已被管理员删除")

    # 查询当前学生是否已报名
    user_reg = None
    if session.get("current_user_type") == "STUDENT":
        student_id = session.get("current_student_id")
        regs = reg_service.list_registrations_by_student(student_id, db_path=db_path)
        matching = [r for r in regs if r["activity_id"] == activity_id and r["status"] in ("待审核", "已通过")]
        if matching:
            user_reg = matching[0]

    return render_template("activity_detail.html", activity=activity, user_reg=user_reg)


@app.route("/activities/<int:activity_id>/register", methods=["POST"])
def register_activity(activity_id: int):
    """学生报名活动 (P2-F03, P2-F04)"""
    if session.get("current_user_type") != "STUDENT":
        flash("请先切换为学生身份再进行报名！", "warning")
        return redirect(url_for("activity_detail", activity_id=activity_id))

    db_path = get_current_db()
    student_id = session.get("current_student_id")

    success, message, reg_id = reg_service.register(student_id, activity_id, db_path=db_path)
    if success:
        flash(message, "success")
    else:
        flash(message, "danger")

    return redirect(url_for("activity_detail", activity_id=activity_id))


@app.route("/my-registrations")
def my_registrations():
    """学生个人报名记录列表 (P2-F03)"""
    if session.get("current_user_type") != "STUDENT":
        flash("管理员无需查看个人报名", "info")
        return redirect(url_for("index"))

    db_path = get_current_db()
    student_id = session.get("current_student_id")
    regs = reg_service.list_registrations_by_student(student_id, db_path=db_path)
    return render_template("my_registrations.html", registrations=regs)


@app.route("/registrations/<int:reg_id>/cancel", methods=["POST"])
def cancel_registration(reg_id: int):
    """学生取消报名 (P2-F03 / 用例 C9)"""
    db_path = get_current_db()
    student_id = session.get("current_student_id")
    success, msg = reg_service.cancel(reg_id, student_id, db_path=db_path)
    if success:
        flash(msg, "info")
    else:
        flash(msg, "danger")
    return redirect(url_for("my_registrations"))


@app.route("/email-logs")
def email_logs():
    """查看系统模拟邮件发送记录 (CR-02 变更专属验收页面)"""
    db_path = get_current_db()
    logs = MockEmailSender.get_all_logs(db_path)
    return render_template("email_logs.html", logs=logs)


@app.route("/messages")
def messages():
    """学生站内通知信箱 (P2-F07)"""
    db_path = get_current_db()
    student_id = session.get("current_student_id")
    msgs = NotificationService.get_student_messages(student_id, db_path=db_path)
    # 自动标记已读
    NotificationService.mark_all_as_read(student_id, db_path=db_path)
    return render_template("messages.html", messages=msgs)


# --------------------- 管理员端路由 ---------------------

@app.route("/admin/activities/new", methods=["GET", "POST"])
def admin_create_activity():
    """管理员发布新活动 (P2-F01)"""
    if session.get("current_user_type") != "ADMIN":
        flash("只有管理员有权发布活动！", "warning")
        return redirect(url_for("index"))

    db_path = get_current_db()
    if request.method == "POST":
        data = {
            "title": request.form.get("title", ""),
            "category": request.form.get("category", "学术科技"),
            "start_at": request.form.get("start_at", ""),
            "location": request.form.get("location", ""),
            "capacity": request.form.get("capacity", "10"),
            "policy_type": request.form.get("policy_type", "DIRECT")
        }
        act_id = ActivityService.create_activity(data, db_path=db_path)
        flash("活动发布成功！", "success")
        return redirect(url_for("activity_detail", activity_id=act_id))

    # 默认活动时间：未来3天
    default_start = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S")
    return render_template("activity_form.html", is_edit=False, default_start=default_start)


@app.route("/admin/activities/<int:activity_id>/edit", methods=["GET", "POST"])
def admin_edit_activity(activity_id: int):
    """管理员修改活动 (P2-F01)"""
    if session.get("current_user_type") != "ADMIN":
        flash("只有管理员有权修改活动！", "warning")
        return redirect(url_for("index"))

    db_path = get_current_db()
    act = ActivityService.get_activity_by_id(activity_id, db_path=db_path)
    if not act:
        abort(404)

    if request.method == "POST":
        data = {
            "title": request.form.get("title", ""),
            "category": request.form.get("category", ""),
            "start_at": request.form.get("start_at", ""),
            "location": request.form.get("location", ""),
            "capacity": request.form.get("capacity", ""),
            "policy_type": request.form.get("policy_type", "")
        }
        ActivityService.update_activity(activity_id, data, db_path=db_path)
        flash("活动修改成功！", "success")
        return redirect(url_for("activity_detail", activity_id=activity_id))

    return render_template("activity_form.html", is_edit=True, activity=act)


@app.route("/admin/activities/<int:activity_id>/delete", methods=["POST"])
def admin_delete_activity(activity_id: int):
    """管理员软删除活动 (附录 B.2 规则7)"""
    if session.get("current_user_type") != "ADMIN":
        flash("无权操作", "danger")
        return redirect(url_for("index"))

    db_path = get_current_db()
    ActivityService.delete_activity(activity_id, db_path=db_path)
    flash("活动已下架（软删除保留历史数据）", "info")
    return redirect(url_for("index"))


@app.route("/admin/approvals")
def admin_approvals():
    """管理员待审批列表 (P2-F05)"""
    if session.get("current_user_type") != "ADMIN":
        flash("只有管理员可以审批申请！", "warning")
        return redirect(url_for("index"))

    db_path = get_current_db()
    pending_list = reg_service.list_pending_registrations(db_path=db_path)
    return render_template("admin_approvals.html", pending_list=pending_list)


@app.route("/admin/registrations/<int:reg_id>/approve", methods=["POST"])
def admin_approve_reg(reg_id: int):
    """管理员批准报名申请 (用例 C6, C8)"""
    db_path = get_current_db()
    success, msg = reg_service.approve(reg_id, db_path=db_path)
    if success:
        flash(msg, "success")
    else:
        flash(msg, "danger")
    return redirect(url_for("admin_approvals"))


@app.route("/admin/registrations/<int:reg_id>/reject", methods=["POST"])
def admin_reject_reg(reg_id: int):
    """管理员拒绝报名申请 (用例 C7)"""
    db_path = get_current_db()
    success, msg = reg_service.reject(reg_id, db_path=db_path)
    if success:
        flash(msg, "info")
    else:
        flash(msg, "danger")
    return redirect(url_for("admin_approvals"))


@app.route("/switch-role", methods=["POST"])
def switch_role():
    """便捷切换演示身份（李哲涵、学生A、学生B、管理员）"""
    role = request.form.get("role", "STUDENT")
    if role == "ADMIN":
        session["current_user_type"] = "ADMIN"
        session["current_student_name"] = "管理员 (Admin)"
        flash("已切换为【校园管理员】身份", "info")
    else:
        session["current_user_type"] = "STUDENT"
        student_id = int(request.form.get("student_id", 242806010109))
        conn = get_db_connection(get_current_db())
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM students WHERE student_id = ?", (student_id,))
            row = cursor.fetchone()
            name = row["name"] if row else f"学生#{student_id}"
        finally:
            conn.close()

        session["current_student_id"] = student_id
        session["current_student_name"] = name
        flash(f"已切换为学生身份：【{name} ({student_id})】", "info")

    return redirect(request.referrer or url_for("index"))


if __name__ == "__main__":
    init_db(get_current_db())
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=True)
