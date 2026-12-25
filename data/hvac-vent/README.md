# data/hvac-vent

Ventilation and multi-room experiments of the hvac deep dive (L2-15, L2-16), standard library only (src/Python/hvac/vent.py), written by src/Python/figures/fig_hvac_vent.py.

- No omc run.  The CO2 generation per person (0.005 L/s), the outdoor value (420 ppm), the leak exponents and coefficients, the door coefficient and the partition are assumptions of the pages.
- The decay-method records are synthetic (seeded Gaussian noise, seeds 1-200); nothing is measured.
- build() stops when the stack pressure differs from the formula of the source by more than 0.2 %, when sensible + latent differs from the enthalpy difference, when RK4 differs from the exact two-room response by more than 1e-6 K, or when the network iteration needs more than 20 steps.
