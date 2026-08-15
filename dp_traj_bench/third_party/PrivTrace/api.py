# third_party/PrivTrace/api.py
import os, sys, subprocess, time
from typing import List, Tuple

from .config import folder_and_file_names

PRIVTRACE_ROOT = os.path.dirname(os.path.abspath(__file__))
DATASETS_DIR = os.path.join(PRIVTRACE_ROOT, "datasets")
DEFAULT_OUT = os.path.join(PRIVTRACE_ROOT, "generated_tras.txt")
RESULT_FILE_NAME = "eps4.txt"
CONFIGURED_OUT = os.path.join(PRIVTRACE_ROOT, folder_and_file_names.result_file_name)

def _write_dat_file(trajs: List[List[Tuple[float, float]]], out_path: str):
    """
    将轨迹列表写PrivTrace 所需 .dat 格式
    trajs: [ [(x,y),(x,y),...],  [(x,y),...], ... ]
    """
    with open(out_path, "w", encoding="utf-8") as f:
        for i, traj in enumerate(trajs):
            f.write(f"#{i}:\n")
            f.write(">0:")
            for (x, y) in traj:
                f.write(f"{x},{y};")
            f.write("\n")

def _parse_generated_file(path: str):
    """
    读取默认输出 generated_tras.txt，解析为 [[(x,y,t),...], ...]
    如果没有时间戳，生成一个简单的递增 t
    """
    trajs = []
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]

    i = 0
    while i < len(lines):
        # 期望成对：第1"#idx:"，第2">0:x,y;..."
        if not lines[i].startswith("#"):
            i += 1
            continue
        idx_line = lines[i]; pts_line = lines[i+1] if i+1 < len(lines) else ""
        i += 2

        # 解析
        pts_line = pts_line.split(":")[-1]  # 去掉前缀 >0:
        pairs = [p for p in pts_line.split(";") if p]
        traj = []
        t = 0
        for p in pairs:
            x_str, y_str = p.split(",")
            x = float(x_str); y = float(y_str)
            traj.append((x, y, t))
            t += 1
        trajs.append(traj)
    return trajs


def _safe_remove_many(paths):
    for path in set(paths):
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass

def run_with_xy_trajs(
    trajs_xy: List[List[Tuple[float, float]]],
    dataset_name: str,
    epsilon: float | None = None,
    timeout_sec: int = 3600,
    level1_initial_parameter: float | None = None,
    level1_divide_threshold: int | None = None,
    level2_initial_parameter: float | None = None,
    level2_divide_threshold: int | None = None,
    traj_num_to_generate: int | None = None,
):
    """
    (x,y) 轨迹直接调用 PrivTrace,dataset_name 用作 .dat 文件名。

     参数映射关系：
      - epsilon -> total_epsilon
      - level1_initial_parameter -> Divide.level1_divide_parameter 中的 initial_parameter
      - level1_divide_threshold  -> Divide.level1_divide_parameter 中的 divide_threshold
      - level2_initial_parameter -> Divide.subdividing_parameter 中的 initial_parameter
      - level2_divide_threshold  -> Divide.subdividing_parameter 中的 divide_threshold
      - traj_num_to_generate     -> ParameterCarrier.trajectory_number_to_generate
    """
    os.makedirs(DATASETS_DIR, exist_ok=True)
    in_dat = os.path.join(DATASETS_DIR, f"{dataset_name}.dat")

    # 1) 写入 .dat
    _write_dat_file(trajs_xy, in_dat)

    # 2) 构造 CLI，传给 main.py
    cmd = [sys.executable, "main.py", f"--dataset_file_name={os.path.basename(in_dat)}"]
    result_out = os.path.join(PRIVTRACE_ROOT, RESULT_FILE_NAME)
    alt = os.path.join(DATASETS_DIR, "generated_tras.txt")
    for stale in (DEFAULT_OUT, result_out, CONFIGURED_OUT, alt):
        if os.path.exists(stale):
            os.remove(stale)

    cleanup_paths = (in_dat, DEFAULT_OUT, result_out, CONFIGURED_OUT, alt)
    try:
        #  这里真正把参数从 Python 传入 PrivTrace CLI
        if epsilon is not None:
            cmd.append(f"--total_epsilon={epsilon}")
        if level1_initial_parameter is not None:
            cmd.append(f"--level1_initial_parameter={level1_initial_parameter}")
        if level1_divide_threshold is not None:
            cmd.append(f"--level1_divide_threshold={level1_divide_threshold}")
        if level2_initial_parameter is not None:
            cmd.append(f"--level2_initial_parameter={level2_initial_parameter}")
        if level2_divide_threshold is not None:
            cmd.append(f"--level2_divide_threshold={level2_divide_threshold}")
        if traj_num_to_generate is not None:
            cmd.append(f"--trajectory_number_to_generate={traj_num_to_generate}")

        proc = subprocess.run(
            cmd,
            cwd=PRIVTRACE_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout_sec,
        )

        if proc.returncode != 0:
            raise RuntimeError(
                f"PrivTrace failed.\nSTDOUT:\n{proc.stdout}\n\nSTDERR:\n{proc.stderr}"
            )

        # 3) 解析输出。当前 PrivTrace writer 使用 config.folder_and_file_names.result_file_name。
        candidates = (CONFIGURED_OUT, result_out, DEFAULT_OUT, alt)
        out_path = next((path for path in candidates if os.path.exists(path)), None)
        if out_path is None:
            raise FileNotFoundError(f"Cannot find generated file in: {', '.join(candidates)}")
        return _parse_generated_file(out_path)
    finally:
        # PrivTrace upstream CLI is file-oriented. Keep the wrapper source-release
        # friendly by deleting files generated for this one invocation, even if
        # the subprocess fails or output detection changes.
        _safe_remove_many(cleanup_paths)
