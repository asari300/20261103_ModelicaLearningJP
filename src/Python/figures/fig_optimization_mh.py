#!/usr/bin/env python3
"""Optimization deep dive, L2-5 (S158): does the proposal width 2.38 / sqrt(d) and the acceptance rate 0.234 hold for a Metropolis chain in low dimensions?

Target: the standard normal distribution in d dimensions (d = 1, 2, 5, 10, 20).  Proposal: x + s z with z standard normal and s = l / sqrt(d),
for l on a grid.  Efficiency: the expected squared jump distance, ESJD = E |x' - x|^2 at stationarity (a rejected proposal is a jump of 0).  It is
estimated without the noise of the accept/reject coin: each step adds alpha(x, z) |s z|^2, where alpha = min(1, p(x') / p(x)) is the acceptance
probability.  The acceptance rate is the mean of alpha.  Five seeds (158 to 162); the chain of a seed starts from a draw of the target.
The random numbers are random.Random(seed).random() only (Box-Muller normals from src/Python/optimization/bayes.py).  About 30 seconds.

    python3 src/Python/figures/fig_optimization_mh.py                # write data/optimization-mh-scaling/
"""
import csv
import json
import math
import random
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
import bayes  # noqa: E402

TOPIC = 'optimization-mh-scaling'
CHAPTERS = ('book/deep-dive/optimization/l2-5-bayes.md',)
DIMS = (1, 2, 5, 10, 20)
GRID = tuple(0.5 + 0.25 * k for k in range(15))     # l = s sqrt(d), 0.5 ... 4.0
RULE = 2.38                                         # the rule of thumb: s = 2.38 / sqrt(d), measured as an extra point
SEEDS = tuple(range(158, 163))
STEPS = 20000
BURN = 1000


def walk(d, l, steps, seed, burn=0):
    """Random walk Metropolis for N(0, I_d) with s = l / sqrt(d).  Returns (mean alpha, ESJD, realised acceptance rate) after burn steps."""
    s = l / math.sqrt(d)
    rng = random.Random(seed)
    draw = bayes.Normals(rng)
    x = [draw() for _ in range(d)]
    q = math.sumprod(x, x)
    alpha_sum = esjd = 0.0
    accepted = 0
    for t in range(burn + steps):
        z = [draw() for _ in range(d)]
        p = [x[i] + s * z[i] for i in range(d)]
        qp = math.sumprod(p, p)
        log_ratio = -0.5 * (qp - q)
        alpha = 1.0 if log_ratio >= 0.0 else math.exp(log_ratio)
        if t >= burn:
            alpha_sum += alpha
            esjd += alpha * s * s * math.sumprod(z, z)
        if math.log(1.0 - rng.random()) < log_ratio:
            x, q = p, qp
            if t >= burn:
                accepted += 1
    return alpha_sum / steps, esjd / steps, accepted / steps


def vertex(ls, ys):
    """The l where the parabola through the grid maximum and its two neighbours peaks (the grid maximum itself at an end)."""
    i = max(range(len(ys)), key=ys.__getitem__)
    if i in (0, len(ys) - 1):
        return ls[i]
    a, b, c = ys[i - 1], ys[i], ys[i + 1]
    return ls[i] + 0.5 * (ls[1] - ls[0]) * (a - c) / (a - 2.0 * b + c)


def at(ls, ys, x):
    """Linear interpolation of ys over the grid ls at x (the acceptance rate is smooth and falls with l)."""
    i = min(max(int((x - ls[0]) / (ls[1] - ls[0])), 0), len(ls) - 2)
    return ys[i] + (ys[i + 1] - ys[i]) * (x - ls[i]) / (ls[i + 1] - ls[i])


def study():
    """{d: {'grid': {l: [(alpha, esjd, accepted) per seed]}}} for the grid and the rule's point."""
    out = {}
    for d in DIMS:
        out[d] = {l: [walk(d, l, STEPS, seed, BURN) for seed in SEEDS] for l in GRID + (RULE,)}
    return out


def summarize(runs):
    rows = []
    for d, cells in runs.items():
        mean = lambda l, k: sum(r[k] for r in cells[l]) / len(SEEDS)
        eff = [mean(l, 1) for l in GRID]
        i = max(range(len(GRID)), key=eff.__getitem__)
        per_seed = []
        for k in range(len(SEEDS)):
            ys = [cells[l][k][1] for l in GRID]
            v = vertex(GRID, ys)
            per_seed.append((v, at(GRID, [cells[l][k][0] for l in GRID], v)))
        lv = vertex(GRID, eff)
        rows.append({'d': d, 'l_grid': GRID[i], 'l_vertex': lv, 'alpha_at_best': at(GRID, [mean(l, 0) for l in GRID], lv), 'esjd_best': eff[i],
                     'esjd_rule': mean(RULE, 1), 'alpha_rule': mean(RULE, 0), 'rule_over_best': mean(RULE, 1) / eff[i],
                     'seed_l_min': min(v for v, _ in per_seed), 'seed_l_max': max(v for v, _ in per_seed),
                     'seed_a_min': min(a for _, a in per_seed), 'seed_a_max': max(a for _, a in per_seed)})
    return rows


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def build(out):
    out = Path(out)
    runs = study()
    rows = summarize(runs)
    write_csv(out / 'efficiency_grid.csv', ('d', 'l', 'seeds', 'mean_alpha', 'esjd', 'esjd_min_over_seeds', 'esjd_max_over_seeds'),
              [(d, f'{l:.2f}', len(SEEDS), f'{sum(r[0] for r in c) / len(c):.4f}', f'{sum(r[1] for r in c) / len(c):.4f}',
                f'{min(r[1] for r in c):.4f}', f'{max(r[1] for r in c):.4f}') for d, cells in runs.items() for l, c in cells.items()])
    write_csv(out / 'optimum.csv', ('d', 'l_best_grid', 'l_best_parabola', 'alpha_at_parabola_max', 'esjd_best', 'l_seed_min', 'l_seed_max', 'alpha_seed_min', 'alpha_seed_max',
                                    'alpha_at_rule', 'esjd_rule_over_best'),
              [(r['d'], f"{r['l_grid']:.2f}", f"{r['l_vertex']:.2f}", f"{r['alpha_at_best']:.3f}", f"{r['esjd_best']:.3f}", f"{r['seed_l_min']:.2f}", f"{r['seed_l_max']:.2f}",
                f"{r['seed_a_min']:.3f}", f"{r['seed_a_max']:.3f}", f"{r['alpha_rule']:.3f}", f"{r['rule_over_best']:.3f}") for r in rows])
    colors = ('#1f6fb2', '#2a9d8f', '#e9a820', '#c1121f', '#6a4c93')
    series = []
    for color, (d, cells) in zip(colors, runs.items()):
        best = max(sum(r[1] for r in cells[l]) / len(SEEDS) for l in GRID)
        series.append({'name': f'd = {d}', 'x': list(GRID), 'y': [sum(r[1] for r in cells[l]) / len(SEEDS) / best for l in GRID], 'color': color})
    svgplot.line_chart(
        out / 'efficiency.svg', series,
        title='Expected squared jump distance of random walk Metropolis for a standard normal target, relative to its maximum',
        desc='For d = 1, 2, 5, 10 and 20, the expected squared jump distance (divided by its maximum over the grid) against l, where the proposal width is l divided by the square root of d. Every curve peaks between l = 2 and l = 3 and is flat near the top.',
        x_label='l = proposal width x sqrt(d)', y_label='ESJD / its maximum')
    values = {r['d']: r for r in rows}
    table = [f"| {d} | {r['l_vertex']:.2f}（{r['seed_l_min']:.2f}〜{r['seed_l_max']:.2f}） | {100 * r['alpha_at_best']:.1f}（{100 * r['seed_a_min']:.1f}〜{100 * r['seed_a_max']:.1f}） | "
             f"{100 * r['alpha_rule']:.1f} | {100 * r['rule_over_best']:.1f} |" for d, r in values.items()]
    (out / 'claims.json').write_text(json.dumps(table, ensure_ascii=False, indent=0) + '\n', encoding='utf-8')
    (out / 'README.md').write_text('\n'.join([
        '# data/optimization-mh-scaling', '',
        'Does the rule of thumb for a random walk Metropolis proposal (width 2.38 / sqrt(d), acceptance rate 0.234) hold in low dimensions? L2-5 of the optimization deep dive.', '',
        f'- How: `python3 src/Python/figures/fig_optimization_mh.py` (about 30 seconds, standard library only). Code: src/Python/figures/fig_optimization_mh.py, which uses Normals from src/Python/optimization/bayes.py.',
        f'- Target N(0, I_d), d = {", ".join(map(str, DIMS))}; proposal x + s z, s = l / sqrt(d), l = 0.5 to 4.0 in steps of 0.25 and l = 2.38; {STEPS} steps after {BURN} burn-in steps; seeds {SEEDS[0]} to {SEEDS[-1]} (`random.Random(seed).random()` only).',
        '- Efficiency: the expected squared jump distance (ESJD), estimated by summing alpha |s z|^2 over the steps (alpha = min(1, p(x\') / p(x))); a rejected move is a jump of 0.',
        '- efficiency_grid.csv: the mean over the seeds (and the minimum and maximum over the seeds) for every d and l. optimum.csv: the maximum of the mean ESJD (grid and parabola), the acceptance rate there, the range over the five seeds, and the values at l = 2.38.',
        '- claims.json: the strings the page must contain (CLAIMS of the module); tests/test_optimization_mh_scaling.py reads it, build_figures.py --check keeps it equal to a fresh build.', ''
    ]), encoding='utf-8')
    return {'rows': table, 'values': values}


def CLAIMS(values):
    return list(values['rows'])


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
