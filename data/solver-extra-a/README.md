# data/solver-extra-a

Results for five pages of the solver deep dive added in S156: L1-9 initialization, L1-10 clocks, L2-9 dense output, L2-10 sparse and Krylov, L3-10 fixed steps.

- The CSV and SVG files are made by `python3 scripts/build_figures.py` from the standard-library Python in src/Python/solvers/ (dense_out, init_cons, sparse_krylov, fixed_rt, clocked).
  They are deterministic and compared byte for byte by `--check`.  Cost is counted (evaluations, operations), never timed.
- omc_init.csv, omc_init_nls.csv and provenance.json are written by `python3 src/Modelica/solver-experiments/refresh_solver_extra_a.py` (OpenModelica 1.27.2, run on the local machine).
  The tests and the figure module only read them; they never call omc.
