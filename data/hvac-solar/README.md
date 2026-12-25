# data/hvac-solar

Sun, weather and window experiments of the hvac deep dive (L1-7, L1-8, L2-14), standard library only (src/Python/hvac/solar.py), written by src/Python/figures/fig_hvac_solar.py.

- All weather values are SYNTHETIC (seeded, an assumed clear-sky shape and an assumed temperature curve). Nothing here is a measurement or comes from a third-party weather file.
- l18_sample_epw_layout.csv: the first 3 days of the synthetic year in the field order of the public EnergyPlus weather file data dictionary (8 header lines, 35 fields).
- The public Naval Observatory values are in data/hvac-solar-ref/usno_celnav.csv (fetched once, 2026-12-25); build() only reads them.
- build() stops when the Almanac formulas differ from those values by more than 0.01 deg (0.02 deg in azimuth), when the latitude crossings of the south wall change, when the EPW round trip or the 35-field layout fails, or when tau + rho + alpha is not 1.
