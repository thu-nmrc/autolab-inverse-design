# Contributing to AutoLab

感谢你关注 `AutoLab`。

当前项目仍处于 `v0.x` 阶段，欢迎围绕以下方向贡献：

- 优化器与模型后端
- 存储后端与真实实验系统连接器
- Dashboard / demo 前端体验
- 文档、示例与测试覆盖

参与社区前，建议先阅读 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## 开发环境

基础安装：

```bash
cd /path/to/quant-inverse-system
python3 -m pip install -e .
```

开发建议安装：

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pip install -r requirements-botorch.txt
python3 -m pip install -r requirements-boosting.txt
```

如果你在 macOS 上从零安装工业 boosting 依赖，先执行：

```bash
brew install libomp
```

## 本地验证

提交前至少执行：

```bash
python3 -m unittest discover -s tests
python3 -m compileall src
node --check src/quant_inverse_system/api/static/demo.js
node --check src/quant_inverse_system/api/static/dashboard.js
```

## 贡献约定

- 尽量保持 `core / optimization / storage / integrations / api` 的边界清晰
- 新增能力优先补测试，再补 README 或独立文档
- 面向用户的 UI 文案优先采用简洁产品语言，不直接暴露内部实现术语
- 新增外部后端时，优先通过 `adapter / factory / protocol` 接入，不要把逻辑写死在 engine

## 推荐贡献主题

- PostgreSQL 持久化实现
- LIMS / MES / 仪器接口 connector
- 更强的 surrogate model zoo
- 多目标与约束 BO
- 用户、权限、项目空间治理

## Issue / PR 建议格式

- 背景：要解决什么问题
- 改动：改了哪些模块
- 验证：跑了哪些命令
- 风险：是否影响现有 demo / dashboard / API 行为
