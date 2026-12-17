#!/usr/bin/env python3
"""Optimization deep dive L3-6 (Python libraries, run) and L3-15 (own implementations against the libraries), S163.

The inputs are the CSVs in data/optimization-libs-run/ written by src/Modelica/optimization-experiments/refresh_optimization_libs.py, which was run on
the local machine in a throw-away venv (SciPy, SALib, Optuna, pydoe, pymoo, scikit-optimize; versions in provenance.json).
This module never imports those libraries and never runs them: it copies the CSVs, draws one figure, writes README.md and the table rows
that the two pages contain verbatim.

    python3 src/Python/figures/fig_optimization_libs.py --rows      # print the table rows of the pages
"""
import csv
import json
import shutil
import statistics
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
TOPIC = 'optimization-libs-run'
SOURCE = ROOT / 'data' / TOPIC
CHAPTERS = ('book/deep-dive/optimization/l3-6-py-libs.md', 'book/deep-dive/optimization/l3-15-libs-run.md')
STATUS_JA = {'same': '一致', 'differs': '違う', 'extra': '足りない記述', 'new': '記述なし'}
ITEM_JA = {
    'qmc.Sobol(scramble=False) first point': 'SciPy の `qmc.Sobol(scramble=False)` の最初の点',
    'random-number keyword of the solvers': 'SciPy の乱数の引数',
    'sobol.sample with N=1000': 'SALib の `sobol.sample` に N=1000',
    'morris.analyze keywords': 'SALib の `morris.analyze` の引数',
    'import name of pyDOE 1.8.0': 'pyDOE 1.8.0 の import の名前',
    'lhs keywords': 'pyDOE の `lhs` の引数',
    'GPSampler runs after pip install optuna': 'Optuna の `GPSampler` を動かす',
    'NSGA2 PM prob (per individual), prob_var': 'pymoo の NSGA2 の PM の `prob`・`prob_var`',
    'NSGA2 eliminate_duplicates': 'pymoo の NSGA2 の重複の除去',
}
OBSERVED_JA = {'0, 0': '0, 0（単位立方体の角）', 'rng and seed': '`rng` と `seed`', 'UserWarning (power of 2)': 'UserWarning（2 のべき）', 'scaled, seed': '`scaled`・`seed`',
               'pydoe': '`pydoe`（小文字）', 'criterion, iterations, random_state, correlation_matrix, seed': '`random_state`・`correlation_matrix` もある',
               'ModuleNotFoundError: No module named \'torch\'': '`torch` が無いと ModuleNotFoundError', '0.9, None': '0.9, なし（`min(0.5, 1/n_var)`）',
               'DefaultDuplicateElimination': '既定で除去する'}
DOC_JA = {'not stated': '書いていない', 'pyDOE': '`pyDOE`', 'criterion, iterations, seed': '`criterion`・`iterations`・`seed`'}
METHOD_JA = {
    'own nsga2.py': '自作 `nsga2.py`', 'stored in L2-8 (own)': '記録済みの値（自作）',
}


def read_csv(name, root=SOURCE):
    with (Path(root) / name).open(newline='') as f:
        return list(csv.DictReader(f))


def f1(v):
    return f'{float(v):.1f}'


# --- the table rows --------------------------------------------------------------------------------------------------

def install_rows(root=SOURCE):
    top = {r['package'].lower(): r for r in read_csv('install.csv', root) if r['top_level'] == 'yes'}
    rows = []
    for name in ('scipy', 'SALib', 'optuna', 'pydoe', 'pymoo', 'scikit-optimize'):
        r = top[name.lower()]
        rows.append(f"| {r['package']} | {r['version']} | {int(r['installed_kb']) / 1024:.1f} |")
    return rows


def defaults_rows(root=SOURCE):
    rows = []
    for r in read_csv('defaults_check.csv', root):
        if r['status'] != 'same':
            rows.append(f"| {r['library']} | {ITEM_JA[r['item']]} | {DOC_JA.get(r['page_said'], r['page_said'])} | {OBSERVED_JA.get(r['observed'], r['observed'])} | {STATUS_JA[r['status']]} |")
    return rows


def ident_rows(root=SOURCE):
    rows = []
    for r in read_csv('ident_runs.csv', root):
        own = f"{r['own_evaluations']}（{r['own_counterpart']}）" if r['own_evaluations'] else '（対応なし）'
        jac = r['jacobian_evaluations'] or '-'
        rows.append(f"| {r['solver']} の {r['call']} | {r['coordinates']} | {r['start']} | {r['evaluations']} | {jac} | {r['G_w_per_k']} | {r['C_j_per_k']} | {own} |")
    return rows


def path_rows(root=SOURCE):
    return [f"| {r['case']} | {r['own_evaluations']} | {r['scipy_evaluations']} | {r['identical_evaluations']} | {r['first_difference']} |" for r in read_csv('nm_path.csv', root)]


def noise_summary(root=SOURCE):
    rows = read_csv('ident_noise.csv', root)
    out = {}
    out['own'] = (min(int(r['own_gauss_newton_iterations']) for r in rows), max(int(r['own_gauss_newton_iterations']) for r in rows))
    for m in ('lm', 'trf'):
        n = [int(r[f'{m}_nfev']) for r in rows]
        out[m] = (min(n), max(n), max(float(r[f'{m}_rel_diff_G']) for r in rows), max(float(r[f'{m}_rel_diff_C']) for r in rows))
    return out


def noise_rows(root=SOURCE):
    s = noise_summary(root)
    return [f"| 自作の Gauss–Newton 法 | {s['own'][0]}〜{s['own'][1]} | （基準） | （基準） |",
            f"| `least_squares` の `lm` | {s['lm'][0]}〜{s['lm'][1]} | {s['lm'][2]:.0e} | {s['lm'][3]:.0e} |",
            f"| `least_squares` の `trf` | {s['trf'][0]}〜{s['trf'][1]} | {s['trf'][2]:.0e} | {s['trf'][3]:.0e} |"]


def global_rows(root=SOURCE):
    rows = []
    for name in ('global_2d.csv', 'global_5d.csv', 'global_other.csv'):
        for r in read_csv(name, root):
            solver = r['solver'].replace('differential_evolution', '`differential_evolution`').replace('dual_annealing', '`dual_annealing`').replace('shgo', '`shgo`')
            if r['se_percent']:
                span = f"{r['success_percent']} ± {r['se_percent']}（ブロック {r['block_min_percent']}〜{r['block_max_percent']}）"
            else:
                span = r['success_percent']
            own = f"{r['own_success_percent']}（{r['own_median_evaluations']}）" if r['own_success_percent'] else '-'
            rows.append(f"| {solver} | {r['dimension']} | {r['trials']} | {span} | {r['median_evaluations']} | {own} |")
    return rows


def sobol_rows(root=SOURCE):
    rows = []
    for r in read_csv('sobol_ishigami.csv', root):
        own = f"{r['own_model_runs']} 回、{r['own_rms_error']}、{r['own_sd_S1_x1']}" if r['own_n'] else '-'
        rows.append(f"| {r['N']}（{'第 2 次あり' if r['second_order'].startswith('with ') else '第 2 次なし'}） | {r['model_runs']} | {r['salib_rms_error']} | {r['salib_sd_S1_x1']} | {own} |")
    return rows


def formula_rows(root=SOURCE):
    return [f"| {r['N']} | {r['salib_S1_x1']} | {r['own_formula_S1_x1_raw_Y']} | {r['max_abs_diff_S1_raw_Y']} | {r['max_abs_diff_S1_standardised_Y']} | {r['max_abs_diff_ST_raw_Y']} |"
            for r in read_csv('sobol_formula.csv', root)]


def morris_rows(root=SOURCE):
    out = {'energy': '電力量', 'deviation': '偏差'}
    return [f"| {r['parameter']} | {out[r['output']]} | {r['own_median_mu_star']}（{r['own_min']}〜{r['own_max']}） | {r['salib_median_mu_star']}（{r['salib_min']}〜{r['salib_max']}） |"
            for r in read_csv('morris_room.csv', root)]


def rank_rows(root=SOURCE):
    out = {'energy': '電力量', 'deviation': '偏差'}
    return [f"| {out[r['output']]} | {'自作' if r['implementation'] == 'own' else 'SALib'} | {r['most_frequent_largest_mu_star']} | {r['seeds_of_20']} |" for r in read_csv('morris_rank.csv', root)]


def budget_rows(root=SOURCE):
    rows = []
    for name in ('budget_optuna.csv', 'budget_skopt.csv'):
        groups = {}
        for r in read_csv(name, root):
            groups.setdefault((r['problem'], r['method'], r['seeds']), {})[r['evaluations']] = f"{r['median_gap']}（{r['min_gap']}〜{r['max_gap']}）"
        for (problem, method, seeds), v in groups.items():
            method = method.replace(' (stored, L2-6)', '（記録済みの値）').replace('own ', '自作の ').replace(', same 4 seeds', '（同じ 4 つの種）').replace(' (L2-6)', '')
            rows.append(f"| {'部屋' if problem == 'room' else 'Rastrigin'} | {method} | {seeds} | {v['9']} | {v['16']} | {v['36']} |")
    return rows


def nsga_rows(root=SOURCE):
    rows = []
    for r in read_csv('nsga_hv.csv', root):
        name = METHOD_JA.get(r['implementation'], r['implementation'])
        final = f"{r['final_hv_share_median']}（{r['final_hv_share_min']}〜{r['final_hv_share_max']}）"
        arch = f"{r['archive_hv_share_median']}" + (f"（{r['archive_hv_share_min']}〜{r['archive_hv_share_max']}）" if r['archive_hv_share_min'] else '')
        rows.append(f"| {name} | {r['population']} | {final} | {arch} | {r['final_front_size_median'] or '-'} |")
    return rows


def lhs_rows(root=SOURCE):
    return [f"| {r['design']} | {r['strata_hit_of_16_mean']} | {r['strata_hit_min']} | {r['centered_discrepancy_mean']} |" for r in read_csv('lhs_designs.csv', root)]


def all_rows(root=SOURCE):
    return {'install': install_rows(root), 'defaults': defaults_rows(root), 'ident': ident_rows(root), 'path': path_rows(root), 'noise': noise_rows(root), 'global': global_rows(root),
            'sobol': sobol_rows(root), 'formula': formula_rows(root), 'morris': morris_rows(root), 'rank': rank_rows(root), 'budget': budget_rows(root), 'nsga': nsga_rows(root), 'lhs': lhs_rows(root)}


def de_series(root=SOURCE):
    own = {int(r['budget']): float(r['success_percent']) for r in read_csv('../optimization/global_study.csv', root) if r['method'] == 'DE pop 20' and r['dimension'] == '2' and r['budget']}
    lib = {}
    for r in read_csv('global_2d.csv', root):
        if 'budget' in r['solver']:
            lib[int(r['solver'].rsplit(' ', 1)[1])] = float(r['success_percent'])
    xs = sorted(lib)
    return xs, [own[x] for x in xs], [lib[x] for x in xs]


def build(out):
    out = Path(out)
    root = SOURCE
    prov = json.loads((root / 'provenance.json').read_text(encoding='utf-8'))
    for path in sorted(root.glob('*.csv')) + [root / 'provenance.json']:
        if path.parent != out:
            shutil.copyfile(path, out / path.name)
    rows = all_rows(root)
    # the facts the pages rest on
    path = read_csv('nm_path.csv', root)
    assert all(r['first_difference'] == 'none' for r in path), 'the Nelder-Mead paths must agree until the own run stops'
    s = noise_summary(root)
    assert s['lm'][2] < 1e-6 and s['trf'][2] < 1e-6, 'least_squares and Gauss-Newton must reach the same optimum'
    formula = read_csv('sobol_formula.csv', root)
    assert all(float(r['max_abs_diff_S1_standardised_Y']) < 1e-12 for r in formula), 'SALib standardises Y before the estimators'
    assert float(formula[0]['max_abs_diff_S1_raw_Y']) > 0.01
    assert any(r['item'].startswith('GPSampler runs') and 'torch' in r['observed'] for r in read_csv('defaults_check.csv', root))
    xs, own, lib = de_series(root)
    svgplot.line_chart(out / 'de_success.svg',
                       [{'name': 'own rand/1/bin', 'x': xs, 'y': own, 'color': '#1f6fb2'}, {'name': 'SciPy rand1bin, same settings', 'x': xs, 'y': lib, 'color': '#c1121f', 'dash': '7 4'}],
                       title='Rastrigin 2 variables: success against the evaluation budget',
                       desc=f'Success rate in percent over 200 seeds of differential evolution with 20 members, F 0.5 and CR 0.9, against the budget of 200, 500 and 1000 evaluations. Own: {own[0]}, {own[1]}, {own[2]} percent. SciPy with the same settings: {lib[0]}, {lib[1]}, {lib[2]} percent.',
                       x_label='evaluations', y_label='success (percent)', x_min=0, x_max=1100, y_min=0, y_max=100)
    (out / 'README.md').write_text('\n'.join([
        '# data/optimization-libs-run', '',
        'Results of running SciPy, SALib, Optuna, pydoe, pymoo and scikit-optimize on the problems of the optimization deep dive, next to the own standard-library implementations (L3-6, L3-15).', '',
        f'- Run on {prov["date"]} on the local machine (not CI), Python {prov["python"]}, numpy {prov["numpy"]}; versions: '
        + ', '.join(f'{k} {v}' for k, v in prov['versions'].items()) + '.',
        f'- How: `{prov["command"]}` in a throw-away venv outside the repository, built from requirements-optlibs.txt with `--only-binary=:all: --require-hashes` ({prov["install"]["wheels"]} wheels, {prov["install"]["seconds"]} s, '
        f'{prov["install"]["venv_mb_before"]} to {prov["install"]["venv_mb_after"]} MB). The venv was deleted afterwards. Nothing here is imported by a test or by CI.',
        '- One thread (OMP/OpenBLAS/MKL = 1, workers=1), no database (Optuna in memory), one experiment at a time; before each one the script waits for idle CPU of 40 percent and 2000 MB available.',
        '- Seeds: the own runs use the seeds of the earlier pages (33 + k, 129 + k, 140 + r, 142 + k); the libraries get the same integers, but their random-number generators differ, so a match of the numbers is statistical, not exact.',
        '- ident_runs.csv, nm_path.csv, ident_noise.csv: room of chapter 33 (L1-3 to L1-5). global_*.csv: Rastrigin (L1-6). sobol_*.csv, morris_*.csv: Ishigami and the room of L1-2 (L2-4). budget_*.csv: L2-6. nsga_hv.csv: L2-8. lhs_designs.csv: L1-1. defaults_check.csv: what L3-6 said against what the installed versions do.',
        '- install.csv: installed size of every distribution of the venv (from the files of its RECORD).',
        '- provenance.json also keeps the minimum available memory and the run time of each experiment of the last run; those change from run to run.',
        '- The figure and the table rows of the pages come from src/Python/figures/fig_optimization_libs.py, which imports none of the libraries.', ''
    ]), encoding='utf-8')
    return {'rows': rows, 'date': prov['date']}


def CLAIMS(values):
    return [line for lines in values['rows'].values() for line in lines]


if __name__ == '__main__':
    if '--rows' in sys.argv:
        for name, lines in all_rows().items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
    else:
        build(SOURCE)
