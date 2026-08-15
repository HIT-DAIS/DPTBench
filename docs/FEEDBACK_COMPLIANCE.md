# Feedback and reproduction scope audit

This audit distinguishes supported code behavior from paper-scale experiments.

## Implemented in the small public release

- One CLI selects five generators (AdaTrace, PrivTrace, MTNet, PUTS and SPRT)
  and two attacks (MIA and LIA).
- MIA uses balanced IN/OUT shadow releases and reports TPR, FPR, advantage,
  AUC and balanced accuracy.
- LIA predicts a withheld destination grid cell, supports prefix linkage, and
  reports member/non-member success and advantage.
- MIA attack models are replaceable through a public `fit`/`score` registry.
  This directly addresses the rebuttal statement that other MIAs such as
  DOMIAS or TAMIS can be integrated under the same evaluation procedure.
- All bundled methods use one artificial 12-trajectory CSV for wiring tests.
  PUTS and MTNet additionally use small artificial topology assets.

## Deliberately not claimed by this release

- DOMIAS and TAMIS are not implemented.
- SPRT is exposed as a method integration around the renamed
  `job_1_traffic_dp` source snapshot; the release does not yet claim a
  backend-specific Java reproduction of that code path.
- The demo does not reproduce paper tables, privacy rankings or statistical
  conclusions.
- It does not run the paper's three real datasets, epsilon sweep, random and
  95th-percentile-length target groups, or 1% target sampling protocol.
- It does not aggregate independent runs into standard deviations or 95%
  confidence intervals.
- It reports synthetic-release attack advantage, but does not yet calculate
  the full original-release baseline and Privacy Gain for both attacks.
- The paper's six utility workloads are retained only in the unorganized research
  tree and are outside this minimal privacy-integration release.

These omissions are intentional under the chosen open-source scope: provide a
small reproducible integration dataset and extensible method/attack interfaces,
not a compact substitute for the full experimental artifact.

## Relation to the previous working tree

The public release preserves the reusable functionality required to run small
MIA/LIA experiments for all four currently integrated generators. Historical
one-off scripts, large datasets, cached releases, plots and utility sweep code
are excluded. Therefore "reproduces previous functionality" means reproducing
the unified generator-to-MIA/LIA path, not every historical experiment command.

Run `scripts/run_demo_matrix.py` to verify every bundled method/attack pair and
`scripts/check_release.py` before publishing.
