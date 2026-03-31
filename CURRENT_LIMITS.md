# Current Limits

本文档用于明确 AutoLab 当前版本的边界，避免把 `v0.x` 原型误解为成熟生产平台。

如果你正在准备公开仓库首页、对外介绍页或发布文案，建议与以下文档配合阅读：

- [README.md](README.md)
- [FAQ.md](FAQ.md)
- [ROADMAP.md](ROADMAP.md)
- [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)

## 1. 当前版本是什么

AutoLab 当前是一个：

- 可运行的开源平台原型
- 可演示的自动量化研究系统
- 可扩展的闭环实验优化骨架

它已经足够用于：

- 研究验证
- 内部原型评估
- 技术演示
- 二次开发与平台扩展

它还**不应**被直接表述为：

- 成熟通用框架
- 生产级多租户平台
- 全自动实验系统
- 已覆盖所有行业模型和实验连接器的工业平台

对外最稳的首页摘要可以写成：

> AutoLab is an open-source prototype for closed-loop inverse design and experiment optimization. It is runnable, demo-ready, and extensible, but not yet a production-grade general platform.

## 2. 当前明确支持的范围

当前版本已经支持：

- 任务建模、约束、预算、公差、模板
- 多模型 surrogate + 动态集成
- `builtin` 与 `botorch` 优化后端
- bootstrap / propose / observe / retrain 闭环
- run / bundle / playbook / quality gate / next actions
- project workspace、task report、experiment ledger
- dashboard / demo 双前端
- delivery connector 原型与 receipt 同步

## 3. 当前尚未完成的部分

### 存储与平台层

- PostgreSQL 仍是 contract ready，不是完整落地态
- 用户、权限、多租户尚未实现
- 审计、监控、部署、备份仍处于原型级

### 算法层

- 当前的目标配置摘要（`objective_summary`）只是展示层的配置说明，不等于真正的多目标优化实现
  - 多目标配置已可展示
  - 但优化执行仍以单目标语义为主
- 多目标优化尚未正式落地
- 多保真度优化尚未落地
- 更完整的不确定性校准仍未完成
- 深度模型、PINN、图模型等高级 surrogate 尚未接入
- 工业提升树可选模型默认不安装；在当前 workspace 中，`xgb_regressor`、`lightgbm_regressor`、`catboost_regressor` 都已可用。若你在 macOS 上从零安装这组依赖，先执行 `brew install libomp`，再安装 `requirements-boosting.txt`

### 实验接入层

- 当前有 delivery / receipt 原型
- 真实 LIMS / MES / 仪器 connector 尚未落地
- 自动结果回流仍需继续工程化

### 产品层

- dashboard / demo 已可演示，但仍在持续 polish
- 当前更偏“平台原型 + 演示前端”，不是成熟商业 UI

## 4. 当前最适合的使用方式

当前推荐的使用姿势：

- 作为技术验证平台
- 作为内部研究工具原型
- 作为闭环实验优化框架雏形
- 作为后续智能体 / LIMS / 设备接入的引擎层

当前不推荐直接用于：

- 高风险生产环境的完全自动执行
- 缺乏人工审批的工业参数直控
- 对 SLA、权限、审计、监控有严格要求的正式生产系统

如果你要回答“适合谁 / 不适合谁”，README 首页版本应以这一节为准；FAQ 则更适合给第一次接触项目的人快速判断。

## 5. 当前最适合的问题类型

AutoLab 当前更适合：

- 小到中样本实验优化
- 高成本试验场景
- 多变量影响单目标指标的问题
- 需要快速建立闭环的平台原型项目

当前不最适合：

- 极高维复杂控制问题
- 强实时控制系统
- 已有成熟行业专用优化器且强依赖物理仿真的场景

## 6. 对外沟通建议

对外更稳的说法是：

- “开源平台原型”
- “可运行的自动量化研究系统”
- “闭环实验优化平台雏形”
- “面向实验与工业优化的自动设计平台原型”

不建议直接说：

- “生产级平台”
- “成熟通用框架”
- “完全自动实验系统”
- “工业级全场景解决方案”

## 7. 下一步优先补强方向

从成熟度角度看，最值得优先补的是：

1. PostgreSQL 落地
2. 用户 / 权限 / 项目空间
3. 真实实验系统 connector
4. 更强 model zoo 与多目标 / 多保真优化
5. 更完整的对外文档与发布材料

更细的演进顺序见 [ROADMAP.md](ROADMAP.md)。
