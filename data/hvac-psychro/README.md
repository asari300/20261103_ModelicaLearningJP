# data/hvac-psychro

Moist-air states, air processes, saturation-pressure formulas and the comparison with Modelica.Media.Air.MoistAir, for the HVAC deep dive (L1-1, L1-2, L2-1, L3-1).

- Python (standard library only): src/Python/hvac/psychro.py, written by src/Python/figures/fig_hvac_psychro.py.
- omc side: data/hvac-psychro-omc/ (v1.28.0-dev.beta.2+cmake, MSL 4.1.0, run on 2026-12-25, local, not CI), read only here; build() raises when it disagrees with Python beyond the tolerances in fig_hvac_psychro.py.
