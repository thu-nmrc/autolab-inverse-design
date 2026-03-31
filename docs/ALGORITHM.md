# AutoLab Algorithm Notes

本文档面向技术读者，解释 AutoLab 当前版本的算法设计、默认策略以及当前边界。

如果你是第一次接触这个仓库，建议先读：

- [README.md](../README.md)
- [CURRENT_LIMITS.md](CURRENT_LIMITS.md)
- [FAQ.md](FAQ.md)

这份文档回答的是“当前算法层实际上做了什么”，不是未来愿景清单。

## 1. 问题定义

AutoLab 解决的不是普通“给定 `x` 预测 `y`”的问题，而是更贴近实验优化的目标导向任务：

- 给定目标指标 `y*`
- 在带约束的参数空间中寻找下一轮最值得验证的 `x`
- 利用真实实验结果持续更新模型与搜索策略

因此系统设计的重点不是单次预测精度，而是：

- 小样本条件下的稳定性
- 目标导向的候选生成
- 探索与利用平衡
- 结果回流后的持续自适应

## 2. 当前算法总览

当前版本的算法链由四层组成：

1. `model_zoo`
   一组可配置 surrogate models，用于学习 `x -> y`
2. `ModelEnsemble`
   对模型池做留一验证、打分和动态加权集成
3. `GoalOrientedBatchSolver`
   将目标值 `y*` 转换成 batch proposal
4. `optimizer_backend`
   负责候选规划与优化，当前支持 `builtin` 和 `botorch`

整体流程：

1. 用历史实验训练 surrogate models
2. 计算每个模型的误差和校准表现
3. 形成 ensemble mean/std
4. 基于目标导向 acquisition 生成候选
5. 批量选出下一轮实验点
6. 实验结果回流后重新评估和更新

## 3. Model Zoo

当前内置模型目录覆盖以下家族：

- `baseline`
  - `mean_baseline`
- `linear`
  - `linear`
  - `ridge_alpha_0.01`
  - `ridge_alpha_0.1`
  - `ridge_alpha_1.0`
  - `ridge_alpha_10.0`
- `polynomial`
  - `poly2_alpha_0.001`
  - `poly2_alpha_0.1`
  - `poly2_alpha_1.0`
- `local`
  - `knn_3`
  - `knn_5`
  - `local_linear_bw_0.75`
  - `local_linear_bw_1.5`
  - `idw_power_1.0`
  - `idw_power_2.0`
- `kernel`
  - `rbf_ls_0.75`
  - `rbf_ls_1.5`
  - `laplacian_ls_0.75`
  - `laplacian_ls_1.5`
- `tree_ensemble`
  - `rf_64`
  - `extra_trees_64`
  - 依赖 `scikit-learn`

模型目录通过 `GET /system/models` 或 `list-models` 暴露，包含：

- `family`
- `available`
- `default_enabled`
- `optional_dependency`

默认模型池不是“无限自动扩展”的 learned policy，而是当前代码内定义的一组稳健缺省项。任务也可以通过 `model_zoo` 显式指定要启用的模型条目；如果声明了不存在或本机依赖不可用的模型，建任务阶段会直接校验失败。

## 4. 为什么不是只选一个模型

AutoLab 当前采用的是动态集成，而不是 winner-takes-all。

理由：

- 昂贵实验场景通常样本少，单模型偶然偏差很大
- 不同阶段的响应面结构可能不同
- 同一个任务在冷启动和样本丰富阶段，最优模型家族往往会变化

因此系统做法是：

1. 每轮训练整个 `model_zoo`
2. 用留一验证或现有小样本评估每个模型
3. 综合 `mae`、`rmse`、`calibration_error`
4. 同时计算不确定性质量指标
   - `mean_predicted_std`
   - `calibration_ratio`
   - `std_scale`
   - `interval_coverage_1sigma`
   - `interval_coverage_2sigma`
   - `reliability_score`

其中 `std_scale` 采用经验覆盖校准：基于标准化残差的 68% 和 95% 分位近似，统一修正模型输出的后验/启发式标准差。
4. 计算 ensemble 权重
5. 输出集成后的 `mean/std`

这让系统更像“多位专家加权投票”，而不是赌一个冠军模型永远正确。

## 5. 不确定性设计

不确定性不是附属信息，而是候选生成的核心输入。

当前实现里的不确定性来源包括：

- `global_residual`
  来自全局残差统计
- `residual_plus_distance`
  残差与样本距离联合估计
- `neighbor_dispersion`
  邻域离散程度
- `kernel_similarity`
  核相似度衰减
- `tree_disagreement`
  树集成内部的分歧

当前开源基线实现里，不确定性主要来自残差统计、样本几何关系、核相似度、树内分歧和一部分模型的 posterior std；当前版本已经把 Bayesian ridge、ARD、RBF GP、Matern GP 纳入 catalog，并把“不确定性质量”作为模型评分的一部分。

## 6. 默认模型池策略

如果任务没有显式指定 `model_zoo`，系统会按任务画像自动裁剪默认模型池，而不是使用一组固定名单。

当前默认池的设计原则是：

- 保留跨家族归纳偏置，而不是押注单一模型
- 小样本阶段优先低复杂度和稳健 surrogate
- 在可选依赖存在时纳入树模型，增强非线性表达
- 通过留一验证误差和校准误差，而不是预设冠军模型，来决定最终 ensemble 权重

当前默认策略已经会结合：

- `dimension_band`
- `history_size`
- `response_profile`

来调整模型家族组合；但它仍然属于可解释规则策略，而不是 learned policy 级模型编排。对外描述时建议保持这个边界。

## 7. 目标导向候选生成

AutoLab 不是做纯最大化或最小化，而是逼近目标值 `y*`。

因此 acquisition 设计围绕“离目标还有多远”展开，当前支持：

- `goal_gap`
- `goal_ucb`
- `thompson_goal`

这些 acquisition 会与候选生成器、batch optimizer 组合使用，以输出更适合真实实验预算的下一轮方案。

当前 proposal/preview 结果里还会额外输出两类与目标达成直接相关的诊断：

- `target_hit_probability`
  - 在当前预测分布下，结果落入目标公差带内的概率
- `expected_target_gap`
  - 在当前预测分布下，到目标值的期望偏差

这让优化器不只是在“排序”，而是在显式回答“哪批候选更可能命中目标、风险更低”。

在当前版本里，这些 proposal 级信号还会进一步上卷成 optimizer 级诊断，例如：

- `search_mode`
  - 当前批次更偏探索、偏利用，还是相对平衡
- `batch_quality`
  - 当前批次整体质量是 `strong / acceptable / fragile`
- `selected_diversity_mean / selected_diversity_min`
  - 当前批次内部的多样性
- `selected_mean_novelty`
  - 当前批次相对历史实验的外推程度

这样系统不仅知道“选了哪些点”，还知道“这批点整体像不像一批健康的实验提议”。

在任务级报表里，这些信号会进一步聚合成：

- `latest_batch_profile`
  - 最近一轮批次构成的摘要快照
- `diagnostics_timeline`
  - 按迭代展开的趋势列表
- `role_targets / role_balance_gap / missing_roles`
  - 这一轮目标构成、实际缺口和缺失角色

当前 acquisition 已覆盖：

- `goal_gap`
  - 直接围绕预测目标偏差进行排序
- `goal_ucb`
  - 在目标偏差上加入乐观边界，兼顾探索
- `goal_pi`
  - 直接按“命中目标公差带的概率”进行排序，并保留少量不确定性奖励
- `thompson_goal`
  - 在预测分布上做 Thompson 风格采样，再按采样结果与目标的距离排序

同时，任务报表还会基于最近若干轮的搜索健康度、批次质量、候选构成和校准状态生成任务级 `recommended_recovery`，用于回答：

- 当前更该继续下一轮
- 还是先复核搜索策略
- 或先处理模型校准趋势

`recommended_recovery` 还会附带一份 `context`，明确指出建议主要来自哪类信号。当前上下文字段包括：

- `latest_search_health`
- `search_health_trend`
- `latest_search_mode`
- `latest_batch_quality`
- `batch_quality_trend`
- `latest_batch_profile`
- `diagnostics_timeline`
- `latest_calibration_status`
- `calibration_trend`

当这份任务级建议进入 run / playbook 视图时，字段名会显示为 `task_recommended_recovery`，供：

- `auto_strategy`
- `next_actions`
- playbook trace
- 人工审核

其中，`latest_batch_profile` 是最近一轮批次构成的摘要快照，`diagnostics_timeline` 是按迭代展开的趋势列表，适合直接判断最近几轮是否逐步偏离了健康的候选构成。

## 8. Optimizer Backends

### `builtin`

内置 backend 通过统一 adapter 编排：

- acquisition
- candidate generator
- batch optimizer

当前支持 `adaptive_bo` 等策略。`adaptive_bo` 的核心思想是：

1. 从候选池中找高分 seed
2. 围绕 seed 做局部 refinement
3. 合并原候选与 refinement
4. 做 batch 多样性选择

这是一种工程上更稳的 BO 风格近似实现。

### `botorch`

安装可选依赖后，`botorch` backend 会使用：

- `SingleTaskGP`
- `optimize_acqf`

来执行更正式的贝叶斯优化流程。

当前平台通过 adapter 把 `builtin` 和 `botorch` 放在统一 contract 下，并支持：

- request / response contract
- fallback 语义
- backend capability 摘要
- optimizer trace

## 9. 为什么当前算法设计是合理的

当前实现并不是追求“最复杂模型堆叠”，而是针对昂贵实验闭环做的合理折中：

- 小样本下先追求稳
- 不强依赖单模型
- 不确定性直接参与选点
- 目标值导向而不是通用回归导向
- 默认策略随任务规模和响应面画像自适应
- 后端既支持轻量内置实现，也支持正式 BO 工具链

因此当前版本适合：

- 高成本实验
- 低到中样本任务
- 需要快速闭环与可解释诊断的场景

## 10. 当前边界

当前算法层已经从 demo 提升到平台原型级，但仍有明确边界：

- 目标配置摘要（`objective_summary`）当前只表示展示层的配置说明
  - 它可以展示单目标或多目标配置
  - 但实际优化仍以单目标目标函数为主
- 仍偏向小到中维任务
- 多目标 BO 仍是预留位
- 多保真度仍是预留位
- 可选工业提升树模型依赖默认不安装，macOS 上的 `xgboost` / `lightgbm` 还可能需要 `libomp`
- 深度 ensemble / Transformer / PINN 级模型尚未接入
- 当前默认策略仍是工程规则 + 画像驱动，不是完全 learned policy

因此更准确的表述是：

- 当前版本已经具备合理、可运行、可解释的第一代算法骨架
- 但还不是最终形态的工业级最强优化栈

## 11. 对外沟通建议

对外介绍时，建议这样描述当前算法：

- 不是单一预测模型
- 是“多模型 surrogate + 动态集成 + 目标导向优化 + 实验回流更新”
- 当前已经支持真实 `BoTorch` backend
- 默认模型池会按任务规模和响应画像自动调整

不建议对外表述成：

- 自动发现一切最优模型
- 已完成所有工业级模型接入
- 已经是全场景最优算法平台

## 12. 相关接口

- `GET /system/models`
  查看系统模型目录
- `GET /tasks/{task_id}/model-zoo`
  查看任务当前实际模型池与策略诊断
- `GET /tasks/{task_id}/optimizer-capabilities`
  查看优化后端 contract
- `GET /tasks/{task_id}/optimizer-preview`
  预览下一轮候选、optimizer summary 与模型池策略
