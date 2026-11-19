# 《软件工程》课程实验报告 - 实验二

**实验名称**：实验二：基于设计模式的校园活动报名与管理系统 (CampusEvent)  
**学生姓名**：李哲涵  
**学生学号**：242806010109  
**专业班级**：计算机科学与技术 24计科一班  
**任课教师**：林卫中、赵丽萍  
**提交日期**：2026年11月19日  
**代码仓库**：[请填入 GitHub 仓库地址]  
**在线访问地址**：[请填入 云服务器或公网 Web 地址]  
**版本标签**：`baseline-v1` (初始版本) | `change-v2` (需求变更版本)  

---

## 一、 实验目标与初始需求范围

### 1.1 实验目标
1. 深入理解面向对象领域建模，识别实体、业务服务与依赖边界，绘制标准 UML 类图与时序图；
2. 掌握并运用**策略模式（Strategy Pattern）**解耦易变的业务规则，运用**观察者模式（Observer Pattern）**解耦事件通知；
3. 实践“**学生设计先行，AI辅助实现与需求变更**”的软件工程工作流；
4. 面对需求变更单（CR），开展影响分析，在 Git 分支上组织最小化代码增量修改并实施回归测试；
5. 运用客观量化指标（新增类数、修改核心类数、回归失败数等）科学评价软件的可维护性与扩展性。

### 1.2 初始需求与业务边界（附录 B）
- **核心业务**：
  - 管理员发布、编辑、软删除校园活动，设定名称、类型、时间、地点、容量上限及报名方式；
  - 学生浏览与关键字检索活动，查看实时名额统计；
  - 学生提交报名，禁止同一活动出现重复有效报名；
  - 初始支持“直接报名”（名额充足直接通过）与“管理员审核”（提交后待审核，管理员审批时再次检查名额）；
  - 报名与审批流转自动触发站内信通知；
  - 学生可主动取消“待审核”或“已通过”报名，名额同步释放；
  - 数据在服务重启后保持强一致性。

---

## 二、 软件架构设计与设计模式决策

### 2.1 职责划分与领域建模（设计任务 A）
系统遵循单一职责原则（SRP）与分层架构思想，划分以下核心模块：
- **领域实体层**：`Student`（学生）、`Activity`（活动）、`Registration`（报名记录）、`Message`（站内信）；
- **策略控制层**：抽象接口 `RegistrationPolicy` 与具体实现类，由 `PolicyFactory` 进行生命周期管理；
- **事件驱动层**：领域事件 `RegistrationEvent` 与分发中心 `EventPublisher`，连接抽象观察者 `RegistrationObserver`；
- **核心服务层**：`RegistrationService`（报名事务编排）、`ActivityService`（活动管理与名额统计）、`NotificationService`（消息服务）。

### 2.2 策略模式设计决策（设计任务 B）
- **痛点分析**：若在报名主服务中通过 `if-else` 判断活动类型，新增规则时必须修改核心业务主干，违反开闭原则。
- **设计解耦**：定义统一接口 `RegistrationPolicy.evaluate(student, activity, context)`。
- **关键设计考量（公共规则 vs 策略责任）**：
  - **公共规则**：活动的物理硬容量上限（Capacity）由上层服务统一把关，阻断无效流转；
  - **策略责任**：状态流转决策（如直接赋予“已通过”还是进入“待审核”池）由具体策略负责。在审核型策略中，明确待审核**暂不占用名额**，赋予系统最大的审批灵活性。

### 2.3 观察者模式解耦通知机制（设计任务 C）
- **痛点分析**：报名业务如果直接依赖站内信或邮件发送，消息组件的故障可能波及报名核心主事务。
- **设计解耦**：当报名状态转移发生时，发射 `RegistrationEvent`。`EventPublisher` 统一向注册的观察者广播。
- **关键设计考量（事务保护与防重复通知）**：
  - **通知失败不影响主事务**：在事件广播时，对每个观察者调用包裹 `try...except` 保护与日志留痕。哪怕通知模块发生数据库死锁或网络异常，也绝对不向上传导异常，**确保合法的报名记录安全持久化**；
  - **防重复通知**：仅在状态发生真实跃迁时发射事件，结合事件指纹保证幂等性。

---

## 三、 系统架构 UML 模型与关键时序交互

### 3.1 UML 类图模型
系统初版与变更版的类结构如下所示：

```mermaid
classDiagram
    class RegistrationPolicy {
        <<interface>>
        +evaluate(student, activity, context) PolicyResult*
    }
    class DirectRegistrationPolicy { +evaluate() PolicyResult }
    class AuditRegistrationPolicy { +evaluate() PolicyResult }
    class CreditThresholdPolicy { +evaluate() PolicyResult }

    class RegistrationObserver {
        <<interface>>
        +on_registration_changed(RegistrationEvent event)*
    }
    class InAppNotificationObserver { +on_registration_changed() }
    class AuditLogObserver { +on_registration_changed() }

    class EventPublisher {
        -List~RegistrationObserver~ observers
        +register_observer()
        +publish()
    }

    class RegistrationService {
        -PolicyFactory policy_factory
        -EventPublisher event_publisher
        +register()
        +cancel()
        +approve()
        +reject()
    }

    RegistrationPolicy <|.. DirectRegistrationPolicy
    RegistrationPolicy <|.. AuditRegistrationPolicy
    RegistrationPolicy <|.. CreditThresholdPolicy
    RegistrationObserver <|.. InAppNotificationObserver
    RegistrationObserver <|.. AuditLogObserver
    RegistrationService --> EventPublisher
    EventPublisher o-- RegistrationObserver
    RegistrationService --> RegistrationPolicy
```

### 3.2 关键交互时序（报名与审批）
1. **直接报名流程**：学生请求 $\rightarrow$ 前置重复性与活动时间校验 $\rightarrow$ 策略评估通过 $\rightarrow$ 落库持久化 $\rightarrow$ 广播事件 $\rightarrow$ 站内信观察者写入消息 $\rightarrow$ 返回成功；
2. **管理员审批流程**：管理员点击批准 $\rightarrow$ **二次复核当前剩余名额（防超员）** $\rightarrow$ 状态变更为“已通过” $\rightarrow$ 广播审批事件 $\rightarrow$ 站内信观察者发送通知 $\rightarrow$ 刷新名额统计。

---

## 四、 实施过程与 Git 版本演化轨迹

本实验严格遵循指导书 1.3 节与 3.4 节进度规范，保留完整 Git 演化证据：

```
[commit 081a1a2] (tag: baseline-v1) 初始设计、初始系统实现与 C1~C10 核心测试通过
       \
        [branch: feature/cr-v2] 实施 CR-01 积分门槛策略与 CR-02 审计日志观察者
         \
[commit change-v2] (tag: change-v2) 合并变更，完成全量回归测试与可维护性报告
```

1. **里程碑 1 (baseline-v1)**：
   - 绘制 UML 类图与时序图，编写设计决策报告；
   - 指导 AI 按设计生成代码，编写 10 项核心验收测试，全部绿色通过，封存标签 `baseline-v1`。
2. **里程碑 2 (change-v2)**：
   - 接收需求变更单 CR-01（积分门槛准入）与 CR-02（安全审计日志）；
   - 编写变更影响分析报告（附录 D.4），开辟分支 `feature/cr-v2`；
   - 新增策略类与观察者类，运行回归测试，打上标签 `change-v2`。

---

## 五、 测试用例执行与回归验收表

测试环境：Windows 11，Python 3.13.9，pytest 9.2.0。

| 用例编号 | 场景描述 / 测试输入 | 期望结果 | 实际执行证据 | 结论 |
| :---: | :--- | :--- | :--- | :---: |
| **C1** | 管理员创建直接报名活动，容量2 | 创建成功，名额与统计准确 | `test_c1_create_direct_activity PASSED` | **通过** |
| **C2** | 学生A报名直接报名活动 | 直接变为“已通过”并生成通知 | `test_c2_student_direct_registration PASSED` | **通过** |
| **C3** | 学生A再次提交相同活动报名 | 拒绝重复有效报名 | `test_c3_prevent_duplicate_active_registration PASSED` | **通过** |
| **C4** | 名额已满后学生C再报名 | 学生B通过，学生C因满额失败 | `test_c4_capacity_limit_rejection PASSED` | **通过** |
| **C5** | 创建审核型活动，学生A申请 | 状态为“待审核”，不占名额 | `test_c5_audit_activity_registration PASSED` | **通过** |
| **C6** | 管理员批准A的待审核报名 | 状态变更为“已通过”且发送通知 | `test_c6_admin_approve_registration PASSED` | **通过** |
| **C7** | 管理员拒绝另一待审核报名 | 状态变更为“已拒绝”且发送通知 | `test_c7_admin_reject_registration PASSED` | **通过** |
| **C8** | 批准操作时容量已满 | 批准失败，严防人数超员 | `test_c8_approval_capacity_overflow_prevention PASSED` | **通过** |
| **C9** | 学生取消待审核或已通过报名 | 状态“已取消”，名额同步释放 | `test_c9_cancel_registration_and_update_statistics PASSED` | **通过** |
| **C10**| 重启系统查询活动、报名、通知 | 数据一致性完整复原 | `test_c10_restart_persistence_consistency PASSED` | **通过** |
| **CR-01**| 积分达标与不达标学生报名门槛活动 | 达标直接通过，未达标阻断拦截 | `test_cr1_credit_threshold_... PASSED` | **通过** |
| **CR-02**| 扩展安全审计观察者 | 报名与取消事件自动留痕 | `test_cr2_audit_log_observer_tracking PASSED` | **通过** |

**回归测试总体结果**：全量 13 项自动化测试全部通过（`13 passed in 0.75s`），**回归失败数为 0**。

---

## 六、 需求变更影响与可维护性量化对照（指导书 3.7 节）

### 6.1 量化对比数据
依据 `git diff baseline-v1 change-v2` 统计结果：
- **新增类数**：2 个（`CreditThresholdPolicy`、`AuditLogObserver`）；
- **修改的核心业务类数**：**0 个**（`RegistrationService` 核心代码修改行数为 **0 行**）；
- **回归失败数**：**0 次**；
- **AI 协作轮次**：2 轮极速完成；
- **变更用时**：约 35 分钟。

### 6.2 模式收益与工程反思（回答指导书 5.3 核心问题）
1. **哪些设计决策是学生做出的？**
   - 抽象策略接口与工厂设计、名额公共校验与策略差异职责的切分、观察者模式中异常隔离保护主事务的决策，均由学生设计主导；
2. **哪些变更因此变得更容易？**
   - 引入积分门槛策略与审计日志观察者时，完全做到了“插件式”新增类，核心报名主流程代码零改动，避免了引入新的回归缺陷；
3. **模式的代价是什么？**
   - 设计模式增加了类和接口的数量，略微增加了初期的架构设计成本。但在软件全生命周期的演化背景下，这种前期投入极大地降低了后期的维护与测试成本。

---

## 七、 附录：部署说明与访问方式

- **本地启动命令**：
  ```bash
  pip install -r requirements.txt
  python app.py
  ```
  浏览器访问：`http://127.0.0.1:5001`
- **自动化测试命令**：
  ```bash
  pytest -v
  ```
- **云端部署 Web 网址**：[请填入部署后网址]
