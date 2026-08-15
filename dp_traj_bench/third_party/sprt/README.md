# SPRT third-party source snapshot

This directory is the cleaned open-source snapshot of the user-provided
`job_1_traffic_dp` code, renamed to `sprt` for the benchmark method registry.

The snapshot is Java-first and currently contains:

- `src/` and `pom.xml`: the main road-network trajectory synthesis code;
- `others/DPT-Release-2015Aug6/`: source-level DPT release files used by the
  original project;
- `README.upstream.md`: the original project README.

Generated logs, IDE metadata, Maven targets, cached datasets, plots, local
experiment outputs, cluster submission scripts, deprecated backup sources and
one-off preprocessing scripts were intentionally excluded from this public
release copy.
The Python benchmark-facing adapter lives in `dp_traj_bench/generators/sprt`;
it exposes the unified `fit(list[DataFrame])` / `generate_samples(count)`
interface required by MIA and LIA.
