# Demo Guide

本文档用于快速演示 AutoLab 当前版本，不需要先理解全部代码结构。

## 1. 目标

用最短路径演示三件事：

1. AutoLab 是什么
2. 它如何形成实验优化闭环
3. 当前实例不是静态页面，而是真实运行数据

## 2. 最短准备步骤

### 安装 API 依赖

```bash
cd /path/to/quant-inverse-system
python3 -m pip install -r requirements-api.txt
```

如果你还要启用真实 `botorch` 后端：

```bash
python3 -m pip install -r requirements-botorch.txt
```

### 生成演示数据

```bash
mkdir -p data

python3 -m quant_inverse_system.cli simulate-demo \
  --config examples/sample_task.json \
  --db data/system.db \
  --iterations 2
```

### 启动服务

```bash
cd /path/to/quant-inverse-system
PYTHONPATH=src python3 -m uvicorn quant_inverse_system.api.app:create_app --factory --reload
```

如果你偏好更短的仓库入口，也可以直接用：

```bash
make install-api
make demo-data
make serve
```

或分别调用：

```bash
bash scripts/generate_demo_data.sh
bash scripts/serve_local.sh
```

## 3. 演示入口

### 对外展示页

中文：

```text
http://127.0.0.1:8000/demo?lang=zh&project_id=battery-lab&task_id=battery-demo
```

英文：

```text
http://127.0.0.1:8000/demo?lang=en&project_id=battery-lab&task_id=battery-demo
```

### 操作型工作台

```text
http://127.0.0.1:8000/dashboard
```

## 4. 推荐演示顺序

### 第一步：打开 `/demo`

讲清楚：

- AutoLab 是目标导向的实验优化平台
- 不是单一预测模型
- 当前实例有真实任务、真实 run、真实收敛和执行链

建议重点看：

- 首屏定位
- 五步闭环流程
- 收敛轨迹
- 执行链与下一步建议
- 系统信号

建议在 `/demo` 里顺手解释这三个信号的分工：

- `search_mode`
  - 当前批次更偏探索、偏利用还是平衡
- `batch_quality`
  - 当前 proposal 批次作为实验批次的整体健康度
- `recommended_recovery`
  - 综合最近多轮搜索趋势、批次质量和校准趋势后的任务级建议
  - 对外讲法可以直接说成“任务级恢复建议”

如果页面里出现任务级批次诊断，可以按下面方式讲：

- `latest_batch_profile`
  - 最近一轮批次构成的摘要快照
- `diagnostics_timeline`
  - 按迭代展开的诊断趋势列表
- `role_targets / role_balance_gap / missing_roles`
  - 这一轮希望的候选构成、实际缺口和当前缺少的角色

如果页面上出现以下词，可以直接按用户视角解释：

- 目标配置摘要（`objective_summary`）
  - 单目标时表示单目标配置，多目标时表示多目标配置
  - 当前版本仍按单目标语义执行，只是把多个目标作为配置展示出来
- 候选构成（`batch composition`，内部字段名仍是 `role_balance`）
  - 表示这一批候选在探索、利用和均衡之间的搭配
- 可选提升树模型（boosting models）
  - 没装额外依赖时会显示为不可用，不代表系统坏了

### 第二步：打开 `/dashboard`

讲清楚：

- 这里不是宣传页，而是真实工作台
- 可以选项目、选任务、生成提议、录入结果
- 每一轮都有 run、report、delivery、receipt 和模型诊断

建议重点看：

- 任务摘要
- 待执行提议
- 结果录入
- 迭代报表
- 模型池和策略诊断

进入 `Run Bundle` 时，建议明确区分两类建议：

- run 级
  - `auto_strategy / next_actions`
- task 级
  - `task_recommended_recovery`
  - 也可以直接解释为“任务级建议”

前者回答“当前这个 run 下一步做什么”，后者回答“当前整个任务最该先处理什么”。

## 5. 如果要现场演示一次“继续下一轮”

在 `/dashboard` 里：

1. 选择 `battery-lab / battery-demo`
2. 生成结果草稿
3. 给几条 proposal 填入接近目标的 `y_real`
4. 提交结果
5. 再点生成提议

建议模拟值：

- `80.9`
- `81.1`
- `81.2`
- `80.8`

这样最容易演示“系统正在逼近目标”。

## 6. 一分钟讲法

可以直接这样说：

> AutoLab 是一个面向实验与工业优化的自动设计平台。  
> 用户给出目标指标，系统自动提出下一轮实验或工艺参数；真实结果回来后，再自动更新模型并进入下一轮。  
> 它不是单点预测工具，而是一套完整的闭环实验优化系统。

## 7. 五分钟讲法

1. 先讲产品定位
2. 再讲五步闭环流程
3. 再展示实时收敛和 run 执行链
4. 最后切到工作台演示“生成提议 / 回填结果 / 继续下一轮”

## 8. 常见问题

### 页面打不开

- 检查服务是否已启动
- 检查端口是否是 `8000`
- 必要时改用 `--port 8001`

### `uvicorn` 找不到

改用：

```bash
PYTHONPATH=src python3 -m uvicorn quant_inverse_system.api.app:create_app --factory --reload
```

### 页面没有数据

先确认是否已经运行 `simulate-demo` 生成演示数据。

### 演示时怎么强调边界

建议明确说：

- 当前版本是 `v0.x` 开源平台原型
- 已能演示完整闭环
- 真实实验系统 connector 和生产化能力仍在下一阶段
