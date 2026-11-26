# CampusEvent 校园活动报名系统 - UML 类图模型 (v2.0 变更版)

> **项目**：实验二 基于设计模式的校园活动报名与管理系统  
> **设计人**：李哲涵（242806010109）  

---

## 一、 需求变更后完整架构 UML 类图 (Change-v2)

```mermaid
classDiagram
    class Student {
        +int student_id
        +string name
        +int score
        +int grade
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

    class EmailLog {
        +int log_id
        +string recipient
        +int student_id
        +int activity_id
        +string subject
        +string content
        +string status
        +string error_message
        +string created_at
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

    class GradeLimitRegistrationPolicy {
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
        +on_registration_changed(RegistrationEvent event, string db_path)*
    }

    class InAppNotificationObserver {
        +on_registration_changed(RegistrationEvent event, string db_path)
    }

    class EmailNotificationObserver {
        +on_registration_changed(RegistrationEvent event, string db_path)
    }

    class MockEmailSender {
        +bool simulate_network_failure$
        +send_email(...) bool$
        +get_all_logs(string db_path) list$
    }

    class EventPublisher {
        -List~RegistrationObserver~ observers
        +register_observer(RegistrationObserver observer)
        +publish(RegistrationEvent event, string db_path)
    }

    class RegistrationService {
        -PolicyFactory policy_factory
        -EventPublisher event_publisher
        +register(student_id, activity_id) tuple
        +cancel(registration_id, student_id) tuple
        +approve(registration_id) tuple
        +reject(registration_id) tuple
    }

    %% 继承实现关系
    RegistrationPolicy <|.. DirectRegistrationPolicy : Realization
    RegistrationPolicy <|.. AuditRegistrationPolicy : Realization
    RegistrationPolicy <|.. GradeLimitRegistrationPolicy : Realization (CR-01新增)

    RegistrationObserver <|.. InAppNotificationObserver : Realization
    RegistrationObserver <|.. EmailNotificationObserver : Realization (CR-02新增)

    EmailNotificationObserver --> MockEmailSender : Uses
    MockEmailSender ..> EmailLog : Writes
    RegistrationService --> EventPublisher : Uses
    EventPublisher o-- RegistrationObserver : Aggregates
    RegistrationService ..> RegistrationPolicy : Evaluates
```
