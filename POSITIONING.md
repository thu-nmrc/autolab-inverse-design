# Positioning

本文档给出 AutoLab 当前版本适合对外使用的定位口径，方便统一 README、演示、路演和开源仓库首页表述。

## 1. 一句话版本

### 中文

AutoLab 是一个面向实验与工业优化的自动设计平台原型。

### English

AutoLab is an open-source prototype of a closed-loop inverse design platform for experiment and industrial optimization.

## 2. 两句话版本

### 中文

AutoLab 不是单一预测模型，而是一套目标导向的实验优化平台。  
它从目标指标出发，自动提出下一轮实验或工艺参数，并在真实结果回流后持续更新模型和决策。

### English

AutoLab is not a single prediction model but a goal-driven experiment optimization platform.  
It starts from a target metric, proposes the next batch of experimental or process parameters, and updates its models and decisions after real results return.

## 3. 对外介绍版本

### 中文

AutoLab 面向高成本实验与工业优化场景，把任务建模、候选生成、执行交付、结果回流和长期知识沉淀收成一个统一系统。  
当前版本已经具备可运行的闭环优化骨架、模型池、优化后端、run 执行链、交付回执、工作台和演示前端。

### English

AutoLab targets high-cost experimental and industrial optimization workflows by bringing task modeling, candidate generation, execution delivery, result return, and long-term knowledge accumulation into one system.  
The current version already provides a working closed-loop optimization core, model zoo, optimizer backends, run orchestration, delivery receipts, an operational workspace, and a demo frontend.

## 4. 推荐标签

### 中文

- 自动量化研究平台
- 闭环实验优化平台
- 面向实验与工业优化的自动设计平台
- 目标导向的实验方案生成系统

### English

- Automated quantitative research platform
- Closed-loop experiment optimization platform
- Closed-loop inverse design platform
- Goal-driven experiment orchestration system

## 5. 更稳的对外说法

推荐：

- 开源平台原型
- 可运行的闭环实验优化系统
- 可扩展的研究操作层

不推荐直接说：

- 生产级平台
- 成熟通用框架
- 全自动实验系统
- 全场景工业优化平台

## 6. 与常见概念的区别

### 和普通预测系统的区别

- 普通预测系统：给定 `x` 预测 `y`
- AutoLab：给定目标 `y*`，提出下一轮该试什么 `x`

### 和 AutoML 的区别

- AutoML：更关注模型选择和调参
- AutoLab：更关注实验闭环、候选生成、执行编排和结果回流

### 和实验自动化平台的区别

- 实验自动化平台：更关注设备、流程和执行自动化
- AutoLab：当前更偏实验优化引擎和研究操作层

## 7. 对外介绍建议顺序

如果要向外部介绍 AutoLab，建议按这个顺序：

1. 先说它是“目标导向的实验优化平台”
2. 再说它不是单一预测模型，而是闭环系统
3. 再说它已经具备 task / run / result / delivery / demo 前端
4. 最后再补当前边界：它仍是 `v0.x` 原型

