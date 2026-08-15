# -*- coding: utf-8 -*-
"""Wrapper that exposes Puts/PrivTS through the MIA GenModel interface."""

from __future__ import annotations

import os
import random
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


def _read_lines(path: Path) -> List[str]:
    with path.open("r", encoding="utf-8") as f:
        return [line.rstrip("\n") for line in f]


def _parse_points_line(line: str):
    points = []
    for p_str in line.strip().strip(";").split(";"):
        if not p_str:
            continue
        lon, lat = p_str.split(",")
        points.append((float(lon), float(lat)))
    return points


def _parse_puts_syn_file(path: Path) -> List[pd.DataFrame]:
    """Parse Puts saveSynDB output: pairs of '#id:' and '>0:lon,lat;...' lines."""
    trajs: List[pd.DataFrame] = []
    current_id = 0
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                line = line.split(":", 1)[1]
            points = _parse_points_line(line)
            if not points:
                continue
            df = pd.DataFrame(points, columns=["lon", "lat"])
            df["traj_id"] = current_id
            df["timestamp"] = np.arange(len(df), dtype=np.int64)
            trajs.append(df[["traj_id", "timestamp", "lon", "lat"]])
            current_id += 1
    return trajs


def load_puts_dataset(dataset_dir: str, limit: Optional[int] = None) -> List[pd.DataFrame]:
    """
    Load a Puts built-in dataset into list[pd.DataFrame].

    The returned DataFrames include extra raw Puts lines (`_pgeom`, `_cpath`, `_opath`) so
    PutsGenModel.fit() can write exact shadow subsets for Puts Main.py.
    """
    base = Path(dataset_dir).resolve()
    pgeom_path, cpath_path, opath_path = _pick_common_puts_files(base)

    pgeom_lines = _read_lines(pgeom_path)
    cpath_lines = _read_lines(cpath_path)
    opath_lines = _read_lines(opath_path)
    n = min(len(pgeom_lines), len(cpath_lines), len(opath_lines))
    if limit is not None:
        n = min(n, int(limit))

    trajs: List[pd.DataFrame] = []
    for i in range(n):
        cpath = cpath_lines[i].strip()
        opath = opath_lines[i].strip()
        if not cpath or not opath or len(cpath.split(",")) <= 1:
            continue

        points = _parse_points_line(pgeom_lines[i])
        if not points:
            continue

        df = pd.DataFrame(points, columns=["lon", "lat"])
        df["traj_id"] = i
        df["timestamp"] = np.arange(len(df), dtype=np.int64)
        df["_pgeom"] = pgeom_lines[i]
        df["_cpath"] = cpath
        df["_opath"] = opath
        trajs.append(df[["traj_id", "timestamp", "lon", "lat", "_pgeom", "_cpath", "_opath"]])

    return trajs


def _pick_dataset_file(dataset_dir: Path, prefix: str) -> Path:
    preferred = _sorted_dataset_files(dataset_dir, prefix)
    for path in preferred:
        return path
    raise FileNotFoundError(f"No {prefix}.* file found under {dataset_dir}")


def _sorted_dataset_files(dataset_dir: Path, prefix: str) -> List[Path]:
    return sorted(
        [p for p in dataset_dir.glob(f"{prefix}.*") if p.is_file()],
        key=lambda p: (0 if p.name.endswith(".1000") else 1 if p.name.endswith(".500") else 2, p.name),
    )


def _pick_common_puts_files(dataset_dir: Path):
    by_prefix = {prefix: _sorted_dataset_files(dataset_dir, prefix) for prefix in ("pgeom", "cpath", "opath")}
    suffix_sets = []
    for files in by_prefix.values():
        suffix_sets.append({p.name.split(".", 1)[1] for p in files if "." in p.name})
    common = set.intersection(*suffix_sets) if suffix_sets else set()
    if common:
        suffix = sorted(common, key=lambda s: (0 if s == "1000" else 1 if s == "500" else 2, s))[0]
        return tuple(dataset_dir / f"{prefix}.{suffix}" for prefix in ("pgeom", "cpath", "opath"))
    return tuple(_pick_dataset_file(dataset_dir, prefix) for prefix in ("pgeom", "cpath", "opath"))


class PutsGenModel:
    """
    MIA-compatible wrapper for dp_traj_bench/third_party/Puts/puts.

    fit(D_R):
      writes a temporary Puts Dataset/<dataset>/ subset containing pgeom/cpath/opath.

    generate_samples(m):
      invokes Puts Main.py and parses the generated GPS trajectories.
      Puts always generates as many trajectories as the fitted training subset; if m is
      smaller, this wrapper returns a deterministic sample of m trajectories.
    """

    datatype = list
    multiprocess = False

    def __init__(
        self,
        repo_dir: str,
        dataset: str = "Ucar",
        python_exec: str = "python",
        seed: int = 42,
        keep_workdir: bool = False,
        verbose: bool = True,
        sum_epsilon: float = 1.0,
        epsilon1: float = 0.33,
        epsilon2: float = 0.34,
        epsilon3: float = 0.33,
        regioncount: int = 6,
        safe_value: float = 1.5,
        speed_bins: int = 5,
        timeout_sec: Optional[int] = None,
        static_dataset: Optional[str] = None,
        main_dataset: Optional[str] = None,
    ):
        self.repo = Path(repo_dir).resolve()
        self.dataset = dataset
        self.static_dataset = static_dataset or dataset
        self.main_dataset = main_dataset or dataset
        self.python_exec = python_exec
        self.seed = int(seed)
        self.keep_workdir = bool(keep_workdir)
        self.verbose = bool(verbose)
        self.sum_epsilon = float(sum_epsilon)
        self.epsilon1 = float(epsilon1)
        self.epsilon2 = float(epsilon2)
        self.epsilon3 = float(epsilon3)
        self.regioncount = int(regioncount)
        self.safe_value = float(safe_value)
        self.speed_bins = int(speed_bins)
        self.timeout_sec = timeout_sec

        self.workdir: Optional[Path] = None
        self.dataset_dir: Optional[Path] = None
        self.output_dir: Optional[Path] = None
        self._n_trajs = 0
        self._last_output: Optional[Path] = None

    def _log(self, msg: str):
        if self.verbose:
            print(msg, flush=True)

    def _prepare_workdir(self, traj_list: List[pd.DataFrame]):
        wid = uuid.uuid4().hex[:10]
        self.workdir = Path(f"/tmp/puts_mia_{wid}").resolve()
        if self.workdir.exists():
            shutil.rmtree(self.workdir)

        self.dataset_dir = self.workdir / "Dataset" / self.dataset
        self.output_dir = self.workdir / "SyntheticDataset" / self.dataset / "MIA"
        self.dataset_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        static_dataset_dir = self.repo / "Dataset" / self.static_dataset
        geometry = static_dataset_dir / "geometry.txt"
        if not geometry.exists():
            raise FileNotFoundError(f"[PutsGenModel] missing road geometry: {geometry}")
        shutil.copy2(geometry, self.dataset_dir / "geometry.txt")

        # The reference Main.py uses the historical 50000 suffix literally.
        # Only the filenames retain that suffix; the staged subset stays tiny.
        with (self.dataset_dir / "pgeom.50000").open("w", encoding="utf-8") as pgeom_f, (
            self.dataset_dir / "cpath.50000"
        ).open("w", encoding="utf-8") as cpath_f, (self.dataset_dir / "opath.50000").open(
            "w", encoding="utf-8"
        ) as opath_f:
            for df in traj_list:
                pgeom_f.write(self._pgeom_line(df) + "\n")
                cpath_f.write(self._raw_line(df, "_cpath") + "\n")
                opath_f.write(self._raw_line(df, "_opath") + "\n")

        self._write_subset_shortest_matrix(static_dataset_dir, traj_list)

    def _pick_shortest_path_matrix(self, static_dataset_dir: Path) -> Optional[Path]:
        for name in ("shortestLengthM_1000.npy", "shortestLengthM_50000.npy"):
            path = static_dataset_dir / name
            if path.exists():
                return path
        return None

    def _write_subset_shortest_matrix(self, static_dataset_dir: Path, traj_list: List[pd.DataFrame]):
        shortest_src = self._pick_shortest_path_matrix(static_dataset_dir)
        if shortest_src is None:
            return

        used_roads = set()
        for df in traj_list:
            for road in self._raw_line(df, "_cpath").split(","):
                road = road.strip()
                if road:
                    used_roads.add(int(road))
        used_roads_sorted = sorted(used_roads)
        if not used_roads_sorted:
            return

        full = np.load(shortest_src, mmap_mode="r")
        road_to_index = self._full_road_to_index(static_dataset_dir, shortest_src)
        idx = np.asarray(
            [self._road_to_full_shortest_index(static_dataset_dir, road, road_to_index) for road in used_roads_sorted],
            dtype=np.int64,
        )
        subset = np.asarray(full[np.ix_(idx, idx)])
        np.save(self.dataset_dir / "shortestLengthM_50000.npy", subset)

    def _road_to_full_shortest_index(self, static_dataset_dir: Path, road: int, road_to_index: Dict[int, int]) -> int:
        try:
            return road_to_index[int(road)]
        except KeyError as exc:
            raise KeyError(f"road id {road} not found in source Puts cpath files under {static_dataset_dir}") from exc

    @staticmethod
    def _full_road_to_index(static_dataset_dir: Path, shortest_src: Path) -> Dict[int, int]:
        cpath = PutsGenModel._cpath_for_shortest_matrix(static_dataset_dir, shortest_src)
        used = set()
        with cpath.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or len(line.split(",")) <= 1:
                    continue
                used.update(int(x) for x in line.split(",") if x)
        road_to_index = {road: i for i, road in enumerate(sorted(used))}

        full_shape = np.load(shortest_src, mmap_mode="r").shape
        if len(full_shape) != 2 or full_shape[0] != full_shape[1] or full_shape[0] != len(road_to_index):
            raise ValueError(
                f"Puts shortest matrix {shortest_src} has shape {full_shape}, "
                f"but {cpath} contains {len(road_to_index)} used roads"
            )
        return road_to_index

    @staticmethod
    def _cpath_for_shortest_matrix(static_dataset_dir: Path, shortest_src: Path) -> Path:
        suffix = shortest_src.stem.removeprefix("shortestLengthM_")
        cpath = static_dataset_dir / f"cpath.{suffix}"
        if cpath.exists():
            return cpath
        return _pick_dataset_file(static_dataset_dir, "cpath")

    @staticmethod
    def _raw_line(df: pd.DataFrame, col: str) -> str:
        if col not in df.columns:
            raise ValueError(f"Puts trajectory is missing required raw column {col}")
        return str(df[col].iloc[0]).strip()

    @staticmethod
    def _pgeom_line(df: pd.DataFrame) -> str:
        if "_pgeom" in df.columns:
            return str(df["_pgeom"].iloc[0]).strip()
        return ";".join(f"{float(row.lon)},{float(row.lat)}" for row in df.itertuples())

    def fit(self, rawA):
        if not isinstance(rawA, list):
            rawA = list(rawA)
        if not rawA:
            raise ValueError("PutsGenModel.fit() received an empty trajectory list")

        random.seed(self.seed)
        np.random.seed(self.seed)
        self._n_trajs = len(rawA)
        self._prepare_workdir(rawA)
        self._log(f"[PutsGenModel] workdir={self.workdir}, n_trajs={self._n_trajs}")
        return self

    def generate_samples(self, m: int) -> List[pd.DataFrame]:
        assert self.workdir is not None and self.dataset_dir is not None and self.output_dir is not None, "call fit() first"

        random.seed(self.seed)
        np.random.seed(self.seed)

        cmd = [
            self.python_exec,
            "Main.py",
            "--dataset",
            self.main_dataset,
            "--original_data",
            str(self.dataset_dir) + os.sep,
            "--matched_data",
            str(self.dataset_dir) + os.sep,
            "--road_network",
            str(self.dataset_dir) + os.sep,
            "--output_path",
            str(self.output_dir) + os.sep,
            "--speed_bins",
            str(self.speed_bins),
            "--sum_epsilon",
            str(self.sum_epsilon),
            "--epsilon1",
            str(self.epsilon1),
            "--epsilon2",
            str(self.epsilon2),
            "--epsilon3",
            str(self.epsilon3),
            "--regioncount",
            str(self.regioncount),
            "--safeValue",
            str(self.safe_value),
        ]
        self._log(f"[PutsGenModel] RUN: {' '.join(cmd)} (cwd={self.repo})")
        env = os.environ.copy()
        env.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
        env["PYTHONHASHSEED"] = str(self.seed)
        subprocess.run(cmd, cwd=str(self.repo), env=env, check=True, timeout=self.timeout_sec)

        out_files = [p for p in self.output_dir.iterdir() if p.is_file()]
        if not out_files:
            raise FileNotFoundError(f"[PutsGenModel] no synthetic output found in {self.output_dir}")
        out_files.sort(key=lambda p: p.stat().st_mtime)
        self._last_output = out_files[-1]

        D_S = _parse_puts_syn_file(self._last_output)
        if int(m) < len(D_S):
            D_S = D_S[: int(m)]

        if (not self.keep_workdir) and self.workdir.exists():
            shutil.rmtree(self.workdir, ignore_errors=True)
            self.workdir = None

        return D_S
