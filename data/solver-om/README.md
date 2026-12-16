# data/solver-om

Results of OpenModelica solver options and of Co-Simulation FMUs for the solver deep dive (L3-1, L3-5), run on the local machine.

- OpenModelica: OpenModelica 1.27.2; Modelica Standard Library 4.1.0; FMPy 0.3.26; run on 2026-12-16 (local, not CI).
- How: `python3 src/Modelica/solver-experiments/refresh_solver_om.py` from the repository root. It builds the models once with omc, runs the executables with different `-s` and tolerance flags, builds the ThermalPlant FMUs, and runs them with FMPy.
- Wall times are not stored (they change from run to run). Steps, evaluation counts and errors are.
- The figures and comparison.csv come from src/Python/figures/fig_solver_om.py, which does not call omc; build() stops when a value disagrees with the CI or S112 record.
- Not stored: the executables, the FMUs and their unpacked sources (they are rebuilt in a temporary folder).
