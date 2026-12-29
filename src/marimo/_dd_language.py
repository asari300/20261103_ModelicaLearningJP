"""Modelica 言語と道具の掘り下げ資料のノートブック（dd_language_*.py）が共有する部品（S249）。marimo を import しない。

- omc を呼ぶのは src/Python/language/omc_run.py の run_language_model だけ。ここは、それをノートとテストの形に束ねる（実験の注釈を読む・診断の文を標準出力に出す・記録と照合する）。
- 正しいモデルも、壊したモデル（翻訳・検査が失敗するのが正しい結果）も同じ関数で動かす。失敗は例外にならず、`ok` が偽になり、診断の文と式・変数の数が返る。
- 照合は `Check`（何の量が、記録いくつ、今いくつ、許容いくつ）。STRICT（CI の openmodelica ジョブ）のとき、合わなければ `require` が全部の失敗を並べて落とす。
- **版が違っても落ちない形**（手元は 1.28.0-dev.beta.2、CI は 1.27.2）: モデルの experiment に StopTime・Tolerance・Interval を書き、method は run_language_model が必ず渡す
  （版の既定に任せない）。照合は、式と変数の数、定常の解析解（直線）、N 個の ODE の厳密解との差、連続の解析解との最大誤差で行い、手元の数字の末尾の桁には合わせない。
  許容は、experiment の Tolerance の SAFETY 倍（SAFETY = 1000。手元の測定は Tolerance の 10 倍ほどだった）。診断の文面は版で違うので、STRICT では文面でなく
  「結果が出ない」と式・変数の数だけを見て、文は LANG-DIAG の行として CI のログに残す。
- 後の書き手の使い方: share と model を決め、`run_language_model('<持ち分>', '<モデル>', mods='N=8')` で動かす。`mods` は派生クラス（`model W = M(N=8);`）。
  `compare_*` は持ち分ごとの関数を `arrays_*` の形でこの下に足す（正しいモデルは記録の数字、壊したモデルは式と変数の数）。
"""
import csv
import json
import re
import sys
from collections import namedtuple

import _common as common
from _dd_solver import AMBER, BLUE, GREEN, RED, chart, fmt  # noqa: F401

ROOT = common.ROOT
STRICT = common.STRICT
if str(ROOT / 'src/Python/language') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src/Python/language'))

import arrays as A  # noqa: E402
import omc_run as O  # noqa: E402

METHOD = 'dassl'       # 実行の method。どの版でも受け付け、1.27.2 の既定でもある。1.28.0-dev は deprecated の警告を出すが動く
SAFETY = 1000          # 許容 = Tolerance の何倍まで


# --- 1. 記録・実験の注釈 -------------------------------------------------------------------------------------------------

def data_dir(share):
    return ROOT / 'data' / f'language-{share}'


def read_rows(share, name):
    with (data_dir(share) / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def read_json(share, name):
    return json.loads((data_dir(share) / name).read_text(encoding='utf-8'))


def provenance(share):
    return read_json(share, 'provenance.json')


def experiment_of(share, model):
    """モデルの experiment 注釈 → {'start': , 'stop': , 'tolerance': , 'interval': }（.mo から読む）。"""
    text = (O.EXPERIMENTS / share / f'{model}.mo').read_text(encoding='utf-8')
    m = re.search(r'experiment\(([^)]*)\)', text)
    if not m:
        raise ValueError(f'{model}.mo に experiment 注釈が無い')
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in m.group(1).split(','))}
    return {'start': kv['StartTime'], 'stop': kv['StopTime'], 'tolerance': kv['Tolerance'], 'interval': kv['Interval']}


def tolerance_of(share, model):
    """照合の許容（この量の差が、これ以下なら合っている）。"""
    return SAFETY * experiment_of(share, model)['tolerance']


# --- 2. omc の実行（正しいモデルも壊したモデルも） ---------------------------------------------------------------------------

def run_language_model(share, model, mods='', simulate=True, flags=''):
    """src/Modelica/language-experiments/<share>/<model>.mo を omc で検査し（simulate なら実行もし）、結果を返す。

    experiment の注釈の値と、METHOD を、必ず明示して渡す。診断の文は `LANG-DIAG|<model>|<行>` の形で標準出力にも出す（CI のログから拾う）。
    omc が無ければ FileNotFoundError（STRICT のノートは落とす）。返り値は omc_run.run_language_model と同じ辞書。
    """
    if simulate:
        e = experiment_of(share, model)
        kw = {'stop_time': e['stop'], 'tolerance': e['tolerance'], 'intervals': int(round((e['stop'] - e['start']) / e['interval']))}
    else:
        kw = {}
    run = O.run_language_model(share, model, mods=mods, simulate=simulate, method=METHOD, flags=flags, **kw)
    say(run)
    return run


TAIL = 40            # 結果が出なかったときに出す、omc の標準出力の末尾の行数


def label_of(run):
    return run['model'] + (f'({run["mods"]})' if run['mods'] else '')


def say(run):
    label = label_of(run)
    lines = (run['check_text'] + '\n' + run['diag']).splitlines()
    if run.get('simulate') and run.get('result') is None:
        # 頼んだ実行の結果が無いとき（CI の 1.27.2 で、診断が空のまま結果が出なかった。S252）: simulate の messages と、標準出力の末尾と標準エラーも出す
        lines += ['--- simulate messages ---', *run.get('sim_messages', '').splitlines(),
                  f'--- omc stdout (last {TAIL} lines) ---', *run.get('omc_stdout', '').splitlines()[-TAIL:],
                  '--- omc stderr ---', *run.get('omc_stderr', '').splitlines()[-TAIL:],
                  '--- build log ---', *run.get('build_log', '').splitlines()[-TAIL:]]
    print(f'LANG-DIAG|{label}|omc {run["omc"]}')
    for line in lines:
        if line.strip():
            # 'Error:' は、手元のブラウザの検査（marimo_browser_check.py）がサーバーのログの例外として数える。診断の語は残し、コロンだけ外す
            print(f'LANG-DIAG|{label}|{line.rstrip().replace("Error:", "Error -")}')


def result_of(run, out):
    """正しいモデルの結果。無ければ、落ちる Check を out に足して None を返す（例外にせず、残りのモデルも動かして診断をログに残す）。"""
    if run['result'] is not None:
        return run['result']
    text = (run.get('diag') or run.get('sim_messages') or run.get('check_text') or '').strip()
    first = (text.splitlines() or ['診断は空'])[0]
    out.append(Check(f'{label_of(run)} は結果が出なかった（診断の先頭: {first}）', 1.0, 0.0, 0.0, False))
    return None


# --- 3. 照合（何の量が、記録いくつ、今いくつ、許容いくつ） -----------------------------------------------------------------

Check = namedtuple('Check', 'name record now tol ok')


def compare(name, record, now, tol):
    """|今 - 記録| <= tol のとき ok。record・now は数。"""
    return Check(name, record, now, tol, abs(now - record) <= tol)


def at_most(name, now, bound):
    """now <= bound のとき ok（記録でなく、厳密に決まる量との差を許容と比べる）。"""
    return Check(name, 0.0, now, bound, now <= bound)


def describe(c):
    return f'{c.name}: 記録 {c.record:.6g}、今 {c.now:.6g}、許容 {c.tol:.3g}、' + ('合っている' if c.ok else f'**差 {abs(c.now - c.record):.3g} が許容を超えた**')


def failures(checks):
    return [c for c in checks if not c.ok]


def require(checks, strict=None):
    """STRICT のとき、合わなかった照合を全部並べて AssertionError。STRICT でなければ何もしない。返り値は照合の数と失敗の数。"""
    strict = STRICT if strict is None else strict
    bad = failures(checks)
    if bad and strict:
        raise AssertionError(f'{len(bad)} / {len(checks)} 件が合わない:\n' + '\n'.join(describe(c) for c in bad))
    return len(checks), len(bad)


# --- 4. arrays（L1-1）: 記録の照合（omc なし） ---------------------------------------------------------------------------------

ARRAYS = 'arrays'


def arrays_record_checks():
    """記録（手元の omc の結果）が、厳密に決まる量と合っているか。omc を使わない（core の試験とノートの「ページの数字との照合」）。"""
    tol = tolerance_of(ARRAYS, 'WallDirect')
    out = []
    for r in read_rows(ARRAYS, 'counts.csv'):
        out.append(compare(f"{r['model']} N={r['N']} の式の数", float(r['predicted_equations']), float(r['equations']), 0))
        out.append(compare(f"{r['model']} N={r['N']} の変数の数", float(r['predicted_variables']), float(r['variables']), 0))
    for r in read_rows(ARRAYS, 'errors.csv'):
        n = int(r['N'])
        out.append(compare(f'N={n} の連続の解析解との最大誤差', A.space_error(n), float(r['max_error_vs_continuum']), tol))
        out.append(at_most(f'N={n} の ODE の厳密解との最大差', float(r['max_diff_vs_ode_exact']), tol))
    out += [at_most(f"定常 N={r['N']} の直線との最大誤差", float(r['max_error_vs_line']), tol) for r in read_rows(ARRAYS, 'steady.csv')]
    out += [at_most('2 通りの書き方の最大差', float(r['max_diff_all_rows']), tol) for r in read_rows(ARRAYS, 'styles.csv')]
    return out


def arrays_orders(errors):
    """{N: 連続の解析解との最大誤差} → N を 2 倍にしたときの次数 {N（細かい方）: 次数}。"""
    ns = sorted(errors)
    return {b: A.order(errors[a], errors[b]) for a, b in zip(ns, ns[1:])}


# --- 5. arrays（L1-1）: 今の omc で動かした結果の照合（STRICT で使う） -------------------------------------------------------------

BROKEN = {
    # モデル: (式の数, 変数の数)。N = 8 の実行。None は検査が失敗する（式の数を数える前に止まる）
    'BrokenIndexOverrun': None,
    'BrokenMissingEq': (7, 8),
    'BrokenExtraEq': (9, 8),
    'BrokenRangeMinus': None,
}


def arrays_live_counts(sizes=A.SIZES):
    """checkModel の式と変数の数が、N から予想した数と記録に合うか（シミュレーションなし）。"""
    rec = {(r['model'], int(r['N'])): r for r in read_rows(ARRAYS, 'counts.csv')}
    out = []
    for model, style in (('WallDirect', 'direct'), ('WallFaceFlux', 'faceflux')):
        for n in sizes:
            c = run_language_model(ARRAYS, model, mods=f'N={n}', simulate=False)['check']
            eq, var = A.predicted_counts(style, n)
            out += [compare(f'{model} N={n} の式の数', eq, float(c['equations'] or -1), 0), compare(f'{model} N={n} の変数の数', var, float(c['variables'] or -1), 0)]
            out.append(compare(f'{model} N={n} の式の数（記録）', float(rec[(model, n)]['equations']), float(c['equations'] or -1), 0))
    return out


def arrays_live_transient(sizes=A.SIZES):
    """過渡応答: ODE の厳密解との最大差が許容以下で、連続の解析解との最大誤差が記録に合う。N を 2 倍にしたときの次数は 1.8〜2.2。"""
    tol = tolerance_of(ARRAYS, 'WallDirect')
    rec = {int(r['N']): r for r in read_rows(ARRAYS, 'errors.csv')}
    out, space = [], {}
    for n in sizes:
        result = result_of(run_language_model(ARRAYS, 'WallDirect', mods=f'N={n}'), out)
        if result is None:
            continue
        e = A.errors(result)
        space[n] = e['space']
        out.append(at_most(f'N={n} の ODE の厳密解との最大差（ソルバーの誤差）', e['solver'], tol))
        out.append(compare(f'N={n} の連続の解析解との最大誤差（記録）', float(rec[n]['max_error_vs_continuum']), e['space'], tol))
        out.append(compare(f'N={n} の連続の解析解との最大誤差（ODE の厳密解から）', A.space_error(n), e['space'], tol))
    for n, order in arrays_orders(space).items():
        if n >= 8:
            out.append(Check(f'N={n} の次数（1.8〜2.2 のとき ok）', 2.0, order, 0.2, 1.8 <= order <= 2.2))
    return out


def arrays_live_steady_and_styles():
    tol = tolerance_of(ARRAYS, 'WallSteady')
    out = []
    for n in (4, 8, 32):
        result = result_of(run_language_model(ARRAYS, 'WallSteady', mods=f'N={n}'), out)
        if result is not None:
            out.append(at_most(f'定常 N={n} の直線との最大誤差', A.steady_error(result), tol))
    d = result_of(run_language_model(ARRAYS, 'WallDirect', mods='N=8'), out)
    f = result_of(run_language_model(ARRAYS, 'WallFaceFlux', mods='N=8'), out)
    if d is not None and f is not None:
        worst = max(abs(a - b) for i in range(1, 9) for a, b in zip(d[f'T[{i}]'], f[f'T[{i}]']))
        out.append(at_most('N=8 の 2 通りの書き方の最大差', worst, tolerance_of(ARRAYS, 'WallDirect')))
    return out


def arrays_live_arrayops():
    """fill・sum・for 方程式・algorithm の for・範囲。値は厳密（整数と 0.5 の倍数）。"""
    out = []
    ops = result_of(run_language_model(ARRAYS, 'ArrayOps'), out)
    probe = result_of(run_language_model(ARRAYS, 'RangeProbe'), out)
    last = {k: v[-1] for k, v in {**(ops or {}), **(probe or {})}.items()}
    expect = {'dotLoop': 7.5, 'dotSum': 7.5, 'z[3]': 1.5, 'y[5]': 2.5, 'nFill': 5, 'nA': 4, 'lastA': 4, 'nB': 5, 'firstB': 0}
    return out + [compare(f'{k}（N = 5）', want, last[k], 0) for k, want in expect.items() if k in last]


# 元の RangeProbe（式 5 本、範囲の式に直接添字や size）は、CI の 1.27.2 でビルドに失敗した（run 51850642662。S253）。原因の式は【未確認】。
# 元の式を 1 本ずつ分けたモデル（RangeSubscriptLast・RangeSubscriptFirst）は、1.27.2 でも 1.28.0-dev でも結果が出た（run 52427415134）。
# 次の run で原因を絞るため、size の 2 本（RangeSizeA・RangeSizeB）と、元の 5 本のまま（RangeProbeOriginal）を足した。
# STRICT は要求しない。結果が出たときだけ値を照合し、出なかったときは落とさず、ビルドのログを LANG-DIAG に残す。BROKEN は「どの版でも結果が出ない」モデル
VERSION_DEPENDENT = {'RangeSubscriptLast': {'lastA': 4}, 'RangeSubscriptFirst': {'firstB': 0}, 'RangeSizeA': {'nA': 4}, 'RangeSizeB': {'nB': 5},
                     'RangeProbeOriginal': {'nFill': 5, 'nA': 4, 'lastA': 4, 'nB': 5, 'firstB': 0}}


def arrays_live_version_dependent():
    out = []
    for model, expect in VERSION_DEPENDENT.items():
        run = run_language_model(ARRAYS, model)
        if run['result'] is None:
            out.append(Check(f'{model} は、この版では結果が出なかった（ビルドのログは LANG-DIAG）', 0.0, 0.0, 0.0, True))
        else:
            last = {k: v[-1] for k, v in run['result'].items()}
            out += [compare(f'{model} の {k}（この版で結果が出たとき）', want, last[k], 0) for k, want in expect.items()]
    return out


def arrays_live_broken():
    """壊したモデル: 結果が出ない。式と変数の数が読めれば、数も（版で文面が違うので、文は見ない）。"""
    out = []
    for model, counts in BROKEN.items():
        run = run_language_model(ARRAYS, model)
        out.append(Check(f'{model} は結果を出さない', 0.0, 1.0 if run['result'] is not None else 0.0, 0.0, run['result'] is None and not run['ok']))
        c = run['check']
        if counts is not None and c['equations'] is not None:
            out.append(compare(f'{model} の式の数', float(counts[0]), float(c['equations']), 0))
            out.append(compare(f'{model} の変数の数', float(counts[1]), float(c['variables']), 0))
    one = run_language_model(ARRAYS, 'WallDirect', mods='N=1', simulate=False)      # 端のセルを別に書く形は N = 1 では書けない
    out.append(Check('WallDirect N=1 は検査が通らない', 0.0, 1.0 if one['ok'] else 0.0, 0.0, not one['ok']))
    return out


def arrays_live_all():
    return arrays_live_counts() + arrays_live_transient() + arrays_live_steady_and_styles() + arrays_live_arrayops() + arrays_live_version_dependent() + arrays_live_broken()


# --- 6. arrays（L1-1）: 対話の表と図（omc なし） --------------------------------------------------------------------------------

def arrays_profile_chart(n, t):
    """時刻 t の断面: N 個の ODE の厳密解（折れ線）と連続の解析解。"""
    xs = [A.x_cell(n, i) * 1000 for i in range(1, n + 1)]
    fine = [A.L * k / 100 for k in range(0, 101)]
    series = [{'name': 'continuum', 'x': [x * 1000 for x in fine], 'y': [A.continuum(x, t) for x in fine], 'color': BLUE},
              {'name': f'N = {n} cells', 'x': xs, 'y': A.semi_discrete(n, t), 'color': RED, 'kind': 'scatter'}]
    return chart(series, title='Temperature in the slab', desc='Cell temperatures of the N-cell model and the continuum solution of the heat equation at the chosen time.',
                 x_label='position (mm)', y_label='temperature from the right surface (K)', y_min=0, y_max=1)


def arrays_error_rows(sizes=A.SIZES):
    """N ごとの (N, 連続の解析解との最大誤差, 次数)。ODE の厳密解から（omc なし）。"""
    errs = {n: A.space_error(n) for n in sizes}
    orders = arrays_orders(errs)
    return [(n, errs[n], orders.get(n)) for n in sizes]
