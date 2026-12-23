# data/open-causes-2026-12b

Causes of the "reason not investigated" sentences of the deep dives that S172 listed as kind (u), settled by experiments with at least two hypotheses and a one-variable control (S194, 2026-12-23).

- omc: **OpenModelica 1.28.0-dev.beta.2** (the taught and CI-pinned version is 1.27.2; the Chain rows, the isMayer objective values and a few observations on the pages were compared with 1.27.2 records, everything else is 1.28.0-dev only) (the installed version on 2026-12-23; the pages and earlier data used 1.27.2, which was not installed any more and was not re-run), MSL 4.1.0, local machine, not CI. Control: the Chain rows of the earlier page (dassl 147 steps / 178 f / 20 jac; gbode esdirk4 64 / 527 / 5; radauIIA3 74 / 339 / 5) were reproduced exactly on 1.28.0-dev.beta.2. One omc run at a time; build files live in a temporary folder.
- Commands: `python3 src/Modelica/open-causes-2026-12b/refresh_open_causes_2026_12b.py [gbode init override optimize ls accept threads fmu]` (omc), `python3 src/Python/optimization/open_causes2_opt.py [name ...]` and `python3 src/Python/solvers/open_causes2_solvers.py [name ...]` (Python only, standard library; the tests recompute the fast cases).
- Wall times (parallel_*.csv, cpu_speed.csv, jacobian_threads.csv best_wall_s_of_5) are a record of one machine (WSL, 16 logical CPUs). The tests never compare them with constants.

## omc (L1-8, L1-9, L1-12, L2-10, L2-11, L3-1, L3-2, L3-4, L3-11)

- gbode_other_models.csv: five models x tolerances 1e-6 / 1e-8, dassl / cvode / gbode (esdirk4, radauIIA3, radauIIA2, dopri45); steps, f calls, jacobian calls, maximum difference from a dassl run at 1e-12.
- init_other_models.csv: Cubic, Plateau, TwoRooms x five `-nls` modes x eight start values (120 runs).
- override_map.csv: 17 binding patterns of parameters and `-override=name=11`; which parameter changed and which followers moved.
- objective_forms.csv: `objective=` forms of Optimica on the batch reactor and the room; Ipopt objective value and the build errors of the `x2(finalTime)` forms.
- ls_scope.csv: `-ls` modes on a 200-state ODE (no algebraic system) and on a loop of 40 linear equations.
- acceptable_iter.csv: Ipopt stops by `acceptable_iter` when the stopping tolerance cannot be reached.
- jacobian_threads.csv: `-jacobianThreads` is not accepted by the executable of this omc; the default run on 1500 states.
- fmu_directional.csv: 4 models x 2 flags of CS FMUs: the declaration `providesDirectionalDerivative` and the text "Function not implemented" in the shared library (the FMUs are not called).

## Python

- interval_decomposition.csv (optimization L1-13): 300 seeds x lags 0 / 300 / 600 s; bias, spread, the formula's standard deviation and the coverage of the plant value, of the centre of the estimates, and of the empirical spread.
- pareto_power.csv, pareto_chords.csv (L1-7): the penalty or the cost raised to a power; number of supported points of 15; slopes of the chords between neighbouring designs.
- bayes_coverage_runs.csv (L2-5): 90 % intervals of a Metropolis chain over repeated runs: truth at the plant or drawn from the prior, tau 1 / 3 / 10, 4000 or 20000 steps.
- ridge_scale.csv (L2-5): the best proposal scale of a ridge posterior and the Gaussian control, 10 seeds.
- switch_noise.csv (L1-4): objective and gradient error of a heater switched between samples, on a sample, and smooth.
- nominal_design.csv (L2-10): the best design of three families against the nominal C and G scaled by 0.25 to 4.
- estimator_ratio.csv (solvers L2-2): |y5 - y4| divided by the true error of y5 on seven problems and four steps.
- reference_order.csv (L1-4): observed order against the exact solution, against a finer run of the same method, of RK4, and with three grids.
- newton_cut.csv (L3-10): Newton cut at 1 or 2 iterations on five problems; stability and the largest error.
- direct_vs_cg.csv (L2-10): multiply-adds of a banded Cholesky (natural ordering) against unpreconditioned conjugate gradients (nnz + 5n multiply-adds per iteration) on the Poisson matrix in 1, 2 and 3 dimensions. S195 corrected the CG count: S194 counted it in flops (2 per multiply-add) against the Cholesky in multiply-adds, so every ratio was 2 times too large for the Cholesky.
- bdf_index.csv (L2-8): observed order of constant-step BDF 1 to 4 on a linear DAE of index 1, 2 and 3 started from exact values, from the largest error over ALL steps (S195: for the index 3 variable y3 this includes the start-up steps; after the start-up BDF2 gives order 2, see data/open-causes-2026-12b-audit/bdf_startup.csv).
- parallel_record.csv, parallel_pinned.csv, cpu_speed.csv (L3-11, optimization L1-11): 16 tasks of about 0.25 s on 1, 2 and 4 workers (fork, forkserver, spawn), the time inside a task, and two pinned CPU layouts.
