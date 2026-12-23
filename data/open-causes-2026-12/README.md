# data/open-causes-2026-12

Causes of open items ("cause not isolated") of the deep dives, settled by a recomputation, a local omc run or a source reading (S178).

- omc: OpenModelica 1.27.2, MSL 4.1.0, run on 2026-12-23 on the local machine (not CI). `python3 src/Modelica/open-causes-2026-12/refresh_open_causes_2026_12.py` writes euler_steps.csv; build and result files live in a temporary folder.
- euler_steps.csv (L3-1): RoomControl with `-s=euler` and `-s=rungekutta`, 50 / 500 / 5000 intervals. `main_loop_calls` counts the "call solver from" lines of LOG_SOLVER; `predicted_steps` is the sum over the state events of the calls made until the event, plus the calls (the statistics add the running total again at every event, perform_simulation.c.inc `saveIntegratorStats`); it equals `reported_steps` in all six runs.
- horizon_cut.csv, horizon_tolerance.csv (L1-9): N-step MPC with the forecast repeated every 24 h past midnight (repeat) and with the horizon cut at midnight (cut); the cost of the first 72 steps and the last 24 steps; N = 16 with the inner tolerance 1e-5 and 1e-9.
- stall_study.csv (L1-12): BFGS with the absolute gradient tolerance 1e-6 on s times the sum of squares; the stall point, the Newton step, the change of f in floating point.
- nm_clip.csv (L2-6): Nelder-Mead on the room problem, 16 seeds, first edge of the simplex pointing out (+0.25) and in (-0.25); evaluations outside the unit square and repeated points.
- phase_info.csv (L2-10): information of ln G and ln C in a 3000 W pulse of 1 to 6 hours, the share from the cool down, the correlation, the standard deviation of G.
- velimplicit_dt.csv (L3-4): backward Euler with the fixed step 1e-3 s on Stiff2, the largest error at the output times of --dt 0.1, 0.01, 0.001. Rumoca is not run; the step is the default of rumoca-solver-velimplicit.
- Python code: src/Python/optimization/open_causes_opt.py, src/Python/solvers/open_causes_solvers.py; this module imports no omc.
