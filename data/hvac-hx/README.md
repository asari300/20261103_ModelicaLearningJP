# data/hvac-hx

Heat exchanger experiments of the hvac deep dive (L1-3 and L2-2), standard library only (src/Python/hvac/hx.py), written by src/Python/figures/fig_hvac_hx.py.

- omc results (data/hvac-hx-omc/): omc v1.28.0-dev.beta.2+cmake, Buildings 12.1.2, Modelica 4.1.0, run on 2026-12-25 (local, not CI; not run in omc 1.27.2).
- This module never calls omc; l22_omc_vs_python.csv compares the committed omc CSV with the Python values.
- build() stops when the epsilon-NTU duty differs from UA*LMTD, the energy balance fails, Cr = 0 counter and parallel differ, or the N-cell order leaves 0.9-1.1.
