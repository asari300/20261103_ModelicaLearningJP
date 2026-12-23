"""Audit of S194's optimization experiments (S195), stdlib only.  Each study asks what S194's experiment did not separate, or repeats it with other seeds.

python3 src/Python/optimization/audit2_opt.py [interval nominal switch ...]  writes data/open-causes-2026-12b-audit/*.csv
`bayes_reseed` (about 5 minutes) is not in the default list: python3 src/Python/optimization/audit2_opt.py bayes
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import open_causes2_opt as oo  # noqa: E402
import identify as idf  # noqa: E402
import oed  # noqa: E402
import search as sr  # noqa: E402
import validate as va  # noqa: E402

ident = idf.ident
OUT = HERE.parents[2] / 'data/open-causes-2026-12b-audit'
RESEED = 412000          # S194 used the page's seed 157000


# --- L1-13: S194's decomposition with other seeds, and the bias in the two kinds of standard deviation -----------------------------------

def interval_reseed(lags=(0.0, 300.0, 600.0), n=300, seed0=RESEED):
    """oo.interval_decomposition with other noise seeds, plus bias in units of the FORMULA's standard deviation (the unit of the 1 % interval width of the page)."""
    rows = []
    for lag in lags:
        d = oo.interval_decomposition(lag, n=n, seed0=seed0)
        for p in ('g', 'c'):
            rows.append({'lag_s': int(lag), 'parameter': p.upper(), 'seed0': seed0, 'bias_in_spreads': d[f'bias_in_spreads_{p}'], 'bias_in_formula_sd': d[f'bias_{p}'] / d[f'formula_sd_{p}'],
                         'formula_sd_over_spread': d[f'sd_ratio_{p}'], 'cover_plant_formula': d[f'cover_plant_formula_{p}'], 'cover_centre_formula': d[f'cover_centre_formula_{p}'],
                         'cover_plant_spread': d[f'cover_plant_spread_{p}']})
    return rows


# --- L2-10: where the best square wave sits ---------------------------------------------------------------------------------------------

def nominal_edge_rows(scales=oo.NOMINAL_SCALES):
    """For a wrong nominal C (or G): the best square-wave period, its det F relative to the best at the next shorter period, and whether the best period is the largest of the family
    (the whole horizon of 36 x 600 s); the best pulse length and its det F relative to the best at the neighbouring half hours."""
    rows = []
    horizon = oed.STEPS * oed.DT
    for which in ('C', 'G'):
        for s in scales:
            kw = {'c': ident.C * s} if which == 'C' else {'g': ident.G * s}
            det = {p: oed.criteria(oed.square(float(p)), **kw)['det_f'] for p in oed.PERIODS}
            best = max(det, key=det.get)
            nxt = [p for p in oed.PERIODS if p < best]
            pl = {h / 2: oed.criteria(oed.pulse(oed.QMAX, h / 2), **kw)['det_f'] for h in range(1, 13)}
            pbest = max(pl, key=pl.get)
            rows.append({'nominal': which, 'scale': s, 'best_period_s': best, 'horizon_s': horizon, 'best_is_largest_period': str(best == max(oed.PERIODS)),
                         'shorter_neighbour_over_best': det[nxt[-1]] / det[best] if nxt else None, 'best_pulse_h': pbest,
                         'pulse_shorter_over_best': pl.get(pbest - 0.5, 0.0) / pl[pbest], 'pulse_longer_over_best': pl.get(pbest + 0.5, 0.0) / pl[pbest]})
    return rows


# --- L1-4: S194's one switch time (5130 s) and one C (0.8e6) ----------------------------------------------------------------------------

SWITCH_TIMES = (1830.0, 3030.0, 4230.0, 5130.0, 5370.0, 5400.0)      # 5400 s is a sample time; the others lie between samples
SWITCH_C0 = (0.6e6, 0.8e6, 1.3e6, 1.5e6)


def switch_other_rows(tol=1e-5, h=1e-8):
    """Relative error of the central difference (relative step h) of d SSE / d C of the numerical objective of S194's switched heater, for other switch times and C0 (those away
    from the plant's C = 1e6, where the true gradient is not small), against the central difference of the exact SSE."""
    ts, y = sr.data()
    rows = []
    for tsw in SWITCH_TIMES:
        exact = lambda c, tsw=tsw: sum((v - u) ** 2 for v, u in zip(y, oo._exact_switched(ts, c, ident.G, tsw)))
        num = lambda c, tsw=tsw: sum((v - u) ** 2 for v, u in zip(y, oo._response_switched(ts, c, ident.G, tol, tsw)))
        for c0 in SWITCH_C0:
            ref = (exact(c0 * (1 + 1e-5)) - exact(c0 * (1 - 1e-5))) / 2e-5
            g = (num(c0 * (1 + h)) - num(c0 * (1 - h))) / (2 * h)
            rows.append({'switch_s': tsw, 'on_a_sample_time': str(tsw % 600.0 == 0), 'c0': c0, 'tol': tol, 'h': h, 'grad_rel_error': abs(g - ref) / abs(ref)})
    return rows


# --- CSV writers ------------------------------------------------------------------------------------------------------------------------

def _write(name, columns, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        for r in rows:
            w.writerow(['' if r.get(c) is None else (r[c] if isinstance(r[c], (str, int)) else f'{r[c]:.6g}') for c in columns])


def write_interval():
    _write('interval_reseed.csv', ('lag_s', 'parameter', 'seed0', 'bias_in_spreads', 'bias_in_formula_sd', 'formula_sd_over_spread', 'cover_plant_formula', 'cover_centre_formula', 'cover_plant_spread'), interval_reseed())


def write_nominal():
    _write('nominal_edge.csv', ('nominal', 'scale', 'best_period_s', 'horizon_s', 'best_is_largest_period', 'shorter_neighbour_over_best', 'best_pulse_h', 'pulse_shorter_over_best', 'pulse_longer_over_best'), nominal_edge_rows())


def write_switch():
    _write('switch_other.csv', ('switch_s', 'on_a_sample_time', 'c0', 'tol', 'h', 'grad_rel_error'), switch_other_rows())


def write_bayes():
    """Hits of the 90 % Metropolis intervals with seeds of S194's bayes_coverage but another start (seed0 61000): the truth at the plant or drawn from the prior."""
    rows = []
    for truth, tau, steps, n in (('prior', 1.0, 4000, 600), ('plant', 1.0, 4000, 600), ('plant', 3.0, 4000, 600), ('plant', 10.0, 4000, 600), ('plant', 10.0, 40000, 200)):
        r = oo.bayes_coverage(n, truth, tau=tau, steps=steps, seed0=61000)
        rows.append({'truth_from': truth, 'tau': tau, 'steps': steps, 'seed0': 61000, 'runs': n, 'hits_g': r['hits_g'], 'hits_c': r['hits_c'], 'lin_hits_g': r['hits_lin_g'], 'lin_hits_c': r['hits_lin_c']})
        print('bayes', rows[-1], flush=True)
    _write('bayes_reseed.csv', ('truth_from', 'tau', 'steps', 'seed0', 'runs', 'hits_g', 'hits_c', 'lin_hits_g', 'lin_hits_c'), rows)


WRITERS = {'interval': write_interval, 'nominal': write_nominal, 'switch': write_switch}

if __name__ == '__main__':
    for name in sys.argv[1:] or WRITERS:
        {**WRITERS, 'bayes': write_bayes}[name]()
        print('wrote', name, flush=True)
