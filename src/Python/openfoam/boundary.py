"""Face-flux accounting boundary, independent of the two-lump surrogate.

Input face flux is outward from the CFD domain in W/m². This adapter only
integrates supplied data; it does not launch OpenFOAM or read solver fields.
"""
import math


def exchange_flux(outward_flux_w_m2, face_area_m2, sample_step, expected_step):
    fluxes, areas = list(outward_flux_w_m2), list(face_area_m2)
    if (sample_step != expected_step or not fluxes or len(fluxes) != len(areas)
        or any(not math.isfinite(v) for v in fluxes + areas)
        or any(a <= 0 for a in areas)):
        raise ValueError('stale sample or invalid face data')
    q = math.fsum(f * a for f, a in zip(fluxes, areas))
    return -q, q  # power into CFD, power into external model, W
