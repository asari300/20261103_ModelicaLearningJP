"""Calculations that settle open items of the solver deep dive (S178), stdlib only, no omc, no Rumoca.

velimplicit_dt (L3-4): why the velimplicit solver of Rumoca 0.10.4 gives 0.1323 on Stiff2 with --dt 0.001 only.  The solver is a fixed step
linearly implicit Euler with an internal step of 1e-3 s (VelImplicitConfig::default in rumoca-solver-velimplicit/src/me_integrator.rs), and
--dt only chooses the output times.  For a linear system a linearly implicit Euler step is the backward Euler step, so the model is
computed here and compared with the recorded errors of data/solver-rumoca/dt.csv.
"""
import math

H = 1.0e-3          # the internal step of velimplicit (the default `step` of VelImplicitConfig)
STOP = 5.0


def stiff2_exact(t):
    return math.exp(-t), 1000.0 / 999.0 * (math.exp(-t) - math.exp(-1000.0 * t))


def backward_euler_states(h=H, stop=STOP):
    """Stiff2 (der(a) = -a, der(b) = -1000 (b - a)): (a, b) after every step of backward Euler, index k is the time k h."""
    a, b = 1.0, 0.0
    out = [(a, b)]
    for _ in range(round(stop / h)):
        a = a / (1.0 + h)
        b = (b + 1000.0 * h * a) / (1.0 + 1000.0 * h)
        out.append((a, b))
    return out


def velimplicit_dt_rows(dts=(0.1, 0.01, 0.001), h=H):
    """For each --dt: the output rows, the largest error (a and b) at the output times, and the time of the largest error."""
    states = backward_euler_states(h)
    rows = []
    for dt in dts:
        every = round(dt / h)
        worst, at = 0.0, 0.0
        for k in range(0, len(states), every):
            t = k * h
            ea, eb = stiff2_exact(t)
            err = max(abs(states[k][0] - ea), abs(states[k][1] - eb))
            if err > worst:
                worst, at = err, t
        rows.append({'dt': dt, 'rows': len(range(0, len(states), every)), 'max_error': worst, 'time_of_max_error': at})
    return rows
