# data/hvac-envelope

Envelope experiments of the hvac deep dive (L1-6, L2-12, L2-13), standard library only (src/Python/hvac/envelope.py), written by src/Python/figures/fig_hvac_envelope.py.

- No omc run: the pages compute with Python only; material values are from Buildings 12.1.2 Data/Solids.mo, surface resistances from a worked example (see the pages).
- build() stops when U depends on the layer order, the Wikipedia example is not reproduced, an interface temperature leaves its side of the dew point, the RC order leaves 1.9-2.1, the time-domain run differs from the frequency-domain run by more than 2e-3, or the closed form of the effective emissivity differs from the radiosity solution.
