# data/optimization-om

Results of OpenModelica `-override` sweeps, forward sensitivities and `optimize` for the optimization deep dive (L3-1, L3-3, L3-4), run on the local machine.

- OpenModelica: OpenModelica 1.27.2; Modelica Standard Library 4.1.0; Ipopt 3.14.19 MUMPS 5.8.1 (bundled with omc); run on 2026-12-16 (local, not CI).
- How: `python3 src/Modelica/optimization-experiments/refresh_optimization_om.py` from the repository root. It builds the models once with omc (in a temporary folder), runs the executables with `-override`, `-idaSensitivity` and `-s=optimization`, and writes the CSVs.
- Wall times are not stored (they change from run to run). Values, iteration counts and warnings are.
- The Python references (a projected gradient solve of the same implicit Euler problems) are computed in the same script and stored as opt_reference.csv, opt_batch_u.csv and opt_room_q.csv.
- The figures and comparison.csv come from src/Python/figures/fig_optimization_om.py, which does not call omc; build() stops when a value disagrees with the Python result.
- Not stored: the executables and the result files of the runs (they are rebuilt in a temporary folder).
