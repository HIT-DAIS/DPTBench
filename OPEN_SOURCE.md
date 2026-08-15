# Minimal open-source release

The public repository should contain the files in `MANIFEST.opensource`. This
keeps the reusable MIA/LIA benchmark and the five integration adapters while
excluding local datasets, generated outputs, checkpoints, logs and duplicate
experiment scripts.

## Release boundary

The core package owns:

- the canonical trajectory contract (`traj_id,timestamp,lon,lat`);
- balanced MIA and LIA orchestration and metrics;
- one unified command (`dp-traj-attack`);
- one deterministic 12-trajectory synthetic demo dataset shared by bundled
  coordinate and token backends;
- thin adapters for PrivTrace, AdaTrace, MTNet, PUTS and SPRT.

This working release copy includes source snapshots of PrivTrace, AdaTrace,
MTNet, PUTS and SPRT under these paths. Real datasets, caches, checkpoints and
generated outputs are not included. MTNet includes three artificial demo graph
assets, while PUTS includes a five-segment artificial road network and its
shortest-path matrix:

```text
dp_traj_bench/third_party/PrivTrace
dp_traj_bench/third_party/Adatrace
dp_traj_bench/third_party/mtnet/MTNet
dp_traj_bench/third_party/Puts
dp_traj_bench/third_party/sprt
```

Before publishing copied third-party sources, record their upstream URL and
revision and confirm their redistribution licenses. This legal/provenance check
is open.

## Pre-release checklist

1. Choose and add a top-level `LICENSE`. This is an owner/legal decision and is
   intentionally not guessed by the code cleanup.
2. Add upstream URLs, commit hashes and license notices for every advertised
   backend.
3. Keep `data/demo_trajectories.csv` synthetic and non-sensitive. Do not replace
   it with sampled real user trajectories.
4. Build and test in a clean environment:

   ```bash
   python -m pip install -e .
   python -m unittest discover -s tests -v
   dp-traj-attack --help
   ```

5. Run the source-only backend smoke tests:

   ```bash
   python tests/smoke_third_party.py --method adatrace
   python tests/smoke_third_party.py --method sprt
   python tests/smoke_third_party.py --method privtrace --timeout 120
   ```

## Files intentionally excluded

- all datasets except `data/demo_trajectories.csv`; `out/`, `results/`, archives and logs;
- `dp_traj_bench/eval/` experiment results;
- old per-method MIA/LIA demo scripts;
- caches and generated PrivTrace/MTNet/PUTS artifacts;
- bulk third-party datasets, caches and generated results.
