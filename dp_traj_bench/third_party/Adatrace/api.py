# dp_traj_bench/third_party/Adatrace/api.py
from __future__ import annotations

import os
from typing import List, Tuple

from .config import AdaTraceConfig, CompatConfig
from .generator import AdaTraceGenerator
from .geometry.trajectory import Trajectory as AdaTrajectory


ADATRACE_ROOT = os.path.dirname(os.path.abspath(__file__))
DATASETS_DIR = os.path.join(ADATRACE_ROOT, "datasets")


def _write_dat_file(trajs: List[List[Tuple[float, float]]], out_path: str):
    """
    将轨迹列表写成 AdaTrace/PrivTrace 共用 .dat 格式
    """
    with open(out_path, "w", encoding="utf-8") as f:
        for i, traj in enumerate(trajs):
            f.write(f"#{i}:\n")
            f.write(">0:")
            for (x, y) in traj:
                f.write(f"{x},{y};")
            f.write("\n")


def _to_adatrace_trajs(trajs_xy: List[List[Tuple[float, float]]]) -> List[AdaTrajectory]:
    out = []
    for traj in trajs_xy:
        t = AdaTrajectory()
        for x, y in traj:
            # x=lon, y=lat
            t.addCoordinates(float(x), float(y))
        out.append(t)
    return out


def _from_adatrace_trajs(trajs: List[AdaTrajectory]):
    """
    输出格式对齐 PrivTrace api:
        [[(x,y,t), ...], ...]
    """
    out = []
    for traj in trajs:
        seq = []
        t = 0
        for i in range(traj.getSize()):
            p = traj.getPoint(i)
            x = float(p.getX())
            y = float(p.getY())
            seq.append((x, y, t))
            t += 1
        out.append(seq)
    return out


def run_with_xy_trajs(
    trajs_xy: List[List[Tuple[float, float]]],
    dataset_name: str = "bench_temp",
    epsilon: float | None = None,
    seed: int = 123,
    cell_count: int = 6,
    attacks_on: bool = False,
    stable_mode: bool = True,
    interp: bool = True,
    budget_weights: tuple[float, float, float, float] = (0.05, 0.35, 0.50, 0.10),
    persist_input: bool = False,
):
    """
    直接用 (x,y) 轨迹调用 AdaTrace，返回 [[(x,y,t),...], ...]

    参数说明：
    - epsilon -> total_epsilon
    - seed -> 随机种子
    - cell_count -> 顶层网格大小
    - attacks_on -> 是否启用 AdaTrace 原文里的攻击防御
    - stable_mode -> True 用修正版行为；False 更接近源码
    - interp -> 是否做 cell 插值
    - budget_weights -> 预算分配
    """

    if persist_input:
        # 可选调试：保留 AdaTrace/PrivTrace 共用 .dat 输入快照。
        # 默认关闭，避免开源源码树在运行 demo/test 后留下缓存文件。
        os.makedirs(DATASETS_DIR, exist_ok=True)
        in_dat = os.path.join(DATASETS_DIR, f"{dataset_name}.dat")
        _write_dat_file(trajs_xy, in_dat)

    compat = CompatConfig(
        strict_cell_division=not stable_mode,
        strict_cell_sampling=not stable_mode,
        strict_boundary_fallback=True,
        strict_singleton_fix=True,
        strict_query_degenerate_segment=not stable_mode,
        strict_trip_zero_sum=not stable_mode,
    )

    config = AdaTraceConfig(
        total_epsilon=float(1.0 if epsilon is None else epsilon),
        attacks_on=bool(attacks_on),
        interp=bool(interp),
        cell_count=int(cell_count),
        budget_weights=tuple(budget_weights),
        seed=int(seed),
        compat=compat,
    )

    ada_trajs = _to_adatrace_trajs(trajs_xy)
    generator = AdaTraceGenerator(config)
    synth_trajs = generator.fit_generate(ada_trajs)

    return _from_adatrace_trajs(synth_trajs)
