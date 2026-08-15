#!/usr/bin/env python3
"""Fail when a minimal source release contains known local artifacts."""

from __future__ import annotations

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "README.md",
    "OPEN_SOURCE.md",
    "docs/ARCHITECTURE.md",
    "docs/FEEDBACK_COMPLIANCE.md",
    "data/demo_trajectories.csv",
    "dp_traj_bench/commands/privacy_attack.py",
)
FORBIDDEN_TOP_LEVEL = ("build", "dist", "out", "outputs", "results", "dp_traj_bench.egg-info")
FORBIDDEN_FILE_PATTERNS = ("*.pyc", "*.pyo", "*.dat", "*.bak", ".DS_Store")
FORBIDDEN_DIR_NAMES = ("__pycache__", ".pytest_cache", "target")
FORBIDDEN_RUNTIME_FILES = ("generated_tras.txt", "eps4.txt", "didieps10.txt")


def main() -> int:
    problems: list[str] = []
    for relative in REQUIRED:
        if not (ROOT / relative).is_file():
            problems.append(f"missing required file: {relative}")
    for relative in FORBIDDEN_TOP_LEVEL:
        if (ROOT / relative).exists():
            problems.append(f"remove generated path: {relative}")
    for dirname in FORBIDDEN_DIR_NAMES:
        for path in ROOT.rglob(dirname):
            problems.append(f"remove generated directory: {path.relative_to(ROOT).as_posix()}")
    for pattern in FORBIDDEN_FILE_PATTERNS:
        for path in ROOT.rglob(pattern):
            problems.append(f"remove generated file: {path.relative_to(ROOT).as_posix()}")
    for filename in FORBIDDEN_RUNTIME_FILES:
        for path in ROOT.rglob(filename):
            problems.append(f"remove runtime output: {path.relative_to(ROOT).as_posix()}")
    extra_data = sorted(
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "data").glob("*")
        if p.name != "demo_trajectories.csv"
    )
    problems.extend(f"remove non-demo data: {path}" for path in extra_data)
    if problems:
        print("Release check failed:")
        print("\n".join(f"- {problem}" for problem in problems))
        return 1
    print("Release layout check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
