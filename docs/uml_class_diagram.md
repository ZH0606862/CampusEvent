# CampusEvent 校园活动报名系统 - UML 类图模型

> **项目**：实验二 基于设计模式的校园活动报名与管理系统  
> **设计人**：李哲涵（242806010109）  

---

## 一、 初始架构 UML 类图 (Baseline-v1)

```mermaid
classDiagram
    class Student {
        +int student_id
        +string name
        +int score
    }

    class Activity {
        +int activity_id
        +string title
        +string category
        +string start_at
        +string location
        +int capacity
        +string policy_type
        +bool is_deleted
        +is_full(int approved_count) bool
    }

    class Registration {
        +int registration_id
        +int activity_id
        +int student_id
        +string status
        +string created_at
        +string updated_at
    }

    class Message {
        +int message_id
        +int student_id
        +int activity_id
        +string content
        +string created_at
        +bool is_read
    }

    class RegistrationPolicy {
        <<interface>>
        +evaluate(student, activity, context) PolicyResult*
    }

    class DirectRegistrationPolicy {
        +evaluate(student, activity, context) PolicyResult
    }

    class AuditRegistrationPolicy {
        +evaluate(student, activity, context) PolicyResult
    }

    class PolicyResult {
        +bool can_proceed
        +string initial_status
        +string message
    }

    class PolicyFactory {
        +create_policy(string policy_type) RegistrationPolicy
    }

    class RegistrationEvent {
        +int registration_id
        +int student_id
        +int activity_id
        +string old_status
        +string new_status
        +string action
        +string timestamp
    }

    class RegistrationObserver {
        <<interface>>
        +on_registration_changed(RegistrationEvent event)*
    }

    class InAppNotificationObserver {
        +on_registration_changed(RegistrationEvent event)
    }

    class EventPublisher {
        -List~RegistrationObserver~ observers
        +register_observer(RegistrationObserver observer)
        +publish(RegistrationEvent event)
    }

    class RegistrationService {
        -PolicyFactory policy_factory
        -EventPublisher event_publisher
        +register(student_id, activity_id) tuple
        +cancel(registration_id, student_id) tuple
        +approve(registration_id) tuple
        +reject(registration_id) tuple
    }

    class ActivityService {
        +create_activity(data) int
        +update_activity(id, data) bool
        +delete_activity(id) bool
        +get_activity_statistics(id) dict
        +list_activities(keyword) list
    }

    %% 继承实现关系
    RegistrationPolicy <|.. DirectRegistrationPolicy : Realization
    RegistrationPolicy <|.. AuditRegistrationPolicy : Realization
    RegistrationObserver <|.. InAppNotificationObserver : Realization

    %% 依赖与关联关系
    RegistrationPolicy ..> PolicyResult : Returns
    PolicyFactory ..> RegistrationPolicy : Creates
    RegistrationService --> PolicyFactory : Uses
    RegistrationService --> EventPublisher : Uses
    EventPublisher o-- RegistrationObserver : Aggregates
    RegistrationObserver ..> RegistrationEvent : Observes
    RegistrationService ..> RegistrationEvent : Fires
    RegistrationService ..> Registration : Manages
    ActivityService ..> Activity : Manages
```

---

## 二、 架构扩展点说明（针对需求变更）
- **报名规则扩展**：若新增“信用分阈值”或“问卷答题”策略，只需新建类实现 `RegistrationPolicy` 接口，并在 `PolicyFactory` 中登记类型，`RegistrationService` 的任何代码均**无需修改**。
- **通知机制扩展**：若新增“外部邮件推送”或“审计安全日志”，只需实现 `RegistrationObserver` 接口并注入 `EventPublisher`，报名主流程**完全零侵入**。
