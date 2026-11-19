"""
观察者模式事件分发与抽象接口 (Observer Pattern - 设计任务 C)
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class RegistrationEvent:
    """报名状态变更领域事件"""
    def __init__(
        self,
        registration_id: int,
        student_id: int,
        activity_id: int,
        activity_title: str,
        old_status: Optional[str],
        new_status: str,
        action: str,  # "REGISTER" | "APPROVE" | "REJECT" | "CANCEL"
        timestamp: Optional[str] = None
    ):
        self.registration_id = registration_id
        self.student_id = student_id
        self.activity_id = activity_id
        self.activity_title = activity_title
        self.old_status = old_status
        self.new_status = new_status
        self.action = action
        self.timestamp = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class RegistrationObserver(ABC):
    """报名状态变更抽象观察者"""

    @abstractmethod
    def on_registration_changed(self, event: RegistrationEvent, db_path: str) -> None:
        """
        响应报名事件
        :param event: RegistrationEvent 实例
        :param db_path: 数据库文件路径
        """
        pass


class EventPublisher:
    """事件分发器 (发布-订阅中心)"""
    def __init__(self):
        self._observers: List[RegistrationObserver] = []

    def register_observer(self, observer: RegistrationObserver) -> None:
        """注册观察者"""
        if observer not in self._observers:
            self._observers.append(observer)

    def remove_observer(self, observer: RegistrationObserver) -> None:
        """移除观察者"""
        if observer in self._observers:
            self._observers.remove(observer)

    def publish(self, event: RegistrationEvent, db_path: str) -> None:
        """
        广播事件给所有观察者 (设计任务 C 核心防御机制)
        原则：通知失败必须留痕，但绝不得导致已经合法提交的报名记录被回滚或消失！
        """
        for observer in self._observers:
            try:
                observer.on_registration_changed(event, db_path)
            except Exception as e:
                # 留痕记录异常，隔离故障，不影响报名主事务
                logger.error(f"观察者 [{observer.__class__.__name__}] 执行通知异常: {str(e)}", exc_info=True)
