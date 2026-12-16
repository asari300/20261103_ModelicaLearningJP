# data/solver-summary

The numbers of the same problems (RC, a stiff system, a model with events) solved by different methods, for the solver deep dive (L2-8). No new run.

- summary.csv: one row per method and condition. `source` names the CSV under data/ that the number is read from.
- The CSVs are written by earlier sessions (data/solvers/ by Python of this textbook; data/solver-om/ by omc 1.27.2; data/solver-rumoca/ by Rumoca 0.10.4; data/solver-fmu-types/ and data/solver-borrow/ by FMPy).
- Conditions differ between rows (tolerance, step, output grid, tool version). The page prints them next to each number and does not rank the methods.
- Made by src/Python/figures/fig_solver_summary.py, which reads the CSVs and never runs a solver.
