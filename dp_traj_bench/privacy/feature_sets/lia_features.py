"""Release-aware location-inference features used by the original demos."""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from typing import Sequence

import numpy as np
import pandas as pd


def _haversine(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    lon1, lat1, lon2, lat2 = map(radians, (lon1, lat1, lon2, lat2))
    dlon, dlat = lon2 - lon1, lat2 - lat1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * 6_371_000.0 * asin(sqrt(a))


class LIAReleaseSupportFeatures:
    """AdaTrace LIA features for a partial trajectory and one release.

    The vector contains partial geometry and its grid histogram, followed by
    the endpoint-cell histogram and summary statistics of the closest release
    trajectories.
    """

    def __init__(self, bounds, grid_size=(6, 6), topk=5):
        self.bounds = tuple(float(x) for x in bounds)
        self.grid_size = tuple(int(x) for x in grid_size)
        self.topk = int(topk)

    def _cells(self, trajectory: pd.DataFrame) -> np.ndarray:
        gx, gy = self.grid_size
        min_lon, max_lon, min_lat, max_lat = self.bounds
        x = (trajectory.lon.to_numpy(float) - min_lon) / (max_lon - min_lon + 1e-12)
        y = (trajectory.lat.to_numpy(float) - min_lat) / (max_lat - min_lat + 1e-12)
        ix = np.clip((np.clip(x, 0, 1 - 1e-9) * gx).astype(int), 0, gx - 1)
        iy = np.clip((np.clip(y, 0, 1 - 1e-9) * gy).astype(int), 0, gy - 1)
        return ix * gy + iy

    @staticmethod
    def _length_m(trajectory: pd.DataFrame) -> float:
        if len(trajectory) < 2:
            return 0.0
        values = trajectory[["lon", "lat"]].to_numpy(float)
        return float(sum(
            _haversine(*values[i - 1], *values[i]) for i in range(1, len(values))
        ))

    def destination_cell(self, trajectory: pd.DataFrame) -> int:
        return int(self._cells(trajectory.iloc[[-1]])[0])

    def mask_destination(self, trajectory: pd.DataFrame):
        if len(trajectory) < 2:
            return None
        return trajectory.iloc[:-1].reset_index(drop=True)

    def _partial_features(self, partial: pd.DataFrame) -> np.ndarray:
        gx, gy = self.grid_size
        cells = self._cells(partial)
        hist = np.bincount(cells, minlength=gx * gy).astype(np.float32)
        if hist.sum() > 0:
            hist /= hist.sum()
        first, last = partial.iloc[0], partial.iloc[-1]
        scalars = np.asarray([
            len(partial), self._length_m(partial),
            first.lon, first.lat, last.lon, last.lat,
            partial.lon.min(), partial.lon.max(),
            partial.lat.min(), partial.lat.max(),
        ], dtype=np.float32)
        return np.concatenate([scalars, hist])

    def _support_features(
        self, partial: pd.DataFrame, released: Sequence[pd.DataFrame]
    ) -> np.ndarray:
        gx, gy = self.grid_size
        ranked = []
        p_last = partial.iloc[-1]
        for trajectory in released:
            if len(trajectory) < 2:
                continue
            t_last = trajectory.iloc[-1]
            distance = _haversine(p_last.lon, p_last.lat, t_last.lon, t_last.lat)
            distance += 10.0 * abs(len(partial) - len(trajectory))
            ranked.append((distance, trajectory))
        picked = [trajectory for _, trajectory in sorted(ranked, key=lambda x: x[0])[:self.topk]]
        hist = np.zeros(gx * gy, dtype=np.float32)
        lons, lats, lengths = [], [], []
        for trajectory in picked:
            hist[self.destination_cell(trajectory)] += 1
            lons.append(float(trajectory.lon.iloc[-1]))
            lats.append(float(trajectory.lat.iloc[-1]))
            lengths.append(self._length_m(trajectory))
        if hist.sum() > 0:
            hist /= hist.sum()
        summary = np.asarray([
            np.mean(lons), np.std(lons), np.mean(lats), np.std(lats),
            np.mean(lengths), np.std(lengths),
        ], dtype=np.float32) if picked else np.zeros(6, dtype=np.float32)
        return np.concatenate([hist, summary])

    def extract(self, partial: pd.DataFrame, release: pd.DataFrame) -> np.ndarray:
        released = [g.reset_index(drop=True) for _, g in release.groupby("traj_id", sort=False)]
        return np.concatenate([
            self._partial_features(partial), self._support_features(partial, released)
        ]).astype(np.float32)

    @property
    def feature_dim(self) -> int:
        cells = self.grid_size[0] * self.grid_size[1]
        return 2 * cells + 16
