# dp_traj_bench/generators/mtnet/genmodel_wrapper.py
# -*- coding: utf-8 -*-

import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from typing import List, Optional, Dict, Any

import pandas as pd

STOP_ID = 0
FIX_COLS = 22
TRAJ_FIX_LEN = 21


def _ensure_stop(tokens, stop_id=STOP_ID):
    tokens = list(map(int, tokens))
    if not tokens:
        return [stop_id]
    if tokens[-1] != stop_id:
        tokens.append(stop_id)
    return tokens


def write_trajs_demo_csv(traj_list: List[pd.DataFrame], out_path: Path):
    """
    Write 22 ints each line for MTNet loader.
    Store real tokens WITHOUT final STOP in first 21 cols, last col is 0 for TRIM_STOP to drop.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for df in traj_list:
            toks = _ensure_stop(df["tok"].tolist(), STOP_ID)
            if toks and toks[-1] == STOP_ID:
                toks = toks[:-1]  # drop final stop for storage

            toks = toks[:TRAJ_FIX_LEN]
            toks = toks + [0] * (TRAJ_FIX_LEN - len(toks))
            row = toks + [0]  # 22nd col (trimmed by loader)

            if len(row) != FIX_COLS:
                raise ValueError(f"write_trajs_demo_csv: expected {FIX_COLS} cols, got {len(row)}")

            f.write(" ".join(map(str, row)) + "\n")


def write_tstamps_demo_csv(traj_list: List[pd.DataFrame], out_path: Path):
    """
    Write 22 floats each line: epoch + 21 costs.
    Must avoid all-zero costs -> use epoch=0 and costs=1.0 for stability.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for _ in traj_list:
            epoch = 0.0
            costs = [1.0] * TRAJ_FIX_LEN
            row = [epoch] + costs

            if len(row) != FIX_COLS:
                raise ValueError(f"write_tstamps_demo_csv: expected {FIX_COLS} cols, got {len(row)}")

            f.write(" ".join(f"{x:.2f}" for x in row) + "\n")


def parse_syn_txt(path: Path, stop_id=STOP_ID) -> List[pd.DataFrame]:
    """
    syn_trajs_m*.txt: each row variable length, ends with stop_id.
    Trim at first stop_id, keep stop_id.
    Returns list[df] with columns: traj_id, pos, tok
    """
    rawA = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            toks = [int(x) for x in line.split()]

            out = []
            for x in toks:
                out.append(x)
                if x == stop_id:
                    break
            if not out:
                out = [stop_id]
            if out[-1] != stop_id:
                out.append(stop_id)

            df = pd.DataFrame({"traj_id": i, "pos": list(range(len(out))), "tok": out})
            rawA.append(df)
    return rawA


class MTNetGenModel:
    """
    Wrapper:
      fit(D_R) -> write csv under isolated workdir + run train.py
      generate_samples(m) -> run synth.py --ckpt <latest_pth> + parse output

    新增：DP-SGD 透传（Opacus），通过 env 传给 MTNet 的 config/train。
    """

    def __init__(
        self,
        repo_dir: str,
        base_static_dir: str,
        city: str = "demo",
        python_exec: Optional[str] = None,
        seed: int = 42,
        keep_workdir: bool = False,
        verbose: bool = True,

        # ---- DP-SGD controls (optional) ----
        dp_enabled: bool = False,
        dp_noise_multiplier: float = 1.1,
        dp_max_grad_norm: float = 1.0,
        dp_delta: float = 1e-5,
        dp_secure_rng: bool = False,

        # DP 训练几乎肯定需要更小 batch；允许 wrapper 直接覆盖 MTNet 的 batch
        mtnet_batch_size: Optional[int] = None,

        # 训练 epoch 也可通过 env 覆盖（如果你在 config.py 里加了对应读取）
        mtnet_epochs: Optional[int] = None,
        timeout_sec: int = 300,
    ):
        self.repo = Path(repo_dir).resolve()
        self.base_static = Path(base_static_dir).resolve()
        self.city = city
        self.python_exec = python_exec or os.getenv("MTNET_PYTHON") or sys.executable
        self.seed = int(seed)
        self.keep_workdir = keep_workdir
        self.verbose = verbose

        # DP params
        self.dp_enabled = bool(dp_enabled)
        self.dp_noise_multiplier = float(dp_noise_multiplier)
        self.dp_max_grad_norm = float(dp_max_grad_norm)
        self.dp_delta = float(dp_delta)
        self.dp_secure_rng = bool(dp_secure_rng)

        self.mtnet_batch_size = int(mtnet_batch_size) if mtnet_batch_size is not None else None
        self.mtnet_epochs = int(mtnet_epochs) if mtnet_epochs is not None else None
        self.timeout_sec = int(timeout_sec)

        self.workdir: Optional[Path] = None
        self._n_trajs: int = 0
        self._ckpt_path: Optional[Path] = None

    def _log(self, msg: str):
        if self.verbose:
            print(msg, flush=True)

    def _prepare_workdir(self, traj_list: List[pd.DataFrame]):
        wid = uuid.uuid4().hex[:10]
        self.workdir = Path(f"/tmp/mtnet_mia_{wid}").resolve()
        if self.workdir.exists():
            shutil.rmtree(self.workdir)
        (self.workdir / "data" / self.city).mkdir(parents=True, exist_ok=True)
        (self.workdir / "params").mkdir(parents=True, exist_ok=True)

        # copy static files
        static_city = self.base_static / self.city
        dst_city = self.workdir / "data" / self.city
        for fn in ["edge_adj.txt", "edge_property.txt", "temporal_32.emb"]:
            src = static_city / fn
            if not src.exists():
                raise FileNotFoundError(f"[MTNetGenModel] static file missing: {src}")
            shutil.copy2(src, dst_city / fn)

        # write training csvs
        write_trajs_demo_csv(traj_list, dst_city / "trajs_demo.csv")
        write_tstamps_demo_csv(traj_list, dst_city / "tstamps_demo.csv")

    def _env(self, n_trajs: int) -> Dict[str, str]:
        """
        构造 subprocess 的环境变量：
        - 指向隔离 workdir 的 data/params
        - 控制 split/use/seed 等
        - 新增 DP-SGD 相关 env（如果 dp_enabled）
        """
        assert self.workdir is not None
        env = os.environ.copy()
        env["MTNET_CITY"] = self.city
        env["MTNET_DATA_BASE"] = str(self.workdir / "data") + os.sep
        env["MTNET_PARAM_BASE"] = str(self.workdir / "params") + os.sep

        # ensure Te = 1 (split_point = n-1)
        if n_trajs >= 2:
            env["MTNET_SPLIT_PER"] = str((n_trajs - 1) / n_trajs)
        else:
            env["MTNET_SPLIT_PER"] = "1.0"

        env["MTNET_USE_PER"] = "1.0"
        env["MTNET_SEED"] = str(self.seed)
        env["MTNET_NO_SHUFFLE"] = "1"

        # IMPORTANT: disable evaluation to avoid division-by-zero on tiny test sets
        env["MTNET_DISABLE_EVAL"] = "1"

        # Optional overrides for training hyperparams (if your MTNet config.py supports reading them)
        if self.mtnet_batch_size is not None:
            env["MTNET_BATCH_SIZE"] = str(self.mtnet_batch_size)
        if self.mtnet_epochs is not None:
            env["MTNET_EPOCHS"] = str(self.mtnet_epochs)

        # ---- DP-SGD envs (requires MTNet config.py/train.py to read these) ----
        env["MTNET_DP"] = "1" if self.dp_enabled else "0"
        if self.dp_enabled:
            env["MTNET_DP_NOISE_MULTIPLIER"] = str(self.dp_noise_multiplier)
            env["MTNET_DP_MAX_GRAD_NORM"] = str(self.dp_max_grad_norm)
            env["MTNET_DP_DELTA"] = str(self.dp_delta)
            env["MTNET_DP_SECURE_RNG"] = "1" if self.dp_secure_rng else "0"

            # DP 下强烈建议：小 batch、drop_last、num_workers=0（这些在 train.py 里我们已按 DP 开关处理）
            # 这里仅做提示日志
            self._log(
                f"[MTNetGenModel][DP] enabled: noise={self.dp_noise_multiplier}, "
                f"clip={self.dp_max_grad_norm}, delta={self.dp_delta}, "
                f"secure_rng={self.dp_secure_rng}, batch={self.mtnet_batch_size}"
            )

        return env

    def _pick_latest_pth(self) -> Path:
        """Pick the latest modified *.pth under workdir/params."""
        assert self.workdir is not None
        pdir = self.workdir / "params"
        cands = list(pdir.glob("*.pth"))
        if not cands:
            raise FileNotFoundError(f"[MTNetGenModel] no *.pth found in {pdir}")

        # sort by mtime
        cands.sort(key=lambda p: p.stat().st_mtime)
        return cands[-1]

    def fit(self, traj_list: List[pd.DataFrame]):
        if not isinstance(traj_list, list):
            traj_list = list(traj_list)

        self._n_trajs = len(traj_list)
        self._prepare_workdir(traj_list)
        self._log(f"[MTNetGenModel] workdir={self.workdir}")

        cmd = [self.python_exec, "train.py"]
        self._log(f"[MTNetGenModel] RUN: {' '.join(cmd)} (cwd={self.repo})")
        subprocess.run(
            cmd, cwd=str(self.repo), env=self._env(self._n_trajs),
            check=True, timeout=self.timeout_sec,
        )

        # after training, find the saved checkpoint (Logger saves <name>.pth)
        self._ckpt_path = self._pick_latest_pth()
        self._log(f"[MTNetGenModel] picked ckpt: {self._ckpt_path}")
        return self

    def generate_samples(self, m: int) -> List[pd.DataFrame]:
        assert self.workdir is not None, "call fit() first"

        # If fit() didn't set it (should), re-scan.
        if self._ckpt_path is None or (not self._ckpt_path.exists()):
            self._ckpt_path = self._pick_latest_pth()
            self._log(f"[MTNetGenModel] picked ckpt: {self._ckpt_path}")

        out_dir = self.workdir / "syn"
        out_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            self.python_exec, "synth.py",
            "--ckpt", str(self._ckpt_path),
            "--m", str(m),
            "--trim_stop",
            "--out_dir", str(out_dir),
        ]
        self._log(f"[MTNetGenModel] RUN: {' '.join(cmd)} (cwd={self.repo})")
        subprocess.run(
            cmd, cwd=str(self.repo), env=self._env(max(self._n_trajs, 2)),
            check=True, timeout=self.timeout_sec,
        )

        syn_path = out_dir / f"syn_trajs_m{m}.txt"
        if not syn_path.exists():
            raise FileNotFoundError(f"[MTNetGenModel] synth output not found: {syn_path}")

        D_S = parse_syn_txt(syn_path, stop_id=STOP_ID)

        if (not self.keep_workdir) and self.workdir.exists():
            shutil.rmtree(self.workdir, ignore_errors=True)
            self.workdir = None

        return D_S
