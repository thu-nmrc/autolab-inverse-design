# Architecture Guide

本文档说明 AutoLab 当前的工程结构和实现范围。  
如果你第一次接触项目，建议先看 [README.md](../README.md)；如果你想直接上手，优先看 [USAGE_GUIDE.md](USAGE_GUIDE.md)。

## 1. 工程结构

核心模块：

- `src/quant_inverse_system/config.py`
  - 任务配置、变量边界、约束和序列化
- `src/quant_inverse_system/storage/sqlite_store.py`
  - SQLite 持久化、任务报表、诊断摘要
- `src/quant_inverse_system/modeling/`
  - surrogate model zoo、动态 ensemble、不确定性估计与校准
- `src/quant_inverse_system/optimization/`
  - acquisition、candidate generation、batch proposal、optimizer backend
- `src/quant_inverse_system/core/engine.py`
  - 闭环编排入口，组织 task / run / delivery / report 主链
- `src/quant_inverse_system/api/app.py`
  - FastAPI 服务入口
- `src/quant_inverse_system/cli.py`
  - CLI 入口
- `src/quant_inverse_system/api/static/`
  - `/dashboard` 与 `/demo` 前端

## 2. 当前实现范围

当前版本是从 0 到 1 的可运行基线，重点是把“目标导向实验优化”真正做成一条平台主链。

已实现：

- 任务创建与配置校验
- 线性工艺约束过滤
- 初始 LHS 探索
- 实验提议持久化
- 实验观测回写
- 可配置 `model_zoo`
- 留一验证打分与动态集成加权
- 目标导向 batch 候选选择
- acquisition / candidate generator / optimizer backend 插件位
- 任务生命周期状态管理
- 任务摘要、run、report、delivery 与 receipt

明确预留：

- BoTorch / Ax / GPyTorch 更深集成
- 多目标优化
- 多保真度实验
- 约束优化器
- 外部 MES / LIMS / PLC 集成
- PostgreSQL / 更强持久化后端

## 3. 算法主线

项目当前的算法核心分成两层：

- 模型层
  - 多模型 surrogate
  - 动态 ensemble
  - 不确定性与校准
- 优化器层
  - 目标导向 acquisition
  - batch proposal
  - `builtin + botorch` 双 backend
  - 任务级诊断和恢复建议

更完整说明见 [ALGORITHM.md](ALGORITHM.md)。

## 4. 前端分工

- `/demo`
  - 对外展示页
  - 讲清产品定位、闭环流程、实时状态和系统信号
- `/dashboard`
  - 操作型工作台
  - 管理任务、proposal、observation、run、report、delivery

## 5. 当前定位

当前最准确的定位是：

- 可运行
- 可演示
- 可二次开发
- 可扩展的开源平台原型

还不是：

- 生产级多租户平台
- 成熟通用框架
- 已接入真实实验系统的工业级产品

更具体边界见 [CURRENT_LIMITS.md](CURRENT_LIMITS.md)。
