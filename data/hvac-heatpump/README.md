# data/hvac-heatpump

Heat pump performance for the HVAC deep dive (L2-9 outdoor temperature and part load, L2-10 seasonal performance and defrost).

- Python (standard library only): src/Python/hvac/heatpump.py, written by src/Python/figures/fig_hvac_heatpump.py.  No property formula of the refrigerant.
- Refrigerant states: data/hvac-refcycle-omc/ (Modelica.Media.R134a.R134a_ph of MSL 4.1.0, omc v1.28.0-dev.beta.2+cmake, run on 2026-12-25, local, not CI), read only here.
- The climates are SYNTHETIC (sine waves, no random numbers, no weather file).  The compressor, the heat exchanger temperature differences, the part-load behaviour and the defrost losses are assumptions, not data of a real machine.
