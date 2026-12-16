# data/solver-borrow

Results of handing the equations of an FMU to other integrators, for the solver deep dive (L3-9), run on the local machine.

- OpenModelica: OpenModelica 1.27.2 (exports the FMUs); FMPy 0.3.26, 0.3.32 (opens them; each version ran the parts listed in provenance.json); numpy 2.5.4; run on 2026-12-17 (local, not CI).
- How: `<python with FMPy> src/Modelica/solver-experiments/refresh_solver_borrow.py [--parts rhs,events,cvode,cs]` from the repository root, once in a Python that has FMPy 0.3.26 (all parts) and once in one that has FMPy 0.3.32 (`--parts cvode`).
- rhs_borrow.csv: the derivative of the Model Exchange FMU of ThermalPlant (`fmi2GetDerivatives`) is the right-hand side of the integrators in src/Python/solvers/. The last column is the same run with the formula written in Python.
- events_borrow.csv: RoomControl as a Model Exchange FMU, solved by RK4 without and with a check of the event indicators at the end of each step.
- cvode_events.csv: RoomControl solved by FMPy CVode; FMPy 0.3.26 re-initialises CVode after an event only when the FMU reports a change of states, 0.3.30 and later always do. The "re-initialised" row wraps CVodeSolver at run time; the library is not changed.
- cs_reinit.csv: the Co-Simulation FMU of OpenModelica with CVODE, as exported and with one line of its bundled source changed so that CVODE is re-initialised at every fmi2DoStep (rebuilt with cmake from the sources in the FMU).
- The figure and comparison.csv come from src/Python/figures/fig_solver_borrow.py, which calls neither omc nor FMPy; build() stops when the FMU numbers differ from the formula numbers or from the L3-6 numbers.
- Not stored: the FMUs (they are rebuilt in a temporary folder) and wall times.
