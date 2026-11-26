"""
需求变更单 CR-01 实现：年级限定直接报名策略 (GradeLimitRegistrationPolicy)
规则要求：
- 仅面向大二、大三学生开放 (grade in [2, 3])
- 其他年级 (大一 grade=1, 大四 grade=4) 拒绝并显示明确原因
- 遵守物理容量上限、开始时间及防重复报名等公共约束
- 原有“直接报名”和“审核报名”行为不得改变
"""
from typing import Dict, Any
from .base import RegistrationPolicy, PolicyResult, PolicyFactory

GRADE_NAME_MAP = {
    1: "大一",
    2: "大二",
    3: "大三",
    4: "大四"
}


class GradeLimitRegistrationPolicy(RegistrationPolicy):
    """年级限定直接报名策略"""

    def evaluate(self, student: Dict[str, Any], activity: Dict[str, Any], context: Dict[str, Any]) -> PolicyResult:
        student_grade = int(student.get("grade", 0))
        grade_text = GRADE_NAME_MAP.get(student_grade, f"年级{student_grade}")

        # 1. 年级限定准入校验 (CR1-01 ~ CR1-04)
        if student_grade not in (2, 3):
            return PolicyResult(
                can_proceed=False,
                initial_status="已拒绝",
                message=f"报名失败：该活动仅面向大二、大三学生开放，您当前为【{grade_text}】学生，不符合年级准入要求！"
            )

        # 2. 物理容量公共约束校验
        capacity = int(activity["capacity"])
        approved_count = int(context.get("approved_count", 0))

        if approved_count >= capacity:
            return PolicyResult(
                can_proceed=False,
                initial_status="已拒绝",
                message=f"报名失败：活动名额已满（上限 {capacity} 人，当前已通过 {approved_count} 人）"
            )

        # 3. 校验通过，直接获得“已通过”状态
        return PolicyResult(
            can_proceed=True,
            initial_status="已通过",
            message=f"恭喜您，年级资格审核通过（当前年级：{grade_text}），直接报名成功！状态为【已通过】"
        )


# 注册策略到工厂 (零修改 RegistrationService 代码)
PolicyFactory.register("GRADE_LIMIT", GradeLimitRegistrationPolicy)
PolicyFactory.register("年级限定直接报名", GradeLimitRegistrationPolicy)
PolicyFactory.register("年级限定", GradeLimitRegistrationPolicy)
