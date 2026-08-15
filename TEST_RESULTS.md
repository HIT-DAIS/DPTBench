# Open-source demo verification

Environment: conda `traj`. Date: 2026-08-15.

All results below use the included deterministic synthetic dataset
`data/demo_trajectories.csv`. They verify the shared CLI, method adapter,
generator, and attack pipeline. Two attack samples are not statistically
meaningful and must not be used to rank privacy.

| Method | MIA | LIA | Demo-specific scale |
| --- | --- | --- | --- |
| AdaTrace | PASS | PASS | train 8, generate 8, epsilon 1 |
| PrivTrace | PASS | PASS | train 10, request 2, generate 1, epsilon 10 |
| MTNet | PASS | PASS | train 4, generate 2, one epoch, non-DP smoke mode |
| PUTS | PASS | PASS | train 8, generate 2, one artificial road region, epsilon 1 |
| SPRT | PASS | PASS | train 8, generate 8, epsilon 1, coordinate adapter smoke |

AdaTrace MIA/LIA completed in about three seconds each. PrivTrace LIA completed
in about 14 seconds and MIA in about 18 seconds after using ten of the twelve
demo trajectories; four-trajectory subsets can make its vendored Markov
generator exceed the timeout. MTNet LIA completed in about 17 seconds and MIA
in about 28 seconds on CPU. Timing is machine-dependent.
PUTS MIA and LIA completed together in about 19 seconds, including six native
generator invocations. Its included five-road dataset validates integration
only and is not an evaluation dataset.
SPRT uses the renamed `job_1_traffic_dp` source snapshot plus the public
coordinate adapter smoke path; it validates method/attack wiring, not a
Java-backend reproduction.

The MTNet demo preset disables DP-SGD so that the integration test has no
Opacus dependency. This does not claim a privacy guarantee. Research runs must
provide the intended DP-SGD controls through `--method-config`.

The Python regression suite contains eleven tests and passes in conda `traj`.
The added registry test installs a minimal external-style MIA and verifies that
the shared benchmark invokes it through the public `fit`/`score` interface.
