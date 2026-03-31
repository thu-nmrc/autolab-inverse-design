# FAQ

如果你在看公开仓库首页，建议按这个顺序阅读：

1. [README.md](README.md)
2. [CURRENT_LIMITS.md](CURRENT_LIMITS.md)
3. [ROADMAP.md](ROADMAP.md)

这份 FAQ 主要回答“这个项目适不适合我、当前到底做到哪一步”。

## 1. AutoLab 是什么

AutoLab 是一个面向实验与工业优化的自动设计平台原型。

它的核心目标不是单次预测，而是：

- 给定目标指标 `y*`
- 自动提出下一轮值得验证的参数 `x`
- 接收真实实验结果
- 更新模型并继续进入下一轮

更直接地说，它解决的是“目标驱动的实验优化”问题，而不是普通回归或普通 AutoML 问题。

## 2. 它和普通预测系统有什么区别

普通预测系统通常做的是：

- 输入 `x`
- 预测 `y`

AutoLab 做的是：

- 输入目标 `y*`
- 反推出下一轮该试什么 `x`
- 用真实结果继续闭环优化

所以它更像：

- 实验优化系统
- 自动量化研究平台
- 目标导向的研究操作层

而不是只给一个预测分数的模型服务。

## 3. 它和 AutoML 一样吗

不一样。

AutoML 关注的是：

- 自动选模型
- 自动调参
- 提高预测性能

AutoLab 关注的是：

- 如何用一组 surrogate models 支撑下一轮实验决策
- 如何把 proposal、observation、run、delivery、receipt 串起来
- 如何在真实结果回流后继续更新决策

所以可以说：

- AutoLab 可能会使用 AutoML 风格的组件
- 但它本身不是一个 AutoML 框架

## 4. 当前系统能自动选择模型吗

能，但当前是“在预设模型池中动态评估和加权”，不是无限自动发现一切新模型。

当前实现包括：

- 可配置 `model_zoo`
- 动态 ensemble 加权
- 默认模型池 + 显式模型池覆盖
- 策略诊断输出到 API / dashboard / demo

这意味着当前已经具备：

- 多模型动态选择
- 多模型目录与能力探测
- 基本的模型家族诊断

但还没有做到：

- 自动引入全新外部模型
- learned policy 级别的模型编排

补充一点，当前对外最容易混淆的三类字段分别是：

- `search_mode / batch_quality`
  - 当前 proposal batch 的 optimizer 级判断
- `recommended_recovery`
  - 任务级、跨最近多轮诊断得出的恢复建议
- `task_recommended_recovery`
  - 上述任务级建议进入 run / playbook 视图后的字段名

页面里另外两个常见词可以这样理解：

- 目标配置摘要（`objective_summary`）
  - 只有一个目标时，显示为单目标配置
  - 有多个目标时，显示为多目标配置，但当前优化仍按单目标语义执行
- 候选构成（`batch composition`，内部字段名仍是 `role_balance`）
  - 表示这一批候选在探索、利用和均衡角色上的搭配是否过于单一

任务级批次诊断里的几个常见字段可以这样理解：

- `latest_batch_profile`
  - 最近一轮批次构成的摘要
- `diagnostics_timeline`
  - 多轮诊断趋势列表
- `role_targets / role_balance_gap / missing_roles`
  - 这轮希望的构成、当前缺口、和缺少的候选角色

## 5. 当前用的是什么优化方法

当前优化层支持：

- `builtin`
- `botorch`

`builtin` 是平台内置的、无外部依赖的 BO 风格近似实现。  
`botorch` 是接入正式贝叶斯优化后端的实现。

因此当前系统已经不是纯启发式脚本，而是具备：

- 目标导向 acquisition
- batch proposal
- backend adapter
- optimizer trace

补充一点：

- 页面里的“提升树模型”指的是可选的 boosting 系列模型
- 默认核心模型层本身依赖 `scikit-learn`
- 在当前 workspace 中，`xgb_regressor`、`lightgbm_regressor`、`catboost_regressor` 都已可用
- 如果你在 macOS 上从零安装这组模型，先执行 `brew install libomp`，再安装 `requirements-boosting.txt`
- 如果你只想跑服务和默认模型池：安装 `requirements-api.txt`
- 如果你想跑仓库默认测试和本地开发：安装 `requirements-dev.txt`

## 6. 当前适合什么场景

最适合的场景通常有这些特征：

- 实验成本高
- 每轮试错代价大
- 样本数少
- 多个输入变量共同影响一个关键目标
- 希望每轮实验都更接近目标，而不是盲试

典型例子包括：

- 电池配方
- 材料与合金
- 化工反应条件
- 工艺参数优化
- 高成本实验系统

如果你需要更简短的公开表述，可直接沿用 README 首页的“适合谁 / 不适合谁”摘要。

## 7. 当前不适合什么场景

当前不最适合：

- 强实时控制系统
- 极高维复杂控制问题
- 已有成熟行业专用优化器并强依赖物理仿真的场景
- 对权限、SLA、审计、监控要求严格的生产环境

## 8. 当前能接真实实验环境吗

理论上可以，而且当前已经有接口骨架。

现在已有：

- run package
- delivery connector
- receipt 同步
- observation 回流

但当前还没有完成：

- 真实 LIMS connector
- 真实 MES / 仪器 API connector
- 全自动结果回传链

所以更准确的说法是：

- 当前已具备接入真实实验环境的骨架
- 但真实工业系统对接仍需继续工程化

## 9. 当前可以拿来直接生产部署吗

不建议直接作为成熟生产平台使用。

当前更适合：

- 技术验证
- 演示
- 平台孵化
- 内部研究工具原型

具体边界见 [CURRENT_LIMITS.md](CURRENT_LIMITS.md)。

如果你想看后续会先补什么，再看 [ROADMAP.md](ROADMAP.md)。

## 10. 当前项目最大的价值是什么

最大的价值不是“模型更复杂”，而是把这些原本分散的环节收成了一套统一系统：

- 任务建模
- 候选生成
- 结果回流
- 闭环编排
- 报表
- 交付与回执
- 前端工作台和演示层

所以它的真正价值在于：

- 把实验优化从“算法点工具”推进成“平台”

## 11. 它现在算成熟框架了吗

还不算成熟通用框架。

更准确的定位是：

- 一个可运行、可演示、可扩展的开源平台原型
- 一个有框架雏形的系统

如果未来继续演进，才会逐步走向：

- 更稳定的接口
- 更完整的插件体系
- 更成熟的发布级文档
- 更强的工业模型与实验连接器

## 12. 现在最值得补的是什么

如果按成熟度优先级看，当前最值得补的是：

1. PostgreSQL 落地
2. 用户 / 权限 / 项目空间
3. 真实实验系统 connector
4. 更强 model zoo 与多目标 / 多保真优化
5. 更完整的公开发布材料

对外发布前的最后检查建议看 [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)。
