# data/solver-rumoca

Results of the Rumoca solvers for the solver deep dive (L3-4), run on the local machine.

- Rumoca: rumoca 0.10.4 (release binary, SHA-256 1b99d867b62240955feb980af1ef0aa5cf35f8b0901e248b533f57f4879b216b, the same as the CI `rumoca` job); run on 2026-12-16 (local, not CI).
- How: `python3 src/Modelica/solver-experiments/refresh_solver_rumoca.py --rumoca <path>` from the repository root. The script refuses any other binary. It runs `rumoca sim` with `--solver`, `--rtol`/`--atol`, `--dt` and with experiment annotations, on four models of the textbook, the official Rumoca examples and small DAEs.
- Wall times (wall_s) are rounded and vary from run to run; the page uses only their order of magnitude.
- The figure and comparison.csv come from src/Python/figures/fig_solver_rumoca.py, which does not call rumoca; build() stops when the local Decay value disagrees with the CI record.
- Not stored: the rumoca binary, the simulation outputs and the cache (they are rebuilt in a temporary folder).
