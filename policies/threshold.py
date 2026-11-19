"""
需求变更扩展策略：学业/信用积分门槛报名策略 (CreditThresholdPolicy - CR-01)
体现策略模式在需求变更时的开闭原则 (OCP)：对扩展开放，对修改关闭
"""
from typing import Dict, Any
from .base import RegistrationPolicy, PolicyResult, PolicyFactory


class CreditThresholdPolicy(RegistrationPolicy):
    """
    积分门槛准入策略：
    - 学生积分达到指定门槛 (默认80分) 且名额未满方可报名通过
    - 积分未达标直接拒绝
    """
    DEFAULT_THRESHOLD = 80

    def evaluate(self, student: Dict[str, Any], activity: Dict[str, Any], context: Dict[str, Any]) -> PolicyResult:
        student_score = int(student.get("score", 0))
        capacity = int(activity["capacity"])
        approved_count = int(context.get("approved_count", 0))

        # 1. 门槛前置评估
        if student_score < self.DEFAULT_THRESHOLD:
            return PolicyResult(
                can_proceed=False,
                initial_status="已拒绝",
                message=f"报名失败：您的学业/信用积分未达到准入门槛（要求 {self.DEFAULT_THRESHOLD} 分以上，您当前为 {student_score} 分）"
            )

        # 2. 物理容量评估
        if approved_count >= capacity:
            return PolicyResult(
                can_proceed=False,
                initial_status="已拒绝",
                message=f"报名失败：活动名额已满（上限 {capacity} 人，当前已通过 {approved_count} 人）"
            )

        return PolicyResult(
            can_proceed=True,
            initial_status="已通过",
            message=f"恭喜您，积分资格审核达标（当前 {student_score} 分），报名成功！状态为【已通过】"
        )


# 注册新策略到工厂 (零修改原有 Service 代码)
PolicyFactory.register("THRESHOLD", CreditThresholdPolicy)
PolicyFactory.register("积分门槛", CreditThresholdPolicy)
PolicyFactory.register("门槛报名", CreditThresholdPolicy)
