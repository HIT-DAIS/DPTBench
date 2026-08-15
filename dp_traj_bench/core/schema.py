from __future__ import annotations
from dataclasses import dataclass
from typing import ClassVar, Optional
import pandas as pd


@dataclass
class TrajectoryRecord:
    """A point in the canonical, point-level trajectory representation."""

    traj_id: object
    timestamp: object
    lat: float
    lon: float
    user_id: Optional[object] = None
    speed: Optional[float] = None
    edge_id: Optional[object] = None


class Schema:
    """Validation and normalization for point-level GPS trajectories.

    The canonical columns are ``traj_id``, ``timestamp``, ``lon`` and ``lat``.
    ``user_id`` is retained when present because the existing generator adapters
    use it as their grouping key.
    """

    REQUIRED: ClassVar[tuple[str, ...]] = ("traj_id", "timestamp", "lon", "lat")
    OPTIONAL: ClassVar[tuple[str, ...]] = ("user_id", "speed", "edge_id", "loc_id")
    ALIASES: ClassVar[dict[str, tuple[str, ...]]] = {
        "traj_id": ("trajectory_id", "tid", "user_id", "userid", "uid"),
        "timestamp": ("t", "time", "ts", "datetime", "date_time"),
        "lon": ("lng", "longitude", "x"),
        "lat": ("latitude", "y"),
    }

    @classmethod
    def validate(cls, df: pd.DataFrame) -> None:
        """Validate required columns, nulls and coordinate ranges."""
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected pandas.DataFrame, got {type(df).__name__}")
        missing = [c for c in cls.REQUIRED if c not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        if df.empty:
            raise ValueError("Trajectory data is empty")
        if df[list(cls.REQUIRED)].isna().any().any():
            raise ValueError("Required trajectory columns contain null values")
        if not df["lon"].between(-180, 180).all():
            raise ValueError("Longitude values must be within [-180, 180]")
        if not df["lat"].between(-90, 90).all():
            raise ValueError("Latitude values must be within [-90, 90]")

    @classmethod
    def enforce(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Return a normalized copy without discarding algorithm-specific columns."""
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected pandas.DataFrame, got {type(df).__name__}")

        out = df.copy()
        lower_to_original = {str(col).lower(): col for col in out.columns}
        rename = {}
        for canonical, aliases in cls.ALIASES.items():
            if canonical in out.columns:
                continue
            for alias in aliases:
                source = lower_to_original.get(alias)
                if source is not None:
                    rename[source] = canonical
                    break
        out = out.rename(columns=rename)

        # Keep user_id for old adapters even when traj_id is the input grouping key.
        if "user_id" not in out.columns and "traj_id" in out.columns:
            out["user_id"] = out["traj_id"]

        out["lon"] = pd.to_numeric(out["lon"], errors="coerce")
        out["lat"] = pd.to_numeric(out["lat"], errors="coerce")
        cls.validate(out)
        return out.sort_values(["traj_id", "timestamp"], kind="stable").reset_index(drop=True)
