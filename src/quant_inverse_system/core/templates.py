from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List, Optional


_TASK_TEMPLATES: List[Dict[str, Any]] = [
    {
        "template_id": "battery-formulation",
        "template_name": "Battery Formulation",
        "description": "面向电池配方与工艺窗口优化，适合中等维度连续变量。",
        "domain": "battery",
        "parameters": [
            {"name": "task_id", "label": "任务 ID", "required": False},
            {"name": "task_name", "label": "任务名称", "required": False},
            {"name": "target_y", "label": "目标 y", "required": False, "kind": "number"},
            {"name": "tolerance", "label": "容差", "required": False, "kind": "number"},
        ],
        "payload": {
            "task_id": "battery-formulation-demo",
            "task_name": "Battery Formulation Demo",
            "target_y": 81.0,
            "tolerance": 0.8,
            "acquisition_strategy": "goal_ucb",
            "candidate_generator": "hybrid",
            "batch_size": 4,
            "initial_samples": 8,
            "candidate_pool_size": 256,
            "max_iterations": 8,
            "exploration_weight": 0.45,
            "diversity_weight": 0.2,
            "random_seed": 11,
            "variables": [
                {"name": "li_salt_ratio", "lower_bound": 0.05, "upper_bound": 0.4},
                {"name": "solvent_ratio", "lower_bound": 0.1, "upper_bound": 0.8},
                {"name": "binder_ratio", "lower_bound": 0.0, "upper_bound": 0.2},
            ],
            "constraints": [
                {
                    "name": "ratio_budget",
                    "coefficients": {
                        "li_salt_ratio": 1.0,
                        "solvent_ratio": 1.0,
                        "binder_ratio": 1.0,
                    },
                    "upper_bound": 1.0,
                }
            ],
            "metadata": {
                "template_id": "battery-formulation",
                "template_domain": "battery",
                "default_observation": {
                    "batch_no_prefix": "BAT",
                    "equipment_id": "battery-line-1",
                    "operator": "cell-lab",
                    "fidelity_level": "lab",
                    "tags": ["battery", "template"],
                    "conditions": {"env": "dry-room"},
                    "metadata": {"source_template": "battery-formulation"},
                },
                "batch_templates": [
                    {
                        "name": "screening",
                        "label": "电池筛选批",
                        "batch_no_prefix": "BAT-SCR",
                        "equipment_id": "battery-line-1",
                        "operator": "cell-lab",
                        "fidelity_level": "lab",
                        "tags": ["battery", "screening"],
                        "conditions": {"env": "dry-room"},
                    },
                    {
                        "name": "validation",
                        "label": "电池验证批",
                        "batch_no_prefix": "BAT-VAL",
                        "equipment_id": "battery-line-2",
                        "operator": "validation-team",
                        "fidelity_level": "pilot",
                        "tags": ["battery", "validation"],
                        "conditions": {"env": "dry-room", "protocol": "validation"},
                    },
                ],
            },
        },
    },
    {
        "template_id": "chemical-yield",
        "template_name": "Chemical Yield",
        "description": "面向化工产率优化，兼顾温度、停留时间和催化剂配比。",
        "domain": "chemical",
        "parameters": [
            {"name": "task_id", "label": "任务 ID", "required": False},
            {"name": "task_name", "label": "任务名称", "required": False},
            {"name": "target_y", "label": "目标 y", "required": False, "kind": "number"},
            {"name": "batch_size", "label": "每轮批量", "required": False, "kind": "integer"},
        ],
        "payload": {
            "task_id": "chemical-yield-demo",
            "task_name": "Chemical Yield Demo",
            "target_y": 92.0,
            "tolerance": 1.0,
            "acquisition_strategy": "goal_ucb",
            "candidate_generator": "hybrid",
            "batch_size": 6,
            "initial_samples": 10,
            "candidate_pool_size": 320,
            "max_iterations": 10,
            "exploration_weight": 0.5,
            "diversity_weight": 0.18,
            "random_seed": 17,
            "variables": [
                {"name": "temperature", "lower_bound": 45.0, "upper_bound": 120.0},
                {"name": "residence_time", "lower_bound": 10.0, "upper_bound": 120.0},
                {"name": "catalyst_loading", "lower_bound": 0.0, "upper_bound": 0.15},
                {"name": "feed_ratio", "lower_bound": 0.5, "upper_bound": 2.0},
            ],
            "constraints": [
                {
                    "name": "heat_budget",
                    "coefficients": {"temperature": 0.03, "residence_time": 0.01},
                    "lower_bound": 1.8,
                    "upper_bound": 4.8,
                }
            ],
            "metadata": {
                "template_id": "chemical-yield",
                "template_domain": "chemical",
                "default_observation": {
                    "batch_no_prefix": "CHEM",
                    "equipment_id": "reactor-train-a",
                    "operator": "process-team",
                    "fidelity_level": "pilot",
                    "tags": ["chemical", "template"],
                    "conditions": {"mode": "continuous"},
                    "metadata": {"source_template": "chemical-yield"},
                },
                "batch_templates": [
                    {
                        "name": "screening",
                        "label": "化工筛选批",
                        "batch_no_prefix": "CHEM-SCR",
                        "equipment_id": "reactor-train-a",
                        "operator": "process-team",
                        "fidelity_level": "pilot",
                        "tags": ["chemical", "screening"],
                        "conditions": {"mode": "continuous"},
                    },
                    {
                        "name": "scaleup",
                        "label": "化工放大批",
                        "batch_no_prefix": "CHEM-SCL",
                        "equipment_id": "reactor-train-b",
                        "operator": "scaleup-team",
                        "fidelity_level": "production",
                        "tags": ["chemical", "scaleup"],
                        "conditions": {"mode": "continuous", "scale": "large"},
                    },
                ],
            },
        },
    },
    {
        "template_id": "alloy-strength",
        "template_name": "Alloy Strength",
        "description": "面向合金成分与热处理窗口联合优化，适合材料实验设计。",
        "domain": "materials",
        "parameters": [
            {"name": "task_id", "label": "任务 ID", "required": False},
            {"name": "task_name", "label": "任务名称", "required": False},
            {"name": "target_y", "label": "目标 y", "required": False, "kind": "number"},
            {"name": "candidate_pool_size", "label": "候选池大小", "required": False, "kind": "integer"},
        ],
        "payload": {
            "task_id": "alloy-strength-demo",
            "task_name": "Alloy Strength Demo",
            "target_y": 640.0,
            "tolerance": 8.0,
            "acquisition_strategy": "thompson_goal",
            "candidate_generator": "global",
            "batch_size": 5,
            "initial_samples": 12,
            "candidate_pool_size": 420,
            "max_iterations": 8,
            "exploration_weight": 0.55,
            "diversity_weight": 0.25,
            "random_seed": 23,
            "variables": [
                {"name": "ni_pct", "lower_bound": 0.0, "upper_bound": 0.3},
                {"name": "cr_pct", "lower_bound": 0.0, "upper_bound": 0.25},
                {"name": "mo_pct", "lower_bound": 0.0, "upper_bound": 0.12},
                {"name": "aging_temp", "lower_bound": 420.0, "upper_bound": 620.0},
                {"name": "aging_time", "lower_bound": 1.0, "upper_bound": 12.0},
            ],
            "constraints": [
                {
                    "name": "composition_sum",
                    "coefficients": {"ni_pct": 1.0, "cr_pct": 1.0, "mo_pct": 1.0},
                    "upper_bound": 0.45,
                }
            ],
            "metadata": {
                "template_id": "alloy-strength",
                "template_domain": "materials",
                "default_observation": {
                    "batch_no_prefix": "ALLOY",
                    "equipment_id": "furnace-2",
                    "operator": "materials-lab",
                    "fidelity_level": "lab",
                    "tags": ["materials", "template"],
                    "conditions": {"cooling": "air"},
                    "metadata": {"source_template": "alloy-strength"},
                },
                "batch_templates": [
                    {
                        "name": "coupon",
                        "label": "合金样条批",
                        "batch_no_prefix": "ALLOY-CP",
                        "equipment_id": "furnace-2",
                        "operator": "materials-lab",
                        "fidelity_level": "lab",
                        "tags": ["materials", "coupon"],
                        "conditions": {"cooling": "air"},
                    },
                    {
                        "name": "heat-treatment",
                        "label": "合金热处理批",
                        "batch_no_prefix": "ALLOY-HT",
                        "equipment_id": "furnace-3",
                        "operator": "heat-team",
                        "fidelity_level": "pilot",
                        "tags": ["materials", "heat-treatment"],
                        "conditions": {"cooling": "oil"},
                    },
                ],
            },
        },
    },
]


def list_task_templates() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for template in _TASK_TEMPLATES:
        payload = template["payload"]
        items.append(
            {
                "template_id": template["template_id"],
                "template_name": template["template_name"],
                "description": template["description"],
                "domain": template["domain"],
                "variable_count": len(payload.get("variables", [])),
                "batch_size": payload.get("batch_size"),
                "initial_samples": payload.get("initial_samples"),
                "target_y": payload.get("target_y"),
                "parameters": deepcopy(template.get("parameters", [])),
            }
        )
    return items


def get_task_template(template_id: str) -> Dict[str, Any]:
    for template in _TASK_TEMPLATES:
        if template["template_id"] == template_id:
            return deepcopy(template["payload"])
    raise KeyError("unknown task template: %s" % template_id)


def instantiate_task_template(template_id: str, overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    payload = get_task_template(template_id)
    updates = dict(overrides or {})
    metadata_override = dict(updates.pop("metadata", {}))
    for key, value in updates.items():
        if value is not None and value != "":
            payload[key] = value
    if metadata_override:
        payload["metadata"] = {**payload.get("metadata", {}), **metadata_override}
    return payload
