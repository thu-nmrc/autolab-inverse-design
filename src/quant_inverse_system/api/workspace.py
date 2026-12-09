"""Read models and multi-case real-dataset replay helpers behind ``/workspace``.

Design notes
------------
* Supports four real open-source experimental inverse-design datasets:
  1. ``crossed_barrel`` — 3D-printed metamaterial toughness (Science Advances 2020, 600×3 replicates, 4D)
  2. ``olympus_hplc`` — N9 robotic HPLC peak-area calibration (ChemOS / Olympus, 1,386 runs, 6D)
  3. ``p3ht_cnt`` — P3HT/CNT conductive polymer films (Adv. Funct. Mater. 2021, 233 films, 5D)
  4. ``concrete_c50`` — UCI Concrete Compressive Strength ID 165 (Age=28d, 344 recipes, 7D)
* No synthetic simulator is used in real-pool sessions. Every round scores all
  untried real historical experiments using AutoLab's upgraded pruned
  heterogeneous Softmax-BMA ensemble, ``goal_ucb`` acquisition, and
  ``ranked_pool`` batch optimizer.
* Revealing observations looks up exact measured laboratory outcomes and CSV
  line provenance; nothing is written until confirmed via
  ``POST /tasks/{id}/observations``.
"""

from __future__ import annotations

import csv
import hashlib
import os
import secrets
import uuid
import warnings
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.exceptions import ConvergenceWarning

from quant_inverse_system.config import TaskConfig, VariableSpec
from quant_inverse_system.core.engine import OptimizationEngine
from quant_inverse_system.core.types import CandidateProposal
from quant_inverse_system.modeling.baselines import (
    build_default_model_zoo,
    recommend_inverse_bma_model_zoo,
)
from quant_inverse_system.modeling.ensemble import ModelEnsemble
from quant_inverse_system.optimization.acquisition import build_acquisition_function
from quant_inverse_system.optimization.optimizers import build_batch_optimizer
from quant_inverse_system.optimization.solver import GoalOrientedBatchSolver

WORKSPACE_FLAG = "workspace_demo"
REPLAY_MODE = "real_pool"
DEFAULT_CASE_ID = "concrete_c50"
FEATURED_CASE_ID = "crossed_barrel"

# Backward-compat constants for concrete_c50
REAL_SOURCE = "UCI Concrete Compressive Strength (ID 165, Age=28d)"
DATASET_URL = "https://archive.ics.uci.edu/dataset/165/concrete+compressive+strength"
DATASET_CSV_URL = "https://archive.ics.uci.edu/static/public/165/data.csv"
PAPER_DOI_URL = "https://doi.org/10.1016/S0008-8846(98)00165-3"
DEFAULT_DEMO_SEED = 13

CONCRETE_FEATURES: Tuple[str, ...] = (
    "Cement",
    "Blast Furnace Slag",
    "Fly Ash",
    "Water",
    "Superplasticizer",
    "Coarse Aggregate",
    "Fine Aggregate",
)
TARGET_COLUMN = "Concrete compressive strength"
AGE_COLUMN = "Age"

TARGET_Y_MPA = 50.0
TOLERANCE_MPA = 1.5
INITIAL_SAMPLES = 8
BATCH_SIZE = 4
MAX_ITERATIONS = 6


@dataclass(frozen=True)
class CaseSpec:
    case_id: str
    short_name: str
    badge: str
    domain: str
    task_prefix: str
    project_id: str
    task_name: str
    title: str
    target_y: float
    tolerance: float
    unit: str
    y_label: str
    y_digits: int
    default_seed: int
    features: Tuple[str, ...]
    var_meta: Dict[str, Dict[str, Any]]
    dataset_name: str
    dataset_source: str
    dataset_url: str
    paper_doi_url: str
    equipment_id: str
    operator: str
    batch_prefix: str
    tags: Tuple[str, ...]
    conditions: Dict[str, Any]
    meaning: str
    constraints_text: str
    output_desc: str
    csv_rel_paths: Tuple[str, ...]
    env_csv_var: str
    loader_kind: str  # "crossed_barrel" | "olympus_hplc" | "p3ht_cnt" | "concrete_c50"
    benchmark_ladder: Tuple[Dict[str, Any], ...]
    aggregation: str = "median"  # "median" (outlier-resistant) | "mean"
    non_negative: bool = True


# Exact 30-seed verified 5-level inverse benchmark results (8 init + 6x4 = 32 runs)
CASE_SPECS: Dict[str, CaseSpec] = {
    "crossed_barrel": CaseSpec(
        case_id="crossed_barrel",
        short_name="3D 防撞结构",
        badge="Science Advances",
        domain="头盔 / 缓冲防撞",
        task_prefix="crossed-barrel",
        project_id="metamaterial-lab",
        task_name="3D 打印防撞缓冲结构逆向设计 · Crossed-Barrel",
        title="调出“防撞吸能刚好 35 J”的 3D 打印缓冲结构",
        target_y=35.0,
        tolerance=1.0,
        unit="J",
        y_label="防撞吸能量",
        y_digits=2,
        default_seed=7,
        features=("n", "theta", "r", "t"),
        var_meta={
            "n": {"label": "立柱根数", "unit": "根", "digits": 0},
            "theta": {"label": "扭转角度", "unit": "°", "digits": 0},
            "r": {"label": "立柱粗细", "unit": "mm", "digits": 2},
            "t": {"label": "管壁厚度", "unit": "mm", "digits": 2},
        },
        dataset_name="Crossed-Barrel 3D-Printed Metamaterials (BEAR)",
        dataset_source="Crossed-Barrel 3D-Printed Metamaterials (Gongora et al., Science Advances 2020)",
        dataset_url="https://github.com/bu-kab/BEAR",
        paper_doi_url="https://doi.org/10.1126/sciadv.aaz1708",
        equipment_id="bear-3d-printer-instron",
        operator="Gongora et al. (2020) Science Advances",
        batch_prefix="CB-R",
        tags=("real-measured", "crossed-barrel", "3d-metamaterial"),
        conditions={"replicates_per_design": 3, "mode": "historical_pool_replay"},
        meaning="像头盔/护具内衬，太脆扛不住撞击，太硬又太重。600 种真实 3D 打印样品（3 次压溃取中位数抗脆断异常）里，只有 7 种（1.2%）刚好落在这个吸能区间。",
        constraints_text="只调 4 个打印尺寸（立柱根数、扭转角度、立柱粗细、管壁厚度）；每轮最多打印压测 4 个，最多 6 轮。",
        output_desc="每轮给出 4 组结构尺寸，点“揭示实测”直接对照真实压溃试验测出的吸能量（3 次实测中位数，抗单次脆断异常）。",
        csv_rel_paths=(
            "data/research/crossed-barrel-permission-check/crossed-barrel.csv",
            "src/quant_inverse_system/api/data/crossed-barrel.csv",
        ),
        env_csv_var="AUTOLAB_CROSSED_BARREL_CSV",
        loader_kind="crossed_barrel",
        benchmark_ladder=(
            {"key": "random", "label": "随机盲试（Random）", "hit_r2": 3.3, "hit_r4": 23.3, "hit_r6": 23.3, "med_err": 2.06, "mean_hits": 0.27},
            {"key": "naive_bo", "label": "常规黑盒优化（BO）", "hit_r2": 30.0, "hit_r4": 53.3, "hit_r6": 60.0, "med_err": 0.76, "mean_hits": 1.43},
            {"key": "greedy", "label": "只选最接近（不探索）", "hit_r2": 43.3, "hit_r4": 66.7, "hit_r6": 80.0, "med_err": 0.59, "mean_hits": 2.17},
            {"key": "single_gp", "label": "单一模型 · 高斯过程", "hit_r2": 36.7, "hit_r4": 60.0, "hit_r6": 70.0, "med_err": 0.87, "mean_hits": 1.87},
            {"key": "single_et", "label": "单一模型 · 随机树", "hit_r2": 33.3, "hit_r4": 70.0, "hit_r6": 83.3, "med_err": 0.23, "mean_hits": 2.20},
            {"key": "autolab_v2", "label": "AutoLab 多模型协作", "hit_r2": 40.0, "hit_r4": 66.7, "hit_r6": 76.7, "med_err": 0.59, "mean_hits": 2.20, "highlight": True},
        ),
    ),
    "olympus_hplc": CaseSpec(
        case_id="olympus_hplc",
        short_name="机器人仪器调参",
        badge="ChemOS / Olympus",
        domain="自动检测 / 仪器标定",
        task_prefix="olympus-hplc",
        project_id="hplc-robot-lab",
        task_name="自动检测机器人参数标定 · Olympus HPLC",
        title="调准 6 个液路旋钮，让检测仪器读数刚好落在 1500 最佳区",
        target_y=1500.0,
        tolerance=100.0,
        unit="mAU·s",
        y_label="仪器信号读数",
        y_digits=0,
        default_seed=11,
        features=("sample_loop", "additional_volume", "tubing_volume", "sample_flow", "push_speed", "wait_time"),
        var_meta={
            "sample_loop": {"label": "取样量", "unit": "mL", "digits": 3},
            "additional_volume": {"label": "补液量", "unit": "mL", "digits": 3},
            "tubing_volume": {"label": "管路容积", "unit": "mL", "digits": 2},
            "sample_flow": {"label": "进样流速", "unit": "mL/min", "digits": 2},
            "push_speed": {"label": "推液速度", "unit": "mm/s", "digits": 1},
            "wait_time": {"label": "等待秒数", "unit": "s", "digits": 2},
        },
        dataset_name="Olympus HPLC-N9 Robotic Dataset",
        dataset_source="Olympus HPLC-N9 Robotic Platform (Häse et al., ML:ST 2021)",
        dataset_url="https://github.com/aspuru-guzik-group/olympus",
        paper_doi_url="https://doi.org/10.1088/2632-2153/abedc8",
        equipment_id="chemos-n9-hplc",
        operator="Aspuru-Guzik Lab / Olympus",
        batch_prefix="HPLC-R",
        tags=("real-measured", "olympus-hplc", "self-driving-lab"),
        conditions={"platform": "N9_robot_HPLC", "mode": "historical_pool_replay"},
        meaning="检测信号太弱测不到（很多参数组合读数直接是 0），太强又会过载偏离线性区。1,007 组独立机器人参数（1,386 次实测去重）中，落在中间标定区 1500±100 的仅 27 组（2.7%，低于区 927 组 / 高于区 53 组）。",
        constraints_text="同时调 6 个连续液路旋钮（取样量、补液量、管路容积、流速、推速、等待秒数）；每轮测 4 组，最多 6 轮。",
        output_desc="每轮给出 4 组不重复的机器人参数，点“揭示实测”对照仪器真实跑出的检测信号强度。",
        csv_rel_paths=(
            "data/research/candidates/olympus_hplc.csv",
            "src/quant_inverse_system/api/data/olympus_hplc.csv",
        ),
        env_csv_var="AUTOLAB_OLYMPUS_HPLC_CSV",
        loader_kind="olympus_hplc",
        benchmark_ladder=(
            {"key": "random", "label": "随机盲试（Random）", "hit_r2": 16.7, "hit_r4": 33.3, "hit_r6": 46.7, "med_err": 100.5, "mean_hits": 0.67},
            {"key": "naive_bo", "label": "常规黑盒优化（BO）", "hit_r2": 36.7, "hit_r4": 53.3, "hit_r6": 73.3, "med_err": 68.3, "mean_hits": 1.60},
            {"key": "greedy", "label": "只选最接近（不探索）", "hit_r2": 40.0, "hit_r4": 63.3, "hit_r6": 83.3, "med_err": 37.0, "mean_hits": 2.37},
            {"key": "single_gp", "label": "单一模型 · 高斯过程", "hit_r2": 36.7, "hit_r4": 56.7, "hit_r6": 73.3, "med_err": 68.3, "mean_hits": 1.90},
            {"key": "single_et", "label": "单一模型 · 随机树", "hit_r2": 46.7, "hit_r4": 80.0, "hit_r6": 90.0, "med_err": 29.1, "mean_hits": 3.17},
            {"key": "autolab_v2", "label": "AutoLab 多模型协作", "hit_r2": 40.0, "hit_r4": 56.7, "hit_r6": 93.3, "med_err": 37.0, "mean_hits": 2.63, "highlight": True},
        ),
    ),
    "p3ht_cnt": CaseSpec(
        case_id="p3ht_cnt",
        short_name="导电薄膜配方",
        badge="Adv. Funct. Mater.",
        domain="柔性电子 / 传感器",
        task_prefix="p3ht-cnt",
        project_id="polymer-film-lab",
        task_name="柔性导电薄膜精准配比 · P3HT/CNT",
        title="配出导电能力刚好 500 S/cm 的柔性电子薄膜",
        target_y=500.0,
        tolerance=45.0,
        unit="S/cm",
        y_label="薄膜导电能力",
        y_digits=1,
        default_seed=3,
        features=("P3HT", "D1", "D2", "D6", "D8"),
        var_meta={
            "P3HT": {"label": "主材 P3HT", "unit": "%", "digits": 1},
            "D1": {"label": "添加剂 D1", "unit": "%", "digits": 1},
            "D2": {"label": "添加剂 D2", "unit": "%", "digits": 1},
            "D6": {"label": "添加剂 D6", "unit": "%", "digits": 1},
            "D8": {"label": "添加剂 D8", "unit": "%", "digits": 1},
        },
        dataset_name="P3HT/CNT Polymer Composite Conductivity (PV-Lab)",
        dataset_source="P3HT/CNT Conductive Polymer Films (Bash et al., Adv. Funct. Mater. 2021)",
        dataset_url="https://github.com/PV-Lab/Benchmarking",
        paper_doi_url="https://doi.org/10.1002/adfm.202102606",
        equipment_id="pvlab-dropcast-4point",
        operator="Bash et al. (2021) PV-Lab",
        batch_prefix="P3HT-R",
        tags=("real-measured", "p3ht-cnt", "conductive-polymer"),
        conditions={"measurement": "four_point_probe", "mode": "historical_pool_replay"},
        meaning="电子器件需要精准匹配电阻：导电太弱不通电，太强又烧电路。178 组独立薄膜配方（233 次实测按中位数去重、过滤单次坏片）里只有 7 组（3.9%）刚好达标。",
        constraints_text="调 5 种原料的混合比例（总和固定 100%）；每轮最多制备测试 4 片不重复配方薄膜，最多 6 轮。",
        output_desc="每轮给出 4 组不重复的原料占比，点“揭示实测”对照实验室四探针仪测出的真实导电能力。",
        csv_rel_paths=(
            "data/research/candidates/p3ht_cnt.csv",
            "src/quant_inverse_system/api/data/p3ht_cnt.csv",
        ),
        env_csv_var="AUTOLAB_P3HT_CNT_CSV",
        loader_kind="p3ht_cnt",
        benchmark_ladder=(
            {"key": "random", "label": "随机盲试（Random）", "hit_r2": 46.7, "hit_r4": 63.3, "hit_r6": 73.3, "med_err": 37.8, "mean_hits": 1.27},
            {"key": "naive_bo", "label": "常规黑盒优化（BO）", "hit_r2": 56.7, "hit_r4": 73.3, "hit_r6": 83.3, "med_err": 15.6, "mean_hits": 1.63},
            {"key": "greedy", "label": "只选最接近（不探索）", "hit_r2": 56.7, "hit_r4": 90.0, "hit_r6": 100.0, "med_err": 15.6, "mean_hits": 2.30},
            {"key": "single_gp", "label": "单一模型 · 高斯过程", "hit_r2": 63.3, "hit_r4": 96.7, "hit_r6": 100.0, "med_err": 15.6, "mean_hits": 2.37},
            {"key": "single_et", "label": "单一模型 · 随机树", "hit_r2": 46.7, "hit_r4": 66.7, "hit_r6": 76.7, "med_err": 39.0, "mean_hits": 1.23},
            {"key": "autolab_v2", "label": "AutoLab 多模型协作", "hit_r2": 63.3, "hit_r4": 83.3, "hit_r6": 90.0, "med_err": 15.6, "mean_hits": 1.70, "highlight": True},
        ),
    ),
    "concrete_c50": CaseSpec(
        case_id="concrete_c50",
        short_name="C50 混凝土配方",
        badge="UCI 165",
        domain="建筑工程 / 降本达标",
        task_prefix="concrete-c50",
        project_id="concrete-lab",
        task_name="C50 混凝土精准达标配比 · UCI 165",
        title="配出“刚好达标 C50、不浪费水泥”的混凝土配方",
        target_y=TARGET_Y_MPA,
        tolerance=TOLERANCE_MPA,
        unit="MPa",
        y_label="28天抗压强度",
        y_digits=2,
        default_seed=DEFAULT_DEMO_SEED,
        features=CONCRETE_FEATURES,
        var_meta={
            "Cement": {"label": "水泥", "unit": "kg", "digits": 0},
            "Blast Furnace Slag": {"label": "矿渣", "unit": "kg", "digits": 0},
            "Fly Ash": {"label": "粉煤灰", "unit": "kg", "digits": 0},
            "Water": {"label": "水", "unit": "kg", "digits": 0},
            "Superplasticizer": {"label": "减水剂", "unit": "kg", "digits": 1},
            "Coarse Aggregate": {"label": "粗石子", "unit": "kg", "digits": 0},
            "Fine Aggregate": {"label": "细沙", "unit": "kg", "digits": 0},
        },
        dataset_name="UCI Concrete Compressive Strength (ID 165)",
        dataset_source=REAL_SOURCE,
        dataset_url=DATASET_URL,
        paper_doi_url=PAPER_DOI_URL,
        equipment_id="uci-concrete-lab-28d",
        operator="Yeh (1998) UCI ID 165",
        batch_prefix="UCI-R",
        tags=("real-measured", "uci-concrete-165", "age-28d"),
        conditions={"age_days": 28, "mode": "historical_pool_replay"},
        meaning="低于 50 MPa 建筑不安全，远超标号又白花水泥钱。344 组真实 28 天养护试块里，刚好卡在目标区的只有 8 组（2.3%）。",
        constraints_text="调 7 种原料每立方米用量（水泥、矿渣、粉煤灰、水、减水剂、石子、沙子）；每轮压测 4 块试块，最多 6 轮。",
        output_desc="每轮给出 4 组配料重量，点“揭示实测”对照养护 28 天后真实压出的抗压强度。",
        csv_rel_paths=(
            "data/research/concrete-uci-replay/concrete_uci_165.csv",
            "src/quant_inverse_system/api/data/concrete_uci_165.csv",
        ),
        env_csv_var="AUTOLAB_CONCRETE_CSV",
        loader_kind="concrete_c50",
        aggregation="mean",
        benchmark_ladder=(
            {"key": "random", "label": "随机盲试（Random）", "hit_r2": 23.3, "hit_r4": 40.0, "hit_r6": 60.0, "med_err": 1.18, "mean_hits": 0.90},
            {"key": "naive_bo", "label": "常规黑盒优化（BO）", "hit_r2": 26.7, "hit_r4": 70.0, "hit_r6": 83.3, "med_err": 0.76, "mean_hits": 1.17},
            {"key": "greedy", "label": "只选最接近（不探索）", "hit_r2": 43.3, "hit_r4": 56.7, "hit_r6": 76.7, "med_err": 0.76, "mean_hits": 1.20},
            {"key": "single_gp", "label": "单一模型 · 高斯过程", "hit_r2": 40.0, "hit_r4": 70.0, "hit_r6": 80.0, "med_err": 0.60, "mean_hits": 1.30},
            {"key": "single_et", "label": "单一模型 · 随机树", "hit_r2": 36.7, "hit_r4": 66.7, "hit_r6": 83.3, "med_err": 0.70, "mean_hits": 1.10},
            {"key": "autolab_v2", "label": "AutoLab 多模型协作", "hit_r2": 46.7, "hit_r4": 86.7, "hit_r6": 90.0, "med_err": 0.42, "mean_hits": 1.27, "highlight": True},
        ),
    ),
}

CASE_ORDER: Tuple[str, ...] = ("crossed_barrel", "olympus_hplc", "p3ht_cnt", "concrete_c50")


def _benchmark_reference_for_spec(spec: CaseSpec) -> Dict[str, Any]:
    rows = {row["key"]: row for row in spec.benchmark_ladder}
    auto = rows["autolab_v2"]
    rand = rows["random"]
    return {
        "seeds": 30,
        "initial_samples": INITIAL_SAMPLES,
        "batch_size": BATCH_SIZE,
        "rounds": MAX_ITERATIONS,
        "total_budget": INITIAL_SAMPLES + BATCH_SIZE * MAX_ITERATIONS,
        "autolab_hit_rate": round(auto["hit_r6"] / 100.0, 4),
        "random_hit_rate": round(rand["hit_r6"] / 100.0, 4),
        "autolab_median_error": auto["med_err"],
        "random_median_error": rand["med_err"],
        "autolab_mean_hits": auto["mean_hits"],
        "random_mean_hits": rand["mean_hits"],
        "unit": spec.unit,
    }


BENCHMARK_REFERENCE: Dict[str, Any] = _benchmark_reference_for_spec(CASE_SPECS[DEFAULT_CASE_ID])


@dataclass(frozen=True)
class RealDatasetPool:
    case_id: str
    csv_path: Path
    sha256: str
    designs: np.ndarray  # shape (N, D)
    responses: np.ndarray  # shape (N,)
    csv_lines: Tuple[Tuple[int, ...], ...]
    replicates: Tuple[Tuple[float, ...], ...]
    water_binder_ratios: Optional[np.ndarray] = None  # concrete_c50 only

    @property
    def size(self) -> int:
        return int(len(self.designs))

    def target_hit_count(self, target_y: float, tolerance: float) -> int:
        return int(np.count_nonzero(np.abs(self.responses - target_y) <= tolerance))


# Backward-compat alias
ConcretePool = RealDatasetPool


def get_case_spec(case_id: Optional[str]) -> CaseSpec:
    cid = (case_id or DEFAULT_CASE_ID).strip()
    if cid not in CASE_SPECS:
        raise ValueError("unknown workspace case_id: %s (expected one of: %s)" % (cid, ", ".join(CASE_ORDER)))
    return CASE_SPECS[cid]


def _resolve_case_csv_path(spec: CaseSpec) -> Path:
    candidates: List[Path] = []
    env_path = os.environ.get(spec.env_csv_var)
    if env_path:
        candidates.append(Path(env_path))
    here = Path(__file__).resolve()
    for rel in spec.csv_rel_paths:
        candidates.append(here.parent / "data" / Path(rel).name)
    repo_root = here.parents[3]
    for rel in spec.csv_rel_paths:
        candidates.append(repo_root / rel)
        candidates.append(Path.cwd() / rel)
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError(
        "Dataset CSV for case %s not found; checked: %s" % (spec.case_id, ", ".join(str(p) for p in candidates))
    )


@lru_cache(maxsize=16)
def _load_case_pool_cached(case_id: str, path_str: str) -> RealDatasetPool:
    csv_path = Path(path_str)
    sha256 = hashlib.sha256(csv_path.read_bytes()).hexdigest()

    if case_id == "concrete_c50":
        groups: Dict[Tuple[int, ...], List[Dict[str, Any]]] = defaultdict(list)
        with csv_path.open(encoding="utf-8-sig", newline="") as handle:
            for line_no, row in enumerate(csv.DictReader(handle), start=2):
                if int(round(float(row[AGE_COLUMN]))) != 28:
                    continue
                x_raw = tuple(float(row[col]) for col in CONCRETE_FEATURES)
                key = tuple(int(round(v)) for v in x_raw)
                y_val = float(row[TARGET_COLUMN])
                groups[key].append({"csv_line": line_no, "x_raw": x_raw, "y": y_val})
        if not groups:
            raise ValueError("No Age==28 rows found in concrete dataset: %s" % csv_path)
        designs_list: List[np.ndarray] = []
        responses_list: List[float] = []
        lines_list: List[Tuple[int, ...]] = []
        reps_list: List[Tuple[float, ...]] = []
        wb_list: List[float] = []
        for key in sorted(groups.keys()):
            rows = groups[key]
            x_mean = np.mean([r["x_raw"] for r in rows], axis=0)
            y_mean = float(np.mean([r["y"] for r in rows]))
            binder = float(x_mean[0] + x_mean[1] + x_mean[2])
            wb = float(x_mean[3] / max(binder, 1e-6))
            designs_list.append(x_mean)
            responses_list.append(y_mean)
            lines_list.append(tuple(int(r["csv_line"]) for r in rows))
            reps_list.append(tuple(round(float(r["y"]), 3) for r in rows))
            wb_list.append(wb)
        return RealDatasetPool(
            case_id=case_id,
            csv_path=csv_path,
            sha256=sha256,
            designs=np.asarray(designs_list, dtype=float),
            responses=np.asarray(responses_list, dtype=float),
            csv_lines=tuple(lines_list),
            replicates=tuple(reps_list),
            water_binder_ratios=np.asarray(wb_list, dtype=float),
        )

    if case_id == "crossed_barrel":
        groups_cb: Dict[Tuple[float, ...], List[Dict[str, Any]]] = defaultdict(list)
        with csv_path.open(encoding="utf-8-sig", newline="") as handle:
            for line_no, row in enumerate(csv.DictReader(handle), start=2):
                x_raw = tuple(float(row[c]) for c in ("n", "theta", "r", "t"))
                key = tuple(round(v, 4) for v in x_raw)
                y_val = float(row["toughness"])
                groups_cb[key].append({"csv_line": line_no, "x_raw": x_raw, "y": y_val})
        designs_list = []
        responses_list = []
        lines_list = []
        reps_list = []
        for key in sorted(groups_cb.keys()):
            rows = groups_cb[key]
            designs_list.append(np.asarray(rows[0]["x_raw"], dtype=float))
            responses_list.append(float(np.median([r["y"] for r in rows])))
            lines_list.append(tuple(int(r["csv_line"]) for r in rows))
            reps_list.append(tuple(round(float(r["y"]), 3) for r in rows))
        return RealDatasetPool(
            case_id=case_id,
            csv_path=csv_path,
            sha256=sha256,
            designs=np.asarray(designs_list, dtype=float),
            responses=np.asarray(responses_list, dtype=float),
            csv_lines=tuple(lines_list),
            replicates=tuple(reps_list),
            water_binder_ratios=None,
        )

    if case_id == "olympus_hplc":
        groups_hplc: Dict[Tuple[float, ...], List[Dict[str, Any]]] = defaultdict(list)
        with csv_path.open(encoding="utf-8-sig", newline="") as handle:
            for line_no, row in enumerate(csv.reader(handle), start=1):
                if len(row) < 7:
                    continue
                vals = [float(v) for v in row[:7]]
                x_raw = tuple(vals[:6])
                key = tuple(round(v, 5) for v in x_raw)
                groups_hplc[key].append({"csv_line": line_no, "x_raw": x_raw, "y": vals[6]})
        designs_list = []
        responses_list = []
        lines_list = []
        reps_list = []
        for key in sorted(groups_hplc.keys()):
            rows = groups_hplc[key]
            designs_list.append(np.mean([r["x_raw"] for r in rows], axis=0))
            responses_list.append(float(np.median([r["y"] for r in rows])))
            lines_list.append(tuple(int(r["csv_line"]) for r in rows))
            reps_list.append(tuple(round(float(r["y"]), 3) for r in rows))
        return RealDatasetPool(
            case_id=case_id,
            csv_path=csv_path,
            sha256=sha256,
            designs=np.asarray(designs_list, dtype=float),
            responses=np.asarray(responses_list, dtype=float),
            csv_lines=tuple(lines_list),
            replicates=tuple(reps_list),
            water_binder_ratios=None,
        )

    if case_id == "p3ht_cnt":
        groups_p3ht: Dict[Tuple[float, ...], List[Dict[str, Any]]] = defaultdict(list)
        cols = ("P3HT content (%)", "D1 content (%)", "D2 content (%)", "D6 content (%)", "D8 content (%)")
        y_col = "Conductivity (measured) (S/cm)"
        with csv_path.open(encoding="utf-8-sig", newline="") as handle:
            for line_no, row in enumerate(csv.DictReader(handle), start=2):
                x_raw = tuple(float(row[c]) for c in cols)
                key = tuple(round(v, 4) for v in x_raw)
                y_val = float(row[y_col])
                groups_p3ht[key].append({"csv_line": line_no, "x_raw": x_raw, "y": y_val})
        designs_list = []
        responses_list = []
        lines_list = []
        reps_list = []
        for key in sorted(groups_p3ht.keys()):
            rows = groups_p3ht[key]
            designs_list.append(np.mean([r["x_raw"] for r in rows], axis=0))
            responses_list.append(float(np.median([r["y"] for r in rows])))
            lines_list.append(tuple(int(r["csv_line"]) for r in rows))
            reps_list.append(tuple(round(float(r["y"]), 3) for r in rows))
        return RealDatasetPool(
            case_id=case_id,
            csv_path=csv_path,
            sha256=sha256,
            designs=np.asarray(designs_list, dtype=float),
            responses=np.asarray(responses_list, dtype=float),
            csv_lines=tuple(lines_list),
            replicates=tuple(reps_list),
            water_binder_ratios=None,
        )

    raise ValueError("unsupported case_id loader: %s" % case_id)


def load_case_pool(case_id: Optional[str] = None) -> RealDatasetPool:
    spec = get_case_spec(case_id)
    return _load_case_pool_cached(spec.case_id, str(_resolve_case_csv_path(spec)))


def audit_case_pool(case_id: Optional[str] = None) -> Dict[str, Any]:
    """Run mandatory data-hygiene audit on a real dataset pool."""
    spec = get_case_spec(case_id)
    pool = load_case_pool(spec.case_id)
    x = pool.designs
    y = pool.responses
    nan_inf_x = int(np.isnan(x).sum() + np.isinf(x).sum())
    nan_inf_y = int(np.isnan(y).sum() + np.isinf(y).sum())
    span_x = np.maximum(x.max(axis=0) - x.min(axis=0), 1e-12)
    x_norm = (x - x.min(axis=0)) / span_x
    dists = np.linalg.norm(x_norm[:, None, :] - x_norm[None, :, :], axis=2)
    np.fill_diagonal(dists, np.inf)
    min_pair_dist = float(dists.min()) if len(x) > 1 else 1.0
    near_dup_count = int(np.sum(dists.min(axis=1) < 1e-3)) if len(x) > 1 else 0
    hits = int(np.count_nonzero(np.abs(y - spec.target_y) <= spec.tolerance))
    below = int(np.count_nonzero(y < spec.target_y - spec.tolerance))
    above = int(np.count_nonzero(y > spec.target_y + spec.tolerance))
    neg_count = int(np.count_nonzero(y < 0.0))
    issues: List[str] = []
    if nan_inf_x > 0 or nan_inf_y > 0:
        issues.append("contains NaN or Inf values")
    if near_dup_count > 0:
        issues.append("contains %d near-duplicate designs" % near_dup_count)
    if spec.non_negative and neg_count > 0:
        issues.append("contains %d negative response values" % neg_count)
    if hits < 5:
        issues.append("too few target hits (%d < 5)" % hits)
    if below == 0 or above == 0:
        issues.append("target corridor is not strictly two-sided interior (below=%d, above=%d)" % (below, above))
    return {
        "case_id": spec.case_id,
        "ok": len(issues) == 0,
        "issues": issues,
        "aggregation": spec.aggregation,
        "raw_rows": int(sum(len(lines) for lines in pool.csv_lines)),
        "unique_designs": pool.size,
        "min_pairwise_norm_dist": round(min_pair_dist, 5),
        "near_duplicates": near_dup_count,
        "hits": hits,
        "below": below,
        "above": above,
        "neg_count": neg_count,
    }


def load_concrete_pool() -> RealDatasetPool:
    return load_case_pool(DEFAULT_CASE_ID)


def list_cases() -> List[Dict[str, Any]]:
    """Return metadata & verified 30-seed benchmarks for all available real cases."""
    result: List[Dict[str, Any]] = []
    for cid in CASE_ORDER:
        spec = CASE_SPECS[cid]
        available = True
        pool_size = 0
        pool_hits = 0
        try:
            pool = load_case_pool(cid)
            pool_size = pool.size
            pool_hits = pool.target_hit_count(spec.target_y, spec.tolerance)
        except Exception:
            available = False
        ref = _benchmark_reference_for_spec(spec)
        result.append(
            {
                "case_id": spec.case_id,
                "short_name": spec.short_name,
                "badge": spec.badge,
                "domain": spec.domain,
                "task_name": spec.task_name,
                "title": spec.title,
                "meaning": spec.meaning,
                "dimension": len(spec.features),
                "target_y": spec.target_y,
                "tolerance": spec.tolerance,
                "unit": spec.unit,
                "y_label": spec.y_label,
                "y_digits": spec.y_digits,
                "pool_size": pool_size,
                "pool_targets_in_tolerance": pool_hits,
                "hit_ratio_pct": round(100.0 * pool_hits / max(pool_size, 1), 2) if pool_size else 0.0,
                "available": available,
                "featured": spec.case_id == FEATURED_CASE_ID,
                "dataset_source": spec.dataset_source,
                "dataset_url": spec.dataset_url,
                "paper_doi_url": spec.paper_doi_url,
                "benchmark_reference": ref,
                "benchmark_ladder": list(spec.benchmark_ladder),
            }
        )
    return result


def compute_random_baseline(
    pool: RealDatasetPool,
    initial_ids: List[int],
    seed: int,
    max_iterations: int = MAX_ITERATIONS,
    batch_size: int = BATCH_SIZE,
    target_y: float = TARGET_Y_MPA,
    tolerance: float = TOLERANCE_MPA,
) -> List[Dict[str, Any]]:
    """Deterministic uniform-random baseline from the exact same initial samples."""
    rng = np.random.default_rng(int(seed) + 10_000)
    untried = np.ones(pool.size, dtype=bool)
    untried[initial_ids] = False
    visible = [int(i) for i in initial_ids]

    def snap(iteration_index: int) -> Dict[str, Any]:
        ys = pool.responses[visible]
        gaps = np.abs(ys - target_y)
        best_pos = int(np.argmin(gaps))
        return {
            "iteration_index": iteration_index,
            "observed_count": len(visible),
            "best_y": round(float(ys[best_pos]), 3),
            "best_error": round(float(gaps[best_pos]), 4),
            "has_hit": bool(gaps[best_pos] <= tolerance),
            "target_hits": int(np.count_nonzero(gaps <= tolerance)),
        }

    trajectory = [snap(0)]
    for round_idx in range(1, max_iterations + 1):
        pool_ids = np.flatnonzero(untried)
        if len(pool_ids) == 0:
            break
        take = min(batch_size, len(pool_ids))
        chosen = rng.choice(pool_ids, take, replace=False)
        untried[chosen] = False
        visible.extend(int(i) for i in chosen.tolist())
        trajectory.append(snap(round_idx))
    return trajectory


def _used_recipe_ids(engine: OptimizationEngine, task_id: str) -> set[int]:
    report = engine.store.get_task_report(task_id)
    used: set[int] = set()
    for iteration in report.iterations:
        for record in iteration.records:
            rid = (record.proposal_metadata or {}).get("recipe_id")
            if rid is not None:
                used.add(int(rid))
    return used


def _task_case_spec(config: TaskConfig) -> CaseSpec:
    meta = config.metadata or {}
    cid = meta.get("case_id") or DEFAULT_CASE_ID
    return CASE_SPECS.get(str(cid), CASE_SPECS[DEFAULT_CASE_ID])


def _recipe_metadata(spec: CaseSpec, pool: RealDatasetPool, recipe_id: int) -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "case_id": spec.case_id,
        "recipe_id": int(recipe_id),
        "csv_lines": list(pool.csv_lines[recipe_id]),
        "dataset_source": spec.dataset_source,
    }
    if pool.water_binder_ratios is not None:
        meta["water_binder_ratio"] = round(float(pool.water_binder_ratios[recipe_id]), 3)
    return meta


def _observation_payload_for_proposal(
    spec: CaseSpec,
    pool: RealDatasetPool,
    proposal: CandidateProposal,
) -> Dict[str, Any]:
    rid = (proposal.metadata or {}).get("recipe_id")
    if rid is None:
        raise ValueError("proposal %s is missing recipe_id metadata" % proposal.proposal_id)
    recipe_id = int(rid)
    if recipe_id < 0 or recipe_id >= pool.size:
        raise ValueError("invalid recipe_id %s for case %s" % (recipe_id, spec.case_id))
    y_real = float(pool.responses[recipe_id])
    reps = list(pool.replicates[recipe_id])
    obs_meta: Dict[str, Any] = {
        "simulated": False,
        "real_data": True,
        "case_id": spec.case_id,
        "source": spec.dataset_source,
        "recipe_id": recipe_id,
        "csv_lines": list(pool.csv_lines[recipe_id]),
        "replicates": reps,
        "replicates_mpa": reps,  # preserved key for backward-compat
    }
    if pool.water_binder_ratios is not None:
        obs_meta["water_binder_ratio"] = round(float(pool.water_binder_ratios[recipe_id]), 3)
    return {
        "proposal_id": proposal.proposal_id,
        "y_real": round(y_real, 4),
        "batch_no": "%s%02d" % (spec.batch_prefix, proposal.iteration_index),
        "equipment_id": spec.equipment_id,
        "operator": spec.operator,
        "fidelity_level": "lab_measured",
        "experiment_cost": 0.0,
        "duration_seconds": 0.0,
        "tags": list(spec.tags),
        "conditions": dict(spec.conditions),
        "metadata": obs_meta,
    }


# --------------------------------------------------------------------------- #
# Real-pool observation reveal & next-batch proposal
# --------------------------------------------------------------------------- #
def draft_real_observations(
    engine: OptimizationEngine,
    task_id: str,
    proposal_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Look up real laboratory measurements for open proposals. Writes nothing."""
    config = engine.store.load_task_config(task_id)
    if (config.metadata or {}).get("replay_mode") != REPLAY_MODE:
        raise ValueError("task is not a real-pool replay task: %s" % task_id)
    spec = _task_case_spec(config)
    pool = load_case_pool(spec.case_id)
    open_items = engine.store.list_open_proposals(task_id)
    if proposal_ids is not None:
        wanted = set(proposal_ids)
        unknown = wanted - {item.proposal_id for item in open_items}
        if unknown:
            raise ValueError("not open proposals of this task: %s" % ", ".join(sorted(unknown)))
        open_items = [item for item in open_items if item.proposal_id in wanted]

    observations = [_observation_payload_for_proposal(spec, pool, item) for item in open_items]
    return {
        "task_id": task_id,
        "case_id": spec.case_id,
        "unit": spec.unit,
        "simulated": False,
        "real_data": True,
        "source": spec.dataset_source,
        "source_note": "真实实验室实测（%s），按历史实验池查表揭示，尚未写入数据库。" % spec.dataset_source,
        "observations": observations,
    }


def propose_next_real_batch(engine: OptimizationEngine, task_id: str) -> Dict[str, Any]:
    """Score all remaining untried real experiments with AutoLab BMA ensemble and persist next batch."""
    summary = engine._refresh_task_state(task_id)
    config = engine.store.load_task_config(task_id)
    objective_summary = engine._build_objective_summary(config)
    if (config.metadata or {}).get("replay_mode") != REPLAY_MODE:
        return engine.propose_next_batch(task_id)

    spec = _task_case_spec(config)
    if summary.status == "succeeded":
        return {
            "proposals": [],
            "metrics": [],
            "message": "已命中目标区间（±%s %s），任务达标结束" % (_fmt(config.tolerance, spec.y_digits), spec.unit),
            "summary": summary.to_dict(),
            "objective_summary": objective_summary,
        }
    if summary.status == "stopped_budget":
        return {
            "proposals": [],
            "metrics": [],
            "message": "已达最大轮次预算",
            "summary": summary.to_dict(),
            "objective_summary": objective_summary,
        }
    open_proposals = engine.store.list_open_proposals(task_id)
    if open_proposals:
        return {
            "proposals": [item.to_dict() for item in open_proposals],
            "metrics": [],
            "message": "当前轮次尚有未回填候选",
            "summary": summary.to_dict(),
            "objective_summary": objective_summary,
        }

    next_iteration = engine.store.get_latest_iteration_index(task_id) + 1
    if next_iteration > config.max_iterations:
        updated_summary = engine._refresh_task_state(task_id)
        return {
            "proposals": [],
            "metrics": [],
            "message": "已达最大轮次预算",
            "summary": updated_summary.to_dict(),
            "objective_summary": objective_summary,
        }

    pool = load_case_pool(spec.case_id)
    used = _used_recipe_ids(engine, task_id)
    untried_ids = np.asarray([i for i in range(pool.size) if i not in used], dtype=int)
    if len(untried_ids) == 0:
        updated_summary = engine._refresh_task_state(task_id)
        return {
            "proposals": [],
            "metrics": [],
            "message": "真实实验池已全部测试完毕",
            "summary": updated_summary.to_dict(),
            "objective_summary": objective_summary,
        }

    history = engine.store.list_completed_experiments(task_id)
    x_train = np.asarray([item.x for item in history], dtype=float)
    y_train = np.asarray([item.y_real for item in history], dtype=float)
    history_profile = engine._summarize_history_profile(history)
    selected_zoo_names = (
        list(config.model_zoo)
        if config.model_zoo
        else recommend_inverse_bma_model_zoo(dimension=config.dimension, history_size=len(history))
    )
    model_zoo_strategy = engine.recommend_model_zoo(task_id, history_size=len(history))
    model_zoo_strategy["model_zoo"] = list(selected_zoo_names)
    model_zoo_strategy["model_count"] = len(selected_zoo_names)
    model_zoo_strategy["profile"] = "inverse_bma_v2"

    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=ConvergenceWarning)
        warnings.filterwarnings("ignore", category=UserWarning)
        ensemble = ModelEnsemble(
            build_default_model_zoo(
                selected_zoo_names,
                dimension=config.dimension,
                history_size=len(history),
                response_profile=history_profile["response_profile"],
            ),
            bma_temperature=2.0,
        ).fit(x_train, y_train)

    engine.store.save_model_metrics(task_id, next_iteration, ensemble.metrics)

    rng = np.random.default_rng(config.random_seed + 10_000 + next_iteration)
    pool_x = pool.designs[untried_ids]
    prediction = ensemble.predict(pool_x)
    acquisition = build_acquisition_function(config.acquisition_strategy)
    acq_result = acquisition.score(config, prediction, rng)
    optimizer = build_batch_optimizer(config.optimizer_strategy)
    bounds = np.asarray([[v.lower_bound, v.upper_bound] for v in config.variables], dtype=float)
    selection = optimizer.optimize(
        config=config,
        candidates=pool_x,
        prediction=prediction,
        acquisition_result=acq_result,
        ensemble=ensemble,
        acquisition=acquisition,
        chosen_bounds=bounds,
        rng=rng,
    )

    run = engine.store.create_run(
        task_id=task_id,
        run_kind="optimization",
        iteration_index=next_iteration,
        metadata={
            "strategy": "real_pool_model_guided",
            "case_id": spec.case_id,
            "optimizer_backend": config.optimizer_backend,
            "acquisition_strategy": config.acquisition_strategy,
            "candidate_generator": "real_pool",
            "optimizer_strategy": config.optimizer_strategy,
            "pool_remaining": int(len(untried_ids)),
        },
    )
    engine.store.create_event(
        task_id=task_id,
        run_id=run.run_id,
        iteration_index=next_iteration,
        event_type="run_started",
        message="Real-pool optimization run started",
        metadata={"run_kind": "optimization", "case_id": spec.case_id, "pool_remaining": int(len(untried_ids))},
    )

    solver = GoalOrientedBatchSolver(config)
    optimizer_summary: Dict[str, Any] = {
        "optimizer_backend": config.optimizer_backend,
        "optimizer_backend_requested": config.optimizer_backend,
        "optimizer_strategy": config.optimizer_strategy,
        "acquisition_strategy": config.acquisition_strategy,
        "candidate_generator": "real_pool",
        "optimizer_diagnostics": dict(selection.diagnostics or {}),
        "optimizer_adapter_diagnostics": {
            "pool_remaining": int(len(untried_ids)),
            "pool_total": pool.size,
        },
        "search_diagnostics": {},
        "model_zoo_strategy": model_zoo_strategy,
        "objective_summary": objective_summary,
    }

    proposals: List[CandidateProposal] = []
    for candidate_index, local_idx in enumerate(selection.indices):
        recipe_id = int(untried_ids[local_idx])
        values = [float(v) for v in pool.designs[recipe_id].tolist()]
        candidate_risk = solver._build_candidate_risk(
            selected_prediction=prediction,
            selected_acquisition=acq_result,
            chosen_index=local_idx,
            values=values,
        )
        proposal_objective_summary = solver._build_objective_summary(prediction, chosen_index=local_idx)
        proposals.append(
            CandidateProposal(
                proposal_id="proposal-%s" % uuid.uuid4(),
                task_id=task_id,
                run_id=run.run_id,
                iteration_index=next_iteration,
                candidate_index=candidate_index,
                x=values,
                predicted_y=float(prediction.mean[local_idx]),
                uncertainty=float(prediction.std[local_idx]),
                acquisition_score=float(acq_result.scores[local_idx]),
                source_models=ensemble.rank_models_for_target(
                    candidate_index=local_idx,
                    target_y=config.target_y,
                    prediction=prediction,
                ),
                metadata={
                    "strategy": "real_pool_model_guided",
                    "optimizer_backend": config.optimizer_backend,
                    "acquisition_strategy": config.acquisition_strategy,
                    "optimizer_strategy": config.optimizer_strategy,
                    "target_gap": float(abs(prediction.mean[local_idx] - config.target_y)),
                    "expected_target_gap": float(
                        acq_result.diagnostics.get("expected_target_gap", np.zeros(len(pool_x)))[local_idx]
                    ),
                    "target_hit_probability": float(
                        acq_result.diagnostics.get("target_hit_probability", np.zeros(len(pool_x)))[local_idx]
                    ),
                    "objective_scores": dict(proposal_objective_summary.get("aggregate") or {}),
                    "objective_diagnostics": proposal_objective_summary,
                    "uncertainty": float(prediction.std[local_idx]),
                    "uncertainty_components": candidate_risk["uncertainty_components"],
                    "candidate_risk": candidate_risk,
                    "acquisition_components": {
                        key: float(arr[local_idx]) for key, arr in acq_result.diagnostics.items()
                    },
                    "model_zoo_strategy": model_zoo_strategy,
                    **_recipe_metadata(spec, pool, recipe_id),
                },
            )
        )

    solver._augment_search_diagnostics(optimizer_summary, proposals)
    if proposals:
        run_meta = dict(run.metadata or {})
        run_meta["optimizer_summary"] = optimizer_summary
        engine.store.update_run_metadata(task_id, run.run_id, run_meta)

    engine.store.create_proposals(proposals)
    engine.store.create_event(
        task_id=task_id,
        run_id=run.run_id,
        iteration_index=next_iteration,
        event_type="proposals_created",
        message="Real-pool model-guided proposals created",
        metadata={"count": len(proposals), "optimizer_summary": optimizer_summary},
    )
    updated_summary = engine._refresh_task_state(task_id)
    return {
        "proposals": [item.to_dict() for item in proposals],
        "metrics": [item.to_dict() for item in ensemble.metrics],
        "optimizer_summary": optimizer_summary,
        "model_zoo_strategy": model_zoo_strategy,
        "objective_summary": objective_summary,
        "message": "已从剩余 %d 个真实实验中推荐第 %d 轮候选" % (len(untried_ids), next_iteration),
        "summary": updated_summary.to_dict(),
    }


# --------------------------------------------------------------------------- #
# Sessions
# --------------------------------------------------------------------------- #
def _pick_session_seed(engine: OptimizationEngine, spec: CaseSpec, pool: RealDatasetPool) -> int:
    existing = [item for item in list_sessions(engine) if not item["archived"] and item.get("case_id") == spec.case_id]
    if not existing:
        # Ensure default_seed does not already hit target at R0
        init_ids = np.random.default_rng(spec.default_seed).choice(pool.size, INITIAL_SAMPLES, replace=False)
        if not np.any(np.abs(pool.responses[init_ids] - spec.target_y) <= spec.tolerance):
            return spec.default_seed
    used_seeds = {int(item["random_seed"]) for item in existing if item.get("random_seed") is not None}
    for _ in range(60):
        cand = secrets.randbelow(10_000)
        if cand in used_seeds:
            continue
        init_ids = np.random.default_rng(cand).choice(pool.size, INITIAL_SAMPLES, replace=False)
        if not np.any(np.abs(pool.responses[init_ids] - spec.target_y) <= spec.tolerance):
            return cand
    return secrets.randbelow(10_000)


def create_session(
    engine: OptimizationEngine,
    seed: Optional[int] = None,
    case_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a fresh real-data replay session for ``case_id``, seed R0, and propose R1."""
    spec = get_case_spec(case_id)
    pool = load_case_pool(spec.case_id)
    chosen_seed = int(seed) if seed is not None else _pick_session_seed(engine, spec, pool)
    now = datetime.now(timezone.utc)
    initial_ids = [
        int(i)
        for i in np.random.default_rng(chosen_seed).choice(pool.size, INITIAL_SAMPLES, replace=False).tolist()
    ]
    random_baseline = compute_random_baseline(
        pool=pool,
        initial_ids=initial_ids,
        seed=chosen_seed,
        max_iterations=MAX_ITERATIONS,
        batch_size=BATCH_SIZE,
        target_y=spec.target_y,
        tolerance=spec.tolerance,
    )
    bench_ref = _benchmark_reference_for_spec(spec)

    variables = [
        VariableSpec(
            name=col,
            lower_bound=round(float(pool.designs[:, idx].min()), 4),
            upper_bound=round(float(pool.designs[:, idx].max()), 4),
            kind="continuous",
        )
        for idx, col in enumerate(spec.features)
    ]

    task_id = "%s-%s-%s" % (spec.task_prefix, now.strftime("%m%d-%H%M%S"), secrets.token_hex(2))
    config = TaskConfig(
        project_id=spec.project_id,
        task_id=task_id,
        task_name=spec.task_name,
        target_y=spec.target_y,
        tolerance=spec.tolerance,
        variables=variables,
        acquisition_strategy="goal_ucb",
        candidate_generator="hybrid",
        optimizer_backend="builtin",
        optimizer_strategy="ranked_pool",
        model_zoo=[],
        batch_size=BATCH_SIZE,
        initial_samples=INITIAL_SAMPLES,
        candidate_pool_size=pool.size,
        max_iterations=MAX_ITERATIONS,
        exploration_weight=0.35,
        diversity_weight=0.15,
        random_seed=chosen_seed,
        metadata={
            WORKSPACE_FLAG: True,
            "case_id": spec.case_id,
            "replay_mode": REPLAY_MODE,
            "simulated": False,
            "real_data": True,
            "created_for": "workspace_real_case",
            "created_at": now.isoformat(),
            "dataset_name": spec.dataset_name,
            "dataset_source": spec.dataset_source,
            "dataset_url": spec.dataset_url,
            "paper_doi_url": spec.paper_doi_url,
            "dataset_sha256": pool.sha256,
            "pool_size": pool.size,
            "pool_targets_in_tolerance": pool.target_hit_count(spec.target_y, spec.tolerance),
            "initial_recipe_ids": initial_ids,
            "random_baseline": random_baseline,
            "benchmark_reference": bench_ref,
            "benchmark_ladder": list(spec.benchmark_ladder),
        },
    )
    engine.create_task(config)

    run0 = engine.store.create_run(
        task_id=task_id,
        run_kind="bootstrap",
        iteration_index=0,
        metadata={"strategy": "real_pool_initial_sample", "case_id": spec.case_id, "seed": chosen_seed},
    )
    engine.store.create_event(
        task_id=task_id,
        run_id=run0.run_id,
        iteration_index=0,
        event_type="run_started",
        message="Real-pool initial bootstrap started",
        metadata={"run_kind": "bootstrap", "case_id": spec.case_id, "seed": chosen_seed},
    )
    r0_proposals = [
        CandidateProposal(
            proposal_id="seed-%s" % uuid.uuid4(),
            task_id=task_id,
            run_id=run0.run_id,
            iteration_index=0,
            candidate_index=idx,
            x=[float(v) for v in pool.designs[rid].tolist()],
            predicted_y=None,
            uncertainty=None,
            acquisition_score=None,
            source_models=["real_initial_sample"],
            metadata={
                "strategy": "real_pool_initial_sample",
                **_recipe_metadata(spec, pool, rid),
            },
        )
        for idx, rid in enumerate(initial_ids)
    ]
    engine.store.create_proposals(r0_proposals)
    engine.store.create_event(
        task_id=task_id,
        run_id=run0.run_id,
        iteration_index=0,
        event_type="proposals_created",
        message="Real-pool initial samples created",
        metadata={"count": len(r0_proposals)},
    )
    r0_observations = [_observation_payload_for_proposal(spec, pool, prop) for prop in r0_proposals]
    engine.record_observations(task_id, r0_observations)

    proposed = propose_next_real_batch(engine, task_id)
    return {
        "task_id": task_id,
        "case_id": spec.case_id,
        "case_short_name": spec.short_name,
        "unit": spec.unit,
        "status": "created",
        "simulated": False,
        "real_data": True,
        "random_seed": chosen_seed,
        "pool_size": pool.size,
        "seed_observations": len(r0_observations),
        "round_1_proposals": len(proposed.get("proposals") or []),
        "message": proposed.get("message"),
    }


def list_sessions(engine: OptimizationEngine) -> List[Dict[str, Any]]:
    items = []
    for task in engine.store.list_tasks():
        try:
            config = engine.store.load_task_config(task["task_id"])
        except Exception:
            continue
        meta = config.metadata or {}
        if not meta.get(WORKSPACE_FLAG):
            continue
        is_archived = meta.get("replay_mode") != REPLAY_MODE
        spec = _task_case_spec(config) if not is_archived else None
        items.append(
            {
                "task_id": config.task_id,
                "task_name": config.task_name,
                "case_id": spec.case_id if spec else meta.get("case_id"),
                "case_short_name": spec.short_name if spec else "历史归档",
                "archived": is_archived,
                "random_seed": config.random_seed,
                "created_at": meta.get("created_at"),
            }
        )
    items.sort(key=lambda item: (not item["archived"], item.get("created_at") or ""), reverse=True)
    return items


# --------------------------------------------------------------------------- #
# Trace (read-only join)
# --------------------------------------------------------------------------- #
def _num(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if np.isfinite(number) else None


def _candidate_row(record: Any, variable_names: List[str], case_id: Optional[str]) -> Dict[str, Any]:
    meta = dict(record.proposal_metadata or {})
    risk = dict(meta.get("candidate_risk") or {})
    obs_meta = dict(record.observation_metadata or {})
    predicted = _num(record.predicted_y)
    y_real = _num(record.y_real)
    simulated = bool(obs_meta.get("simulated")) or record.fidelity_level == "simulation"
    x_named = {name: float(v) for name, v in zip(variable_names, record.x)}
    wb = _num(meta.get("water_binder_ratio"))
    if wb is None and case_id == "concrete_c50" and len(record.x) >= 4:
        binder = float(record.x[0] + record.x[1] + record.x[2])
        wb = round(float(record.x[3] / max(binder, 1e-6)), 3)
    reps = list(obs_meta.get("replicates") or obs_meta.get("replicates_mpa") or []) if y_real is not None else []
    return {
        "proposal_id": record.proposal_id,
        "candidate_index": record.candidate_index,
        "status": record.status,
        "x": [float(v) for v in record.x],
        "x_named": x_named,
        "recipe_id": meta.get("recipe_id", obs_meta.get("recipe_id")),
        "csv_lines": list(meta.get("csv_lines") or obs_meta.get("csv_lines") or []),
        "replicates": reps,
        "replicates_mpa": reps,
        "water_binder_ratio": wb,
        "predicted_y": predicted,
        "uncertainty": _num(record.uncertainty),
        "acquisition_score": _num(record.acquisition_score),
        "source_models": list(record.source_models or []),
        "strategy": meta.get("strategy"),
        "selection_role": risk.get("selection_role"),
        "target_hit_probability": _num(meta.get("target_hit_probability")),
        "expected_target_gap": _num(meta.get("expected_target_gap")),
        "target_gap": _num(meta.get("target_gap")),
        "optimistic_gap": _num(dict(meta.get("acquisition_components") or {}).get("optimistic_gap")),
        "novelty_to_history": _num(risk.get("novelty_to_history")),
        "constraint_margin_min": _num(risk.get("constraint_margin_min")),
        "risk_flags": list(risk.get("risk_flags") or []),
        "uncertainty_components": dict(meta.get("uncertainty_components") or {}),
        "acquisition_components": {k: _num(v) for k, v in dict(meta.get("acquisition_components") or {}).items()},
        "y_real": y_real,
        "error_to_target": _num(record.error_to_target),
        "residual": (y_real - predicted) if (y_real is not None and predicted is not None) else None,
        "simulated": simulated if y_real is not None else None,
        "batch_no": record.batch_no,
        "observed_at": record.observed_at,
        "created_at": record.created_at,
    }


def _metric_row(metric: Any) -> Dict[str, Any]:
    return {
        "model_name": metric.model_name,
        "weight": _num(metric.weight),
        "mae": _num(metric.mae),
        "rmse": _num(metric.rmse),
        "calibration_error": _num(metric.calibration_error),
        "reliability_score": _num(metric.reliability_score),
        "calibration_status": metric.calibration_status,
        "mean_predicted_std": _num(metric.mean_predicted_std),
    }


def _build_case_brief(config: TaskConfig, spec: CaseSpec) -> Dict[str, Any]:
    meta = config.metadata or {}
    pool_size = int(meta.get("pool_size") or config.candidate_pool_size)
    pool_hits = int(meta.get("pool_targets_in_tolerance") or 0)
    hit_pct = round(100.0 * pool_hits / max(pool_size, 1), 2)
    return {
        "case_id": spec.case_id,
        "short_name": spec.short_name,
        "badge": spec.badge,
        "domain": spec.domain,
        "title": spec.title,
        "goal": "目标 %s ± %s %s" % (_fmt(config.target_y, spec.y_digits), _fmt(config.tolerance, spec.y_digits), spec.unit),
        "meaning": spec.meaning,
        "constraints": spec.constraints_text,
        "input_desc": "先随机看 %d 条历史实测，从 %d 条真实记录（达标仅 %d 条 / %.1f%%）里用最少试验找准目标。"
        % (config.initial_samples, pool_size, pool_hits, hit_pct),
        "output_desc": spec.output_desc,
        "dataset_name": meta.get("dataset_name") or spec.dataset_name,
        "dataset_url": meta.get("dataset_url") or spec.dataset_url,
        "paper_doi_url": meta.get("paper_doi_url") or spec.paper_doi_url,
        "pool_size": pool_size,
        "pool_targets_in_tolerance": pool_hits,
        "hit_ratio_pct": hit_pct,
        "random_seed": config.random_seed,
    }


def build_trace(engine: OptimizationEngine, task_id: str) -> Dict[str, Any]:
    """Join proposals, real lab observations, model weights, random baseline, and 5-level benchmark."""
    store = engine.store
    config = store.load_task_config(task_id)
    summary = store.get_summary(task_id)
    report = store.get_task_report(task_id)
    runs = {run.iteration_index: run for run in store.list_runs(task_id)}
    variable_names = [item.name for item in config.variables]
    target = float(config.target_y)
    meta = dict(config.metadata or {})
    is_real_pool = meta.get("replay_mode") == REPLAY_MODE
    spec = _task_case_spec(config) if is_real_pool else None

    rounds: List[Dict[str, Any]] = []
    best_error: Optional[float] = None
    best_y: Optional[float] = None
    observed_before = 0
    total_used_recipes = 0
    for iteration in sorted(report.iterations, key=lambda item: item.iteration_index):
        index = iteration.iteration_index
        candidates = [_candidate_row(record, variable_names, spec.case_id if spec else None) for record in iteration.records]
        candidates.sort(key=lambda item: item["candidate_index"])
        total_used_recipes += len(candidates)
        for item in candidates:
            if item["y_real"] is not None:
                err = abs(item["y_real"] - target)
                if best_error is None or err < best_error:
                    best_error, best_y = err, item["y_real"]
        run = runs.get(index)
        run_meta = dict(run.metadata or {}) if run else {}
        optimizer = dict(run_meta.get("optimizer_summary") or {})
        search = dict(optimizer.get("search_diagnostics") or {})
        models = [_metric_row(m) for m in store.get_model_metrics_for_iteration(task_id, index)]
        residuals = [abs(item["residual"]) for item in candidates if item["residual"] is not None]
        observed = [item for item in candidates if item["y_real"] is not None]
        rounds.append(
            {
                "iteration_index": index,
                "run_id": run.run_id if run else None,
                "run_kind": run.run_kind if run else None,
                "strategy": run_meta.get("strategy"),
                "state": "completed" if candidates and len(observed) == len(candidates) else "open",
                "proposal_count": len(candidates),
                "observed_count": len(observed),
                "training_size": observed_before,
                "candidates": candidates,
                "models": models,
                "optimizer": {
                    "backend": optimizer.get("optimizer_backend"),
                    "acquisition_strategy": optimizer.get("acquisition_strategy"),
                    "search_mode": search.get("search_mode"),
                    "batch_quality": search.get("batch_quality"),
                    "selected_role_counts": search.get("selected_role_counts"),
                    "recommended_action": search.get("recommended_action"),
                },
                "best_error_after": best_error,
                "best_y_after": best_y,
                "mean_abs_residual": float(np.mean(residuals)) if residuals else None,
                "mean_real_y": float(np.mean([item["y_real"] for item in observed])) if observed else None,
                "mean_predicted_y": (
                    float(np.mean([item["predicted_y"] for item in candidates if item["predicted_y"] is not None]))
                    if any(item["predicted_y"] is not None for item in candidates)
                    else None
                ),
            }
        )
        observed_before += len(observed)

    pool_size = int(meta.get("pool_size") or config.candidate_pool_size)
    bench_ladder = list(spec.benchmark_ladder) if spec else list(meta.get("benchmark_ladder") or ())
    bench_ref = _benchmark_reference_for_spec(spec) if spec else dict(meta.get("benchmark_reference") or BENCHMARK_REFERENCE)
    return {
        "task_id": task_id,
        "task_name": config.task_name,
        "case_id": spec.case_id if spec else None,
        "case_short_name": spec.short_name if spec else "历史归档",
        "target_y": target,
        "tolerance": float(config.tolerance),
        "unit": spec.unit if spec else "",
        "y_label": spec.y_label if spec else "目标值",
        "y_digits": spec.y_digits if spec else 2,
        "non_negative": spec.non_negative if spec else False,
        "aggregation": spec.aggregation if spec else "mean",
        "var_meta": dict(spec.var_meta) if spec else {},
        "batch_size": config.batch_size,
        "max_iterations": config.max_iterations,
        "acquisition_strategy": config.acquisition_strategy,
        "candidate_pool_size": pool_size,
        "pool_remaining": max(pool_size - total_used_recipes, 0),
        "exploration_weight": config.exploration_weight,
        "diversity_weight": config.diversity_weight,
        "random_seed": config.random_seed,
        "variables": [
            {"name": item.name, "lower_bound": item.lower_bound, "upper_bound": item.upper_bound}
            for item in config.variables
        ],
        "constraints": [item.to_dict() if hasattr(item, "to_dict") else str(item) for item in config.constraints],
        "simulated_task": not is_real_pool,
        "real_data": is_real_pool,
        "replay_mode": meta.get("replay_mode"),
        "dataset_source": meta.get("dataset_source") or (spec.dataset_source if spec else "simulator"),
        "dataset_sha256": meta.get("dataset_sha256"),
        "case_brief": _build_case_brief(config, spec) if (is_real_pool and spec) else None,
        "random_baseline": list(meta.get("random_baseline") or []),
        "benchmark_reference": bench_ref,
        "benchmark_ladder": bench_ladder,
        "status": summary.status,
        "stop_reason": summary.stop_reason,
        "best_y": summary.best_y,
        "best_error": summary.best_error,
        "rounds": rounds,
    }


# --------------------------------------------------------------------------- #
# Chat context
# --------------------------------------------------------------------------- #
def _fmt(value: Any, digits: int = 3) -> str:
    number = _num(value)
    return "—" if number is None else ("%.*f" % (digits, number))


def _x_text(candidate: Dict[str, Any], var_meta: Optional[Dict[str, Dict[str, Any]]] = None) -> str:
    meta = var_meta or {}
    parts = []
    for k, v in candidate["x_named"].items():
        info = meta.get(k) or {}
        d = int(info.get("digits", 2))
        u = info.get("unit", "")
        parts.append("%s=%s%s" % (k, _fmt(v, d), u))
    if candidate.get("water_binder_ratio") is not None:
        parts.append("W/B=%s" % _fmt(candidate["water_binder_ratio"], 2))
    return ", ".join(parts)


def build_chat_context(
    trace: Dict[str, Any],
    round_index: Optional[int],
    candidate_id: Optional[str],
) -> Dict[str, Any]:
    """Text block attached to each chat turn, built server-side from the trace."""
    rounds = trace["rounds"]
    is_real = bool(trace.get("real_data"))
    unit = trace.get("unit") or ""
    unit_s = (" " + unit) if unit else ""
    yd = int(trace.get("y_digits") if trace.get("y_digits") is not None else 2)
    var_meta = trace.get("var_meta") or {}
    obs_label = "实验室实测" if is_real else "模拟实测"

    lines: List[str] = ["[AutoLab 工作空间上下文 · 自动附带，请据此回答]"]
    lines.append(
        "任务: %s (case_id=%s, task_id=%s, seed=%s)；目标 %s y*=%s ± %s%s；采集函数=%s (exploration_weight=%s)，批次=%d 条/轮。"
        % (
            trace["task_name"],
            trace.get("case_id") or "archived",
            trace["task_id"],
            trace.get("random_seed", "—"),
            trace.get("y_label") or "y",
            _fmt(trace["target_y"], yd),
            _fmt(trace["tolerance"], yd),
            unit_s,
            trace["acquisition_strategy"],
            trace["exploration_weight"],
            trace["batch_size"],
        )
    )
    lines.append(
        "变量范围: "
        + "; ".join(
            "%s∈[%s, %s]%s"
            % (
                v["name"],
                _fmt(v["lower_bound"], int((var_meta.get(v["name"]) or {}).get("digits", 2))),
                _fmt(v["upper_bound"], int((var_meta.get(v["name"]) or {}).get("digits", 2))),
                (var_meta.get(v["name"]) or {}).get("unit", ""),
            )
            for v in trace["variables"]
        )
    )
    if is_real:
        brief = trace.get("case_brief") or {}
        lines.append(
            "【真实实测】本任务全部观测来自公开真实实验室数据集 %s（%s 条独立真实实验历史池回放，其中达标仅 %s 条 / %s%%）；每轮回填的是原始实验实测，不是模拟数据。"
            % (
                trace.get("dataset_source"),
                brief.get("pool_size", "?"),
                brief.get("pool_targets_in_tolerance", "?"),
                brief.get("hit_ratio_pct", "?"),
            )
        )
        ladder = trace.get("benchmark_ladder") or []
        if ladder:
            summary_bits = [
                "%s:R6命中%.1f%%(中位误差%s%s)" % (row["label"], row["hit_r6"], row["med_err"], unit_s)
                for row in ladder
            ]
            lines.append("【30-seed 5级逆向基准(预算8+6×4=32)】" + " | ".join(summary_bits))
    else:
        lines.append("【重要】本任务全部实验观测都是演示模拟数据（simulator），不是真实实验结果；回答时不要把它们说成真实实验。")

    lines.append(
        "打分说明: 代理模型采用精简异构 Softmax-BMA 集成(含各向同性 Matérn GP 闭式 LOO + ExtraTrees/RF + SVR/BayesianRidge)；"
        "goal_ucb 的 optimistic_gap = max(|预测值 − 目标| − exploration_weight × σ, 0)，"
        "acquisition_score 是该值在剩余真实候选池(总池 %s 条)内取负并归一化，数值只在同一轮内可比；"
        "入选批次时还会叠加多样性约束(diversity_weight=%s)，所以入选候选不一定是单点分数最高。"
        % (trace.get("candidate_pool_size", "?"), trace.get("diversity_weight", 0.15))
    )
    lines.append(
        "注意: 当 optimistic_gap=0（预测差距已被 exploration_weight×σ 抵消）时，多个候选的 acquisition_score 会并列最高（打分饱和）；"
        "此时区分它们的是命中概率、σ、新颖度、角色(exploit/explore/balanced)和批内多样性，请如实说明而不是编造分数差异。"
    )

    current = next((r for r in rounds if r["iteration_index"] == round_index), None)
    if current is None and rounds:
        current = rounds[-1]
    selected = None
    if current is None:
        lines.append("当前尚无轮次数据。")
        return {"text": "\n".join(lines), "round_index": None, "candidate_id": None}

    idx = current["iteration_index"]
    rand_map = {item["iteration_index"]: item for item in (trace.get("random_baseline") or [])}
    rand_now = rand_map.get(idx)
    if idx == 0:
        lines.append("当前视图: 第 0 轮 = 初始真实样本（%d 条实验室历史数据，用于训练第 1 轮模型）。" % current["proposal_count"])
    else:
        state_text = "待揭示（尚未回填实测）" if current["state"] == "open" else "已回填实验室实测"
        baseline_note = ""
        if rand_now and current["state"] == "completed":
            baseline_note = "；同起点随机对照截至该轮最佳误差=%s%s" % (_fmt(rand_now["best_error"], yd), unit_s)
        lines.append(
            "当前视图: 第 %d 轮（%s）；该轮模型训练数据 %d 条；截至该轮最佳误差=%s%s%s。"
            % (idx, state_text, current["training_size"], _fmt(current["best_error_after"], yd), unit_s, baseline_note)
        )
    opt = current.get("optimizer") or {}
    if opt.get("search_mode"):
        lines.append(
            "本轮批次诊断: search_mode=%s, batch_quality=%s, 角色分布=%s, 建议动作=%s。"
            % (opt.get("search_mode"), opt.get("batch_quality"), opt.get("selected_role_counts"), opt.get("recommended_action"))
        )

    if current["models"]:
        lines.append("本轮模型权重 Top5 (权重 / MAE):")
        for m in current["models"][:5]:
            lines.append(
                "  - %s: weight=%s, mae=%s, reliability=%s"
                % (m["model_name"], _fmt(m["weight"]), _fmt(m["mae"]), _fmt(m["reliability_score"]))
            )

    lines.append("本轮候选 (#序号: ID & 参数 | 预测±σ | acquisition(optimistic_gap) | 命中概率 | 角色 | %s):" % obs_label)
    for c in current["candidates"]:
        real = "—" if c["y_real"] is None else "%s%s(实测)" % (_fmt(c["y_real"], yd), unit_s)
        rid = "recipe#%s" % c["recipe_id"] if c.get("recipe_id") is not None else "—"
        lines.append(
            "  #%d (%s): %s | %s±%s | acq=%s(gap=%s) | hit=%s | %s | %s"
            % (
                c["candidate_index"] + 1,
                rid,
                _x_text(c, var_meta),
                _fmt(c["predicted_y"], yd),
                _fmt(c["uncertainty"], yd),
                _fmt(c["acquisition_score"], 3),
                _fmt(c["optimistic_gap"], 3),
                _fmt(c["target_hit_probability"], 3),
                c["selection_role"] or "—",
                real,
            )
        )

    if candidate_id:
        selected = next((c for c in current["candidates"] if c["proposal_id"] == candidate_id), None)
    if selected is not None:
        ranked = sorted(
            [c for c in current["candidates"] if c["acquisition_score"] is not None],
            key=lambda c: c["acquisition_score"],
            reverse=True,
        )
        rank = next((i + 1 for i, c in enumerate(ranked) if c["proposal_id"] == selected["proposal_id"]), None)
        lines.append("")
        lines.append(
            "【用户当前选中候选】第 %d 轮 #%d (proposal_id=%s, recipe_id=%s, CSV行=%s)"
            % (idx, selected["candidate_index"] + 1, selected["proposal_id"], selected.get("recipe_id"), selected.get("csv_lines"))
        )
        lines.append("  参数配置: " + _x_text(selected, var_meta))
        lines.append(
            "  预测=%s%s, σ=%s, |预测−目标|=%s, 期望目标差距=%s, 命中概率=%s"
            % (
                _fmt(selected["predicted_y"], yd),
                unit_s,
                _fmt(selected["uncertainty"], yd),
                _fmt(selected["target_gap"], yd),
                _fmt(selected["expected_target_gap"], yd),
                _fmt(selected["target_hit_probability"], 3),
            )
        )
        lines.append(
            "  acquisition_score=%s（本批 %d 条中排第 %s）；选择角色=%s；与历史点的新颖度=%s；风险标记=%s"
            % (
                _fmt(selected["acquisition_score"], 3),
                len(ranked),
                rank if rank is not None else "—",
                selected["selection_role"] or "—",
                _fmt(selected["novelty_to_history"], 3),
                ",".join(selected["risk_flags"]) or "无",
            )
        )
        if selected["uncertainty_components"]:
            lines.append("  不确定性分解: %s" % {k: _fmt(v) for k, v in selected["uncertainty_components"].items()})
        if selected["acquisition_components"]:
            lines.append("  打分分量: %s" % {k: _fmt(v) for k, v in selected["acquisition_components"].items()})
        if selected["source_models"]:
            lines.append("  最支持该候选的模型(按目标贴合度排序): %s" % ", ".join(selected["source_models"][:5]))
        if selected["y_real"] is not None:
            rep_note = ""
            if len(selected.get("replicates") or []) > 1:
                rep_note = "，重复实测=%s" % selected["replicates"]
            lines.append(
                "  %s=%s%s（残差 实测−预测=%s，误差到目标=%s%s%s）；原始 CSV 行号=%s。"
                % (
                    obs_label,
                    _fmt(selected["y_real"], yd),
                    unit_s,
                    _fmt(selected["residual"], yd),
                    _fmt(selected["error_to_target"], yd),
                    unit_s,
                    rep_note,
                    selected.get("csv_lines"),
                )
            )
        else:
            lines.append("  尚未揭示实测结果。")

    previous = next((r for r in rounds if r["iteration_index"] == idx - 1), None)
    if previous and previous["observed_count"]:
        lines.append(
            "上一轮(第 %d 轮)回顾: 平均预测=%s%s，平均%s=%s%s，平均绝对残差=%s%s。"
            % (
                previous["iteration_index"],
                _fmt(previous["mean_predicted_y"], yd),
                unit_s,
                obs_label,
                _fmt(previous["mean_real_y"], yd),
                unit_s,
                _fmt(previous["mean_abs_residual"], yd),
                unit_s,
            )
        )
    return {
        "text": "\n".join(lines),
        "round_index": idx,
        "candidate_id": selected["proposal_id"] if selected else None,
    }
