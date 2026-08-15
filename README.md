# DP Trajectory Benchmark

## Install the minimal core

```bash
python -m pip install -e .
dp-traj-attack --help
```

This copy bundles PrivTrace, AdaTrace, MTNet, PUTS and SPRT code without checkpoints
or generated artifacts. `data/demo_trajectories.csv` is a deterministic
synthetic 12-trajectory dataset for reproducing the integration path; it is not
a scientific benchmark dataset. PUTS additionally bundles a five-segment
artificial road network used only by this smoke test. See `OPEN_SOURCE.md` for
the licensing/provenance checklist.

`dp_traj_bench` evaluates differentially private trajectory generators through
privacy attacks. This minimal release supports PrivTrace, AdaTrace, MTNet, PUTS
and SPRT through algorithm-specific adapters. Paper-scale utility experiments are
outside this release boundary.

## Canonical data contract

Framework code uses a point-level pandas DataFrame with these required columns:

| column | meaning |
| --- | --- |
| `traj_id` | trajectory identifier |
| `timestamp` | ordering value within a trajectory |
| `lon` | longitude in `[-180, 180]` |
| `lat` | latitude in `[-90, 90]` |

`user_id` is retained for compatibility with existing generator adapters.
Discrete cells, road-network attributes and token sequences are derived or
backend-specific representations rather than replacements for this contract.

## Development checks

Run the dependency-free test runner inside the project conda environment:

```bash
conda run -n traj python -m unittest discover -s tests -v
python scripts/check_release.py
```

See `docs/ARCHITECTURE.md` for generator/attack extension boundaries and
`docs/FEEDBACK_COMPLIANCE.md` for the exact distinction between feedback
compliance, small integration reproducibility and full paper reproduction.

## Privacy attack boundary

MIA and LIA orchestration lives in `dp_traj_bench/privacy`. Third-party generator
implementations are not edited: the attack benchmarks consume a factory whose
instances expose only `fit(list[DataFrame])` and `generate_samples(m)`.

- `run_mia_benchmark`: balanced IN/OUT shadow-model attack with AUC and attack
  advantage (`TPR - FPR`).
- `run_lia_benchmark`: destination-cell inference from an observed trajectory
  prefix, reporting member/non-member success and linkage rates.

## Reproducible demo

Use one entry point. Change `--method` and `--attack`; all bundled backends read
the same demo CSV. The demo preset selects intentionally small backend settings.

```bash
python -m dp_traj_bench.commands.privacy_attack \
  --attack mia --method adatrace --demo-preset \
  --data data/demo_trajectories.csv --output out/adatrace_mia.json \
  --feature-set trajectory-target
```

Other method/attack combinations use the same shape:

```bash
# AdaTrace LIA
python -m dp_traj_bench.commands.privacy_attack --attack lia \
  --method adatrace --demo-preset --data data/demo_trajectories.csv \
  --output out/adatrace_lia.json

# PrivTrace MIA (replace mia with lia for LIA)
python -m dp_traj_bench.commands.privacy_attack --attack mia \
  --method privtrace --demo-preset --data data/demo_trajectories.csv \
  --output out/privtrace_mia.json --feature-set trajectory-target

# MTNet requires the optional torch environment and trains a one-epoch model
python -m dp_traj_bench.commands.privacy_attack --attack lia \
  --method mtnet --demo-preset --data data/demo_trajectories.csv \
  --output out/mtnet_lia.json

# PUTS MIA (replace mia with lia for LIA)
python -m dp_traj_bench.commands.privacy_attack --attack mia \
  --method puts --demo-preset --data data/demo_trajectories.csv \
  --output out/puts_mia.json

# SPRT MIA (replace mia with lia for LIA)
python -m dp_traj_bench.commands.privacy_attack --attack mia \
  --method sprt --demo-preset --data data/demo_trajectories.csv \
  --output out/sprt_mia.json --feature-set trajectory-target
```

Run the complete small matrix with:

```bash
conda run -n traj python scripts/run_demo_matrix.py
```

Defaults are deliberately small: eight training and synthetic trajectories,
one MIA shadow model, two evaluation trials, and a 4x4 grid. The demo preset
further uses `epsilon=10`, ten training trajectories and one effective output
per PrivTrace release, four/two for MTNet, and eight/two plus one road region
for PUTS. SPRT currently uses the coordinate-trajectory public adapter while
keeping the renamed Java source snapshot under `third_party/sprt`. These
settings validate wiring only; increase them for research experiments.

MIA 默认保留早期的 `release-grid` 基线。使用原项目中更完整的轨迹与
目标相关特征时，增加：

```bash
--feature-set trajectory-target --grid-size 6 --top-k-cells 20 \
--time-mode off --bigram-topk 50 --knn-max-trajs 200 \
--target-topk-sim 5
```

该特征集包括轨迹数量和长度统计、热点网格、可选时间分布、覆盖度/熵/
稀有网格、转移 bigram、参考集 KNN 密度，以及四项目标轨迹相似度特征。
`--time-mode auto` 会在数据含有效时间戳时加入小时直方图；`ref` 在时间
不可用时使用固定参考分布。`--bigram-topk 0` 或 `--no-knn` 可关闭对应块。

Method-specific options can override the preset as inline JSON or a JSON file:

```bash
python -m dp_traj_bench.commands.privacy_attack \
  --attack lia --method adatrace \
  --data data/demo_trajectories.csv --output out/adatrace_lia.json \
  --epsilon 5 --prefix-len 8 \
  --method-config '{"cell_count": 6, "stable_mode": true}'
```

LIA 统一使用 release-support 特征：组合部分轨迹几何、网格直方图，以及
发布集中 top-k 相似轨迹的终点分布与统计量。该设计直接对应“根据已知
部分轨迹推断隐藏终点”的攻击目标，并用于全部生成方法。

## Adding another MIA

The benchmark separates the common IN/OUT shadow-data game from the attack
model. An external MIA only needs `fit(features, labels)` and `score(features)`;
the latter returns one continuous membership score per sample. Register its
factory before running the benchmark:

```python
from dp_traj_bench.privacy import register_mia_attack

register_mia_attack("my-mia", MyMIA)
```

Select it programmatically with `MIAConfig(attack_method="my-mia")`, or in a
CLI integration with `--mia-method my-mia --mia-config '{"option": 1}'`.
Feature extraction, balanced IN/OUT releases, thresholds and common metrics
remain controlled by the benchmark. The repository only bundles `shadow-rf`;
names such as DOMIAS and TAMIS are not claimed as implemented.

For external datasets, PrivTrace/AdaTrace/SPRT use canonical point CSV and MTNet
also accepts its native whitespace token file. PUTS requires its native matched
road files (`pgeom.*`, `cpath.*`, `opath.*`), road `geometry.txt`, and shortest
path matrix; the canonical CSV route is intentionally limited to the bundled
artificial demo mapping.
