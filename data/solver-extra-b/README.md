# data/solver-extra-b

Results for five pages of the solver deep dive added in S159: L1-11 beyond the ODE, L2-11 Radau IIA / Rosenbrock / IMEX, L2-12 sensitivity, L3-11 parallel / GPU / large systems, L3-12 more tools.

- The CSV and SVG files are made by `python3 scripts/build_figures.py` from the standard-library Python in src/Python/solvers/ (beyond_ode, stiff_rri, sens_solver, parallel_cost).
  They are deterministic (the one random experiment uses a seeded generator) and compared byte for byte by `--check`.  Cost is counted (evaluations, operations), never timed.
- omc_stiff.csv, parallel_measured.json and provenance.json are written by `python3 src/Modelica/solver-experiments/refresh_solver_extra_b.py` (OpenModelica 1.27.2, run on the local machine).
  parallel_measured.json is ONE wall-time record of one machine, not a result: no test compares it with a number.  The tests and the figure module only read these files.
