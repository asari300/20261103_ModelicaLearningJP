# data/solver-fmu-types

Results of Model Exchange FMUs solved by FMPy, for the solver deep dive (L3-6), run on the local machine.

- OpenModelica: OpenModelica 1.27.2 (exports the FMUs); FMPy 0.3.26 (solves them); numpy 2.5.4; run on 2026-12-16 (local, not CI).
- How: `<python with FMPy> src/Modelica/solver-experiments/refresh_solver_fmu_types.py` from the repository root, in a Python that has FMPy. It exports ThermalPlant and RoomControl as Model Exchange FMUs (and a Ball FMU from src/Modelica/solver-experiments/RumocaExperiments.mo), solves them with FMPy CVode and Euler, and records what omc 1.27.2 refuses to export (FMI 3.0).
- The Co-Simulation numbers used for comparison are those of data/solver-om/ (S131); this folder does not change them.
- The figure and comparison.csv come from src/Python/figures/fig_solver_fmu_types.py, which calls neither omc nor FMPy; build() stops when the ME Euler numbers differ from the CS Euler numbers.
- Not stored: the FMUs (they are rebuilt in a temporary folder) and wall times.
