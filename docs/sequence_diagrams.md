# CampusEvent 校园活动报名系统 - 关键交互时序图

> **项目**：实验二 基于设计模式的校园活动报名与管理系统  
> **设计人**：李哲涵（242806010109）  

---

## 一、 报名交互时序图 (Student Registration Sequence)

本图展示学生发起报名请求时的全流程交互：公共规则校验 $\rightarrow$ 策略模式动态分发 $\rightarrow$ 事务持久化 $\rightarrow$ 观察者模式广播通知。

```mermaid
sequenceDiagram
    autonumber
    actor Student as 学生 (Web端)
    participant RegCtrl as RegistrationController
    participant RegSvc as RegistrationService
    participant Factory as PolicyFactory
    participant Policy as RegistrationPolicy
    participant DB as SQLite Database
    participant Pub as EventPublisher
    participant Observer as InAppNotificationObserver

    Student->>RegCtrl: 点击“立即报名” POST /activities/{id}/register
    RegCtrl->>RegSvc: register(student_id, activity_id)
    
    rect rgb(240, 248, 255)
        Note over RegSvc, DB: 1. 公共边界规则前置校验
        RegSvc->>DB: 查询活动状态与开始时间
        DB-->>RegSvc: 返回活动对象
        RegSvc->>DB: 检查该学生是否存在有效报名 (待审核/已通过)
        DB-->>RegSvc: 无重复有效记录
    end

    rect rgb(255, 250, 240)
        Note over RegSvc, Policy: 2. 策略模式动态评估
        RegSvc->>Factory: get_policy(activity.policy_type)
        Factory-->>RegSvc: 返回策略实例 (DirectPolicy / AuditPolicy)
        RegSvc->>Policy: evaluate(student, activity, context)
        Policy-->>RegSvc: 返回 PolicyResult (can_proceed, initial_status)
    end

    rect rgb(245, 255, 250)
        Note over RegSvc, DB: 3. 数据持久化
        RegSvc->>DB: INSERT INTO registrations (status=initial_status)
        DB-->>RegSvc: 返回 registration_id
    end

    rect rgb(255, 240, 245)
        Note over RegSvc, Observer: 4. 观察者模式解耦通知 (异常保护隔离)
        RegSvc->>Pub: publish(RegistrationEvent)
        Pub->>Observer: on_registration_changed(event)
        Observer->>DB: INSERT INTO messages (站内信落库)
        DB-->>Observer: 消息写入成功
        Pub-->>RegSvc: 广播完成
    end

    RegSvc-->>RegCtrl: 报名成功 (返回最新状态与提示)
    RegCtrl-->>Student: 界面渲染成功结果并提示
```

---

## 二、 审批交互时序图 (Admin Approval Sequence)

本图展示管理员处理“待审核”申请时，系统进行二次名额竞争保护与通知解耦的交互流程。

```mermaid
sequenceDiagram
    autonumber
    actor Admin as 管理员 (Web端)
    participant AdminCtrl as AdminController
    participant RegSvc as RegistrationService
    participant ActSvc as ActivityService
    participant DB as SQLite Database
    participant Pub as EventPublisher
    participant Observer as InAppNotificationObserver

    Admin->>AdminCtrl: 点击“批准” POST /admin/registrations/{id}/approve
    AdminCtrl->>RegSvc: approve(registration_id)

    RegSvc->>DB: 查询报名记录 (必须为“待审核”)
    DB-->>RegSvc: 报名记录有效

    rect rgb(255, 245, 238)
        Note over RegSvc, ActSvc: 关键检查：审批时容量二次并发防护 (用例 C8)
        RegSvc->>ActSvc: get_activity_statistics(activity_id)
        ActSvc->>DB: 统计当前 approved_count
        DB-->>ActSvc: 返回当前已通过数
        ActSvc-->>RegSvc: capacity 与 approved_count 对比
        alt 当前已通过数 >= 容量上限
            RegSvc-->>AdminCtrl: 拦截报错："剩余名额不足，无法批准！"
            AdminCtrl-->>Admin: 提示审批失败 (不超出人数上限)
        else 仍有名额
            RegSvc->>DB: UPDATE registrations SET status = '已通过'
            DB-->>RegSvc: 更新持久化成功
            
            Note over RegSvc, Observer: 广播审批通过事件
            RegSvc->>Pub: publish(RegistrationEvent[status='已通过'])
            Pub->>Observer: on_registration_changed(event)
            Observer->>DB: INSERT INTO messages ("您的报名已获批准！")
            DB-->>Observer: 消息写入成功
            
            RegSvc-->>AdminCtrl: 审批成功
            AdminCtrl-->>Admin: 刷新申请列表，统计同步递增
        end
    end
```
