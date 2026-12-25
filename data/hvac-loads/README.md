# data/hvac-loads

Heat load calculation and equipment capacity for the HVAC deep dive (L1-9 and L2-17).

- Python (standard library only): src/Python/hvac/loads.py, written by src/Python/figures/fig_hvac_loads.py.
- The heat pump of L2-17 is the one of heatpump.py (R134a tables of data/hvac-refcycle-omc/, MSL 4.1.0, omc v1.28.0-dev.beta.2+cmake, local run, not CI).
- Every outdoor condition, internal gain, schedule, heat capacity and equipment capacity is an ASSUMPTION or a SYNTHETIC series (no weather file, no measured data, no value of a standard).
