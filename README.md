# DPTBench

DPTBench is a minimal platform for running privacy attacks against trajectory
generation methods. This release provides one small reproducible dataset and a
single command-line entry point for MIA and LIA experiments.

Bundled methods:

- `adatrace`
- `privtrace`
- `mtnet`
- `puts`
- `sprt`

## Installation

```bash
conda activate traj
python -m pip install -e .
```

The core platform depends on `numpy`, `pandas`, and `scikit-learn`. MTNet and
PUTS require optional deep-learning/scientific packages such as `torch`; use the
provided `traj` conda environment if available.

## Data format

The default demo file is:

```bash
data/demo_trajectories.csv
```

Input CSV files should contain point-level trajectories with these columns:

```text
traj_id,timestamp,lon,lat
```

`user_id` is optional and is used only for compatibility with some backends.

## Run MIA

Change `--method` to select a generation method.

```bash
python -m dp_traj_bench.commands.privacy_attack \
  --attack mia \
  --method adatrace \
  --demo-preset \
  --data data/demo_trajectories.csv \
  --output out/adatrace_mia.json \
  --feature-set trajectory-target
```

For example:

```bash
python -m dp_traj_bench.commands.privacy_attack --attack mia --method privtrace --demo-preset --data data/demo_trajectories.csv --output out/privtrace_mia.json --feature-set trajectory-target
python -m dp_traj_bench.commands.privacy_attack --attack mia --method mtnet --demo-preset --data data/demo_trajectories.csv --output out/mtnet_mia.json --feature-set trajectory-target
python -m dp_traj_bench.commands.privacy_attack --attack mia --method puts --demo-preset --data data/demo_trajectories.csv --output out/puts_mia.json --feature-set trajectory-target
python -m dp_traj_bench.commands.privacy_attack --attack mia --method sprt --demo-preset --data data/demo_trajectories.csv --output out/sprt_mia.json --feature-set trajectory-target
```

## Run LIA

```bash
python -m dp_traj_bench.commands.privacy_attack \
  --attack lia \
  --method adatrace \
  --demo-preset \
  --data data/demo_trajectories.csv \
  --output out/adatrace_lia.json
```

For example:

```bash
python -m dp_traj_bench.commands.privacy_attack --attack lia --method privtrace --demo-preset --data data/demo_trajectories.csv --output out/privtrace_lia.json
python -m dp_traj_bench.commands.privacy_attack --attack lia --method mtnet --demo-preset --data data/demo_trajectories.csv --output out/mtnet_lia.json
python -m dp_traj_bench.commands.privacy_attack --attack lia --method puts --demo-preset --data data/demo_trajectories.csv --output out/puts_lia.json
python -m dp_traj_bench.commands.privacy_attack --attack lia --method sprt --demo-preset --data data/demo_trajectories.csv --output out/sprt_lia.json
```

## Common options

```text
--method       adatrace | privtrace | mtnet | puts | sprt
--attack       mia | lia
--epsilon      privacy budget
--demo-preset  use small reproducible settings
--output       path of the JSON result file
```

Method-specific settings can be passed as JSON:

```bash
python -m dp_traj_bench.commands.privacy_attack \
  --attack mia \
  --method adatrace \
  --data data/demo_trajectories.csv \
  --output out/adatrace_mia.json \
  --method-config '{"cell_count": 6, "stable_mode": true}'
```

To see all CLI options:

```bash
python -m dp_traj_bench.commands.privacy_attack --help
```
