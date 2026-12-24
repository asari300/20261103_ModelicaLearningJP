"""Records behind the independent audit of the bodies of optimization/l3-*.md (S206), no omc except the section 'sens128'.

Each section recomputes one claim of a page with another setup and writes a CSV under data/deep-dive-bodies-2026-12-o3/.
Usage: python3 bodies_o3.py <section> [<section> ...]
Sections: fdfloor desync pooltime sens128
 - fdfloor: stdlib only.  The central difference error of data/optimization-om/sens_fd.csv against the round-off estimate (L3-3).
 - desync:  stdlib only, about 2 minutes.  Deferred against immediate replacement over 1000 paired seeds (L3-9).
 - pooltime: stdlib only, machine dependent.  The first pool of a process against later pools (L3-9).  The tests never read the times
            as a claim of speed; they check only that the page names the first-pool cost.
 - sens128: needs omc (the record in the CSV is from omc 1.28.0-dev.beta.2, not from the 1.27.2 that the pages teach).
"""
import csv
import math
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
OUT = ROOT / 'data' / 'deep-dive-bodies-2026-12-o3'
EPS = 2.220446049250313e-16


def write(name, header, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


# --- L3-3: the floor of the central difference error is set by the integration tolerance, not by h -----------------------------

def temperature(t, c, g, tout=5.0, q=1500.0, t0=5.0):
    """Closed form of C dT/dt = G (Tout - T) + Q at t (the room of L3-3: C = 1e6, G = 100, t = 1e4 s)."""
    tinf = tout + q / g
    return tinf + (t0 - tinf) * math.exp(-g * t / c)


def fdfloor_rows():
    t, c, g = 1e4, 1e6, 100.0
    tt = temperature(t, c, g)
    s_g = 100.0 * (-3.96361676e-02)
    s_c = 1e6 * (-5.51819162e-06)
    rows = []
    with (ROOT / 'data/optimization-om/sens_fd.csv').open(newline='') as f:
        table = list(csv.DictReader(f))
    for r in table:
        h = float(r['h'])
        s = s_g if r['parameter'] == 'G' else s_c
        est = EPS * abs(tt) / (h * abs(s))  # relative round-off of a central difference with a relative step h
        rows.append((r['tolerance'], r['parameter'], r['h'], r['rel_error'], f'{est:.3g}'))
    return rows


# --- L3-9: deferred against immediate replacement over 1000 paired seeds --------------------------------------------------------

def sign_p(w, l):
    n = w + l
    k = min(w, l)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def desync_rows(seeds=1000, seed0=400000, gens=(4, 8, 12, 20, 40)):
    import parallel as par
    rows = []
    for gen in gens:
        d, i = [], []
        for k in range(seeds):
            d.append(par.de(par.PROBLEMS['rastrigin'], [(0.0, 1.0)] * 2, 12, gen, seed0 + k, deferred=True)[1])
            i.append(par.de(par.PROBLEMS['rastrigin'], [(0.0, 1.0)] * 2, 12, gen, seed0 + k, deferred=False)[1])
        w = sum(1 for a, b in zip(d, i) if a < b)
        lo = sum(1 for a, b in zip(d, i) if a > b)
        rows.append((12 * (gen + 1), seeds, seed0, f'{statistics.median(d):.4f}', f'{statistics.median(i):.4f}', f'{statistics.mean(d):.3f}',
                     f'{statistics.mean(i):.3f}', w, lo, seeds - w - lo, f'{sign_p(w, lo):.5f}'))
    return rows


DESYNC_HEADER = ('evals', 'seeds', 'seed0', 'median_deferred', 'median_immediate', 'mean_deferred', 'mean_immediate',
                 'deferred_wins', 'deferred_losses', 'ties', 'sign_test_p')


# --- L3-9: the first pool of a process is the slow one --------------------------------------------------------------------------

def pooltime_rows():
    import multiprocessing
    import parallel as par
    rows = []
    order = 0
    for rep in range(2):
        for n in (5, 30):
            for w in ((2, 4) if rep == 0 else (4, 2)):
                order += 1
                serial, pooled, ts, tp, t0 = par.wall_times(w, n=n)
                rows.append((order, n, w, f'{ts:.3f}', f'{tp:.3f}', f'{t0 * 1000:.0f}', serial == pooled))
    return multiprocessing.get_start_method(), rows


# --- L3-3: omc 1.28.0-dev.beta.2, OverrideProbe with --calculateSensitivities ----------------------------------------------------

def sens128_rows():
    import subprocess
    import tempfile
    sys.path.insert(0, str(ROOT / 'src/Modelica/optimization-experiments'))
    import refresh_optimization_om as om
    version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix='o3probe-', dir='/var/tmp'))
    folder = tmp / 'p'
    folder.mkdir()
    mos = folder / 'b.mos'
    mos.write_text(f'setCommandLineOptions("--calculateSensitivities"); getErrorString();\n'
                   f'loadFile("{ROOT}/src/Modelica/optimization-experiments/OptimizationExperiments.mo"); getErrorString();\n'
                   f'cd("{folder}");\n'
                   'buildModel(OptimizationExperiments.OverrideProbe, stopTime=1, method="ida", outputFormat="mat"); getErrorString();\n')
    om.omc_run('omc', mos, folder)
    rc, log, res, _ = om.run_exe(folder, 'OptimizationExperiments.OverrideProbe', ['-s=ida', '-idaSensitivity'], 'r', fmt='mat')
    s = om.read_mat(res)
    rows = [(version, n.split('.')[1], n.split('.')[2], s[n][-1]) for n in sorted(k for k in s if k.startswith('$Sensitivities.'))]
    return rc, rows


if __name__ == '__main__':
    for sec in sys.argv[1:]:
        if sec == 'fdfloor':
            write('fd_floor.csv', ('tolerance', 'parameter', 'h', 'rel_error_page', 'roundoff_estimate'), fdfloor_rows())
        elif sec == 'desync':
            write('de_deferred_1000seeds.csv', DESYNC_HEADER, desync_rows())
        elif sec == 'pooltime':
            method, rows = pooltime_rows()
            write('pool_first_start.csv', ('order', 'samples', 'workers', 'serial_s', 'pool_s', 'pool_start_ms', 'same_result'), rows)
            print('start method', method)
        elif sec == 'sens128':
            rc, rows = sens128_rows()
            write('sens_overrideprobe_omc128.csv', ('omc', 'parameter', 'output', 'last_value'), rows)
            print('exit code', rc)
        else:
            raise SystemExit(f'unknown section {sec}')
