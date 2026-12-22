#!/usr/bin/env python3
"""Open items of the deep dives and the appendix that a small calculation, a local omc run or a source reading settled (S172).

Computed here (standard library only, no omc, no network): de_resample.csv (L3-15), lhs_quantile.csv (L1-8), ros2_check.csv (L2-11).
Copied from data/unknowns-2026-12/, which src/Modelica/unknowns-2026-12/refresh_unknowns_2026_12.py wrote with the local omc 1.27.2:
gbode_methods.csv (L2-8, L2-11), ipopt_relax.csv (L2-2, L2-7), np_refine.csv (L3-4), omc_libs.csv (L3-3).
The pages quote these tables; CLAIMS lists the strings that must be in them.
"""
import csv
import json
import math
import shutil
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
for sub in ('src/Python/optimization', 'src/Python/solvers'):
    sys.path.insert(0, str(ROOT / sub))
import unknowns_opt as uo  # noqa: E402
import unknowns_solvers as us  # noqa: E402

TOPIC = 'unknowns-2026-12'
SOURCE = ROOT / 'data' / TOPIC
LIBS = ROOT / 'data/optimization-libs-run'
CHAPTERS = ('book/deep-dive/optimization/l3-15-libs-run.md', 'book/deep-dive/optimization/l1-8-monte-carlo.md', 'book/deep-dive/solvers/l2-11-radau-ros-imex.md',
            'book/deep-dive/solvers/l2-8-comparison.md', 'book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md', 'book/deep-dive/optimization/l3-4-omc-optimize.md',
            'book/deep-dive/solvers/l3-3-libraries.md', 'book/deep-dive/solvers/l3-5-fmu-embedded-solvers.md')
DE_REPS = 1000
PAGE_REPS = 200        # the number of trials of the SciPy run on the page (seeds 129 + k, k < 200)
LHS_REPS = 500


def read_csv(path):
    with Path(path).open(newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, columns, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def pct(ok, n):
    return 100.0 * sum(ok[:n]) / n


def se(ok, n):
    p = sum(ok[:n]) / n
    return 100.0 * math.sqrt(p * (1 - p) / n)


def scipy_rates():
    """SciPy rand1bin with the same settings, budgets 200, 500, 1000 (data/optimization-libs-run/global_2d.csv, 200 trials)."""
    rows = [r for r in read_csv(LIBS / 'global_2d.csv') if r['solver'].startswith('differential_evolution rand1bin')]
    return {int(r['solver'].rsplit('budget ', 1)[1]): (float(r['success_percent']), float(r['se_percent'])) for r in rows}


def de_rows(trials):
    out = []
    for (name, budget), ok in sorted(trials.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        for n in (PAGE_REPS, DE_REPS):
            out.append((name, budget, n, sum(ok[:n]), f'{pct(ok, n):.1f}', f'{se(ok, n):.1f}'))
    return out


def ros2_rows():
    rows = [(f'{name} (Julia, Verwer form)', f'{a!r}', f'{b!r}') for name, a, b in us.coefficient_rows()]
    f, jac = us.vdp_problem()
    diffs = us.one_step_difference([('Van der Pol mu 5, h 0.01', f, jac, [2.0, 0.0], 0.01), ('Van der Pol mu 5, h 0.5', f, jac, [2.0, 0.0], 0.5),
                                    ('decay -1e3, h 0.1', lambda v: [-1e3 * v[0]], lambda v: [[-1e3]], [1.0], 0.1)])
    rows += [(f'one-step max difference: {label}', f'{d:.1e}', '') for label, d in diffs]
    errs, slopes = us.order_slope()
    rows += [(f'y=-y^2 error at t=2 with {n} steps', f'{e:.4e}', '') for n, e in zip((20, 40, 80, 160), errs)]
    rows += [(f'observed order {a} to {b} steps', f'{s:.3f}', '') for (a, b), s in zip(((20, 40), (40, 80), (80, 160)), slopes)]
    r_inf, local, imag = us.stability_rows()
    rows += [('R(-1e6)', f'{r_inf:.3e}', '')]
    rows += [(f'(R(z)-exp(z))/z^3 at z={z}', f'{v:.4f}', '') for z, v in local]
    rows += [('max |R(iy)| for y in 0.1..1e4', f'{imag:.6f}', '')]
    return rows


def claims(trials, lhs, r_inf):
    """Strings that the pages quote from the tables above and from the omc CSVs (read back from SOURCE)."""
    clip = '・'.join(f'{pct(trials[("clip", b)], DE_REPS):.1f}' for b in uo.DE_BUDGETS) + '%'
    redraw = '・'.join(f'{pct(trials[("resample", b)], DE_REPS):.1f}' for b in uo.DE_BUDGETS) + '%'
    ratio = {q: r for n, q, a, b, r in lhs if n == 100}
    out = [clip, redraw, f'約 {ratio["mean"]:.0f} 分の 1', f'約 {ratio["sd"]:.1f} 分の 1', f'約 {ratio["q50"]:.1f} 分の 1', f'約 {ratio["q05"]:.1f} 分の 1',
           f'R(-1e6) = {r_inf * 1e7:.1f}e-7']
    gb = {(r['model'], r['gbm']): r for r in read_csv(SOURCE / 'gbode_methods.csv')}
    out += [f'{gb[("Stiff2", "dopri45")]["steps"]} 歩', gb[('Stiff2', 'dopri45')]['max_error']]
    ip = {r['case']: r for r in read_csv(SOURCE / 'ipopt_relax.csv')}
    out += [ip['default']['q_max_minus_6'], f'{float(ip["bound_relax_factor 0"]["q_max_minus_6"]):.1e}', f'{float(ip["bound_relax_factor 0"]["q_free_max_abs_diff_python"]):.1e}']
    npr = {(r['problem'], r['np'], r['intervals']): float(r['ipopt_objective']) for r in read_csv(SOURCE / 'np_refine.csv')}
    out += [f'{npr[("room", "1", "96")]:.3f}', f'{npr[("room", "1", "384")]:.3f}', f'{npr[("room", "3", "384")]:.3f}']
    libs = {r['file'] for r in read_csv(SOURCE / 'omc_libs.csv')}
    out += ['CVODE・IDA・KINSOL 5.4.0'] if {'libsundials_cvode.so.5.4.0', 'libsundials_ida.so.5.4.0', 'libsundials_kinsol.so.5.4.0'} <= libs else []
    return out


def build(out):
    out = Path(out)
    prov = json.loads((SOURCE / 'provenance.json').read_text(encoding='utf-8'))
    for path in sorted(SOURCE.glob('*.csv')) + [SOURCE / 'provenance.json']:
        if path.parent != out:
            shutil.copyfile(path, out / path.name)
    trials = uo.de_trials(DE_REPS)
    de = de_rows(trials)
    write_csv(out / 'de_resample.csv', ('variant', 'budget', 'trials', 'successes', 'success_percent', 'se_percent'), de)
    lhs, ref = uo.lhs_study(reps=LHS_REPS)
    write_csv(out / 'lhs_quantile.csv', ('n', 'quantity', 'rmse_random', 'rmse_lhs', 'ratio'), [(n, q, f'{a:.6f}', f'{b:.6f}', f'{r:.2f}') for n, q, a, b, r in lhs])
    ros = ros2_rows()
    write_csv(out / 'ros2_check.csv', ('item', 'value', 'other'), ros)
    scipy = scipy_rates()
    xs = list(uo.DE_BUDGETS)
    series = [{'name': 'own, clip', 'x': xs, 'y': [pct(trials[('clip', b)], DE_REPS) for b in xs], 'color': '#1f6fb2'},
              {'name': 'own, redraw', 'x': xs, 'y': [pct(trials[('resample', b)], DE_REPS) for b in xs], 'color': '#2a9d8f', 'dash': '2 3'},
              {'name': 'SciPy (200 trials)', 'x': xs, 'y': [scipy[b][0] for b in xs], 'color': '#c1121f', 'dash': '7 4'}]
    svgplot.line_chart(out / 'de_resample.svg', series, title='Rastrigin 2 variables: clipping or redrawing a component outside the box',
                       desc='Success rate in percent against the budget of 200, 500 and 1000 evaluations for differential evolution with 20 members. Own implementation with 1000 trials, '
                            'out-of-range components cut at the edge or drawn again uniformly over the box, and SciPy with 200 trials.',
                       x_label='evaluations', y_label='success (percent)', x_min=0, x_max=1100, y_min=0, y_max=100)
    (out / 'README.md').write_text('\n'.join([
        '# data/unknowns-2026-12', '',
        'Calculations and local omc runs that settled open items ("not confirmed", "not checked") of the deep dives and the appendix (S172).', '',
        f'- omc: {prov["omc"]}, MSL {prov["msl"]}, run on {prov["date"]} on the local machine (not CI). `{prov["command"]}` writes gbode_methods.csv, ipopt_relax.csv, np_refine.csv and omc_libs.csv; '
        'build and result files live in a temporary folder. Wall times are not stored.',
        '- de_resample.csv (L3-15): own differential evolution (rand/1/bin, 20 members, F 0.5, CR 0.9) with the clip of globalopt.py and a variant that draws an out-of-range component again, seeds 129 + k.',
        '- lhs_quantile.csv (L1-8): root mean square error of the mean, standard deviation and the 5, 50 and 95 percent quantiles of the chapter 33 gain, random against Latin hypercube, 500 repeats.',
        '- ros2_check.csv (L2-11): the constants of ROS2RodasTableau (OrdinaryDiffEq.jl, commit 325eb20e) run as they are against stiff_rri.ros2_step, order and stability checks.',
        '- gbode_methods.csv (L2-8, L2-11): `-s=gbode -gbm=<name>` on RC and Stiff2, and three names that omc rejects.',
        '- ipopt_relax.csv (L2-2, L2-7): RoomOCP with an ipopt.opt in the working directory of the executable (bound_relax_factor 0, default, 1e-6).',
        '- nominal_atol.csv (L3-5): the absolute tolerance that dassl prints for T of ThermalPlant (tolerance times nominal; nominal is 1).',
        '- np_refine.csv (L3-4): optimizerNP 1 and 3 with more intervals. omc_libs.csv: SUNDIALS and related libraries that the installed omc ships.',
        '- Python code: src/Python/optimization/unknowns_opt.py, src/Python/solvers/unknowns_solvers.py; this module imports no omc.', ''
    ]), encoding='utf-8')
    return {'de': de, 'lhs': lhs, 'ros': ros, 'ref': ref, 'claims': claims(trials, lhs, us.stability_rows()[0])}


def CLAIMS(values):
    return values['claims']


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
