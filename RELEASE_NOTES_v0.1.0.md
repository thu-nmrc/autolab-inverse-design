# AutoLab v0.1.0 Release Notes

## Summary

`v0.1.0` 是 AutoLab 的首个可运行开源原型版本。

这一版的重点不是把所有能力都做满，而是把“目标导向实验优化”真正收成一个能运行、能演示、能继续扩展的平台骨架。

## What is included

### 1. Closed-loop optimization core

- task / proposal / observation / run 的统一对象模型
- bootstrap / propose / observe / retrain 的闭环主链
- 目标导向 batch proposal

### 2. Model and optimizer layer

- 可配置 `model_zoo`
- 动态 ensemble 加权
- `builtin` 与 `botorch` 双优化后端
- optimizer preview、contract、trace、strategy diagnostics

### 3. Execution orchestration

- run bundle
- playbook
- quality gate
- next actions
- delivery / receipt / handoff 原型链

### 4. Frontend surfaces

- `/dashboard` 操作型工作台
- `/demo` 对外演示页
- 中英切换

### 5. Open-source packaging

- README、ALGORITHM、FAQ、CURRENT_LIMITS、ROADMAP
- CONTRIBUTING、LICENSE、SECURITY
- issue / PR 模板

## What this release is good for

适合：

- 研究验证
- 闭环实验优化平台原型
- 对外演示
- 二次开发与架构扩展

## What this release is not yet

这一版还不是：

- 生产级多租户平台
- 成熟通用框架
- 已接入真实实验系统的工业级产品

具体边界见 [CURRENT_LIMITS.md](CURRENT_LIMITS.md)。

## Recommended reading order

如果你第一次接触 AutoLab，建议按这个顺序阅读：

1. [README.md](README.md)
2. [POSITIONING.md](POSITIONING.md)
3. [ALGORITHM.md](ALGORITHM.md)
4. [CURRENT_LIMITS.md](CURRENT_LIMITS.md)
5. [FAQ.md](FAQ.md)

## Next priorities after v0.1.0

1. PostgreSQL 落地
2. 用户 / 权限 / 项目空间
3. 真实实验系统 connector
4. 更强 model zoo 与多目标 / 多保真优化
5. 更成熟的发布层与公开仓库体验
