#!/usr/bin/env python3
"""Optimization deep dive, level 2, second set (S140): L2-3 forward sensitivity and adjoint, L2-4 Sobol indices, L2-7 shooting and collocation.

The computations are in src/Python/optimization/adjoint.py, sobol.py and shooting.py (standard library only).  This module writes
data/optimization-l2b/ (CSV and SVG; a folder of its own because fig_optimization_l2.py owns data/optimization-l2/ and build_figures.py --check
treats extra files in a module's folder as stale) and says which numbers the three pages must contain.  data/optimization-om/ and
data/optimization-l2/ are read, never written.  It takes about 10 seconds.  The random numbers (Sobol) are random.Random(seed).random()
only, whose sequence Python guarantees for an integer seed.

    python3 src/Python/figures/fig_optimization_l2b.py --rows      # print the table rows of the pages
"""
import csv
import math
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/optimization'))
import adjoint  # noqa: E402
import shooting  # noqa: E402
import sobol  # noqa: E402

TOPIC = 'optimization-l2b'
CHAPTERS = ('book/deep-dive/optimization/l2-3-adjoint.md', 'book/deep-dive/optimization/l2-4-sobol.md',
            'book/deep-dive/optimization/l2-7-shooting.md')
LABELS = ('R', '上限', '設定温度', 'COP', '熱容量')


def sci(x, digits=1):
    return f'{x:.{digits}e}'


def below(x, bound):
    """'< bound' for a value that is rounding noise (it changes with the platform's last bit); refuses a value that is not below the bound."""
    if not x < bound:
        raise AssertionError(f'{x:g} is not below {bound:g}')
    return f'< {bound:.0e}'


def mag(x):
    """The power of ten nearest to x, for a value decided by rounding (the digits would change with the platform)."""
    return f'1e{round(math.log10(x)):+03d}' if x >= 1e-11 else '< 1e-11'


def cond_text(x):
    """A condition number above 1/eps is not computed to any digit (the SVD of such a matrix is decided by rounding)."""
    return sci(x) if x < 1e12 else '> 1e12'


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


# --- L2-3 ---------------------------------------------------------------------------------------------------------------

def adjoint_part(out):
    steps = adjoint.step_study()
    write_csv(out / 'adj_rk4_steps.csv', ('steps', 'S_G', 'S_C', 'rel_error_G', 'rel_error_C'),
              [(r['steps'], f"{r['sg']:.8f}", f"{r['sc']:.8f}", sci(r['err_g'], 2), sci(r['err_c'], 2)) for r in steps])
    steps_rows = [f"| {r['steps']} | {r['sg']:.6f} | {sci(r['err_g'])} | {r['sc']:.6f} | {sci(r['err_c'])} |" for r in steps]
    cmp_ = adjoint.comparison()
    write_csv(out / 'adj_compare.csv', ('method', 'S_G', 'S_C', 'rel_error_G', 'rel_error_C'),
              [(r['name'], f"{r['sg']:.8f}", f"{r['sc']:.8f}", sci(r['err_g'], 2), sci(r['err_c'], 2)) for r in cmp_])
    names = ('閉形式（33 章）', '前進感度（RK4、20 刻み）', '中心差分（同じ RK4、h = 1e-5）', 'omc の IDA（許容誤差 1e-10、L3-3）')
    cmp_rows = [f"| {n} | {r['sg']:.6f} | {sci(r['err_g'])} | {r['sc']:.6f} | {sci(r['err_c'])} |" for n, r in zip(names, cmp_)]
    counts = adjoint.count_study()
    write_csv(out / 'adj_counts.csv', ('parameters', 'fd_forward', 'fd_central', 'forward_sensitivity', 'adjoint', 'gap_forward_vs_adjoint', 'gap_central_vs_adjoint'),
              [(r['n'], r['fd_forward'], r['fd_central'], r['forward'], r['adjoint'], below(r['gap_forward'], 1e-14), below(r['gap_central'], 1e-6)) for r in counts])
    counts_rows = [f"| {r['n']} | {r['fd_central']} | {r['forward']} | {r['adjoint']} |" for r in counts]
    svgplot.line_chart(
        out / 'adj_counts.svg',
        [{'name': 'central difference', 'x': [math.log10(r['n']) for r in counts], 'y': [math.log10(r['fd_central']) for r in counts], 'color': '#c1121f', 'dash': '7 4'},
         {'name': 'forward sensitivity', 'x': [math.log10(r['n']) for r in counts], 'y': [math.log10(r['forward']) for r in counts], 'color': '#1f6fb2'},
         {'name': 'adjoint', 'x': [math.log10(r['n']) for r in counts], 'y': [math.log10(r['adjoint']) for r in counts], 'color': '#2a9d4b', 'dash': '2 3'}],
        title='Passes through the model equations for one gradient against the number of parameters',
        desc='log10 of the number of passes through the model equations (f, forward products, reverse products) needed for the gradient of the cost of the 96 step room with respect to N parameters, against log10 of N for N = 1 to 96. The central difference and the forward sensitivity grow in proportion to N; the adjoint stays at 192.',
        x_label='log10 of the number of parameters N', y_label='log10 of passes')
    disc = adjoint.adjoint_study()
    write_csv(out / 'adj_discrete_continuous.csv', ('steps', 'h_hours', 'gradient_difference', 'directional_error_discrete', 'directional_error_continuous'),
              [(r['steps'], f"{r['h']:g}", sci(r['diff'], 3), below(r['err_discrete'], 1e-9), sci(r['err_continuous'], 3)) for r in disc])
    disc_rows = [f"| {r['steps']} | {r['h']:g} | {r['diff']:.3f} | {r['err_continuous']:.1e} |" for r in disc]
    last = counts[-1]
    return {'adj_steps_rows': steps_rows, 'adj_cmp_rows': cmp_rows, 'adj_counts_rows': counts_rows, 'adj_disc_rows': disc_rows,
            'adj_fd_forward_96': str(last['fd_forward']), 'adj_central_96': str(last['fd_central']), 'adj_forward_96': str(last['forward']), 'adj_adjoint': str(last['adjoint']),
            'adj_ratio': f"{last['forward'] / last['adjoint']:.1f}",             'adj_diff_ratio': f"{disc[0]['diff'] / disc[-1]['diff']:.1f}"}


# --- L2-4 ---------------------------------------------------------------------------------------------------------------

def sobol_part(out):
    rows, exact = sobol.ishigami_study()
    truth = exact['s1'] + exact['st']
    write_csv(out / 'sobol_ishigami.csv', ('n', 'model_runs', 'S1_x1', 'S1_x2', 'S1_x3', 'ST_x1', 'ST_x2', 'ST_x3', 'sd_S1_x1', 'sd_ST_x3', 'rms_error'),
              [('exact', '', *(f'{v:.4f}' for v in truth), '', '', '')] +
              [(r['n'], r['runs'], *(f'{v:.4f}' for v in r['mean']), f"{r['sd'][0]:.4f}", f"{r['sd'][5]:.4f}", f"{r['rms_error']:.4f}") for r in rows])
    ish_rows = [f"| {r['n']} | {r['runs']} | {r['mean'][0]:.3f}（{r['sd'][0]:.3f}） | {r['mean'][5]:.3f}（{r['sd'][5]:.3f}） | {r['rms_error']:.3f} |" for r in rows]
    big = rows[-1]
    var_rows = [f"| x{i + 1} | {exact['s1'][i]:.4f} | {big['mean'][i]:.3f} | {exact['st'][i]:.4f} | {big['mean'][3 + i]:.3f} |" for i in range(3)]
    ratios = [rows[i]['rms_error'] / rows[i + 1]['rms_error'] for i in range(len(rows) - 1)]
    svgplot.line_chart(
        out / 'sobol_error.svg',
        [{'name': 'Ishigami: rms error of the 6 indices', 'x': [math.log10(r['n']) for r in rows], 'y': [math.log10(r['rms_error']) for r in rows], 'color': '#1f6fb2'},
         {'name': 'slope -1/2 from the first point', 'x': [math.log10(r['n']) for r in rows], 'y': [math.log10(rows[0]['rms_error']) - 0.5 * (math.log10(r['n']) - 2.0) for r in rows],
          'color': '#c1121f', 'dash': '7 4'}],
        title='Error of the Sobol index estimates for the Ishigami function against the sample size N',
        desc='log10 of the root mean square error of the six estimated indices (first order and total effect of the three inputs), over 10 seeds, against log10 of N for N = 100, 1000 and 10000. The error falls about like 1 over the square root of N.',
        x_label='log10 of N', y_label='log10 of rms error')
    room = sobol.room_study()
    main = room['main']
    write_csv(out / 'sobol_room.csv', ('output', 'parameter', 'S1', 'ST', 'sd_S1', 'sd_ST', 'morris_mu_star'),
              [(('energy', 'deviation')[o], sobol.NAMES[i], f'{main[o][0][i]:.4f}', f'{main[o][1][i]:.4f}', f"{room['sd'][o][0][i]:.4f}", f"{room['sd'][o][1][i]:.4f}", f"{room['morris'][i][o]:.2f}")
               for o in range(2) for i in range(5)])
    room_rows = []
    for o in range(2):
        room_rows.append([f"| {LABELS[i]} | {main[o][0][i]:.3f} | {main[o][1][i]:.3f} | {room['sd'][o][0][i]:.3f} | {room['sd'][o][1][i]:.3f} | {room['morris'][i][o]:.2f} |" for i in range(5)])
    sums = [(sum(main[o][0]), sum(main[o][1])) for o in range(2)]
    return {'sobol_ish_rows': ish_rows, 'sobol_var_rows': var_rows, 'sobol_exact_sum': f"{sum(exact['s1']):.4f}", 'sobol_exact_var': f"{exact['var']:.4f}",
            'sobol_energy_rows': room_rows[0], 'sobol_dev_rows': room_rows[1], 'sobol_energy_sums': f'{sums[0][0]:.2f}・{sums[0][1]:.2f}',
            'sobol_dev_sums': f'{sums[1][0]:.2f}・{sums[1][1]:.2f}', 'sobol_runs_main': str(room['runs']), 'sobol_runs_rep': str(room['runs_rep']), 'sobol_morris_runs': str(room['morris_runs']),
            'sobol_ratio_first': f'{ratios[0]:.1f}', 'sobol_ratio_second': f'{ratios[1]:.1f}',
            'sobol_ish_sum_big': f"{sum(big['mean'][:3]):.2f}", 'sobol_ish_runs_big': str(big['runs'])}


# --- L2-7 ---------------------------------------------------------------------------------------------------------------

METHODS = {'single': '単一射撃', 'multiple': '多重射撃（8 区間）', 'collocation': '直接選点法（Radau 1 段）'}


def shooting_part(out):
    rows, info = shooting.room_study()
    write_csv(out / 'shoot_sizes.csv', ('method', 'variables', 'equality_constraints', 'kkt_size', 'hessian_nnz', 'hessian_fraction', 'jacobian_nnz', 'jacobian_fraction', 'kkt_fraction', 'multiply_adds'),
              [(r['method'], r['variables'], r['constraints'], r['kkt_size'], r['hessian_nnz'], f"{r['hessian_fraction']:.4f}", r['jacobian_nnz'],
                f"{r['jacobian_fraction']:.4f}" if r['jacobian_fraction'] is not None else '', f"{r['kkt_fraction']:.4f}", r['flops']) for r in rows])
    pct = lambda v: '-' if v is None else f'{100 * v:.1f} %'
    size_rows = [f"| {METHODS[r['method']]} | {r['variables']} | {r['constraints']} | {r['kkt_size']} | {pct(r['hessian_fraction'])} | {pct(r['jacobian_fraction'])} | {r['flops']} |" for r in rows]
    write_csv(out / 'shoot_solutions.csv', ('method', 'cost', 'max_dq_vs_omc', 'max_dq_vs_single', 'max_free_gradient', 'min_multiplier'),
              [(r['method'], f"{r['cost']:.9f}", sci(r['max_dq_omc'], 2), below(r['max_dq_single'], 1e-9), below(r['max_free_gradient'], 1e-9), f"{r['min_multiplier']:.6f}") for r in rows])
    sol_rows = [f"| {METHODS[r['method']]} | {r['cost']:.6f} | {r['max_dq_omc']:.1e} | {below(r['max_dq_single'], 1e-9)} |" for r in rows]
    unstable = shooting.unstable_study()
    write_csv(out / 'shoot_unstable.csv', ('steps', 'lambda_T', 'dx_dU1', 'exp_lambda_T', 'cond_single_hessian', 'rel_error_single', 'rel_error_multiple', 'dx_per_segment'),
              [(r['steps'], f"{r['lam_t']:g}", sci(r['sens'], 3), sci(r['exp_lam_t'], 3), cond_text(r['cond']), mag(r['err_single']), mag(r['err_multiple']), sci(r['seg_sens'], 3)) for r in unstable])
    unstable_rows = [f"| {r['lam_t']:g} | {sci(r['sens'])} | {cond_text(r['cond'])} | {mag(r['err_single'])} | {mag(r['err_multiple'])} | {r['seg_sens']:.1f} |" for r in unstable]
    floor = lambda v: math.log10(max(v, 1e-16))
    svgplot.line_chart(
        out / 'shoot_unstable.svg',
        [{'name': 'single shooting', 'x': [r['lam_t'] for r in unstable], 'y': [floor(r['err_single']) for r in unstable], 'color': '#c1121f', 'dash': '7 4'},
         {'name': 'multiple shooting (8 segments)', 'x': [r['lam_t'] for r in unstable], 'y': [floor(r['err_multiple']) for r in unstable], 'color': '#1f6fb2'}],
        title='Error of shooting solutions of an unstable system against lambda times the horizon',
        desc='log10 of the relative difference from the direct collocation solution for x prime equal x plus u, against lambda T = 5, 10, 20 and 40. Single shooting loses all digits at lambda T = 20 and beyond; multiple shooting with 8 segments stays near 1e-12 or below.',
        x_label='lambda T (growth exponent over the horizon)', y_label='log10 of relative error (floored at 1e-16)')
    first = rows[0]
    return {'shoot_size_rows': size_rows, 'shoot_sol_rows': sol_rows, 'shoot_unstable_rows': unstable_rows, 'shoot_active': str(info['active']), 'shoot_free': str(info['free']),
            'shoot_cost': f"{first['cost']:.6f}", 'shoot_omc_cost': f"{info['omc_cost']:.6f}", 'shoot_optimum': f"{info['optimum']:.6f}",
            'shoot_min_nu': f"{min(r['min_multiplier'] for r in rows):.4f}", 'shoot_flops_ratio': f"{rows[0]['flops'] / rows[2]['flops']:.0f}",
            'shoot_sens_ratio': f"{unstable[-1]['sens'] / unstable[-1]['exp_lam_t']:.2f}"}


def build(out):
    out = Path(out)
    values = {}
    for part in (adjoint_part, sobol_part, shooting_part):
        values.update(part(out))
    (out / 'README.md').write_text('\n'.join([
        '# data/optimization-l2b', '',
        'Results of the second set of L2 pages of the optimization deep dive (L2-3 forward sensitivity and adjoint, L2-4 Sobol indices, L2-7 shooting and collocation), standard library Python only.', '',
        '- How: `python3 src/Python/figures/fig_optimization_l2b.py` (about 10 seconds). Code: src/Python/optimization/adjoint.py, sobol.py and shooting.py.',
        '- Random numbers: only sobol.py uses them, as `random.Random(seed).random()` (seeds 140 and up). The sequence of random() for an integer seed is the part of Python that is documented as stable across versions; other parts of random (gauss, shuffle) can change with the version and are not used. The values were produced with Python 3.14.7; if a version changed the sequence, the Sobol rows would differ and tests/test_optimization_experiments_l2b.py would fail until the data and the pages are rebuilt.',
        '- adj_*.csv: the 1R1C room of chapter 33 and the room of L3-4 with explicit Euler; the omc IDA numbers are read from data/optimization-om/sens_ida.csv.',
        '- sobol_*.csv: the Ishigami function (exact indices from the closed form) and the 5 parameters of the chapter 36 room of L1-2.',
        '- shoot_*.csv: the room of L3-4 solved three ways with the active set of data/optimization-l2/; the omc q is read from data/optimization-om/opt_room_q.csv.', ''
    ]), encoding='utf-8')
    return values


def CLAIMS(values):
    v = values
    claims = v['adj_steps_rows'] + v['adj_cmp_rows'] + v['adj_counts_rows'] + v['adj_disc_rows']
    claims += [v['adj_fd_forward_96'], v['adj_central_96'], v['adj_forward_96'], v['adj_adjoint'], v['adj_ratio']]
    claims += v['sobol_ish_rows'] + v['sobol_var_rows'] + v['sobol_energy_rows'] + v['sobol_dev_rows']
    claims += [v['sobol_exact_sum'], v['sobol_exact_var'], v['sobol_energy_sums'], v['sobol_dev_sums'], v['sobol_runs_main'], v['sobol_runs_rep'], v['sobol_morris_runs'], v['sobol_ish_runs_big']]
    claims += v['shoot_size_rows'] + v['shoot_sol_rows'] + v['shoot_unstable_rows']
    claims += [v['shoot_active'], v['shoot_free'], v['shoot_cost'], v['shoot_omc_cost'], v['shoot_min_nu'], v['shoot_flops_ratio']]
    seen = []
    for c in claims:
        if c not in seen:
            seen.append(c)
    return seen


if __name__ == '__main__':
    if '--rows' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for name, value in build(Path(tmp)).items():
                print(f'## {name}')
                print('\n'.join(value) if isinstance(value, list) else value)
    else:
        svgplot.main(build, TOPIC)
