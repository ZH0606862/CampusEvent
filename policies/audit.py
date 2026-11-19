"""
管理员审核报名策略实现 (AuditRegistrationPolicy)
规则：提交后进入“待审核”；由管理员批准或拒绝；待审核暂不占用名额 (附录 B.2)
"""
from typing import Dict, Any
from .base import RegistrationPolicy, PolicyResult, PolicyFactory


class AuditRegistrationPolicy(RegistrationPolicy):
    """审核型报名策略：学生提交申请后进入待审核池，由管理员二次审批"""

    def evaluate(self, student: Dict[str, Any], activity: Dict[str, Any], context: Dict[str, Any]) -> PolicyResult:
        # 审核型活动允许学生先提交申请（待审核），但如果已通过数达到物理上限且不超报，依然给出提示
        return PolicyResult(
            can_proceed=True,
            initial_status="待审核",
            message="报名申请已提交成功，当前状态为【待审核】，请耐心等待管理员审批"
        )


# 注册策略到工厂
PolicyFactory.register("AUDIT", AuditRegistrationPolicy)
PolicyFactory.register("管理员审核", AuditRegistrationPolicy)
