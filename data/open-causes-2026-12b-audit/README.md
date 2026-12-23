# data/open-causes-2026-12b-audit

An independent audit of the 22 sentences S194 settled by experiment (S195, 2026-12-23). Each file answers a question that S194's experiment did not separate, or repeats it with other seeds.
The findings and their weight are in `doc/audit/2026-12-23-open-causes-round2.md`; the tests are `tests/test_open_causes_2026_12b_audit.py`.

- omc: **OpenModelica 1.28.0-dev.beta.2** (the taught and CI-pinned version is 1.27.2; it was not installed and was not re-run). Local machine, not CI. One omc run at a time.
- Commands: `python3 src/Modelica/open-causes-2026-12b/audit_omc_s195.py` (omc), `python3 src/Python/solvers/audit2_solvers.py [accepted bdf newton parallel]` and `python3 src/Python/optimization/audit2_opt.py [interval nominal switch bayes]` (Python only, standard library; the tests recompute the fast cases).
- `parallel_load.csv` is a record of one machine and no test compares it with a constant.

## omc

- ls_other_solvers.csv: `-ls` flags and the ODE solver's own flag `-idaLS` on the 200-state ODE (no algebraic system) and on the loop of 40 linear equations, with `ida` and `cvode`; steps, f calls, jacobian calls, maximum difference from the same solver without the flag. The control `-idaLS=spgmr` changes the ODE (253 -> 1511 steps); the `-ls` flags do not (difference exactly 0).
- gbm_default.csv: `-s=gbode` without `-gbm` uses esdirk4 (same steps and f calls as `-gbm=esdirk4`); `-jacobianThreads` is not listed in `-help` of this executable.

## Python

- estimator_accepted.csv (solvers L2-2): DOPRI5 with an error controller (SciPy RK45 constants) on S194's 7 problems at rtol 1e-3, 1e-6, 1e-9: on the ACCEPTED steps, how many have the estimate |y5 - y4| below the true local error of y5, and the largest accepted step.
- bdf_startup.csv (solvers L2-8): the same linear index 2 and 3 DAEs as S194's bdf_index.csv, coded as explicit difference operators, with the order from the largest error over all steps (S194's measure) and over the steps after the start-up (m >= 3k + 1).
- newton_stale.csv (solvers L3-10): S194's chain with the Newton loop cut after 1 or 2 iterations, the Jacobian taken at every step (S194's setting), every 5 steps, or from y0 only; stability and the peak |u|.
- parallel_load.csv (solvers L3-11, optimization L1-11): the time of one task on 1 and on 4 workers (fork, 16 tasks, median of 3) with the one-minute load average before and after, as found and with 8 busy-loop processes.
- nominal_edge.csv (optimization L2-10): the best square-wave period against the largest period of the family (the horizon), the det F of the next shorter period, and the best pulse with its neighbours.
- interval_reseed.csv (optimization L1-13): S194's decomposition with other seeds (412000), and the bias in units of the formula's standard deviation.
- switch_other.csv (optimization L1-4): the relative gradient error of S194's switched heater for other switch times and C0.
- bayes_reseed.csv (optimization L2-5): hits of the 90 % Metropolis intervals with other seeds (61000): the truth at the plant or drawn from the prior, tau 1, 3, 10, 4000 and 40000 steps. With tau 3 and 10 the truth drawn from the prior is far outside the data's range and the maximum a posteriori search fails (division by zero), so only tau = 1 has a prior-draw row.
