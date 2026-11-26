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

    def add_header(slide, title_text, category_text="《软件工程》课程实验二成果答辩 (v2.0)"):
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
    p1.text = "CampusEvent 校园活动报名与管理系统 v2.0"
    p1.font.size = Pt(36)
    p1.font.bold = True
    p1.font.color.rgb = COLOR_PRIMARY

    p2 = tf1.add_paragraph()
    p2.text = "基于面向对象设计模式的架构设计与需求变更(CR-01/02)演化实践"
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
        ("实验二核心主旨", "“学生主导软件设计先行，指导AI实现并应对真实需求变更单(CR)”。"),
        ("核心工程问题", "“当需求频繁改变时，为什么我们仍然需要软件设计和人的专业判断？”"),
        ("系统业务基线", "活动发布与管理、学生报名/取消、直接报名与审核型报名、名额实时统计与通知。"),
        ("版本演化基线", "在 Git 中严密保留 baseline-v1 (初始版本) 与 change-v2 (变更完成版本) 两个追踪标签。")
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
        ("策略模式 (Strategy Pattern)", "定义 RegistrationPolicy 稳定抽象接口，解耦多变报名规则。RegistrationService 仅依赖抽象接口，杜绝硬编码。"),
        ("公共规则 vs 策略职责", "容量硬上限属于公共领域防线，由服务层统一校验；状态跃迁与准入门槛属于策略职责，权责分明。"),
        ("观察者模式 (Observer Pattern)", "领域事件 RegistrationEvent 驱动，EventPublisher 统一广播，报名业务与多渠道通知彻底解耦。"),
        ("异常隔离机制", "观察者执行包裹独立异常保护，通知故障只留痕，绝不错误回滚已成功提交的报名主事务。")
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

    # 4. 需求变更 CR-01 & CR-02 响应
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "3. 教师隐藏需求变更响应与开闭原则验证 (change-v2)")
    b4 = s4.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf4 = b4.text_frame
    tf4.word_wrap = True

    items4 = [
        ("变更 CR-01：年级限定直接报名", "新增 GradeLimitRegistrationPolicy，Student 新增 grade(1~4)，仅大二、大三可报，大一大四直接拦截拒绝。"),
        ("策略模式扩展验证", "RegistrationService 核心流程代码 0 改动，仅新建策略文件并在工厂登记，完美印证开闭原则 OCP。"),
        ("变更 CR-02：新增模拟邮件通知", "新增 EmailNotificationObserver 与 MockEmailSender，在站内信之外同步发送邮件，记录日志流水。"),
        ("故障隔离与防重机制", "邮件发送模拟网络超时时，报名记录依然成功持久化；相同业务动作不重复发邮件。")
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

    # 5. 验收测试与量化可维护性对照
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "4. 自动化测试验收与可维护性量化对照 (3.7 节证据)")
    b5 = s5.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf5 = b5.text_frame
    tf5.word_wrap = True

    items5 = [
        ("C1~C10 核心用例全部通过", "创建、直接报名、防重复、满额拒绝、审核、审批容量防超员、取消、持久化等全部通过。"),
        ("CR1-01~05 / CR2-01~05 专项测试全过", "大二大三通过、大一大四拒绝、双渠道通知、邮件故障隔离、防重全部通过，全量 18 项用例 100% 全绿。"),
        ("核心业务类修改行数", "RegistrationService 代码修改量 = 0 行 (通过 git diff baseline-v1 严密证实)。"),
        ("回归测试失败数 (Regression Defect)", "执行全量回归测试，回归失败数严格为 0 次！无任何旧有逻辑破坏。")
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

    # 6. 总结与反思
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "5. 软件工程反思（回答指导书 5.3 核心问题）")
    b6 = s6.shapes.add_textbox(Inches(0.8), Inches(1.8), Inches(11.7), Inches(5.0))
    tf6 = b6.text_frame
    tf6.word_wrap = True

    items6 = [
        ("学生做出的关键设计决策", "策略抽象契约、容量分层前置校验、通知故障隔离保护主事务，确立了系统的稳健基石。"),
        ("哪些变更因此变得更容易？", "年级限定规则与邮件通知完全解耦为独立增量，消除了修改主业务引发隐藏 Bug 的连锁反应。"),
        ("工程师在 AI 时代的不可替代性", "AI 倾向于局部打补丁和 if-else 堆砌，唯有人类工程师能从系统生命周期高度主导高内聚低耦合的架构设计。")
    ]
    for idx, (label, desc) in enumerate(items6):
        p = tf6.paragraphs[0] if idx == 0 else tf6.add_paragraph()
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
