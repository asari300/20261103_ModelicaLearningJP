#!/usr/bin/env python3
"""Control experiments of the independent audit of the fixes of the optimization deep dive L3 bodies (S209).

- de_rows (standard library only, about 30 s): L3-9, deferred against immediate replacement of differential evolution on Rastrigin with 2 variables,
  with an own implementation of DE/rand/1/bin (random.sample, not parallel.py) and other seeds (900000 and up) than S206 (400000 and up).  For 60 and 252
  evaluations it also draws 50-seed subsets (a fixed generator) to see how often a 50-seed median ratio looks like the page's 50 seeds.
- SENS_MODEL / sens_variants (needs omc; the record is from omc 1.28.0-dev.beta.2, not from the 1.27.2 that the pages teach): L3-3, where the
  sensitivities of a small model land when the model has a parameter that depends on an Evaluate parameter (`g = 2*e`), a plain parameter and one
  that depends on a plain parameter.  The tests read the CSV only.
Records go to data/deep-dive-l3-fix-audit-2026-12/ (`python3 src/Python/optimization/audit_l3.py de`).
"""
import csv
import math
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'data/deep-dive-l3-fix-audit-2026-12'
SEED0 = 900000
GENS = (4, 8, 12, 20, 40)

SENS_MODEL = '''model SensProbe
  parameter Real a = 2 "plain";
  parameter Real e = 7 "Evaluate" annotation(Evaluate=true);
  parameter Real g = 2*e "depends on an evaluated parameter";   // removed in the variant 'no_g'
  parameter Real p = 15 "plain";
  parameter Real q = 2*a "depends on a plain parameter";
  Real y_a(start=0, fixed=true), y_g(start=0, fixed=true), y_p(start=0, fixed=true), y_q(start=0, fixed=true), y_e(start=0, fixed=true);
equation
  der(y_a) = a; der(y_g) = g; der(y_p) = p; der(y_q) = q; der(y_e) = e;
  annotation(experiment(StopTime=1));
end SensProbe;
'''


def rastrigin(u):
    x = [-5.12 + 10.24 * v for v in u]
    return 10 * len(x) + sum(v * v - 10 * math.cos(2 * math.pi * v) for v in x)


def de(seed, gens, deferred, pop=12, f_scale=0.5, cr=0.9):
    r = random.Random(seed)
    xs = [[r.random(), r.random()] for _ in range(pop)]
    fs = [rastrigin(x) for x in xs]

    def trial(i, base):
        a, b, c = r.sample([k for k in range(pop) if k != i], 3)
        forced = r.randrange(2)
        return [min(1.0, max(0.0, base[a][j] + f_scale * (base[b][j] - base[c][j]) if (r.random() < cr or j == forced) else base[i][j])) for j in range(2)]

    for _ in range(gens):
        if deferred:
            ts = [trial(i, xs) for i in range(pop)]
            for i in range(pop):
                v = rastrigin(ts[i])
                if v <= fs[i]:
                    xs[i], fs[i] = ts[i], v
        else:
            for i in range(pop):
                t = trial(i, xs)
                v = rastrigin(t)
                if v <= fs[i]:
                    xs[i], fs[i] = t, v
    return min(fs)


def sign_p(w, losses):
    n, k = w + losses, min(w, losses)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def pair(gens, seeds, seed0=SEED0):
    return ([de(seed0 + k, gens, True) for k in range(seeds)], [de(seed0 + k, gens, False) for k in range(seeds)])


def prefix_medians(gens, seeds=100):
    """Medians over the first `seeds` seeds (what the test recomputes in about a second)."""
    d, i = pair(gens, seeds)
    return statistics.median(d), statistics.median(i)


def de_rows(seeds=1000):
    rows = []
    for gens in GENS:
        d, i = pair(gens, seeds)
        w, lo = sum(a < b for a, b in zip(d, i)), sum(a > b for a, b in zip(d, i))
        md, mi = statistics.median(d), statistics.median(i)
        share_rev = share_big = ''
        if gens in (4, 20):
            rr = random.Random(7)
            ratios = []
            for _ in range(2000):
                idx = rr.sample(range(seeds), 50)
                ratios.append(statistics.median([d[k] for k in idx]) / statistics.median([i[k] for k in idx]))
            share_rev, share_big = f'{sum(x < 1 for x in ratios) / 2000:.3f}', f'{sum(x >= 1.28 for x in ratios) / 2000:.3f}'
        p100d, p100i = statistics.median(d[:100]), statistics.median(i[:100])
        rows.append((12 * (gens + 1), seeds, SEED0, f'{md:.4f}', f'{mi:.4f}', f'{md / mi:.3f}', f'{statistics.mean(d):.3f}', f'{statistics.mean(i):.3f}',
                     w, lo, seeds - w - lo, f'{sign_p(w, lo):.3g}', f'{p100d:.4f}', f'{p100i:.4f}', share_rev, share_big))
    return rows


DE_HEADER = ('evals', 'seeds', 'seed0', 'median_deferred', 'median_immediate', 'median_ratio', 'mean_deferred', 'mean_immediate', 'deferred_wins',
             'deferred_losses', 'ties', 'sign_test_p', 'median_deferred_first100', 'median_immediate_first100',
             'share_of_50seed_subsets_deferred_better', 'share_of_50seed_subsets_ratio_at_least_1.28')


def main(sections):
    OUT.mkdir(parents=True, exist_ok=True)
    for sec in sections:
        if sec != 'de':
            raise SystemExit(f'unknown section {sec} (the omc section was run by hand; see provenance.json)')
        with (OUT / 'de_independent_1000seeds.csv').open('w', encoding='utf-8', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(DE_HEADER)
            w.writerows(de_rows())
        print('wrote de_independent_1000seeds.csv')


if __name__ == '__main__':
    main(sys.argv[1:] or ['de'])
