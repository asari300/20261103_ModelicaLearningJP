#!/usr/bin/env python3
"""Comparison table and coverage matrix built from catalog/libraries.json (chapter 16), stdlib only.

The catalog is read only.  The cell texts come from scripts/build_catalog.py (value(), tables()), and build() asserts that the
names, their order and every compared column equal what build_catalog.py writes into catalog/libraries.md and
catalog/compatibility.md.  null stays empty: it is shown as the catalog shows it ("未確認") and counted, never filled in.
The only column that is not in the catalog is CI_RUN (was the library executed in this repository's CI?).  It is a fixed
table below, each entry with the file that proves it, and the proof is in RECORDED.
Each figure/file has its own function (matrix_figure, table_files, domain_files) so that chapter 17 added its own in the same way.
Chapter 17 (S076) reads the nine group-B records by domain word (the space-separated words of `category`): domain_values counts
how many records carry each word and how many of their five compared fields are filled; domain_files writes domain_map.csv,
domain_neighbors.csv and domain_map.svg.  The words are the catalog's own labels, not a statement of what a library models.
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
CHAPTERS = ('book/chapters/16-library-comparison.md', 'book/exercises/16-library-comparison.md',
            'book/chapters/17-other-domains.md', 'book/exercises/17-other-domains.md')

# CI evidence (the strings must be in the file): the `buildings` job (S025) and the `openmodelica` job's loadModel line.
# RUN is the run whose log has real 12.122 s, timeCompile 3.378 s and timeSimulation 0.124 s (S191; the documents used to cite 42466555449, whose log has 16.301 s, 7.62 s and 0.153 s).
RUN = '42465933711'
TIMES = ROOT / 'data/simplehouse-run-time-2026-12/ci_simplehouse_times.csv'
RECORDED = (('12 秒', 'doc/reports/STATUS.md', RUN),                           # whole SimpleHouse run (`time` real), one day
            ('3.4 s', 'src/Modelica/external/README.md', RUN),                  # compile (timeCompile)
            ('0.12 s', 'src/Modelica/external/README.md', RUN),                 # integration (timeSimulation)
            ('58 秒', 'doc/plan/rebuild.md', '44458511976'),                   # whole `buildings` job, not a t_run
            ('BUILDINGS_TAG: v12.1.0', '.github/workflows/ci.yml', 'S025'),
            ('loadModel(Modelica, {"4.1.0"})', 'src/Modelica/verify.mos', 'S104'))
# id -> text of the CI column.  Everything else is 未実行.  Buildings: Examples.SimpleHouse of v12.1.0 only.
# Modelica Standard Library: the CI models load MSL 4.1.0 (src/Modelica/verify.mos:4), no MSL-specific test.
CI_RUN = {'buildings': 'CI 実行（v12.1.0 の SimpleHouse）', 'msl': 'CI 実行（4.1.0 を読む教材のモデル）'}
NOT_RUN = '未実行'
# t_run used for the budget (s): Buildings SimpleHouse, one day, the whole `time omc ...` real of run 42465933711 (12.122 s: compile 3.4 s + integration 0.12 s + the rest of omc + library loading and checkModel). IBPSA PlugFlowPipe (2.9 s, 1000 s) and AixLib SimpleRoomOneElement (10.2 s, 1 year) are also recorded (src/Modelica/external/README.md, S107) but are other models, periods and a local machine, so they are not mixed in (S189)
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


# Chapter 17: the domain words of group B.  The three words of this book's main axis come first in the figure.
AXIS = ('熱', '流体', '制御')
TAG_EN = {'熱': 'heat', '流体': 'fluid', '制御': 'control', '電気': 'electric', '電力': 'power', '機械': 'mechanics',
          '化学': 'chemistry', '物性': 'properties', 'プロセス': 'process', '蓄電池': 'battery', '風力': 'wind',
          '水素': 'hydrogen', '燃料電池': 'fuel_cell', '車両': 'vehicle', '航空': 'aircraft', '飛行力学': 'flight_dyn',
          '最適化': 'optimization', '強化学習': 'rl', 'FMI': 'fmi', '電解': 'electrolysis'}
FIELD_COLS = ('license', 'MSL', 'tools', 'deps', 'FMI')


def tags_of(rec):
    return rec['category'].split()


def filled_of(rec):
    """How many of the five compared fields the catalog fills for this record (null is not filled)."""
    return sum(1 for f in FIELDS if rec[f] is not None)


def domain_rows(recs_b):
    """One row per domain word of group B: word, English id, is-axis, library ids, per-field filled counts.
    Order: axis words first, then by number of libraries (descending), then by first appearance in libraries.json."""
    seen = []
    for r in recs_b:
        for t in tags_of(r):
            if t not in seen:
                seen.append(t)
    missing = [t for t in seen if t not in TAG_EN]
    if missing:
        raise AssertionError(f'TAG_EN has no entry for {missing}')
    rows = []
    for t in seen:
        libs = [r for r in recs_b if t in tags_of(r)]
        rows.append({'tag': t, 'en': TAG_EN[t], 'axis': t in AXIS, 'ids': [r['id'] for r in libs], 'n': len(libs),
                     'fields': [sum(1 for r in libs if r[f] is not None) for f in FIELDS]})
    rank = {t: i for i, t in enumerate(seen)}
    rows.sort(key=lambda x: (not x['axis'], AXIS.index(x['tag']) if x['axis'] else 0, -x['n'], rank[x['tag']]))
    return rows


def neighbor_rows(recs_b):
    """(axis word, other word, library ids): words that sit in the same record as an axis word (axis-axis pairs once)."""
    out = {}
    for r in recs_b:
        tags = tags_of(r)
        for a in AXIS:
            if a not in tags:
                continue
            for o in tags:
                if o == a or (o in AXIS and AXIS.index(o) < AXIS.index(a)):
                    continue
                out.setdefault((a, o), []).append(r['id'])
    return [(a, o, ids) for (a, o), ids in sorted(out.items(), key=lambda kv: (AXIS.index(kv[0][0]), -len(kv[1]), kv[0][1]))]


def domain_values(recs_b, recs_a):
    """Numbers quoted in chapter 17: the nine group-B records, and group A only for the cross-check against chapter 16."""
    n = len(recs_b)
    cells = n * len(FIELDS)
    filled = sum(filled_of(r) for r in recs_b)
    axis_recs = [r for r in recs_b if any(t in AXIS for t in tags_of(r))]
    rest = [r for r in recs_b if r not in axis_recs]
    af, rf = sum(filled_of(r) for r in axis_recs), sum(filled_of(r) for r in rest)
    rows = {x['tag']: x for x in domain_rows(recs_b)}
    v = {'n_words': f'{len(rows)} 語',
         'b_filled': f'{filled}/{cells}', 'b_blank': f'{cells - filled}',
         'axis_libs': f'{len(axis_recs)} 件', 'axis_ids': [r['id'] for r in axis_recs],
         'axis_filled': f'{af}/{len(axis_recs) * len(FIELDS)}', 'rest_libs': f'{len(rest)} 件',
         'rest_filled': f'{rf}/{len(rest) * len(FIELDS)}',
         'zero_libs': f'{sum(1 for r in recs_b if filled_of(r) == 0)} 件',
         'zero_ids': [r['id'] for r in recs_b if filled_of(r) == 0],
         'word_fill': {t: f'{sum(rows[t]["fields"])}/{rows[t]["n"] * len(FIELDS)}' for t in AXIS},
         'field_fill': {c: f'{sum(1 for r in recs_b if r[f] is not None)}/{n}' for c, f in zip(FIELD_COLS, FIELDS)}}
    # t_run is recorded for the libraries in T_RUN only (the CI's SimpleHouse); none of them is in group B.
    known = sum(1 for r in recs_b if r['id'] in T_RUN)
    v['t_known_b'] = f'{n} 件中 {known} 件'
    # S099: MSL is one of the nine and chapter 16 says CI runs it; the other eight are not run
    ci_b = [r['id'] for r in recs_b if r['id'] in CI_RUN]
    assert ci_b == ['msl'], ci_b
    v['ci_b'] = f'{len(ci_b)}'
    v['not_run_b'] = f'{n - len(ci_b)}'
    a_filled = sum(filled_of(r) for r in recs_a)
    v['a_filled'] = f'{a_filled}/{len(recs_a) * len(FIELDS)}'
    v['all_filled'] = f'{a_filled + filled}'
    v['word_sum'] = f'{sum(sum(x["fields"]) for x in rows.values())}'
    return v


def domain_files(out, recs_b):
    """domain_map.csv (one row per domain word), domain_neighbors.csv (axis word x neighbour word) and domain_map.svg."""
    out = Path(out)
    rows = domain_rows(recs_b)
    with (out / 'domain_map.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(('word', 'id', 'axis', 'libraries', 'n') + tuple(f'filled_{c}' for c in FIELD_COLS) + ('filled', 'cells'))
        for x in rows:
            w.writerow((x['tag'], x['en'], 'yes' if x['axis'] else 'no', ';'.join(x['ids']), x['n'], *x['fields'],
                        sum(x['fields']), x['n'] * len(FIELDS)))
    with (out / 'domain_neighbors.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(('axis_word', 'neighbour_word', 'libraries'))
        for a, o, ids in neighbor_rows(recs_b):
            w.writerow((a, o, ';'.join(ids)))
    domain_figure(out, rows, len(recs_b))


def domain_figure(out, rows, n_libs):
    """Rows: domain words (ASCII ids).  Columns: n = libraries with the word, then five compared fields as 'filled/n'.
    Solid square: all filled; light square with a solid outline: some; dashed empty square: none.  Last column: circle = axis word."""
    left, top, nw, cw, rh = 100, 62, 34, 46, 22
    width = left + nw + cw * len(FIELD_COLS) + 44 + 12
    height = top + rh * len(rows) + 40
    blue, grey = '#1f6fb2', '#6b7785'
    f = svgplot.FONT
    total = sum(sum(x['fields']) for x in rows)
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">',
             f'<title>Domain words of the {n_libs} other-field libraries and how many of five catalog fields are filled</title>',
             f'<desc>Rows are the {len(rows)} domain words of the category column, heat, fluid and control first. Column n is the number of libraries with the word. Each field cell shows filled over n. Solid square: all filled. Light square: some. Dashed empty square: none. Last column: a filled circle marks the three words of this book main axis. The sum of the filled counts over all rows is {total} because a library with several words is counted once per word.</desc>',
             f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>']
    heads = ['n'] + list(FIELD_COLS) + ['axis']
    xs = [left + nw / 2] + [left + nw + cw * j + cw / 2 for j in range(len(FIELD_COLS))] + [left + nw + cw * len(FIELD_COLS) + 22]
    for h, x in zip(heads, xs):
        parts.append(f'<text x="{x}" y="{top - 12}" font-size="11" fill="#162236" text-anchor="middle" {f}>{h}</text>')
    for i, x in enumerate(rows):
        y = top + rh * i
        cy = y + rh / 2
        parts.append(f'<text x="{left - 8}" y="{cy + 4}" font-size="11" fill="#33475b" text-anchor="end" {f}>{escape(x["en"])}</text>')
        parts.append(f'<text x="{xs[0]}" y="{cy + 4}" font-size="11" fill="#162236" text-anchor="middle" {f}>{x["n"]}</text>')
        for j, k in enumerate(x['fields']):
            cx = xs[1 + j]
            box = f'x="{cx - 19}" y="{cy - 8}" width="38" height="16"'
            if k == x['n']:
                parts.append(f'<rect {box} fill="{blue}"/>')
                color = '#ffffff'
            elif k > 0:
                parts.append(f'<rect {box} fill="#cfe3f5" stroke="{blue}" stroke-width="1.5"/>')
                color = '#162236'
            else:
                parts.append(f'<rect {box} fill="#ffffff" stroke="{grey}" stroke-width="1.5" stroke-dasharray="3 2"/>')
                color = grey
            parts.append(f'<text x="{cx}" y="{cy + 4}" font-size="10" fill="{color}" text-anchor="middle" {f}>{k}/{x["n"]}</text>')
        if x['axis']:
            parts.append(f'<circle cx="{xs[-1]}" cy="{cy}" r="6" fill="{blue}"/>')
        else:
            parts.append(f'<circle cx="{xs[-1]}" cy="{cy}" r="6" fill="#ffffff" stroke="{grey}" stroke-width="1.5"/>')
    base = top + rh * len(rows)
    parts.append(f'<line x1="{left}" y1="{base + 4}" x2="{xs[-1] + 22}" y2="{base + 4}" stroke="#33475b" stroke-width="1.5"/>')
    parts.append(f'<text x="8" y="{base + 24}" font-size="11" fill="#33475b" {f}>solid: all filled, light: some, dashed: none</text>')
    parts.append('</svg>')
    data = ('\n'.join(parts) + '\n').encode('utf-8')
    if len(data) > svgplot.MAX_BYTES:
        raise ValueError(f'domain_map.svg is {len(data)} bytes')
    (out / 'domain_map.svg').write_bytes(data)


def total_s(n_runs, t_run):
    """T = N_runs * t_run in s."""
    return n_runs * t_run


def n_max(budget_s, t_run):
    """N_max = floor(T_budget / t_run)."""
    return math.floor(budget_s / t_run)


def time_records():
    """The rows of ci_simplehouse_times.csv (the `buildings` job logs of S191), by run id."""
    with TIMES.open(encoding='utf-8', newline='') as f:
        return {r['run']: r for r in csv.DictReader(f)}


def budget_values():
    """N_runs * t_run [s] for the one candidate with a recorded t_run, and the same bound solved for N_runs."""
    t = T_RUN['buildings']
    recs = time_records()
    real, omc = float(recs[RUN]['real_s']), float(recs[RUN]['timeTotal_s'])
    reals = [float(r['real_s']) for r in recs.values()]
    lo, hi = min(reals), max(reals)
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
        'omc_total': f'{omc:.2f}',                              # omc's own timeTotal
        'omc_other': f'{omc - float(recs[RUN]["timeCompile_s"]) - float(recs[RUN]["timeSimulation_s"]):.2f}',   # frontend, backend, code generation
        'outside': f'{real - omc:.2f}',                         # real minus timeTotal: start-up, library loading, checkModel
        'n_runs_read': f'{len(recs)} つの run',
        'spread': f'{lo:.1f}〜{hi:.1f} s',
        'spread_min': f'{N_EXAMPLE * lo / 60:.0f}〜{N_EXAMPLE * hi / 60:.0f} 分',
        'spread_n': f'{math.floor(BUDGET_S / hi)}〜{math.floor(BUDGET_S / lo)} 回',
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
    domain_files(out, b)
    values['domain'] = domain_values(b, a)
    values['coverage'] = f'{c["total"]} 件中 {len(T_RUN)} 件'
    return values


def CLAIMS(values):
    v = values
    return [v['table_a'], v['table_b'], v['n'], v['n_a'], v['n_b'], v['not_run'], v['ci_run'],
            *v['filled'].values(), v['expr_total'], v['total_min'], v['expr_nmax'], v['ex_total'], v['ex_min'], v['ex_nmax'], v['itemized'], v['omc_total'], v['omc_other'], v['outside'],
            v['n_runs_read'], v['spread'], v['spread_min'], v['spread_n'],
            v['coverage'], *domain_claims(v['domain'])]


def domain_claims(d):
    return [d['n_words'], d['b_filled'], d['axis_libs'], d['axis_filled'], d['rest_libs'], d['rest_filled'],
            d['zero_libs'], d['t_known_b'], d['a_filled'], d['all_filled'], d['word_sum'], *d['word_fill'].values(), *d['field_fill'].values(),
            # S099: 9 件のうち表の CI 欄が実行済みなのは MSL の 1 件、残り 8 件が未実行。文ごとに守る。
            # S118: 欄は CI_RUN の固定表で、実際の CI（ibpsa-aixlib）はもっと多く動かす。文はその前提で書く
            f"この表の CI 欄は MSL の {d['ci_b']} 件だけが実行済みで、{d['not_run_b']} 件は未実行",
            'CI 欄は MSL 以外が未実行']


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
