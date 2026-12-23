#!/usr/bin/env python3
"""1.27.2 で作った記録（リポジトリの data/<dir>/）と、1.28.0-dev で作り直した CSV を 1 ファイルずつ比べて分類する（S196）。

使い方: python3 compare_records.py <epoch 秒> <旧の data の根> <新の data の根> <要約 CSV> <セルの差の CSV> <dir>...
- omc も外部のライブラリも呼ばない。標準ライブラリだけ
- 新の data の根は、旧の data を作業用にコピーした木（コピーのあとに書き換えられたファイル = 更新時刻が <epoch 秒> より後のものだけを「回した」と数える。ほかは not_rerun）
- 分類（ファイルごと。セルの最悪の区分）:
    same    全桁同じ（文字列が一致）
    round   丸めの範囲で同じ（数値のセルの相対差が 1e-3 以内。ページが引く 3 桁では同じ）
    number  数字が違う（整数のセルが違う、または数値のセルの相対差が 1e-3 を超える）
    behave  ふるまいが違う（文字列のセルが違う、列の構成が違う、片方にしかない行）
- 行は位置で対応づける。ただし KEYED のファイルはキーの列で対応づける（行の並びが変わっても比べられる）
- 一時フォルダの名前（/tmp/tmpXXXX）は <tmp> に直してから比べる。IGNORE の列（実行時間）は比べない
- 時系列の CSV（行数 > 300）はセルの差を書かず、要約の数字だけ書く
"""
import csv
import json
import math
import os
import re
import sys
from pathlib import Path

ROUND_REL = 1e-3
TINY = 1e-12
INT = re.compile(r'^-?\d+$')
TMP = re.compile(r'/tmp/tmp[0-9a-z_]+')
RANK = {'same': 0, 'round': 1, 'number': 2, 'behave': 3}
KEYED = {'fmu_description.csv': ('fmu', 'key'), 'me_description.csv': ('fmu', 'key'), 'omc_libs.csv': ('file',)}
IGNORE = {'best_wall_s_of_5'}


FMPY = {('solver-om', 'fmu_error.csv'), ('solver-om', 'fmu_tolerance.csv'), ('solver-om', 'fmu_flags_swap.csv'),
        ('solver-fmu-types', 'me_error.csv'), ('solver-fmu-types', 'me_events.csv'), ('solver-fmu-types', 'fmpy_solvers.csv')}


def reason(d, name):
    """回さなかったファイルの理由。"""
    if d in ('solver-borrow', 'optimization-fmi') or (d, name) in FMPY:
        return 'needs FMPy (not installed; not added)'
    if d == 'optimization-tools':
        return 'calls the GitHub API (not fetched)'
    if name == 'comparison.csv':
        return 'derived (the figure module builds it from the CSVs)'
    return 'not an omc record (Python experiment)'


def num(s):
    try:
        return float(s)
    except ValueError:
        return None


def cell_class(a, b):
    """(区分, 相対差)。"""
    a, b = TMP.sub('<tmp>', a), TMP.sub('<tmp>', b)
    if a == b:
        return 'same', 0.0
    fa, fb = num(a), num(b)
    if fa is None or fb is None:
        return 'behave', None
    if INT.match(a) and INT.match(b):
        return 'number', abs(fa - fb) / max(abs(fa), abs(fb), 1.0)
    if math.isnan(fa) or math.isnan(fb) or math.isinf(fa) or math.isinf(fb):
        return 'behave', None
    diff, scale = abs(fa - fb), max(abs(fa), abs(fb))
    if diff == 0 or (scale <= TINY and diff <= TINY):
        return 'round', 0.0
    rel = diff / scale
    return ('round' if rel <= ROUND_REL else 'number'), rel


def read(path):
    with Path(path).open(newline='') as f:
        return list(csv.reader(f))


def align(name, a, b):
    """[(行の名前, 旧の行 or None, 新の行 or None)]。"""
    head = a[0]
    if name in KEYED:
        idx = [head.index(c) for c in KEYED[name]]
        key = lambda r: tuple(r[i] for i in idx)  # noqa: E731
        old, new = {key(r): r for r in a[1:]}, {key(r): r for r in b[1:]}
        keys = list(old) + [k for k in new if k not in old]
        return [('/'.join(k), old.get(k), new.get(k)) for k in keys]
    n = max(len(a), len(b))
    return [('/'.join((a[i] if i < len(a) else b[i])[:3]), a[i] if i < len(a) else None, b[i] if i < len(b) else None) for i in range(1, n)]


def compare_file(name, old, new):
    """(区分, 統計の辞書, セルの差のリスト)。"""
    a, b = read(old), read(new)
    stats = {'rows_old': len(a) - 1, 'rows_new': len(b) - 1, 'n_round': 0, 'n_number': 0, 'n_behave': 0, 'max_rel': 0.0}
    cells = []
    if not a or not b or a[0] != b[0]:
        return 'behave', {**stats, 'note': 'header differs'}, cells
    head = a[0]
    worst = 'same'
    for label, x, y in align(name, a, b):
        if x is None or y is None:
            stats['n_behave'] += 1
            worst = 'behave'
            cells.append((label, '(row)', 'present' if x else 'absent', 'present' if y else 'absent', 'behave', ''))
            continue
        for j, col in enumerate(head):
            if col in IGNORE:
                continue
            cls, rel = cell_class(x[j] if j < len(x) else '', y[j] if j < len(y) else '')
            if cls == 'same':
                continue
            stats[f'n_{cls}'] += 1
            if rel is not None:
                stats['max_rel'] = max(stats['max_rel'], rel)
            if RANK[cls] > RANK[worst]:
                worst = cls
            cells.append((label, col, x[j] if j < len(x) else '', y[j] if j < len(y) else '', cls, '' if rel is None else f'{rel:.3g}'))
    if len(a) != len(b):
        stats['note'] = 'row count differs'
    return worst, stats, cells


def main(argv):
    marker, old_root, new_root, out_summary, out_cells, *dirs = argv
    marker = float(marker)
    old_root, new_root = Path(old_root), Path(new_root)
    summary, cell_rows = [], []
    for d in dirs:
        prov = old_root / d / 'provenance.json'
        omc = json.loads(prov.read_text()).get('omc', '') if prov.is_file() else ''
        names = sorted({p.name for p in (old_root / d).glob('*.csv')} | {p.name for p in (new_root / d).glob('*.csv')})
        for name in names:
            o, n = old_root / d / name, new_root / d / name
            if not n.is_file() or os.stat(n).st_mtime <= marker:
                summary.append((d, name, 'not_rerun', '', '', '', '', '', '', reason(d, name), omc))
                continue
            if not o.is_file():
                summary.append((d, name, 'behave', '', '', '', '', '', '', 'no old file', omc))
                continue
            cls, st, cells = compare_file(name, o, n)
            summary.append((d, name, cls, st['rows_old'], st['rows_new'], st['n_round'], st['n_number'], st['n_behave'],
                            f'{st["max_rel"]:.3g}', st.get('note', ''), omc))
            if st['rows_old'] <= 300:
                cell_rows += [(d, name, label, col, x, y, c, rel) for label, col, x, y, c, rel in cells if c in ('number', 'behave')]
    with Path(out_summary).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('dir', 'file', 'class', 'rows_old', 'rows_new', 'cells_round', 'cells_number', 'cells_behave', 'max_rel_diff', 'note', 'old_omc'))
        w.writerows(summary)
    with Path(out_cells).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('dir', 'file', 'row', 'column', 'v1_27_2', 'v1_28_0_dev', 'class', 'rel_diff'))
        w.writerows(cell_rows)
    counts = {}
    for r in summary:
        counts[r[2]] = counts.get(r[2], 0) + 1
    print(counts)


if __name__ == '__main__':
    main(sys.argv[1:])
