#!/usr/bin/env python3
"""S236 (hvac sixth pages audit, symbol h6): the recomputations behind the audit.  Standard library and src/Python/hvac/ only; no omc, no network.

Usage (repository root): python3 data/hvac-bodies-audit-2026-12-h6/build_h6_records.py     writes the CSV files next to this script.
tests/test_hvac_bodies_h6.py imports the functions and recomputes the values (the CSV files are the record the audit report cites).
"""
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import nominal as N  # noqa: E402
import storage as S  # noqa: E402

K = S.c2k
T_HOT, T_COLD = K(60.0), K(20.0)
MDOT = 0.25


def read_omc(tag):
    with (ROOT / 'data/hvac-storage-omc' / f'{tag}.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    n = len([k for k in rows[0] if k.startswith('T') and k[1:2].isdigit()])
    return [float(r['time_s']) for r in rows], [[float(r[f'T{i + 1}_K']) for i in range(n)] for r in rows]


def worst_vs_omc(tag, n, **opt):
    """Largest difference (K) between the recorded omc layer temperatures of a 5400 s discharge and the Python run with the given elements."""
    times, omc = read_omc(tag)
    _, pr = S.simulate(n, [T_HOT] * n, -MDOT, T_COLD, 5400.0, out_dt=times[1] - times[0], **opt)
    return max(abs(row[i] - pr[k][i]) for k, row in enumerate(omc) for i in range(n))


def ablation_rows():
    """L3-5: the omc discharge of 10 layers against Python with one element taken out of the full model (loss, conduction, buoyancy), and the cumulative order of the page."""
    full = {'tau': 1.0}
    cases = (('full (conduction, loss, buoyancy tau 1 s)', full), ('without buoyancy', {}), ('without loss', {'tau': 1.0, 'loss': False}),
             ('without conduction', {'tau': 1.0, 'cond': 0.0}), ('advection only', {'loss': False, 'cond': 0.0}), ('+ conduction', {'loss': False}))
    return [{'python_model': name, 'largest_difference_K': worst_vs_omc('discharge_10', 10, **opt)} for name, opt in cases]


def inversion_rows():
    """L3-5: the largest inversion (a layer warmer than the one above) of the Python discharge of 10 layers with the loss, without buoyancy, and with the lid and bottom loss switched off."""
    c = S.conductances(10)
    no_lid = dict(c, gtb=0.0)
    rows = []
    for name, opt in (('no buoyancy, loss as in the model', {}), ('buoyancy tau 1 s', {'tau': 1.0}), ('no buoyancy, no top and bottom loss', {'geom': no_lid})):
        _, rr = S.simulate(10, [T_HOT] * 10, -MDOT, T_COLD, 5400.0, out_dt=10.0, **opt)
        rows.append({'python_model': name, 'largest_inversion_K': max(S.max_inversion(r) for r in rr)})
    return rows


def slow_flow_rows():
    """L2-11: usable volume of 10 layers (conduction, loss, buoyancy) against the chain for a series of flows; the page quotes 0.25 and 0.025 kg/s."""
    rows = []
    for m in (0.5, 0.25, 0.1, 0.05, 0.025):
        turn = S.RHO * S.VOL / m
        times, rr = S.simulate(10, [T_HOT] * 10, -m, T_COLD, 1.3 * turn, out_dt=max(10.0, turn / 400), tau=1.0)
        vol, _ = S.usable_from_run(times, [r[0] for r in rr], -m, K(50.0))
        rows.append({'mdot_kg_s': m, 'usable': vol, 'minus_chain': vol - S.usable_theta(10, 0.75)})
    return rows


def newton_start_rows():
    """L2-7: undamped Newton on the node between two equal resistances (k = 0.01, 1 kg/s, 10 kPa), for starts given as a fraction of the width dp_t; None = no convergence in 60 steps."""
    rows = []
    for dm in (0.3, 0.1, 0.03, 0.01, 0.001):
        flow = N.bld_flow(1.0, 1e4, dm)
        dpt = N.bld_dp_turbulent(1.0, 1e4, dm)
        for frac in (0.1, 0.5, 0.9, 1.0, 1.1, 5.0):
            rows.append({'deltaM': dm, 'dp_t_Pa': dpt, 'start_over_dp_t': frac, 'start_Pa': frac * dpt, 'iterations': N.newton_iterations(frac * dpt, 0.0, 0.0, flow)})
    return rows


def dp_of_flow_dp_form(m, m_nom=1.0, dp_nom=1e4, delta_m=0.3):
    """The pressure difference at flow m of basicFlowFunction_dp (the form omc uses by default through the inverse annotation), by bisection."""
    k, m_t = N.bld_k(m_nom, dp_nom), N.bld_m_turbulent(m_nom, delta_m)
    lo, hi = 0.0, 1e9
    for _ in range(300):
        mid = 0.5 * (lo + hi)
        if N.bld_flow_dp(mid, k, m_t) < m:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def excess_rows():
    """L2-7: pressure difference needed for a flow of frac m_nominal, divided by the quadratic (m/k)^2, from basicFlowFunction_m_flow and from basicFlowFunction_dp."""
    rows = []
    for frac in (0.01, 0.03, 0.1, 0.2):
        quad = (frac * 1.0 / N.bld_k(1.0, 1e4)) ** 2
        rows.append({'flow_over_m_nominal': frac, 'm_flow_form': N.dp_excess_at_flow(frac), 'dp_form': dp_of_flow_dp_form(frac) / quad})
    return rows


def write(name, rows):
    with (HERE / name).open('w', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == '__main__':
    write('storage_ablation.csv', ablation_rows())
    write('storage_inversion.csv', inversion_rows())
    write('slow_flow.csv', slow_flow_rows())
    write('newton_starts.csv', newton_start_rows())
    write('dp_form_excess.csv', excess_rows())
    print('written', HERE)
