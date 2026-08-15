# Architecture and extension boundaries

The public repository has three deliberately separate layers:

```text
commands/privacy_attack.py       unified CLI and demo presets
privacy/                         method-independent MIA/LIA games and features
generators/<method>/             adapters to method-native inputs and outputs
third_party/<method>/            minimally changed upstream source snapshots
```

Framework trajectories use `traj_id,timestamp,lon,lat`. A backend may retain
extra columns such as MTNet's `tok` or PUTS' matched-road fields, but its adapter
must return the canonical columns to the attack layer.

## Adding a trajectory generator

Do not modify MIA/LIA code. Add `generators/<name>/` with a model exposing:

```python
class NewGenModel:
    def fit(self, trajectories: list[pandas.DataFrame]) -> None: ...
    def generate_samples(self, count: int): ...
```

Then add its input conversion and factory branch in `privacy/methods.py`, its
CLI preset in `commands/privacy_attack.py`, package metadata, one loader test,
and MIA/LIA smoke commands. Keep copied upstream code in `third_party/<name>`
unchanged where possible; compatibility changes belong in the adapter.

SPRT is integrated as a generator method name after renaming the supplied
`job_1_traffic_dp` snapshot to `third_party/sprt`. The vendored snapshot is
Java-first, so the public Python adapter currently exposes the standard
coordinate-trajectory `GenModel` boundary for MIA/LIA smoke reproduction while
leaving backend-specific Java execution as a future adapter improvement.

## Adding a membership attack

An MIA implementation only needs `fit(features, labels)` and
`score(features)`. Register its factory with `register_mia_attack`. The common
benchmark continues to own balanced IN/OUT construction, feature extraction,
thresholding and metrics. See the README for a minimal example.

This is the feedback-facing extensibility contract: DOMIAS, TAMIS or another
attacker can consume the same fixed-size trajectory features without changing
the generator adapters or evaluation game. Only `shadow-rf` is bundled today.

## Third-party policy

Vendored files are snapshots, not framework code. Before a GitHub release,
record each upstream URL, revision and redistribution license. Do not upload
real trajectory datasets, model checkpoints, caches or generated releases.
