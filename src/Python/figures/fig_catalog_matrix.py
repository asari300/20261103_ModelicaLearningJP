#!/usr/bin/env python3
"""Comparison table and coverage matrix built from catalog/libraries.json (chapter 16), stdlib only.

The catalog is read only.  The cell texts come from scripts/build_catalog.py (value(), tables()), and build() asserts that the
names, their order and every compared column equal what build_catalog.py writes into catalog/libraries.md and
catalog/compatibility.md.  null stays empty: it is shown as the catalog shows it ("未確認") and counted, never filled in.
The only column that is not in the catalog is CI_RUN (was the library executed in this repository's CI?).  It is a fixed
table below, each entry with the file that proves it, and the proof is in RECORDED.
Each figure/file has its own function (matrix_figure, table_files) so that chapter 17 can add one in the same way.
This is arithmetic on the catalog and on recorded CI times; no Modelica is run here.
"""
import csv
import json
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_catalog as bc  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'catalog-matrix'
CHAPTERS = ('book/chapters/16-library-comparison.md', 'book/exercises/16-library-comparison.md')

# CI evidence (the strings must be in the file): the `buildings` job (S025) and the `openmodelica` job's loadModel line.
RUN = '42466555449'
RECORDED = (('12 秒', 'doc/reports/STATUS.md', RUN),                           # whole SimpleHouse run, one day
            ('3.4 s', 'src/Modelica/external/README.md', RUN),                  # compile
            ('0.12 s', 'src/Modelica/external/README.md', RUN),                 # integration
            ('58 秒', 'doc/plan/rebuild.md', '44458511976'),                   # whole `buildings` job, not a t_run
            ('BUILDINGS_TAG: v12.1.0', '.github/workflows/ci.yml', 'S025'),
            ('loadModel(Modelica, {"4.0.0"})', 'src/Modelica/verify.mos', 'S012'))
# id -> text of the CI column.  Everything else is 未実行.  Buildings: Examples.SimpleHouse of v12.1.0 only.
# Modelica Standard Library: the CI models load MSL 4.0.0 (src/Modelica/verify.mos:4), no MSL-specific test.
CI_RUN = {'buildings': 'CI 実行（v12.1.0 の SimpleHouse）', 'msl': 'CI 実行（4.0.0 を読む教材のモデル）'}
NOT_RUN = '未実行'
# t_run recorded in this repository (s): Buildings SimpleHouse, one day, whole run (compile 3.4 s + integration 0.12 s + the rest)
T_RUN = {'buildings': 12.0}
T_COMPILE, T_INTEGRATE = 3.4, 0.12
N_EXAMPLE = 50
BUDGET_S = 3600
EX_N, EX_BUDGET = 100, 1800   # exercise 16

GROUP_A = ('buildings', 'ibpsa', 'aixlib', 'clara', 'vclib', 'vclibpy')   # building / plant / refrigeration; the others are group B
HEAD = ('名前', '分野', 'ライセンス', 'MSL宣言', 'ツール', 'CI での実行')
FIELDS = ('license', 'msl_version', 'supported_tools', 'dependencies', 'fmi_support_evidence')
FIELD_SHORT = ('license', 'MSL', 'tools', 'deps', 'FMI', 'CI')


def records():
    return json.loads(bc.DATA.read_text(encoding='utf-8'))


def ci_text(rec):
    return CI_RUN.get(rec['id'], NOT_RUN)


def row(rec):
    """Cells of the chapter table, the catalog's own text (null -> 未確認 through build_catalog.value)."""
    v = bc.value
    return [v(rec['name']), v(rec['category']), v(rec['license']), v(rec['msl_version']), v(rec['supported_tools']), ci_text(rec)]


def md_table(recs):
    lines = ['| ' + ' | '.join(HEAD) + ' |', '|' + '---|' * len(HEAD)]
    lines += ['| ' + ' | '.join(row(r)) + ' |' for r in recs]
    return '\n'.join(lines) + '\n'


def split(recs):
    a = [r for r in recs if r['id'] in GROUP_A]
    b = [r for r in recs if r['id'] not in GROUP_A]
    if [r['id'] for r in a] != list(GROUP_A):
        raise AssertionError('GROUP_A must be the first records of libraries.json in this order')
    return a, b


def parse(md):
    """Rows of a markdown table written by build_catalog.tables(): list of cell lists (no header)."""
    rows = []
    for line in md.splitlines()[6:]:
        rows.append([c.strip() for c in line.strip()[1:-1].replace('\\|', '\x00').split('|')])
    return [[c.replace('\x00', '\\|') for c in r] for r in rows]


def check_against_build_catalog(recs):
    """The table must be the catalog build's output: same count, same names in the same order, same compared cells."""
    made = bc.tables(recs)
    for name, text in made.items():
        path = bc.DATA.parent / name
        if path.read_text(encoding='utf-8') != text:
            raise AssertionError(f'catalog/{name} is out of date: run python3 scripts/build_catalog.py build')
    lib, comp = parse(made['libraries.md']), parse(made['compatibility.md'])
    if not (len(lib) == len(comp) == len(recs)):
        raise AssertionError('row count differs from build_catalog.py')
    for rec, l, c in zip(recs, lib, comp):
        mine = row(rec)
        want = [l[0], l[1], l[4], c[1], c[2]]
        if mine[:5] != want or l[0] != c[0]:
            raise AssertionError(f'{rec["id"]}: {mine[:5]} differs from build_catalog.py {want}')
    return len(lib)


def counts(recs):
    """How many records have each compared field filled in (not null)."""
    out = {f: sum(1 for r in recs if r[f] is not None) for f in FIELDS}
    out['ci'] = sum(1 for r in recs if r['id'] in CI_RUN)
    out['total'] = len(recs)
    return out


def table_files(out, recs):
    """comparison_table.md (two tables) and catalog_matrix.csv (null as an empty cell)."""
    a, b = split(recs)
    text = ('# Comparison table (generated from catalog/libraries.json by fig_catalog_matrix.py)\n\n'
            '## Group A: buildings, plant, refrigeration\n\n' + md_table(a) +
            '\n## Group B: other fields\n\n' + md_table(b))
    (Path(out) / 'comparison_table.md').write_text(text, encoding='utf-8')
    with (Path(out) / 'catalog_matrix.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(('id', 'name', 'category', 'language') + FIELDS + ('ci',))
        for r in recs:
            cells = [r['id'], r['name'], r['category'], r['implementation_language']]
            for f in FIELDS:
                x = r[f]
                cells.append('' if x is None else ('; '.join(map(str, x)) if isinstance(x, list) else str(x)))
            cells.append(ci_text(r))
            w.writerow(cells)
    return text, a, b


def matrix_figure(out, recs):
    """15 libraries x 6 columns.  Square, filled = the catalog has a value; square, dashed outline = null.
    Last column: circle, filled = executed in this repository's CI; empty circle = not executed."""
    c = counts(recs)
    left, top, cw, rh = 118, 62, 44, 22
    width = left + cw * len(FIELD_SHORT) + 16
    height = top + rh * len(recs) + 62
    blue, teal, grey = '#1f6fb2', '#2a9d8f', '#6b7785'
    f = svgplot.FONT
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">',
             '<title>Catalog fields filled in and CI execution, 15 libraries</title>',
             f'<desc>Rows are the 15 libraries of catalog/libraries.json in file order. Filled square: the catalog has a value. Dashed empty square: the value is null (not confirmed). Last column: filled circle means executed in CI, empty circle means not executed. Filled counts out of {c["total"]}: license {c["license"]}, MSL {c["msl_version"]}, tools {c["supported_tools"]}, dependencies {c["dependencies"]}, FMI evidence {c["fmi_support_evidence"]}, CI {c["ci"]}.</desc>',
             f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>']
    for j, name in enumerate(FIELD_SHORT):
        parts.append(f'<text x="{left + cw * j + cw / 2}" y="{top - 12}" font-size="11" fill="#162236" text-anchor="middle" {f}>{escape(name)}</text>')
    for i, r in enumerate(recs):
        y = top + rh * i
        parts.append(f'<text x="{left - 8}" y="{y + rh / 2 + 4}" font-size="11" fill="#33475b" text-anchor="end" {f}>{escape(r["id"])}</text>')
        for j, fld in enumerate(FIELDS):
            cx, cy = left + cw * j + cw / 2, y + rh / 2
            if r[fld] is not None:
                parts.append(f'<rect x="{cx - 7}" y="{cy - 7}" width="14" height="14" fill="{blue}"/>')
            else:
                parts.append(f'<rect x="{cx - 7}" y="{cy - 7}" width="14" height="14" fill="#ffffff" stroke="{grey}" stroke-width="1.5" stroke-dasharray="3 2"/>')
        cx, cy = left + cw * len(FIELDS) + cw / 2, y + rh / 2
        if r['id'] in CI_RUN:
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="7" fill="{teal}"/>')
        else:
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="7" fill="#ffffff" stroke="{grey}" stroke-width="1.5"/>')
    base = top + rh * len(recs)
    parts.append(f'<line x1="{left}" y1="{base + 4}" x2="{left + cw * len(FIELD_SHORT)}" y2="{base + 4}" stroke="#33475b" stroke-width="1.5"/>')
    totals = [c[x] for x in FIELDS] + [c['ci']]
    for j, n in enumerate(totals):
        parts.append(f'<text x="{left + cw * j + cw / 2}" y="{base + 22}" font-size="12" fill="#162236" text-anchor="middle" {f}>{n}/{c["total"]}</text>')
    parts.append(f'<text x="{left - 8}" y="{base + 22}" font-size="11" fill="#33475b" text-anchor="end" {f}>filled</text>')
    parts.append(f'<text x="8" y="{base + 46}" font-size="11" fill="#33475b" {f}>square: catalog value (dashed: null), circle: CI run</text>')
    parts.append('</svg>')
    data = ('\n'.join(parts) + '\n').encode('utf-8')
    if len(data) > svgplot.MAX_BYTES:
        raise ValueError(f'matrix.svg is {len(data)} bytes')
    (Path(out) / 'matrix.svg').write_bytes(data)


def total_s(n_runs, t_run):
    """T = N_runs * t_run in s."""
    return n_runs * t_run


def n_max(budget_s, t_run):
    """N_max = floor(T_budget / t_run)."""
    return math.floor(budget_s / t_run)


def budget_values():
    """N_runs * t_run [s] for the one candidate with a recorded t_run, and the same bound solved for N_runs."""
    t = T_RUN['buildings']
    total = total_s(N_EXAMPLE, t)
    itemized = T_COMPILE + T_INTEGRATE
    return {
        'expr_total': f'{N_EXAMPLE} × {t:.0f} s = {total:.0f} s',
        'total_min': f'{total / 60:.0f} 分',
        'expr_nmax': f'floor({BUDGET_S} / {t:.0f}) = {n_max(BUDGET_S, t)}',
        'ex_total': f'{EX_N} × {t:.0f} s = {total_s(EX_N, t):.0f} s',
        'ex_min': f'{total_s(EX_N, t) / 60:.0f} 分',
        'ex_nmax': f'floor({EX_BUDGET} / {t:.0f}) = {n_max(EX_BUDGET, t)}',
        'itemized': f'{itemized:.2f}',
        'rest': f'{t - itemized:.2f}',
        'rest_share': f'{(t - itemized) / t * 100:.0f} %',
        'with_trun': f'{len(T_RUN)} 件',
    }


def build(out):
    out = Path(out)
    recs = records()
    n = check_against_build_catalog(recs)
    text, a, b = table_files(out, recs)
    matrix_figure(out, recs)
    c = counts(recs)
    values = {'n': f'{n} 件', 'n_a': f'{len(a)} 件', 'n_b': f'{len(b)} 件', 'text': text,
              'table_a': md_table(a), 'table_b': md_table(b),
              'filled': {k: f'{c[k]}/{c["total"]}' for k in c if k != 'total'},
              'null': {k: f'{c["total"] - c[k]}' for k in FIELDS},
              'not_run': f'{c["total"] - c["ci"]} 件', 'ci_run': f'{c["ci"]} 件'}
    values.update(budget_values())
    values['coverage'] = f'{c["total"]} 件中 {len(T_RUN)} 件'
    return values


def CLAIMS(values):
    v = values
    return [v['table_a'], v['table_b'], v['n'], v['n_a'], v['n_b'], v['not_run'], v['ci_run'],
            *v['filled'].values(), v['expr_total'], v['total_min'], v['expr_nmax'], v['ex_total'], v['ex_min'], v['ex_nmax'], v['itemized'], v['rest'],
            v['coverage']]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
