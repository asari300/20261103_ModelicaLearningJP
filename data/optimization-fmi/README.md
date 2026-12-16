# data/optimization-fmi

Capability flags and call results of FMUs seen from sweeps, sensitivities and MPC, for the optimization deep dive (L3-2), run on the local machine.

- OpenModelica: OpenModelica 1.27.2 (exports ThermalPlant as FMI 2.0 CS and ME FMUs, with and without `-d=fmuExperimental`); FMPy 0.3.26; numpy 2.5.4; Python 3.14.7; run on 2026-12-17 (local, not CI).
- How: `<python with FMPy> src/Modelica/optimization-experiments/refresh_optimization_fmi.py` from the repository root, in a Python that has FMPy, with omc and cc on the PATH. The C thermal FMU is built by src/C/thermal-fmu/build.py.
- The comparison and the page rows come from src/Python/figures/fig_optimization_fmi.py, which calls neither omc nor FMPy; build() stops when a value disagrees with the closed form or the Python Euler recursion.
- Not stored: the FMUs (rebuilt in a temporary folder) and wall times (printed by the script; the page gives orders of magnitude only).
