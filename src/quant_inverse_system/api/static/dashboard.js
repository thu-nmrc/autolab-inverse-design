const state = {
  projects: [],
  tasks: [],
  templates: [],
  selectedProjectId: null,
  selectedProjectReport: null,
  projectExperiments: [],
  selectedTaskId: null,
  taskConfig: null,
  taskConfigVersions: [],
  modelCatalog: [],
  recommendedModelZoo: null,
  report: null,
  experiments: [],
  pendingProposals: [],
  optimizerCapabilities: null,
  optimizerPreview: null,
  selectedRunId: null,
  selectedRunBundle: null,
  selectedRunAckActor: "",
  selectedRunAckNote: "",
  selectedRunDeliveryTarget: "./data/drop",
  pendingObservationCsvText: null,
  observationImportPreview: null,
  selectedIterationIndex: null,
  filters: {},
  validationErrors: [],
  lang: window.localStorage.getItem("autolab_dashboard_lang") === "en" ? "en" : "zh",
};

const el = {
  projectSelect: document.getElementById("projectSelect"),
  projectList: document.getElementById("projectList"),
  projectCount: document.getElementById("projectCount"),
  refreshProjectsBtn: document.getElementById("refreshProjectsBtn"),
  projectIdInput: document.getElementById("projectIdInput"),
  projectNameInput: document.getElementById("projectNameInput"),
  projectDescriptionInput: document.getElementById("projectDescriptionInput"),
  createProjectBtn: document.getElementById("createProjectBtn"),
  taskSelect: document.getElementById("taskSelect"),
  taskList: document.getElementById("taskList"),
  taskCount: document.getElementById("taskCount"),
  refreshTasksBtn: document.getElementById("refreshTasksBtn"),
  refreshDashboardBtn: document.getElementById("refreshDashboardBtn"),
  bootstrapBtn: document.getElementById("bootstrapBtn"),
  proposeBtn: document.getElementById("proposeBtn"),
  draftObservationsBtn: document.getElementById("draftObservationsBtn"),
  submitObservationsBtn: document.getElementById("submitObservationsBtn"),
  downloadPendingCsvBtn: document.getElementById("downloadPendingCsvBtn"),
  downloadExperimentsCsvBtn: document.getElementById("downloadExperimentsCsvBtn"),
  downloadProjectLedgerCsvBtn: document.getElementById("downloadProjectLedgerCsvBtn"),
  downloadObservationTemplateCsvBtn: document.getElementById("downloadObservationTemplateCsvBtn"),
  importObservationFileBtn: document.getElementById("importObservationFileBtn"),
  confirmObservationImportBtn: document.getElementById("confirmObservationImportBtn"),
  observationFileInput: document.getElementById("observationFileInput"),
  actionFeedback: document.getElementById("actionFeedback"),
  observationImportPreview: document.getElementById("observationImportPreview"),
  executionChecklist: document.getElementById("executionChecklist"),
  optimizerPreviewPanel: document.getElementById("optimizerPreviewPanel"),
  pendingCount: document.getElementById("pendingCount"),
  pendingProposalTable: document.getElementById("pendingProposalTable"),
  runSessionTable: document.getElementById("runSessionTable"),
  runBundleStatus: document.getElementById("runBundleStatus"),
  runBundlePanel: document.getElementById("runBundlePanel"),
  eventTimeline: document.getElementById("eventTimeline"),
  observationInput: document.getElementById("observationInput"),
  observationPresetSelect: document.getElementById("observationPresetSelect"),
  taskTitle: document.getElementById("taskTitle"),
  taskSubtitle: document.getElementById("taskSubtitle"),
  statusBeacon: document.getElementById("statusBeacon"),
  taskStatusText: document.getElementById("taskStatusText"),
  summaryMetrics: document.getElementById("summaryMetrics"),
  iterationSelect: document.getElementById("iterationSelect"),
  iterationOverview: document.getElementById("iterationOverview"),
  iterationRecords: document.getElementById("iterationRecords"),
  modelMetrics: document.getElementById("modelMetrics"),
  experimentTable: document.getElementById("experimentTable"),
  experimentCount: document.getElementById("experimentCount"),
  filterBatchNo: document.getElementById("filterBatchNo"),
  filterEquipmentId: document.getElementById("filterEquipmentId"),
  filterOperator: document.getElementById("filterOperator"),
  filterTag: document.getElementById("filterTag"),
  applyFiltersBtn: document.getElementById("applyFiltersBtn"),
  clearFiltersBtn: document.getElementById("clearFiltersBtn"),
  taskTemplateSelect: document.getElementById("taskTemplateSelect"),
  templateSummary: document.getElementById("templateSummary"),
  templateTaskIdInput: document.getElementById("templateTaskIdInput"),
  templateTaskNameInput: document.getElementById("templateTaskNameInput"),
  templateTargetYInput: document.getElementById("templateTargetYInput"),
  loadTemplateBtn: document.getElementById("loadTemplateBtn"),
  loadCatalogTemplateBtn: document.getElementById("loadCatalogTemplateBtn"),
  loadCurrentConfigBtn: document.getElementById("loadCurrentConfigBtn"),
  refreshBuilderBtn: document.getElementById("refreshBuilderBtn"),
  formatJsonBtn: document.getElementById("formatJsonBtn"),
  builderError: document.getElementById("builderError"),
  basicSettingsEditor: document.getElementById("basicSettingsEditor"),
  variablesEditor: document.getElementById("variablesEditor"),
  constraintsEditor: document.getElementById("constraintsEditor"),
  defaultObservationEditor: document.getElementById("defaultObservationEditor"),
  modelZooEditor: document.getElementById("modelZooEditor"),
  modelZooSummary: document.getElementById("modelZooSummary"),
  taskModelZooSummary: document.getElementById("taskModelZooSummary"),
  modelCatalogPanel: document.getElementById("modelCatalogPanel"),
  modelZooDefaultBtn: document.getElementById("modelZooDefaultBtn"),
  modelZooSelectAllBtn: document.getElementById("modelZooSelectAllBtn"),
  modelZooClearBtn: document.getElementById("modelZooClearBtn"),
  modelZooIndustrialBoostersBtn: document.getElementById("modelZooIndustrialBoostersBtn"),
  modelZooBoosterUpgradesBtn: document.getElementById("modelZooBoosterUpgradesBtn"),
  addVariableBtn: document.getElementById("addVariableBtn"),
  addConstraintBtn: document.getElementById("addConstraintBtn"),
  taskConfigInput: document.getElementById("taskConfigInput"),
  validateTaskBtn: document.getElementById("validateTaskBtn"),
  taskValidationSummary: document.getElementById("taskValidationSummary"),
  taskValidationPreview: document.getElementById("taskValidationPreview"),
  refreshConfigVersionsBtn: document.getElementById("refreshConfigVersionsBtn"),
  configVersionList: document.getElementById("configVersionList"),
  configDiffPanel: document.getElementById("configDiffPanel"),
  createTaskBtn: document.getElementById("createTaskBtn"),
  taskCreateFeedback: document.getElementById("taskCreateFeedback"),
  dashboardLangZhBtn: document.getElementById("dashboardLangZhBtn"),
  dashboardLangEnBtn: document.getElementById("dashboardLangEnBtn"),
};

const dashboardI18n = {
  zh: {
    brandDescription: "实验与工业优化工作台。查看任务状态、批次执行、模型表现和实验流水。",
    projectSelectLabel: "项目",
    taskSelectLabel: "任务",
    refreshProjectsBtn: "刷新项目",
    refreshTasksBtn: "刷新任务",
    projectDirectoryLabel: "项目目录",
    taskDirectoryLabel: "任务目录",
    experimentFilterLabel: "实验过滤",
    taskCreateLabel: "任务创建",
    templateSummary: "选择模板后可载入预置场景。",
    builderTitle: "结构化编辑",
    variablesLabel: "变量",
    constraintsLabel: "约束",
    defaultObservationLabel: "默认结果模板",
    configVersionsLabel: "配置版本",
    operationsTitle: "任务操作",
    executionChecklistTitle: "执行清单",
    optimizerPreviewTitle: "优化器预览",
    pendingProposalsTitle: "待执行提议",
    runSessionsTitle: "运行会话",
    runBundleTitle: "执行包详情",
    eventTimelineTitle: "动作时间线",
    observationDraftTitle: "录入区",
    modelDiagnosticsTitle: "模型表现",
    iterationReportTitle: "批次执行",
    experimentLedgerTitle: "实验流水",
    toolbarDemo: "项目介绍",
    toolbarRefresh: "刷新控制台",
    btnCreateProject: "创建项目",
    btnApplyFilters: "应用过滤",
    btnClearFilters: "清空",
    btnLoadTemplate: "默认模板",
    btnLoadCatalogTemplate: "载入模板库",
    btnLoadCurrentConfig: "载入当前任务",
    btnRefreshBuilder: "从 JSON 刷新",
    btnFormatJson: "格式化 JSON",
    btnAddVariable: "添加变量",
    btnAddConstraint: "添加约束",
    btnValidateTask: "校验配置",
    btnCreateTask: "创建任务",
    btnRefreshConfigVersions: "刷新",
    btnBootstrap: "初始采样",
    btnPropose: "生成提议",
    btnDraftObservations: "生成结果草稿",
    btnSubmitObservations: "提交实验结果",
    btnDownloadPendingCsv: "导出提议 CSV",
    btnDownloadExperimentsCsv: "导出实验 CSV",
    btnDownloadProjectLedgerCsv: "导出项目台账",
    btnDownloadObservationTemplateCsv: "导出结果模板",
    btnImportObservationFile: "导入结果文件",
    btnConfirmObservationImport: "确认 CSV 导入",
    placeholderProjectId: "新 project_id",
    placeholderProjectName: "新项目名称",
    placeholderProjectDescription: "项目描述",
    placeholderFilterBatchNo: "批次号",
    placeholderFilterEquipmentId: "设备 ID",
    placeholderFilterOperator: "操作者",
    placeholderFilterTag: "标签",
    placeholderTemplateTaskId: "覆盖 task_id",
    placeholderTemplateTaskName: "覆盖 task_name",
    placeholderTemplateTargetY: "覆盖 target_y",
    placeholderTaskConfig: '{"task_id":"new-task","task_name":"New Task",...}',
    placeholderObservation: '[{"proposal_id":"...","y_real":81.2,"batch_no":"B-001"}]',
    sidebarSubtitle: "面向实验与工业优化的自动设计平台",
    workspaceEyebrow: "研究执行工作台",
    controlSurfaceEyebrow: "任务控制",
    executionChecklistEyebrow: "执行清单",
    optimizerPreviewEyebrow: "优化器预览",
    pendingProposalsEyebrow: "待执行提议",
    runSessionsEyebrow: "运行会话",
    runBundleEyebrow: "执行包",
    eventTimelineEyebrow: "动作时间线",
    observationDraftEyebrow: "结果录入",
    modelDiagnosticsEyebrow: "模型诊断",
    builderEyebrow: "任务建模",
    placeholderNoTemplates: "暂无模板库",
    templateSummaryFallback: "选择模板后可载入预置场景。",
    templateParamNone: "无",
    templateSummaryDetail:
      "{description} 变量 {variableCount} 个，batch {batchSize}，initial {initialSamples}。可覆写: {parameterNames}。",
    builderBasicSettings: "基础配置",
    builderProjectId: "项目 ID",
    builderTaskId: "任务 ID",
    builderTaskName: "任务名称",
    builderTargetY: "目标指标",
    builderTolerance: "容差",
    builderAcquisition: "采集函数",
    builderCandidateGenerator: "候选生成",
    builderOptimizerStrategy: "优化器",
    builderOptimizerBackend: "优化后端",
    builderBatchSize: "批量大小",
    builderInitialSamples: "初始样本",
    builderCandidatePoolSize: "候选池",
    builderMaxIterations: "最大迭代",
    modelZooLabel: "模型池",
    modelZooSummaryEmpty: "尚未显式指定模型池，将使用系统默认模型池。",
    modelZooSummarySelected: "已选择 {count} 个模型。",
    modelZooUseDefault: "默认池",
    modelZooSelectAll: "全选可用",
    modelZooClear: "清空",
    modelZooIndustrialBoosters: "提升树模型",
    modelZooBoosterUpgrades: "推荐补充",
    modelZooDefaultPoolHint: "当前任务未显式指定时，将使用系统默认模型池。",
    modelZooCatalogTitle: "模型目录",
    modelZooCatalogSubtitle: "可用模型、默认启用模型与依赖状态。",
    modelCatalogTitle: "模型目录",
    modelCatalogEyebrow: "模型目录",
    modelZooWorkspaceEmpty: "选择任务后可查看当前模型池。",
    modelZooAvailable: "可用",
    modelZooUnavailable: "依赖缺失",
    modelZooDefaultEnabled: "默认启用",
    modelZooRecommendedNow: "当前推荐",
    modelZooOptionalDependency: "可选依赖 {dependency}",
    modelZooFamilyBaseline: "基线",
    modelZooFamilyLinear: "线性",
    modelZooFamilyPolynomial: "多项式",
    modelZooFamilyLocal: "局部",
    modelZooFamilyKernel: "核方法",
    modelZooFamilyTreeEnsemble: "树集成",
    modelZooFamilyBoosting: "提升树",
    modelZooFamilyUnknown: "其他",
    modelZooSampleRegime: "样本区间",
    modelZooUncertaintySource: "不确定性来源",
    modelZooStrategyLabel: "当前策略",
    modelZooDimensionBandLabel: "任务维度",
    modelZooResponseProfileLabel: "响应画像",
    modelZooSuppressedLabel: "策略压制",
    modelZooUnavailableDepsLabel: "缺失依赖",
    modelZooFamilyCoverageLabel: "模型家族覆盖",
    builderNoVariables: "当前没有变量定义。",
    builderNoConstraints: "当前没有约束定义。",
    builderVariableName: "变量名",
    builderLowerBound: "下界",
    builderUpperBound: "上界",
    builderKind: "类型",
    builderChoices: "可选值 CSV",
    builderVariableChoicesHint: "当前变量启用了离散 choices，按逗号录入数值。",
    builderVariableChoicesDisabledHint: "只有 categorical_numeric 才需要 choices。",
    btnMoveUp: "上移",
    btnMoveDown: "下移",
    btnDuplicate: "复制",
    btnRemove: "移除",
    builderConstraintName: "约束名",
    builderCoefficientSuffix: "系数",
    builderBatchPrefix: "批次前缀",
    builderDefaultEquipment: "默认设备",
    builderDefaultOperator: "默认操作者",
    builderDefaultFidelity: "默认保真度",
    builderDefaultTags: "默认标签 CSV",
    builderConditions: "条件 JSON",
    builderMetadata: "元数据 JSON",
    taskMetaCompleted: "完成",
    taskMetaTasks: "任务",
    selectNoProjects: "暂无项目",
    selectNoTasks: "暂无任务",
    taskSummaryTitle: "{taskName} · {projectName}",
    taskSummaryTarget: "项目 {projectId} · 目标指标 = {target}，容差 {tolerance}。当前累计成本 {cost}。",
    iterationOption: "迭代 {iterationIndex}",
    tableStatus: "状态",
    tableBatch: "批次",
    tablePredictedY: "预测值",
    tableActualY: "实测值",
    tableError: "误差",
    tableLeadModel: "主导模型",
    tableOperator: "操作者",
    tableFidelity: "保真度",
    tableTime: "时间",
    tableCost: "成本",
    tableTags: "标签",
    tableIteration: "迭代",
    tableProgress: "完成度",
    tableStartTime: "开始时间",
    tableAction: "操作",
    tableType: "类型",
    btnOpenBundle: "打开执行包",
    emptyNoPendingProposals: "当前没有待执行提议。",
    optimizerSummaryTitle: "当前优化摘要",
    optimizerSummaryTrace: "轨迹: seeds {seeds} · selected {selected}",
    optimizerSummaryFallback: "回退: {reason}",
    optimizerSummaryCapability: "能力: {capability}",
    emptyNoRuns: "当前没有运行会话。",
    emptyNoEvents: "当前没有动作事件。",
    actionFeedbackNoTask: "选择任务后可执行操作。",
    actionFeedbackPending: "当前有 {count} 个待执行提议，可生成观测草稿后提交。",
    actionFeedbackReady: "任务状态 {status}。可直接触发初始采样或生成提议。",
    optimizerEmpty: "暂无优化器信息。",
    optimizerPreviewMessage: "优化后端预览",
    optimizerCapability: "能力: {capability}",
    optimizerAvailability: "可用性: {reason}",
    optimizerTrace: "轨迹: seeds {seeds} · selected {selected}",
    tableCandidate: "候选",
    tableUncertainty: "不确定性",
    tableAcquisitionScore: "采集分数",
    emptyNoOptimizerProposals: "当前没有可预览的模型驱动提议。",
    runBundleClosed: "未打开",
    runBundleSelectTask: "选择任务后可打开执行包。",
    runBundleOpenHint: "从上方运行会话点击“打开执行包”。",
    runCompletionDashboard: "运行完成看板",
    runCompletionNote: "观测进度 {progress} · 签收 {ack} · 交接 {handoff}",
    statRun: "运行",
    statAck: "签收",
    statHandoff: "交接",
    statPackage: "包",
    statDelivery: "投递",
    statReceipt: "回执",
    statObserved: "已观测",
    statPending: "待观测",
    deliveredYes: "已投递",
    deliveredNo: "未投递",
    receiptYes: "已回执",
    receiptPending: "待回执",
    receiptNo: "未回执",
    observationProgress: "观测进度",
    qualityGateTitle: "质量门禁",
    qualityPass: "通过",
    qualityNoIssue: "当前无明显质量问题。",
    qualityNoIssueDetail: "当前未发现需要处理的质量问题。",
    nextActionsTitle: "下一步建议",
    nextActionsNone: "当前无额外建议动作。",
    autoStrategyMonitor: "继续监控",
    autoStrategyNone: "当前无自动建议。",
    decisionLabel: "决策",
    handoffLabel: "交接",
    nextBatchLabel: "下一轮",
    allowText: "允许",
    holdText: "暂缓",
    playbookTraceTitle: "执行链轨迹",
    recentExecutionDetail: "最近一次执行详情",
    noPlaybookTrace: "当前还没有 playbook 执行记录。",
    inputSummaryPrefix: "输入",
    outputSummaryPrefix: "输出",
    actorField: "签收/交接人",
    noteField: "备注",
    deliveryTargetField: "交付目录",
    optionalPlaceholder: "可选",
    btnExecutePlaybook: "连续执行建议链",
    btnExecuteRecommended: "执行建议动作",
    btnLoadObservationTemplate: "载入观测模板",
    btnAcknowledge: "标记已签收",
    btnHandoff: "标记已交接",
    btnDeliverPackage: "投递到目录",
    btnSyncReceipt: "同步交付回执",
    btnDownloadPackage: "下载运行包 ZIP",
    receiptSynced: "回执已同步: {by} · {at}",
    deliveryLatest: "最近一次投递: {connector} -> {target}{timeSuffix}",
    runBundleExternalRecord: "交接后可把执行包当作外部执行记录使用；package 状态来自 bundle.package_export 或当前可下载能力。",
    checklistTitle: "执行清单",
    checklistRows: "{count} 行",
    checklistEmpty: "该运行暂无执行清单。",
    checklistContextTitle: "当前执行上下文",
    checklistDefaultObservation: "使用任务默认观测设置",
    badgeTemplate: "模板",
    badgeBatchPrefix: "批次前缀",
    badgeEquipment: "设备",
    badgeFidelity: "保真度",
    tableBatchTemplate: "批次模板",
    configDiffBase: "基础配置",
    configDiffVariables: "变量差异",
    configDiffConstraints: "约束差异",
    configDiffObservation: "默认观测差异",
    configDiffTitle: "版本差异",
    configDiffIdentical: "该版本与当前编辑器配置一致。",
    unknownError: "未知错误",
    csvPreflightTitle: "CSV 预检",
    csvPreflightSummary: "共 {rowCount} 行，通过 {validCount} 行，失败 {invalidCount} 行。",
    qualityGateLine: "质量门禁：{label} · {message}",
    recommendedActionLine: "推荐动作：{label} · {reason}",
    csvImportAllowed: "所有行都可导入，点击确认按钮即可写入系统。",
    csvImportBlocked: "请先修复失败行，再重新预检。",
    preflightPassed: "通过",
    preflightFailed: "失败",
    preflightRowLine: "第 {rowNo} 行 · {proposalId}",
    preflightRowMeta: "批次 {batchNo} · 设备 {equipmentId} · 操作者 {operator} · y={yReal}",
    preflightNoPassedRows: "没有通过的行。",
    preflightNoFailedRows: "没有失败的行。",
    errorLoadFailed: "加载失败：{message}",
    errorActionFailed: "操作失败：{message}",
    configEditorUnavailable: "JSON 尚未形成有效配置。",
    variablesWaiting: "等待有效变量定义。",
    constraintsWaiting: "等待有效约束定义。",
    builderJsonParseFailed: "JSON 解析失败，结构化编辑器暂不可用。",
    deliveryTargetRequired: "请先填写交付目录。",
    templateGenerated: "已根据模板生成配置，可继续校验或直接创建。",
    currentTaskLoaded: "已载入当前任务配置并同步结构化编辑器。",
    currentTaskReady: "已载入当前任务配置，可直接修改后创建新任务。",
    noCurrentTaskToLoad: "当前没有选中的任务可供载入。",
    noTemplatesAvailable: "当前没有可用模板。",
    templateLoaded: "模板配置已写入结构化编辑器。",
    taskConfigJsonInvalid: "任务配置 JSON 解析失败。",
    fixJsonSyntax: "请先修复 JSON 语法。",
    validationFailedAt: "校验失败。定位: {location}。",
    validationPassed: "校验通过。维度 {dimension}，约束 {constraintCount}，batch {batchSize}，initial {initialSamples}。{warningText}",
    noWarnings: "无额外警告。",
    warningsPrefix: "警告: {warnings}",
    creatingTask: "正在创建任务...",
    taskCreated: "任务 {taskId} 已创建。",
    createProjectMissing: "创建项目需要 project_id 和项目名称。",
    projectCreated: "项目 {projectId} 已创建。",
    rollingBackConfig: "正在回滚任务配置...",
    configRolledBack: "任务配置已回滚并写入新版本。",
    observationDraftGenerated: "已根据待执行提议生成观测草稿。",
    runningAction: "正在执行操作...",
    bootstrapDone: "初始采样已执行。",
    proposeDone: "提议生成已执行。",
    observationJsonInvalid: "观测 JSON 解析失败。",
    observationEmpty: "观测提交内容不能为空。",
    submittingObservations: "正在提交观测结果...",
    observationsSubmitted: "观测结果已提交并刷新控制台。",
    importingCsvObservations: "正在导入已预检的 CSV 观测...",
    csvObservationsImported: "CSV 观测已导入并刷新控制台。",
    jsonObservationLoaded: "已载入 JSON 观测文件，可检查后提交。",
    previewingCsv: "正在预检 CSV 观测...",
    csvPreviewPassed: "CSV 预检通过，可点击“确认 CSV 导入”写入系统。",
    csvPreviewFailed: "CSV 预检未通过，请先修复错误。",
    unsupportedObservationFile: "仅支持 .json 或 .csv 观测文件。",
    defaultTemplateLoaded: "默认模板已载入结构化编辑器。",
    defaultTemplateReady: "默认模板已载入，建议先校验再创建。",
    defaultTemplateActivated: "已载入默认模板。",
    jsonFormatFailed: "当前 JSON 无法格式化。",
    jsonFormatted: "JSON 已格式化，并回写结构化编辑器。",
    versionLoaded: "已载入版本 v{version} 到编辑器。",
    versionLoadedFeedback: "版本 v{version} 已载入编辑器。",
    versionComparing: "正在查看版本 v{version} 与当前编辑器的差异。",
    taskTitleEmpty: "选择一个任务",
    taskStatusEmpty: "未加载",
    taskSubtitleEmpty: "等待任务数据。选择左侧任务后，控制台会展示最新批次、成本和模型判断。",
    noIterations: "暂无迭代",
    noIterationData: "暂无迭代数据。",
    noProjectView: "项目视图",
    noDisplayTask: "没有可展示的任务",
    noDisplayTaskSubtitle: "创建任务并跑一轮实验后，这里会显示任务状态、批次与流水。",
    noReport: "暂无报表。",
    noModelMetrics: "暂无模型指标。",
    noProjectLedger: "当前项目还没有任务台账。",
    projectSubtitle:
      "项目 {projectId} 当前没有选中任务。已归档任务 {taskCount}，累计实验 {experimentCount}，累计成本 {cost}。",
    projectTitle: "{projectName} · 项目视图",
    summarySubtitle:
      "项目 {projectId} · 目标指标 = {target}，容差 {tolerance}。当前累计成本 {cost}。",
    summaryMetricsCompleted: "完成实验",
    summaryMetricsOpen: "待执行提议",
    summaryMetricsBestGap: "最佳误差",
    summaryMetricsBudget: "剩余预算",
    summaryMetricsCost: "累计成本",
    summaryMetricsIteration: "最新迭代",
    summaryMetricsHealth: "搜索健康",
    summaryMetricsReliability: "平均可靠度",
    iterationMetricsProposals: "提议数",
    iterationMetricsObserved: "已观测",
    iterationMetricsAverageReal: "平均实测",
    iterationMetricsCost: "批次成本",
    projectMetricTasks: "任务数",
    projectMetricActive: "进行中",
    projectMetricSucceeded: "已完成",
    projectMetricExperiments: "累计实验",
    projectMetricPending: "待执行",
    projectMetricCost: "累计成本",
    projectMetricBestTask: "最佳任务",
    projectMetricBestGap: "最佳误差",
    projectViewSuffix: "项目视图",
    emptyNoExperimentRecords: "暂无实验记录。",
    emptyNoPendingProposalProject: "暂无待执行提议。",
    emptyNoRunSessionProject: "暂无运行会话。",
    emptyNoEventsProject: "暂无动作事件。",
    emptyNoChecklist: "暂无执行清单。",
    emptyNoRunBundle: "暂无执行包。",
    emptyNoConfigVersions: "暂无配置版本。",
    emptySelectVersionDiff: "选择某个版本后可查看差异。",
    observationPresetDefault: "默认批次模板",
    configVersionLoad: "载入编辑器",
    configVersionCompare: "查看差异",
    configVersionRollback: "回滚任务",
    loadingRunBundle: "正在加载执行包...",
    runBundleOpened: "已打开执行包: {runId}",
    observationTemplateLoaded: "已将执行包里的观测模板写入录入区。",
    validationFailed: "校验失败",
    normalizedSummary: "规范化摘要",
    normalizedSummaryLine: "维度 {dimension}，变量 {variables}，约束 {constraints}。",
    normalizedDiff: "规范化差异",
    warningLabel: "警告",
  },
  en: {
    brandDescription: "Workspace for experiment and industrial optimization. Track tasks, batches, models, and experiment ledgers.",
    projectSelectLabel: "Project",
    taskSelectLabel: "Task",
    refreshProjectsBtn: "Refresh projects",
    refreshTasksBtn: "Refresh tasks",
    projectDirectoryLabel: "Project directory",
    taskDirectoryLabel: "Task directory",
    experimentFilterLabel: "Experiment filters",
    taskCreateLabel: "Create task",
    templateSummary: "Select a template to load a preset scenario.",
    builderTitle: "Structured builder",
    variablesLabel: "Variables",
    constraintsLabel: "Constraints",
    defaultObservationLabel: "Default result template",
    configVersionsLabel: "Config versions",
    operationsTitle: "Task actions",
    executionChecklistTitle: "Execution checklist",
    optimizerPreviewTitle: "Optimizer preview",
    pendingProposalsTitle: "Pending proposals",
    runSessionsTitle: "Run sessions",
    runBundleTitle: "Run bundle",
    eventTimelineTitle: "Event timeline",
    observationDraftTitle: "Observation draft",
    modelDiagnosticsTitle: "Model diagnostics",
    iterationReportTitle: "Iteration report",
    experimentLedgerTitle: "Experiment ledger",
    toolbarDemo: "Project intro",
    toolbarRefresh: "Refresh console",
    btnCreateProject: "Create project",
    btnApplyFilters: "Apply filters",
    btnClearFilters: "Clear",
    btnLoadTemplate: "Default template",
    btnLoadCatalogTemplate: "Load template library",
    btnLoadCurrentConfig: "Load current task",
    btnRefreshBuilder: "Sync from JSON",
    btnFormatJson: "Format JSON",
    btnAddVariable: "Add variable",
    btnAddConstraint: "Add constraint",
    btnValidateTask: "Validate config",
    btnCreateTask: "Create task",
    btnRefreshConfigVersions: "Refresh",
    btnBootstrap: "Bootstrap",
    btnPropose: "Propose",
    btnDraftObservations: "Draft results",
    btnSubmitObservations: "Submit results",
    btnDownloadPendingCsv: "Export proposal CSV",
    btnDownloadExperimentsCsv: "Export experiment CSV",
    btnDownloadProjectLedgerCsv: "Export project ledger",
    btnDownloadObservationTemplateCsv: "Export result template",
    btnImportObservationFile: "Import result file",
    btnConfirmObservationImport: "Confirm CSV import",
    placeholderProjectId: "New project_id",
    placeholderProjectName: "New project name",
    placeholderProjectDescription: "Project description",
    placeholderFilterBatchNo: "Batch no",
    placeholderFilterEquipmentId: "Equipment ID",
    placeholderFilterOperator: "Operator",
    placeholderFilterTag: "Tag",
    placeholderTemplateTaskId: "Override task_id",
    placeholderTemplateTaskName: "Override task_name",
    placeholderTemplateTargetY: "Override target_y",
    placeholderTaskConfig: '{"task_id":"new-task","task_name":"New Task",...}',
    placeholderObservation: '[{"proposal_id":"...","y_real":81.2,"batch_no":"B-001"}]',
    sidebarSubtitle: "Closed-loop Inverse Design Platform",
    workspaceEyebrow: "Research Execution Workspace",
    controlSurfaceEyebrow: "Task control",
    executionChecklistEyebrow: "Execution checklist",
    optimizerPreviewEyebrow: "Optimizer preview",
    pendingProposalsEyebrow: "Pending proposals",
    runSessionsEyebrow: "Run sessions",
    runBundleEyebrow: "Run bundle",
    eventTimelineEyebrow: "Event timeline",
    observationDraftEyebrow: "Result intake",
    modelDiagnosticsEyebrow: "Model diagnostics",
    builderEyebrow: "Task design",
    placeholderNoTemplates: "No template library",
    templateSummaryFallback: "Select a template to load a preset scenario.",
    templateParamNone: "none",
    templateSummaryDetail:
      "{description} with {variableCount} variables, batch {batchSize}, initial {initialSamples}. Overrides: {parameterNames}.",
    builderBasicSettings: "Basic settings",
    builderProjectId: "Project ID",
    builderTaskId: "Task ID",
    builderTaskName: "Task name",
    builderTargetY: "Target metric",
    builderTolerance: "Tolerance",
    builderAcquisition: "Acquisition",
    builderCandidateGenerator: "Candidate generator",
    builderOptimizerStrategy: "Optimizer",
    builderOptimizerBackend: "Optimizer backend",
    builderBatchSize: "Batch size",
    builderInitialSamples: "Initial samples",
    builderCandidatePoolSize: "Candidate pool",
    builderMaxIterations: "Max iterations",
    modelZooLabel: "Model zoo",
    modelZooSummaryEmpty: "No explicit model zoo yet; the system default pool will be used.",
    modelZooSummarySelected: "{count} models selected.",
    modelZooUseDefault: "Default pool",
    modelZooSelectAll: "Select all available",
    modelZooClear: "Clear",
    modelZooIndustrialBoosters: "Boosting models",
    modelZooBoosterUpgrades: "Recommended upgrades",
    modelZooDefaultPoolHint: "If no explicit selection is provided, the system default pool is used at runtime.",
    modelZooCatalogTitle: "Model catalog",
    modelZooCatalogSubtitle: "Available models, default-enabled models, and dependency status.",
    modelCatalogTitle: "Model catalog",
    modelCatalogEyebrow: "Model catalog",
    modelZooWorkspaceEmpty: "Select a task to inspect its model zoo.",
    modelZooAvailable: "Available",
    modelZooUnavailable: "Dependencies missing",
    modelZooDefaultEnabled: "Default-enabled",
    modelZooRecommendedNow: "Recommended now",
    modelZooOptionalDependency: "Optional dependency {dependency}",
    modelZooFamilyBaseline: "Baseline",
    modelZooFamilyLinear: "Linear",
    modelZooFamilyPolynomial: "Polynomial",
    modelZooFamilyLocal: "Local",
    modelZooFamilyKernel: "Kernel",
    modelZooFamilyTreeEnsemble: "Tree ensemble",
    modelZooFamilyBoosting: "Boosting",
    modelZooFamilyUnknown: "Other",
    modelZooSampleRegime: "Sample regime",
    modelZooUncertaintySource: "Uncertainty source",
    modelZooStrategyLabel: "Current strategy",
    modelZooDimensionBandLabel: "Task scale",
    modelZooResponseProfileLabel: "Response profile",
    modelZooSuppressedLabel: "Suppressed by policy",
    modelZooUnavailableDepsLabel: "Unavailable deps",
    modelZooFamilyCoverageLabel: "Family coverage",
    builderNoVariables: "No variables defined yet.",
    builderNoConstraints: "No constraints defined yet.",
    builderVariableName: "Variable name",
    builderLowerBound: "Lower bound",
    builderUpperBound: "Upper bound",
    builderKind: "Kind",
    builderChoices: "Choices CSV",
    builderVariableChoicesHint: "This variable uses discrete choices. Enter numeric values separated by commas.",
    builderVariableChoicesDisabledHint: "Only categorical_numeric requires choices.",
    btnMoveUp: "Move up",
    btnMoveDown: "Move down",
    btnDuplicate: "Duplicate",
    btnRemove: "Remove",
    builderConstraintName: "Constraint name",
    builderCoefficientSuffix: "coefficient",
    builderBatchPrefix: "Batch prefix",
    builderDefaultEquipment: "Default equipment",
    builderDefaultOperator: "Default operator",
    builderDefaultFidelity: "Default fidelity",
    builderDefaultTags: "Default tags CSV",
    builderConditions: "Conditions JSON",
    builderMetadata: "Metadata JSON",
    taskMetaCompleted: "Completed",
    taskMetaTasks: "Tasks",
    selectNoProjects: "No projects",
    selectNoTasks: "No tasks",
    taskSummaryTitle: "{taskName} · {projectName}",
    taskSummaryTarget: "Project {projectId} · target metric = {target}, tolerance {tolerance}. Total cost {cost}.",
    iterationOption: "Iteration {iterationIndex}",
    tableStatus: "Status",
    tableBatch: "Batch",
    tablePredictedY: "Predicted y",
    tableActualY: "Actual y",
    tableError: "Gap",
    tableLeadModel: "Lead model",
    tableOperator: "Operator",
    tableFidelity: "Fidelity",
    tableTime: "Time",
    tableCost: "Cost",
    tableTags: "Tags",
    tableIteration: "Iteration",
    tableProgress: "Progress",
    tableStartTime: "Started",
    tableAction: "Action",
    tableType: "Type",
    btnOpenBundle: "Open bundle",
    emptyNoPendingProposals: "No pending proposals.",
    optimizerSummaryTitle: "Current optimizer summary",
    optimizerSummaryTrace: "Trace: seeds {seeds} · selected {selected}",
    optimizerSummaryFallback: "Fallback: {reason}",
    optimizerSummaryCapability: "Capability: {capability}",
    emptyNoRuns: "No run sessions yet.",
    emptyNoEvents: "No events yet.",
    actionFeedbackNoTask: "Select a task to enable actions.",
    actionFeedbackPending: "{count} pending proposals are ready. Draft observations and submit results when available.",
    actionFeedbackReady: "Task status {status}. You can run bootstrap or propose next.",
    optimizerEmpty: "No optimizer information yet.",
    optimizerPreviewMessage: "Optimizer backend preview",
    optimizerCapability: "Capability: {capability}",
    optimizerAvailability: "Availability: {reason}",
    optimizerTrace: "Trace: seeds {seeds} · selected {selected}",
    tableCandidate: "Candidate",
    tableUncertainty: "Uncertainty",
    tableAcquisitionScore: "Acquisition score",
    emptyNoOptimizerProposals: "No model-driven proposals available for preview.",
    runBundleClosed: "Closed",
    runBundleSelectTask: "Select a task to open the run bundle.",
    runBundleOpenHint: "Open a bundle from the run sessions table above.",
    runCompletionDashboard: "Run completion dashboard",
    runCompletionNote: "Observation progress {progress} · ack {ack} · handoff {handoff}",
    statRun: "Run",
    statAck: "Ack",
    statHandoff: "Handoff",
    statPackage: "Package",
    statDelivery: "Delivery",
    statReceipt: "Receipt",
    statObserved: "Observed",
    statPending: "Pending",
    deliveredYes: "Delivered",
    deliveredNo: "Not delivered",
    receiptYes: "Received",
    receiptPending: "Awaiting receipt",
    receiptNo: "No receipt",
    observationProgress: "Observation progress",
    qualityGateTitle: "Quality gate",
    qualityPass: "Pass",
    qualityNoIssue: "No material quality issues detected.",
    qualityNoIssueDetail: "No issues currently require intervention.",
    nextActionsTitle: "Recommended next steps",
    nextActionsNone: "No additional suggested actions.",
    autoStrategyMonitor: "Continue monitoring",
    autoStrategyNone: "No automated recommendation at the moment.",
    decisionLabel: "Decision",
    handoffLabel: "Handoff",
    nextBatchLabel: "Next batch",
    allowText: "Allow",
    holdText: "Hold",
    playbookTraceTitle: "Playbook trace",
    recentExecutionDetail: "Latest execution details",
    noPlaybookTrace: "No playbook execution history yet.",
    inputSummaryPrefix: "Input",
    outputSummaryPrefix: "Output",
    actorField: "Ack / handoff by",
    noteField: "Note",
    deliveryTargetField: "Delivery target",
    optionalPlaceholder: "Optional",
    btnExecutePlaybook: "Run suggested chain",
    btnExecuteRecommended: "Run suggested action",
    btnLoadObservationTemplate: "Load observation template",
    btnAcknowledge: "Mark acknowledged",
    btnHandoff: "Mark handed off",
    btnDeliverPackage: "Deliver to folder",
    btnSyncReceipt: "Sync delivery receipt",
    btnDownloadPackage: "Download run package ZIP",
    receiptSynced: "Receipt synced: {by} · {at}",
    deliveryLatest: "Latest delivery: {connector} -> {target}{timeSuffix}",
    runBundleExternalRecord:
      "After handoff, the bundle can serve as the external execution record; package status comes from bundle.package_export or current downloadability.",
    checklistTitle: "Checklist",
    checklistRows: "{count} rows",
    checklistEmpty: "No checklist rows for this run.",
    checklistContextTitle: "Current execution context",
    checklistDefaultObservation: "Using the task's default observation settings",
    badgeTemplate: "Template",
    badgeBatchPrefix: "Batch prefix",
    badgeEquipment: "Equipment",
    badgeFidelity: "Fidelity",
    tableBatchTemplate: "Batch template",
    configDiffBase: "Basic config",
    configDiffVariables: "Variable diff",
    configDiffConstraints: "Constraint diff",
    configDiffObservation: "Default observation diff",
    configDiffTitle: "Version diff",
    configDiffIdentical: "This version matches the current editor configuration.",
    unknownError: "Unknown error",
    csvPreflightTitle: "CSV preflight",
    csvPreflightSummary: "{rowCount} rows total, {validCount} passed, {invalidCount} failed.",
    qualityGateLine: "Quality gate: {label} · {message}",
    recommendedActionLine: "Recommended action: {label} · {reason}",
    csvImportAllowed: "All rows can be imported. Click confirm to write them into the system.",
    csvImportBlocked: "Fix failed rows first, then run preflight again.",
    preflightPassed: "Passed",
    preflightFailed: "Failed",
    preflightRowLine: "Row {rowNo} · {proposalId}",
    preflightRowMeta: "Batch {batchNo} · Equipment {equipmentId} · Operator {operator} · y={yReal}",
    preflightNoPassedRows: "No passed rows.",
    preflightNoFailedRows: "No failed rows.",
    errorLoadFailed: "Load failed: {message}",
    errorActionFailed: "Action failed: {message}",
    configEditorUnavailable: "JSON has not formed a valid config yet.",
    variablesWaiting: "Waiting for a valid variable definition.",
    constraintsWaiting: "Waiting for a valid constraint definition.",
    builderJsonParseFailed: "JSON parsing failed. Structured editing is temporarily unavailable.",
    deliveryTargetRequired: "Fill in a delivery target first.",
    templateGenerated: "A config was generated from the template. You can validate it or create the task directly.",
    currentTaskLoaded: "Current task config loaded into the structured editor.",
    currentTaskReady: "Current task config loaded. You can modify it and create a new task directly.",
    noCurrentTaskToLoad: "No selected task is available to load.",
    noTemplatesAvailable: "No template is available.",
    templateLoaded: "Template config has been written into the structured editor.",
    taskConfigJsonInvalid: "Task config JSON could not be parsed.",
    fixJsonSyntax: "Fix the JSON syntax first.",
    validationFailedAt: "Validation failed at {location}.",
    validationPassed:
      "Validation passed. Dimension {dimension}, constraints {constraintCount}, batch {batchSize}, initial {initialSamples}. {warningText}",
    noWarnings: "No additional warnings.",
    warningsPrefix: "Warnings: {warnings}",
    creatingTask: "Creating task...",
    taskCreated: "Task {taskId} created.",
    createProjectMissing: "Creating a project requires both project_id and project name.",
    projectCreated: "Project {projectId} created.",
    rollingBackConfig: "Rolling back task config...",
    configRolledBack: "Task config has been rolled back and stored as a new version.",
    observationDraftGenerated: "Observation draft generated from pending proposals.",
    runningAction: "Running action...",
    bootstrapDone: "Bootstrap completed.",
    proposeDone: "Proposal generation completed.",
    observationJsonInvalid: "Observation JSON could not be parsed.",
    observationEmpty: "Observation payload cannot be empty.",
    submittingObservations: "Submitting observations...",
    observationsSubmitted: "Observations submitted and console refreshed.",
    importingCsvObservations: "Importing the preflighted CSV observations...",
    csvObservationsImported: "CSV observations imported and console refreshed.",
    jsonObservationLoaded: "JSON observation file loaded. Review it before submitting.",
    previewingCsv: "Running CSV preflight...",
    csvPreviewPassed: "CSV preflight passed. Click “Confirm CSV import” to write it into the system.",
    csvPreviewFailed: "CSV preflight failed. Fix the errors first.",
    unsupportedObservationFile: "Only .json or .csv observation files are supported.",
    defaultTemplateLoaded: "Default template loaded into the structured editor.",
    defaultTemplateReady: "Default template loaded. Validate it before creating the task.",
    defaultTemplateActivated: "Default template loaded.",
    jsonFormatFailed: "The current JSON cannot be formatted.",
    jsonFormatted: "JSON formatted and synced back into the structured editor.",
    versionLoaded: "Loaded version v{version} into the editor.",
    versionLoadedFeedback: "Version v{version} loaded into the editor.",
    versionComparing: "Comparing version v{version} with the current editor config.",
    taskTitleEmpty: "Select a task",
    taskStatusEmpty: "Not loaded",
    taskSubtitleEmpty: "Waiting for task data. After selecting a task, the console will show the latest batch, cost, and model judgment.",
    noIterations: "No iterations",
    noIterationData: "No iteration data yet.",
    noProjectView: "Project view",
    noDisplayTask: "No task to display",
    noDisplayTaskSubtitle: "Create a task and run one experiment loop to display task state, batches, and ledger data here.",
    noReport: "No report yet.",
    noModelMetrics: "No model metrics yet.",
    noProjectLedger: "This project has no task ledger yet.",
    projectSubtitle:
      "Project {projectId} currently has no selected task. Archived tasks {taskCount}, completed experiments {experimentCount}, total cost {cost}.",
    projectTitle: "{projectName} · Project view",
    summarySubtitle:
      "Project {projectId} · target metric = {target}, tolerance {tolerance}. Total accumulated cost {cost}.",
    summaryMetricsCompleted: "Experiments",
    summaryMetricsOpen: "Open proposals",
    summaryMetricsBestGap: "Best gap",
    summaryMetricsBudget: "Budget left",
    summaryMetricsCost: "Total cost",
    summaryMetricsIteration: "Latest iteration",
    summaryMetricsHealth: "Search health",
    summaryMetricsReliability: "Mean reliability",
    iterationMetricsProposals: "Proposals",
    iterationMetricsObserved: "Observed",
    iterationMetricsAverageReal: "Avg actual",
    iterationMetricsCost: "Batch cost",
    projectMetricTasks: "Tasks",
    projectMetricActive: "Active",
    projectMetricSucceeded: "Succeeded",
    projectMetricExperiments: "Experiments",
    projectMetricPending: "Pending",
    projectMetricCost: "Total cost",
    projectMetricBestTask: "Best task",
    projectMetricBestGap: "Best gap",
    projectViewSuffix: "Project view",
    emptyNoExperimentRecords: "No experiment records yet.",
    emptyNoPendingProposalProject: "No pending proposals.",
    emptyNoRunSessionProject: "No run sessions yet.",
    emptyNoEventsProject: "No events yet.",
    emptyNoChecklist: "No checklist yet.",
    emptyNoRunBundle: "No run bundle yet.",
    emptyNoConfigVersions: "No config versions yet.",
    emptySelectVersionDiff: "Select a version to inspect its diff.",
    observationPresetDefault: "Default batch template",
    configVersionLoad: "Load into editor",
    configVersionCompare: "View diff",
    configVersionRollback: "Rollback task",
    loadingRunBundle: "Loading run bundle...",
    runBundleOpened: "Run bundle opened: {runId}",
    observationTemplateLoaded: "The bundle's observation_template has been written into the draft editor.",
    validationFailed: "Validation failed",
    normalizedSummary: "Normalized summary",
    normalizedSummaryLine: "Dimension {dimension}, variables {variables}, constraints {constraints}.",
    normalizedDiff: "Normalization diff",
    warningLabel: "Warning",
  },
};

function td(key, vars = {}) {
  const dict = dashboardI18n[state.lang] || dashboardI18n.zh;
  const template = dict[key] || dashboardI18n.zh[key] || key;
  return String(template).replace(/\{(\w+)\}/g, (_, name) => (vars[name] ?? vars[name] === 0 ? String(vars[name]) : ""));
}

function setDashboardLanguage(lang) {
  state.lang = lang === "en" ? "en" : "zh";
  window.localStorage.setItem("autolab_dashboard_lang", state.lang);
  applyDashboardTranslations();
  renderDashboard();
}

function applyDashboardTranslations() {
  document.documentElement.lang = state.lang === "zh" ? "zh-CN" : "en";
  document.title = state.lang === "zh" ? "AutoLab Console" : "AutoLab Console";
  const ids = [
    "sidebarSubtitle",
    "brandDescription",
    "workspaceEyebrow",
    "projectSelectLabel",
    "taskSelectLabel",
    "projectDirectoryLabel",
    "taskDirectoryLabel",
    "experimentFilterLabel",
    "taskCreateLabel",
    "builderEyebrow",
    "builderTitle",
    "variablesLabel",
    "constraintsLabel",
    "defaultObservationLabel",
    "modelZooLabel",
    "modelCatalogTitle",
    "configVersionsLabel",
    "controlSurfaceEyebrow",
    "operationsTitle",
    "executionChecklistEyebrow",
    "executionChecklistTitle",
    "optimizerPreviewEyebrow",
    "optimizerPreviewTitle",
    "pendingProposalsEyebrow",
    "pendingProposalsTitle",
    "runSessionsEyebrow",
    "runSessionsTitle",
    "runBundleEyebrow",
    "runBundleTitle",
    "eventTimelineEyebrow",
    "eventTimelineTitle",
    "observationDraftEyebrow",
    "observationDraftTitle",
    "modelDiagnosticsEyebrow",
    "modelDiagnosticsTitle",
    "modelCatalogEyebrow",
    "iterationReportTitle",
    "experimentLedgerTitle",
  ];
  ids.forEach((id) => {
    const element = document.getElementById(id);
    if (element) {
      element.textContent = td(id);
    }
  });

  el.refreshProjectsBtn.textContent = td("refreshProjectsBtn");
  el.refreshTasksBtn.textContent = td("refreshTasksBtn");
  el.createProjectBtn.textContent = td("btnCreateProject");
  el.applyFiltersBtn.textContent = td("btnApplyFilters");
  el.clearFiltersBtn.textContent = td("btnClearFilters");
  el.loadTemplateBtn.textContent = td("btnLoadTemplate");
  el.loadCatalogTemplateBtn.textContent = td("btnLoadCatalogTemplate");
  el.loadCurrentConfigBtn.textContent = td("btnLoadCurrentConfig");
  el.refreshBuilderBtn.textContent = td("btnRefreshBuilder");
  el.formatJsonBtn.textContent = td("btnFormatJson");
  el.addVariableBtn.textContent = td("btnAddVariable");
  el.addConstraintBtn.textContent = td("btnAddConstraint");
  el.validateTaskBtn.textContent = td("btnValidateTask");
  el.createTaskBtn.textContent = td("btnCreateTask");
  el.refreshConfigVersionsBtn.textContent = td("btnRefreshConfigVersions");
  el.modelZooDefaultBtn.textContent = td("modelZooUseDefault");
  el.modelZooSelectAllBtn.textContent = td("modelZooSelectAll");
  el.modelZooClearBtn.textContent = td("modelZooClear");
  if (el.modelZooIndustrialBoostersBtn) {
    el.modelZooIndustrialBoostersBtn.textContent = td("modelZooIndustrialBoosters");
  }
  if (el.modelZooBoosterUpgradesBtn) {
    el.modelZooBoosterUpgradesBtn.textContent = td("modelZooBoosterUpgrades");
  }
  el.bootstrapBtn.textContent = td("btnBootstrap");
  el.proposeBtn.textContent = td("btnPropose");
  el.draftObservationsBtn.textContent = td("btnDraftObservations");
  el.submitObservationsBtn.textContent = td("btnSubmitObservations");
  el.downloadPendingCsvBtn.textContent = td("btnDownloadPendingCsv");
  el.downloadExperimentsCsvBtn.textContent = td("btnDownloadExperimentsCsv");
  el.downloadProjectLedgerCsvBtn.textContent = td("btnDownloadProjectLedgerCsv");
  el.downloadObservationTemplateCsvBtn.textContent = td("btnDownloadObservationTemplateCsv");
  el.importObservationFileBtn.textContent = td("btnImportObservationFile");
  el.confirmObservationImportBtn.textContent = td("btnConfirmObservationImport");
  document.querySelector(".toolbar-link").textContent = td("toolbarDemo");
  el.refreshDashboardBtn.textContent = td("toolbarRefresh");

  el.projectIdInput.placeholder = td("placeholderProjectId");
  el.projectNameInput.placeholder = td("placeholderProjectName");
  el.projectDescriptionInput.placeholder = td("placeholderProjectDescription");
  el.filterBatchNo.placeholder = td("placeholderFilterBatchNo");
  el.filterEquipmentId.placeholder = td("placeholderFilterEquipmentId");
  el.filterOperator.placeholder = td("placeholderFilterOperator");
  el.filterTag.placeholder = td("placeholderFilterTag");
  el.templateTaskIdInput.placeholder = td("placeholderTemplateTaskId");
  el.templateTaskNameInput.placeholder = td("placeholderTemplateTaskName");
  el.templateTargetYInput.placeholder = td("placeholderTemplateTargetY");
  el.taskConfigInput.placeholder = td("placeholderTaskConfig");
  el.observationInput.placeholder = td("placeholderObservation");

  el.templateSummary.textContent = td("templateSummary");
  setBuilderError(td("builderError"));
  setTaskValidationSummary(td("validationSummary"));
  setTaskCreateFeedback(td("taskCreateFeedback"));
  setActionFeedback(td("actionFeedback"));

  el.taskTitle.textContent = td("taskTitleEmpty");
  el.taskStatusText.textContent = td("taskStatusEmpty");
  el.taskSubtitle.textContent = td("taskSubtitleEmpty");
  el.dashboardLangZhBtn.textContent = "中文";
  el.dashboardLangEnBtn.textContent = "EN";
  el.dashboardLangZhBtn.classList.toggle("active", state.lang === "zh");
  el.dashboardLangEnBtn.classList.toggle("active", state.lang === "en");
}

function formatNumber(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "—";
  }
  return Number(value).toFixed(digits);
}

function formatDate(value) {
  if (!value) {
    return "—";
  }
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatEventMetaValue(value) {
  if (value === null || value === undefined || value === "") {
    return null;
  }
  if (Array.isArray(value)) {
    return value.join(", ");
  }
  if (typeof value === "object") {
    return JSON.stringify(value);
  }
  return String(value);
}

function buildEventChips(event) {
  const chips = [];
  if (event.run_id) {
    chips.push(["run", event.run_id.slice(0, 8)]);
  }
  if (event.iteration_index !== null && event.iteration_index !== undefined) {
    chips.push(["iter", event.iteration_index]);
  }
  Object.entries(event.metadata || {}).forEach(([key, value]) => {
    const formatted = formatEventMetaValue(value);
    if (formatted !== null) {
      chips.push([key, formatted]);
    }
  });
  return chips
    .slice(0, 5)
    .map(
      ([label, value]) =>
        `<span class="event-chip"><strong>${escapeHtml(label)}</strong>${escapeHtml(String(value))}</span>`
    )
    .join("");
}

async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return await response.json();
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.detail || `Request failed: ${response.status}`);
  }
  return payload;
}

function setActionFeedback(message, isError = false) {
  el.actionFeedback.textContent = message;
  el.actionFeedback.style.color = isError ? "var(--danger)" : "var(--muted)";
}

function setTaskCreateFeedback(message, isError = false) {
  el.taskCreateFeedback.textContent = message;
  el.taskCreateFeedback.style.color = isError ? "var(--danger)" : "var(--muted)";
}

function setTaskValidationSummary(message, isError = false) {
  el.taskValidationSummary.textContent = message;
  el.taskValidationSummary.style.color = isError ? "var(--danger)" : "var(--muted)";
}

function setTaskValidationPreview(markup = "") {
  el.taskValidationPreview.innerHTML = markup;
}

function setValidationErrors(errors = []) {
  state.validationErrors = Array.isArray(errors) ? errors : [];
}

function setBuilderError(message, isError = false) {
  el.builderError.textContent = message;
  el.builderError.style.color = isError ? "var(--danger)" : "var(--muted)";
}

function setTaskConfigEditor(payload) {
  el.taskConfigInput.value = JSON.stringify(payload, null, 2);
  setValidationErrors([]);
  setTaskValidationPreview("");
  renderGuidedBuilder(payload);
}

function parseTaskConfigEditor() {
  try {
    return JSON.parse(el.taskConfigInput.value);
  } catch (error) {
    return null;
  }
}

function syncGuidedBuilderFromJson() {
  const payload = parseTaskConfigEditor();
  if (!payload) {
    setValidationErrors([]);
    el.basicSettingsEditor.innerHTML = `<div class="empty-state">${escapeHtml(td("configEditorUnavailable"))}</div>`;
    el.variablesEditor.innerHTML = `<div class="empty-state">${escapeHtml(td("variablesWaiting"))}</div>`;
    el.constraintsEditor.innerHTML = `<div class="empty-state">${escapeHtml(td("constraintsWaiting"))}</div>`;
    el.defaultObservationEditor.innerHTML = `<div class="empty-state">${escapeHtml(
      state.lang === "zh" ? "等待有效默认观测定义。" : "Waiting for a valid default observation."
    )}</div>`;
    setTaskValidationPreview("");
    setBuilderError(td("builderJsonParseFailed"), true);
    return null;
  }
  renderGuidedBuilder(payload);
  setBuilderError(state.lang === "zh" ? "结构化编辑器已从当前 JSON 刷新。" : "Structured editor refreshed from current JSON.");
  return payload;
}

function mutateTaskConfigEditor(mutator) {
  const payload = parseTaskConfigEditor();
  if (!payload) {
    setBuilderError(
      state.lang === "zh" ? "当前 JSON 无法解析，先修复 JSON 再编辑结构化表单。" : "Current JSON cannot be parsed. Fix it before editing the structured form.",
      true
    );
    return;
  }
  mutator(payload);
  setTaskConfigEditor(payload);
  setBuilderError(state.lang === "zh" ? "结构化编辑已同步写回 JSON。" : "Structured edits have been synced back to JSON.");
}

function findValidationError(section, field, index = null) {
  return state.validationErrors.find((item) => {
    if (item.section !== section) {
      return false;
    }
    if (index !== null && item.index !== undefined && item.index !== index) {
      return false;
    }
    if (!item.field || item.field === section || item.field === "general") {
      return true;
    }
    return item.field === field;
  });
}

function downloadFromUrl(url) {
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "";
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
}

function getRunAckDetails(bundle) {
  const source = bundle?.acknowledgment || bundle || {};
  const run = source.run || {};
  const runMeta = run.metadata || {};
  const ackStatus = source.ack_status || run.ack_status || source.ackState || run.ackState || null;
  const acknowledged = Boolean(
    source.acknowledged ??
      run.acknowledged ??
      runMeta.acknowledged ??
      source.acknowledged_at ??
      run.acknowledged_at ??
      runMeta.acknowledged_at ??
      source.acknowledgedBy ??
      run.acknowledgedBy ??
      runMeta.acknowledged_by ??
      (ackStatus && ["acknowledged", "acked", "confirmed", "signed_off"].includes(String(ackStatus).toLowerCase()))
  );
  const actor =
    source.ack_actor ||
    run.ack_actor ||
    runMeta.acknowledged_by ||
    source.acknowledged_by ||
    run.acknowledged_by ||
    source.acknowledgedBy ||
    run.acknowledgedBy ||
    runMeta.acknowledgedBy ||
    "";
  const note = source.ack_note || run.ack_note || runMeta.acknowledgment_note || source.acknowledge_note || run.acknowledge_note || "";
  const acknowledgedAt =
    source.acknowledged_at || run.acknowledged_at || runMeta.acknowledged_at || source.acknowledgedAt || run.acknowledgedAt || "";
  const label = acknowledged ? (state.lang === "zh" ? "已签收" : "Acknowledged") : state.lang === "zh" ? "待签收" : "Awaiting ack";
  const detail = acknowledged
    ? [
        actor ? (state.lang === "zh" ? `签收人 ${actor}` : `By ${actor}`) : null,
        acknowledgedAt ? (state.lang === "zh" ? `时间 ${formatDate(acknowledgedAt)}` : `At ${formatDate(acknowledgedAt)}`) : null,
        note ? (state.lang === "zh" ? `备注 ${note}` : `Note ${note}`) : null,
      ]
        .filter(Boolean)
        .join(" · ") || (state.lang === "zh" ? "已确认" : "Confirmed")
    : state.lang === "zh"
      ? "尚未确认"
      : "Not acknowledged yet";
  return { acknowledged, actor, note, acknowledgedAt, label, detail, ackStatus };
}

function getRunHandoffDetails(bundle) {
  const runMeta = bundle?.run?.metadata || {};
  const source = bundle?.handoff || bundle?.dashboard?.handoff || bundle?.run?.handoff || runMeta.handoff || {};
  const handedOff = Boolean(
    source.handed_off ??
      source.completed ??
      source.done ??
      source.ready ??
      source.handoff_at ??
      source.handedOff ??
      source.handoffAt ??
      runMeta.handed_off ??
      runMeta.handoff_at
  );
  const actor = source.actor || source.handoff_actor || source.handed_off_by || source.handedOffBy || runMeta.handoff_actor || "";
  const note = source.note || source.handoff_note || source.handoffNote || runMeta.handoff_note || "";
  const handoffAt = source.handoff_at || source.handoffAt || runMeta.handoff_at || "";
  const label = handedOff ? (state.lang === "zh" ? "已交接" : "Handed off") : state.lang === "zh" ? "待交接" : "Awaiting handoff";
  const detail = handedOff
    ? [
        actor ? (state.lang === "zh" ? `交接人 ${actor}` : `By ${actor}`) : null,
        handoffAt ? (state.lang === "zh" ? `时间 ${formatDate(handoffAt)}` : `At ${formatDate(handoffAt)}`) : null,
        note ? (state.lang === "zh" ? `备注 ${note}` : `Note ${note}`) : null,
      ]
        .filter(Boolean)
        .join(" · ") || (state.lang === "zh" ? "已交接" : "Handed off")
    : state.lang === "zh"
      ? "等待签收后交接"
      : "Waiting for acknowledgment before handoff";
  return { handedOff, actor, note, handoffAt, label, detail };
}

function getRunPackageExportDetails(bundle) {
  const runMeta = bundle?.run?.metadata || {};
  const source = bundle?.package_export || bundle?.dashboard?.package_export || bundle?.run?.package_export || runMeta.package_export || {};
  const exported = Boolean(
    source.exported ?? source.generated ?? source.ready ?? source.downloaded ?? source.downloadable ?? runMeta.package_exported ?? false
  );
  const downloadable = Boolean(source.downloadable ?? source.can_download ?? source.exported ?? runMeta.package_downloadable ?? true);
  const exportedAt = source.exported_at || source.exportedAt || runMeta.package_exported_at || "";
  const exportCount = Number(source.export_count ?? source.exportCount ?? runMeta.package_export_count ?? 0);
  const delivered = Boolean(
    source.delivered ?? source.delivery_ready ?? source.delivered_at ?? source.deliveredAt ?? runMeta.package_delivered_at ?? false
  );
  const deliveredAt = source.delivered_at || source.deliveredAt || runMeta.package_delivered_at || "";
  const deliveryTarget = source.delivery_target || source.deliveryTarget || runMeta.package_delivery_target || "";
  const deliveryConnector = source.delivery_connector || source.deliveryConnector || runMeta.package_delivery_connector || "";
  const deliveryReceipt = source.delivery_receipt || source.deliveryReceipt || runMeta.package_delivery_receipt || {};
  const label = exported ? (state.lang === "zh" ? "已导出" : "Exported") : downloadable ? (state.lang === "zh" ? "可下载" : "Downloadable") : state.lang === "zh" ? "未生成" : "Not generated";
  const detail = exported
    ? [
        exportedAt ? (state.lang === "zh" ? `时间 ${formatDate(exportedAt)}` : `At ${formatDate(exportedAt)}`) : null,
        exportCount ? (state.lang === "zh" ? `次数 ${exportCount}` : `Count ${exportCount}`) : null,
        downloadable ? (state.lang === "zh" ? "ZIP 可下载" : "ZIP ready") : null,
      ]
        .filter(Boolean)
        .join(" · ") || (state.lang === "zh" ? "已导出" : "Exported")
    : downloadable
      ? state.lang === "zh"
        ? "可下载交付包"
        : "Package can be downloaded"
      : state.lang === "zh"
        ? "等待生成交付包"
        : "Waiting for package generation";
  return {
    exported,
    downloadable,
    exportedAt,
    exportCount,
    delivered,
    deliveredAt,
    deliveryTarget,
    deliveryConnector,
    deliveryReceipt,
    label,
    detail,
  };
}

function getRunObservationProgress(bundle) {
  const dashboard = bundle?.dashboard || {};
  const dashboardProgress = dashboard.observation_progress || bundle?.observation_progress || {};
  const checklistRows = Array.isArray(bundle?.checklist) ? bundle.checklist : [];
  const observedCount = Number(
    dashboardProgress.observed ??
      dashboard.observed_count ??
      bundle?.observed_count ??
      checklistRows.filter((row) => row.y_real !== null && row.y_real !== undefined).length
  );
  const pendingCount = Number(
    dashboardProgress.pending ??
      dashboard.pending_count ??
      bundle?.pending_count ??
      Math.max(checklistRows.length - observedCount, 0)
  );
  const totalCount = Number(dashboardProgress.total ?? dashboard.proposal_count ?? (observedCount + pendingCount) ?? checklistRows.length);
  const fallbackRatio = totalCount > 0 ? Math.max(0, Math.min(1, observedCount / totalCount)) : 0;
  const percent = Math.max(
    0,
    Math.min(100, Math.round(Number(dashboardProgress.percent ?? dashboard.progress_percent ?? Math.round(fallbackRatio * 100))))
  );
  const ratio = percent / 100;
  const label = totalCount > 0 ? `${observedCount}/${totalCount}` : "0/0";
  const detail = dashboard.label
    ? `${dashboard.label} · ${percent}% ${state.lang === "zh" ? "完成" : "complete"}`
    : `${percent}% ${state.lang === "zh" ? "完成" : "complete"}`;
  return { observedCount, pendingCount, totalCount, ratio, percent, label, detail };
}

function getRunCompletionSnapshot(bundle) {
  const ack = getRunAckDetails(bundle);
  const handoff = getRunHandoffDetails(bundle);
  const packageExport = getRunPackageExportDetails(bundle);
  const progress = getRunObservationProgress(bundle);
  return { ack, handoff, packageExport, progress, dashboard: bundle?.dashboard || {} };
}

function acknowledgeSelectedRun() {
  if (!state.selectedTaskId || !state.selectedRunId) {
    return Promise.resolve();
  }
  const actor = (state.selectedRunAckActor || "").trim();
  const note = (state.selectedRunAckNote || "").trim();
  setActionFeedback(state.lang === "zh" ? "正在签收运行..." : "Acknowledging run...");
  const payload = {};
  if (actor) {
    payload.actor = actor;
  }
  if (note) {
    payload.note = note;
  }
  return requestJson(
    `/tasks/${encodeURIComponent(state.selectedTaskId)}/runs/${encodeURIComponent(state.selectedRunId)}/acknowledge`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  ).then(() => loadRunBundle(state.selectedRunId).then(() => {
    setActionFeedback(state.lang === "zh" ? "运行已签收。" : "Run acknowledged.");
  }));
}

function handoffSelectedRun() {
  if (!state.selectedTaskId || !state.selectedRunId) {
    return Promise.resolve();
  }
  const actor = (state.selectedRunAckActor || "").trim();
  const note = (state.selectedRunAckNote || "").trim();
  setActionFeedback(state.lang === "zh" ? "正在交接运行..." : "Handing off run...");
  const payload = {};
  if (actor) {
    payload.actor = actor;
  }
  if (note) {
    payload.note = note;
  }
  return requestJson(
    `/tasks/${encodeURIComponent(state.selectedTaskId)}/runs/${encodeURIComponent(state.selectedRunId)}/handoff`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  ).then(() => loadRunBundle(state.selectedRunId).then(() => {
    setActionFeedback(state.lang === "zh" ? "运行已交接。" : "Run handed off.");
  }));
}

function deliverSelectedRunPackage() {
  if (!state.selectedTaskId || !state.selectedRunId) {
    return Promise.resolve();
  }
  const destination = (state.selectedRunDeliveryTarget || "").trim();
  if (!destination) {
    setActionFeedback(td("deliveryTargetRequired"), true);
    return Promise.resolve();
  }
  setActionFeedback(state.lang === "zh" ? "正在投递运行包..." : "Delivering run package...");
  const payload = { destination };
  if (el.observationPresetSelect.value) {
    payload.preset = el.observationPresetSelect.value;
  }
  return requestJson(
    `/tasks/${encodeURIComponent(state.selectedTaskId)}/runs/${encodeURIComponent(state.selectedRunId)}/deliver`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  ).then((result) =>
    loadRunBundle(state.selectedRunId).then(() => {
      setActionFeedback(
        state.lang === "zh"
          ? `运行包已投递到 ${result.delivery?.delivery_dir || destination}。`
          : `Run package delivered to ${result.delivery?.delivery_dir || destination}.`
      );
    })
  );
}

function syncSelectedRunDeliveryReceipt() {
  if (!state.selectedTaskId || !state.selectedRunId) {
    return Promise.resolve();
  }
  const destination = (state.selectedRunDeliveryTarget || "").trim();
  setActionFeedback(state.lang === "zh" ? "正在同步交付回执..." : "Syncing delivery receipt...");
  const payload = {};
  if (destination) {
    payload.destination = destination;
  }
  return requestJson(
    `/tasks/${encodeURIComponent(state.selectedTaskId)}/runs/${encodeURIComponent(state.selectedRunId)}/sync-delivery-receipt`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  ).then((result) =>
    loadRunBundle(state.selectedRunId).then(() => {
      setActionFeedback(
        state.lang === "zh"
          ? `交付回执已同步${result.package_export?.receipt_received_by ? `，接收人 ${result.package_export.receipt_received_by}` : ""}。`
          : `Delivery receipt synced${result.package_export?.receipt_received_by ? `, received by ${result.package_export.receipt_received_by}` : ""}.`
      );
    })
  );
}

function executeRecommendedRunAction() {
  if (!state.selectedTaskId || !state.selectedRunId) {
    return Promise.resolve();
  }
  const actor = (state.selectedRunAckActor || "").trim();
  const note = (state.selectedRunAckNote || "").trim();
  const payload = {};
  if (actor) {
    payload.actor = actor;
  }
  if (note) {
    payload.note = note;
  }
  if (state.selectedRunDeliveryTarget) {
    payload.delivery_target = state.selectedRunDeliveryTarget;
  }
  const url = new URL(
    `/tasks/${encodeURIComponent(state.selectedTaskId)}/runs/${encodeURIComponent(state.selectedRunId)}/execute-recommended-action`,
    window.location.origin
  );
  if (el.observationPresetSelect.value) {
    url.searchParams.set("preset", el.observationPresetSelect.value);
  }
  setActionFeedback(state.lang === "zh" ? "正在执行系统推荐动作..." : "Running the recommended system action...");
  const currentRunId = state.selectedRunId;
  return requestJson(url.toString(), {
    method: "POST",
    body: JSON.stringify(payload),
  }).then((response) => loadTaskData(state.selectedTaskId).then(() => {
    return loadRunBundle(currentRunId).then(() => {
      const label = response?.action?.label || response?.action?.action_id || (state.lang === "zh" ? "推荐动作" : "recommended action");
      setActionFeedback(state.lang === "zh" ? `${label} 已执行。` : `${label} executed.`);
    });
  }));
}

function executeRunPlaybook() {
  if (!state.selectedTaskId || !state.selectedRunId) {
    return Promise.resolve();
  }
  const actor = (state.selectedRunAckActor || "").trim();
  const note = (state.selectedRunAckNote || "").trim();
  const payload = { max_steps: 5 };
  if (actor) {
    payload.actor = actor;
  }
  if (note) {
    payload.note = note;
  }
  if (state.selectedRunDeliveryTarget) {
    payload.delivery_target = state.selectedRunDeliveryTarget;
  }
  const url = new URL(
    `/tasks/${encodeURIComponent(state.selectedTaskId)}/runs/${encodeURIComponent(state.selectedRunId)}/execute-playbook`,
    window.location.origin
  );
  if (el.observationPresetSelect.value) {
    url.searchParams.set("preset", el.observationPresetSelect.value);
  }
  setActionFeedback(state.lang === "zh" ? "正在连续执行运行编排链..." : "Executing the run playbook...");
  const currentRunId = state.selectedRunId;
  return requestJson(url.toString(), {
    method: "POST",
    body: JSON.stringify(payload),
  }).then((response) => loadTaskData(state.selectedTaskId).then(() => {
    return loadRunBundle(currentRunId).then(() => {
      setActionFeedback(
        state.lang === "zh"
          ? `运行编排链已执行 ${response?.step_count ?? 0} 步，停止原因: ${response?.stop_reason || "—"}`
          : `Run playbook executed ${response?.step_count ?? 0} steps. Stop reason: ${response?.stop_reason || "—"}`
      );
    });
  }));
}

function statusClass(status) {
  if (status === "succeeded") {
    return "success";
  }
  if (status === "stopped_budget") {
    return "danger";
  }
  return "";
}

async function loadTasks() {
  const url = new URL("/tasks", window.location.origin);
  if (state.selectedProjectId) {
    url.searchParams.set("project_id", state.selectedProjectId);
  }
  const payload = await fetchJson(url.toString());
  if (state.selectedProjectId) {
    const projectReportUrl = `/projects/${encodeURIComponent(state.selectedProjectId)}/report`;
    state.selectedProjectReport = await fetchJson(projectReportUrl);
    await loadProjectExperiments(state.selectedProjectId);
  } else {
    state.selectedProjectReport = null;
    state.projectExperiments = [];
  }
  state.tasks = payload.tasks || [];
  if (!el.taskConfigInput.value.trim()) {
    setTaskConfigEditor(getDefaultTaskTemplate());
  }
  if (state.selectedTaskId && !state.tasks.some((item) => item.task_id === state.selectedTaskId)) {
    state.selectedTaskId = state.tasks[0]?.task_id || null;
  }
  if (!state.selectedTaskId && state.tasks.length > 0) {
    state.selectedTaskId = state.tasks[0].task_id;
  }
  renderTaskDirectory();
  renderTaskSelect();
  if (state.selectedTaskId) {
    await loadTaskData(state.selectedTaskId);
  } else {
    renderEmptyDashboard();
  }
}

async function loadProjects() {
  const payload = await fetchJson("/projects");
  state.projects = payload.projects || [];
  if (!state.selectedProjectId && state.projects.length > 0) {
    state.selectedProjectId = state.projects[0].project_id;
  }
  if (state.selectedProjectId) {
    state.selectedProjectReport = await fetchJson(
      `/projects/${encodeURIComponent(state.selectedProjectId)}/report`
    );
    await loadProjectExperiments(state.selectedProjectId);
  } else {
    state.selectedProjectReport = null;
    state.projectExperiments = [];
  }
  renderProjectDirectory();
  renderProjectSelect();
}

async function loadProjectExperiments(projectId) {
  if (!projectId) {
    state.projectExperiments = [];
    return;
  }
  const experimentsUrl = new URL(`/projects/${encodeURIComponent(projectId)}/experiments`, window.location.origin);
  Object.entries(state.filters).forEach(([key, value]) => {
    if (value) {
      experimentsUrl.searchParams.set(key, value);
    }
  });
  const payload = await fetchJson(experimentsUrl.toString());
  state.projectExperiments = payload.experiments || [];
}

async function loadTemplates() {
  const payload = await fetchJson("/task-templates");
  state.templates = payload.templates || [];
  renderTemplateSelect();
}

async function loadModelCatalog() {
  try {
    const payload = await fetchJson("/system/models");
    state.modelCatalog = Array.isArray(payload.models) ? payload.models : [];
  } catch (error) {
    console.warn("Failed to load model catalog", error);
    state.modelCatalog = [];
  }
}

function getModelCatalog() {
  return Array.isArray(state.modelCatalog) ? state.modelCatalog : [];
}

function getModelCatalogNameSet() {
  return new Set(getModelCatalog().map((item) => item.name).filter(Boolean));
}

function getRecommendedModelZooNames(payload = state.recommendedModelZoo || {}) {
  const source = Array.isArray(payload.model_zoo) ? payload.model_zoo : state.recommendedModelZoo?.model_zoo;
  return Array.isArray(source)
    ? Array.from(new Set(source.map((item) => String(item).trim()).filter(Boolean)))
    : [];
}

function getIndustrialBoosterCatalog() {
  const catalog = getModelCatalog();
  const boosterOrder = ["gbr_200", "hist_gbr", "xgb_regressor", "lightgbm_regressor", "catboost_regressor"];
  return boosterOrder
    .map((name) => catalog.find((item) => item.name === name))
    .filter((item) => item && item.family === "boosting" && Boolean(item.available));
}

function getIndustrialBoosterNames() {
  return getIndustrialBoosterCatalog().map((item) => item.name);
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
    state.lang === "zh"
      ? `${available.join(" / ")} 已可用`
      : `${available.join(" / ")} are available`;
  if (!limited.length) {
    return `${availableLabel}。`;
  }
  const limitedLabel =
    state.lang === "zh"
      ? `${limited.join(" / ")} 仍需额外运行时支持`
      : `${limited.join(" / ")} still need extra runtime support`;
  return `${availableLabel}；${limitedLabel}。`;
}

function getSelectedIndustrialBoosterNames(payload = state.taskConfig || {}) {
  const selected = new Set(getModelZooSelection(payload));
  return getIndustrialBoosterNames().filter((name) => selected.has(name));
}

function getRecommendedIndustrialBoosterNames(payload = state.taskConfig || {}) {
  const recommended = new Set(getRecommendedModelZooNames());
  return getIndustrialBoosterNames().filter((name) => recommended.has(name));
}

function getIndustrialBoosterUpgradeNames(payload = state.taskConfig || {}) {
  const selected = new Set(getModelZooSelection(payload));
  return getIndustrialBoosterNames().filter((name) => !selected.has(name));
}

function getRecommendedModelZooSet(payload = state.taskConfig || {}) {
  return new Set(getRecommendedModelZooNames(payload));
}

function formatModelNameList(names, emptyLabel = "") {
  if (!Array.isArray(names) || !names.length) {
    return emptyLabel;
  }
  return names.map((name) => `<span class="pill subtle">${escapeHtml(name)}</span>`).join("");
}

function getModelFamilyLabel(family) {
  const normalized = String(family || "unknown").toLowerCase();
  const keyMap = {
    baseline: "modelZooFamilyBaseline",
    linear: "modelZooFamilyLinear",
    polynomial: "modelZooFamilyPolynomial",
    local: "modelZooFamilyLocal",
    kernel: "modelZooFamilyKernel",
    tree_ensemble: "modelZooFamilyTreeEnsemble",
    treeensemble: "modelZooFamilyTreeEnsemble",
    boosting: "modelZooFamilyBoosting",
  };
  return td(keyMap[normalized] || "modelZooFamilyUnknown");
}

function getSampleRegimeLabel(sampleRegime) {
  const normalized = String(sampleRegime || "unknown").toLowerCase();
  const keyMap = {
    tiny: state.lang === "zh" ? "极小样本" : "Tiny",
    tiny_to_small: state.lang === "zh" ? "极小到小样本" : "Tiny to small",
    small: state.lang === "zh" ? "小样本" : "Small",
    small_to_medium: state.lang === "zh" ? "小到中样本" : "Small to medium",
    medium: state.lang === "zh" ? "中样本" : "Medium",
    large: state.lang === "zh" ? "大样本" : "Large",
  };
  return keyMap[normalized] || (state.lang === "zh" ? "未知" : "Unknown");
}

function getUncertaintySourceLabel(source) {
  const normalized = String(source || "unknown").toLowerCase();
  const keyMap = {
    global_residual: state.lang === "zh" ? "全局残差" : "Global residual",
    residual_plus_distance: state.lang === "zh" ? "残差 + 距离" : "Residual + distance",
    tree_disagreement: state.lang === "zh" ? "树间分歧" : "Tree disagreement",
    neighbor_dispersion: state.lang === "zh" ? "邻域离散" : "Neighborhood dispersion",
    kernel_similarity: state.lang === "zh" ? "核相似度" : "Kernel similarity",
    posterior_std: state.lang === "zh" ? "后验标准差" : "Posterior standard deviation",
  };
  return keyMap[normalized] || (state.lang === "zh" ? "未知" : "Unknown");
}

function getModelZooStrategyLabel(stage) {
  const normalized = String(stage || "unknown").toLowerCase();
  const keyMap = {
    explicit_selection: state.lang === "zh" ? "显式指定模型池" : "Explicit model zoo",
    cold_start: state.lang === "zh" ? "冷启动小样本" : "Cold-start small data",
    early_signal: state.lang === "zh" ? "早期信号阶段" : "Early signal stage",
    growing_history: state.lang === "zh" ? "样本增长阶段" : "Growing history stage",
    rich_history: state.lang === "zh" ? "样本充足阶段" : "Rich-history stage",
  };
  return keyMap[normalized] || (state.lang === "zh" ? "默认策略" : "Default strategy");
}

function getModelZooStrategyRationale(stage) {
  const normalized = String(stage || "unknown").toLowerCase();
  const keyMap = {
    explicit_selection:
      state.lang === "zh"
        ? "当前任务已显式固定模型池。"
        : "This task explicitly pins the model zoo.",
    cold_start:
      state.lang === "zh"
        ? "优先保留低容量模型，并混入少量局部/核模型捕捉早期非线性信号。"
        : "Favor low-capacity surrogates first, with a small local/kernel mix for early nonlinear signals.",
    early_signal:
      state.lang === "zh"
        ? "在线性、局部和核方法之间保持跨家族组合，避免早期单模型偏差。"
        : "Keep a cross-family mix across linear, local, and kernel surrogates to reduce early bias.",
    growing_history:
      state.lang === "zh"
        ? "随着样本增长，引入更多非线性 surrogate，同时保持校准稳定性。"
        : "As evidence grows, bring in broader nonlinear surrogates while preserving calibration stability.",
    rich_history:
      state.lang === "zh"
        ? "样本量足够后纳入树集成和 boosting，以提高响应面表达能力。"
        : "Once data is rich enough, add tree ensembles and boosting for stronger response-surface capacity.",
  };
  return keyMap[normalized] || "";
}

function getDimensionBandLabel(band) {
  const normalized = String(band || "unknown").toLowerCase();
  const keyMap = {
    low: state.lang === "zh" ? "低维" : "Low-dimensional",
    medium: state.lang === "zh" ? "中维" : "Mid-dimensional",
    high: state.lang === "zh" ? "高维" : "High-dimensional",
    very_high: state.lang === "zh" ? "超高维" : "Very high-dimensional",
  };
  return keyMap[normalized] || (state.lang === "zh" ? "未知" : "Unknown");
}

function getResponseProfileLabel(profile) {
  const normalized = String(profile || "unknown").toLowerCase();
  const keyMap = {
    smooth: state.lang === "zh" ? "平滑型" : "Smooth",
    mixed: state.lang === "zh" ? "混合型" : "Mixed",
    rough_noisy: state.lang === "zh" ? "粗糙/高噪声型" : "Rough / noisy",
    unknown: state.lang === "zh" ? "未知" : "Unknown",
  };
  return keyMap[normalized] || (state.lang === "zh" ? "未知" : "Unknown");
}

function formatFamilyCounts(familyCounts) {
  if (!familyCounts || typeof familyCounts !== "object") {
    return "";
  }
  return Object.entries(familyCounts)
    .filter(([, count]) => Number(count) > 0)
    .map(([family, count]) => `${getModelFamilyLabel(family)}×${String(count)}`)
    .join(state.lang === "zh" ? "、" : ", ");
}

function formatRiskFlags(flags) {
  if (!Array.isArray(flags) || !flags.length) {
    return state.lang === "zh" ? "低风险" : "Low risk";
  }
  const labels = {
    low_hit_probability: state.lang === "zh" ? "命中概率低" : "Low hit probability",
    extrapolation: state.lang === "zh" ? "外推区域" : "Extrapolation",
    near_constraint: state.lang === "zh" ? "贴近约束边界" : "Near constraint",
    high_uncertainty: state.lang === "zh" ? "不确定性高" : "High uncertainty",
  };
  return flags.map((item) => labels[item] || item).join(state.lang === "zh" ? "、" : ", ");
}

function getSearchHealthLabel(status) {
  const value = status || "unknown";
  const zh = {
    healthy: "健康",
    thin_pool: "候选池偏薄",
    constraint_bottleneck: "约束瓶颈",
    selection_limited: "选择受限",
    failed: "失败",
    unknown: "未知",
  };
  const en = {
    healthy: "Healthy",
    thin_pool: "Thin pool",
    constraint_bottleneck: "Constraint bottleneck",
    selection_limited: "Selection limited",
    failed: "Failed",
    unknown: "Unknown",
  };
  return state.lang === "zh" ? zh[value] || zh.unknown : en[value] || en.unknown;
}

function getRoleBalanceLabel(status) {
  const value = status || "unknown";
  const zh = {
    monolithic: "单一偏置",
    mixed: "混合构成",
    well_balanced: "均衡构成",
    unknown: "未知",
  };
  const en = {
    monolithic: "Concentrated",
    mixed: "Mixed composition",
    well_balanced: "Balanced composition",
    unknown: "Unknown",
  };
  return state.lang === "zh" ? zh[value] || zh.unknown : en[value] || en.unknown;
}

function getSearchRecoveryLabel(action) {
  const value = action || "continue_current_strategy";
  const zh = {
    continue_current_strategy: "继续当前策略",
    review_search_strategy: "检查搜索策略",
    review_model_calibration: "检查模型校准",
    increase_candidate_pool: "扩大候选池",
    inspect_constraints_or_expand_domain: "检查约束或放宽可行域",
    increase_exploration_or_batch_diversity: "提高探索或批次多样性",
    fallback_to_bootstrap_or_manual_review: "回退补样或人工复核",
  };
  const en = {
    continue_current_strategy: "Continue current strategy",
    review_search_strategy: "Review search strategy",
    review_model_calibration: "Review model calibration",
    increase_candidate_pool: "Increase candidate pool",
    inspect_constraints_or_expand_domain: "Inspect constraints or widen feasible region",
    increase_exploration_or_batch_diversity: "Increase exploration or batch diversity",
    fallback_to_bootstrap_or_manual_review: "Fallback to bootstrap or manual review",
  };
  return state.lang === "zh" ? zh[value] || zh.continue_current_strategy : en[value] || en.continue_current_strategy;
}

function getCalibrationStatusLabel(status) {
  const value = status || "mixed";
  const zh = {
    well_calibrated: "校准良好",
    underconfident: "偏保守",
    overconfident: "偏激进",
    mixed: "混合",
  };
  const en = {
    well_calibrated: "Well calibrated",
    underconfident: "Underconfident",
    overconfident: "Overconfident",
    mixed: "Mixed",
  };
  return state.lang === "zh" ? zh[value] || zh.mixed : en[value] || en.mixed;
}

function getTrendDirectionLabel(direction) {
  const value = direction || "stable";
  const zh = {
    improving: "改善",
    worsening: "恶化",
    stable: "稳定",
  };
  const en = {
    improving: "Improving",
    worsening: "Worsening",
    stable: "Stable",
  };
  return state.lang === "zh" ? zh[value] || zh.stable : en[value] || en.stable;
}

function getSearchModeLabel(mode) {
  const value = mode || "balanced";
  const zh = {
    balanced: "平衡",
    exploit_heavy: "偏利用",
    explore_heavy: "偏探索",
  };
  const en = {
    balanced: "Balanced",
    exploit_heavy: "Exploit-heavy",
    explore_heavy: "Explore-heavy",
  };
  return state.lang === "zh" ? zh[value] || zh.balanced : en[value] || en.balanced;
}

function getBatchQualityLabel(quality) {
  const value = quality || "acceptable";
  const zh = {
    strong: "强",
    acceptable: "可接受",
    fragile: "脆弱",
  };
  const en = {
    strong: "Strong",
    acceptable: "Acceptable",
    fragile: "Fragile",
  };
  return state.lang === "zh" ? zh[value] || zh.acceptable : en[value] || en.acceptable;
}

function formatRoleCounts(roleCounts) {
  if (!roleCounts || typeof roleCounts !== "object") {
    return "";
  }
  return Object.entries(roleCounts)
    .filter(([, count]) => Number(count) > 0)
    .sort((left, right) => Number(right[1]) - Number(left[1]))
    .map(([role, count]) => `${role}×${String(count)}`)
    .join(state.lang === "zh" ? "、" : ", ");
}

function formatRoleGap(roleGap) {
  if (!roleGap || typeof roleGap !== "object") {
    return "";
  }
  return Object.entries(roleGap)
    .filter(([, count]) => Number(count) > 0)
    .sort((left, right) => Number(right[1]) - Number(left[1]))
    .map(([role, count]) => `${role}×${String(count)}`)
    .join(state.lang === "zh" ? "、" : ", ");
}

function buildObjectiveSummaryShell(objectiveSummary, fallbackPayload = state.taskConfig || {}) {
  const fallbackObjectives = Array.isArray(fallbackPayload.objectives) && fallbackPayload.objectives.length
    ? fallbackPayload.objectives.map((item) => ({
        name: item.name || "objective",
        target_y: Number(item.target_y),
        tolerance: Number(item.tolerance),
        weight: Number(item.weight ?? 1),
      }))
    : [
        {
          name: "primary_target",
          target_y: Number(fallbackPayload.target_y ?? 0),
          tolerance: Number(fallbackPayload.tolerance ?? 0),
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
      ? state.lang === "zh"
        ? "多目标配置"
        : "Multi-target setup"
      : state.lang === "zh"
        ? "单目标配置"
        : "Single-target setup";
  const objectiveRows = normalized.objectives
    .slice(0, 4)
    .map(
      (item) =>
        `<div class="tiny-note">${escapeHtml(
          `${item.name || "objective"} · ${state.lang === "zh" ? "目标" : "target"} ${formatNumber(
            item.target_y
          )} · ${state.lang === "zh" ? "容差" : "tolerance"} ${formatNumber(item.tolerance)} · ${state.lang === "zh" ? "权重" : "weight"} ${formatNumber(
            item.weight ?? 1,
            2
          )}`
        )}</div>`
    )
    .join("");
  return `
    <div class="checklist-summary">
      <strong>${escapeHtml(state.lang === "zh" ? "目标配置" : "Objective setup")}</strong>
      <div class="checklist-meta-row">
        <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "模式" : "Mode")}</strong>${escapeHtml(modeLabel)}</span>
        <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "数量" : "Count")}</strong>${escapeHtml(
          String(normalized.objective_count ?? normalized.objectives.length ?? 1)
        )}</span>
      </div>
      ${objectiveRows}
    </div>
  `;
}

function getModelDescription(item) {
  if (state.lang !== "zh") {
    return item.description || "";
  }
  const name = String(item?.name || "");
  if (name === "mean_baseline") {
    return "用于建立最低比较基线的常数均值模型。";
  }
  if (name === "linear") {
    return "适合主导线性趋势的普通最小二乘模型。";
  }
  if (name.startsWith("ridge_alpha_")) {
    const alpha = name.split("ridge_alpha_")[1];
    return `带正则化的线性模型，alpha=${alpha}。`;
  }
  if (name === "huber_linear") {
    return "Huber 线性回归，适合有异常值或测量噪声的场景。";
  }
  if (name === "elastic_net_0.1") {
    return "Elastic Net 回归，适合中等维度、带稀疏性的噪声任务。";
  }
  if (name.startsWith("poly2_alpha_")) {
    const alpha = name.split("poly2_alpha_")[1];
    return `二阶多项式代理模型，alpha=${alpha}。`;
  }
  if (name.startsWith("knn_")) {
    const neighbors = name.split("knn_")[1];
    return `K 近邻局部平均模型，邻居数 ${neighbors}。`;
  }
  if (name.startsWith("idw_power_")) {
    const power = name.split("idw_power_")[1];
    return `反距离加权插值模型，幂次 ${power}。`;
  }
  if (name.startsWith("rbf_ls_")) {
    const lengthScale = name.split("rbf_ls_")[1];
    return `RBF 核回归，长度尺度 ${lengthScale}。`;
  }
  if (name.startsWith("laplacian_ls_")) {
    const lengthScale = name.split("laplacian_ls_")[1];
    return `Laplacian 核回归，长度尺度 ${lengthScale}。`;
  }
  if (name.startsWith("local_linear_bw_")) {
    const bandwidth = name.split("local_linear_bw_")[1];
    return `局部加权线性回归，带宽 ${bandwidth}。`;
  }
  if (name === "rf_64") {
    return "随机森林代理模型，可用树间分歧估计不确定性。";
  }
  if (name === "extra_trees_64") {
    return "极端随机树代理模型，探索性更强。";
  }
  if (name === "gbr_200") {
    return "梯度提升回归，用于更平滑的非线性响应面。";
  }
  if (name === "hist_gbr") {
    return "直方图梯度提升回归，用于更强的分段非线性拟合。";
  }
  if (name === "xgb_regressor") {
    return "XGBoost 回归器，适合更复杂的表格型非线性关系。";
  }
  if (name === "lightgbm_regressor") {
    return "LightGBM 回归器，适合较大候选池上的高效 boosting 拟合。";
  }
  if (name === "catboost_regressor") {
    return "CatBoost 回归器，适合噪声较强的表格型工业数据。";
  }
  if (name === "bayesian_ridge") {
    return "贝叶斯岭回归，可直接提供后验标准差。";
  }
  if (name === "ard_regression") {
    return "ARD 回归，可自动稀疏化相关特征并提供后验标准差。";
  }
  if (name === "gpr_rbf") {
    return "高斯过程回归，适合小样本下的平滑非线性响应面。";
  }
  if (name === "gpr_matern") {
    return "Matern 核高斯过程，更适合较粗糙的非线性响应面。";
  }
  return item?.description || "";
}

function isModelRecommendedNow(name, payload = state.taskConfig || {}) {
  return getRecommendedModelZooSet(payload).has(name);
}

function getModelZooSelection(payload = state.taskConfig || {}) {
  return Array.isArray(payload.model_zoo)
    ? payload.model_zoo.map((item) => String(item).trim()).filter(Boolean)
    : [];
}

function getEffectiveTaskModelZooSelection(payload = state.taskConfig || {}) {
  const explicit = getModelZooSelection(payload);
  if (explicit.length) {
    return explicit;
  }
  return Array.isArray(state.recommendedModelZoo?.model_zoo) ? state.recommendedModelZoo.model_zoo : [];
}

function buildModelZooSummaryMarkup(payload = state.taskConfig || {}) {
  const catalog = getModelCatalog();
  const catalogNames = new Set(catalog.map((item) => item.name));
  const selected = getModelZooSelection(payload);
  const selectedKnown = selected.filter((name) => catalogNames.has(name));
  const selectedUnknown = selected.filter((name) => !catalogNames.has(name));
  const boosterAvailable = getIndustrialBoosterNames();
  const boosterSelected = getSelectedIndustrialBoosterNames(payload);
  const boosterRecommended = getRecommendedIndustrialBoosterNames(payload);
  const boosterUpgrades = getIndustrialBoosterUpgradeNames(payload);
  const chips = [];
  const fallbackText = selected.length
    ? td("modelZooSummarySelected", { count: selected.length })
    : td("modelZooSummaryEmpty");

  if (!selected.length) {
    return `
      <div class="summary-head">
        <strong>${escapeHtml(td("modelZooLabel"))}</strong>
        <span class="tiny-note">${escapeHtml(td("modelZooDefaultPoolHint"))}</span>
      </div>
      <div class="tiny-note">${escapeHtml(fallbackText)}</div>
      ${
        getIndustrialBoostingAvailabilityNote()
          ? `<div class="tiny-note"><strong>${escapeHtml(state.lang === "zh" ? "提升树状态" : "Boosting status")}</strong> ${escapeHtml(
              getIndustrialBoostingAvailabilityNote()
            )}</div>`
          : ""
      }
    `;
  }

  selectedKnown.slice(0, 8).forEach((name) => chips.push(`<span class="pill">${escapeHtml(name)}</span>`));
  selectedUnknown.slice(0, 4).forEach((name) => chips.push(`<span class="pill ghost">${escapeHtml(name)}</span>`));

  const boosterRows = [];
  if (!boosterAvailable.length) {
    boosterRows.push(
      `
        <div class="model-zoo-diff-block">
          <strong>${escapeHtml(state.lang === "zh" ? "提升树预设" : "Boosting preset")}</strong>
          <div class="tiny-note">${escapeHtml(state.lang === "zh" ? "当前没有可用的提升树模型。" : "No boosting models are currently available.")}</div>
        </div>
      `
    );
  } else {
    boosterRows.push(
      `
        <div class="model-zoo-diff-block">
          <strong>${escapeHtml(state.lang === "zh" ? "提升树预设" : "Boosting preset")}</strong>
          <div class="model-zoo-chip-row">
            ${formatModelNameList(boosterAvailable)}
          </div>
        </div>
      `,
      `
        <div class="model-zoo-diff-block">
          <strong>${escapeHtml(state.lang === "zh" ? "当前已选提升树模型" : "Current boosting models")}</strong>
          <div class="model-zoo-chip-row">
            ${formatModelNameList(
              boosterSelected,
              state.lang === "zh" ? "当前模型池尚未包含提升树模型" : "No boosting models selected yet"
            )}
          </div>
        </div>
      `
    );

    if (boosterRecommended.length) {
      boosterRows.push(
        `
          <div class="model-zoo-diff-block">
            <strong>${escapeHtml(state.lang === "zh" ? "建议补充模型" : "Recommended models")}</strong>
            <div class="model-zoo-chip-row">
              ${formatModelNameList(boosterRecommended)}
            </div>
          </div>
        `
      );
    }

    if (boosterUpgrades.length) {
      boosterRows.push(
        `
          <div class="model-zoo-diff-block">
            <strong>${escapeHtml(state.lang === "zh" ? "新增可用模型" : "Newly available models")}</strong>
            <div class="model-zoo-chip-row">
              ${formatModelNameList(boosterUpgrades)}
            </div>
          </div>
        `
      );
    }
  }

  return `
    <div class="summary-head">
      <strong>${escapeHtml(td("modelZooLabel"))}</strong>
      <span class="tiny-note">${escapeHtml(td("modelZooSummarySelected", { count: selected.length }))}</span>
    </div>
    <div class="model-zoo-chip-row">
      ${chips.join("")}
    </div>
    ${
      selectedUnknown.length
        ? `<div class="tiny-note">${escapeHtml(
            state.lang === "zh"
              ? `包含 ${selectedUnknown.length} 个当前目录外的模型名称。`
              : `${selectedUnknown.length} model names are outside the current catalog.`
          )}</div>`
        : ""
    }
    <div class="model-zoo-diff-grid">
      ${boosterRows.join("")}
    </div>
    ${
      getIndustrialBoostingAvailabilityNote()
        ? `<div class="tiny-note"><strong>${escapeHtml(state.lang === "zh" ? "提升树状态" : "Boosting status")}</strong> ${escapeHtml(
            getIndustrialBoostingAvailabilityNote()
          )}</div>`
        : ""
    }
  `;
}

function buildModelCatalogMarkup(payload = state.taskConfig || {}) {
  const catalog = getModelCatalog();
  const selected = new Set(getModelZooSelection(payload));
  const recommended = getRecommendedModelZooSet(payload);
  if (!catalog.length) {
    return `<div class="empty-state">${escapeHtml(
      state.lang === "zh" ? "模型目录暂不可用。" : "The model catalog is not available yet."
    )}</div>`;
  }
  const grouped = catalog.reduce((groups, item) => {
    const family = String(item.family || "unknown");
    if (!groups[family]) {
      groups[family] = [];
    }
    groups[family].push(item);
    return groups;
  }, {});
  const familyOrder = ["baseline", "linear", "polynomial", "local", "kernel", "tree_ensemble", "boosting", "unknown"];
  const familySections = familyOrder
    .filter((family) => Array.isArray(grouped[family]) && grouped[family].length)
    .map((family) => {
      const items = grouped[family]
        .slice()
        .sort((left, right) => Number(right.default_enabled) - Number(left.default_enabled) || left.name.localeCompare(right.name));
      return `
        <div class="catalog-family-block">
          <div class="catalog-family-head">
            <strong>${escapeHtml(getModelFamilyLabel(family))}</strong>
            <span class="tiny-note">${escapeHtml(String(items.length))}</span>
          </div>
          ${
            family === "boosting" && getIndustrialBoostingAvailabilityNote()
              ? `<div class="tiny-note catalog-family-note"><strong>${escapeHtml(
                  state.lang === "zh" ? "当前可用性" : "Current availability"
                )}</strong> ${escapeHtml(getIndustrialBoostingAvailabilityNote())}</div>`
              : ""
          }
          <div class="catalog-card-grid">
            ${items
              .map((item) => {
                const available = Boolean(item.available);
                const checked = selected.has(item.name);
                const recommendedNow = recommended.has(item.name);
                const itemClass = [
                  "catalog-card",
                  available ? "" : " disabled",
                  checked ? " active" : "",
                ]
                  .filter(Boolean)
                  .join(" ");
                return `
                  <label class="${itemClass}">
                    <div class="catalog-card-head">
                      <div>
                        <strong>${escapeHtml(item.name)}</strong>
                        <div class="tiny-note">${escapeHtml(getModelFamilyLabel(item.family))}</div>
                      </div>
                      <input
                        type="checkbox"
                        ${checked ? "checked" : ""}
                        ${available ? "" : "disabled"}
                        data-editor-section="model-zoo"
                        data-field="selected"
                        data-model-name="${escapeHtml(item.name)}"
                        data-model-available="${available ? "1" : "0"}"
                      />
                    </div>
                    <div class="catalog-badge-row">
                      <span class="catalog-badge ${available ? "success" : "danger"}">${escapeHtml(
                        available ? td("modelZooAvailable") : td("modelZooUnavailable")
                      )}</span>
                      ${item.default_enabled ? `<span class="catalog-badge">${escapeHtml(td("modelZooDefaultEnabled"))}</span>` : ""}
                      ${recommendedNow ? `<span class="catalog-badge primary">${escapeHtml(td("modelZooRecommendedNow"))}</span>` : ""}
                      ${
                        item.optional_dependency
                          ? `<span class="catalog-badge">${escapeHtml(
                              td("modelZooOptionalDependency", { dependency: item.optional_dependency })
                          )}</span>`
                          : ""
                      }
                    </div>
                    <div class="catalog-meta">
                      <div class="catalog-meta-line">
                        <span class="catalog-meta-label">${escapeHtml(td("modelZooSampleRegime"))}</span>
                        <span class="catalog-meta-value">${escapeHtml(getSampleRegimeLabel(item.sample_regime))}</span>
                      </div>
                      <div class="catalog-meta-line">
                        <span class="catalog-meta-label">${escapeHtml(td("modelZooUncertaintySource"))}</span>
                        <span class="catalog-meta-value">${escapeHtml(getUncertaintySourceLabel(item.uncertainty_source))}</span>
                      </div>
                    </div>
                    ${getModelDescription(item) ? `<div class="catalog-description">${escapeHtml(getModelDescription(item))}</div>` : ""}
                  </label>
                `;
              })
              .join("")}
          </div>
        </div>
      `;
    })
    .join("");
  return `
    <div class="summary-head">
      <strong>${escapeHtml(td("modelZooCatalogTitle"))}</strong>
      <span class="tiny-note">${escapeHtml(td("modelZooCatalogSubtitle"))}</span>
    </div>
    ${familySections}
  `;
}

function renderModelZooEditor(payload) {
  if (!el.modelZooEditor || !el.modelZooSummary) {
    return;
  }
  el.modelZooSummary.innerHTML = buildModelZooSummaryMarkup(payload);
  const catalog = getModelCatalog();
  if (!catalog.length) {
    el.modelZooEditor.innerHTML = `<div class="empty-state">${escapeHtml(
      state.lang === "zh" ? "模型目录暂不可用，模型池只能通过 JSON 编辑。" : "The model catalog is unavailable; edit the model zoo in JSON."
    )}</div>`;
    return;
  }
  const selected = new Set(getModelZooSelection(payload));
  const catalogNames = new Set(catalog.map((item) => item.name));
  const rows = catalog
    .map((item) => {
      const available = Boolean(item.available);
      const checked = selected.has(item.name);
      return `
        <label class="model-zoo-choice${available ? "" : " disabled"}${checked ? " active" : ""}">
          <input
            type="checkbox"
            ${checked ? "checked" : ""}
            ${available ? "" : "disabled"}
            data-editor-section="model-zoo"
            data-field="selected"
            data-model-name="${escapeHtml(item.name)}"
            data-model-available="${available ? "1" : "0"}"
          />
          <span class="model-zoo-choice-main">
            <strong>${escapeHtml(item.name)}</strong>
            <span class="tiny-note">${escapeHtml(getModelFamilyLabel(item.family))}</span>
            ${getModelDescription(item) ? `<span class="model-zoo-choice-description">${escapeHtml(getModelDescription(item))}</span>` : ""}
            <span class="model-zoo-choice-meta">
              ${escapeHtml(td("modelZooSampleRegime"))}: ${escapeHtml(getSampleRegimeLabel(item.sample_regime))}
              · ${escapeHtml(td("modelZooUncertaintySource"))}: ${escapeHtml(getUncertaintySourceLabel(item.uncertainty_source))}
            </span>
          </span>
          <span class="model-zoo-choice-state ${available ? "success" : "danger"}">${escapeHtml(
            available ? td("modelZooAvailable") : td("modelZooUnavailable")
          )}</span>
        </label>
      `;
    })
    .join("");
  const unknownSelected = getModelZooSelection(payload).filter((name) => !catalogNames.has(name));
  el.modelZooEditor.innerHTML = `
    <div class="guided-card model-zoo-card">
      <div class="tiny-note">${escapeHtml(td("modelZooDefaultPoolHint"))}</div>
      <div class="model-zoo-grid">
        ${rows}
      </div>
      ${
        unknownSelected.length
          ? `<div class="validation-card warning model-zoo-warning">
              <strong>${escapeHtml(state.lang === "zh" ? "当前任务包含目录外模型" : "Current task includes out-of-catalog models")}</strong>
              <div>${escapeHtml(unknownSelected.join(", "))}</div>
            </div>`
          : ""
      }
    </div>
  `;
}

function renderModelCatalogPanel(payload = state.taskConfig || {}) {
  if (!el.modelCatalogPanel) {
    return;
  }
  el.modelCatalogPanel.innerHTML = buildModelCatalogMarkup(payload);
}

function syncModelZooSelection(payload, selectedNames, preserveUnknown = true) {
  const catalogNames = getModelCatalogNameSet();
  const currentUnknown = preserveUnknown
    ? getModelZooSelection(payload).filter((name) => !catalogNames.has(name))
    : [];
  const uniqueSelected = Array.from(new Set(selectedNames.filter(Boolean)));
  payload.model_zoo = [...currentUnknown, ...uniqueSelected];
}

function renderModelZooWorkspacePanels(payload = state.taskConfig || null) {
  const boosterAvailable = getIndustrialBoosterNames();
  const boosterUpgrades = payload ? getIndustrialBoosterUpgradeNames(payload) : [];
  if (el.modelZooIndustrialBoostersBtn) {
    el.modelZooIndustrialBoostersBtn.disabled = !boosterAvailable.length;
    el.modelZooIndustrialBoostersBtn.title = boosterAvailable.length
      ? td("modelZooIndustrialBoosters")
      : state.lang === "zh"
        ? "当前没有可用的提升树模型。"
        : "No boosting models are currently available.";
  }
  if (el.modelZooBoosterUpgradesBtn) {
    el.modelZooBoosterUpgradesBtn.disabled = !boosterUpgrades.length;
    el.modelZooBoosterUpgradesBtn.title = boosterUpgrades.length
      ? td("modelZooBoosterUpgrades")
      : state.lang === "zh"
        ? "当前任务已经包含所有可用模型。"
        : "The task already includes all available boosting models.";
  }
  if (el.taskModelZooSummary) {
    if (payload) {
      const catalog = getModelCatalog();
      const selected = getEffectiveTaskModelZooSelection(payload);
      const selectedKnown = selected.filter((name) => catalog.some((item) => item.name === name));
      const selectedUnknown = selected.filter((name) => !catalog.some((item) => item.name === name));
      const summaryChips = [];
      selectedKnown.slice(0, 6).forEach((name) => {
        summaryChips.push(`<span class="pill">${escapeHtml(name)}</span>`);
      });
      selectedUnknown.slice(0, 4).forEach((name) => {
        summaryChips.push(`<span class="pill ghost">${escapeHtml(name)}</span>`);
      });
      const detailRows = selectedKnown
        .slice(0, 4)
        .map((name) => catalog.find((item) => item.name === name))
        .filter(Boolean)
        .map(
          (item) => `
          <div class="model-zoo-detail-row">
            <div class="model-zoo-detail-main">
              <strong>${escapeHtml(item.name)}</strong>
              <span class="tiny-note">${escapeHtml(getModelFamilyLabel(item.family))}</span>
            </div>
            <div class="model-zoo-detail-meta">
              <span class="pill subtle">${escapeHtml(td("modelZooSampleRegime"))}: ${escapeHtml(getSampleRegimeLabel(item.sample_regime))}</span>
              <span class="pill subtle">${escapeHtml(td("modelZooUncertaintySource"))}: ${escapeHtml(getUncertaintySourceLabel(item.uncertainty_source))}</span>
            </div>
          </div>
        `
        );
      el.taskModelZooSummary.innerHTML = `
        <div class="summary-head">
          <strong>${escapeHtml(td("modelZooLabel"))}</strong>
          <span class="tiny-note">${escapeHtml(
            selected.length
              ? td("modelZooSummarySelected", { count: selected.length })
              : td("modelZooSummaryEmpty")
          )}</span>
        </div>
        ${
          getIndustrialBoostingAvailabilityNote()
            ? `<div class="tiny-note"><strong>${escapeHtml(state.lang === "zh" ? "提升树状态" : "Boosting status")}</strong> ${escapeHtml(
                getIndustrialBoostingAvailabilityNote()
              )}</div>`
            : ""
        }
        <div class="model-zoo-chip-row">
          ${
            summaryChips.length
              ? summaryChips.join("")
              : `<span class="pill subtle">${escapeHtml(td("modelZooDefaultPoolHint"))}</span>`
          }
        </div>
        ${
          !getModelZooSelection(payload).length && selected.length
            ? `<div class="tiny-note">${escapeHtml(td("modelZooDefaultPoolHint"))}</div>`
            : ""
        }
        ${
          state.recommendedModelZoo?.strategy
            ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooStrategyLabel"))}</strong> ${escapeHtml(
                getModelZooStrategyLabel(state.recommendedModelZoo.strategy.stage)
              )}${
                getModelZooStrategyRationale(state.recommendedModelZoo.strategy.stage)
                  ? ` · ${escapeHtml(getModelZooStrategyRationale(state.recommendedModelZoo.strategy.stage))}`
                  : ""
              }</div>`
            : ""
        }
        ${
          state.recommendedModelZoo?.dimension_band
            ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooDimensionBandLabel"))}</strong> ${escapeHtml(
                getDimensionBandLabel(state.recommendedModelZoo.dimension_band)
              )} · d=${escapeHtml(String(state.recommendedModelZoo.dimension || "—"))} · n=${escapeHtml(
                String(state.recommendedModelZoo.history_size || 0)
              )}</div>`
            : ""
        }
        ${
          state.recommendedModelZoo?.response_profile
            ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooResponseProfileLabel"))}</strong> ${escapeHtml(
                getResponseProfileLabel(state.recommendedModelZoo.response_profile)
              )}</div>`
            : ""
        }
        ${
          state.recommendedModelZoo?.strategy?.diagnostics?.family_counts
            ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooFamilyCoverageLabel"))}</strong> ${escapeHtml(
                formatFamilyCounts(state.recommendedModelZoo.strategy.diagnostics.family_counts)
              )}</div>`
            : ""
        }
        ${
          state.recommendedModelZoo?.strategy?.diagnostics?.suppressed_groups?.length
            ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooSuppressedLabel"))}</strong> ${escapeHtml(
                state.recommendedModelZoo.strategy.diagnostics.suppressed_groups.join(" · ")
              )}</div>`
            : ""
        }
        ${
          state.recommendedModelZoo?.strategy?.diagnostics?.unavailable_optional_dependencies?.length
            ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooUnavailableDepsLabel"))}</strong> ${escapeHtml(
                state.recommendedModelZoo.strategy.diagnostics.unavailable_optional_dependencies.join(", ")
              )}</div>`
            : ""
        }
        ${
          boosterAvailable.length
            ? `<div class="tiny-note"><strong>${escapeHtml(
                state.lang === "zh" ? "提升树模型" : "Boosting models"
              )}</strong> ${escapeHtml(
                state.lang === "zh"
                  ? `当前可用 ${boosterAvailable.length} 个 · 新增可用 ${boosterUpgrades.length} 个`
                  : `${boosterAvailable.length} available · ${boosterUpgrades.length} new upgrade${boosterUpgrades.length === 1 ? "" : "s"}`
              )}</div>`
            : `<div class="tiny-note">${escapeHtml(
                state.lang === "zh" ? "当前没有可用的提升树模型。" : "No boosting models are currently available."
              )}</div>`
        }
        ${
          detailRows.length
            ? `<div class="model-zoo-detail-list">${detailRows.join("")}</div>`
            : ""
        }
      `;
    } else {
      el.taskModelZooSummary.innerHTML = `
        <div class="summary-head">
          <strong>${escapeHtml(td("modelZooLabel"))}</strong>
        </div>
        <div class="empty-state">${escapeHtml(td("modelZooWorkspaceEmpty"))}</div>
      `;
    }
  }
  renderModelCatalogPanel(payload || {});
}

function renderTemplateSelect() {
  if (!el.taskTemplateSelect) {
    return;
  }
  el.taskTemplateSelect.innerHTML = "";
  if (!state.templates.length) {
    const option = document.createElement("option");
    option.value = "";
    option.textContent = td("placeholderNoTemplates");
    el.taskTemplateSelect.appendChild(option);
    return;
  }
  state.templates.forEach((template, index) => {
    const option = document.createElement("option");
    option.value = template.template_id;
    option.textContent = `${template.template_name} · ${template.domain}`;
    option.selected = index === 0;
    el.taskTemplateSelect.appendChild(option);
  });
  renderTemplateSummary();
}

function renderTemplateSummary() {
  const selected = state.templates.find((item) => item.template_id === el.taskTemplateSelect.value) || state.templates[0];
  if (!selected) {
    el.templateSummary.textContent = td("templateSummaryFallback");
    return;
  }
  const parameterNames = (selected.parameters || []).map((item) => item.name).join(", ") || td("templateParamNone");
  el.templateSummary.textContent = td("templateSummaryDetail", {
    description: selected.description,
    variableCount: selected.variable_count,
    batchSize: selected.batch_size,
    initialSamples: selected.initial_samples,
    parameterNames,
  });
}

function renderGuidedBuilder(payload) {
  const variables = Array.isArray(payload.variables) ? payload.variables : [];
  const constraints = Array.isArray(payload.constraints) ? payload.constraints : [];
  const defaults = payload.metadata?.default_observation || {};

  el.basicSettingsEditor.innerHTML = `
    <div class="guided-card">
      <div class="builder-subhead">
        <span>${escapeHtml(td("builderBasicSettings"))}</span>
      </div>
      <div class="guided-grid">
        ${renderGuidedField("project_id", td("builderProjectId"), payload.project_id ?? state.selectedProjectId ?? "default", "basic", "text")}
        ${renderGuidedField("task_id", td("builderTaskId"), payload.task_id ?? "", "basic", "text")}
        ${renderGuidedField("task_name", td("builderTaskName"), payload.task_name ?? "", "basic", "text")}
        ${renderGuidedField("target_y", td("builderTargetY"), payload.target_y ?? "", "basic", "number")}
        ${renderGuidedField("tolerance", td("builderTolerance"), payload.tolerance ?? "", "basic", "number")}
        ${renderGuidedSelectField(
          "acquisition_strategy",
          td("builderAcquisition"),
          payload.acquisition_strategy || "goal_ucb",
          "basic",
          [
            ["goal_gap", "goal_gap"],
            ["goal_ucb", "goal_ucb"],
            ["goal_pi", "goal_pi"],
            ["thompson_goal", "thompson_goal"],
          ]
        )}
        ${renderGuidedSelectField(
          "candidate_generator",
          td("builderCandidateGenerator"),
          payload.candidate_generator || "hybrid",
          "basic",
          [
            ["global", "global"],
            ["hybrid", "hybrid"],
          ]
        )}
        ${renderGuidedSelectField(
          "optimizer_strategy",
          td("builderOptimizerStrategy"),
          payload.optimizer_strategy || "ranked_pool",
          "basic",
          [
            ["ranked_pool", "ranked_pool"],
            ["adaptive_bo", "adaptive_bo"],
          ]
        )}
        ${renderGuidedSelectField(
          "optimizer_backend",
          td("builderOptimizerBackend"),
          payload.optimizer_backend || "builtin",
          "basic",
          [
            ["builtin", "builtin"],
            ["botorch", "botorch"],
          ]
        )}
        ${renderGuidedField("batch_size", td("builderBatchSize"), payload.batch_size ?? "", "basic", "integer")}
        ${renderGuidedField("initial_samples", td("builderInitialSamples"), payload.initial_samples ?? "", "basic", "integer")}
        ${renderGuidedField("candidate_pool_size", td("builderCandidatePoolSize"), payload.candidate_pool_size ?? "", "basic", "integer")}
        ${renderGuidedField("max_iterations", td("builderMaxIterations"), payload.max_iterations ?? "", "basic", "integer")}
      </div>
    </div>
  `;

  if (!variables.length) {
    el.variablesEditor.innerHTML = `<div class="empty-state">${escapeHtml(td("builderNoVariables"))}</div>`;
  } else {
    el.variablesEditor.innerHTML = variables
      .map(
        (item, index) => `
          <div class="guided-card">
            <div class="guided-grid three-col">
              ${renderGuidedField("name", td("builderVariableName"), item.name ?? "", "variable", "text", index)}
              ${renderGuidedField("lower_bound", td("builderLowerBound"), item.lower_bound ?? "", "variable", "number", index)}
              ${renderGuidedField("upper_bound", td("builderUpperBound"), item.upper_bound ?? "", "variable", "number", index)}
              ${renderGuidedSelectField(
                "kind",
                td("builderKind"),
                item.kind || "continuous",
                "variable",
                [
                  ["continuous", "continuous"],
                  ["integer", "integer"],
                  ["categorical_numeric", "categorical_numeric"],
                ],
                index
              )}
              ${renderGuidedField(
                "choices",
                td("builderChoices"),
                Array.isArray(item.choices) ? item.choices.join(", ") : "",
                "variable",
                "csv-number",
                index,
                item.kind !== "categorical_numeric" ? 'disabled aria-disabled="true"' : ""
              )}
            </div>
            <div class="tiny-note">
              ${escapeHtml(
                item.kind === "categorical_numeric"
                  ? td("builderVariableChoicesHint")
                  : td("builderVariableChoicesDisabledHint")
              )}
            </div>
            <div class="guided-inline-action">
              <button class="ghost-button" data-builder-action="move-variable-up" data-index="${index}">${escapeHtml(td("btnMoveUp"))}</button>
              <button class="ghost-button" data-builder-action="move-variable-down" data-index="${index}">${escapeHtml(td("btnMoveDown"))}</button>
              <button class="ghost-button" data-builder-action="duplicate-variable" data-index="${index}">${escapeHtml(td("btnDuplicate"))}</button>
              <button class="ghost-button" data-builder-action="remove-variable" data-index="${index}">${escapeHtml(td("btnRemove"))}</button>
            </div>
          </div>
        `
      )
      .join("");
  }

  if (!constraints.length) {
    el.constraintsEditor.innerHTML = `<div class="empty-state">${escapeHtml(td("builderNoConstraints"))}</div>`;
  } else {
    el.constraintsEditor.innerHTML = constraints
      .map(
        (item, index) => `
          <div class="guided-card">
            <div class="guided-grid">
              ${renderGuidedField("name", td("builderConstraintName"), item.name ?? "", "constraint", "text", index)}
              ${renderGuidedField("lower_bound", td("builderLowerBound"), item.lower_bound ?? "", "constraint", "nullable-number", index)}
              ${renderGuidedField("upper_bound", td("builderUpperBound"), item.upper_bound ?? "", "constraint", "nullable-number", index)}
            </div>
            <div class="guided-coeff-grid">
              ${variables
                .map((variable) =>
                  renderConstraintCoefficientField(index, variable.name, item.coefficients?.[variable.name] ?? "")
                )
                .join("")}
            </div>
            <div class="guided-inline-action">
              <button class="ghost-button" data-builder-action="move-constraint-up" data-index="${index}">${escapeHtml(td("btnMoveUp"))}</button>
              <button class="ghost-button" data-builder-action="move-constraint-down" data-index="${index}">${escapeHtml(td("btnMoveDown"))}</button>
              <button class="ghost-button" data-builder-action="duplicate-constraint" data-index="${index}">${escapeHtml(td("btnDuplicate"))}</button>
              <button class="ghost-button" data-builder-action="remove-constraint" data-index="${index}">${escapeHtml(td("btnRemove"))}</button>
            </div>
          </div>
        `
      )
      .join("");
  }

  el.defaultObservationEditor.innerHTML = `
    <div class="guided-card">
      <div class="guided-grid">
        ${renderGuidedField("batch_no_prefix", td("builderBatchPrefix"), defaults.batch_no_prefix ?? "", "default-observation", "text")}
        ${renderGuidedField("equipment_id", td("builderDefaultEquipment"), defaults.equipment_id ?? "", "default-observation", "text")}
        ${renderGuidedField("operator", td("builderDefaultOperator"), defaults.operator ?? "", "default-observation", "text")}
        ${renderGuidedField(
          "fidelity_level",
          td("builderDefaultFidelity"),
          defaults.fidelity_level ?? "",
          "default-observation",
          "text"
        )}
        ${renderGuidedField(
          "tags",
          td("builderDefaultTags"),
          Array.isArray(defaults.tags) ? defaults.tags.join(", ") : "",
          "default-observation",
          "csv"
        )}
        ${renderGuidedField(
          "conditions",
          td("builderConditions"),
          JSON.stringify(defaults.conditions || {}),
          "default-observation",
          "json"
        )}
        ${renderGuidedField(
          "metadata",
          td("builderMetadata"),
          JSON.stringify(defaults.metadata || {}),
          "default-observation",
          "json"
        )}
      </div>
    </div>
  `;

  renderModelZooEditor(payload);
}

function getFieldMeta(section, field, index = null) {
  const issue = findValidationError(section, field, index);
  return {
    className: issue ? " has-error" : "",
    note: issue ? issue.message : "",
  };
}

function renderGuidedField(field, label, value, section, valueKind, index = null, extraAttrs = "") {
  const meta = getFieldMeta(section, field, index);
  return `
    <label class="guided-field${meta.className}">
      <span>${escapeHtml(label)}</span>
      <input
        type="${valueKind === "number" || valueKind === "nullable-number" || valueKind === "integer" ? "number" : "text"}"
        value="${escapeHtml(String(value ?? ""))}"
        data-editor-section="${escapeHtml(section)}"
        data-field="${escapeHtml(field)}"
        data-value-kind="${escapeHtml(valueKind)}"
        ${index === null ? "" : `data-index="${index}"`}
        ${extraAttrs}
      />
      ${meta.note ? `<small class="guided-field-note">${escapeHtml(meta.note)}</small>` : ""}
    </label>
  `;
}

function renderConstraintCoefficientField(index, variableName, value) {
  const meta = getFieldMeta("constraints", "coefficients", index);
  return `
    <label class="guided-field${meta.className}">
      <span>${escapeHtml(variableName)} ${escapeHtml(td("builderCoefficientSuffix"))}</span>
      <input
        type="number"
        value="${escapeHtml(String(value ?? ""))}"
        data-editor-section="constraint-coefficient"
        data-field="coefficient"
        data-variable-name="${escapeHtml(variableName)}"
        data-value-kind="nullable-number"
        data-index="${index}"
      />
      ${meta.note ? `<small class="guided-field-note">${escapeHtml(meta.note)}</small>` : ""}
    </label>
  `;
}

function renderGuidedSelectField(field, label, value, section, options, index = null) {
  const meta = getFieldMeta(section, field, index);
  const optionMarkup = options
    .map(
      ([optionValue, optionLabel]) =>
        `<option value="${escapeHtml(optionValue)}"${optionValue === value ? " selected" : ""}>${escapeHtml(optionLabel)}</option>`
    )
    .join("");
  return `
    <label class="guided-field${meta.className}">
      <span>${escapeHtml(label)}</span>
      <select
        data-editor-section="${escapeHtml(section)}"
        data-field="${escapeHtml(field)}"
        data-value-kind="text"
        ${index === null ? "" : `data-index="${index}"`}
      >
        ${optionMarkup}
      </select>
      ${meta.note ? `<small class="guided-field-note">${escapeHtml(meta.note)}</small>` : ""}
    </label>
  `;
}

async function loadTaskData(taskId) {
  state.selectedTaskId = taskId;
  state.selectedRunId = null;
  state.selectedRunBundle = null;
  const reportUrl = new URL(`/tasks/${encodeURIComponent(taskId)}/report`, window.location.origin);
  const experimentsUrl = new URL(`/tasks/${encodeURIComponent(taskId)}/experiments`, window.location.origin);
  const openProposalsUrl = new URL(`/tasks/${encodeURIComponent(taskId)}/open-proposals`, window.location.origin);
  const configUrl = new URL(`/tasks/${encodeURIComponent(taskId)}/config`, window.location.origin);
  const versionsUrl = new URL(`/tasks/${encodeURIComponent(taskId)}/config-versions`, window.location.origin);
  const optimizerCapabilitiesUrl = new URL(
    `/tasks/${encodeURIComponent(taskId)}/optimizer-capabilities`,
    window.location.origin
  );
  const optimizerPreviewUrl = new URL(`/tasks/${encodeURIComponent(taskId)}/optimizer-preview`, window.location.origin);
  const recommendedModelZooUrl = new URL(`/tasks/${encodeURIComponent(taskId)}/model-zoo`, window.location.origin);

  Object.entries(state.filters).forEach(([key, value]) => {
    if (value) {
      experimentsUrl.searchParams.set(key, value);
    }
  });

  const [reportPayload, experimentsPayload, openProposalPayload, configPayload, versionsPayload, optimizerCapabilitiesPayload, optimizerPreviewPayload, recommendedModelZooPayload] = await Promise.all([
    fetchJson(reportUrl.toString()),
    fetchJson(experimentsUrl.toString()),
    fetchJson(openProposalsUrl.toString()),
    fetchJson(configUrl.toString()),
    fetchJson(versionsUrl.toString()),
    fetchJson(optimizerCapabilitiesUrl.toString()),
    fetchJson(optimizerPreviewUrl.toString()),
    fetchJson(recommendedModelZooUrl.toString()),
  ]);

  state.report = reportPayload;
  state.experiments = experimentsPayload.experiments || [];
  state.pendingProposals = openProposalPayload.proposals || [];
  state.taskConfig = configPayload;
  state.taskConfigVersions = versionsPayload.versions || [];
  state.optimizerCapabilities = optimizerCapabilitiesPayload;
  state.optimizerPreview = optimizerPreviewPayload;
  state.recommendedModelZoo = recommendedModelZooPayload;

  if (state.selectedIterationIndex === null && state.report.iterations.length > 0) {
    state.selectedIterationIndex = state.report.iterations[state.report.iterations.length - 1].iteration_index;
  }
  if (
    state.selectedIterationIndex !== null &&
    !state.report.iterations.some((item) => item.iteration_index === Number(state.selectedIterationIndex))
  ) {
    state.selectedIterationIndex = state.report.iterations.length
      ? state.report.iterations[state.report.iterations.length - 1].iteration_index
      : null;
  }

  renderTaskDirectory();
  renderTaskSelect();
  renderDashboard();
}

function renderTaskDirectory() {
  el.taskCount.textContent = String(state.tasks.length);
  el.taskList.innerHTML = "";
  state.tasks.forEach((task) => {
    const button = document.createElement("button");
    button.className = `task-item${task.task_id === state.selectedTaskId ? " active" : ""}`;
    button.innerHTML = `
      <strong>${escapeHtml(task.task_name)}</strong>
      <span class="task-meta">${escapeHtml(task.task_id)}</span>
      <span class="task-meta">${escapeHtml(task.status)} · ${escapeHtml(td("taskMetaCompleted"))} ${task.completed_experiments}</span>
    `;
    button.addEventListener("click", () => {
      state.selectedIterationIndex = null;
      loadTaskData(task.task_id).catch(showError);
    });
    el.taskList.appendChild(button);
  });
}

function renderProjectDirectory() {
  if (!el.projectCount || !el.projectList) {
    return;
  }
  el.projectCount.textContent = String(state.projects.length);
  el.projectList.innerHTML = "";
  state.projects.forEach((project) => {
    const button = document.createElement("button");
    button.className = `task-item${project.project_id === state.selectedProjectId ? " active" : ""}`;
    button.innerHTML = `
      <strong>${escapeHtml(project.project_name)}</strong>
      <span class="task-meta">${escapeHtml(project.project_id)}</span>
      <span class="task-meta">${escapeHtml(td("taskMetaTasks"))} ${escapeHtml(String(project.task_count ?? 0))}</span>
    `;
    button.addEventListener("click", () => {
      state.selectedProjectId = project.project_id;
      state.selectedTaskId = null;
      loadTasks().catch(showError);
      renderProjectSelect();
    });
    el.projectList.appendChild(button);
  });
}

function renderProjectSelect() {
  if (!el.projectSelect) {
    return;
  }
  el.projectSelect.innerHTML = "";
  if (!state.projects.length) {
    const option = document.createElement("option");
    option.value = "";
    option.textContent = td("selectNoProjects");
    el.projectSelect.appendChild(option);
    return;
  }
  state.projects.forEach((project) => {
    const option = document.createElement("option");
    option.value = project.project_id;
    option.textContent = `${project.project_name} (${project.project_id})`;
    option.selected = project.project_id === state.selectedProjectId;
    el.projectSelect.appendChild(option);
  });
}

function renderTaskSelect() {
  el.taskSelect.innerHTML = "";
  if (state.tasks.length === 0) {
    const option = document.createElement("option");
    option.textContent = td("selectNoTasks");
    option.value = "";
    el.taskSelect.appendChild(option);
    return;
  }
  state.tasks.forEach((task) => {
    const option = document.createElement("option");
    option.value = task.task_id;
    option.textContent = `${task.task_name} (${task.task_id})`;
    option.selected = task.task_id === state.selectedTaskId;
    el.taskSelect.appendChild(option);
  });
}

function renderDashboard() {
  if (!state.report) {
    renderEmptyDashboard();
    return;
  }

  const summary = state.report.summary;
  el.taskTitle.textContent = td("taskSummaryTitle", {
    taskName: summary.task_name,
    projectName: summary.project_name || summary.project_id || "default",
  });
  el.taskSubtitle.textContent = td("taskSummaryTarget", {
    projectId: summary.project_id || "default",
    target: formatNumber(summary.target_y),
    tolerance: formatNumber(summary.tolerance),
    cost: formatNumber(summary.total_experiment_cost),
  });
  el.taskStatusText.textContent = `${summary.status}${summary.stop_reason ? ` · ${summary.stop_reason}` : ""}`;
  el.statusBeacon.className = `status-beacon ${statusClass(summary.status)}`.trim();

  const metrics = [
    [td("summaryMetricsCompleted"), summary.completed_experiments],
    [td("summaryMetricsOpen"), summary.open_proposals],
    [td("summaryMetricsBestGap"), formatNumber(summary.best_error)],
    [td("summaryMetricsBudget"), summary.remaining_budget],
    [td("summaryMetricsCost"), formatNumber(summary.total_experiment_cost)],
    [td("summaryMetricsIteration"), summary.latest_iteration_index],
  ];
  const diagnosticsSummary = state.report?.diagnostics_summary || null;
  if (diagnosticsSummary) {
    if (diagnosticsSummary.recommended_recovery?.action_id) {
      const recoveryText = getSearchRecoveryLabel(diagnosticsSummary.recommended_recovery.action_id);
      el.taskSubtitle.textContent += state.lang === "zh" ? ` · 建议 ${recoveryText}` : ` · Recommended ${recoveryText}`;
    }
    if (diagnosticsSummary.latest_batch_profile?.role_balance_status) {
      const compositionText = `${state.lang === "zh" ? "候选构成" : "Batch composition"} ${getRoleBalanceLabel(
        diagnosticsSummary.latest_batch_profile.role_balance_status
      )}`;
      const compositionGap = diagnosticsSummary.latest_batch_profile.missing_roles?.length
        ? ` ${state.lang === "zh" ? "缺口" : "Gap"} ${escapeHtml(
            formatRoleGap(diagnosticsSummary.latest_batch_profile.role_balance_gap)
          )}`
        : "";
      el.taskSubtitle.textContent += ` · ${compositionText}${compositionGap}`;
    }
    if (diagnosticsSummary.batch_quality_trend?.latest_quality) {
      const qualityText = `${state.lang === "zh" ? "批次质量" : "Batch quality"} ${getBatchQualityLabel(
        diagnosticsSummary.batch_quality_trend.latest_quality
      )}`;
      const qualityTrend = diagnosticsSummary.batch_quality_trend.direction
        ? ` ${getTrendDirectionLabel(diagnosticsSummary.batch_quality_trend.direction)}`
        : "";
      el.taskSubtitle.textContent += ` · ${qualityText}${qualityTrend}`;
    }
    const healthValue = [
      getSearchHealthLabel(diagnosticsSummary.latest_search_health?.health_status),
      diagnosticsSummary.search_health_trend?.direction
        ? getTrendDirectionLabel(diagnosticsSummary.search_health_trend.direction)
        : null,
    ]
      .filter(Boolean)
      .join(" · ");
    const reliabilityValue = [
      formatNumber(diagnosticsSummary.average_reliability_score, 3),
      diagnosticsSummary.calibration_trend?.direction
        ? getTrendDirectionLabel(diagnosticsSummary.calibration_trend.direction)
        : null,
    ]
      .filter(Boolean)
      .join(" · ");
    metrics.push([
      td("summaryMetricsHealth"),
      healthValue,
    ]);
    metrics.push([
      td("summaryMetricsReliability"),
      reliabilityValue,
    ]);
  }
  el.summaryMetrics.innerHTML = metrics
    .map(
      ([label, value]) => `
        <div class="metric-strip">
          <span class="tiny-note">${escapeHtml(label)}</span>
          <strong class="tiny-value">${escapeHtml(String(value ?? "—"))}</strong>
        </div>
      `
    )
    .join("");

  renderIterationSelector();
  renderIterationSection();
  renderModelZooWorkspacePanels(state.taskConfig);
  renderModelMetrics();
  renderExperiments();
  renderOperations();
  renderConfigVersions();
  renderObservationPresets();
}

function renderIterationSelector() {
  const iterations = state.report?.iterations || [];
  el.iterationSelect.innerHTML = "";
  if (iterations.length === 0) {
    const option = document.createElement("option");
    option.textContent = td("noIterations");
    option.value = "";
    el.iterationSelect.appendChild(option);
    return;
  }
  iterations.forEach((iteration) => {
    const option = document.createElement("option");
    option.value = String(iteration.iteration_index);
    option.textContent = td("iterationOption", { iterationIndex: iteration.iteration_index });
    option.selected = Number(state.selectedIterationIndex) === iteration.iteration_index;
    el.iterationSelect.appendChild(option);
  });
}

function getSelectedIteration() {
  return (state.report?.iterations || []).find(
    (item) => item.iteration_index === Number(state.selectedIterationIndex)
  );
}

function renderIterationSection() {
  const iteration = getSelectedIteration();
  if (!iteration) {
    el.iterationOverview.innerHTML = `<div class="empty-state">${escapeHtml(td("noIterationData"))}</div>`;
    el.iterationRecords.innerHTML = "";
    return;
  }
  const overview = [
    [td("iterationMetricsProposals"), iteration.proposal_count],
    [td("iterationMetricsObserved"), iteration.observed_count],
    [td("iterationMetricsAverageReal"), formatNumber(iteration.average_real_y)],
    [td("iterationMetricsCost"), formatNumber(iteration.total_cost)],
  ];
  const overviewMarkup = overview
    .map(
      ([label, value]) => `
        <div class="metric-strip">
          <span class="tiny-note">${escapeHtml(label)}</span>
          <strong class="tiny-value">${escapeHtml(String(value ?? "—"))}</strong>
        </div>
      `
    )
    .join("");
  const strategy = iteration.model_zoo_strategy || null;
  const strategyMarkup = strategy
    ? `
      <div class="checklist-summary">
        <strong>${escapeHtml(td("modelZooStrategyLabel"))}</strong>
        <div class="checklist-meta-row">
          <span class="checklist-badge"><strong>${escapeHtml(td("modelZooStrategyLabel"))}</strong>${escapeHtml(
            getModelZooStrategyLabel(strategy.strategy?.stage)
          )}</span>
          <span class="checklist-badge"><strong>${escapeHtml(td("modelZooDimensionBandLabel"))}</strong>${escapeHtml(
            `${getDimensionBandLabel(strategy.dimension_band)} · d=${String(strategy.dimension || "—")} · n=${String(
              strategy.history_size ?? "—"
            )}`
          )}</span>
          <span class="checklist-badge"><strong>${escapeHtml(td("modelZooResponseProfileLabel"))}</strong>${escapeHtml(
            getResponseProfileLabel(strategy.response_profile)
          )}</span>
        </div>
        ${
          strategy.strategy?.rationale?.length
            ? `<div class="tiny-note">${escapeHtml(strategy.strategy.rationale.join(state.lang === "zh" ? "；" : "; "))}</div>`
            : ""
        }
        ${
          strategy.strategy?.diagnostics?.family_counts
            ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooFamilyCoverageLabel"))}</strong> ${escapeHtml(
                formatFamilyCounts(strategy.strategy.diagnostics.family_counts)
              )}</div>`
            : ""
        }
        ${
          strategy.strategy?.diagnostics?.suppressed_groups?.length
            ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooSuppressedLabel"))}</strong> ${escapeHtml(
                strategy.strategy.diagnostics.suppressed_groups.join(state.lang === "zh" ? "；" : "; ")
              )}</div>`
            : ""
        }
      </div>
    `
    : "";
  const forecast = iteration.forecast_vs_realized || null;
  const forecastMarkup = forecast
    ? `
      <div class="checklist-summary">
        <strong>${escapeHtml(state.lang === "zh" ? "预测与实测" : "Forecast vs realized")}</strong>
        <div class="checklist-meta-row">
          <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "平均命中概率" : "Mean hit prob.")}</strong>${escapeHtml(
            formatNumber(forecast.predicted_mean_target_hit_probability, 3)
          )}</span>
          <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "平均绝对误差" : "Mean abs error")}</strong>${escapeHtml(
            formatNumber(forecast.mean_abs_prediction_error, 3)
          )}</span>
          <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "实际命中数" : "Actual hits")}</strong>${escapeHtml(
            String(forecast.actual_hit_count ?? "—")
          )}</span>
        </div>
      </div>
    `
    : "";
  const optimizerHealth = iteration.optimizer_health || null;
  const optimizerHealthMarkup = optimizerHealth
    ? `
      <div class="checklist-summary">
        <strong>${escapeHtml(state.lang === "zh" ? "搜索健康" : "Search health")}</strong>
        <div class="checklist-meta-row">
          <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "状态" : "Status")}</strong>${escapeHtml(
            getSearchHealthLabel(optimizerHealth.health_status)
          )}</span>
          <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "恢复建议" : "Recovery")}</strong>${escapeHtml(
            getSearchRecoveryLabel(optimizerHealth.recommended_action)
          )}</span>
          <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "可行率" : "Feasible ratio")}</strong>${escapeHtml(
            formatNumber(optimizerHealth.feasible_ratio, 3)
          )}</span>
          <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "选择率" : "Selection ratio")}</strong>${escapeHtml(
            formatNumber(optimizerHealth.selection_ratio, 3)
          )}</span>
        </div>
        ${
          optimizerHealth.degeneration_flags?.length
            ? `<div class="tiny-note">${escapeHtml(
                optimizerHealth.degeneration_flags.join(state.lang === "zh" ? "；" : "; ")
              )}</div>`
            : ""
        }
      </div>
    `
    : "";
  const calibrationSummary = iteration.calibration_summary || null;
  const calibrationMarkup = calibrationSummary
    ? `
      <div class="checklist-summary">
        <strong>${escapeHtml(state.lang === "zh" ? "校准摘要" : "Calibration summary")}</strong>
        <div class="checklist-meta-row">
          <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "主状态" : "Dominant")}</strong>${escapeHtml(
            getCalibrationStatusLabel(calibrationSummary.dominant_status)
          )}</span>
          <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "平均可靠度" : "Mean reliability")}</strong>${escapeHtml(
            formatNumber(calibrationSummary.mean_reliability_score, 3)
          )}</span>
          <span class="checklist-badge"><strong>${escapeHtml(state.lang === "zh" ? "平均校准比" : "Mean ratio")}</strong>${escapeHtml(
            formatNumber(calibrationSummary.mean_calibration_ratio, 3)
          )}</span>
        </div>
      </div>
    `
    : "";
  el.iterationOverview.innerHTML = `${overviewMarkup}${forecastMarkup}${optimizerHealthMarkup}${calibrationMarkup}${strategyMarkup}`;

  const rows = iteration.records
    .map(
      (record) => `
        <tr>
          <td><span class="pill">${escapeHtml(record.status)}</span></td>
          <td>${escapeHtml(record.batch_no || "—")}</td>
          <td>${escapeHtml(record.x.map((value) => formatNumber(value)).join(", "))}</td>
          <td>${escapeHtml(formatNumber(record.predicted_y))}</td>
          <td>${escapeHtml(formatNumber(record.y_real))}</td>
          <td>${escapeHtml(formatNumber(record.error_to_target))}</td>
          <td>${escapeHtml(formatNumber(record.proposal_metadata?.target_hit_probability, 3))}</td>
          <td>${escapeHtml(record.source_models.join(", "))}</td>
        </tr>
      `
    )
    .join("");
  el.iterationRecords.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>${escapeHtml(td("tableStatus"))}</th>
          <th>${escapeHtml(td("tableBatch"))}</th>
          <th>x</th>
          <th>${escapeHtml(td("tablePredictedY"))}</th>
          <th>${escapeHtml(td("tableActualY"))}</th>
          <th>${escapeHtml(td("tableError"))}</th>
          <th>${escapeHtml(state.lang === "zh" ? "命中概率" : "Hit probability")}</th>
          <th>${escapeHtml(td("tableLeadModel"))}</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

function renderModelMetrics() {
  const iteration = getSelectedIteration();
  const metrics = iteration?.top_models || state.report?.summary?.latest_metrics || [];
  if (!metrics.length) {
    el.modelMetrics.innerHTML = `<div class="empty-state">${escapeHtml(td("noModelMetrics"))}</div>`;
    return;
  }
  el.modelMetrics.innerHTML = metrics
    .map(
      (metric, index) => `
        <div class="metric-row">
          <div>
            <strong>${index + 1}. ${escapeHtml(metric.model_name)}</strong>
            <span class="tiny-note">MAE ${formatNumber(metric.mae)} · RMSE ${formatNumber(metric.rmse)}</span>
            <span class="tiny-note">${escapeHtml(
              `${state.lang === "zh" ? "校准比" : "Calibration ratio"} ${formatNumber(
                metric.calibration_ratio,
                3
              )} · ${state.lang === "zh" ? "缩放" : "Scale"} ${formatNumber(
                metric.std_scale,
                3
              )} · ${state.lang === "zh" ? "可靠度" : "Reliability"} ${formatNumber(
                metric.reliability_score,
                3
              )}`
            )}</span>
            <span class="tiny-note">${escapeHtml(
              `${state.lang === "zh" ? "状态" : "Status"} ${getCalibrationStatusLabel(metric.calibration_status)}`
            )}</span>
            <span class="tiny-note">${escapeHtml(
              `1σ ${formatNumber(metric.interval_coverage_1sigma, 3)} · 2σ ${formatNumber(
                metric.interval_coverage_2sigma,
                3
              )}`
            )}</span>
          </div>
          <div>
            <strong>${formatNumber(metric.weight, 3)}</strong>
            <span class="tiny-note">${escapeHtml(state.lang === "zh" ? "权重" : "Weight")}</span>
          </div>
        </div>
      `
    )
    .join("");
}

function renderExperiments() {
  el.experimentCount.textContent = String(state.experiments.length);
  if (!state.experiments.length) {
    el.experimentTable.innerHTML = `<div class="empty-state">${escapeHtml(state.lang === "zh" ? "没有匹配当前过滤条件的实验记录。" : "No experiment records match the current filters.")}</div>`;
    return;
  }
  const rows = state.experiments
    .map(
      (item) => `
        <tr>
          <td>${escapeHtml(item.batch_no || "—")}</td>
          <td>${escapeHtml(item.equipment_id || "—")}</td>
          <td>${escapeHtml(item.operator || "—")}</td>
          <td>${escapeHtml(item.fidelity_level || "—")}</td>
          <td>${escapeHtml(formatNumber(item.y_real))}</td>
          <td>${escapeHtml(formatNumber(item.experiment_cost))}</td>
          <td>${escapeHtml((item.tags || []).join(", ") || "—")}</td>
          <td>${escapeHtml(formatDate(item.observed_at))}</td>
        </tr>
      `
    )
    .join("");
  el.experimentTable.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>${escapeHtml(td("tableBatch"))}</th>
          <th>${escapeHtml(td("badgeEquipment"))}</th>
          <th>${escapeHtml(td("tableOperator"))}</th>
          <th>${escapeHtml(td("tableFidelity"))}</th>
          <th>${escapeHtml(td("tableActualY"))}</th>
          <th>${escapeHtml(td("tableCost"))}</th>
          <th>${escapeHtml(td("tableTags"))}</th>
          <th>${escapeHtml(td("tableTime"))}</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

function renderOperations() {
  el.pendingCount.textContent = String(state.pendingProposals.length);
  el.bootstrapBtn.disabled = !state.selectedTaskId;
  el.proposeBtn.disabled = !state.selectedTaskId;
  el.draftObservationsBtn.disabled = !state.selectedTaskId || state.pendingProposals.length === 0;
  el.submitObservationsBtn.disabled = !state.selectedTaskId;
  el.downloadPendingCsvBtn.disabled = !state.selectedTaskId;
  el.downloadExperimentsCsvBtn.disabled = !state.selectedTaskId && !state.selectedProjectId;
  el.downloadProjectLedgerCsvBtn.disabled = !state.selectedProjectId;
  el.downloadObservationTemplateCsvBtn.disabled = !state.selectedTaskId || state.pendingProposals.length === 0;
  el.importObservationFileBtn.disabled = !state.selectedTaskId;
  el.confirmObservationImportBtn.disabled = !state.pendingObservationCsvText || !state.observationImportPreview?.can_import;
  renderOptimizerPreview();

  if (!state.pendingProposals.length) {
    el.pendingProposalTable.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoPendingProposals"))}</div>`;
  } else {
    const optimizerSummary = state.pendingProposals[0]?.metadata?.optimizer_diagnostics
      ? {
          optimizer_backend: state.pendingProposals[0]?.metadata?.optimizer_backend || "builtin",
          optimizer_backend_requested:
            state.pendingProposals[0]?.metadata?.optimizer_backend_requested ||
            state.pendingProposals[0]?.metadata?.optimizer_backend ||
            "builtin",
          optimizer_strategy: state.pendingProposals[0]?.metadata?.optimizer_strategy || "ranked_pool",
          acquisition_strategy: state.pendingProposals[0]?.metadata?.acquisition_strategy || "goal_ucb",
          candidate_generator: state.pendingProposals[0]?.metadata?.candidate_generator || "hybrid",
          optimizer_diagnostics: state.pendingProposals[0]?.metadata?.optimizer_diagnostics || {},
          optimizer_adapter_diagnostics: state.pendingProposals[0]?.metadata?.optimizer_adapter_diagnostics || {},
          model_zoo_strategy: state.pendingProposals[0]?.metadata?.model_zoo_strategy || null,
        }
      : null;
    const rows = state.pendingProposals
      .map(
        (item) => `
          <tr>
            <td>${escapeHtml(item.proposal_id)}</td>
            <td>${escapeHtml(String(item.iteration_index))}</td>
            <td>${escapeHtml(item.x.map((value) => formatNumber(value)).join(", "))}</td>
            <td>${escapeHtml(formatNumber(item.predicted_y))}</td>
            <td>${escapeHtml(formatNumber(item.uncertainty))}</td>
            <td>${escapeHtml(formatNumber(item.metadata?.target_hit_probability, 3))}</td>
            <td>${escapeHtml(formatRiskFlags(item.metadata?.candidate_risk?.risk_flags || []))}</td>
          </tr>
        `
      )
      .join("");
    el.pendingProposalTable.innerHTML = `
      ${
        optimizerSummary
          ? `<div class="checklist-summary">
              <strong>${escapeHtml(td("optimizerSummaryTitle"))}</strong>
              <div class="checklist-meta-row">
                <span class="checklist-badge success"><strong>optimizer</strong>${escapeHtml(
                  optimizerSummary.optimizer_strategy || "—"
                )}</span>
                <span class="checklist-badge"><strong>backend</strong>${escapeHtml(
                  optimizerSummary.optimizer_backend || "builtin"
                )}</span>
                ${
                  optimizerSummary.optimizer_backend_requested &&
                  optimizerSummary.optimizer_backend_requested !== optimizerSummary.optimizer_backend
                    ? `<span class="checklist-badge"><strong>requested</strong>${escapeHtml(
                        optimizerSummary.optimizer_backend_requested
                      )}</span>`
                    : ""
                }
                <span class="checklist-badge"><strong>acq</strong>${escapeHtml(optimizerSummary.acquisition_strategy || "—")}</span>
                <span class="checklist-badge"><strong>generator</strong>${escapeHtml(
                  optimizerSummary.candidate_generator || "—"
                )}</span>
                <span class="checklist-badge"><strong>merged</strong>${escapeHtml(
                  String(optimizerSummary.optimizer_diagnostics?.merged_candidate_count ?? optimizerSummary.optimizer_diagnostics?.candidate_count ?? "—")
                )}</span>
                <span class="checklist-badge"><strong>local eval</strong>${escapeHtml(
                  String(optimizerSummary.optimizer_diagnostics?.local_candidate_evaluations ?? 0)
                )}</span>
                <span class="checklist-badge"><strong>seed</strong>${escapeHtml(
                  String(optimizerSummary.optimizer_diagnostics?.seed_count ?? 0)
                )}</span>
              </div>
              ${
                optimizerSummary.optimizer_diagnostics?.trace
                  ? `<div class="tiny-note">${escapeHtml(
                      td("optimizerSummaryTrace", {
                        seeds: String((optimizerSummary.optimizer_diagnostics.trace.seed_indices || []).join(", ") || "—"),
                        selected: String((optimizerSummary.optimizer_diagnostics.trace.selected_indices || []).join(", ") || "—"),
                      })
                    )}</div>`
                  : ""
              }
              ${
                optimizerSummary.optimizer_diagnostics?.selection_summary
                  ? `<div class="tiny-note">${escapeHtml(
                      `${state.lang === "zh" ? "命中概率" : "Hit probability"} ${formatNumber(
                        optimizerSummary.optimizer_diagnostics.selection_summary.selected_mean_target_hit_probability,
                        3
                      )} · ${state.lang === "zh" ? "期望偏差" : "Expected gap"} ${formatNumber(
                        optimizerSummary.optimizer_diagnostics.selection_summary.selected_mean_expected_target_gap,
                        3
                      )}`
                    )}</div>`
                  : ""
              }
              ${
                optimizerSummary.search_diagnostics
                  ? `<div class="tiny-note">${escapeHtml(
                      `${state.lang === "zh" ? "搜索健康度" : "Search health"} ${getSearchHealthLabel(
                        optimizerSummary.search_diagnostics.health_status
                      )} · ${state.lang === "zh" ? "生成" : "generated"} ${String(
                        optimizerSummary.search_diagnostics.generated_candidate_count ?? "—"
                      )} · ${state.lang === "zh" ? "可行" : "feasible"} ${String(
                        optimizerSummary.search_diagnostics.feasible_candidate_count ?? "—"
                      )} · ${state.lang === "zh" ? "已选" : "selected"} ${String(
                        optimizerSummary.search_diagnostics.selected_count ?? "—"
                      )}`
                    )}</div>`
                  : ""
              }
              ${
                optimizerSummary.search_diagnostics
                  ? `<div class="tiny-note">${escapeHtml(
                      `${state.lang === "zh" ? "搜索模式" : "Search mode"} ${getSearchModeLabel(
                        optimizerSummary.search_diagnostics.search_mode
                      )} · ${state.lang === "zh" ? "批次质量" : "Batch quality"} ${getBatchQualityLabel(
                        optimizerSummary.search_diagnostics.batch_quality
                      )}`
                    )}</div>`
                  : ""
              }
              ${
                optimizerSummary.search_diagnostics?.recommended_action
                  ? `<div class="tiny-note">${escapeHtml(
                      `${state.lang === "zh" ? "恢复建议" : "Recovery"} ${getSearchRecoveryLabel(
                        optimizerSummary.search_diagnostics.recommended_action
                      )}`
                    )}</div>`
                  : ""
              }
              ${
                optimizerSummary.optimizer_adapter_diagnostics?.optimizer_backend_fallback_reason
                  ? `<div class="tiny-note">${escapeHtml(
                      td("optimizerSummaryFallback", {
                        reason: optimizerSummary.optimizer_adapter_diagnostics.optimizer_backend_fallback_reason,
                      })
                    )}</div>`
                  : ""
              }
              ${
                optimizerSummary.model_zoo_strategy
                  ? `<div class="checklist-meta-row">
                      <span class="checklist-badge"><strong>${escapeHtml(td("modelZooStrategyLabel"))}</strong>${escapeHtml(
                        getModelZooStrategyLabel(optimizerSummary.model_zoo_strategy.strategy?.stage)
                      )}</span>
                      <span class="checklist-badge"><strong>${escapeHtml(td("modelZooDimensionBandLabel"))}</strong>${escapeHtml(
                        `${getDimensionBandLabel(optimizerSummary.model_zoo_strategy.dimension_band)} · d=${String(
                          optimizerSummary.model_zoo_strategy.dimension || "—"
                        )} · n=${String(optimizerSummary.model_zoo_strategy.history_size ?? "—")}`
                      )}</span>
                      <span class="checklist-badge"><strong>${escapeHtml(td("modelZooResponseProfileLabel"))}</strong>${escapeHtml(
                        getResponseProfileLabel(optimizerSummary.model_zoo_strategy.response_profile)
                      )}</span>
                    </div>`
                  : ""
              }
              ${
                optimizerSummary.model_zoo_strategy?.strategy?.rationale?.length
                  ? `<div class="tiny-note">${escapeHtml(
                      optimizerSummary.model_zoo_strategy.strategy.rationale.join(state.lang === "zh" ? "；" : "; ")
                    )}</div>`
                  : ""
              }
              ${
                optimizerSummary.model_zoo_strategy?.strategy?.diagnostics?.family_counts
                  ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooFamilyCoverageLabel"))}</strong> ${escapeHtml(
                      formatFamilyCounts(optimizerSummary.model_zoo_strategy.strategy.diagnostics.family_counts)
                    )}</div>`
                  : ""
              }
              ${
                optimizerSummary.model_zoo_strategy?.strategy?.diagnostics?.suppressed_groups?.length
                  ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooSuppressedLabel"))}</strong> ${escapeHtml(
                      optimizerSummary.model_zoo_strategy.strategy.diagnostics.suppressed_groups.join(state.lang === "zh" ? "；" : "; ")
                    )}</div>`
                  : ""
              }
              ${
                optimizerSummary.optimizer_adapter_diagnostics?.backend_capabilities
                  ? `<div class="tiny-note">${escapeHtml(
                      td("optimizerSummaryCapability", {
                        capability: `${optimizerSummary.optimizer_adapter_diagnostics.backend_capabilities.implementation_status || "—"} · batch=${String(
                        optimizerSummary.optimizer_adapter_diagnostics.backend_capabilities.supports_batch ?? true
                      )} · constraint=${String(
                        optimizerSummary.optimizer_adapter_diagnostics.backend_capabilities.supports_constraints ?? true
                      )}`,
                      })
                    )}</div>`
                  : ""
              }
            </div>`
          : ""
      }
      <table>
        <thead>
          <tr>
            <th>Proposal ID</th>
            <th>${escapeHtml(td("tableIteration"))}</th>
            <th>x</th>
            <th>${escapeHtml(td("tablePredictedY"))}</th>
            <th>${escapeHtml(td("tableUncertainty"))}</th>
            <th>${escapeHtml(state.lang === "zh" ? "命中概率" : "Hit probability")}</th>
            <th>${escapeHtml(state.lang === "zh" ? "风险" : "Risk")}</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  const runs = state.report?.runs || [];
  if (!runs.length) {
    el.runSessionTable.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoRuns"))}</div>`;
  } else {
    const rows = runs
      .map(
        (run) => `
          <tr class="${state.selectedRunId === run.run_id ? "active-row" : ""}">
            <td>${escapeHtml(run.run_kind)}</td>
            <td>${escapeHtml(String(run.iteration_index))}</td>
            <td>${escapeHtml(run.status)}</td>
            <td>${escapeHtml(`${run.observed_count}/${run.proposal_count}`)}</td>
            <td>${escapeHtml(formatDate(run.started_at))}</td>
            <td>
              <button class="ghost-button" data-run-action="bundle" data-run-id="${escapeHtml(run.run_id)}">
                ${escapeHtml(td("btnOpenBundle"))}
              </button>
            </td>
          </tr>
        `
      )
      .join("");
    el.runSessionTable.innerHTML = `
      <table>
        <thead>
          <tr>
            <th>${escapeHtml(td("tableType"))}</th>
            <th>${escapeHtml(td("tableIteration"))}</th>
            <th>${escapeHtml(td("tableStatus"))}</th>
            <th>${escapeHtml(td("tableProgress"))}</th>
            <th>${escapeHtml(td("tableStartTime"))}</th>
            <th>${escapeHtml(td("tableAction"))}</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  renderRunBundle();

  const events = state.report?.events || [];
  if (!events.length) {
    el.eventTimeline.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoEvents"))}</div>`;
  } else {
    el.eventTimeline.innerHTML = events
      .map(
        (event) => `
          <div class="event-item">
            <div class="event-line">
              <strong>${escapeHtml(event.event_type)}</strong>
              <span class="tiny-note">${escapeHtml(formatDate(event.created_at))}</span>
            </div>
            <div class="event-message">${escapeHtml(event.message)}</div>
            <div class="event-chip-row">${buildEventChips(event)}</div>
          </div>
        `
      )
      .join("");
  }

  const summary = state.report?.summary;
  if (!summary) {
    setActionFeedback(td("actionFeedbackNoTask"));
    el.executionChecklist.innerHTML = buildExecutionChecklistMarkup();
    el.observationImportPreview.innerHTML = buildObservationImportPreviewMarkup(state.observationImportPreview);
    return;
  }
  setActionFeedback(
    state.pendingProposals.length
      ? td("actionFeedbackPending", { count: state.pendingProposals.length })
      : td("actionFeedbackReady", { status: summary.status })
  );
  el.executionChecklist.innerHTML = buildExecutionChecklistMarkup();
  el.observationImportPreview.innerHTML = buildObservationImportPreviewMarkup(state.observationImportPreview);
}

function renderOptimizerPreview() {
  const description = state.optimizerPreview?.optimizer_backend || state.optimizerCapabilities;
  if (!description) {
    el.optimizerPreviewPanel.innerHTML = `<div class="empty-state">${escapeHtml(td("optimizerEmpty"))}</div>`;
    return;
  }
  const contract = description.contract || {};
  const capability = description.backend_capabilities || contract.capabilities || {};
  const preview = state.optimizerPreview || {};
  const modelZooStrategy = preview.model_zoo_strategy || preview.optimizer_summary?.model_zoo_strategy || null;
  const previewRows = (preview.proposals || [])
    .slice(0, 6)
    .map(
      (item) => `
        <tr>
          <td>${escapeHtml(String(item.candidate_index))}</td>
          <td>${escapeHtml(item.x.map((value) => formatNumber(value)).join(", "))}</td>
          <td>${escapeHtml(formatNumber(item.predicted_y))}</td>
          <td>${escapeHtml(formatNumber(item.uncertainty))}</td>
          <td>${escapeHtml(formatNumber(item.metadata?.target_hit_probability, 3))}</td>
          <td>${escapeHtml(formatNumber(item.acquisition_score, 4))}</td>
        </tr>
      `
    )
    .join("");
  el.optimizerPreviewPanel.innerHTML = `
    <div class="checklist-summary">
      <strong>${escapeHtml(preview.message || td("optimizerPreviewMessage"))}</strong>
      <div class="checklist-meta-row">
        <span class="checklist-badge success"><strong>resolved</strong>${escapeHtml(
          String(contract.backend_resolved || capability.backend || "—")
        )}</span>
        <span class="checklist-badge"><strong>requested</strong>${escapeHtml(
          String(contract.backend_requested || "—")
        )}</span>
        <span class="checklist-badge"><strong>optimizer</strong>${escapeHtml(
          String(contract.optimizer_strategy || "—")
        )}</span>
        <span class="checklist-badge"><strong>acq</strong>${escapeHtml(
          String(contract.acquisition_strategy || "—")
        )}</span>
        <span class="checklist-badge"><strong>generator</strong>${escapeHtml(
          String(contract.candidate_generator || "—")
        )}</span>
        <span class="checklist-badge"><strong>fallback</strong>${escapeHtml(
          String(contract.fallback_active ?? false)
        )}</span>
      </div>
      <div class="tiny-note">${escapeHtml(
        td("optimizerCapability", {
          capability: `${capability.implementation_status || "—"} · batch=${String(
          capability.supports_batch ?? true
        )} · constraint=${String(capability.supports_constraints ?? true)} · external=${String(
          capability.supports_external_backend ?? false
          )}`,
        })
      )}</div>
      ${
        contract.availability_reason
          ? `<div class="tiny-note">${escapeHtml(td("optimizerAvailability", { reason: contract.availability_reason }))}</div>`
          : ""
      }
      ${
        preview.optimizer_summary?.optimizer_trace
          ? `<div class="tiny-note">${escapeHtml(
              td("optimizerTrace", {
                seeds: String((preview.optimizer_summary.optimizer_trace.seed_indices || []).join(", ") || "—"),
                selected: String((preview.optimizer_summary.optimizer_trace.selected_indices || []).join(", ") || "—"),
              })
            )}</div>`
          : ""
      }
      ${
        preview.optimizer_summary?.optimizer_diagnostics?.selection_summary
          ? `<div class="tiny-note">${escapeHtml(
              `${state.lang === "zh" ? "命中概率" : "Hit probability"} ${formatNumber(
                preview.optimizer_summary.optimizer_diagnostics.selection_summary.selected_mean_target_hit_probability,
                3
              )} · ${state.lang === "zh" ? "期望偏差" : "Expected gap"} ${formatNumber(
                preview.optimizer_summary.optimizer_diagnostics.selection_summary.selected_mean_expected_target_gap,
                3
              )}`
            )}</div>`
          : ""
      }
      ${
        preview.optimizer_summary?.search_diagnostics
          ? `<div class="tiny-note">${escapeHtml(
              `${state.lang === "zh" ? "搜索健康度" : "Search health"} ${getSearchHealthLabel(
                preview.optimizer_summary.search_diagnostics.health_status
              )} · ${state.lang === "zh" ? "生成" : "generated"} ${String(
                preview.optimizer_summary.search_diagnostics.generated_candidate_count ?? "—"
              )} · ${state.lang === "zh" ? "可行" : "feasible"} ${String(
                preview.optimizer_summary.search_diagnostics.feasible_candidate_count ?? "—"
              )} · ${state.lang === "zh" ? "已选" : "selected"} ${String(
                preview.optimizer_summary.search_diagnostics.selected_count ?? "—"
              )}`
            )}</div>`
          : ""
      }
      ${
        preview.optimizer_summary?.search_diagnostics?.recommended_action
          ? `<div class="tiny-note">${escapeHtml(
              `${state.lang === "zh" ? "恢复建议" : "Recovery"} ${getSearchRecoveryLabel(
                preview.optimizer_summary.search_diagnostics.recommended_action
              )}`
            )}</div>`
          : ""
      }
      ${
        preview.optimizer_summary?.search_diagnostics
          ? `<div class="tiny-note">${escapeHtml(
              `${state.lang === "zh" ? "候选构成" : "Batch composition"} ${getRoleBalanceLabel(
                preview.optimizer_summary.search_diagnostics.role_balance_status
              )}${preview.optimizer_summary.search_diagnostics.selected_role_counts ? ` · ${formatRoleCounts(
                preview.optimizer_summary.search_diagnostics.selected_role_counts
              )}` : ""}`
            )}</div>`
          : ""
      }
      ${
        preview.objective_summary || preview.optimizer_summary?.objective_summary || state.taskConfig
          ? buildObjectiveSummaryShell(
              preview.objective_summary || preview.optimizer_summary?.objective_summary || null,
              state.taskConfig || {}
            )
          : ""
      }
      ${
        modelZooStrategy
          ? `<div class="checklist-meta-row">
              <span class="checklist-badge"><strong>${escapeHtml(td("modelZooStrategyLabel"))}</strong>${escapeHtml(
                getModelZooStrategyLabel(modelZooStrategy.strategy?.stage)
              )}</span>
              <span class="checklist-badge"><strong>${escapeHtml(td("modelZooDimensionBandLabel"))}</strong>${escapeHtml(
                `${getDimensionBandLabel(modelZooStrategy.dimension_band)} · d=${String(modelZooStrategy.dimension || "—")} · n=${String(
                  modelZooStrategy.history_size ?? "—"
                )}`
              )}</span>
              <span class="checklist-badge"><strong>${escapeHtml(td("modelZooResponseProfileLabel"))}</strong>${escapeHtml(
                getResponseProfileLabel(modelZooStrategy.response_profile)
              )}</span>
            </div>`
          : ""
      }
      ${
        modelZooStrategy?.strategy?.rationale?.length
          ? `<div class="tiny-note">${escapeHtml(
              modelZooStrategy.strategy.rationale.join(state.lang === "zh" ? "；" : "; ")
            )}</div>`
          : modelZooStrategy
            ? `<div class="tiny-note">${escapeHtml(getModelZooStrategyRationale(modelZooStrategy.strategy?.stage))}</div>`
            : ""
      }
      ${
        modelZooStrategy?.strategy?.diagnostics?.family_counts
          ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooFamilyCoverageLabel"))}</strong> ${escapeHtml(
              formatFamilyCounts(modelZooStrategy.strategy.diagnostics.family_counts)
            )}</div>`
          : ""
      }
      ${
        modelZooStrategy?.strategy?.diagnostics?.suppressed_groups?.length
          ? `<div class="tiny-note"><strong>${escapeHtml(td("modelZooSuppressedLabel"))}</strong> ${escapeHtml(
              modelZooStrategy.strategy.diagnostics.suppressed_groups.join(state.lang === "zh" ? "；" : "; ")
            )}</div>`
          : ""
      }
    </div>
    ${
      previewRows
        ? `<table>
            <thead>
              <tr>
                <th>${escapeHtml(td("tableCandidate"))}</th>
                <th>x</th>
                <th>${escapeHtml(td("tablePredictedY"))}</th>
                <th>${escapeHtml(td("tableUncertainty"))}</th>
                <th>${escapeHtml(state.lang === "zh" ? "命中概率" : "Hit probability")}</th>
                <th>${escapeHtml(td("tableAcquisitionScore"))}</th>
              </tr>
            </thead>
            <tbody>${previewRows}</tbody>
          </table>`
        : `<div class="empty-state">${escapeHtml(td("emptyNoOptimizerProposals"))}</div>`
    }
  `;
}

function renderRunBundle() {
  const bundle = state.selectedRunBundle;
  if (!state.selectedTaskId) {
    el.runBundleStatus.textContent = td("runBundleClosed");
    el.runBundlePanel.innerHTML = `<div class="empty-state">${escapeHtml(td("runBundleSelectTask"))}</div>`;
    return;
  }
  if (!bundle) {
    el.runBundleStatus.textContent = td("runBundleClosed");
    el.runBundlePanel.innerHTML = `<div class="empty-state">${escapeHtml(td("runBundleOpenHint"))}</div>`;
    return;
  }

  const completion = getRunCompletionSnapshot(bundle);
  const runLabel = `${bundle.run?.run_kind || "run"} · ${bundle.run?.status || "—"}`;
  el.runBundleStatus.textContent = `${runLabel} · ${completion.ack.label} · ${completion.handoff.label}`;
  const checklistRows = Array.isArray(bundle.checklist) ? bundle.checklist : [];
  const templateRows = Array.isArray(bundle.observation_template) ? bundle.observation_template : [];
  const dashboardMeta = bundle.dashboard || {};
  const dashboardTitle = dashboardMeta.title || td("runCompletionDashboard");
  const dashboardNote =
    dashboardMeta.note ||
    td("runCompletionNote", {
      progress: completion.progress.label,
      ack: completion.ack.label,
      handoff: completion.handoff.label,
    });
  const packageExport = completion.packageExport;
  const qualityReport = bundle.quality_report || {};
  const qualitySummary = qualityReport.summary || {};
  const qualityIssues = Array.isArray(qualityReport.issues) ? qualityReport.issues : [];
  const anomalyTags = Array.isArray(qualityReport.anomaly_tags) ? qualityReport.anomaly_tags.slice(0, 6) : [];
  const autoStrategy = bundle.auto_strategy || {};
  const taskDiagnosticsSummary = bundle.task_diagnostics_summary || {};
  const taskRecommendedRecovery = taskDiagnosticsSummary.recommended_recovery || null;
  const allNextActions = Array.isArray(bundle.next_actions) ? bundle.next_actions : [];
  const nextActions = allNextActions.slice(0, 3);
  const recommendedAction = allNextActions.find((item) => item.action_id === autoStrategy.recommended_action_id) || null;
  const playbookTrace = Array.isArray(bundle.playbook_trace) ? bundle.playbook_trace.slice().reverse().slice(0, 3) : [];
  const latestPlaybook = playbookTrace[0] || null;
  const stats = [
    { label: td("statRun"), value: runLabel, className: "primary" },
    { label: td("statAck"), value: completion.ack.label, className: completion.ack.acknowledged ? "success" : "" },
    { label: td("statHandoff"), value: completion.handoff.label, className: completion.handoff.handedOff ? "success" : "" },
    { label: td("statPackage"), value: packageExport.label, className: packageExport.exported ? "success" : "" },
    { label: td("statDelivery"), value: packageExport.delivered ? td("deliveredYes") : td("deliveredNo"), className: packageExport.delivered ? "success" : "" },
    {
      label: td("statReceipt"),
      value: packageExport.receipt_received ? td("receiptYes") : packageExport.delivered ? td("receiptPending") : td("receiptNo"),
      className: packageExport.receipt_received ? "success" : "",
    },
    { label: td("statObserved"), value: completion.progress.observedCount, className: "" },
    { label: td("statPending"), value: completion.progress.pendingCount, className: "" },
  ];

  el.runBundlePanel.innerHTML = `
    <div class="run-completion-band">
      <div class="run-completion-head">
        <div>
          <p class="eyebrow">${escapeHtml(td("runCompletionDashboard"))}</p>
          <strong>${escapeHtml(dashboardTitle)}</strong>
          <div class="tiny-note">${escapeHtml(dashboardNote)}</div>
        </div>
        <div class="run-completion-chip-row">
          ${stats
            .map(
              (item) =>
                `<span class="run-completion-chip${item.className ? ` ${item.className}` : ""}"><strong>${escapeHtml(
                  item.label
                )}</strong>${escapeHtml(String(item.value))}</span>`
            )
            .join("")}
        </div>
      </div>
      <div class="run-completion-progress">
        <div class="run-completion-progress-head">
          <span>${escapeHtml(td("observationProgress"))}</span>
          <span>${escapeHtml(completion.progress.label)}</span>
        </div>
        <div class="run-completion-progress-bar" aria-hidden="true">
          <span style="width: ${completion.progress.percent}%"></span>
        </div>
        <div class="tiny-note">${escapeHtml(completion.progress.detail)}</div>
      </div>
      <div class="run-completion-insights">
        <div class="run-completion-insight ${escapeHtml(qualityReport.overall_status || "pass")}">
          <div class="run-completion-insight-head">
            <strong>${escapeHtml(td("qualityGateTitle"))}</strong>
            <span class="tiny-note">${escapeHtml(qualitySummary.label || td("qualityPass"))}</span>
          </div>
          <div class="tiny-note">${escapeHtml(qualitySummary.message || td("qualityNoIssue"))}</div>
          <div class="run-completion-issue-row">
            <span class="run-completion-chip"><strong>warn</strong>${escapeHtml(String(qualityReport.severity_counts?.warn ?? 0))}</span>
            <span class="run-completion-chip"><strong>fail</strong>${escapeHtml(String(qualityReport.severity_counts?.fail ?? 0))}</span>
            <span class="run-completion-chip"><strong>pending</strong>${escapeHtml(String(qualityReport.pending_row_count ?? 0))}</span>
            <span class="run-completion-chip"><strong>meta</strong>${escapeHtml(
              `${formatPercent((qualityReport.metadata_completion_ratio ?? 1) * 100)}`
            )}</span>
          </div>
          ${
            anomalyTags.length
              ? `<div class="run-completion-issue-row">
                  ${anomalyTags
                    .map(
                      (item) => `
                        <span class="run-completion-chip${item.severity === "fail" ? " fail" : item.severity === "warn" ? " warn" : ""}">
                          <strong>${escapeHtml(item.code || "tag")}</strong>${escapeHtml(item.label || "—")}
                        </span>
                      `
                    )
                    .join("")}
                </div>`
              : ``
          }
          ${
            qualityIssues.length
              ? `<details class="run-completion-detail">
                  <summary>${escapeHtml(state.lang === "zh" ? "查看问题" : "View issues")}</summary>
                  <div class="run-completion-detail-list">
                    ${qualityIssues
                      .map(
                        (item) => `
                          <div class="tiny-note">
                            <strong>${escapeHtml(item.code || "issue")}</strong> · ${escapeHtml(item.message || "—")} (${escapeHtml(
                              String(item.count ?? 0)
                            )})
                          </div>
                        `
                      )
                      .join("")}
                  </div>
                </details>`
              : `<div class="tiny-note">${escapeHtml(td("qualityNoIssueDetail"))}</div>`
          }
        </div>
        <div class="run-completion-insight">
          <div class="run-completion-insight-head">
            <strong>${escapeHtml(td("nextActionsTitle"))}</strong>
            <span class="tiny-note">${escapeHtml(String(nextActions.length))} ${escapeHtml(state.lang === "zh" ? "条" : "items")}</span>
          </div>
          <div class="tiny-note">
            ${escapeHtml(autoStrategy.label || td("autoStrategyMonitor"))} · ${escapeHtml(autoStrategy.reason || td("autoStrategyNone"))}
          </div>
          ${
            taskRecommendedRecovery?.action_id
              ? `<div class="tiny-note">${escapeHtml(
                  `${state.lang === "zh" ? "任务级建议" : "Task recommendation"} · ${getSearchRecoveryLabel(
                    taskRecommendedRecovery.action_id
                  )}`
                )}</div>`
              : ``
          }
          ${
            taskRecommendedRecovery?.reason
              ? `<div class="tiny-note">${escapeHtml(taskRecommendedRecovery.reason)}</div>`
              : ``
          }
          ${
            taskRecommendedRecovery?.context
              ? `<div class="tiny-note">${escapeHtml(
                  `${state.lang === "zh" ? "依据" : "Basis"} · ${
                    [
                      taskRecommendedRecovery.context.latest_search_health
                        ? `${state.lang === "zh" ? "搜索健康" : "Search health"} ${getSearchHealthLabel(
                            taskRecommendedRecovery.context.latest_search_health
                          )}`
                        : null,
                      taskRecommendedRecovery.context.latest_batch_quality
                        ? `${state.lang === "zh" ? "批次质量" : "Batch quality"} ${getBatchQualityLabel(
                            taskRecommendedRecovery.context.latest_batch_quality
                          )}`
                        : null,
                      taskRecommendedRecovery.context.latest_missing_roles?.length
                        ? `${state.lang === "zh" ? "构成缺口" : "Composition gap"} ${formatRoleGap(
                            taskRecommendedRecovery.context.latest_missing_roles.reduce((acc, role) => {
                              acc[role] = 1;
                              return acc;
                            }, {})
                          )}`
                        : null,
                    ]
                      .filter(Boolean)
                      .join(" · ") || "—"
                  }`
                )}</div>`
              : ``
          }
          <div class="run-completion-issue-row">
            <span class="run-completion-chip${autoStrategy.blocking ? " fail" : " primary"}">
              <strong>${escapeHtml(td("decisionLabel"))}</strong>${escapeHtml(autoStrategy.decision || "monitor_progress")}
            </span>
            <span class="run-completion-chip">
              <strong>${escapeHtml(td("handoffLabel"))}</strong>${escapeHtml(autoStrategy.allow_handoff ? td("allowText") : td("holdText"))}
            </span>
            <span class="run-completion-chip">
              <strong>${escapeHtml(td("nextBatchLabel"))}</strong>${escapeHtml(autoStrategy.allow_next_batch ? td("allowText") : td("holdText"))}
            </span>
          </div>
          ${
            nextActions.length
              ? `<div class="run-next-action-list">
                  ${nextActions
                    .map(
                      (item) => `
                        <div class="run-next-action">
                          <strong>${escapeHtml(item.label || item.action_id || "action")}</strong>
                          <div class="tiny-note">${escapeHtml(item.reason || "—")}</div>
                        </div>
                      `
                    )
                    .join("")}
                </div>`
              : `<div class="tiny-note">${escapeHtml(td("nextActionsNone"))}</div>`
          }
        </div>
        <div class="run-completion-insight">
          <div class="run-completion-insight-head">
            <strong>${escapeHtml(td("playbookTraceTitle"))}</strong>
            <span class="tiny-note">${escapeHtml(String(playbookTrace.length))} ${escapeHtml(state.lang === "zh" ? "次" : "runs")}</span>
          </div>
          ${
            latestPlaybook
              ? `<details class="run-completion-detail" open>
                  <summary>${escapeHtml(td("recentExecutionDetail"))}</summary>
                  <div class="run-completion-detail-list">
                    ${(latestPlaybook.steps || [])
                      .map(
                        (step, index) => `
                          <div class="run-next-action">
                            <strong>${escapeHtml(`${index + 1}. ${step.label || step.action_id || "step"}`)}</strong>
                            <div class="tiny-note">${escapeHtml(step.decision || "—")} · ${escapeHtml(formatDate(step.executed_at))}</div>
                            <div class="tiny-note">${escapeHtml(td("inputSummaryPrefix"))}: ${escapeHtml(
                              `actor=${step.input_summary?.actor || "system"} · stage=${step.input_summary?.run_stage || "—"} · pending=${step.input_summary?.pending_count ?? "—"} · mode=${step.input_summary?.search_mode || "—"} · batch=${step.input_summary?.batch_quality || "—"}`
                            )}</div>
                            <div class="tiny-note">${escapeHtml(td("outputSummaryPrefix"))}: ${escapeHtml(
                              Object.entries(step.output_summary || {})
                                .map(([key, value]) => `${key}=${String(value)}`)
                                .join(" · ") || "—"
                            )}</div>
                          </div>
                        `
                      )
                      .join("")}
                  </div>
                </details>`
              : ``
          }
          ${
            playbookTrace.length
              ? `<div class="run-next-action-list">
                  ${playbookTrace
                    .map(
                      (item) => `
                        <div class="run-next-action">
                          <strong>${escapeHtml(item.playbook_id || "playbook")} · ${escapeHtml(item.stop_reason || "—")}</strong>
                          <div class="tiny-note">${escapeHtml(formatDate(item.executed_at))} · ${escapeHtml(item.actor || "system")} · ${escapeHtml(
                            `${item.step_count || 0} steps`
                          )}</div>
                          <div class="tiny-note">${escapeHtml(
                            (item.steps || []).map((step) => step.label || step.action_id || "step").join(" -> ") || "—"
                          )}</div>
                        </div>
                      `
                    )
                    .join("")}
                </div>`
              : `<div class="tiny-note">${escapeHtml(td("noPlaybookTrace"))}</div>`
          }
        </div>
      </div>
      <div class="run-completion-actions">
        <div class="run-completion-form">
          <label class="run-bundle-ack-field">
            <span>${escapeHtml(td("actorField"))}</span>
            <input
              id="runBundleAckActorInput"
              type="text"
              placeholder="${escapeHtml(td("optionalPlaceholder"))}"
              value="${escapeHtml(state.selectedRunAckActor || completion.ack.actor || completion.handoff.actor || "")}"
            />
          </label>
          <label class="run-bundle-ack-field run-bundle-ack-note">
            <span>${escapeHtml(td("noteField"))}</span>
            <textarea id="runBundleAckNoteInput" rows="2" placeholder="${escapeHtml(td("optionalPlaceholder"))}">${escapeHtml(
              state.selectedRunAckNote || completion.ack.note || completion.handoff.note || ""
            )}</textarea>
          </label>
          <label class="run-bundle-ack-field run-bundle-delivery-target">
            <span>${escapeHtml(td("deliveryTargetField"))}</span>
            <input
              id="runBundleDeliveryTargetInput"
              type="text"
              placeholder="./data/drop"
              value="${escapeHtml(state.selectedRunDeliveryTarget || packageExport.deliveryTarget || "./data/drop")}"
            />
          </label>
        </div>
        <div class="run-completion-button-row">
          <button data-run-bundle-action="execute-playbook" class="ghost-button" ${
            state.selectedRunId && recommendedAction?.executable ? "" : "disabled"
          }>${escapeHtml(td("btnExecutePlaybook"))}</button>
          <button data-run-bundle-action="execute-recommended" class="ghost-button" ${
            state.selectedRunId && recommendedAction?.executable ? "" : "disabled"
          }>${escapeHtml(recommendedAction?.label || td("btnExecuteRecommended"))}</button>
          <button data-run-bundle-action="load-template" class="ghost-button" ${
            templateRows.length ? "" : "disabled"
          }>${escapeHtml(td("btnLoadObservationTemplate"))}</button>
          <button data-run-bundle-action="acknowledge" class="ghost-button" ${
            state.selectedRunId ? "" : "disabled"
          }>${escapeHtml(td("btnAcknowledge"))}</button>
          <button data-run-bundle-action="handoff" class="ghost-button" ${
            state.selectedRunId ? "" : "disabled"
          }>${escapeHtml(td("btnHandoff"))}</button>
          <button data-run-bundle-action="deliver-package" class="ghost-button" ${
            state.selectedRunId && completion.packageExport.downloadable ? "" : "disabled"
          }>${escapeHtml(td("btnDeliverPackage"))}</button>
          <button data-run-bundle-action="sync-delivery-receipt" class="ghost-button" ${
            state.selectedRunId && completion.packageExport.delivered ? "" : "disabled"
          }>${escapeHtml(td("btnSyncReceipt"))}</button>
          <button data-run-bundle-action="download-package" class="ghost-button" ${
            state.selectedRunId && completion.packageExport.downloadable ? "" : "disabled"
          }>${escapeHtml(td("btnDownloadPackage"))}</button>
        </div>
      </div>
      <div class="tiny-note run-bundle-note">
        ${
          packageExport.receipt_received
            ? escapeHtml(
                td("receiptSynced", {
                  by: packageExport.receipt_received_by || "external",
                  at: packageExport.receipt_received_at ? formatDate(packageExport.receipt_received_at) : "—",
                })
              )
            : packageExport.delivered
            ? escapeHtml(
                td("deliveryLatest", {
                  connector: packageExport.deliveryConnector || "filesystem_drop",
                  target: packageExport.deliveryTarget || "—",
                  timeSuffix: packageExport.deliveredAt ? ` · ${formatDate(packageExport.deliveredAt)}` : "",
                })
              )
            : td("runBundleExternalRecord")
        }
      </div>
    </div>
    <details class="run-bundle-checklist">
      <summary>
        <strong>${escapeHtml(td("checklistTitle"))}</strong>
        <span class="tiny-note">${escapeHtml(td("checklistRows", { count: checklistRows.length }))}</span>
      </summary>
      ${
        checklistRows.length
          ? `
            <div class="run-bundle-table">
              <table>
                <thead>
                  <tr>
                    <th>Proposal ID</th>
                    <th>${escapeHtml(td("tableBatch"))}</th>
                    <th>${escapeHtml(td("badgeEquipment"))}</th>
                    <th>${escapeHtml(td("tableOperator"))}</th>
                    <th>${escapeHtml(td("tableFidelity"))}</th>
                    <th>x</th>
                    <th>${escapeHtml(td("tablePredictedY"))}</th>
                  </tr>
                </thead>
                <tbody>
                  ${checklistRows
                    .map(
                      (row) => `
                        <tr>
                          <td><span class="pill">${escapeHtml(row.proposal_id)}</span></td>
                          <td>${escapeHtml(row.batch_no || "—")}</td>
                          <td>${escapeHtml(row.equipment_id || "—")}</td>
                          <td>${escapeHtml(row.operator || "—")}</td>
                          <td>${escapeHtml(row.fidelity_level || "—")}</td>
                          <td>${escapeHtml((row.x || []).map((value) => formatNumber(value)).join(", "))}</td>
                          <td>${escapeHtml(formatNumber(row.predicted_y))}</td>
                        </tr>
                      `
                    )
                    .join("")}
                </tbody>
              </table>
            </div>
          `
          : `<div class="empty-state">${escapeHtml(td("checklistEmpty"))}</div>`
      }
    </details>
  `;
}

async function loadRunBundle(runId) {
  if (!state.selectedTaskId || !runId) {
    return;
  }
  state.selectedRunId = runId;
  state.selectedRunBundle = null;
  state.selectedRunAckActor = "";
  state.selectedRunAckNote = "";
  renderOperations();
  setActionFeedback(td("loadingRunBundle"));
  const url = new URL(
    `/tasks/${encodeURIComponent(state.selectedTaskId)}/runs/${encodeURIComponent(runId)}/bundle`,
    window.location.origin
  );
  if (el.observationPresetSelect.value) {
    url.searchParams.set("preset", el.observationPresetSelect.value);
  }
  const bundle = await fetchJson(url.toString());
  state.selectedRunBundle = bundle;
  const completion = getRunCompletionSnapshot(bundle);
  state.selectedRunAckActor = completion.ack.actor || completion.handoff.actor || "";
  state.selectedRunAckNote = completion.ack.note || completion.handoff.note || "";
  state.selectedRunDeliveryTarget = completion.packageExport.deliveryTarget || state.selectedRunDeliveryTarget || "./data/drop";
  renderOperations();
  setActionFeedback(td("runBundleOpened", { runId: bundle.run?.run_id || runId }));
}

function renderEmptyDashboard() {
  state.taskConfig = null;
  state.recommendedModelZoo = null;
  state.taskConfigVersions = [];
  state.selectedRunId = null;
  state.selectedRunBundle = null;
  state.selectedRunAckActor = "";
  state.selectedRunAckNote = "";
  state.selectedRunDeliveryTarget = "./data/drop";
  state.pendingObservationCsvText = null;
  state.observationImportPreview = null;
  const projectSummary = state.selectedProjectReport?.summary;
  if (projectSummary) {
    el.taskTitle.textContent = td("projectTitle", { projectName: projectSummary.project_name });
    el.taskSubtitle.textContent = td("projectSubtitle", {
      projectId: projectSummary.project_id,
      taskCount: projectSummary.task_count,
      experimentCount: projectSummary.total_completed_experiments,
      cost: formatNumber(projectSummary.total_experiment_cost),
    });
    const metrics = [
      [td("projectMetricTasks"), projectSummary.task_count],
      [td("projectMetricActive"), projectSummary.active_task_count],
      [td("projectMetricSucceeded"), projectSummary.succeeded_task_count],
      [td("projectMetricExperiments"), projectSummary.total_completed_experiments],
      [td("projectMetricPending"), projectSummary.total_open_proposals],
      [td("projectMetricCost"), formatNumber(projectSummary.total_experiment_cost)],
    ];
    el.summaryMetrics.innerHTML = metrics
      .map(
        ([label, value]) => `
          <div class="metric-strip">
            <span class="tiny-note">${escapeHtml(label)}</span>
            <strong class="tiny-value">${escapeHtml(String(value ?? "—"))}</strong>
          </div>
        `
      )
      .join("");
    const taskRows = (state.selectedProjectReport?.tasks || [])
      .slice()
      .sort((left, right) => {
        const leftError = left.best_error === null || left.best_error === undefined ? Number.POSITIVE_INFINITY : Number(left.best_error);
        const rightError =
          right.best_error === null || right.best_error === undefined ? Number.POSITIVE_INFINITY : Number(right.best_error);
        return leftError - rightError;
      })
      .map(
        (item) => `
          <tr>
            <td>${escapeHtml(item.task_name || item.task_id)}</td>
            <td><span class="pill">${escapeHtml(item.status || "—")}</span></td>
            <td>${escapeHtml(String(item.completed_experiments ?? 0))}</td>
            <td>${escapeHtml(String(item.open_proposals ?? 0))}</td>
            <td>${escapeHtml(formatNumber(item.best_error))}</td>
            <td>${escapeHtml(formatNumber(item.total_experiment_cost))}</td>
          </tr>
        `
      )
      .join("");
    el.iterationOverview.innerHTML = `
      <div class="metric-strip">
        <span class="tiny-note">${escapeHtml(td("projectMetricBestTask"))}</span>
        <strong class="tiny-value">${escapeHtml(projectSummary.best_task_name || projectSummary.best_task_id || "—")}</strong>
      </div>
      <div class="metric-strip">
        <span class="tiny-note">${escapeHtml(td("projectMetricBestGap"))}</span>
        <strong class="tiny-value">${escapeHtml(formatNumber(projectSummary.best_error))}</strong>
      </div>
    `;
    el.iterationRecords.innerHTML = taskRows
      ? `
        <table>
          <thead>
            <tr>
              <th>${escapeHtml(td("taskSelectLabel"))}</th>
              <th>${escapeHtml(td("tableStatus"))}</th>
              <th>${escapeHtml(td("summaryMetricsCompleted"))}</th>
              <th>${escapeHtml(td("projectMetricPending"))}</th>
              <th>${escapeHtml(td("projectMetricBestGap"))}</th>
              <th>${escapeHtml(td("projectMetricCost"))}</th>
            </tr>
          </thead>
          <tbody>${taskRows}</tbody>
        </table>
      `
      : `<div class="empty-state">${escapeHtml(td("noProjectLedger"))}</div>`;
  } else {
    el.taskTitle.textContent = td("noDisplayTask");
    el.taskSubtitle.textContent = td("noDisplayTaskSubtitle");
    el.summaryMetrics.innerHTML = "";
    el.iterationOverview.innerHTML = `<div class="empty-state">${escapeHtml(td("noReport"))}</div>`;
    el.iterationRecords.innerHTML = "";
  }
  renderModelZooWorkspacePanels(null);
  el.modelMetrics.innerHTML = `<div class="empty-state">${escapeHtml(td("noModelMetrics"))}</div>`;
  if (state.projectExperiments.length) {
    const rows = state.projectExperiments
      .map(
        (item) => `
          <tr>
            <td>${escapeHtml(item.task_name || item.task_id || "—")}</td>
            <td>${escapeHtml(item.batch_no || "—")}</td>
            <td>${escapeHtml(item.equipment_id || "—")}</td>
            <td>${escapeHtml(item.operator || "—")}</td>
            <td>${escapeHtml(item.fidelity_level || "—")}</td>
            <td>${escapeHtml(formatNumber(item.y_real))}</td>
            <td>${escapeHtml(formatNumber(item.experiment_cost))}</td>
            <td>${escapeHtml(formatDate(item.observed_at))}</td>
          </tr>
        `
      )
      .join("");
    el.experimentTable.innerHTML = `
      <table>
        <thead>
          <tr>
            <th>${escapeHtml(td("taskSelectLabel"))}</th>
            <th>${escapeHtml(td("tableBatch"))}</th>
            <th>${escapeHtml(td("badgeEquipment"))}</th>
            <th>${escapeHtml(td("tableOperator"))}</th>
            <th>${escapeHtml(td("tableFidelity"))}</th>
            <th>${escapeHtml(td("tableActualY"))}</th>
            <th>${escapeHtml(td("tableCost"))}</th>
            <th>${escapeHtml(td("tableTime"))}</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  } else {
    el.experimentTable.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoExperimentRecords"))}</div>`;
  }
  el.pendingProposalTable.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoPendingProposalProject"))}</div>`;
  el.runSessionTable.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoRunSessionProject"))}</div>`;
  el.eventTimeline.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoEventsProject"))}</div>`;
  el.experimentCount.textContent = String(state.projectExperiments.length || 0);
  el.pendingCount.textContent = "0";
  el.observationInput.value = "";
  el.observationPresetSelect.innerHTML = `<option value="">${escapeHtml(td("observationPresetDefault"))}</option>`;
  el.executionChecklist.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoChecklist"))}</div>`;
  el.runBundleStatus.textContent = td("runBundleClosed");
  el.runBundlePanel.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoRunBundle"))}</div>`;
  el.observationImportPreview.innerHTML = "";
  el.configVersionList.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoConfigVersions"))}</div>`;
  el.configDiffPanel.innerHTML = `<div class="empty-state">${escapeHtml(td("emptySelectVersionDiff"))}</div>`;
}

function renderConfigVersions() {
  if (!state.selectedTaskId || !state.taskConfigVersions.length) {
    el.configVersionList.innerHTML = `<div class="empty-state">${escapeHtml(td("emptyNoConfigVersions"))}</div>`;
    el.configDiffPanel.innerHTML = `<div class="empty-state">${escapeHtml(td("emptySelectVersionDiff"))}</div>`;
    return;
  }
  el.configVersionList.innerHTML = state.taskConfigVersions
    .map(
      (item) => `
        <div class="guided-card">
          <strong>v${escapeHtml(String(item.version_no))} · ${escapeHtml(item.source)}</strong>
          <span class="tiny-note">${escapeHtml(item.validation_status)} · ${escapeHtml(formatDate(item.created_at))}</span>
          <div class="tiny-note">${escapeHtml(item.notes || "—")}</div>
          <div class="guided-inline-action">
            <button class="ghost-button" data-config-action="load-snapshot" data-snapshot-id="${escapeHtml(item.snapshot_id)}">${escapeHtml(td("configVersionLoad"))}</button>
            <button class="ghost-button" data-config-action="compare-snapshot" data-snapshot-id="${escapeHtml(item.snapshot_id)}">${escapeHtml(td("configVersionCompare"))}</button>
            <button class="ghost-button" data-config-action="rollback-snapshot" data-snapshot-id="${escapeHtml(item.snapshot_id)}">${escapeHtml(td("configVersionRollback"))}</button>
          </div>
        </div>
      `
    )
    .join("");
}

function renderObservationPresets() {
  const presets = state.taskConfig?.metadata?.batch_templates || [];
  const previousValue = el.observationPresetSelect.value;
  el.observationPresetSelect.innerHTML = "";
  const baseOption = document.createElement("option");
  baseOption.value = "";
  baseOption.textContent = td("observationPresetDefault");
  el.observationPresetSelect.appendChild(baseOption);
  presets.forEach((item) => {
    const option = document.createElement("option");
    option.value = item.name;
    option.textContent = item.label || item.name;
    el.observationPresetSelect.appendChild(option);
  });
  if (presets.some((item) => item.name === previousValue)) {
    el.observationPresetSelect.value = previousValue;
  }
}

function getSelectedBatchTemplate() {
  const presets = state.taskConfig?.metadata?.batch_templates || [];
  const selectedName = el.observationPresetSelect.value;
  return presets.find((item) => item.name === selectedName) || presets[0] || null;
}

function getExecutionContextDefaults() {
  const defaults = { ...(state.taskConfig?.metadata?.default_observation || {}) };
  const preset = getSelectedBatchTemplate();
  if (preset) {
    defaults.batch_no_prefix = preset.batch_no_prefix || defaults.batch_no_prefix;
    defaults.equipment_id = preset.equipment_id || defaults.equipment_id;
    defaults.operator = preset.operator || defaults.operator;
    defaults.fidelity_level = preset.fidelity_level || defaults.fidelity_level;
    defaults.tags = [...(preset.tags || defaults.tags || [])];
    defaults.conditions = { ...(defaults.conditions || {}), ...(preset.conditions || {}) };
    defaults.metadata = { ...(defaults.metadata || {}), ...(preset.metadata || {}) };
  }
  return { preset, defaults };
}

function buildExecutionChecklistMarkup() {
  const proposals = state.pendingProposals || [];
  if (!state.selectedTaskId) {
    return `<div class="empty-state">${escapeHtml(td("runBundleSelectTask"))}</div>`;
  }
  if (!proposals.length) {
    return `<div class="empty-state">${escapeHtml(state.lang === "zh" ? "当前没有待执行提议，可先触发生成提议。" : "No pending proposals. Trigger propose first.")}</div>`;
  }

  const { preset, defaults } = getExecutionContextDefaults();
  const batchPrefix = defaults.batch_no_prefix || "BATCH";
  const templateLabel = preset?.label || preset?.name || td("observationPresetDefault");
  const templateDetail = preset
    ? `${templateLabel} · ${preset.equipment_id || defaults.equipment_id || "—"} · ${preset.operator || defaults.operator || "—"}`
    : td("checklistDefaultObservation");
  const metaChips = [
    [td("badgeTemplate"), templateLabel],
    [td("badgeBatchPrefix"), batchPrefix],
    [td("badgeEquipment"), defaults.equipment_id || "—"],
    [td("tableOperator"), defaults.operator || "—"],
    [td("badgeFidelity"), defaults.fidelity_level || "—"],
    [td("tableTags"), (defaults.tags || []).join(", ") || "—"],
  ];

  const rows = proposals
    .map(
      (proposal) => `
        <tr>
          <td><span class="pill">${escapeHtml(proposal.proposal_id)}</span></td>
          <td>${escapeHtml(String(proposal.iteration_index))}</td>
          <td>${escapeHtml(`${batchPrefix}-${proposal.iteration_index}`)}</td>
          <td>${escapeHtml((proposal.x || []).map((value) => formatNumber(value)).join(", "))}</td>
          <td>${escapeHtml(defaults.equipment_id || "—")}</td>
          <td>${escapeHtml(defaults.operator || "—")}</td>
          <td>${escapeHtml(templateLabel)}</td>
          <td>${escapeHtml(formatNumber(proposal.predicted_y))}</td>
        </tr>
      `
    )
    .join("");

  return `
    <div class="checklist-summary">
      <strong>${escapeHtml(td("checklistContextTitle"))}</strong>
      <div class="tiny-note">${escapeHtml(templateDetail)}</div>
      <div class="checklist-meta-row">
        ${metaChips
          .map(
            ([label, value]) =>
              `<span class="checklist-badge${label === td("badgeTemplate") ? " success" : ""}"><strong>${escapeHtml(label)}</strong>${escapeHtml(String(value))}</span>`
          )
          .join("")}
      </div>
    </div>
    <div class="checklist-table">
      <table>
        <thead>
          <tr>
            <th>Proposal ID</th>
            <th>${escapeHtml(td("tableIteration"))}</th>
            <th>${escapeHtml(td("tableBatch"))}</th>
            <th>x</th>
            <th>${escapeHtml(td("badgeEquipment"))}</th>
            <th>${escapeHtml(td("tableOperator"))}</th>
            <th>${escapeHtml(td("tableBatchTemplate"))}</th>
            <th>${escapeHtml(td("tablePredictedY"))}</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  `;
}

function buildConfigDiffMarkup(snapshotConfig, currentConfig) {
  const sections = [];
  const baseLines = [];
  [
    ["project_id", snapshotConfig.project_id, currentConfig.project_id],
    ["task_name", snapshotConfig.task_name, currentConfig.task_name],
    ["target_y", snapshotConfig.target_y, currentConfig.target_y],
    ["tolerance", snapshotConfig.tolerance, currentConfig.tolerance],
    ["optimizer_backend", snapshotConfig.optimizer_backend, currentConfig.optimizer_backend],
    ["acquisition_strategy", snapshotConfig.acquisition_strategy, currentConfig.acquisition_strategy],
    ["candidate_generator", snapshotConfig.candidate_generator, currentConfig.candidate_generator],
    ["optimizer_strategy", snapshotConfig.optimizer_strategy, currentConfig.optimizer_strategy],
    ["model_zoo", snapshotConfig.model_zoo, currentConfig.model_zoo],
    ["batch_size", snapshotConfig.batch_size, currentConfig.batch_size],
    ["initial_samples", snapshotConfig.initial_samples, currentConfig.initial_samples],
    ["candidate_pool_size", snapshotConfig.candidate_pool_size, currentConfig.candidate_pool_size],
  ].forEach(([label, left, right]) => {
    if (JSON.stringify(left) !== JSON.stringify(right)) {
      baseLines.push(`${label}: ${JSON.stringify(left)} -> ${JSON.stringify(right)}`);
    }
  });
  if (baseLines.length) {
    sections.push(`<div class="validation-card"><strong>${escapeHtml(td("configDiffBase"))}</strong><div>${escapeHtml(baseLines.join(" ; "))}</div></div>`);
  }
  const variableLines = [];
  const maxVariableCount = Math.max((snapshotConfig.variables || []).length, (currentConfig.variables || []).length);
  for (let index = 0; index < maxVariableCount; index += 1) {
    const left = (snapshotConfig.variables || [])[index];
    const right = (currentConfig.variables || [])[index];
    if (JSON.stringify(left || null) !== JSON.stringify(right || null)) {
      variableLines.push(`${state.lang === "zh" ? "变量" : "Variable"} #${index + 1}: ${JSON.stringify(left || null)} -> ${JSON.stringify(right || null)}`);
    }
  }
  if (variableLines.length) {
    sections.push(`<div class="validation-card"><strong>${escapeHtml(td("configDiffVariables"))}</strong><div>${escapeHtml(variableLines.join(" ; "))}</div></div>`);
  }
  const constraintLines = [];
  const maxConstraintCount = Math.max((snapshotConfig.constraints || []).length, (currentConfig.constraints || []).length);
  for (let index = 0; index < maxConstraintCount; index += 1) {
    const left = (snapshotConfig.constraints || [])[index];
    const right = (currentConfig.constraints || [])[index];
    if (JSON.stringify(left || null) !== JSON.stringify(right || null)) {
      constraintLines.push(`${state.lang === "zh" ? "约束" : "Constraint"} #${index + 1}: ${JSON.stringify(left || null)} -> ${JSON.stringify(right || null)}`);
    }
  }
  if (constraintLines.length) {
    sections.push(`<div class="validation-card"><strong>${escapeHtml(td("configDiffConstraints"))}</strong><div>${escapeHtml(constraintLines.join(" ; "))}</div></div>`);
  }
  const observationLeft = snapshotConfig.metadata?.default_observation || {};
  const observationRight = currentConfig.metadata?.default_observation || {};
  if (JSON.stringify(observationLeft) !== JSON.stringify(observationRight)) {
    sections.push(
      `<div class="validation-card"><strong>${escapeHtml(td("configDiffObservation"))}</strong><div>${escapeHtml(
        `${JSON.stringify(observationLeft)} -> ${JSON.stringify(observationRight)}`
      )}</div></div>`
    );
  }
  if (!sections.length) {
    return `<div class="validation-card"><strong>${escapeHtml(td("configDiffTitle"))}</strong><div>${escapeHtml(td("configDiffIdentical"))}</div></div>`;
  }
  return sections.join("");
}

function normalizePreviewIssue(issue) {
  if (issue === null || issue === undefined) {
    return td("unknownError");
}
  if (typeof issue === "string") {
    return issue;
  }
  return issue.message || issue.reason || JSON.stringify(issue);
}

function getPreviewRowIssues(row, previewErrors = []) {
  const issues = [];
  if (Array.isArray(row.errors)) {
    row.errors.forEach((issue) => {
      issues.push(normalizePreviewIssue(issue));
    });
  }
  if (!issues.length) {
    const rowNo = row.row_no ?? row.row ?? null;
    if (rowNo !== null) {
      previewErrors
        .filter((issue) => Number(issue.row_no) === Number(rowNo))
        .forEach((issue) => issues.push(normalizePreviewIssue(issue)));
    }
  }
  return issues;
}

function buildObservationImportPreviewMarkup(preview) {
  if (!preview) {
    return "";
  }
  const rows = Array.isArray(preview.rows) ? preview.rows : [];
  const previewErrors = Array.isArray(preview.errors) ? preview.errors : [];
  const qualityGate = preview.quality_gate || {};
  const recommendedAction = preview.recommended_action || {};
  const previewTags = Array.isArray(qualityGate.anomaly_tags) ? qualityGate.anomaly_tags.slice(0, 5) : [];
  const passedRows = [];
  const failedRows = [];

  rows.forEach((row, index) => {
    const rowNo = row.row_no ?? row.row ?? index + 1;
    const issues = getPreviewRowIssues({ ...row, row_no: rowNo }, previewErrors);
    if (issues.length) {
      failedRows.push({ ...row, row_no: rowNo, issues });
      return;
    }
    passedRows.push({ ...row, row_no: rowNo });
  });

  if (!rows.length && previewErrors.length) {
    previewErrors.forEach((issue) => {
      failedRows.push({
        row_no: issue.row_no ?? "—",
        proposal_id: issue.proposal_id || "—",
        issues: [normalizePreviewIssue(issue)],
      });
    });
  }

  const summaryCard = `
    <div class="validation-card${preview.can_import ? "" : " warning"} preflight-summary">
      <strong>${escapeHtml(td("csvPreflightTitle"))}</strong>
      <div>${escapeHtml(
        td("csvPreflightSummary", {
          rowCount: preview.row_count,
          validCount: preview.valid_row_count,
          invalidCount: preview.invalid_row_count,
        })
      )}</div>
      <div class="tiny-note">${escapeHtml(
        td("qualityGateLine", { label: qualityGate.label || td("qualityPass"), message: qualityGate.message || "—" })
      )}</div>
      <div class="tiny-note">${escapeHtml(
        td("recommendedActionLine", { label: recommendedAction.label || "—", reason: recommendedAction.reason || "—" })
      )}</div>
      ${
        previewTags.length
          ? `<div class="run-completion-issue-row">
              ${previewTags
                .map(
                  (item) => `
                    <span class="run-completion-chip${item.severity === "fail" ? " fail" : item.severity === "warn" ? " warn" : ""}">
                      <strong>${escapeHtml(item.code || "tag")}</strong>${escapeHtml(item.label || "—")}
                    </span>
                  `
                )
                .join("")}
            </div>`
          : ""
      }
      <div class="tiny-note">${escapeHtml(preview.can_import ? td("csvImportAllowed") : td("csvImportBlocked"))}</div>
    </div>
  `;

  const passedSection = `
    <div class="preflight-group success">
      <div class="preflight-group-head">
        <strong>${escapeHtml(td("preflightPassed"))}</strong>
        <span class="tiny-note">${passedRows.length} ${escapeHtml(state.lang === "zh" ? "行" : "rows")}</span>
      </div>
      ${
        passedRows.length
          ? `<div class="preflight-group-list">
              ${passedRows
                .map(
                  (row) => `
                    <div class="preflight-row">
                      <strong>${escapeHtml(
                        td("preflightRowLine", { rowNo: String(row.row_no), proposalId: row.proposal_id || "—" })
                      )}</strong>
                      <div class="tiny-note">${escapeHtml(
                        td("preflightRowMeta", {
                          batchNo: row.batch_no || "—",
                          equipmentId: row.equipment_id || "—",
                          operator: row.operator || "—",
                          yReal: formatNumber(row.y_real),
                        })
                      )}</div>
                    </div>
                  `
                )
                .join("")}
            </div>`
          : `<div class="empty-state">${escapeHtml(td("preflightNoPassedRows"))}</div>`
      }
    </div>
  `;

  const failedSection = `
    <div class="preflight-group error">
      <div class="preflight-group-head">
        <strong>${escapeHtml(td("preflightFailed"))}</strong>
        <span class="tiny-note">${failedRows.length} ${escapeHtml(state.lang === "zh" ? "行" : "rows")}</span>
      </div>
      ${
        failedRows.length
          ? `<div class="preflight-group-list">
              ${failedRows
                .map(
                  (row) => `
                    <div class="preflight-row">
                      <strong>${escapeHtml(
                        td("preflightRowLine", { rowNo: String(row.row_no), proposalId: row.proposal_id || "—" })
                      )}</strong>
                      <ul class="preflight-reasons">
                        ${row.issues
                          .map((issue) => `<li>${escapeHtml(issue)}</li>`)
                          .join("")}
                      </ul>
                    </div>
                  `
                )
                .join("")}
            </div>`
          : `<div class="empty-state">${escapeHtml(td("preflightNoFailedRows"))}</div>`
      }
    </div>
  `;

  return `
    ${summaryCard}
    <div class="preflight-groups">
      ${passedSection}
      ${failedSection}
    </div>
  `;
}

function showError(error) {
  console.error(error);
  el.taskSubtitle.textContent = td("errorLoadFailed", { message: error.message });
  setActionFeedback(td("errorActionFailed", { message: error.message }), true);
}

function getDefaultTaskTemplate() {
  const seed = Date.now().toString().slice(-6);
  return {
    project_id: state.selectedProjectId || "default",
    task_id: `task-${seed}`,
    task_name: "New Inverse Optimization Task",
    target_y: 80,
    tolerance: 1,
    acquisition_strategy: "goal_ucb",
    candidate_generator: "hybrid",
    optimizer_backend: "builtin",
    optimizer_strategy: "ranked_pool",
    model_zoo: [],
    batch_size: 4,
    initial_samples: 8,
    candidate_pool_size: 256,
    max_iterations: 8,
    exploration_weight: 0.45,
    diversity_weight: 0.2,
    random_seed: 11,
    variables: [
      {
        name: "x1",
        lower_bound: 0,
        upper_bound: 100,
        kind: "continuous",
      },
      {
        name: "x2",
        lower_bound: 0,
        upper_bound: 1,
        kind: "continuous",
      },
    ],
    constraints: [],
    metadata: {},
  };
}

function hydrateTemplatePayload(payload) {
  const suffix = Date.now().toString().slice(-6);
  return {
    ...payload,
    project_id: payload.project_id || state.selectedProjectId || "default",
    task_id: `${payload.task_id}-${suffix}`,
    metadata: {
      ...(payload.metadata || {}),
      loaded_from_template: true,
    },
  };
}

function buildTemplateOverrides() {
  const overrides = {};
  if (el.templateTaskIdInput.value.trim()) {
    overrides.task_id = el.templateTaskIdInput.value.trim();
  }
  if (el.templateTaskNameInput.value.trim()) {
    overrides.task_name = el.templateTaskNameInput.value.trim();
  }
  if (el.templateTargetYInput.value.trim()) {
    overrides.target_y = Number(el.templateTargetYInput.value);
  }
  return overrides;
}

function coerceStructuredValue(rawValue, valueKind) {
  if (valueKind === "number") {
    return Number(rawValue);
  }
  if (valueKind === "integer") {
    return Math.round(Number(rawValue));
  }
  if (valueKind === "nullable-number") {
    return rawValue === "" ? null : Number(rawValue);
  }
  if (valueKind === "json") {
    return rawValue.trim() ? JSON.parse(rawValue) : {};
  }
  if (valueKind === "csv") {
    return rawValue
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);
  }
  if (valueKind === "csv-number") {
    return rawValue.trim()
      ? rawValue
          .split(",")
          .map((item) => Number(item.trim()))
          .filter((item) => !Number.isNaN(item))
      : null;
  }
  return rawValue;
}

function handleStructuredFieldChange(target) {
  const section = target.dataset.editorSection;
  const field = target.dataset.field;
  const valueKind = target.dataset.valueKind || "text";
  const index = target.dataset.index === undefined ? null : Number(target.dataset.index);
  const rawValue = target.value;
  const variableName = target.dataset.variableName;
  const modelName = target.dataset.modelName;
  const isChecked = target instanceof HTMLInputElement ? target.checked : false;

  try {
    const nextValue = coerceStructuredValue(rawValue, valueKind);
    mutateTaskConfigEditor((payload) => {
      if (section === "basic") {
        payload[field] = nextValue;
        return;
      }
      if (section === "variable" && index !== null) {
        payload.variables = Array.isArray(payload.variables) ? payload.variables : [];
        const previousName = payload.variables[index][field];
        payload.variables[index][field] = nextValue;
        if (field === "name" && previousName && previousName !== nextValue) {
          (payload.constraints || []).forEach((constraint) => {
            if (constraint.coefficients && Object.prototype.hasOwnProperty.call(constraint.coefficients, previousName)) {
              constraint.coefficients[nextValue] = constraint.coefficients[previousName];
              delete constraint.coefficients[previousName];
            }
          });
        }
        if (field === "kind" && nextValue !== "categorical_numeric") {
          delete payload.variables[index].choices;
        }
        if (field === "kind" && nextValue === "categorical_numeric" && !Array.isArray(payload.variables[index].choices)) {
          payload.variables[index].choices = [];
        }
        return;
      }
      if (section === "constraint" && index !== null) {
        payload.constraints = Array.isArray(payload.constraints) ? payload.constraints : [];
        payload.constraints[index][field] = nextValue;
        return;
      }
      if (section === "constraint-coefficient" && index !== null && variableName) {
        payload.constraints = Array.isArray(payload.constraints) ? payload.constraints : [];
        payload.constraints[index].coefficients = payload.constraints[index].coefficients || {};
        if (nextValue === null || Number.isNaN(nextValue)) {
          delete payload.constraints[index].coefficients[variableName];
        } else {
          payload.constraints[index].coefficients[variableName] = nextValue;
        }
        return;
      }
      if (section === "default-observation") {
        payload.metadata = payload.metadata || {};
        payload.metadata.default_observation = payload.metadata.default_observation || {};
        payload.metadata.default_observation[field] = nextValue;
        return;
      }
      if (section === "model-zoo") {
        const catalogNames = getModelCatalogNameSet();
        const current = getModelZooSelection(payload);
        const currentUnknown = current.filter((name) => !catalogNames.has(name));
        if (!modelName) {
          return;
        }
        const nextKnown = current.filter((name) => catalogNames.has(name) && name !== modelName);
        if (isChecked) {
          nextKnown.push(modelName);
        }
        payload.model_zoo = Array.from(new Set([...currentUnknown, ...nextKnown]));
      }
    });
  } catch (error) {
    setBuilderError(
      state.lang === "zh" ? `结构化字段更新失败: ${error.message}` : `Failed to update structured field: ${error.message}`,
      true
    );
  }
}

function handleStructuredAction(action, index) {
  mutateTaskConfigEditor((payload) => {
    const moveItem = (items, fromIndex, direction) => {
      const nextIndex = fromIndex + direction;
      if (nextIndex < 0 || nextIndex >= items.length) {
        return;
      }
      const [item] = items.splice(fromIndex, 1);
      items.splice(nextIndex, 0, item);
    };
    if (action === "add-variable") {
      payload.variables = Array.isArray(payload.variables) ? payload.variables : [];
      payload.variables.push({
        name: `x${payload.variables.length + 1}`,
        lower_bound: 0,
        upper_bound: 1,
        kind: "continuous",
      });
      return;
    }
    if (action === "remove-variable") {
      const removed = payload.variables[index];
      payload.variables.splice(index, 1);
      (payload.constraints || []).forEach((constraint) => {
        if (removed?.name && constraint.coefficients) {
          delete constraint.coefficients[removed.name];
        }
      });
      return;
    }
    if (action === "duplicate-variable") {
      payload.variables = Array.isArray(payload.variables) ? payload.variables : [];
      const source = payload.variables[index];
      if (!source) {
        return;
      }
      payload.variables.splice(index + 1, 0, {
        ...source,
        name: `${source.name || "x"}_copy`,
        choices: Array.isArray(source.choices) ? [...source.choices] : source.choices,
      });
      return;
    }
    if (action === "move-variable-up") {
      moveItem(payload.variables, index, -1);
      return;
    }
    if (action === "move-variable-down") {
      moveItem(payload.variables, index, 1);
      return;
    }
    if (action === "add-constraint") {
      payload.constraints = Array.isArray(payload.constraints) ? payload.constraints : [];
      payload.constraints.push({
        name: `constraint_${payload.constraints.length + 1}`,
        coefficients: {},
        upper_bound: 1,
      });
      return;
    }
    if (action === "remove-constraint") {
      payload.constraints.splice(index, 1);
      return;
    }
    if (action === "duplicate-constraint") {
      payload.constraints = Array.isArray(payload.constraints) ? payload.constraints : [];
      const source = payload.constraints[index];
      if (!source) {
        return;
      }
      payload.constraints.splice(index + 1, 0, {
        ...source,
        name: `${source.name || "constraint"}_copy`,
        coefficients: { ...(source.coefficients || {}) },
      });
      return;
    }
    if (action === "move-constraint-up") {
      moveItem(payload.constraints, index, -1);
      return;
    }
    if (action === "move-constraint-down") {
      moveItem(payload.constraints, index, 1);
      return;
    }
    if (action === "model-zoo-default" || action === "model-zoo-clear") {
      payload.model_zoo = [];
      return;
    }
    if (action === "model-zoo-select-all") {
      const currentUnknown = getModelZooSelection(payload).filter((name) => !getModelCatalogNameSet().has(name));
      const availableNames = getModelCatalog()
        .filter((item) => Boolean(item.available))
        .map((item) => item.name);
      payload.model_zoo = Array.from(new Set([...currentUnknown, ...availableNames]));
      return;
    }
    if (action === "model-zoo-industrial-boosters") {
      const currentKnown = getModelZooSelection(payload).filter((name) => getModelCatalogNameSet().has(name));
      const boosterNames = getIndustrialBoosterNames();
      syncModelZooSelection(payload, Array.from(new Set([...currentKnown, ...boosterNames])));
      return;
    }
    if (action === "model-zoo-booster-upgrades") {
      const currentKnown = getModelZooSelection(payload).filter((name) => getModelCatalogNameSet().has(name));
      const boosterNames = getIndustrialBoosterUpgradeNames(payload);
      syncModelZooSelection(payload, Array.from(new Set([...currentKnown, ...boosterNames])));
    }
  });
}

function buildValidationPreviewMarkup(payload, result) {
  if (!result.valid) {
    return (result.errors || [])
      .map(
        (item) => `
          <div class="validation-card error">
            <strong>${escapeHtml(item.section || "basic")}${item.index !== undefined ? ` #${escapeHtml(String(item.index + 1))}` : ""} · ${escapeHtml(item.field || "general")}</strong>
            <div>${escapeHtml(item.message || td("validationFailed"))}</div>
          </div>
        `
      )
      .join("");
  }

  const normalized = result.normalized || {};
  const diffItems = [];
  [
    ["project_id", payload.project_id, normalized.project_id],
    ["task_id", payload.task_id, normalized.task_id],
    ["task_name", payload.task_name, normalized.task_name],
    ["target_y", payload.target_y, normalized.target_y],
    ["tolerance", payload.tolerance, normalized.tolerance],
    ["optimizer_backend", payload.optimizer_backend, normalized.optimizer_backend],
    ["acquisition_strategy", payload.acquisition_strategy, normalized.acquisition_strategy],
    ["candidate_generator", payload.candidate_generator, normalized.candidate_generator],
    ["optimizer_strategy", payload.optimizer_strategy, normalized.optimizer_strategy],
    ["model_zoo", payload.model_zoo, normalized.model_zoo],
    ["batch_size", payload.batch_size, normalized.batch_size],
    ["initial_samples", payload.initial_samples, normalized.initial_samples],
    ["candidate_pool_size", payload.candidate_pool_size, normalized.candidate_pool_size],
  ].forEach(([label, left, right]) => {
    if (JSON.stringify(left) !== JSON.stringify(right)) {
      diffItems.push(`${label}: ${JSON.stringify(left)} -> ${JSON.stringify(right)}`);
    }
  });

  const cards = [
      `<div class="validation-card"><strong>${escapeHtml(td("normalizedSummary"))}</strong><div>${escapeHtml(
      td("normalizedSummaryLine", {
        dimension: String(result.summary?.dimension ?? "—"),
        variables: String(result.summary?.variable_names?.join(", ") || "—"),
        constraints: String(result.summary?.constraint_count ?? "0"),
      })
    )}</div></div>`,
  ];

  if (diffItems.length) {
    cards.push(
      `<div class="validation-card"><strong>${escapeHtml(td("normalizedDiff"))}</strong><div>${escapeHtml(diffItems.join(" ; "))}</div></div>`
    );
  }

  (result.warnings || []).forEach((warning) => {
    cards.push(`<div class="validation-card warning"><strong>${escapeHtml(td("warningLabel"))}</strong><div>${escapeHtml(warning)}</div></div>`);
  });
  return cards.join("");
}

async function loadCurrentTaskConfigIntoEditor() {
  if (!state.selectedTaskId) {
    setTaskCreateFeedback(td("noCurrentTaskToLoad"), true);
    return;
  }
  const payload = await fetchJson(`/tasks/${encodeURIComponent(state.selectedTaskId)}/config`);
  const nextPayload = {
    ...payload,
    task_id: `${payload.task_id}-copy`,
    task_name: `${payload.task_name} Copy`,
  };
  setTaskConfigEditor(nextPayload);
  setBuilderError(td("currentTaskLoaded"));
  setTaskCreateFeedback(td("currentTaskReady"));
}

async function loadSelectedTemplateIntoEditor() {
  const templateId = el.taskTemplateSelect.value;
  if (!templateId) {
    setTaskCreateFeedback(td("noTemplatesAvailable"), true);
    return;
  }
  const payload = await requestJson(`/task-templates/${encodeURIComponent(templateId)}/instantiate`, {
    method: "POST",
    body: JSON.stringify(buildTemplateOverrides()),
  });
  setTaskConfigEditor(hydrateTemplatePayload(payload));
  setBuilderError(td("templateLoaded"));
  setTaskValidationSummary(td("templateGenerated"));
  setTaskCreateFeedback(state.lang === "zh" ? `已载入模板 ${templateId}。` : `Template ${templateId} loaded.`);
}

async function validateTaskEditor() {
  let payload;
  try {
    payload = JSON.parse(el.taskConfigInput.value);
  } catch (error) {
    setValidationErrors([{ section: "basic", field: "general", message: td("fixJsonSyntax") }]);
    setTaskValidationSummary(td("taskConfigJsonInvalid"), true);
    setTaskValidationPreview(
      `<div class="validation-card error"><strong>json · parse</strong><div>${escapeHtml(td("fixJsonSyntax"))}</div></div>`
    );
    return;
  }
  const result = await requestJson("/tasks/validate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  setTaskValidationPreview(buildValidationPreviewMarkup(payload, result));
  if (!result.valid) {
    setValidationErrors(result.errors || []);
    renderGuidedBuilder(payload);
    const firstError = result.errors?.[0];
    setTaskValidationSummary(
      td("validationFailedAt", {
        location: `${firstError?.section || "basic"}${firstError?.index !== undefined ? ` #${firstError.index + 1}` : ""}${firstError?.field ? ` / ${firstError.field}` : ""}`,
      }),
      true
    );
    return;
  }
  setValidationErrors([]);
  renderGuidedBuilder(payload);
  const warnings = result.warnings || [];
  const summary = result.summary || {};
  const warningText = warnings.length ? td("warningsPrefix", { warnings: warnings.join(" ; ") }) : td("noWarnings");
  setTaskValidationSummary(
    td("validationPassed", {
      dimension: summary.dimension,
      constraintCount: summary.constraint_count,
      batchSize: summary.batch_size,
      initialSamples: summary.initial_samples,
      warningText,
    })
  );
}

async function createTaskFromEditor() {
  let payload;
  try {
    payload = JSON.parse(el.taskConfigInput.value);
  } catch (error) {
    setTaskCreateFeedback(td("taskConfigJsonInvalid"), true);
    return;
  }
  setTaskCreateFeedback(td("creatingTask"));
  const created = await requestJson("/tasks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  state.selectedProjectId = payload.project_id || state.selectedProjectId || "default";
  state.selectedTaskId = created.task_id;
  state.selectedIterationIndex = null;
  await loadProjects();
  await loadTasks();
  setTaskCreateFeedback(td("taskCreated", { taskId: created.task_id }));
}

async function createProjectFromEditor() {
  const projectId = el.projectIdInput.value.trim();
  const projectName = el.projectNameInput.value.trim();
  if (!projectId || !projectName) {
    setTaskCreateFeedback(td("createProjectMissing"), true);
    return;
  }
  await requestJson("/projects", {
    method: "POST",
    body: JSON.stringify({
      project_id: projectId,
      project_name: projectName,
      description: el.projectDescriptionInput.value.trim() || null,
    }),
  });
  state.selectedProjectId = projectId;
  el.projectIdInput.value = "";
  el.projectNameInput.value = "";
  el.projectDescriptionInput.value = "";
  await loadProjects();
  await loadTasks();
  setTaskCreateFeedback(td("projectCreated", { projectId }));
}

async function rollbackConfigSnapshot(snapshotId) {
  if (!state.selectedTaskId) {
    return;
  }
  setTaskCreateFeedback(td("rollingBackConfig"));
  await requestJson(`/tasks/${encodeURIComponent(state.selectedTaskId)}/config-rollback`, {
    method: "POST",
    body: JSON.stringify({ snapshot_id: snapshotId }),
  });
  await loadTasks();
  setTaskCreateFeedback(td("configRolledBack"));
}

function buildObservationDraft() {
  const { defaults } = getExecutionContextDefaults();
  const batchPrefix = defaults.batch_no_prefix || "BATCH";
  const draft = state.pendingProposals.map((proposal) => ({
    proposal_id: proposal.proposal_id,
    y_real: null,
    batch_no: `${batchPrefix}-${proposal.iteration_index}`,
    equipment_id: defaults.equipment_id || "",
    operator: defaults.operator || "",
    fidelity_level: defaults.fidelity_level || "lab",
    experiment_cost: null,
    duration_seconds: null,
    tags: [...(defaults.tags || [])],
    conditions: { ...(defaults.conditions || {}) },
    metadata: { ...(defaults.metadata || {}) },
  }));
  el.observationInput.value = JSON.stringify(draft, null, 2);
  setActionFeedback(td("observationDraftGenerated"));
}

async function runTaskAction(endpoint, successMessage) {
  if (!state.selectedTaskId) {
    return;
  }
  setActionFeedback(td("runningAction"));
  await requestJson(`/tasks/${encodeURIComponent(state.selectedTaskId)}/${endpoint}`, {
    method: "POST",
    body: JSON.stringify([]),
  });
  state.selectedIterationIndex = null;
  await loadTasks();
  setActionFeedback(successMessage);
}

async function submitObservations() {
  if (!state.selectedTaskId) {
    return;
  }
  let payload;
  try {
    payload = JSON.parse(el.observationInput.value || "[]");
  } catch (error) {
    setActionFeedback(td("observationJsonInvalid"), true);
    return;
  }
  if (!Array.isArray(payload) || payload.length === 0) {
    setActionFeedback(td("observationEmpty"), true);
    return;
  }
  setActionFeedback(td("submittingObservations"));
  await requestJson(`/tasks/${encodeURIComponent(state.selectedTaskId)}/observations`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
  el.observationInput.value = "";
  state.selectedIterationIndex = null;
  await loadTasks();
  setActionFeedback(td("observationsSubmitted"));
}

async function confirmObservationCsvImport() {
  if (!state.selectedTaskId || !state.pendingObservationCsvText || !state.observationImportPreview?.can_import) {
    return;
  }
  setActionFeedback(td("importingCsvObservations"));
  await requestJson(`/tasks/${encodeURIComponent(state.selectedTaskId)}/observations/import-csv`, {
    method: "POST",
    body: JSON.stringify({ csv_text: state.pendingObservationCsvText }),
  });
  state.pendingObservationCsvText = null;
  state.observationImportPreview = null;
  await loadTasks();
  setActionFeedback(td("csvObservationsImported"));
}

async function handleObservationFileImport(file) {
  if (!state.selectedTaskId || !file) {
    return;
  }
  const text = await file.text();
  const lowerName = file.name.toLowerCase();
  if (lowerName.endsWith(".json")) {
    state.pendingObservationCsvText = null;
    state.observationImportPreview = null;
    el.observationInput.value = text;
    renderOperations();
    setActionFeedback(td("jsonObservationLoaded"));
    return;
  }
  if (lowerName.endsWith(".csv")) {
    setActionFeedback(td("previewingCsv"));
    const preview = await requestJson(`/tasks/${encodeURIComponent(state.selectedTaskId)}/observations/preview-csv`, {
      method: "POST",
      body: JSON.stringify({ csv_text: text }),
    });
    state.pendingObservationCsvText = text;
    state.observationImportPreview = preview;
    renderOperations();
    setActionFeedback(
      preview.can_import ? td("csvPreviewPassed") : td("csvPreviewFailed"),
      !preview.can_import
    );
    return;
  }
  setActionFeedback(td("unsupportedObservationFile"), true);
}

el.projectSelect.addEventListener("change", () => {
  state.selectedProjectId = el.projectSelect.value || null;
  state.selectedTaskId = null;
  loadTasks().catch(showError);
});

el.taskSelect.addEventListener("change", () => {
  state.selectedIterationIndex = null;
  loadTaskData(el.taskSelect.value).catch(showError);
});

el.iterationSelect.addEventListener("change", () => {
  state.selectedIterationIndex = Number(el.iterationSelect.value);
  renderIterationSection();
  renderModelMetrics();
});

el.refreshProjectsBtn.addEventListener("click", () => {
  loadProjects().then(() => loadTasks()).catch(showError);
});

el.refreshTasksBtn.addEventListener("click", () => {
  loadTasks().catch(showError);
});

el.refreshDashboardBtn.addEventListener("click", () => {
  if (!state.selectedTaskId) {
    loadTasks().catch(showError);
    return;
  }
  loadTaskData(state.selectedTaskId).catch(showError);
});

el.bootstrapBtn.addEventListener("click", () => {
  runTaskAction("bootstrap", td("bootstrapDone")).catch(showError);
});

el.proposeBtn.addEventListener("click", () => {
  runTaskAction("proposals", td("proposeDone")).catch(showError);
});

el.draftObservationsBtn.addEventListener("click", () => {
  buildObservationDraft();
});

el.submitObservationsBtn.addEventListener("click", () => {
  submitObservations().catch(showError);
});

el.downloadPendingCsvBtn.addEventListener("click", () => {
  if (!state.selectedTaskId) {
    return;
  }
  downloadFromUrl(`/tasks/${encodeURIComponent(state.selectedTaskId)}/exports/open-proposals.csv`);
});

el.downloadExperimentsCsvBtn.addEventListener("click", () => {
  if (state.selectedTaskId) {
    downloadFromUrl(`/tasks/${encodeURIComponent(state.selectedTaskId)}/exports/experiments.csv`);
    return;
  }
  if (!state.selectedProjectId) {
    return;
  }
  downloadFromUrl(`/projects/${encodeURIComponent(state.selectedProjectId)}/exports/experiments.csv`);
});

el.downloadProjectLedgerCsvBtn.addEventListener("click", () => {
  if (!state.selectedProjectId) {
    return;
  }
  downloadFromUrl(`/projects/${encodeURIComponent(state.selectedProjectId)}/exports/task-ledger.csv`);
});

el.downloadObservationTemplateCsvBtn.addEventListener("click", () => {
  if (!state.selectedTaskId) {
    return;
  }
  const url = new URL(`/tasks/${encodeURIComponent(state.selectedTaskId)}/exports/observation-template.csv`, window.location.origin);
  if (el.observationPresetSelect.value) {
    url.searchParams.set("preset", el.observationPresetSelect.value);
  }
  downloadFromUrl(url.toString());
});

el.importObservationFileBtn.addEventListener("click", () => {
  el.observationFileInput.click();
});

el.confirmObservationImportBtn.addEventListener("click", () => {
  confirmObservationCsvImport().catch(showError);
});

el.dashboardLangZhBtn.addEventListener("click", () => {
  setDashboardLanguage("zh");
});

el.dashboardLangEnBtn.addEventListener("click", () => {
  setDashboardLanguage("en");
});

el.observationFileInput.addEventListener("change", () => {
  const file = el.observationFileInput.files && el.observationFileInput.files[0];
  handleObservationFileImport(file).catch(showError);
  el.observationFileInput.value = "";
});

el.applyFiltersBtn.addEventListener("click", () => {
  state.filters = {
    batch_no: el.filterBatchNo.value.trim(),
    equipment_id: el.filterEquipmentId.value.trim(),
    operator: el.filterOperator.value.trim(),
    tag: el.filterTag.value.trim(),
    limit: "30",
  };
  if (state.selectedTaskId) {
    loadTaskData(state.selectedTaskId).catch(showError);
    return;
  }
  if (state.selectedProjectId) {
    loadTasks().catch(showError);
  }
});

el.clearFiltersBtn.addEventListener("click", () => {
  el.filterBatchNo.value = "";
  el.filterEquipmentId.value = "";
  el.filterOperator.value = "";
  el.filterTag.value = "";
  state.filters = {};
  if (state.selectedTaskId) {
    loadTaskData(state.selectedTaskId).catch(showError);
    return;
  }
  if (state.selectedProjectId) {
    loadTasks().catch(showError);
  }
});

el.loadTemplateBtn.addEventListener("click", () => {
  setTaskConfigEditor(getDefaultTaskTemplate());
  setBuilderError(td("defaultTemplateLoaded"));
  setTaskValidationSummary(td("defaultTemplateReady"));
  setTaskCreateFeedback(td("defaultTemplateActivated"));
});

el.taskTemplateSelect.addEventListener("change", () => {
  renderTemplateSummary();
});

el.loadCatalogTemplateBtn.addEventListener("click", () => {
  loadSelectedTemplateIntoEditor().catch(showError);
});

el.loadCurrentConfigBtn.addEventListener("click", () => {
  loadCurrentTaskConfigIntoEditor().catch(showError);
});

el.refreshBuilderBtn.addEventListener("click", () => {
  syncGuidedBuilderFromJson();
});

el.formatJsonBtn.addEventListener("click", () => {
  const payload = parseTaskConfigEditor();
  if (!payload) {
    setBuilderError(td("jsonFormatFailed"), true);
    return;
  }
  setTaskConfigEditor(payload);
  setBuilderError(td("jsonFormatted"));
});

el.refreshConfigVersionsBtn.addEventListener("click", () => {
  if (!state.selectedTaskId) {
    return;
  }
  loadTaskData(state.selectedTaskId).catch(showError);
});

el.addVariableBtn.addEventListener("click", () => {
  handleStructuredAction("add-variable");
});

el.addConstraintBtn.addEventListener("click", () => {
  handleStructuredAction("add-constraint");
});

el.modelZooDefaultBtn.addEventListener("click", () => {
  handleStructuredAction("model-zoo-default");
});

el.modelZooSelectAllBtn.addEventListener("click", () => {
  handleStructuredAction("model-zoo-select-all");
});

el.modelZooClearBtn.addEventListener("click", () => {
  handleStructuredAction("model-zoo-clear");
});

el.createTaskBtn.addEventListener("click", () => {
  createTaskFromEditor().catch(showError);
});

el.createProjectBtn.addEventListener("click", () => {
  createProjectFromEditor().catch(showError);
});

el.validateTaskBtn.addEventListener("click", () => {
  validateTaskEditor().catch(showError);
});

el.taskConfigInput.addEventListener("change", () => {
  syncGuidedBuilderFromJson();
});

[
  el.basicSettingsEditor,
  el.variablesEditor,
  el.constraintsEditor,
  el.defaultObservationEditor,
  el.modelZooEditor,
].forEach((container) => {
  container.addEventListener("change", (event) => {
    const target = event.target;
    if (!(target instanceof HTMLInputElement) && !(target instanceof HTMLSelectElement)) {
      return;
    }
    if (target.dataset.editorSection) {
      handleStructuredFieldChange(target);
    }
  });
  container.addEventListener("click", (event) => {
    const target = event.target;
    if (!(target instanceof HTMLElement)) {
      return;
    }
    const actionTarget = target.closest("[data-builder-action]");
    if (!actionTarget) {
      return;
    }
    const action = actionTarget.getAttribute("data-builder-action");
    const indexText = actionTarget.getAttribute("data-index");
    handleStructuredAction(action, indexText === null ? null : Number(indexText));
  });
});

el.configVersionList.addEventListener("click", (event) => {
  const target = event.target;
  if (!(target instanceof HTMLElement)) {
    return;
  }
  const actionTarget = target.closest("[data-config-action]");
  if (!actionTarget) {
    return;
  }
  const action = actionTarget.getAttribute("data-config-action");
  const snapshotId = actionTarget.getAttribute("data-snapshot-id");
  const snapshot = state.taskConfigVersions.find((item) => item.snapshot_id === snapshotId);
  if (!snapshot) {
    return;
  }
  if (action === "load-snapshot") {
    setTaskConfigEditor(snapshot.config);
    setBuilderError(td("versionLoaded", { version: snapshot.version_no }));
    setTaskCreateFeedback(td("versionLoadedFeedback", { version: snapshot.version_no }));
    return;
  }
  if (action === "compare-snapshot") {
    const currentConfig = parseTaskConfigEditor() || state.taskConfig || {};
    el.configDiffPanel.innerHTML = buildConfigDiffMarkup(snapshot.config || {}, currentConfig);
    setTaskCreateFeedback(td("versionComparing", { version: snapshot.version_no }));
    return;
  }
  if (action === "rollback-snapshot") {
    rollbackConfigSnapshot(snapshot.snapshot_id).catch(showError);
  }
});

el.observationPresetSelect.addEventListener("change", () => {
  if (!state.selectedTaskId) {
    return;
  }
  renderOperations();
  if (state.selectedRunId) {
    loadRunBundle(state.selectedRunId).catch(showError);
  }
});

el.runSessionTable.addEventListener("click", (event) => {
  const target = event.target;
  if (!(target instanceof HTMLElement)) {
    return;
  }
  const actionTarget = target.closest("[data-run-action]");
  if (!actionTarget) {
    return;
  }
  const action = actionTarget.getAttribute("data-run-action");
  const runId = actionTarget.getAttribute("data-run-id");
  if (action === "bundle" && runId) {
    loadRunBundle(runId).catch(showError);
  }
});

el.runBundlePanel.addEventListener("click", (event) => {
  const target = event.target;
  if (!(target instanceof HTMLElement)) {
    return;
  }
  const actionTarget = target.closest("[data-run-bundle-action]");
  if (!actionTarget) {
    return;
  }
  const action = actionTarget.getAttribute("data-run-bundle-action");
  if (!state.selectedTaskId || !state.selectedRunId) {
    return;
  }
  if (action === "load-template") {
    const templateRows = Array.isArray(state.selectedRunBundle?.observation_template)
      ? state.selectedRunBundle.observation_template
      : [];
    if (templateRows.length) {
      el.observationInput.value = JSON.stringify(templateRows, null, 2);
      setActionFeedback(td("observationTemplateLoaded"));
    }
    return;
  }
  if (action === "execute-recommended") {
    executeRecommendedRunAction().catch(showError);
    return;
  }
  if (action === "execute-playbook") {
    executeRunPlaybook().catch(showError);
    return;
  }
  if (action === "acknowledge") {
    acknowledgeSelectedRun().catch(showError);
    return;
  }
  if (action === "handoff") {
    handoffSelectedRun().catch(showError);
    return;
  }
  if (action === "deliver-package") {
    deliverSelectedRunPackage().catch(showError);
    return;
  }
  if (action === "sync-delivery-receipt") {
    syncSelectedRunDeliveryReceipt().catch(showError);
    return;
  }
  if (action === "download-package") {
    const url = new URL(
      `/tasks/${encodeURIComponent(state.selectedTaskId)}/runs/${encodeURIComponent(state.selectedRunId)}/package.zip`,
      window.location.origin
    );
    if (el.observationPresetSelect.value) {
      url.searchParams.set("preset", el.observationPresetSelect.value);
    }
    downloadFromUrl(url.toString());
  }
});

el.runBundlePanel.addEventListener("input", (event) => {
  const target = event.target;
  if (!(target instanceof HTMLInputElement) && !(target instanceof HTMLTextAreaElement)) {
    return;
  }
  if (target.id === "runBundleAckActorInput") {
    state.selectedRunAckActor = target.value;
  }
  if (target.id === "runBundleAckNoteInput") {
    state.selectedRunAckNote = target.value;
  }
  if (target.id === "runBundleDeliveryTargetInput") {
    state.selectedRunDeliveryTarget = target.value;
  }
});

applyDashboardTranslations();
Promise.all([loadTemplates(), loadProjects(), loadModelCatalog()]).then(() => loadTasks()).catch(showError);
