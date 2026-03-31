# AutoLab Roadmap

这份路线图描述的是“从开源平台原型走向更成熟平台”的方向，不替代当前公开定位。

建议配合阅读：

- [README.md](README.md)
- [CURRENT_LIMITS.md](CURRENT_LIMITS.md)
- [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)

## 当前阶段

项目当前定位为 `v0.x` 的开源平台原型，重点是：

- 跑通目标导向实验优化闭环
- 建立 task / run / observation / delivery 的统一对象模型
- 提供可演示的 dashboard 与 demo 前端

如果要对外公开介绍，当前更适合强调“可运行、可演示、可扩展”，而不是强调“生产级完成度”。

## 已完成

- 任务建模、约束、模板与配置版本
- 多模型 surrogate + 动态 ensemble
- `builtin` 与 `botorch` 优化后端
- run bundle、playbook、质量门禁、推荐动作
- project workspace、task report、experiment ledger
- delivery connector 原型与 receipt 同步
- demo / dashboard 双前端

## 近期优先级

### P1. 开源可发布完善

- 发布说明与使用文档收口
- 仓库卫生、贡献指南、路线图、许可证
- 示例数据与演示路径稳定化
- 首页定位、FAQ、边界文档、发布检查项的互链收口

### P2. 平台生产化

- PostgreSQL 持久化落地
- 用户、权限、项目空间
- 更完善的日志、部署与监控

### P3. 真实实验系统接入

- LIMS / MES / 仪器 connector
- 结果自动回流
- 更完整的交付与审批链

### P4. 算法升级

- 更强 surrogate model zoo
- 多目标优化
- 多保真与约束 BO
- 更完整的不确定性校准

## 非短期目标

- 完全无人值守的物理实验自动化
- 行业级安全审批与 SOP 平台
- 多租户 SaaS 化交付
