"""
策略模式抽象基类与工厂 (Strategy Pattern)
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Type, Optional


class PolicyResult:
    """策略评估结果"""
    def __init__(self, can_proceed: bool, initial_status: str, message: str):
        self.can_proceed = can_proceed
        self.initial_status = initial_status  # "已通过" | "待审核" | "已拒绝"
        self.message = message

    def to_dict(self) -> Dict[str, Any]:
        return {
            "can_proceed": self.can_proceed,
            "initial_status": self.initial_status,
            "message": self.message
        }


class RegistrationPolicy(ABC):
    """报名规则抽象策略接口 (设计任务 B)"""

    @abstractmethod
    def evaluate(self, student: Dict[str, Any], activity: Dict[str, Any], context: Dict[str, Any]) -> PolicyResult:
        """
        评估报名请求
        :param student: 学生信息字典 (student_id, name, score)
        :param activity: 活动信息字典 (activity_id, title, capacity, start_at, ...)
        :param context: 上下文 (approved_count: 当前已通过人数, pending_count: 待审核人数)
        :return: PolicyResult
        """
        pass


class PolicyFactory:
    """策略工厂 (用于解耦具体策略与服务层)"""
    _registry: Dict[str, Type[RegistrationPolicy]] = {}

    @classmethod
    def register(cls, policy_type: str, policy_class: Type[RegistrationPolicy]) -> None:
        cls._registry[policy_type.upper()] = policy_class

    @classmethod
    def get_policy(cls, policy_type: str) -> RegistrationPolicy:
        key = (policy_type or "").strip().upper()
        if key not in cls._registry:
            raise ValueError(f"未知的报名策略类型: {policy_type}，支持的类型: {list(cls._registry.keys())}")
        return cls._registry[key]()
