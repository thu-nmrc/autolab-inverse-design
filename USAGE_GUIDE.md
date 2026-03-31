# Usage Guide

本文档聚焦 AutoLab 的实际使用方式，包括：

- CLI 常用命令
- 数据格式
- 约束与生命周期
- API 与前端入口
- run bundle / package 的语义

如果你第一次接触项目，建议先看 [README.md](README.md)。如果你要做对外演示，优先看 [DEMO_GUIDE.md](DEMO_GUIDE.md)。

## 1. 常用命令

创建任务：

```bash
python3 -m quant_inverse_system.cli init-task \
  --config examples/sample_task.json \
  --db data/system.db
```

创建和查看项目：

```bash
python3 -m quant_inverse_system.cli create-project \
  --project-id battery-lab \
  --project-name "Battery Lab" \
  --db data/system.db

python3 -m quant_inverse_system.cli list-projects \
  --db data/system.db

python3 -m quant_inverse_system.cli get-project-report \
  --project-id battery-lab \
  --db data/system.db
```

生成初始实验点：

```bash
python3 -m quant_inverse_system.cli bootstrap \
  --task-id battery-demo \
  --db data/system.db
```

录入实验结果：

```bash
python3 -m quant_inverse_system.cli observe \
  --task-id battery-demo \
  --db data/system.db \
  --observations /path/to/observations.json
```

生成下一轮候选：

```bash
python3 -m quant_inverse_system.cli propose \
  --task-id battery-demo \
  --db data/system.db
```

查看任务摘要和报表：

```bash
python3 -m quant_inverse_system.cli summary \
  --task-id battery-demo \
  --db data/system.db

python3 -m quant_inverse_system.cli report-task \
  --task-id battery-demo \
  --db data/system.db
```

查看模型目录和任务模型池：

```bash
python3 -m quant_inverse_system.cli list-models \
  --db data/system.db

python3 -m quant_inverse_system.cli describe-model-zoo \
  --task-id battery-demo \
  --db data/system.db
```

查看任务级诊断：

```bash
python3 -m quant_inverse_system.cli task-diagnostics \
  --task-id battery-demo \
  --db data/system.db
```

本地生成演示数据：

```bash
python3 -m quant_inverse_system.cli simulate-demo \
  --config examples/sample_task.json \
  --db data/demo.db \
  --iterations 4
```

## 2. Run 与交付链

导出某个 run 的 bundle：

```bash
python3 -m quant_inverse_system.cli export-run-bundle \
  --task-id battery-demo \
  --run-id <run-id> \
  --db data/system.db \
  --preset validation
```

导出 package.zip：

```bash
python3 -m quant_inverse_system.cli export-run-package \
  --task-id battery-demo \
  --run-id <run-id> \
  --db data/system.db \
  --preset validation \
  --output /tmp/battery-run-package.zip
```

签收和交接：

```bash
python3 -m quant_inverse_system.cli acknowledge-run \
  --task-id battery-demo \
  --run-id <run-id> \
  --db data/system.db \
  --actor ops-user \
  --note "scheduled on pilot line"

python3 -m quant_inverse_system.cli handoff-run \
  --task-id battery-demo \
  --run-id <run-id> \
  --db data/system.db \
  --actor lab-operator \
  --note "pushed to execution team"
```

语义区别：

- `bundle`：运行态聚合视图，给控制台、调度器、agent 使用
- `package.zip`：外部交付产物，给实验侧或归档系统使用

当前 `package.zip` 包含：

- `manifest.json`
- `bundle.json`
- `checklist.csv`
- `observation_template.csv`
- `events.json`

## 3. 观测数据格式

`observe` 读取 JSON 数组，每项示例：

```json
[
  {
    "proposal_id": "a-proposal-id",
    "y_real": 83.41,
    "batch_no": "B-001",
    "equipment_id": "reactor-7",
    "operator": "lab-7",
    "fidelity_level": "lab",
    "experiment_cost": 180.5,
    "duration_seconds": 5400,
    "tags": ["screening", "priority"],
    "conditions": {
      "pressure": 1.2
    },
    "metadata": {
      "comment": "stable run"
    }
  }
]
```

结构化字段会单独落库，可用于筛选、统计和报表。

## 4. 约束与生命周期

当前版本支持线性约束，适合配方比例、工艺组合上限、物料守恒等第一类工业规则：

```json
{
  "constraints": [
    {
      "name": "sum_limit",
      "coefficients": {
        "x1": 1.0,
        "x2": 1.0
      },
      "upper_bound": 8.0
    }
  ]
}
```

任务生命周期状态包括：

- `created`
- `waiting_observation`
- `running`
- `succeeded`
- `stopped_budget`

任务摘要还会返回：

- `stop_reason`
- `open_proposals`
- `remaining_budget`

## 5. 查询与筛选

按结构化字段筛选实验记录：

```bash
python3 -m quant_inverse_system.cli list-experiments \
  --task-id battery-demo \
  --db data/system.db \
  --batch-no B-001 \
  --equipment-id reactor-7 \
  --tag priority \
  --limit 20
```

支持的过滤条件：

- `--batch-no`
- `--equipment-id`
- `--operator`
- `--fidelity-level`
- `--tag`
- `--min-y`
- `--max-y`
- `--limit`

## 6. 优化配置

当前已抽象出的主要插件位：

- `acquisition_strategy`
  - `goal_gap`
  - `goal_ucb`
  - `goal_pi`
  - `thompson_goal`
- `candidate_generator`
  - `global`
  - `hybrid`
- `optimizer_backend`
  - `builtin`
  - `botorch`
- `optimizer_strategy`
  - `ranked_pool`
  - `adaptive_bo`

推荐组合：

- 小样本稳健：`goal_ucb + hybrid`
- 更关注命中概率：`goal_pi + hybrid`
- 更强调探索：`thompson_goal + hybrid + adaptive_bo`

## 7. API 与前端入口

启动 API：

```bash
PYTHONPATH=src python3 -m uvicorn quant_inverse_system.api.app:create_app --factory --reload
```

页面入口：

- `http://127.0.0.1:8000/demo`
- `http://127.0.0.1:8000/dashboard`

关键 API：

- `GET /system/models`
- `GET /tasks/{task_id}/model-zoo`
- `GET /tasks/{task_id}/optimizer-preview`
- `GET /tasks/{task_id}/diagnostics`
- `GET /tasks/{task_id}/summary`
- `GET /tasks/{task_id}/report`
- `GET /tasks/{task_id}/runs/{run_id}/bundle`
- `POST /tasks/{task_id}/observations`
- `POST /tasks/{task_id}/runs/{run_id}/execute-playbook`

## 8. 前端分工

`/demo` 适合：

- 对外讲产品
- 展示闭环流程
- 展示实时状态、收敛和系统信号

`/dashboard` 适合：

- 真实操作
- 任务创建与配置
- proposal / observation / run / report 管理

## 9. 进一步阅读

- 演示流程：[DEMO_GUIDE.md](DEMO_GUIDE.md)
- 算法设计：[ALGORITHM.md](ALGORITHM.md)
- 当前边界：[CURRENT_LIMITS.md](CURRENT_LIMITS.md)
- 常见问题：[FAQ.md](FAQ.md)
