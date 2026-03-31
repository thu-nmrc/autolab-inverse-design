# AutoLab

`AutoLab` 是当前对外品牌名，产品副标题为 `Closed-loop Inverse Design Platform`。

仓库与包名当前仍保留 `Quant Inverse System`，用于内部工程标识与兼容现有代码结构。

AutoLab 是一个面向实验与工业优化的开源平台原型。它把“给定目标指标，反推下一轮实验参数，并根据真实结果持续更新”的闭环流程收成了统一的任务、运行、交付和报表系统。

English summary:
AutoLab is an open-source prototype of a closed-loop inverse design platform for experiment and industrial optimization. It turns target metrics into the next batch of candidate parameters, records real results, and iterates through a unified task / run / delivery / report workflow.

## 概览

- 当前阶段：`v0.1` 原型，可运行、可演示、可二次开发
- 它能做：
  - 给定目标指标和参数空间，自动提出下一轮实验或工艺参数
  - 记录 proposal、observation、run、report、delivery 的完整闭环
  - 用多模型 surrogate + 目标导向优化器持续逼近目标
- 它不是什么：
  - 不是成熟生产级多租户平台
  - 不是已经接入真实实验系统的工业级产品
  - 不是单一预测模型或一次性优化脚本
- 最适合：
  - 研究验证
  - 平台扩展
  - 实验优化流程搭建
  - 对外演示与二次开发

如果你关心边界和适用范围，先看 [CURRENT_LIMITS.md](CURRENT_LIMITS.md) 和 [FAQ.md](FAQ.md)。

## 3 分钟跑起来

```bash
cd /path/to/quant-inverse-system
make install-api
make install-boosting
make demo-data
make serve
```

然后打开：

- `http://127.0.0.1:8000/demo`
- `http://127.0.0.1:8000/dashboard`

如果你在 macOS 上从零安装 boosting 依赖，先执行：

```bash
brew install libomp
```

更完整的依赖分层见 [REQUIREMENTS.md](REQUIREMENTS.md)。

发布前可以直接执行：

```bash
make release-check
```

## 文档地图

- 想看实际用法：看 [USAGE_GUIDE.md](USAGE_GUIDE.md)
- 想看工程结构：看 [ARCHITECTURE.md](ARCHITECTURE.md)
- 想先跑起来：看 [DEMO_GUIDE.md](DEMO_GUIDE.md)
- 想理解算法：看 [ALGORITHM.md](ALGORITHM.md)
- 想判断当前边界：看 [CURRENT_LIMITS.md](CURRENT_LIMITS.md)
- 想看常见问题：看 [FAQ.md](FAQ.md)
- 想看对外定位：看 [POSITIONING.md](POSITIONING.md)
- 想参与贡献：看 [CONTRIBUTING.md](CONTRIBUTING.md)
- 想看发布说明：看 [RELEASE_NOTES_v0.1.0.md](RELEASE_NOTES_v0.1.0.md)
- 想看发布前检查：看 [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)
- 想看路线图：看 [ROADMAP.md](ROADMAP.md)

## 核心能力

这个项目当前已经具备：

- 实验知识库：任务配置、候选提议、实测结果、模型评估全部落 SQLite
- 多模型代理层：`model_zoo` 可配置，内置 surrogate catalog 覆盖 baseline、linear、polynomial、local、kernel、tree ensemble、boosting
- 不确定性驱动：使用模型内残差、后验方差和跨模型分歧估计不确定性
- 目标导向逆向求解：围绕目标值做 batch 提议，并支持 acquisition/candidate generator/optimizer backend 插件位
- 闭环编排：初始探索、实验回写、重训、再提议、终止判断
- 服务化接口：API、CLI、`/dashboard`、`/demo`

更完整的工程结构和当前实现范围，见 [ARCHITECTURE.md](ARCHITECTURE.md)。如果你关注算法层，直接阅读 [ALGORITHM.md](ALGORITHM.md)。

## 安装

基础运行依赖 `numpy + scikit-learn`，因为默认 `model_zoo` 和核心 surrogate 层会直接使用 `scikit-learn`：

```bash
cd /path/to/quant-inverse-system
python3 -m pip install -e .
```

也可以直接用 requirements 文件：

```bash
python3 -m pip install -r requirements.txt
```

如果你要启用 API：

```bash
python3 -m pip install -e ".[api]"
```

或者：

```bash
python3 -m pip install -r requirements-api.txt
```

如果你要运行仓库默认测试、做本地开发，或和 CI 保持一致：

```bash
python3 -m pip install -r requirements-dev.txt
```

如果你要启用真实 `botorch` 优化后端：

```bash
python3 -m pip install -r requirements-botorch.txt
```

如果你要启用更完整的工业提升树模型池：

```bash
python3 -m pip install -r requirements-boosting.txt
```

在当前 workspace 中，`xgb_regressor`、`lightgbm_regressor`、`catboost_regressor` 都已可用。若你在 macOS 上从零安装这组 boosting 依赖，建议先执行 `brew install libomp`，再安装 `requirements-boosting.txt`。

更完整的分层依赖说明见 [REQUIREMENTS.md](REQUIREMENTS.md)。

如果你更喜欢最小入口，也可以直接使用：

```bash
make install-api
make install-dev
make install-boosting
make demo-data
make serve
```

## 使用方式

README 只保留项目概览与最短启动路径。更详细的实际用法已经拆到独立文档：

- 命令行、API、run bundle、观测格式、约束、任务生命周期：
  - [USAGE_GUIDE.md](USAGE_GUIDE.md)
- 演示流程和讲解顺序：
  - [DEMO_GUIDE.md](DEMO_GUIDE.md)
- 算法设计、默认模型池、优化后端和诊断：
  - [ALGORITHM.md](ALGORITHM.md)

如果你只是第一次上手，建议顺序是：

1. 先按上面的 `3 分钟跑起来`
2. 打开 `/demo` 理解产品
3. 打开 `/dashboard` 看真实工作台
4. 再根据需要去看 [USAGE_GUIDE.md](USAGE_GUIDE.md) 或 [ALGORITHM.md](ALGORITHM.md)

## 工业化升级建议

如果要把这个项目推进到生产级，下一步建议按优先级做：

1. 用 BoTorch 替换当前启发式候选生成，落真正的 goal-oriented BO。
2. 把 SQLite 升级为 PostgreSQL，并增加实验条件、批次、设备、成本等维表。
3. 引入约束系统，支持工艺边界、安全边界、离散变量和组合约束。
4. 加入多目标优化与 Pareto 前沿管理。
5. 接入任务编排器与实验执行系统，实现自动回传。
