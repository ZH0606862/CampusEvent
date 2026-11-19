"""
直接报名策略实现 (DirectRegistrationPolicy)
规则：名额充足且符合基本条件时，创建“已通过”的报名 (附录 B.2)
"""
from typing import Dict, Any
from .base import RegistrationPolicy, PolicyResult, PolicyFactory


class DirectRegistrationPolicy(RegistrationPolicy):
    """直接报名策略：无需人工审核，名额未满自动通过"""

    def evaluate(self, student: Dict[str, Any], activity: Dict[str, Any], context: Dict[str, Any]) -> PolicyResult:
        capacity = int(activity["capacity"])
        approved_count = int(context.get("approved_count", 0))

        if approved_count >= capacity:
            return PolicyResult(
                can_proceed=False,
                initial_status="已拒绝",
                message=f"报名失败：活动名额已满（上限 {capacity} 人，当前已通过 {approved_count} 人）"
            )

        return PolicyResult(
            can_proceed=True,
            initial_status="已通过",
            message="恭喜您，直接报名成功！您的状态为【已通过】"
        )


# 注册策略到工厂
PolicyFactory.register("DIRECT", DirectRegistrationPolicy)
PolicyFactory.register("直接报名", DirectRegistrationPolicy)
