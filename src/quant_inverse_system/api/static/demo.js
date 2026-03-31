const nodes = {
  langZhBtn: document.getElementById("langZhBtn"),
  langEnBtn: document.getElementById("langEnBtn"),
  heroStats: document.getElementById("heroStats"),
  heroTargetValue: document.getElementById("heroTargetValue"),
  overviewBadge: document.getElementById("overviewBadge"),
  overviewMetrics: document.getElementById("overviewMetrics"),
  convergenceBadge: document.getElementById("convergenceBadge"),
  convergencePanel: document.getElementById("convergencePanel"),
  workspaceEvidence: document.getElementById("workspaceEvidence"),
  projectSpotlight: document.getElementById("projectSpotlight"),
  taskSpotlight: document.getElementById("taskSpotlight"),
  runSpotlight: document.getElementById("runSpotlight"),
  systemSignals: document.getElementById("systemSignals"),
};

const navSectionIds = ["workflow", "workspace", "scenarios"];
const navLinks = Array.from(document.querySelectorAll(".topnav a"));

const demoState = {
  loaded: false,
  error: null,
  projects: [],
  tasks: [],
  templates: [],
  storage: null,
  delivery: null,
  modelCatalog: [],
  featuredProject: null,
  featuredTask: null,
  projectSummary: null,
  taskSummary: null,
  taskConfig: null,
  modelZooStrategy: null,
  optimizerCapabilities: null,
  report: null,
  experiments: [],
  runBundle: null,
};

const i18n = {
  zh: {
    pageTitle: "AutoLab | Closed-loop Inverse Design Platform",
    brandSubtitle: "Closed-loop Inverse Design Platform",
    navWorkflow: "流程",
    navCapabilities: "系统能力",
    navWorkspace: "实时演示",
    navScenarios: "场景",
    topbarDashboardLink: "进入工作台",
    heroEyebrow: "AutoLab · Closed-loop Inverse Design Platform",
    heroTitle: "面向实验与工业优化的自动设计平台",
    heroText: "围绕目标指标自动生成方案，并用真实结果持续优化下一轮。",
    heroPrimaryLink: "查看闭环流程",
    heroSecondaryLink: "打开真实工作台",
    heroCoreLabel: "AutoLab 循环",
    heroCoreText: "生成候选方案 → 验证真实结果 → 更新模型 → 进入下一轮",
    overviewEyebrow: "产品定位",
    overviewTitle: "把目标指标转成下一轮最值得做的方案。",
    overviewCard1Title: "以目标指标为中心",
    overviewCard1Text: "围绕目标值直接生成下一轮候选方案。",
    overviewCard2Title: "以实验为闭环",
    overviewCard2Text: "每轮执行和结果都会进入同一条闭环。",
    overviewCard3Title: "以平台为交付",
    overviewCard3Text: "不是脚本堆叠，而是一套可运行的平台。",
    problemEyebrow: "为什么需要 AutoLab",
    problemTitle: "试错贵，就不能靠盲试。",
    problemText:
      "AutoLab 不是替代研究人员，而是把目标定义、候选生成、执行交付、结果回流和知识沉淀收成一条连续的研究运营链。",
    problem1Title: "实验成本高，不能靠盲目试错",
    problem1Text: "每一轮都要提高命中率。",
    problem2Title: "正向模型不稳定，单一模型不够",
    problem2Text: "多模型与持续更新比单一模型更可靠。",
    problem3Title: "执行与结果回传不能再靠手工拼接",
    problem3Text: "执行、回执和结果必须回到同一系统里。",
    workflowEyebrow: "AutoLab 工作方式",
    workflowTitle: "五步进入下一轮。",
    workflowStep1Title: "定义目标指标",
    workflowStep1Text: "设定目标、公差、约束与预算。",
    workflowStep2Title: "生成候选方案",
    workflowStep2Text: "生成下一批最值得验证的参数组合。",
    workflowStep3Title: "执行实验或生产",
    workflowStep3Text: "下发执行清单与执行包。",
    workflowStep4Title: "回流真实结果",
    workflowStep4Text: "回填结果并完成质量检查。",
    workflowStep5Title: "更新并进入下一轮",
    workflowStep5Text: "更新模型，继续逼近目标。",
    capabilitiesEyebrow: "已建成并可运行",
    capabilitiesTitle: "不是 demo，是平台。",
    capability1Title: "真实优化后端",
    capability1Text: "支持内置引擎与 BoTorch。",
    capability2Title: "执行编排链",
    capability2Text: "支持执行链、质量门禁与审计。",
    capability3Title: "实验与项目台账",
    capability3Text: "支持项目、任务、实验与版本台账。",
    capability4Title: "交付与回执",
    capability4Text: "支持交付、回执与交接。",
    architectureEyebrow: "平台架构",
    architectureTitle: "从目标定义到实验回传，这是一条完整的平台链路。",
    architecture1Title: "任务建模",
    architecture1Text: "变量、约束、公差、预算、项目空间和模板，统一建模。",
    architecture2Title: "优化引擎层",
    architecture2Text: "集成代理模型、优化引擎、方案预演、搜索轨迹与候选方案规划。",
    architecture3Title: "执行编排层",
    architecture3Text: "本轮执行包、自动执行链、交付包、执行清单与交接。",
    architecture4Title: "结果回流层",
    architecture4Text: "CSV 预检、质量门禁、回执、实验台账与长期知识沉淀。",
    workspaceEyebrow: "当前实例运行视图",
    workspaceTitle: "",
    workspaceText: "所有面板都直接来自当前运行数据，用来展示系统此刻如何组织优化、执行和结果回流。",
    evidenceTask: "演示任务",
    evidenceBackend: "优化引擎",
    evidenceRunStage: "运行阶段",
    evidenceDelivery: "交付状态",
    panelOverviewEyebrow: "实时概览",
    panelOverviewTitle: "系统概览",
    panelConvergenceEyebrow: "收敛轨迹",
    panelConvergenceTitle: "目标收敛轨迹",
    panelProjectEyebrow: "演示项目",
    panelProjectTitle: "项目视图",
    panelTaskEyebrow: "演示任务",
    panelTaskTitle: "任务视图",
    panelRunEyebrow: "本轮执行",
    panelRunTitle: "执行链与下一步建议",
    panelSignalsEyebrow: "系统信号",
    panelSignalsTitle: "引擎、模型与交付",
    workspacePrimaryLink: "进入真实工作台演示",
    scenariosEyebrow: "应用场景",
    scenariosTitle: "适合高成本实验与工业优化",
    scenario1Title: "材料与配方",
    scenario1Text: "新材料、合金、电池、复合材料。",
    scenario2Title: "化工与工艺",
    scenario2Text: "反应条件、工艺窗口、批次参数。",
    scenario3Title: "高成本实验",
    scenario3Text: "高成本、长周期、低样本场景。",
    scenario4Title: "工业生产调参",
    scenario4Text: "多设备、多批次、多保真度调参。",
    finalEyebrow: "下一步",
    finalTitle: "进入工作台看真实流程",
    finalText: "AutoLab 已经具备完整的讲述、操作、交付和审计链路，适合正式演示与外部沟通。",
    finalPrimaryLink: "打开工作台",
    finalSecondaryLink: "返回顶部",
    langZh: "中文",
    langEn: "EN",
    loading: "加载中",
    stateLoading: "加载中",
    stateOffline: "离线",
    noTaskYet: "暂无任务",
    liveBadge: "实时 · {taskId}",
    heroTargetLabel: "目标指标 {value}",
    heroFallbackRunDelivery: "运行交付",
    heroFallbackAdaptiveLoop: "自适应循环",
    statBestGap: "最佳偏差",
    statLoopRounds: "闭环轮次",
    statRunStage: "运行阶段",
    statDeliveryState: "交付状态",
    stateTaskReady: "已建任务",
    stateWaitingTask: "等待任务",
    stateReceiptSynced: "已回执",
    stateDelivered: "已投递",
    statePendingDelivery: "待投递",
    metricProjects: "项目",
    metricTasks: "任务",
    metricTemplates: "模板",
    metricStorageBackend: "存储后端",
    metricDeliveryConnector: "交付连接器",
    metricActiveRun: "活跃运行",
    metricOpenProposals: "待执行提议",
    emptyProjectSummary: "当前没有项目摘要。创建项目后，这里会显示项目级实验台账和最优任务。",
    labelProject: "项目",
    textProjectSummary: "已归档任务 {taskCount} 个，累计实验 {experimentCount} 次，累计成本 {cost}。",
    pillActiveCount: "进行中 {count}",
    pillSucceededCount: "已完成 {count}",
    labelBestTask: "最佳任务",
    textProjectBestGap: "当前项目最佳偏差为 {gap}。",
    emptyTaskSummary: "当前没有任务摘要。创建任务并跑一轮闭环后，这里会显示目标、偏差、成本和运行阶段。",
    labelTask: "任务",
    textTaskSummary: "目标指标 {target}，容差 {tolerance}，当前最佳偏差 {gap}。",
    labelRunStage: "运行阶段",
    textTaskRunSummary: "当前运行进度 {progress}% ，累计成本 {cost}。{deliveryText}",
    deliveryDoneText: "交付包已投递。",
    deliveryPendingText: "交付包尚未投递。",
    pillExperiments: "{count} 次实验",
    pillOpenProposals: "{count} 个待执行提议",
    convergenceWaiting: "等待数据",
    emptyConvergence: "还没有足够的实验回流数据来绘制收敛轨迹。",
    convergenceObsCount: "{count} 条观测",
    convergenceAria: "收敛图",
    legendActual: "真实结果轨迹",
    legendTarget: "目标指标 = {value}",
    legendBestGap: "当前最佳偏差 {value}",
    labelLatestObservation: "最近一次观测",
    labelTargetMetric: "目标指标",
    labelBestObservedGap: "最佳偏差",
    labelObservationCount: "观测数量",
    textConvergenceSummary: "最近 {count} 次实验中，系统最佳点与目标指标的距离为 {gap}。这块用来直观证明它在逼近目标，而不是只会生成参数。",
    emptyRun: "当前还没有可展示的执行记录。启动初始采样或生成提议后，这里会展示执行链。",
    labelCurrentRun: "当前执行",
    pillQuality: "质量 {value}",
    pillDelivered: "已投递",
    pillNotDelivered: "未投递",
    pillHandedOff: "已交接",
    pillNotHandedOff: "未交接",
    stageDraft: "执行已创建",
    stageDeliveryPending: "待导出执行包",
    stageAwaitingReceipt: "等待回执",
    stageReadyForHandoff: "待交接",
    stageCollectingResults: "等待结果回流",
    stageCompleted: "已完成",
    emptyPlaybook: "当前还没有自动执行链轨迹。",
    playbookStopReason: "执行 {count} 步，停止原因：{reason}。",
    playbookLabel: "自动执行链",
    labelNextActions: "推荐下一步动作",
    emptyNextActions: "当前没有推荐动作。",
    nextActionLine: "{title}：{reason}",
    emptyOptimizer: "暂无优化器信息。",
    labelResolvedBackend: "当前引擎",
    textOptimizerSummary: "当前采用 {backend} 引擎，策略为 {strategy}。",
    signalOptimizerTitle: "优化引擎",
    emptyModelStrategy: "当前还没有模型策略摘要。",
    textModelStrategySummary: "当前阶段 {stage}，任务画像为 {profile}。",
    signalStrategyTitle: "模型策略",
    labelFamilyCoverage: "家族覆盖",
    pillBatch: "批量",
    pillSingle: "单点",
    pillConstraints: "支持约束",
    pillNoConstraints: "无约束",
    pillOptionalDependency: "可选依赖",
    pillBuiltin: "内置",
    labelAdapterContract: "引擎接入状态",
    emptyModel: "当前没有模型排行数据。",
    modelWeight: "权重 {value}",
    signalModelTitle: "模型榜单",
    emptyDelivery: "交付链信息暂不可用。",
    labelConnector: "连接器",
    textDeliveryTarget: "当前交付目标为 {target}，用于输出执行包、说明文件和回执文件。",
    signalDeliveryTitle: "交付链",
    pillExported: "已导出",
    pillNotExported: "未导出",
    pillReceiptSynced: "已同步回执",
    pillAwaitingReceipt: "等待回执",
    labelReceipt: "回执状态",
    textReceiptSummary: "最近投递时间 {deliveredAt}，回执同步时间 {receiptAt}。",
    fallbackWaitingReceipt: "等待回执",
    timelineCompleted: "已完成",
    timelineCurrent: "当前阶段",
    timelineUpcoming: "待执行",
    taskStatusCreated: "已创建",
    taskStatusRunning: "运行中",
    taskStatusWaitingObservation: "等待结果",
    taskStatusSucceeded: "已完成",
    taskStatusStoppedBudget: "预算停止",
    taskStatusUnknown: "未知状态",
    errorLoadPrefix: "演示数据加载失败：",
    unavailableOverview: "系统概览暂时不可用。",
    unavailableProject: "项目数据暂不可用。",
    unavailableTask: "任务数据暂不可用。",
    unavailableRun: "当前执行链暂不可用。",
    unavailableOptimizer: "优化器信息暂不可用。",
    unavailableModel: "模型榜单暂不可用。",
    unavailableDelivery: "交付链信息暂不可用。",
  },
  en: {
    pageTitle: "AutoLab | Closed-loop Inverse Design Platform",
    brandSubtitle: "Closed-loop Inverse Design Platform",
    navWorkflow: "Flow",
    navCapabilities: "Capabilities",
    navWorkspace: "Live",
    navScenarios: "Use cases",
    topbarDashboardLink: "Open workspace",
    heroEyebrow: "AutoLab · Closed-loop Inverse Design Platform",
    heroTitle: "An automated design platform for experiment and industrial optimization",
    heroText: "AutoLab turns target metrics into executable plans and keeps improving the next round with real results.",
    heroPrimaryLink: "See the workflow",
    heroSecondaryLink: "Open live workspace",
    heroCoreLabel: "AutoLab Loop",
    heroCoreText: "Design candidates → Verify outcomes → Retrain → Iterate",
    overviewEyebrow: "Product positioning",
    overviewTitle: "Turn target metrics into the next best experiment plan.",
    overviewCard1Title: "Target-driven",
    overviewCard1Text: "Generate the next candidate plan directly from the target.",
    overviewCard2Title: "Closed-loop by design",
    overviewCard2Text: "Every round stays inside one operating loop.",
    overviewCard3Title: "Delivered as a platform",
    overviewCard3Text: "Built as a platform, not a stack of scripts.",
    problemEyebrow: "Why AutoLab",
    problemTitle: "When experiments are expensive, blind iteration breaks down.",
    problemText:
      "AutoLab does not replace researchers. It connects target definition, candidate generation, execution delivery, result return, and knowledge accumulation into one continuous operating chain.",
    problem1Title: "Experiments are too expensive for blind iteration",
    problem1Text: "Each round needs a higher hit rate.",
    problem2Title: "Forward models are incomplete, so one model is never enough",
    problem2Text: "Multiple models and constant updates are more reliable than one fixed model.",
    problem3Title: "Execution and feedback cannot stay stitched together manually",
    problem3Text: "Execution, receipts, and results need to return to one system.",
    workflowEyebrow: "How AutoLab works",
    workflowTitle: "Five steps into the next round.",
    workflowStep1Title: "Define the target metric",
    workflowStep1Text: "Set the target, tolerance, constraints, and budget.",
    workflowStep2Title: "Generate candidate plans",
    workflowStep2Text: "Generate the next highest-value candidate settings.",
    workflowStep3Title: "Run experiments or production",
    workflowStep3Text: "Send the execution checklist and package.",
    workflowStep4Title: "Return real results",
    workflowStep4Text: "Return results and pass quality checks.",
    workflowStep5Title: "Update and iterate",
    workflowStep5Text: "Update the model and keep moving toward the target.",
    capabilitiesEyebrow: "Built and running",
    capabilitiesTitle: "Not a demo. A running platform.",
    capability1Title: "Real optimization backends",
    capability1Text: "Supports the builtin engine and BoTorch.",
    capability2Title: "Execution orchestration",
    capability2Text: "Supports execution flow, quality gates, and audit.",
    capability3Title: "Experiment and project ledger",
    capability3Text: "Supports project, task, experiment, and version ledgers.",
    capability4Title: "Delivery and receipts",
    capability4Text: "Supports delivery, receipts, and handoff.",
    architectureEyebrow: "Platform architecture",
    architectureTitle: "From target definition to experiment feedback, the platform covers the full operating chain.",
    architecture1Title: "Task design",
    architecture1Text: "Variables, constraints, tolerances, budgets, project spaces, and templates are modeled in one place.",
    architecture2Title: "Optimizer layer",
    architecture2Text: "The platform coordinates ensemble surrogates, engine selection, previews, traces, and candidate planning.",
    architecture3Title: "Execution layer",
    architecture3Text: "Execution packages, automated action chains, delivery packages, execution checklists, and handoffs are orchestrated together.",
    architecture4Title: "Feedback layer",
    architecture4Text: "CSV preflight checks, quality gates, receipts, experiment ledgers, and long-term knowledge accumulation close the loop.",
    workspaceEyebrow: "Live instance view",
    workspaceTitle: "",
    workspaceText: "Every panel is rendered from live instance data to show how the system is currently orchestrating optimization, execution, and result return.",
    evidenceTask: "Featured task",
    evidenceBackend: "Optimizer backend",
    evidenceRunStage: "Run stage",
    evidenceDelivery: "Delivery status",
    panelOverviewEyebrow: "Live overview",
    panelOverviewTitle: "System overview",
    panelConvergenceEyebrow: "Convergence proof",
    panelConvergenceTitle: "Convergence track",
    panelProjectEyebrow: "Featured project",
    panelProjectTitle: "Project view",
    panelTaskEyebrow: "Featured task",
    panelTaskTitle: "Task view",
    panelRunEyebrow: "Execution flow",
    panelRunTitle: "Execution chain and next actions",
    panelSignalsEyebrow: "System signals",
    panelSignalsTitle: "Engine, models, and delivery",
    workspacePrimaryLink: "Open the live workspace",
    scenariosEyebrow: "Application scenarios",
    scenariosTitle: "Designed for high-cost experiments and industrial optimization.",
    scenario1Title: "Materials and formulation",
    scenario1Text: "Materials, alloys, batteries, formulations.",
    scenario2Title: "Chemical and process settings",
    scenario2Text: "Reaction settings, process windows, batch parameters.",
    scenario3Title: "High-cost experiments",
    scenario3Text: "High-cost, slow-cycle, low-sample settings.",
    scenario4Title: "Industrial parameter tuning",
    scenario4Text: "Multi-device, multi-batch, multi-fidelity tuning.",
    finalEyebrow: "Next step",
    finalTitle: "Open the workspace to see the real flow",
    finalText: "AutoLab already has the core structure needed for external demos: explainable, operable, deliverable, and auditable.",
    finalPrimaryLink: "Open workspace",
    finalSecondaryLink: "Back to top",
    langZh: "中文",
    langEn: "EN",
    loading: "Loading",
    stateLoading: "Loading",
    stateOffline: "Offline",
    noTaskYet: "No task yet",
    liveBadge: "Live · {taskId}",
    heroTargetLabel: "Target {value}",
    heroFallbackRunDelivery: "Run delivery",
    heroFallbackAdaptiveLoop: "Adaptive loop",
    statBestGap: "Best gap",
    statLoopRounds: "Loop rounds",
    statRunStage: "Run stage",
    statDeliveryState: "Delivery state",
    stateTaskReady: "Task ready",
    stateWaitingTask: "Waiting for task",
    stateReceiptSynced: "Receipt synced",
    stateDelivered: "Delivered",
    statePendingDelivery: "Pending delivery",
    metricProjects: "Projects",
    metricTasks: "Tasks",
    metricTemplates: "Templates",
    metricStorageBackend: "Storage backend",
    metricDeliveryConnector: "Delivery connector",
    metricActiveRun: "Active run",
    metricOpenProposals: "Open proposals",
    emptyProjectSummary: "No project summary is available yet. Once a project exists, this panel will show project-level experiment evidence and the best task.",
    labelProject: "Project",
    textProjectSummary: "{taskCount} archived tasks, {experimentCount} completed experiments, total cost {cost}.",
    pillActiveCount: "{count} active",
    pillSucceededCount: "{count} succeeded",
    labelBestTask: "Best task",
    textProjectBestGap: "The best gap in this project is currently {gap}.",
    emptyTaskSummary: "No task summary is available yet. Create a task and run one loop to show the target, gap, cost, and run stage here.",
    labelTask: "Task",
    textTaskSummary: "Target metric {target}, tolerance {tolerance}, current best gap {gap}.",
    labelRunStage: "Run stage",
    textTaskRunSummary: "Current run progress {progress}% and total cost {cost}. {deliveryText}",
    deliveryDoneText: "The run package has been delivered.",
    deliveryPendingText: "The run package has not been delivered yet.",
    pillExperiments: "{count} experiments",
    pillOpenProposals: "{count} open proposals",
    convergenceWaiting: "Waiting",
    emptyConvergence: "There is not enough experiment feedback yet to draw a convergence track.",
    convergenceObsCount: "{count} obs",
    convergenceAria: "Convergence chart",
    legendActual: "Actual result track",
    legendTarget: "Target metric = {value}",
    legendBestGap: "Best gap {value}",
    labelLatestObservation: "Latest observation",
    labelTargetMetric: "Target metric",
    labelBestObservedGap: "Best gap",
    labelObservationCount: "Observations",
    textConvergenceSummary: "Across the latest {count} observations, the best point is {gap} away from the target metric. This panel proves the system is actually moving toward the target instead of only generating parameters.",
    emptyRun: "No execution record is available yet. Start bootstrap or propose to populate the execution flow.",
    labelCurrentRun: "Current execution",
    pillQuality: "Quality {value}",
    pillDelivered: "Delivered",
    pillNotDelivered: "Not delivered",
    pillHandedOff: "Handed off",
    pillNotHandedOff: "Not handed off",
    stageDraft: "Run created",
    stageDeliveryPending: "Export package",
    stageAwaitingReceipt: "Await receipt",
    stageReadyForHandoff: "Ready for handoff",
    stageCollectingResults: "Collect results",
    stageCompleted: "Completed",
    emptyPlaybook: "No automated execution trace is available yet.",
    playbookStopReason: "Executed {count} steps; paused at: {reason}.",
    playbookLabel: "Action chain",
    labelNextActions: "Recommended next actions",
    emptyNextActions: "No recommended action is available right now.",
    nextActionLine: "{title}: {reason}",
    emptyOptimizer: "No optimizer information is available.",
    labelResolvedBackend: "Active engine",
    textOptimizerSummary: "Active engine {backend}, running strategy {strategy}.",
    signalOptimizerTitle: "Optimization engine",
    emptyModelStrategy: "No model strategy summary is available yet.",
    textModelStrategySummary: "Current phase {stage} with a {profile} response profile.",
    signalStrategyTitle: "Model strategy",
    labelFamilyCoverage: "Family coverage",
    pillBatch: "Batch",
    pillSingle: "Single",
    pillConstraints: "Constraints",
    pillNoConstraints: "No constraints",
    pillOptionalDependency: "Optional dep",
    pillBuiltin: "Builtin",
    labelAdapterContract: "Integration status",
    emptyModel: "No model ranking is available yet.",
    modelWeight: "Weight {value}",
    signalModelTitle: "Model leaderboard",
    emptyDelivery: "Delivery information is currently unavailable.",
    labelConnector: "Connector",
    textDeliveryTarget: "Current delivery target {target}. AutoLab exports execution packages, manifests, and receipt files through this connector.",
    signalDeliveryTitle: "Delivery chain",
    pillExported: "Exported",
    pillNotExported: "Not exported",
    pillReceiptSynced: "Receipt synced",
    pillAwaitingReceipt: "Awaiting receipt",
    labelReceipt: "Receipt status",
    textReceiptSummary: "Latest delivery time {deliveredAt}; receipt sync time {receiptAt}.",
    fallbackWaitingReceipt: "Waiting for receipt",
    timelineCompleted: "Completed",
    timelineCurrent: "Current stage",
    timelineUpcoming: "Upcoming",
    taskStatusCreated: "Created",
    taskStatusRunning: "Running",
    taskStatusWaitingObservation: "Waiting for results",
    taskStatusSucceeded: "Succeeded",
    taskStatusStoppedBudget: "Budget stopped",
    taskStatusUnknown: "Unknown",
    errorLoadPrefix: "Failed to load demo data: ",
    unavailableOverview: "The system overview is currently unavailable.",
    unavailableProject: "Project data is currently unavailable.",
    unavailableTask: "Task data is currently unavailable.",
    unavailableRun: "Run orchestration data is currently unavailable.",
    unavailableOptimizer: "Optimizer information is currently unavailable.",
    unavailableModel: "Model ranking is currently unavailable.",
    unavailableDelivery: "Delivery information is currently unavailable.",
  },
};

let currentLang = "zh";

const staticTextBindings = {
  brandSubtitle: "brandSubtitle",
  navWorkflow: "navWorkflow",
  navCapabilities: "navCapabilities",
  navWorkspace: "navWorkspace",
  navScenarios: "navScenarios",
  topbarDashboardLink: "topbarDashboardLink",
  heroEyebrow: "heroEyebrow",
  heroTitle: "heroTitle",
  heroText: "heroText",
  heroPrimaryLink: "heroPrimaryLink",
  heroSecondaryLink: "heroSecondaryLink",
  heroCoreLabel: "heroCoreLabel",
  heroCoreText: "heroCoreText",
  overviewEyebrow: "overviewEyebrow",
  overviewTitle: "overviewTitle",
  overviewCard1Title: "overviewCard1Title",
  overviewCard1Text: "overviewCard1Text",
  overviewCard2Title: "overviewCard2Title",
  overviewCard2Text: "overviewCard2Text",
  overviewCard3Title: "overviewCard3Title",
  overviewCard3Text: "overviewCard3Text",
  problemEyebrow: "problemEyebrow",
  problemTitle: "problemTitle",
  problemText: "problemText",
  problem1Title: "problem1Title",
  problem1Text: "problem1Text",
  problem2Title: "problem2Title",
  problem2Text: "problem2Text",
  problem3Title: "problem3Title",
  problem3Text: "problem3Text",
  workflowEyebrow: "workflowEyebrow",
  workflowTitle: "workflowTitle",
  workflowStep1Title: "workflowStep1Title",
  workflowStep1Text: "workflowStep1Text",
  workflowStep2Title: "workflowStep2Title",
  workflowStep2Text: "workflowStep2Text",
  workflowStep3Title: "workflowStep3Title",
  workflowStep3Text: "workflowStep3Text",
  workflowStep4Title: "workflowStep4Title",
  workflowStep4Text: "workflowStep4Text",
  workflowStep5Title: "workflowStep5Title",
  workflowStep5Text: "workflowStep5Text",
  capabilitiesEyebrow: "capabilitiesEyebrow",
  capabilitiesTitle: "capabilitiesTitle",
  capability1Title: "capability1Title",
  capability1Text: "capability1Text",
  capability2Title: "capability2Title",
  capability2Text: "capability2Text",
  capability3Title: "capability3Title",
  capability3Text: "capability3Text",
  capability4Title: "capability4Title",
  capability4Text: "capability4Text",
  architectureEyebrow: "architectureEyebrow",
  architectureTitle: "architectureTitle",
  architecture1Title: "architecture1Title",
  architecture1Text: "architecture1Text",
  architecture2Title: "architecture2Title",
  architecture2Text: "architecture2Text",
  architecture3Title: "architecture3Title",
  architecture3Text: "architecture3Text",
  architecture4Title: "architecture4Title",
  architecture4Text: "architecture4Text",
  workspaceEyebrow: "workspaceEyebrow",
  workspaceTitle: "workspaceTitle",
  workspaceText: "workspaceText",
  panelOverviewEyebrow: "panelOverviewEyebrow",
  panelOverviewTitle: "panelOverviewTitle",
  panelConvergenceEyebrow: "panelConvergenceEyebrow",
  panelConvergenceTitle: "panelConvergenceTitle",
  panelProjectEyebrow: "panelProjectEyebrow",
  panelProjectTitle: "panelProjectTitle",
  panelTaskEyebrow: "panelTaskEyebrow",
  panelTaskTitle: "panelTaskTitle",
  panelRunEyebrow: "panelRunEyebrow",
  panelRunTitle: "panelRunTitle",
  panelSignalsEyebrow: "panelSignalsEyebrow",
  panelSignalsTitle: "panelSignalsTitle",
  workspacePrimaryLink: "workspacePrimaryLink",
  scenariosEyebrow: "scenariosEyebrow",
  scenariosTitle: "scenariosTitle",
  scenario1Title: "scenario1Title",
  scenario1Text: "scenario1Text",
  scenario2Title: "scenario2Title",
  scenario2Text: "scenario2Text",
  scenario3Title: "scenario3Title",
  scenario3Text: "scenario3Text",
  scenario4Title: "scenario4Title",
  scenario4Text: "scenario4Text",
  finalEyebrow: "finalEyebrow",
  finalTitle: "finalTitle",
  finalText: "finalText",
  finalPrimaryLink: "finalPrimaryLink",
  finalSecondaryLink: "finalSecondaryLink",
};

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatTemplate(template, vars = {}) {
  return String(template).replace(/\{(\w+)\}/g, (_, key) => (vars[key] ?? vars[key] === 0 ? String(vars[key]) : ""));
}

function t(key, vars = {}) {
  const dictionary = i18n[currentLang] || i18n.zh;
  const fallback = i18n.zh[key] || key;
  return formatTemplate(dictionary[key] || fallback, vars);
}

function formatNumber(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return currentLang === "zh" ? "—" : "—";
  }
  return Number(value).toFixed(digits);
}

function formatDate(value) {
  if (!value) {
    return currentLang === "zh" ? "—" : "—";
  }
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString(currentLang === "zh" ? "zh-CN" : "en-US");
}

function emptyState(message) {
  return `<div class="demo-empty">${escapeHtml(message)}</div>`;
}

function statusPill(label, variant = "") {
  return `<span class="status-pill ${escapeHtml(variant)}">${escapeHtml(label)}</span>`;
}

function getQueryParam(name) {
  return new URLSearchParams(window.location.search).get(name);
}

function statusVariantForStage(stage) {
  if (stage === "completed" || stage === "ready_for_handoff") {
    return "success";
  }
  if (stage === "draft" || stage === "delivery_pending" || stage === "awaiting_receipt" || stage === "collecting_results") {
    return "warn";
  }
  return "";
}

function translateStage(stage) {
  const map = {
    draft: t("stageDraft"),
    delivery_pending: t("stageDeliveryPending"),
    awaiting_receipt: t("stageAwaitingReceipt"),
    ready_for_handoff: t("stageReadyForHandoff"),
    collecting_results: t("stageCollectingResults"),
    completed: t("stageCompleted"),
  };
  return map[stage] || stage || "—";
}

function translateTaskStatus(status) {
  const map = {
    created: t("taskStatusCreated"),
    running: t("taskStatusRunning"),
    waiting_observation: t("taskStatusWaitingObservation"),
    succeeded: t("taskStatusSucceeded"),
    stopped_budget: t("taskStatusStoppedBudget"),
  };
  return map[status] || status || t("taskStatusUnknown");
}

function resolveRunStageLabel(dashboard = {}) {
  return translateStage(dashboard.stage) || dashboard.label || "—";
}

function getModelZooStrategyLabel(stage) {
  const normalized = String(stage || "unknown").toLowerCase();
  const keyMap = {
    explicit_selection: currentLang === "zh" ? "显式指定" : "Explicit",
    cold_start: currentLang === "zh" ? "冷启动" : "Cold start",
    early_signal: currentLang === "zh" ? "早期信号" : "Early signal",
    growing_history: currentLang === "zh" ? "样本增长" : "Growing history",
    rich_history: currentLang === "zh" ? "样本充足" : "Rich history",
  };
  return keyMap[normalized] || (currentLang === "zh" ? "默认策略" : "Default");
}

function getResponseProfileLabel(profile) {
  const normalized = String(profile || "unknown").toLowerCase();
  const keyMap = {
    smooth: currentLang === "zh" ? "平滑型" : "Smooth",
    mixed: currentLang === "zh" ? "混合型" : "Mixed",
    rough_noisy: currentLang === "zh" ? "粗糙/高噪声" : "Rough / noisy",
    unknown: currentLang === "zh" ? "未知" : "Unknown",
  };
  return keyMap[normalized] || (currentLang === "zh" ? "未知" : "Unknown");
}

function getCalibrationStatusLabel(status) {
  const normalized = String(status || "mixed").toLowerCase();
  const keyMap = {
    well_calibrated: currentLang === "zh" ? "校准良好" : "Well calibrated",
    underconfident: currentLang === "zh" ? "偏保守" : "Underconfident",
    overconfident: currentLang === "zh" ? "偏激进" : "Overconfident",
    mixed: currentLang === "zh" ? "混合" : "Mixed",
  };
  return keyMap[normalized] || (currentLang === "zh" ? "混合" : "Mixed");
}

function getSearchHealthLabel(status) {
  const normalized = String(status || "unknown").toLowerCase();
  const keyMap = {
    healthy: currentLang === "zh" ? "健康" : "Healthy",
    thin_pool: currentLang === "zh" ? "候选池偏薄" : "Thin pool",
    constraint_bottleneck: currentLang === "zh" ? "约束瓶颈" : "Constraint bottleneck",
    selection_limited: currentLang === "zh" ? "选择受限" : "Selection limited",
    failed: currentLang === "zh" ? "失败" : "Failed",
    unknown: currentLang === "zh" ? "未知" : "Unknown",
  };
  return keyMap[normalized] || (currentLang === "zh" ? "未知" : "Unknown");
}

function getSearchRecoveryLabel(action) {
  const normalized = String(action || "continue_current_strategy").toLowerCase();
  const keyMap = {
    continue_current_strategy: currentLang === "zh" ? "继续当前策略" : "Continue current strategy",
    review_search_strategy: currentLang === "zh" ? "检查搜索策略" : "Review search strategy",
    review_model_calibration: currentLang === "zh" ? "检查模型校准" : "Review model calibration",
    increase_candidate_pool: currentLang === "zh" ? "扩大候选池" : "Increase candidate pool",
    inspect_constraints_or_expand_domain:
      currentLang === "zh" ? "检查约束或放宽可行域" : "Inspect constraints or widen feasible region",
    increase_exploration_or_batch_diversity:
      currentLang === "zh" ? "提高探索或批次多样性" : "Increase exploration or batch diversity",
    fallback_to_bootstrap_or_manual_review:
      currentLang === "zh" ? "回退补样或人工复核" : "Fallback to bootstrap or manual review",
  };
  return keyMap[normalized] || (currentLang === "zh" ? "继续当前策略" : "Continue current strategy");
}

function getRoleBalanceLabel(status) {
  const normalized = String(status || "unknown").toLowerCase();
  const keyMap = {
    monolithic: currentLang === "zh" ? "单一偏置" : "Concentrated",
    mixed: currentLang === "zh" ? "混合构成" : "Mixed composition",
    well_balanced: currentLang === "zh" ? "均衡构成" : "Balanced composition",
    unknown: currentLang === "zh" ? "未知" : "Unknown",
  };
  return keyMap[normalized] || (currentLang === "zh" ? "未知" : "Unknown");
}

function getTrendDirectionLabel(direction) {
  const normalized = String(direction || "stable").toLowerCase();
  const keyMap = {
    improving: currentLang === "zh" ? "改善" : "Improving",
    worsening: currentLang === "zh" ? "恶化" : "Worsening",
    stable: currentLang === "zh" ? "稳定" : "Stable",
  };
  return keyMap[normalized] || (currentLang === "zh" ? "稳定" : "Stable");
}

function getSearchModeLabel(mode) {
  const normalized = String(mode || "balanced").toLowerCase();
  const keyMap = {
    balanced: currentLang === "zh" ? "平衡" : "Balanced",
    exploit_heavy: currentLang === "zh" ? "偏利用" : "Exploit-heavy",
    explore_heavy: currentLang === "zh" ? "偏探索" : "Explore-heavy",
  };
  return keyMap[normalized] || (currentLang === "zh" ? "平衡" : "Balanced");
}

function getBatchQualityLabel(quality) {
  const normalized = String(quality || "acceptable").toLowerCase();
  const keyMap = {
    strong: currentLang === "zh" ? "强" : "Strong",
    acceptable: currentLang === "zh" ? "可接受" : "Acceptable",
    fragile: currentLang === "zh" ? "脆弱" : "Fragile",
  };
  return keyMap[normalized] || (currentLang === "zh" ? "可接受" : "Acceptable");
}

function formatRoleCounts(roleCounts) {
  if (!roleCounts || typeof roleCounts !== "object") {
    return "";
  }
  return Object.entries(roleCounts)
    .filter(([, count]) => Number(count) > 0)
    .sort((left, right) => Number(right[1]) - Number(left[1]))
    .map(([role, count]) => `${role}×${String(count)}`)
    .join(currentLang === "zh" ? "、" : ", ");
}

function formatRoleGap(roleGap) {
  if (!roleGap || typeof roleGap !== "object") {
    return "";
  }
  return Object.entries(roleGap)
    .filter(([, count]) => Number(count) > 0)
    .sort((left, right) => Number(right[1]) - Number(left[1]))
    .map(([role, count]) => `${role}×${String(count)}`)
    .join(currentLang === "zh" ? "、" : ", ");
}

function buildObjectiveShellMarkup(taskConfig, taskSummary, objectiveSummary) {
  const explicitObjectives = Array.isArray(taskConfig?.objectives) && taskConfig.objectives.length
    ? taskConfig.objectives.map((item) => ({
        name: item.name || "objective",
        target_y: Number(item.target_y),
        tolerance: Number(item.tolerance),
        weight: Number(item.weight ?? 1),
      }))
    : [];
  const fallbackObjectives = explicitObjectives.length
    ? explicitObjectives
    : [
        {
          name: "primary_target",
          target_y: Number(taskSummary?.target_y ?? 0),
          tolerance: Number(taskSummary?.tolerance ?? 0),
          weight: 1,
        },
      ];
  const normalized = objectiveSummary && Array.isArray(objectiveSummary.objectives) && objectiveSummary.objectives.length
    ? objectiveSummary
    : {
        mode: fallbackObjectives.length > 1 ? "multi_objective_shell" : "single_target",
        objective_count: fallbackObjectives.length,
        objectives: fallbackObjectives,
      };
  const modeLabel =
    normalized.mode === "multi_objective_shell"
      ? currentLang === "zh"
        ? "多目标配置"
        : "Multi-target setup"
      : currentLang === "zh"
        ? "单目标配置"
        : "Single-target setup";
  const objectiveRows = normalized.objectives
    .slice(0, 4)
    .map(
      (item) =>
        `<p>${escapeHtml(
          `${item.name || "objective"} · ${currentLang === "zh" ? "目标" : "target"} ${formatNumber(
            item.target_y
          )} · ${currentLang === "zh" ? "容差" : "tolerance"} ${formatNumber(item.tolerance)} · ${currentLang === "zh" ? "权重" : "weight"} ${formatNumber(
            item.weight ?? 1,
            2
          )}`
        )}</p>`
    )
    .join("");
  return `
    <div class="spotlight-item">
      <span class="micro-label">${escapeHtml(currentLang === "zh" ? "目标配置" : "Objective setup")}</span>
      <div class="status-row">
        ${statusPill(modeLabel)}
        ${statusPill(currentLang === "zh" ? `目标数 ${normalized.objective_count ?? normalized.objectives.length ?? 1}` : `Objectives ${normalized.objective_count ?? normalized.objectives.length ?? 1}`)}
      </div>
      ${objectiveRows}
    </div>
  `;
}

function getModelFamilyLabel(family) {
  const normalized = String(family || "unknown").toLowerCase();
  const keyMap = {
    baseline: currentLang === "zh" ? "基线" : "Baseline",
    linear: currentLang === "zh" ? "线性" : "Linear",
    polynomial: currentLang === "zh" ? "多项式" : "Polynomial",
    local: currentLang === "zh" ? "局部" : "Local",
    kernel: currentLang === "zh" ? "核方法" : "Kernel",
    tree_ensemble: currentLang === "zh" ? "树集成" : "Tree ensemble",
    boosting: currentLang === "zh" ? "提升树模型" : "Boosting",
  };
  return keyMap[normalized] || (currentLang === "zh" ? "其他" : "Other");
}

function getModelCatalog() {
  return Array.isArray(demoState.modelCatalog) ? demoState.modelCatalog : [];
}

function getIndustrialBoostingAvailabilityNote() {
  const catalog = getModelCatalog();
  const industrial = ["xgb_regressor", "lightgbm_regressor", "catboost_regressor"]
    .map((name) => catalog.find((item) => item.name === name))
    .filter(Boolean);
  if (!industrial.length) {
    return "";
  }
  const available = industrial.filter((item) => item.available).map((item) => item.name);
  const limited = industrial.filter((item) => !item.available).map((item) => item.name);
  if (!available.length) {
    return "";
  }
  const availableLabel =
    currentLang === "zh"
      ? `${available.join(" / ")} 已可用`
      : `${available.join(" / ")} are available`;
  if (!limited.length) {
    return `${availableLabel}。`;
  }
  const limitedLabel =
    currentLang === "zh"
      ? `${limited.join(" / ")} 仍需额外运行时支持`
      : `${limited.join(" / ")} still need extra runtime support`;
  return `${availableLabel}；${limitedLabel}。`;
}

function formatFamilyCounts(familyCounts) {
  if (!familyCounts || typeof familyCounts !== "object") {
    return "—";
  }
  const entries = Object.entries(familyCounts)
    .filter(([, count]) => Number(count) > 0)
    .sort((left, right) => Number(right[1]) - Number(left[1]))
    .slice(0, 3);
  if (!entries.length) {
    return "—";
  }
  return entries.map(([family, count]) => `${getModelFamilyLabel(family)}×${String(count)}`).join(currentLang === "zh" ? "、" : ", ");
}

function updateLanguageButtons() {
  nodes.langZhBtn.classList.toggle("active", currentLang === "zh");
  nodes.langEnBtn.classList.toggle("active", currentLang === "en");
  nodes.langZhBtn.textContent = t("langZh");
  nodes.langEnBtn.textContent = t("langEn");
}

function applyStaticTranslations() {
  document.documentElement.lang = currentLang === "zh" ? "zh-CN" : "en";
  document.title = t("pageTitle");
  Object.entries(staticTextBindings).forEach(([elementId, key]) => {
    const element = document.getElementById(elementId);
    if (element) {
      element.textContent = t(key);
    }
  });
  updateLanguageButtons();
}

function syncActiveNav() {
  const marker = window.scrollY + window.innerHeight * 0.28;
  let activeId = navSectionIds[0];
  navSectionIds.forEach((sectionId) => {
    const section = document.getElementById(sectionId);
    if (section && section.offsetTop <= marker) {
      activeId = sectionId;
    }
  });
  navLinks.forEach((link) => {
    const href = link.getAttribute("href") || "";
    const targetId = href.startsWith("#") ? href.slice(1) : "";
    const isActive = targetId === activeId;
    link.classList.toggle("active", isActive);
    if (isActive) {
      link.setAttribute("aria-current", "page");
    } else {
      link.removeAttribute("aria-current");
    }
  });
}

async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return await response.json();
}

function renderHeroStats() {
  const dashboard = demoState.runBundle?.dashboard || {};
  const packageExport = demoState.runBundle?.package_export || {};
  const metrics = [
    [t("statBestGap"), demoState.taskSummary ? formatNumber(demoState.taskSummary.best_error) : "—"],
    [t("statRunStage"), demoState.runBundle ? resolveRunStageLabel(dashboard) : demoState.tasks.length ? t("stateTaskReady") : t("stateWaitingTask")],
    [
      t("statDeliveryState"),
      packageExport.receipt_received ? t("stateReceiptSynced") : packageExport.delivered ? t("stateDelivered") : t("statePendingDelivery"),
    ],
  ];
  nodes.heroStats.innerHTML = metrics
    .map(
      ([label, value]) => `
        <div class="hero-stat fade-in">
          <span>${escapeHtml(label)}</span>
          <strong>${escapeHtml(String(value))}</strong>
        </div>
      `
    )
    .join("");

  nodes.heroTargetValue.textContent = demoState.taskSummary
    ? t("heroTargetLabel", { value: formatNumber(demoState.taskSummary.target_y) })
    : demoState.delivery?.kind === "filesystem_drop"
    ? t("heroFallbackRunDelivery")
    : t("heroFallbackAdaptiveLoop");
}

function renderOverviewMetrics() {
  const metrics = [
    [t("metricProjects"), demoState.projects.length],
    [t("metricTasks"), demoState.tasks.length],
    [t("statBestGap"), demoState.taskSummary ? formatNumber(demoState.taskSummary.best_error) : "—"],
    [t("metricOpenProposals"), demoState.taskSummary ? demoState.taskSummary.open_proposals ?? "—" : "—"],
  ];
  nodes.overviewMetrics.innerHTML = metrics
    .map(
      ([label, value]) => `
        <div class="overview-metric fade-in">
          <span class="micro-label">${escapeHtml(label)}</span>
          <strong>${escapeHtml(String(value))}</strong>
        </div>
      `
    )
    .join("");
}

function renderWorkspaceEvidence() {
  const dashboard = demoState.runBundle?.dashboard || {};
  const packageExport = demoState.runBundle?.package_export || {};
  const evidence = [
    [t("evidenceTask"), demoState.taskSummary?.task_name || demoState.featuredTask?.task_name || "—"],
    [
      t("evidenceBackend"),
      demoState.optimizerCapabilities?.contract?.resolved_backend ||
        demoState.optimizerCapabilities?.backend_capabilities?.backend ||
        "builtin",
    ],
    [t("evidenceRunStage"), resolveRunStageLabel(dashboard)],
    [
      t("evidenceDelivery"),
      packageExport.receipt_received
        ? t("stateReceiptSynced")
        : packageExport.delivered
          ? t("stateDelivered")
          : t("statePendingDelivery"),
    ],
  ];

  nodes.workspaceEvidence.innerHTML = evidence
    .map(
      ([label, value]) => `
        <div class="workspace-evidence-item fade-in">
          <span class="micro-label">${escapeHtml(label)}</span>
          <strong>${escapeHtml(String(value))}</strong>
        </div>
      `
    )
    .join("");
}

function renderProjectSpotlight() {
  if (!nodes.projectSpotlight) {
    return;
  }
  const projectSummary = demoState.projectSummary;
  if (!projectSummary) {
    nodes.projectSpotlight.innerHTML = emptyState(t("emptyProjectSummary"));
    return;
  }

  nodes.projectSpotlight.innerHTML = `
    <div class="spotlight-item">
      <span class="micro-label">${escapeHtml(t("labelProject"))}</span>
      <strong>${escapeHtml(projectSummary.project_name || projectSummary.project_id)}</strong>
      <p>${escapeHtml(
        t("textProjectSummary", {
          taskCount: projectSummary.task_count ?? 0,
          experimentCount: projectSummary.total_completed_experiments ?? 0,
          cost: formatNumber(projectSummary.total_experiment_cost),
        })
      )}</p>
    </div>
    <div class="spotlight-item">
      <div class="status-row">
        ${statusPill(t("pillActiveCount", { count: projectSummary.active_task_count ?? 0 }), "warn")}
        ${statusPill(t("pillSucceededCount", { count: projectSummary.succeeded_task_count ?? 0 }), "success")}
      </div>
    </div>
    <div class="spotlight-item">
      <span class="micro-label">${escapeHtml(t("labelBestTask"))}</span>
      <strong>${escapeHtml(projectSummary.best_task_name || projectSummary.best_task_id || "—")}</strong>
      <p>${escapeHtml(t("textProjectBestGap", { gap: formatNumber(projectSummary.best_error) }))}</p>
    </div>
  `;
}

function renderTaskSpotlight() {
  const taskSummary = demoState.taskSummary;
  if (!taskSummary) {
    nodes.taskSpotlight.innerHTML = emptyState(t("emptyTaskSummary"));
    return;
  }

  const dashboard = demoState.runBundle?.dashboard || {};
  const packageExport = demoState.runBundle?.package_export || {};
  const objectiveSummary = demoState.runBundle?.objective_summary || demoState.taskConfig?.objective_summary || null;
  nodes.taskSpotlight.innerHTML = `
    <div class="spotlight-item">
      <span class="micro-label">${escapeHtml(t("labelTask"))}</span>
      <strong>${escapeHtml(taskSummary.task_name || taskSummary.task_id)}</strong>
      <p>${escapeHtml(
        t("textTaskSummary", {
          target: formatNumber(taskSummary.target_y),
          tolerance: formatNumber(taskSummary.tolerance),
          gap: formatNumber(taskSummary.best_error),
        })
      )}</p>
    </div>
    ${buildObjectiveShellMarkup(demoState.taskConfig, taskSummary, objectiveSummary)}
    <div class="spotlight-item">
      <div class="status-row">
        ${statusPill(translateTaskStatus(taskSummary.status), dashboard.stage === "completed" ? "success" : "warn")}
        ${statusPill(t("pillExperiments", { count: taskSummary.completed_experiments ?? 0 }))}
        ${statusPill(t("pillOpenProposals", { count: taskSummary.open_proposals ?? 0 }))}
      </div>
    </div>
    <div class="spotlight-item">
      <span class="micro-label">${escapeHtml(t("labelRunStage"))}</span>
      <strong>${escapeHtml(resolveRunStageLabel(dashboard))}</strong>
      <p>${escapeHtml(
        t("textTaskRunSummary", {
          progress: formatNumber(dashboard.progress_percent, 1),
          cost: formatNumber(taskSummary.total_experiment_cost),
          deliveryText: packageExport.delivered ? t("deliveryDoneText") : t("deliveryPendingText"),
        })
      )}</p>
    </div>
  `;
}

function renderConvergencePanel() {
  const taskSummary = demoState.taskSummary;
  const experiments = demoState.experiments || [];
  if (!taskSummary || !experiments.length) {
    nodes.convergenceBadge.textContent = t("convergenceWaiting");
    nodes.convergencePanel.innerHTML = emptyState(t("emptyConvergence"));
    return;
  }

  const target = Number(taskSummary.target_y);
  const series = experiments
    .slice()
    .sort((left, right) => {
      const leftTime = new Date(left.observed_at || 0).getTime();
      const rightTime = new Date(right.observed_at || 0).getTime();
      return leftTime - rightTime;
    })
    .slice(-18)
    .map((item, index) => ({
      index: index + 1,
      y: Number(item.y_real),
      error: Math.abs(Number(item.y_real) - target),
    }));

  const bestPoint = series.reduce((best, item) => (item.error < best.error ? item : best), series[0]);
  const minY = Math.min(target, ...series.map((item) => item.y));
  const maxY = Math.max(target, ...series.map((item) => item.y));
  const padding = Math.max((maxY - minY) * 0.16, 1);
  const chartMin = minY - padding;
  const chartMax = maxY + padding;
  const width = 820;
  const height = 280;
  const padX = 54;
  const padY = 28;
  const innerWidth = width - padX * 2;
  const innerHeight = height - padY * 2;
  const stepX = series.length > 1 ? innerWidth / (series.length - 1) : 0;
  const yToSvg = (value) => padY + ((chartMax - value) / Math.max(chartMax - chartMin, 1e-6)) * innerHeight;
  const xToSvg = (index) => padX + stepX * index;
  const path = series
    .map((point, index) => `${index === 0 ? "M" : "L"} ${xToSvg(index).toFixed(2)} ${yToSvg(point.y).toFixed(2)}`)
    .join(" ");
  let runningBest = Number.POSITIVE_INFINITY;
  const bestSeries = series.map((point) => {
    runningBest = Math.min(runningBest, point.error);
    return target + (point.y >= target ? runningBest : -runningBest);
  });
  const bestPath = bestSeries
    .map((value, index) => `${index === 0 ? "M" : "L"} ${xToSvg(index).toFixed(2)} ${yToSvg(value).toFixed(2)}`)
    .join(" ");
  const targetY = yToSvg(target);
  const gridLines = [0, 0.25, 0.5, 0.75, 1]
    .map((ratio) => {
      const y = padY + innerHeight * ratio;
      return `<line class="chart-grid-line" x1="${padX}" y1="${y}" x2="${width - padX}" y2="${y}" />`;
    })
    .join("");

  nodes.convergenceBadge.textContent = t("convergenceObsCount", { count: series.length });
  nodes.convergencePanel.innerHTML = `
    <div class="chart-frame">
      <svg class="chart-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHtml(t("convergenceAria"))}">
        ${gridLines}
        <line class="chart-target-line" x1="${padX}" y1="${targetY}" x2="${width - padX}" y2="${targetY}" />
        <path class="chart-best-line" d="${bestPath}" />
        <path class="chart-series-line" d="${path}" />
        ${series
          .map((point, index) => {
            const cls = point.index === bestPoint.index ? "chart-point best" : "chart-point";
            return `<circle class="${cls}" cx="${xToSvg(index)}" cy="${yToSvg(point.y)}" r="${point.index === bestPoint.index ? 5.4 : 4.4}" />`;
          })
          .join("")}
      </svg>
    </div>
    <div class="chart-caption">
      <span class="legend-chip"><span class="legend-dot"></span>${escapeHtml(t("legendActual"))}</span>
      <span class="legend-chip"><span class="legend-dot target"></span>${escapeHtml(t("legendTarget", { value: formatNumber(target) }))}</span>
      <span class="legend-chip"><span class="legend-dot best"></span>${escapeHtml(t("legendBestGap", { value: formatNumber(bestPoint.error) }))}</span>
    </div>
    <div class="chart-summary-grid">
      <div class="chart-summary-item">
        <span class="micro-label">${escapeHtml(t("labelTargetMetric"))}</span>
        <strong>${escapeHtml(formatNumber(target))}</strong>
      </div>
      <div class="chart-summary-item">
        <span class="micro-label">${escapeHtml(t("labelBestObservedGap"))}</span>
        <strong>${escapeHtml(formatNumber(bestPoint.error))}</strong>
      </div>
      <div class="chart-summary-item">
        <span class="micro-label">${escapeHtml(t("labelObservationCount"))}</span>
        <strong>${escapeHtml(String(series.length))}</strong>
      </div>
    </div>
    <div class="spotlight-item">
      <span class="micro-label">${escapeHtml(t("labelLatestObservation"))}</span>
      <strong>${escapeHtml(formatNumber(series[series.length - 1].y))}</strong>
      <p>${escapeHtml(t("textConvergenceSummary", { count: series.length, gap: formatNumber(bestPoint.error) }))}</p>
    </div>
  `;
}

function renderRunSpotlight() {
  const runBundle = demoState.runBundle;
  if (!runBundle) {
    nodes.runSpotlight.innerHTML = emptyState(t("emptyRun"));
    return;
  }

  const dashboard = runBundle.dashboard || {};
  const packageExport = runBundle.package_export || {};
  const handoff = runBundle.handoff || {};
  const qualityReport = runBundle.quality_report || {};
  const nextActions = Array.isArray(runBundle.next_actions) ? runBundle.next_actions.slice(0, 3) : [];
  const playbookTrace = Array.isArray(runBundle.playbook_trace) ? runBundle.playbook_trace.slice().reverse().slice(0, 2) : [];
  const taskRecovery = runBundle.task_diagnostics_summary?.recommended_recovery || null;
  const stages = [
    ["draft", t("stageDraft")],
    ["delivery_pending", t("stageDeliveryPending")],
    ["awaiting_receipt", t("stageAwaitingReceipt")],
    ["ready_for_handoff", t("stageReadyForHandoff")],
    ["collecting_results", t("stageCollectingResults")],
    ["completed", t("stageCompleted")],
  ];
  const currentIndex = Math.max(
    0,
    stages.findIndex((item) => item[0] === dashboard.stage)
  );

  nodes.runSpotlight.innerHTML = `
    <div class="spotlight-item">
      <span class="micro-label">${escapeHtml(t("labelCurrentRun"))}</span>
      <strong>${escapeHtml(runBundle.run?.run_id || "—")}</strong>
      <div class="status-row">
        ${statusPill(resolveRunStageLabel(dashboard), statusVariantForStage(dashboard.stage))}
        ${statusPill(t("pillQuality", { value: qualityReport.overall_status || "unknown" }), qualityReport.overall_status === "ok" ? "success" : qualityReport.overall_status === "fail" ? "fail" : "warn")}
        ${statusPill(packageExport.delivered ? t("pillDelivered") : t("pillNotDelivered"), packageExport.delivered ? "success" : "warn")}
        ${statusPill(handoff.handed_off ? t("pillHandedOff") : t("pillNotHandedOff"), handoff.handed_off ? "success" : "warn")}
      </div>
    </div>
    <div class="timeline-list">
      ${stages
        .map(([stage, label], index) => {
          const cls = index < currentIndex ? "timeline-step done" : index === currentIndex ? "timeline-step active" : "timeline-step";
          const summary = index < currentIndex ? t("timelineCompleted") : index === currentIndex ? t("timelineCurrent") : t("timelineUpcoming");
          return `<div class="${cls}"><h4>${escapeHtml(label)}</h4><p>${escapeHtml(summary)}</p></div>`;
        })
        .join("")}
    </div>
    <div class="playbook-list">
      ${
        playbookTrace.length
          ? playbookTrace
              .map(
                (item) => `
                  <div class="playbook-item">
                    <h4>${escapeHtml(`${t("playbookLabel")} ${item.playbook_id || ""}`.trim())}</h4>
                    <p>${escapeHtml(t("playbookStopReason", { count: item.step_count ?? 0, reason: item.stop_reason || "—" }))}</p>
                    ${
                      item.steps?.[item.steps.length - 1]?.output_summary?.task_recovery_reason
                        ? `<p>${escapeHtml(item.steps[item.steps.length - 1].output_summary.task_recovery_reason)}</p>`
                        : ""
                    }
                  </div>
                `
              )
              .join("")
          : `<div class="demo-empty">${escapeHtml(t("emptyPlaybook"))}</div>`
      }
    </div>
    ${
      taskRecovery?.action_id
        ? `<div class="spotlight-item">
            <span class="micro-label">${escapeHtml(currentLang === "zh" ? "当前任务建议" : "Current task recommendation")}</span>
            <strong>${escapeHtml(getSearchRecoveryLabel(taskRecovery.action_id))}</strong>
            <p>${escapeHtml(taskRecovery.reason || "—")}</p>
          </div>`
        : ""
    }
    <div class="spotlight-item">
      <span class="micro-label">${escapeHtml(t("labelNextActions"))}</span>
      ${
        nextActions.length
          ? `<ul class="spotlight-list">${nextActions
              .map((item) => `<li>${escapeHtml(t("nextActionLine", { title: item.title || item.action_id || "next action", reason: item.reason || "—" }))}</li>`)
              .join("")}</ul>`
          : `<p>${escapeHtml(t("emptyNextActions"))}</p>`
      }
    </div>
  `;
}

function renderSystemSignals() {
  if (!nodes.systemSignals) {
    return;
  }

  const optimizerCapabilities = demoState.optimizerCapabilities;
  const modelZooStrategy = demoState.modelZooStrategy;
  const runBundle = demoState.runBundle;
  const diagnosticsSummary = demoState.report?.diagnostics_summary || null;
  const latestIteration = (demoState.report?.iterations || []).slice().sort((a, b) => b.iteration_index - a.iteration_index)[0];
  const metrics = latestIteration?.top_models || demoState.taskSummary?.latest_metrics || [];
  const leadModel = metrics[0] || null;
  const delivery = demoState.delivery;
  const contract = optimizerCapabilities?.contract || {};
  const backend = optimizerCapabilities?.backend_capabilities || {};
  const runSummary = runBundle?.optimizer_summary || {};
  const packageExport = runBundle?.package_export || {};
  const receipt = packageExport.delivery_receipt || {};

  const optimizerHtml = optimizerCapabilities
    ? `
      <div class="signal-column">
        <span class="micro-label">${escapeHtml(t("signalOptimizerTitle"))}</span>
        <strong>${escapeHtml(contract.resolved_backend || contract.backend || runSummary.backend || "builtin")}</strong>
        <p>${escapeHtml(
          t("textOptimizerSummary", {
            backend: contract.requested_backend || "builtin",
            strategy: contract.optimizer_strategy || runSummary.optimizer_strategy || "ranked_pool",
          })
        )}</p>
        <div class="status-row">
          ${statusPill(backend.supports_batch ? t("pillBatch") : t("pillSingle"), backend.supports_batch ? "success" : "")}
          ${statusPill(backend.supports_constraints ? t("pillConstraints") : t("pillNoConstraints"), backend.supports_constraints ? "success" : "warn")}
        </div>
        ${
          runSummary.optimizer_diagnostics?.selection_summary
            ? `<p>${escapeHtml(
                `${currentLang === "zh" ? "平均命中概率" : "Mean hit prob."} ${formatNumber(
                  runSummary.optimizer_diagnostics.selection_summary.selected_mean_target_hit_probability,
                  3
                )} · ${currentLang === "zh" ? "期望偏差" : "Expected gap"} ${formatNumber(
                  runSummary.optimizer_diagnostics.selection_summary.selected_mean_expected_target_gap,
                  3
                )}`
              )}</p>`
            : ""
        }
        ${
          runSummary.search_diagnostics
            ? `<p>${escapeHtml(
                `${currentLang === "zh" ? "搜索健康度" : "Search health"} ${getSearchHealthLabel(
                  runSummary.search_diagnostics.health_status
                )} · ${currentLang === "zh" ? "建议" : "Recovery"} ${getSearchRecoveryLabel(
                  runSummary.search_diagnostics.recommended_action
                )}`
              )}</p>`
            : ""
        }
        ${
          runSummary.search_diagnostics
            ? `<p>${escapeHtml(
                `${currentLang === "zh" ? "搜索模式" : "Search mode"} ${getSearchModeLabel(
                  runSummary.search_diagnostics.search_mode
                )} · ${currentLang === "zh" ? "批次质量" : "Batch quality"} ${getBatchQualityLabel(
                  runSummary.search_diagnostics.batch_quality
                )}`
              )}</p>`
            : ""
        }
        ${
          runSummary.search_diagnostics
            ? `<p>${escapeHtml(
                `${currentLang === "zh" ? "候选构成" : "Batch composition"} ${getRoleBalanceLabel(
                  runSummary.search_diagnostics.role_balance_status
                )}${runSummary.search_diagnostics.selected_role_counts ? ` · ${formatRoleCounts(
                  runSummary.search_diagnostics.selected_role_counts
                )}` : ""}`
              )}</p>`
            : ""
        }
      </div>
    `
    : `
      <div class="signal-column">
        <span class="micro-label">${escapeHtml(t("signalOptimizerTitle"))}</span>
        <strong>—</strong>
        <p>${escapeHtml(t("emptyOptimizer"))}</p>
      </div>
    `;

  const modelHtml = leadModel
    ? `
      <div class="signal-column">
        <span class="micro-label">${escapeHtml(t("signalModelTitle"))}</span>
        <strong>${escapeHtml(leadModel.model_name || "model")}</strong>
        <p>MAE ${escapeHtml(formatNumber(leadModel.mae, 3))} · RMSE ${escapeHtml(formatNumber(leadModel.rmse, 3))}</p>
        <p>${escapeHtml(
          `${currentLang === "zh" ? "可靠度" : "Reliability"} ${formatNumber(
            leadModel.reliability_score,
            3
          )} · ${currentLang === "zh" ? "校准状态" : "Calibration"} ${getCalibrationStatusLabel(
            leadModel.calibration_status
          )}`
        )}</p>
        <div class="status-row">
          ${statusPill(t("modelWeight", { value: formatNumber(leadModel.weight, 3) }), "success")}
        </div>
      </div>
    `
    : `
      <div class="signal-column">
        <span class="micro-label">${escapeHtml(t("signalModelTitle"))}</span>
        <strong>—</strong>
        <p>${escapeHtml(t("emptyModel"))}</p>
      </div>
    `;

  const strategyHtml = modelZooStrategy
    ? `
      <div class="signal-column">
        <span class="micro-label">${escapeHtml(t("signalStrategyTitle"))}</span>
        <strong>${escapeHtml(getModelZooStrategyLabel(modelZooStrategy.strategy?.stage))}</strong>
        <p>${escapeHtml(
          t("textModelStrategySummary", {
            stage: getModelZooStrategyLabel(modelZooStrategy.strategy?.stage),
            profile: getResponseProfileLabel(modelZooStrategy.response_profile),
          })
        )}</p>
        <div class="status-row">
          ${statusPill(getResponseProfileLabel(modelZooStrategy.response_profile), "warn")}
          ${statusPill(`d=${String(modelZooStrategy.dimension || "—")}`)}
        </div>
        <p>${escapeHtml(`${t("labelFamilyCoverage")} · ${formatFamilyCounts(modelZooStrategy.strategy?.diagnostics?.family_counts)}`)}</p>
        ${
          getIndustrialBoostingAvailabilityNote()
            ? `<p>${escapeHtml(getIndustrialBoostingAvailabilityNote())}</p>`
            : ""
        }
        ${
          diagnosticsSummary
            ? `<p>${escapeHtml(
                `${currentLang === "zh" ? "平均可靠度" : "Mean reliability"} ${formatNumber(
                  diagnosticsSummary.average_reliability_score,
                  3
                )} · ${currentLang === "zh" ? "最近搜索" : "Latest health"} ${getSearchHealthLabel(
                  diagnosticsSummary.latest_search_health?.health_status
                )} · ${currentLang === "zh" ? "趋势" : "Trend"} ${getTrendDirectionLabel(
                  diagnosticsSummary.search_health_trend?.direction
                )}`
              )}</p>`
            : ""
        }
        ${
          diagnosticsSummary?.latest_batch_profile
            ? `<p>${escapeHtml(
                `${currentLang === "zh" ? "候选构成" : "Batch composition"} ${getRoleBalanceLabel(
                  diagnosticsSummary.latest_batch_profile.role_balance_status
                )}${diagnosticsSummary.latest_batch_profile.missing_roles?.length ? ` · ${
                  currentLang === "zh" ? "缺口" : "Gap"
                } ${formatRoleGap(diagnosticsSummary.latest_batch_profile.role_balance_gap)}` : ""}`
              )}</p>`
            : ""
        }
        ${
          diagnosticsSummary?.batch_quality_trend?.latest_quality
            ? `<p>${escapeHtml(
                `${currentLang === "zh" ? "批次质量" : "Batch quality"} ${getBatchQualityLabel(
                  diagnosticsSummary.batch_quality_trend.latest_quality
                )} · ${currentLang === "zh" ? "趋势" : "Trend"} ${getTrendDirectionLabel(
                  diagnosticsSummary.batch_quality_trend.direction
                )}`
              )}</p>`
            : ""
        }
        ${
          diagnosticsSummary?.recommended_recovery?.action_id
            ? `<p>${escapeHtml(
                `${currentLang === "zh" ? "当前建议" : "Current recommendation"} ${getSearchRecoveryLabel(
                  diagnosticsSummary.recommended_recovery.action_id
                )}`
              )}</p>`
            : ""
        }
        ${
          diagnosticsSummary?.recommended_recovery?.context
            ? `<p>${escapeHtml(
                `${currentLang === "zh" ? "依据" : "Basis"} ${
                  [
                    diagnosticsSummary.recommended_recovery.context.latest_search_health
                      ? `${currentLang === "zh" ? "搜索健康" : "Search health"} ${getSearchHealthLabel(
                          diagnosticsSummary.recommended_recovery.context.latest_search_health
                        )}`
                      : null,
                    diagnosticsSummary.recommended_recovery.context.latest_batch_quality
                      ? `${currentLang === "zh" ? "批次质量" : "Batch quality"} ${getBatchQualityLabel(
                          diagnosticsSummary.recommended_recovery.context.latest_batch_quality
                        )}`
                      : null,
                    diagnosticsSummary.recommended_recovery.context.latest_missing_roles?.length
                      ? `${currentLang === "zh" ? "构成缺口" : "Composition gap"} ${formatRoleGap(
                          diagnosticsSummary.recommended_recovery.context.latest_missing_roles.reduce((acc, role) => {
                            acc[role] = 1;
                            return acc;
                          }, {})
                        )}`
                      : null,
                  ]
                    .filter(Boolean)
                    .join(" · ") || "—"
                }`
              )}</p>`
            : ""
        }
        ${
          diagnosticsSummary?.calibration_trend
            ? `<p>${escapeHtml(
                `${currentLang === "zh" ? "校准趋势" : "Calibration trend"} ${getTrendDirectionLabel(
                  diagnosticsSummary.calibration_trend.direction
                )}`
              )}</p>`
            : ""
        }
      </div>
    `
    : `
      <div class="signal-column">
        <span class="micro-label">${escapeHtml(t("signalStrategyTitle"))}</span>
        <strong>—</strong>
        <p>${escapeHtml(t("emptyModelStrategy"))}</p>
      </div>
    `;

  const deliveryHtml = delivery
    ? `
      <div class="signal-column">
        <span class="micro-label">${escapeHtml(t("signalDeliveryTitle"))}</span>
        <strong>${escapeHtml(receipt.received_by || packageExport.delivery_target || delivery.kind || "filesystem_drop")}</strong>
        <p>${escapeHtml(
          t("textReceiptSummary", {
            deliveredAt: formatDate(packageExport.delivered_at),
            receiptAt: formatDate(packageExport.receipt_synced_at),
          })
        )}</p>
        <div class="status-row">
          ${statusPill(packageExport.delivered ? t("pillDelivered") : t("pillNotDelivered"), packageExport.delivered ? "success" : "warn")}
          ${statusPill(packageExport.receipt_received ? t("pillReceiptSynced") : t("pillAwaitingReceipt"), packageExport.receipt_received ? "success" : "warn")}
        </div>
      </div>
    `
    : `
      <div class="signal-column">
        <span class="micro-label">${escapeHtml(t("signalDeliveryTitle"))}</span>
        <strong>—</strong>
        <p>${escapeHtml(t("emptyDelivery"))}</p>
      </div>
    `;

  nodes.systemSignals.innerHTML = `${optimizerHtml}${strategyHtml}${modelHtml}${deliveryHtml}`;
}

function renderErrorState(message) {
  nodes.overviewBadge.textContent = t("stateOffline");
  nodes.convergenceBadge.textContent = t("stateOffline");
  nodes.heroStats.innerHTML = emptyState(`${t("errorLoadPrefix")}${message}`);
  nodes.overviewMetrics.innerHTML = emptyState(t("unavailableOverview"));
  nodes.workspaceEvidence.innerHTML = "";
  nodes.convergencePanel.innerHTML = emptyState(t("emptyConvergence"));
  if (nodes.projectSpotlight) {
    nodes.projectSpotlight.innerHTML = emptyState(t("unavailableProject"));
  }
  nodes.taskSpotlight.innerHTML = emptyState(t("unavailableTask"));
  nodes.runSpotlight.innerHTML = emptyState(t("unavailableRun"));
  if (nodes.systemSignals) {
    nodes.systemSignals.innerHTML = emptyState(t("unavailableOptimizer"));
  }
}

function setupMotionObserver() {
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
        }
      });
    },
    { threshold: 0.18 }
  );

  document
    .querySelectorAll(".hero-stat, .overview-metric, .workspace-evidence-item, .workflow-step, .workspace-panel, .intro-grid article, .problem-card, .scenario-grid article, .capability-list article, .architecture-node")
    .forEach((node) => {
      node.classList.add("fade-in");
      observer.observe(node);
    });
}

function renderAll() {
  applyStaticTranslations();
  if (demoState.error) {
    renderErrorState(demoState.error);
    syncActiveNav();
    setupMotionObserver();
    return;
  }

  renderHeroStats();
  renderOverviewMetrics();
  renderWorkspaceEvidence();
  renderConvergencePanel();
  renderProjectSpotlight();
  renderTaskSpotlight();
  renderRunSpotlight();
  renderSystemSignals();
  nodes.overviewBadge.textContent = demoState.featuredTask?.task_id
    ? t("liveBadge", { taskId: demoState.featuredTask.task_id })
    : t("noTaskYet");
  syncActiveNav();
  setupMotionObserver();
}

function setLanguage(lang) {
  currentLang = lang === "en" ? "en" : "zh";
  window.localStorage.setItem("autolab_demo_lang", currentLang);
  renderAll();
}

async function loadDemo() {
  try {
    const requestedLang = getQueryParam("lang");
    const savedLang = window.localStorage.getItem("autolab_demo_lang");
    currentLang = requestedLang === "en" || requestedLang === "zh" ? requestedLang : savedLang === "en" ? "en" : "zh";

    const [projectsPayload, tasksPayload, templatesPayload, storagePayload, deliveryPayload, modelCatalogPayload] = await Promise.all([
      fetchJson("/projects"),
      fetchJson("/tasks"),
      fetchJson("/task-templates"),
      fetchJson("/system/storage"),
      fetchJson("/system/delivery"),
      fetchJson("/system/models").catch(() => ({ models: [] })),
    ]);

    const projects = projectsPayload.projects || [];
    const requestedProjectId = getQueryParam("project_id");
    const requestedTaskId = getQueryParam("task_id");
    const tasks = (tasksPayload.tasks || []).slice();
    const templates = templatesPayload.templates || [];
    const featuredTask =
      tasks.find((item) => item.task_id === requestedTaskId) ||
      tasks
        .slice()
        .sort((left, right) => {
          const score = (item) =>
            (item.status === "running" ? 1000 : 0) +
            (item.status === "waiting_observation" ? 800 : 0) +
            (item.status === "succeeded" ? 600 : 0) +
            Number(item.completed_experiments || 0) * 20 +
            Number(item.open_proposals || 0) * 5 -
            Number(item.best_error ?? 9999);
          return score(right) - score(left);
        })[0] || null;
    const featuredProject =
      projects.find((item) => item.project_id === requestedProjectId) ||
      projects.find((item) => item.project_id === featuredTask?.project_id) ||
      projects[0] ||
      null;

    let projectSummary = null;
    let taskSummary = null;
    let taskConfig = null;
    let modelZooStrategy = null;
    let optimizerCapabilities = null;
    let report = null;
    let experiments = [];
    let runBundle = null;

    if (featuredProject?.project_id) {
      const projectSummaryPayload = await fetchJson(`/projects/${encodeURIComponent(featuredProject.project_id)}/summary`);
      projectSummary = projectSummaryPayload.summary || projectSummaryPayload;
    }

    if (featuredTask?.task_id) {
      taskSummary = await fetchJson(`/tasks/${encodeURIComponent(featuredTask.task_id)}/summary`);
      try {
        taskConfig = await fetchJson(`/tasks/${encodeURIComponent(featuredTask.task_id)}/config`);
      } catch (error) {
        taskConfig = null;
      }
      modelZooStrategy = await fetchJson(`/tasks/${encodeURIComponent(featuredTask.task_id)}/model-zoo`);
      optimizerCapabilities = await fetchJson(`/tasks/${encodeURIComponent(featuredTask.task_id)}/optimizer-capabilities`);
      report = await fetchJson(`/tasks/${encodeURIComponent(featuredTask.task_id)}/report`);
      const experimentsPayload = await fetchJson(`/tasks/${encodeURIComponent(featuredTask.task_id)}/experiments?limit=24`);
      experiments = experimentsPayload.experiments || [];
      const runsPayload = await fetchJson(`/tasks/${encodeURIComponent(featuredTask.task_id)}/runs`);
      const runs = runsPayload.runs || [];
      const latestRun = runs[runs.length - 1] || runs[0];
      if (latestRun?.run_id) {
        runBundle = await fetchJson(`/tasks/${encodeURIComponent(featuredTask.task_id)}/runs/${encodeURIComponent(latestRun.run_id)}/bundle`);
      }
    }

    Object.assign(demoState, {
      loaded: true,
      error: null,
      projects,
      tasks,
      templates,
      storage: storagePayload,
      delivery: deliveryPayload,
      modelCatalog: Array.isArray(modelCatalogPayload.models) ? modelCatalogPayload.models : [],
      featuredProject,
      featuredTask,
      projectSummary,
      taskSummary,
      taskConfig,
      modelZooStrategy,
      optimizerCapabilities,
      report,
      experiments,
      runBundle,
    });
  } catch (error) {
    const requestedLang = getQueryParam("lang");
    const savedLang = window.localStorage.getItem("autolab_demo_lang");
    currentLang = requestedLang === "en" || requestedLang === "zh" ? requestedLang : savedLang === "en" ? "en" : "zh";
    demoState.error = error instanceof Error ? error.message : "Failed to load demo";
  }

  renderAll();
}

nodes.langZhBtn.addEventListener("click", () => setLanguage("zh"));
nodes.langEnBtn.addEventListener("click", () => setLanguage("en"));
window.addEventListener("scroll", syncActiveNav, { passive: true });
window.addEventListener("resize", syncActiveNav);

loadDemo();
