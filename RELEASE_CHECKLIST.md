# Release Checklist

本文档用于把“可运行原型”推进到“可公开发布的开源项目”。

## A. 当前已具备

- [x] README、CHANGELOG、ROADMAP、CONTRIBUTING、LICENSE 已存在
- [x] CODE_OF_CONDUCT、SECURITY、issue / PR 模板已存在
- [x] GitHub Actions CI workflow 已存在
- [x] `/demo` 与 `/dashboard` 双前端已可演示
- [x] API、CLI、tests、requirements 分层已存在
- [x] `ALGORITHM.md`、`CURRENT_LIMITS.md`、`FAQ.md` 已补齐
- [x] `Makefile` 与 `scripts/` 已提供最短本地运行入口

## B. 公开仓库前必须完成

- [ ] 初始化或同步到正式 git 仓库 / 代码托管平台
- [x] README 首页、快速开始与演示路径可直接跑通
- [x] `Makefile` / `scripts/` 入口与 README、演示文档一致
- [x] 开源首页口径统一为 `v0.x` 原型，不宣称生产级稳定
- [x] `CHANGELOG.md` 更新到本次版本
- [x] `ROADMAP.md` 与当前阶段一致
- [x] 示例配置和演示命令可直接使用
- [ ] 仓库内不包含本地数据库、drop 目录和临时产物
- [x] 对外文案中不写死本地绝对路径
- [x] 明确支持范围、适用场景和当前边界

## C. 发布材料建议补齐

- [x] 公开仓库首页的双语定位摘要
- [x] FAQ / Current Limits / Algorithm 之间的交叉链接
- [x] 面向开发者的最短本地跑通路径
- [x] 面向外部受众的演示入口说明

## D. 工程卫生建议补齐

- [x] 仓库级行为规范 / 安全说明 / issue or PR 模板最小集合
- [x] 包元数据与版本信息自洽
- [x] requirements 与 pyproject 描述一致
- [x] CI 覆盖 unit tests / compile / frontend syntax checks

## E. 验证

- [x] `python3 -m unittest discover -s tests`
- [x] `python3 -m compileall src`
- [x] `node --check src/quant_inverse_system/api/static/demo.js`
- [x] `node --check src/quant_inverse_system/api/static/dashboard.js`
- [x] `make release-check`

## F. 发布后继续补强

- [ ] PostgreSQL 持久化落地
- [ ] 用户 / 权限 / 项目空间
- [ ] 真实实验系统 connector
- [ ] 多目标 / 多保真优化
- [ ] 更强 model zoo 与更完整不确定性校准
