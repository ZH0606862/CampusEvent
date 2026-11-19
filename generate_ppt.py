import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

def create_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    COLOR_PRIMARY = RGBColor(79, 70, 229)     # 靛青紫 #4f46e5
    COLOR_DARK = RGBColor(15, 23, 42)         # 深蓝黑 #0f172a
    COLOR_MUTED = RGBColor(100, 116, 139)     # 辅助灰 #64748b

    blank_layout = prs.slide_layouts[6]

    def add_header(slide, title_text, category_text="《软件工程》课程实验二成果答辩"):
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(10), Inches(0.4))
        tf_cat = cat_box.text_frame
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = category_text.upper()
        p_cat.font.size = Pt(13)
        p_cat.font.bold = True
        p_cat.font.color.rgb = COLOR_PRIMARY

        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.8), Inches(11.5), Inches(0.8))
        tf_title = title_box.text_frame
        p_title = tf_title.paragraphs[0]
        p_title.text = title_text
        p_title.font.size = Pt(26)
        p_title.font.bold = True
        p_title.font.color.rgb = COLOR_DARK

    # 1. 封面
    s1 = prs.slides.add_slide(blank_layout)
    tb1 = s1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.3), Inches(2.2))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    
    p1 = tf1.paragraphs[0]
    p1.text = "CampusEvent 校园活动报名与管理系统"
    p1.font.size = Pt(36)
    p1.font.bold = True
    p1.font.color.rgb = COLOR_PRIMARY

    p2 = tf1.add_paragraph()
    p2.text = "基于面向对象设计模式的架构设计与需求变更演化实践"
    p2.font.size = Pt(22)
    p2.font.color.rgb = COLOR_DARK
    p2.space_before = Pt(12)

    ib = s1.shapes.add_textbox(Inches(1.0), Inches(4.7), Inches(10), Inches(2.0))
    tfi = ib.text_frame
    
    ip1 = tfi.paragraphs[0]
    ip1.text = "课程：《软件工程》本科实践教学（计算机科学与技术专业）"
    ip1.font.size = Pt(15)
    ip1.font.color.rgb = COLOR_MUTED

    ip2 = tfi.add_paragraph()
    ip2.text = "汇报学生：李哲涵 | 学号：242806010109 | 班级：24计科一班"
    ip2.font.size = Pt(15)
    ip2.font.color.rgb = COLOR_MUTED
    ip2.space_before = Pt(6)

    ip3 = tfi.add_paragraph()
    ip3.text = "指导教师：林卫中、赵丽萍 | 完成日期：2026年11月"
    ip3.font.size = Pt(15)
    ip3.font.color.rgb = COLOR_MUTED
    ip3.space_before = Pt(6)

    # 2. 实验背景与核心挑战
    s2 = prs.slides.add_slide(blank_layout)
    add_header(s2, "1. 实验背景与核心工程问题")
    b2 = s2.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf2 = b2.text_frame
    tf2.word_wrap = True

    items2 = [
        ("实验二核心转变", "从实验一的“AI全自动生成”，转变为“学生主导软件设计先行，指导AI实现并应对需求变更”。"),
        ("核心工程问题", "“当需求频繁改变时，为什么我们仍然需要软件设计和人的专业判断？”"),
        ("系统业务边界", "校园活动管理、学生报名/取消、直接报名与审核型报名、名额实时统计与站内信通知。"),
        ("严密版本基线要求", "在 Git 中明确封存初始基线标签 baseline-v1 与需求变更标签 change-v2，以客观证据评价可维护性。")
    ]
    for idx, (label, desc) in enumerate(items2):
        p = tf2.paragraphs[0] if idx == 0 else tf2.add_paragraph()
        p.text = f"•  {label}："
        p.font.bold = True
        p.font.size = Pt(18)
        p.font.color.rgb = COLOR_DARK
        p.space_before = Pt(14) if idx > 0 else Pt(0)
        run = p.add_run()
        run.text = f" {desc}"
        run.font.bold = False
        run.font.color.rgb = COLOR_MUTED

    # 3. 架构设计与设计模式决策
    s3 = prs.slides.add_slide(blank_layout)
    add_header(s3, "2. 架构设计与经典设计模式决策（设计任务 B & C）")
    b3 = s3.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf3 = b3.text_frame
    tf3.word_wrap = True

    items3 = [
        ("策略模式 (Strategy Pattern)", "提取统一抽象接口 RegistrationPolicy，分离 DirectPolicy 与 AuditPolicy。RegistrationService 面向抽象编程，主流程杜绝硬编码活动类型。"),
        ("公共规则 vs 策略职责切分", "活动的物理容量硬上限属于公共领域规则，由主服务前置把关；初始进入审核池与占额流转由具体策略负责。"),
        ("观察者模式 (Observer Pattern)", "领域事件 RegistrationEvent 驱动，EventPublisher 统一广播，解耦报名业务与站内信消息写入。"),
        ("异常隔离与防重复机制", "观察者执行包裹独立异常保护，通知失败仅留痕，绝不向上传导阻断合法报名；状态跃迁触发与事件指纹确保幂等。")
    ]
    for idx, (label, desc) in enumerate(items3):
        p = tf3.paragraphs[0] if idx == 0 else tf3.add_paragraph()
        p.text = f"•  {label}："
        p.font.bold = True
        p.font.size = Pt(17)
        p.font.color.rgb = COLOR_DARK
        p.space_before = Pt(12) if idx > 0 else Pt(0)
        run = p.add_run()
        run.text = f" {desc}"
        run.font.bold = False
        run.font.color.rgb = COLOR_MUTED

    # 4. 初始验收与 C1~C10 验证
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "3. 初始功能验收与 C1~C10 核心用例（baseline-v1）")
    b4 = s4.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf4 = b4.text_frame
    tf4.word_wrap = True

    items4 = [
        ("用例 C1~C4 (直接报名与防重复)", "活动创建、直接报名自动通过并生成通知、有效报名重复提交被严密拦截、满员后报名被拒绝。全部 PASSED。"),
        ("用例 C5~C8 (审核机制与审批并发防护)", "审核申请进入待审核池、管理员批准生成通过通知、管理员拒绝生成拒绝通知、审批时名额二次复核防止超员。全部 PASSED。"),
        ("用例 C9~C10 (取消操作与持久化)", "学生主动取消报名并即时释放名额、重启服务查询活动与通知强一致。全部 PASSED。"),
        ("基线封存成果", "10 个核心验收测试 100% 绿色通过，成功打上 Git baseline-v1 标签。")
    ]
    for idx, (label, desc) in enumerate(items4):
        p = tf4.paragraphs[0] if idx == 0 else tf4.add_paragraph()
        p.text = f"•  {label}："
        p.font.bold = True
        p.font.size = Pt(17)
        p.font.color.rgb = COLOR_DARK
        p.space_before = Pt(13) if idx > 0 else Pt(0)
        run = p.add_run()
        run.text = f" {desc}"
        run.font.bold = False
        run.font.color.rgb = COLOR_MUTED

    # 5. 需求变更演化 (CR-01 & CR-02)
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "4. 需求变更演化与开闭原则验证（change-v2）")
    b5 = s5.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf5 = b5.text_frame
    tf5.word_wrap = True

    items5 = [
        ("变更 CR-01：学业/信用积分门槛准入", "针对高阶活动新增 CreditThresholdPolicy，学生积分达到 80 分方可通过，未达标直接阻断。"),
        ("策略模式扩展验证", "由于前期的策略模式抽象，RegistrationService 核心流程 0 代码修改，仅新增一个策略文件并注册进工厂。"),
        ("变更 CR-02：安全审计流水日志", "合规要求记录所有报名、审批与取消动作，新增 AuditLogObserver 独立入库留痕。"),
        ("观察者模式扩展验证", "向事件发布器直接注册新观察者，实现多渠道响应，主业务代码完全零侵入。")
    ]
    for idx, (label, desc) in enumerate(items5):
        p = tf5.paragraphs[0] if idx == 0 else tf5.add_paragraph()
        p.text = f"•  {label}："
        p.font.bold = True
        p.font.size = Pt(17)
        p.font.color.rgb = COLOR_DARK
        p.space_before = Pt(13) if idx > 0 else Pt(0)
        run = p.add_run()
        run.text = f" {desc}"
        run.font.bold = False
        run.font.color.rgb = COLOR_MUTED

    # 6. 可维护性量化对照 (3.7节证据)
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "5. 架构可维护性量化对照（3.7 节客观证据）")
    b6 = s6.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf6 = b6.text_frame
    tf6.word_wrap = True

    items6 = [
        ("核心业务类修改行数", "RegistrationService 代码修改量 = 0 行 (通过 git diff baseline-v1 严密证实)。"),
        ("修改的核心类数 vs 新增类数", "修改核心类数：0 个；纯增量扩展类数：2 个 (ThresholdPolicy 与 AuditLogObserver)。"),
        ("回归测试失败数 (Regression Defect)", "执行 13 项自动化测试（10老+3新），回归失败数严格为 0 次！通过率 100%。"),
        ("变更开发效率与用时", "AI 协作仅用 2 轮对话即完成测试与新类编码，变更总工时约 35 分钟。")
    ]
    for idx, (label, desc) in enumerate(items6):
        p = tf6.paragraphs[0] if idx == 0 else tf6.add_paragraph()
        p.text = f"•  {label}："
        p.font.bold = True
        p.font.size = Pt(17)
        p.font.color.rgb = COLOR_DARK
        p.space_before = Pt(13) if idx > 0 else Pt(0)
        run = p.add_run()
        run.text = f" {desc}"
        run.font.bold = False
        run.font.color.rgb = COLOR_MUTED

    # 7. 总结与反思
    s7 = prs.slides.add_slide(blank_layout)
    add_header(s7, "6. 软件工程反思（回答指导书 5.3 核心问题）")
    b7 = s7.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf7 = b7.text_frame
    tf7.word_wrap = True

    items7 = [
        ("学生做出的关键设计决策", "策略与观察者抽象契约、物理容量分层前置校验、通知故障隔离保护主事务，确立了系统的稳健基石。"),
        ("哪些变更因此变得更容易？", "规则增删与通知渠道扩展完全解耦为独立增量，消除了修改主业务引发隐藏 Bug 的连锁反应。"),
        ("工程师在 AI 时代的不可替代性", "AI 倾向于局部打补丁和 if-else 堆砌，唯有人类工程师能从系统生命周期高度主导高内聚低耦合的架构设计。")
    ]
    for idx, (label, desc) in enumerate(items7):
        p = tf7.paragraphs[0] if idx == 0 else tf7.add_paragraph()
        p.text = f"•  {label}："
        p.font.bold = True
        p.font.size = Pt(17)
        p.font.color.rgb = COLOR_DARK
        p.space_before = Pt(15) if idx > 0 else Pt(0)
        run = p.add_run()
        run.text = f" {desc}"
        run.font.bold = False
        run.font.color.rgb = COLOR_MUTED

    os.makedirs("docs", exist_ok=True)
    out_path = os.path.join("docs", "实验二答辩演示_CampusEvent.pptx")
    prs.save(out_path)
    print("PPT 成功生成：", out_path)

if __name__ == "__main__":
    create_presentation()
