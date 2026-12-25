#!/usr/bin/env python3
"""S229 (hvac fourth pages audit, symbol h4): the recomputations behind the audit.  Standard library and src/Python/hvac/ only; no omc, no network.

Usage (repository root): python3 data/hvac-bodies-audit-2026-12-h4/build_h4_records.py     writes the CSV files next to this script.
tests/test_hvac_bodies_h4.py imports the functions and recomputes the values (the CSV files are the record the audit report cites).
"""
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import heatpump as H  # noqa: E402
import network as N  # noqa: E402

c2k = H.c2k


def aux_breakeven_rows():
    """L2-9: the auxiliary power at which the inverter has the COP of full speed, (a) with the same auxiliary power added at full speed (H.aux_breakeven, what the page
    quotes), (b) against the full load without auxiliary power (the 5.12 of the page's first line)."""
    vsw = H.sized_vsw()
    t7, w35 = c2k(7.0), c2k(35.0)
    base = H.inverter(1.0, t7, w35, vsw)['cop']
    out = []
    for r in (0.5, 0.3, 0.1):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            m = 0.5 * (lo + hi)
            if H.inverter(r, t7, w35, vsw, 0.7, m)['cop'] > base:
                lo = m
            else:
                hi = m
        out.append({'speed_ratio': r, 'plr': H.inverter(r, t7, w35, vsw)['plr'], 'aux_same_at_full': H.aux_breakeven(r), 'aux_vs_full_without_aux': 0.5 * (lo + hi),
                    'cop_full_without_aux': base, 'cop_full_aux5': H.inverter(1.0, t7, w35, vsw, 0.7, 0.05)['cop']})
    return out


def best_aux5():
    """L2-9: the load factor and COP at which the inverter with 5 % auxiliary power is best, on a 0.01 grid of the speed ratio."""
    vsw = H.sized_vsw()
    best = max(((H.inverter(i / 100, c2k(7.0), c2k(35.0), vsw, 0.7, 0.05)['cop'], H.inverter(i / 100, c2k(7.0), c2k(35.0), vsw, 0.7, 0.05)['plr']) for i in range(10, 101)))
    return {'cop': best[0], 'plr': best[1]}


def _tw(T):
    return c2k(min(60.0, max(30.0, 45.0 - (T - H.T0))))


def ordering_rows():
    """L2-10: season COP (weights w(T) of the heating hours), COP at the mean heating-hour temperature and mean COP, for three weightings of the hours:
    'load' (0.3 (15 - T), the page), 'uniform', 'warm' (more weight on warm hours)."""
    rows = []
    weights = {'load': lambda T: 0.3 * (c2k(15.0) - T), 'uniform': lambda T: 1.0, 'warm': lambda T: T - c2k(-15.0)}
    for name in ('cold-dry', 'mild-humid'):
        temps = [T for T, _ in H.climate(name) if T < c2k(15.0)]
        cops = [H.heating_point(T, _tw(T))['cop_h'] for T in temps]
        mean_t = sum(temps) / len(temps)
        c_mean_t = H.heating_point(mean_t, _tw(mean_t))['cop_h']
        for wname, wf in weights.items():
            ws = [wf(T) for T in temps]
            scop = sum(ws) / sum(w / c for w, c in zip(ws, cops))
            rows.append({'climate': name, 'weights': wname, 'season_cop': scop, 'cop_at_mean_temperature': c_mean_t, 'mean_cop': sum(cops) / len(cops)})
    return rows


def frost_rows():
    """L2-10: the smallest relative humidity at which frost forms, at outdoor temperatures from -15 to 4.5 degC, by the page's own formula and by the EnergyPlus form."""
    rows = []
    for i in range(0, 40):
        T = -15.0 + 0.5 * i
        res = []
        for ep in (False, True):
            f = (lambda r: H.defrost_ep(c2k(T), r)[0] > 0) if ep else (lambda r: H.frost(c2k(T), r))
            lo, hi = 0.0, 1.0
            for _ in range(50):
                m = 0.5 * (lo + hi)
                if f(m):
                    hi = m
                else:
                    lo = m
            res.append(hi)
        rows.append({'outdoor_degC': T, 'critical_rh_own': res[0], 'critical_rh_energyplus': res[1]})
    return rows


def rh40_never_frosts():
    """L2-10: True when neither formula gives frost at RH 40 % at any outdoor temperature from -15 to 5 degC (0.05 K steps)."""
    return not any(H.frost(c2k(-15.0 + 0.05 * i), 0.40) or H.defrost_ep(c2k(-15.0 + 0.05 * i), 0.40)[0] > 0 for i in range(401))


def main_length_rows():
    """L2-4: the increase of branches 2 and 3 when branch 1 is throttled to 0.25, for the pump curve and for a pressure source behind a common main pipe of different lengths and pressures."""
    rows = []

    def change(source, **kw):
        base = N.solve_source('pump', 1.0) if source == 'pump' else N.main_pipe_source(1.0, **kw)
        thr = N.solve_source('pump', 0.25) if source == 'pump' else N.main_pipe_source(0.25, **kw)
        return [100.0 * (thr[0][i] / base[0][i] - 1.0) for i in (1, 2)]

    c = change('pump')
    rows.append({'source': 'pump curve', 'dp_set_kPa': '', 'main_length_m': '', 'branch2_pct': c[0], 'branch3_pct': c[1]})
    for dp_set, length in ((140e3, 10.0), (80e3, 10.0), (400e3, 10.0), (140e3, 5.0), (140e3, 40.0)):
        c = change('main', dp_set=dp_set, main_length=length)
        rows.append({'source': 'main pipe', 'dp_set_kPa': dp_set / 1000.0, 'main_length_m': length, 'branch2_pct': c[0], 'branch3_pct': c[1]})
    return rows


def series_rows():
    """L2-5: the series of an equal percentage valve (R = 50, 6 kg/s at 20 kPa) and a 50 mm pipe at 100 kPa: the largest difference of the flow fraction from
    q = 1/sqrt(beta/f^2 + 1 - beta), (a) with the Colebrook pipe, (b) with the pipe loss fixed to R_full m^2 (the assumption of the formula)."""
    rc50 = lambda x: N.rc_equal(x, 50.0)  # noqa: E731

    def flow(x, length, const_r=None):
        return N.bisect(lambda m: N.valve_dp(m, x, 6.0, 20000.0, rc50) + ((const_r * m * m) if const_r else N.pipe_dp(m, length)) - 100000.0, 1e-6, 50.0)

    rows = []
    for length in (10.0, 40.0):
        m1 = flow(1.0, length)
        r_full = N.pipe_dp(m1, length) / m1 ** 2
        beta = N.valve_dp(m1, 1.0, 6.0, 20000.0, rc50) / 100000.0
        da = db = 0.0
        for x in (0.1, 0.2, 0.3, 0.5, 0.7, 0.8, 0.9):
            f = N.installed_fraction(rc50(x), beta)
            da = max(da, abs(flow(x, length) / m1 - f))
            db = max(db, abs(flow(x, length, r_full) / flow(1.0, length, r_full) - f))
        rows.append({'pipe_length_m': length, 'beta': beta, 'max_diff_colebrook_pipe': da, 'max_diff_constant_r_pipe': db})
    return rows


def npsh_rows():
    """L3-3: NPSHA of the page's examples without and with the velocity head of the 50 mm pipe at 14.0104 L/s (the flow of the loop)."""
    v = 0.0140104 / (math.pi * 0.05 ** 2 / 4.0)
    p_v80, rho80 = 47414.7199, 971.89171
    rows = []
    for label, p_in in (('inlet 100 kPa, 80 degC', 100000.0), ('inlet 8.75 kPa, 80 degC', 8749.55932)):
        rows.append({'case': label, 'velocity_m_s': v, 'npsha_without_velocity_m': N.npsh_available(p_in, p_v80, rho80), 'npsha_with_velocity_m': N.npsh_available(p_in, p_v80, rho80, v)})
    return rows


def hardy_rows():
    """L2-4: the ratios of successive corrections (last five sweeps before convergence) of the sequential and simultaneous Hardy Cross iterations."""
    q0 = N.initial_flows((0.0, 0.0))
    rows = []
    for name, loops in N.BASES.items():
        for mode in ('sequential', 'simultaneous'):
            rec = []
            N.hardy_cross(q0, loops, mode, record=rec)
            tail = [rec[i + 1] / rec[i] for i in range(len(rec) - 7, len(rec) - 2)]
            rows.append({'loops': name, 'mode': mode, 'ratios': ' '.join(f'{x:.4f}' for x in tail), 'jacobian_factor': N.gauss_seidel_factor(N.reference_solution(), loops)})
    return rows


def write(name, rows):
    with (HERE / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()})


def main():
    write('aux_breakeven.csv', aux_breakeven_rows())
    write('ordering_weights.csv', ordering_rows())
    write('frost_critical_rh.csv', frost_rows())
    write('main_length.csv', main_length_rows())
    write('series_cause.csv', series_rows())
    write('npsh_velocity.csv', npsh_rows())
    write('hardy_ratios.csv', hardy_rows())
    print('written', HERE)


if __name__ == '__main__':
    main()
