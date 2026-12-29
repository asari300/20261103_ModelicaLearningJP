"""Modelica 言語と道具の掘り下げ資料のノートブック（dd_language_*.py）が共有する部品（S249）。marimo を import しない。

- omc を呼ぶのは src/Python/language/omc_run.py の run_language_model だけ。ここは、それをノートとテストの形に束ねる（実験の注釈を読む・診断の文を標準出力に出す・記録と照合する）。
- 正しいモデルも、壊したモデル（翻訳・検査が失敗するのが正しい結果）も同じ関数で動かす。失敗は例外にならず、`ok` が偽になり、診断の文と式・変数の数が返る。
- 照合は `Check`（何の量が、記録いくつ、今いくつ、許容いくつ）。STRICT（CI の openmodelica ジョブ）のとき、合わなければ `require` が全部の失敗を並べて落とす。
- **版が違っても落ちない形**（手元は 1.28.0-dev.beta.2、CI は 1.27.2）: モデルの experiment に StopTime・Tolerance・Interval を書き、method は run_language_model が必ず渡す
  （版の既定に任せない）。照合は、式と変数の数、定常の解析解（直線）、N 個の ODE の厳密解との差、連続の解析解との最大誤差で行い、手元の数字の末尾の桁には合わせない。
  許容は、experiment の Tolerance の SAFETY 倍（SAFETY = 1000）。
  手元の測定が Tolerance の何倍だったかは持ち分で違う（最大誤差 ÷ Tolerance。S287 が記録から計算した）: arrays の壁（L1-1）0.8〜8 倍、L2-10 の応答 7.9〜28 倍、
  放射の室 250〜768 倍、L2-12 の 4 通り 37〜214 倍。「10 倍ほど」は arrays の壁と応答に当たり、放射の室と L2-12 には当たらない。診断の文面は版で違うので、STRICT では文面でなく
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
    text = (O.EXPERIMENTS / share / f'{model.split(".")[0]}.mo').read_text(encoding='utf-8')
    if '.' in model:        # パッケージ 1 つを 1 ファイルに書く形（names、S257）: ファイルの最初の名前がファイル、最後の名前が動かすクラス。そのクラスの本体の注釈を読む
        last = model.rsplit('.', 1)[1]
        body = re.search(rf'\b(?:model|block|record)\s+{last}\b.*?\bend\s+{last}\s*;', text, re.S)
        text = body.group(0) if body else text
    m = re.search(r'experiment\(([^)]*)\)', text)
    if not m:
        raise ValueError(f'{model}.mo に experiment 注釈が無い')
    kv = {k.strip(): float(v) for k, v in (p.split('=') for p in m.group(1).split(','))}
    return {'start': kv['StartTime'], 'stop': kv['StopTime'], 'tolerance': kv['Tolerance'], 'interval': kv['Interval']}


def tolerance_of(share, model):
    """照合の許容（この量の差が、これ以下なら合っている）。"""
    return SAFETY * experiment_of(share, model)['tolerance']


# --- 2. omc の実行（正しいモデルも壊したモデルも） ---------------------------------------------------------------------------

def run_language_model(share, model, mods='', simulate=True, flags='', options=''):
    """src/Modelica/language-experiments/<share>/<model>.mo を omc で検査し（simulate なら実行もし）、結果を返す。

    experiment の注釈の値と、METHOD を、必ず明示して渡す。診断の文は `LANG-DIAG|<model>|<行>` の形で標準出力にも出す（CI のログから拾う）。
    omc が無ければ FileNotFoundError（STRICT のノートは落とす）。返り値は omc_run.run_language_model と同じ辞書。
    """
    if simulate:
        e = experiment_of(share, model)
        kw = {'stop_time': e['stop'], 'tolerance': e['tolerance'], 'intervals': int(round((e['stop'] - e['start']) / e['interval']))}
    else:
        kw = {}
    if options:         # -d= の旗（コンパイルの段。S270）。無いときは渡さない
        kw['options'] = options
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
    if run.get('result') is not None:
        print(f'LANG-DIAG|{label}|columns: {columns_of(run["result"])}')      # 結果の csv に出る変数は版で違う（S258）。次の run のログから読む
    for line in lines:
        if line.strip():
            # 'Error:' は、手元のブラウザの検査（marimo_browser_check.py）がサーバーのログの例外として数える。診断の語は残し、コロンだけ外す
            print(f'LANG-DIAG|{label}|{line.rstrip().replace("Error:", "Error -")}')


COLUMNS_SHOWN = 30      # LANG-DIAG の columns の行と、列が無いときの失敗の文に出す列の名前の数


def columns_of(result):
    names = list(result)
    return ', '.join(names[:COLUMNS_SHOWN]) + (f', …（全部で {len(names)} 個）' if len(names) > COLUMNS_SHOWN else '')


def need_columns(run, names, out):
    """結果に names の列が全部あるか。無ければ、落ちる Check を 1 つ out に足して False（KeyError にしない。1.27.2 の csv は 1.28.0-dev より列が少ないことがある）。"""
    missing = [n for n in names if n not in run['result']]
    if missing:
        out.append(Check(f'{label_of(run)} の結果に {", ".join(missing)} の列が無い（この版の csv に在る列: {columns_of(run["result"])}）', 1.0, 0.0, 0.0, False))
    return not missing


def last_values(run, names, out, optional=False):
    """結果の列 names の、最後の値の辞書（列が在るものだけ）。無い列は、optional なら落とさず記録だけ（値は見ない）、そうでなければ落ちる Check を足す。"""
    res = run['result']
    for n in names:
        if n in res:
            continue
        if optional:
            out.append(Check(f'{label_of(run)} の {n} の列が無い（この版の csv には出ない。値は見ない。在る列: {columns_of(res)}）', 0.0, 0.0, 0.0, True))
        else:
            need_columns(run, [n], out)
    return {n: res[n][-1] for n in names if n in res}


def guarded(name, fn):
    """fn() の照合の一覧。予想外の例外（列の無さ以外）で止まったら、落ちる Check 1 つにして、残りの節は動かす（S258。1 回の run で全部の原因を読むため）。"""
    try:
        return fn()
    except FileNotFoundError:
        raise
    except Exception as e:      # noqa: BLE001
        return [Check(f'{name} は例外で止まった（{type(e).__name__}: {e}）', 1.0, 0.0, 0.0, False)]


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
    # S259: 結果が出たのに列が無いときは、黙って飛ばさず落ちる Check にする（CI の 1.27.2 の csv には、この 9 つの列が全部あった。run 52441958705）
    missing = [k for k in expect if k not in last] if ops is not None and probe is not None else []
    if missing:
        out.append(Check(f'ArrayOps・RangeProbe の結果に {", ".join(missing)} の列が無い', 1.0, 0.0, 0.0, False))
    return out + [compare(f'{k}（N = 5）', want, last[k], 0) for k, want in expect.items() if k in last]


# 元の RangeProbe（式 5 本、範囲の式に直接添字や size）は、CI の 1.27.2 でビルドに失敗した（run 51850642662。S253）。
# 原因は確定した（S259、run 52441958705）: size((1:N) .- 1, 1)（配列の式に直接 size を掛ける）の 1 本。checkModel は通るが、生成された C が宣言の無い
# 関数 add_alloc_integer_array_scalar を呼び、clang が止まる（RangeSizeB・RangeProbeOriginal）。RangeSizeA・RangeSubscriptLast・RangeSubscriptFirst は 1.27.2 でも結果が出た。
# 1.28.0-dev.beta.2 では 5 つとも結果が出る。STRICT は要求しない。結果が出たときだけ値を照合し、出なかったときは落とさず、ビルドのログを LANG-DIAG に残す。
# BROKEN は「どの版でも結果が出ない」モデル。この形が 1.27.2 で通る版に上がっても、落とさない扱いは変えない。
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


# --- arrays（S255: L1-2・L2-1） ---

def _counts_record_checks(file):
    return [c for r in read_rows(ARRAYS, file) for c in (compare(f"{r['model']} {r['mods']} の式の数".replace('  ', ' '), float(r['predicted_equations']), float(r['equations']), 0),
                                                         compare(f"{r['model']} {r['mods']} の変数の数".replace('  ', ' '), float(r['predicted_variables']), float(r['variables']), 0))]


def cells_of(n):
    return [f'T[{i}]' for i in range(1, n + 1)]


def _values(file):
    return {r['name']: r['value'] for r in read_rows(ARRAYS, file)}


# 厳密に決まる値（整数と、表の和）。名前は記録の l12_values.csv・l21_values.csv の行と同じ
L12_VALUES = {'NodeRecord a.T': 10.0, 'NodeRecord a.q': 280.0, 'EnumProbe idx': 2, 'EnumProbe back': 3, 'EnumProbe earlier': 1, 'EnumProbe isWood': 0, 'EnumProbe kSel': 0.8, 'EnumProbe kSum': 2.32}
L21_VALUES = {'SliceProbe col[1]': 1.4, 'SliceProbe col[2]': 0.8, 'SliceProbe col[3]': 0.12, 'SliceProbe row[1]': 0.8, 'SliceProbe row[2]': 1800, 'SliceProbe sCol': 2.32,
              'SliceProbe sTail': 0.92, 'SliceProbe nRows': 3, 'SliceProbe nCols': 2, 'SizeInferred total': 4.64, 'SizeInferred b[1]': 2.8, 'SizeInferred b[2]': 1.6, 'SizeInferred b[3]': 0.24}
# CI の 1.27.2（run 52441958705）の結果の csv に列が在ったもの。必須（無ければ落ちる）。無かったもの（col・row・tail）は、在れば値を見る（S259）
L21_REQUIRED = {'SliceProbe': ('sCol', 'sTail', 'nRows', 'nCols'), 'SizeInferred': ('b[1]', 'b[2]', 'b[3]', 'total')}
TOL_L12 = 1e-9      # 整数・表の値の許容（0.8・2.32 などの浮動小数点の丸め）


def arrays_l12_record_checks():
    """L1-2 の記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。"""
    tol = tolerance_of(ARRAYS, 'LayerTable')
    out = _counts_record_checks('l12_counts.csv')
    out += [at_most(f"{r['material']} の厳密解との最大誤差", float(r['max_error_vs_exact']), tol) for r in read_rows(ARRAYS, 'l12_layers.csv')]
    out += [compare(f"{r['material']} の時定数", A.layer_tau(r['material']), float(r['tau_s']), 0.1) for r in read_rows(ARRAYS, 'l12_layers.csv')]
    out += [at_most('LayerTable と LayerFlat の最大差', float(r['max_diff_all_rows']), tol) for r in read_rows(ARRAYS, 'l12_styles.csv')]
    v = _values('l12_values.csv')
    out += [compare(k, want, float(v[k]), TOL_L12) for k, want in L12_VALUES.items()]
    return out


def arrays_l21_record_checks():
    """L2-1 の記録が、厳密に決まる量と合っているか。omc を使わない。"""
    tol = tolerance_of(ARRAYS, 'WallSlice')
    out = _counts_record_checks('l21_counts.csv')
    out += [at_most(f"{r['pair']}（N={r['N']}）の最大差", float(r['max_diff_all_rows']), tol) for r in read_rows(ARRAYS, 'l21_walls.csv')]
    out += [at_most(f"{r['withGain']} の室温の厳密解との最大誤差", float(r['max_error_vs_exact']), tol) for r in read_rows(ARRAYS, 'l21_cond.csv')]
    v = _values('l21_values.csv')
    out += [compare(k, want, float(v[k]), TOL_L12) for k, want in L21_VALUES.items()]
    ov = {r['flag']: r for r in read_rows(ARRAYS, 'l21_override.csv')}
    out += [compare('-override=N=16 のあとの T の列の数（大きさは変わらない）', 8, float(ov['-override=N=16']['T_columns_in_result']), 0),
            at_most('-override=Tleft=2 の T と 2 倍の元の T の最大差', float(ov['-override=Tleft=2']['max_abs_T_minus_2_T_base_all_rows']), tol)]
    return out


BROKEN_L12 = {'BrokenRecordHalf': (1, 2), 'BrokenEnumIndex': None, 'BrokenEnumCompare': None}
BROKEN_L21 = {'BrokenSliceSize': ('', None), 'BrokenVarSize': ('', None), 'BrokenIfVarying': ('', None), 'BrokenCondRef': ('withGain=false', None)}


def _broken_checks(model, mods, counts):
    run = run_language_model(ARRAYS, model, mods=mods)
    out = [Check(f'{model} {mods} は結果を出さない', 0.0, 1.0 if run['result'] is not None else 0.0, 0.0, run['result'] is None and not run['ok'])]
    c = run['check']
    if counts is not None and c['equations'] is not None:
        out += [compare(f'{model} の式の数', float(counts[0]), float(c['equations']), 0), compare(f'{model} の変数の数', float(counts[1]), float(c['variables']), 0)]
    return out


def arrays_l12_live_all():
    tol = tolerance_of(ARRAYS, 'LayerTable')
    out = []
    runs = {m: run_language_model(ARRAYS, m) for m in ('LayerTable', 'LayerFlat', 'NodeRecord', 'EnumProbe')}
    for model, n in (('LayerTable', 3), ('LayerFlat', 3), ('NodeRecord', 2), ('EnumProbe', 6)):
        c = runs[model]['check']
        out += [compare(f'{model} の式の数', n, float(c['equations'] or -1), 0), compare(f'{model} の変数の数', n, float(c['variables'] or -1), 0)]
    table, flat = (result_of(runs[m], out) for m in ('LayerTable', 'LayerFlat'))
    if table is not None and need_columns(runs['LayerTable'], [f'T[Material.{m}]' for m in A.LAYERS], out):
        out += [at_most(f'{m} の厳密解との最大誤差（全部の行）', e, tol) for m, e in A.layer_errors(table).items()]
        if flat is not None and need_columns(runs['LayerFlat'], ['TC', 'TB', 'TW'], out):
            out.append(at_most('LayerTable と LayerFlat の最大差（全部の行・全部の層）', A.layer_flat_diff(table, flat), tol))
    if result_of(runs['NodeRecord'], out) is not None:
        want = A.midpoint(1.4, 0.1, 20, 0)
        node = last_values(runs['NodeRecord'], ['a.T', 'a.q'], out)
        out += [compare(f'NodeRecord {k}', want[k[-1]], v, TOL_L12 if k == 'a.T' else 1e-6) for k, v in node.items()]
    if result_of(runs['EnumProbe'], out) is not None:
        # idx・back・earlier・isWood・kSum は CI の 1.27.2 の csv に在った（run 52441958705）ので必須。kSel（= k[m]、パラメータの要素そのまま）は 1.27.2 の csv に列が無かった（原因は【未確認】）ので、在れば見る
        enum = {**last_values(runs['EnumProbe'], ['idx', 'back', 'earlier', 'isWood', 'kSum'], out), **last_values(runs['EnumProbe'], ['kSel'], out, optional=True)}
        out += [compare(f'EnumProbe {k}', L12_VALUES[f'EnumProbe {k}'], v, TOL_L12) for k, v in enum.items()]
    for model, counts in BROKEN_L12.items():
        out += _broken_checks(model, '', counts)
    return out


# 版で結果が出たり出なかったり、値が変わるかもしれない形（STRICT は要求しない。結果が出たときだけ値を照合する）
def arrays_l12_version_dependent():
    run = run_language_model(ARRAYS, 'TypeMinViolated')
    if run['result'] is None:
        return [Check('TypeMinViolated は、この版では結果が出なかった（診断は LANG-DIAG）', 0.0, 0.0, 0.0, True)]
    out = []
    return out + [compare(f'TypeMinViolated {k}（この版で結果が出たとき）', -1.4, v, TOL_L12) for k, v in last_values(run, ['y'], out, optional=True).items()]


def arrays_l21_live_all():
    tol = tolerance_of(ARRAYS, 'WallSlice')
    out = []
    direct_run = run_language_model(ARRAYS, 'WallDirect', mods='N=8')
    direct = result_of(direct_run, out)
    if direct is not None and not need_columns(direct_run, cells_of(8), out):
        direct = None
    for n in (2, 8):
        run = run_language_model(ARRAYS, 'WallSlice', mods=f'N={n}')
        out += [compare(f'WallSlice N={n} の式の数', n, float(run['check']['equations'] or -1), 0), compare(f'WallSlice N={n} の変数の数', n, float(run['check']['variables'] or -1), 0)]
        res = result_of(run, out)
        if res is not None and n == 8 and need_columns(run, cells_of(n), out):
            out.append(at_most('WallSlice N=8 の ODE の厳密解との最大差', A.errors(res)['solver'], tol))
            if direct is not None:
                out.append(at_most('WallSlice と WallDirect（N=8）の最大差', A.max_diff_cells(res, direct, 8), tol))
    for n in (1, 4, 8):
        run = run_language_model(ARRAYS, 'WallIfN', mods=f'N={n}')
        out += [compare(f'WallIfN N={n} の式の数', n, float(run['check']['equations'] or -1), 0), compare(f'WallIfN N={n} の変数の数', n, float(run['check']['variables'] or -1), 0)]
        res = result_of(run, out)
        if res is None or not need_columns(run, cells_of(n), out):
            continue
        if n == 1:
            out.append(at_most('WallIfN N=1 の厳密解との最大誤差', max(abs(v - A.single_cell_exact(t)) for t, v in zip(res['time'], res['T[1]'])), tol))
        if n == 8 and direct is not None:
            out.append(at_most('WallIfN と WallDirect（N=8）の最大差', A.max_diff_cells(res, direct, 8), tol))
    for gain, count in ((True, 11), (False, 9)):
        run = run_language_model(ARRAYS, 'CondLoad', mods=f'withGain={str(gain).lower()}')
        out += [compare(f'CondLoad withGain={gain} の式の数', count, float(run['check']['equations'] or -1), 0), compare(f'CondLoad withGain={gain} の変数の数', count, float(run['check']['variables'] or -1), 0)]
        res = result_of(run, out)
        if res is not None and need_columns(run, ['room.T'], out):
            out.append(at_most(f'CondLoad withGain={gain} の厳密解との最大誤差（全部の行）', A.cond_max_error(res, gain), tol))
    for model in ('SliceProbe', 'SizeInferred'):
        # 1.27.2 の csv（run 52441958705）に列が在ったもの（L21_REQUIRED）は必須。パラメータの要素・スライスにそのまま等しい変数（col・row・tail）は列が無かったので、在れば値を見る
        run = run_language_model(ARRAYS, model)
        if result_of(run, out) is not None:
            names = {k: k.split(' ', 1)[1] for k in L21_VALUES if k.startswith(model)}
            need = [n for n in names.values() if n in L21_REQUIRED[model]]
            last = {**last_values(run, need, out), **last_values(run, [n for n in names.values() if n not in need], out, optional=True)}
            out += [compare(k, want, last[names[k]], TOL_L12) for k, want in L21_VALUES.items() if k in names and names[k] in last]
    for model, (mods, counts) in BROKEN_L21.items():
        out += _broken_checks(model, mods, counts)
    return out


def arrays_l21_version_dependent():
    out = []
    run = run_language_model(ARRAYS, 'SliceEnd')
    if run['result'] is None:
        out.append(Check('SliceEnd は、この版では結果が出なかった（診断は LANG-DIAG）', 0.0, 0.0, 0.0, True))
    else:
        last = last_values(run, ['lastRho', 'tail[1]', 'tail[2]', 'shifted[2]'], out, optional=True)
        out += [compare(f'SliceEnd {k}', want, last[k], TOL_L12) for k, want in (('lastRho', 500.0), ('tail[1]', 0.8), ('tail[2]', 0.12), ('shifted[2]', 0.8)) if k in last]
    tol = tolerance_of(ARRAYS, 'WallSlice')
    base = run_language_model(ARRAYS, 'WallSlice')['result']
    for flag in ('-override=N=16', '-override=Tleft=2'):
        run = run_language_model(ARRAYS, 'WallSlice', flags=flag)
        if run['result'] is None or base is None:
            out.append(Check(f'WallSlice {flag} は、この版では結果が出なかった（診断は LANG-DIAG）', 0.0, 0.0, 0.0, True))
        elif flag.endswith('N=16'):
            out.append(compare(f'WallSlice {flag} のあとの T の列の数', 8, float(sum(1 for k in run['result'] if re.fullmatch(r'T\[\d+\]', k))), 0))
        elif not all(c in run['result'] and c in base for c in cells_of(8)):
            out.append(Check(f'WallSlice {flag} の結果に T の列が無かった（この版の csv に在る列: {columns_of(run["result"])}。値は見ない）', 0.0, 0.0, 0.0, True))
        else:
            out.append(at_most(f'WallSlice {flag} の T と 2 倍の元の T の最大差', max(abs(run['result'][f'T[{i}]'][j] - 2 * base[f'T[{i}]'][j]) for i in range(1, 9) for j in range(len(base['time']))), tol))
    return out


# --- arrays（S263: L2-2 関数の規則） ---

# STRICT が要求するのは、状態（der を持つ変数）の応答と、結果が出ないこと（壊したモデル）。関数の戻り値をそのまま束縛した変数や、パラメータだけから決まる変数は、
# CI の 1.27.2 の csv に列が出ないことがあるので、読まない（S258）。配列を返す関数・ベクトル化の呼び出し・関数を微分させる形・record の書き換えは、版で分かれうるので別に分ける
L22_GOOD_COUNTS = {'FnWallG': 2, 'FnDefaults': 3, 'FnInterp': 1}            # 式の数 = 変数の数。FnRecord は、式の数え方が版で違いうるのでライブでは数えない（記録では 6）
L22_BROKEN = ('BrokenFnType',)      # 型の不一致（Real の引数に String）。どの版でも確実に止まる形だけを要求する
# 規則の違反を omc が検査して止める形は、版で見逃すことがある（S257 の final の置換が 1.27.2 で通った）。結果が出なければ落とさず、出たら記録する
L22_BROKEN_VERSION = ('BrokenFnEq', 'BrokenFnInput', 'BrokenFnArgs', 'BrokenFnSlot', 'BrokenFnDer', 'BrokenFnWhen', 'BrokenFnTime')
L22_HOLD = {'FnHoldSmooth': A.hold_smooth, 'FnHoldRamp': A.hold_ramp, 'FnHoldNoDer': A.hold_ramp, 'FnHoldInterp': A.hold_table, 'FnHoldExtDer': A.hold_erf}
L22_OBSERVED = ('FnUnset', 'WarnFnImpure')
# 手元の版（1.28.0-dev）が止めるモデル。ほかの版は止めずに、誤った値を出すことがある（S269: CI の 1.27.2 は FnHoldExt を止めず、Q が厳密解から最大 112 W ずれた）。
# 結果が出ても値を必須にしない。値は LANG-DIAG に出して記録するだけにする
L22_LOCAL_STOP = ('FnHoldExt',)


def arrays_l22_record_checks():
    """L2-2 の記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。"""
    tol = tolerance_of(ARRAYS, 'FnWallG')
    out = [c for r in read_rows(ARRAYS, 'l22_counts.csv') for c in (compare(f"{r['model']} の式の数", float(r['predicted_equations']), float(r['equations']), 0), compare(f"{r['model']} の変数の数", float(r['predicted_variables']), float(r['variables']), 0))]
    out += [at_most(f"{r['model']} の {r['quantity']} の厳密解との最大誤差", float(r['max_error_vs_exact_all_rows']), tol) for r in read_rows(ARRAYS, 'l22_errors.csv') if r['model'] != 'FnRecordCopy']
    out += [at_most(f"{r['model']} の T の最大誤差・Q の最大誤差", max(float(r['max_T_error']), float(r['max_Q_error'])), tol) for r in read_rows(ARRAYS, 'l22_hold.csv') if r['produced_result'] == 'yes']
    out += [at_most(f"FnInline と FnDefaults の {r['column']} の最大差", float(r['max_diff_all_rows']), tol) for r in read_rows(ARRAYS, 'l22_inline.csv')]
    v = _values('l22_values.csv')
    g1, c1 = A.layer_gc('Concrete', 0.5)
    g0, c0 = A.layer_gc('Concrete', 1.0)
    out += [compare('FnRecordOut Gt（半分の厚さのコンダクタンス）', g1, float(v['FnRecordOut Gt']), 1e-6), compare('FnRecordOut Ct', c1, float(v['FnRecordOut Ct']), 1e-3),
            compare('FnRecordCopy Gt（手元の版で、書き換えが効かなかった値 = 元の G）', g0, float(v['FnRecordCopy Gt']), 1e-6), compare('FnRecordCopy Ct', c0, float(v['FnRecordCopy Ct']), 1e-3)]
    out += [compare(f'FnArrayOut R[{i + 1}]', d / k, float(v[f'FnArrayOut R[{i + 1}]']), 1e-8) for i, (d, k) in enumerate(zip(A.FN_D3, A.FN_K3))]
    return out


def _l22_note(name):
    return Check(name, 0.0, 0.0, 0.0, True)


def arrays_l22_live_all():
    """STRICT: 状態の応答（厳密解との最大誤差）と、壊したモデルの「結果が出ない」。"""
    tol = tolerance_of(ARRAYS, 'FnWallG')
    out = []
    runs = {m: run_language_model(ARRAYS, m) for m in ('FnWallG', 'FnRecord', 'FnDefaults', 'FnInterp')}
    for model, n in L22_GOOD_COUNTS.items():
        c = runs[model]['check']
        out += [compare(f'{model} の式の数', n, float(c['equations'] or -1), 0), compare(f'{model} の変数の数', n, float(c['variables'] or -1), 0)]
    for model, cols, errors in (('FnWallG', ['T3', 'T2'], A.fn_wall_errors), ('FnRecord', ['T', 'Tt'], A.fn_record_errors), ('FnDefaults', ['pDefault', 'pNamed', 'pFull'], A.fn_defaults_errors)):
        res = result_of(runs[model], out)
        if res is not None and need_columns(runs[model], cols, out):
            out += [at_most(f'{model} の {k} の厳密解との最大誤差（全部の行）', e, tol) for k, e in errors(res).items()]
    res = result_of(runs['FnInterp'], out)
    if res is not None and need_columns(runs['FnInterp'], ['T'], out):
        out.append(at_most('FnInterp の T の厳密解との最大誤差（全部の行、折れ線の厳密解）', A.fn_interp_error(res), tol))
    for model in L22_BROKEN:
        run = run_language_model(ARRAYS, model)
        out.append(Check(f'{model} は結果を出さない', 0.0, 1.0 if run['result'] is not None else 0.0, 0.0, run['result'] is None and not run['ok']))
    return out


def _l22_hold_checks(model, f, tol):
    run = run_language_model(ARRAYS, model)
    if run['result'] is None:
        return [_l22_note(f'{model} は、この版では結果が出なかった（診断は LANG-DIAG）')]
    res = run['result']
    if not all(c in res for c in ('T', 'Q')):
        return [_l22_note(f'{model} の結果に T・Q の列が無かった（この版の csv に在る列: {columns_of(res)}。値は見ない）')]
    e = A.hold_errors(res, f)
    return [at_most(f'{model} の T の厳密解との最大誤差（この版で結果が出たとき）', e['T'], tol), at_most(f'{model} の Q（= C der(T)）の厳密解との最大誤差（この版で結果が出たとき）', e['Q'], tol)]


def _l22_print_q_shape(model, res):
    """S271: how the values of Q are made. 1.27.2 gave Q min -111.111 and Q max 111.111 (= C 4 / 3600) for FnHoldExt; the set of values, the signs and a sample say more than the extremes."""
    q, t = res['Q'], res['time']
    pos, neg = sum(1 for v in q if v > 1e-9), sum(1 for v in q if v < -1e-9)
    kinds = {}
    for v in q:
        kinds[f'{abs(v):.4g}'] = kinds.get(f'{abs(v):.4g}', 0) + 1
    top = ', '.join(f'{k} x{n}' for k, n in sorted(kinds.items(), key=lambda kv: -kv[1])[:6])
    changes = [i for i in range(1, len(q)) if (q[i] > 1e-9) != (q[i - 1] > 1e-9) or (q[i] < -1e-9) != (q[i - 1] < -1e-9)]
    print(f"LANG-DIAG|{model}|Q rows: positive {pos}, negative {neg}, zero {len(q) - pos - neg}; distinct |Q| ({len(kinds)}), most frequent: {top}; sign or zero changes: {len(changes)}, first at t = {t[changes[0]] if changes else None}")
    print(f"LANG-DIAG|{model}|Q samples (time:Q, every 12th row): " + ', '.join(f'{t[i]:g}:{q[i]:.4g}' for i in range(0, len(q), 12)))
    if 'der(T)' in res:
        c = 1e5
        print(f"LANG-DIAG|{model}|max |C der(T) - Q| over the rows: {max(abs(c * d - v) for d, v in zip(res['der(T)'], q)):.6g}; der(T) min {min(res['der(T)']):.6g}, max {max(res['der(T)']):.6g}")
    dt = [(t[i + 1] - t[i]) for i in range(len(t) - 1) if t[i + 1] > t[i]]
    if dt:
        fd = [1e5 * (res['T'][i + 1] - res['T'][i]) / (t[i + 1] - t[i]) for i in range(len(t) - 1) if t[i + 1] > t[i]]
        print(f"LANG-DIAG|{model}|C dT/dt by the finite difference of the T column: min {min(fd):.6g}, max {max(fd):.6g}")


def _l22_print_record_copy(res):
    """S271: does `half := lay; half.d := lay.d / 2` take effect? Gt is the conductance of the thin layer: 28 if it does, 14 (the unchanged layer) if it does not (1.28.0-dev: 14). Not compared; the 1.27.2 value is read from the log."""
    if res is None or not all(c in res for c in ('G', 'Gt', 'Ct', 'T', 'Tt')):
        print(f"LANG-DIAG|FnRecordCopy|no value: {'no result' if res is None else 'columns ' + ', '.join(res)}")
        return
    d_last = res['T'][-1] - res['Tt'][-1]
    print(f"LANG-DIAG|FnRecordCopy|rows: {len(res['time'])}, G: {res['G'][-1]:.6g}, Gt: {res['Gt'][-1]:.6g} (28 if the change takes effect, 14 if not), Ct: {res['Ct'][-1]:.6g} (94080 or 188160), "
          f"T - Tt at the last row: {d_last:.6g}")


def _l22_observe_hold(model, f):
    """手元の版が止めるモデルの結果（ほかの版が出したとき）を、照合せずに LANG-DIAG へ出す。常に通る Check の値は CI のログに出ない。"""
    run = run_language_model(ARRAYS, model)
    res = run['result']
    if res is None:
        return [_l22_note(f'{model} は、この版では結果が出なかった（診断は LANG-DIAG）')]
    if not all(c in res for c in ('T', 'Q')):
        return [_l22_note(f'{model} の結果に T・Q の列が無かった（この版の csv に在る列: {columns_of(res)}。値は見ない）')]
    e = A.hold_errors(res, f)
    exact_q = [q for _, q in (f(t) for t in res['time']) if q is not None]
    print(f"LANG-DIAG|{model}|rows: {len(res['time'])}, max |T - exact|: {e['T']:.6g}, max |Q - exact|: {e['Q']:.6g} (rows measured {e['rows_Q']}), "
          f"Q min: {min(res['Q']):.6g}, Q max: {max(res['Q']):.6g}, exact Q min: {min(exact_q):.6g}, exact Q max: {max(exact_q):.6g}")
    _l22_print_q_shape(model, res)
    return [_l22_note(f'{model}: 結果が出た。T・Q の値は照合しない（手元の版は止めるモデル。ほかの版は止めずに誤った値を出すことがある。値は LANG-DIAG）')]


def arrays_l22_version_dependent():
    """版で結果が出たり出なかったり、値が変わりうる形。結果が出たときだけ値を照合する（出なければ落とさず、診断は LANG-DIAG）。"""
    tol = tolerance_of(ARRAYS, 'FnWallG')
    out = []
    for model, cols, errors in (('FnArrayOut', ['T'], None), ('FnRecordOut', ['T', 'Tt'], A.fn_record_errors), ('FnVector', ['p[1]', 'p[2]', 'p[3]'], A.fn_vector_errors), ('FnInline', ['pDefault', 'pNamed', 'pFull'], A.fn_defaults_errors)):
        run = run_language_model(ARRAYS, model)
        res = run['result']
        if res is None:
            out.append(_l22_note(f'{model} は、この版では結果が出なかった（診断は LANG-DIAG）'))
        elif not all(c in res for c in cols):
            out.append(_l22_note(f'{model} の結果に {", ".join(cols)} の列が無かった（この版の csv に在る列: {columns_of(res)}。値は見ない）'))
        elif errors is None:
            g = A.wall_g(A.FN_D3, A.FN_K3)
            out.append(at_most(f'{model} の T の厳密解との最大誤差（この版で結果が出たとき）', max(abs(v - A.fn_first_order(g, A.FN_C, t)) for t, v in zip(res['time'], res['T'])), tol))
        else:
            out += [at_most(f'{model} の {k if isinstance(k, str) else f"p[{k}]"} の厳密解との最大誤差（この版で結果が出たとき。圧力は相対）', e, tol) for k, e in errors(res).items()]
    for model, f in L22_HOLD.items():
        out += _l22_hold_checks(model, f, tol)
    for model in L22_LOCAL_STOP:
        out += _l22_observe_hold(model, A.hold_erf)
    run = run_language_model(ARRAYS, 'FnRecordCopy')
    _l22_print_record_copy(run['result'])
    out.append(_l22_note('FnRecordCopy は、この版では結果が出なかった（診断は LANG-DIAG）' if run['result'] is None else 'FnRecordCopy の値は見ない（書き換えが効くかは版で違いうる。列は LANG-DIAG）'))
    for model in L22_OBSERVED + L22_BROKEN_VERSION:
        run = run_language_model(ARRAYS, model)
        out.append(_l22_note(f'{model}: 結果は{"出なかった" if run["result"] is None else "出た"}（値は見ない。診断は LANG-DIAG）'))
    return out


# --- diag（S256） ---

import diag as DG  # noqa: E402

DIAG_SHARE = 'diag'
# STRICT が要求するモデル。結果が出るもの（GOOD）と、出ないもの（NO_RESULT）。出ないものは、どの版でも出ないはず（検査・翻訳が失敗する）
DIAG_GOOD = ('Grow1', 'Grow2', 'ReduceCut', 'SingFixed', 'ConnOk', 'ConnForgot')
DIAG_NO_RESULT = ('Grow3', 'ReduceFull', 'ReduceHalf', 'ReduceMin', 'BrokenSyntax', 'BrokenName', 'BrokenType', 'SingFew', 'SingMany', 'SingSquare', 'ConnDoubleFix')
# 版で結果が出たり、途中で止まったりしうる形。結果が出たときだけ値を見る（STRICT は要求しない。出なかったときは診断を LANG-DIAG に残す）
DIAG_VERSION_DEPENDENT = ('BrokenAssert', 'WarnStart')
DIAG_NO_COUNT = ('BrokenSyntax', 'BrokenName', 'BrokenType', 'BrokenAssert', 'WarnStart')     # 検査が数える前に止まる、または式の数を見るまでもない


def diag_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。"""
    tol = tolerance_of(DIAG_SHARE, 'Grow1')
    out = []
    for r in read_rows(DIAG_SHARE, 'counts.csv'):
        if r['predicted_equations'] == '':
            continue
        out.append(compare(f"{r['model']} の式の数", float(r['predicted_equations']), float(r['equations']), 0))
        out.append(compare(f"{r['model']} の変数の数", float(r['predicted_unknowns']), float(r['variables']), 0))
    v = {r['name']: float(r['value']) for r in read_rows(DIAG_SHARE, 'exact.csv')}
    out += [at_most('Grow1 の厳密解との最大誤差（全部の行）', v['Grow1 max_error_vs_exact_all_rows'], tol),
            at_most('WarnStart の厳密解との最大誤差（初期値 3、全部の行）', v['WarnStart max_error_vs_exact_T0_3_all_rows'], tol),
            compare('WarnStart の最初の行の T', 3.0, v['WarnStart T_first_row'], 0),
            Check('BrokenAssert の最後の時刻は StopTime より前', DG.STOP, v['BrokenAssert last_time'], 0.0, v['BrokenAssert last_time'] < DG.STOP),
            compare('BrokenAssert の最後の時刻（5 に達する前の最後の出力）', DG.assert_row_before(5.0), v['BrokenAssert last_time'], 0)]
    out += [compare(f'SingFixed の {k}', want, v[f'SingFixed {k}'], tol) for k, want in DG.sing_exact().items()]
    out += [compare(f'ConnOk の {k}', want, v[f'ConnOk {k}'], tol) for k, want in DG.conn_exact().items()]
    out += [compare(f'ConnForgot の {k}', 0.0, v[f'ConnForgot {k}'], 0) for k in ('wall.a.Q', 'wall.b.Q', 'left.p.Q', 'right.p.Q')]
    out.append(compare('ConnForgot の wall.b.T', 20.0, v['ConnForgot wall.b.T'], tol))
    return out


def diag_live_counts():
    """正しいモデルと壊したモデルの、式と変数の数と「結果が出ない」。結果の列は読まない。"""
    out = []
    for m in DIAG_GOOD + DIAG_NO_RESULT:
        run = run_language_model(DIAG_SHARE, m)
        if m not in DIAG_NO_COUNT:
            s = DG.structure(m)
            c = run['check']
            out += [compare(f'{m} の式の数', float(s['equations']), float(c['equations'] if c['equations'] is not None else -1), 0),
                    compare(f'{m} の変数の数', float(s['unknowns']), float(c['variables'] if c['variables'] is not None else -1), 0)]
        if m in DIAG_GOOD:
            result_of(run, out)         # 正しいモデルは結果が出る（出なければ落ちる。値の照合は下の節）
        if m in DIAG_NO_RESULT:
            out.append(Check(f'{m} は結果を出さない', 0.0, 1.0 if run['result'] is not None else 0.0, 0.0, run['result'] is None and not run['ok']))
    return out


def diag_live_grow1():
    """Grow1 の T（状態）の全部の行と、厳密解との差。"""
    out = []
    run = run_language_model(DIAG_SHARE, 'Grow1')
    res = run['result']
    if res is not None and need_columns(run, ['time', 'T'], out):
        out.append(at_most('Grow1 の厳密解との最大誤差（全部の行）', max(abs(v - DG.room_exact(t)) for t, v in zip(res['time'], res['T'])), tolerance_of(DIAG_SHARE, 'Grow1')))
    return out


# CI の 1.27.2 の csv に列が出なかった変数（値がパラメータ 1 つにそのまま等しい。宣言の束縛・式 `TA = Tset`・`connect` 経由の温度。S261、原因は未確認）。在れば値を見て、無ければ落とさない。
# 必須で読むのは、状態・`der` を持つ変数と、計算を通った変数（QA・QB・熱流）だけ
DIAG_OPTIONAL_COLUMNS = {'SingFixed': ('TA', 'TB'), 'ConnOk': ('wall.a.T', 'wall.b.T'), 'ConnForgot': ('wall.b.T',)}


def diag_live_steady():
    """SingFixed・ConnOk・ConnForgot の最後の行の値。計算を通った変数（QA・QB・熱流）は必須、温度（パラメータに等しい）は列が在れば見る。"""
    tol = tolerance_of(DIAG_SHARE, 'Grow1')
    out = []
    for m, want in (('SingFixed', DG.sing_exact()), ('ConnOk', DG.conn_exact()),
                    ('ConnForgot', {k: 0.0 for k in ('wall.a.Q', 'wall.b.Q', 'left.p.Q', 'right.p.Q')} | {'wall.b.T': 20.0})):
        run = run_language_model(DIAG_SHARE, m)
        if run['result'] is None:
            continue
        optional = DIAG_OPTIONAL_COLUMNS[m]
        last = {**last_values(run, [k for k in want if k not in optional], out), **last_values(run, [k for k in want if k in optional], out, optional=True)}
        out += [compare(f'{m} の {k}', v, last[k], tol) for k, v in want.items() if k in last]
    return out


def diag_live_all():
    """STRICT の照合: 式と変数の数（.mo の式から作った対応表の数）、結果が出る・出ない、正しいモデルの厳密解との差。"""
    return guarded('diag の数', diag_live_counts) + guarded('Grow1', diag_live_grow1) + guarded('diag の定常', diag_live_steady)


def diag_live_version_dependent():
    tol = tolerance_of(DIAG_SHARE, 'Grow1')
    out = []
    run = run_language_model(DIAG_SHARE, 'BrokenAssert')
    res = run['result']
    if res is None:
        out.append(Check('BrokenAssert は、この版では結果が出なかった（診断は LANG-DIAG）', 0.0, 0.0, 0.0, True))
    elif need_columns(run, ['time', 'T'], out):
        # 結果が何行目で止まったかを CI のログに残す（S262。`say` は結果が出たとき simulate の messages を出さないので、1.27.2 の行数はここでしか読めない）
        print(f"LANG-DIAG|BrokenAssert|rows: {len(res['time'])}, last time: {res['time'][-1]}, last T: {res['T'][-1]}")
        out.append(Check('BrokenAssert は途中で止まる（最後の時刻が StopTime より前）', DG.STOP, res['time'][-1], 0.0, res['time'][-1] < DG.STOP))
        out.append(Check('BrokenAssert の最後の T は 5 を超えない（止まる前の行だけ）', 5.0, res['T'][-1], 0.0, res['T'][-1] < 5.0))
        out.append(at_most('BrokenAssert の厳密解との最大誤差（出た行）', max(abs(v - DG.room_exact(t)) for t, v in zip(res['time'], res['T'])), tol))
    run = run_language_model(DIAG_SHARE, 'WarnStart')
    res = run['result']
    if res is None:
        out.append(Check('WarnStart は、この版では結果が出なかった（診断は LANG-DIAG）', 0.0, 0.0, 0.0, True))
    elif need_columns(run, ['time', 'T'], out):
        out.append(compare('WarnStart の最初の行の T（start を初期値に使う）', 3.0, res['T'][0], tol))
        out.append(at_most('WarnStart の厳密解との最大誤差（初期値 3）', max(abs(v - DG.room_exact(t, 3.0)) for t, v in zip(res['time'], res['T'])), tol))
    return out


def diag_structure_rows(models):
    """対話の表: モデルごとの (式の数, 未知数の数, 最大マッチング, 未知数の候補, 余る式の候補)。omc なし。"""
    rows = []
    for m in models:
        s = DG.structure(m)
        rows.append((m, s['equations'], s['unknowns'], s['matching'], '、'.join(s['free_unknowns']) or '-', '、'.join(s['surplus_equations']) or '-'))
    return rows


# --- names（S257） ---
# L2-3（名前の解決と import）と L2-4（inner・outer と置換の落とし穴）。モデルは 1 つのパッケージを 1 ファイルに書き、点つきの名前で動かす（NameLab.Examples.FromLocal）。
# 厳密に決まる量は、選ばれた宣言の値（整数）と、室の温度の厳密解 Tout (1 - exp(-k G t / C))。許容は experiment の Tolerance の 1000 倍

import names as NM  # noqa: E402

NAMES = 'names'
TOL_NAMES = 1e-9      # 整数の値の許容（選ばれた宣言の値は厳密）


def names_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。"""
    out = []
    for r in read_rows(NAMES, 'lookup.csv'):
        out += [compare(f"{r['model']} の {r['variable']}", float(r['expected']), float(r['value']), TOL_NAMES),
                compare(f"{r['model']} の式の数", float(r['predicted_equations']), float(r['equations']), 0),
                compare(f"{r['model']} の変数の数", float(r['predicted_variables']), float(r['variables']), 0)]
    for r in read_rows(NAMES, 'inner.csv'):
        tol = tolerance_of(NAMES, r['model'])
        out += [at_most(f"{r['model']} の {r['column']} の厳密解との最大誤差", float(r['max_error_all_rows']), tol),
                compare(f"{r['model']} の {r['column']} の終わりの値と厳密解", float(r['exact_final']), float(r['final']), tol),
                compare(f"{r['model']} の式の数", float(r['predicted_equations']), float(r['equations']), 0),
                compare(f"{r['model']} の変数の数", float(r['predicted_variables']), float(r['variables']), 0)]
    diag = read_json(NAMES, 'diag.json')
    for model, key in NM.BROKEN_ANY.items():      # 記録は手元の 1.28.0-dev.beta.2。final の redeclare も、その版では止まった
        d = diag[model]
        out.append(Check(f'{model} は結果を出さず、診断に「{key}」を含む', 1.0, 1.0 if (not d['produced_result'] and not d['ok'] and key in d['diag']) else 0.0, 0.0,
                         not d['produced_result'] and not d['ok'] and key in d['diag']))
    return out


def _names_value_checks(model, expect, counts, run, out):
    """通ったモデルの、式と変数の数と、選ばれた宣言の値（lookup）。"""
    out += [compare(f'{model} の式の数', float(counts[0]), float(run['check']['equations'] or -1), 0),
            compare(f'{model} の変数の数', float(counts[1]), float(run['check']['variables'] or -1), 0)]
    res = result_of(run, out)
    if res is not None:
        last = last_values(run, [NM.state_of(v) for v in expect], out)      # 定数だけに束縛した変数 y は列に出ない版がある（S258）。1 s の積分の状態 Iy の終わりの値で読む
        out += [compare(f'{model} の {var}', want, last[NM.state_of(var)], TOL_NAMES) for var, want in expect.items() if NM.state_of(var) in last]


def _names_room_checks(model, cols, counts, run, out):
    out += [compare(f'{model} の式の数', float(counts[0]), float(run['check']['equations'] or -1), 0),
            compare(f'{model} の変数の数', float(counts[1]), float(run['check']['variables'] or -1), 0)]
    res = result_of(run, out)
    if res is not None:
        tol = tolerance_of(NAMES, model)
        if need_columns(run, [col for col, *_ in cols], out):
            out += [at_most(f'{model} の {col} の厳密解との最大誤差（全部の行）', NM.room_error(res, col, tout, g, k), tol) for col, tout, g, k in cols]


def _names_each(models, one):
    """models の 1 つずつを guarded で包む（1 つの例外で残りを止めない。S258）。one(model) は照合の一覧。"""
    out = []
    for model in models:
        out += guarded(model, lambda m=model: one(m))
    return out


def names_live_all():
    """STRICT（CI の openmodelica ジョブ）で要求する量。正しいモデルは値と式・変数の数、壊したモデルは「結果が出ず ok が偽」だけ。"""
    def lookup(model):
        out = []
        _names_value_checks(model, NM.LOOKUP[model][0], NM.LOOKUP[model][1], run_language_model(NAMES, model), out)
        return out

    def room(model):
        out = []
        _names_room_checks(model, NM.INNER[model][0], NM.INNER[model][1], run_language_model(NAMES, model), out)
        return out

    def broken(model):
        run = run_language_model(NAMES, model)
        return [Check(f'{model} は結果を出さない', 0.0, 1.0 if run['result'] is not None else 0.0, 0.0, run['result'] is None and not run['ok'])]

    return _names_each(NM.LOOKUP, lookup) + _names_each(NM.INNER, room) + _names_each(NM.BROKEN, broken)


def names_live_version_dependent():
    """STRICT は要求しない形（inner outer・自動で足される inner・修飾の残り方・import の {}・import とローカルの同名）。結果が出たときだけ値を見る。"""
    def none(model):
        return Check(f'{model} は、この版では結果が出なかった（診断は LANG-DIAG）', 0.0, 0.0, 0.0, True)

    def lookup(model):
        expect = NM.LOOKUP_VERSION_DEPENDENT[model][0]
        run = run_language_model(NAMES, model)
        if run['result'] is None:
            return [none(model)]
        out = []
        last = last_values(run, [NM.state_of(v) for v in expect], out)      # 状態の列は 1.27.2 の csv に在り、値も合った（run 52470382787）。結果が出たなら列が無いと落とす（S267）
        return out + [compare(f'{model} の {var}（この版で結果が出たとき）', want, last[NM.state_of(var)], TOL_NAMES) for var, want in expect.items() if NM.state_of(var) in last]

    def room(model):
        cols = NM.INNER_VERSION_DEPENDENT[model][0]
        run = run_language_model(NAMES, model)
        if run['result'] is None:
            return [none(model)]
        out = []
        tol = tolerance_of(NAMES, model)
        last_values(run, [col for col, *_ in cols], out)      # 部屋の温度の列は 1.27.2 の csv に在り、値も合った（run 52470382787）。結果が出たなら列が無いと落とす（S267）
        out += [at_most(f'{model} の {col} の厳密解との最大誤差（この版で結果が出たとき）', NM.room_error(run['result'], col, tout, g, k), tol) for col, tout, g, k in cols if col in run['result']]
        return out

    def accepted(model):
        col, want = NM.ACCEPTED[model]
        run = run_language_model(NAMES, model)
        if run['result'] is None:
            return [none(model)]
        out = []
        last = last_values(run, [col], out)      # IkShown の列は 1.27.2 の csv に在り、値も合った（run 52470382787）（S267）
        return out + [compare(f'{model} の {col}（この版で結果が出たとき）', want, last[col], TOL_NAMES) for _ in [0] if col in last]

    def final_redeclare(model):
        # 1.28.0-dev は止める。1.27.2 は止めず、結果が出た。置換が効いたのか、置換が無視されたのかは分からないので、値は記録するだけで落とさない（S264）
        col, tout, g, k = NM.BROKEN_VERSION_DEPENDENT[model][1]
        run = run_language_model(NAMES, model)
        if run['result'] is None:
            return [none(model)]
        out = []
        last = last_values(run, [col], out, optional=True)
        if col in last:
            effect, plain = NM.room_exact(NM.T_END, tout, g, k), NM.room_exact(NM.T_END, tout, g, 1.0)
            print(f'LANG-DIAG|BrokenFinalRedeclare.Use|room.T last: {last[col]:.9g}, redeclare took effect: {effect:.9g}, redeclare ignored: {plain:.9g}')      # 次の run のログで読む（S267）
            out.append(Check(f'{model} は結果が出た（この版は final の redeclare を止めない）。{col} の最後の値。redeclare が効けば {effect:.8g}、効かなければ {plain:.8g}（記録だけで落とさない）',
                             effect, last[col], tolerance_of(NAMES, model), True))
        return out

    return (_names_each(NM.LOOKUP_VERSION_DEPENDENT, lookup) + _names_each(NM.INNER_VERSION_DEPENDENT, room) + _names_each(NM.ACCEPTED, accepted)
            + _names_each(NM.BROKEN_VERSION_DEPENDENT, final_redeclare))


def names_all():
    return names_live_all() + names_live_version_dependent()


def names_lookup_rows():
    """L2-3 の表: (モデル, 変数, 値)。記録から。"""
    return [(r['model'].replace('NameLab.', ''), r['variable'], float(r['value'])) for r in read_rows(NAMES, 'lookup.csv')]


def names_room_chart():
    """L2-4: 近い inner を読む 2 つの部屋と、壁を替えた部屋の温度（厳密解の線）。"""
    ts = [i * 100.0 for i in range(0, 101)]
    series = [{'name': 'roomA (Tout 10 K)', 'x': ts, 'y': [NM.room_exact(t, 10.0) for t in ts], 'color': BLUE},
              {'name': 'annex.room (Tout 20 K)', 'x': ts, 'y': [NM.room_exact(t, 20.0) for t in ts], 'color': RED},
              {'name': 'roomB (Insulated, 10 K)', 'x': ts, 'y': [NM.room_exact(t, 10.0, NM.G, NM.K_INSULATED) for t in ts], 'color': GREEN}]
    return chart(series, title='Room temperature', desc='Room temperature of three rooms: two read different inner sites, one has an insulated wall.',
                 x_label='time (s)', y_label='temperature (K)', y_min=0, y_max=22)

# --- events（S260。language L1-3・L2-7） ---

import language_events as EV  # noqa: E402

EV_SHARE = 'events'
EV_STATS = '-lv=LOG_STATS'       # 事象の数・刻み数。値は照合せず、LANG-DIAG の行に出す（版・ソルバーで変わる）
# 許容。Tolerance（1e-10）の 1000 倍（1e-7）では足りない量がある。事象の時刻は根の探索（二分法）で決まり、手元の測定では 1 回の入切あたり 1e-6 s 程度ずれた。
# 室温の傾きは最大 2.5e-3 K/s なので、温度のずれは 3e-8 K 程度（測定: 最大 3.2e-8）。許容は余裕をとり、温度 1e-6 K、積算時間（onTime）は 1 回あたり 1.4 ms、E（500 W の積算）は 5 J。
# 入切を 1 回取り違えると、積算時間は出力の刻み（100 s）の単位で、温度は 1e-2 K 以上ずれるので、この許容で見落とさない。
EV_TOL_T = 1e-6
EV_TOL_TIME = 1e-2
EV_TOL_ENERGY = EV.Q * EV_TOL_TIME


def events_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。"""
    out = []
    for r in read_rows(EV_SHARE, 'switching.csv'):
        lo, hi = float(r['Tlow']), float(r['Thigh'])
        tag = f"{r['model']} {lo:g}〜{hi:g}"
        out.append(compare(f'{tag} の入切の数', float(EV.count_switches(lo, hi)[0]), float(r['switchings_exact']), 0))
        out.append(compare(f'{tag} の入の数', float(EV.count_switches(lo, hi)[1]), float(r['switch_ons_exact']), 0))
        out.append(compare(f'{tag} の積算時間（最後）', EV.on_time(EV.STOP, lo, hi), float(r['onTime_end']), EV_TOL_TIME))
        out.append(at_most(f'{tag} の室温の最大誤差（全部の行）', float(r['max_T_error_all_rows']), EV_TOL_T))
        out.append(at_most(f'{tag} の積算時間の最大誤差（全部の行）', float(r['max_onTime_error_all_rows']), EV_TOL_TIME))
    for r in read_rows(EV_SHARE, 'smooth.csv'):
        tag = r['model'] + (f"({r['mods']})" if r['mods'] else '')
        out.append(at_most(f'{tag} の室温の最大誤差（全部の行）', float(r['max_T_error_all_rows']), EV_TOL_T))
        if r['equilibrium']:
            out.append(compare(f'{tag} の最後の室温と平衡', float(r['equilibrium']), float(r['T_end']), EV_TOL_T))
    c = {r['name']: r for r in read_rows(EV_SHARE, 'counters.csv')}
    out += [compare('ThermoCount の nOn', 3.0, float(c['ThermoCount nOn_last']['omc']), 0), compare('ThermoCount の nSwitch', 7.0, float(c['ThermoCount nSwitch_last']['omc']), 0),
            compare('ThermoReinit の nReset', 2.0, float(c['ThermoReinit nReset_last']['omc']), 0),
            compare('ThermoReinit の E（最後）', EV.energy_meter()[1], float(c['ThermoReinit E_last']['omc']), EV_TOL_ENERGY),
            at_most('ThermoReinit の E は上限を超えない（全部の行）', float(c['ThermoReinit E_max_all_rows']['omc']) - EV.E_LIMIT, EV_TOL_ENERGY),
            compare('ThermoNoInit の最高温度（入らないまま）', 0.0, float(c['ThermoNoInit T_max']['omc']), 0)]
    return out


def _events_say(run):
    """統計を LANG-DIAG の行に出す（照合しない。読めなければ何も出さない）。"""
    st = EV.parse_stats(run.get('sim_messages', ''))
    if st['state_events'] is not None:
        print(f'LANG-DIAG|{label_of(run)}|stats: {st["state_events"]} state events, {st["time_events"]} time events, {st["steps"]} steps, {st["error_test_failures"]} error test failures')


def _ev_run(model, mods='', simulate=True):
    run = run_language_model(EV_SHARE, model, mods=mods, simulate=simulate, flags=EV_STATS if simulate else '')
    if simulate:
        _events_say(run)
    return run


def _thermo_checks(run, out, lo=EV.TLOW, hi=EV.THIGH):
    """室温 T と積算時間 onTime（どちらも状態）を、厳密な折れ線の解と比べる。"""
    res = result_of(run, out)
    if res is None or not need_columns(run, ['time', 'T', 'onTime'], out):
        return None
    tag = label_of(run)
    out.append(at_most(f'{tag} の室温の最大誤差（全部の行。事象の時刻の許容）', max(abs(v - EV.temperature(t, lo, hi)) for t, v in zip(res['time'], res['T'])), EV_TOL_T))
    out.append(compare(f'{tag} の積算時間（最後）', EV.on_time(EV.STOP, lo, hi), res['onTime'][-1], EV_TOL_TIME))
    return res


def events_live_thermo():
    out = []
    when = _ev_run('ThermoWhen')
    out += [compare('ThermoWhen の式の数', 3.0, float(when['check']['equations'] if when['check']['equations'] is not None else -1), 0),
            compare('ThermoWhen の変数の数', 3.0, float(when['check']['variables'] if when['check']['variables'] is not None else -1), 0)]
    rw = _thermo_checks(when, out)
    heater = last_values(when, ['heater'], out)       # Boolean。1.27.2 の csv に在り、値も合った（CI の run 52464546783。S265）ので必須
    if 'heater' in heater:
        out.append(compare('ThermoWhen の最後の heater（切）', 0.0, heater['heater'], 0))
    rif = _thermo_checks(_ev_run('ThermoIfPre'), out)
    if rw is not None and rif is not None:
        out.append(at_most('when と if・pre の書き方の最後の室温の差', abs(rw['T'][-1] - rif['T'][-1]), EV_TOL_T))
    _thermo_checks(_ev_run('ThermoStartOn'), out)
    _thermo_checks(_ev_run('ThermoWhen', 'Tlow=4,Thigh=5'), out, 4.0, 5.0)
    return out


def events_live_counters():
    out = []
    run = _ev_run('ThermoCount')
    _thermo_checks(run, out)
    got = last_values(run, ['nOn', 'nSwitch'], out)       # Integer のカウンター。1.27.2 の csv に在り、値も合った（S265）ので必須
    out += [compare(f'ThermoCount の {k}', want, got[k], 0) for k, want in (('nOn', 3.0), ('nSwitch', 7.0)) if k in got]
    run = _ev_run('ThermoReinit')
    res = result_of(run, out)
    if res is not None and need_columns(run, ['E', 'T'], out):
        n, e_end = EV.energy_meter()
        out.append(compare('ThermoReinit の E（最後）', e_end, res['E'][-1], EV_TOL_ENERGY))
        out.append(at_most('ThermoReinit の E は上限を超えない（全部の行）', max(res['E']) - EV.E_LIMIT, EV_TOL_ENERGY))
        got = last_values(run, ['nReset'], out)
        if 'nReset' in got:
            out.append(compare('ThermoReinit の nReset', float(n), got['nReset'], 0))
    return out


RAMP_MODELS = ('RampIf', 'RampMinMax', 'RampNoEvent', 'RampSmooth0')
STEP_MODELS = ('StepTimeIf', 'StepTimeNoEvent', 'StepTimeSmooth')


def events_live_smooth():
    out = []
    for m in RAMP_MODELS:
        run = _ev_run(m)
        if m == 'RampIf':
            out += [compare('RampIf の式の数', 2.0, float(run['check']['equations'] if run['check']['equations'] is not None else -1), 0)]
        res = result_of(run, out)
        if res is not None and need_columns(run, ['time', 'T'], out):
            out.append(at_most(f'{m} の室温の最大誤差（全部の行）', max(abs(v - EV.ramp_exact(t)) for t, v in zip(res['time'], res['T'])), EV_TOL_T))
            out.append(compare(f'{m} の最後の室温と平衡', EV.ramp_equilibrium(), res['T'][-1], EV_TOL_T))
    run = _ev_run('RampSmoothStep')
    res = result_of(run, out)
    if res is not None and need_columns(run, ['time', 'T'], out):
        out.append(at_most('RampSmoothStep の室温の最大誤差（全部の行。RK4 の参照）', max(abs(v - x) for v, x in zip(res['T'], EV.smoothstep_series(res['time']))), EV_TOL_T))
        out.append(compare('RampSmoothStep の最後の室温と平衡', EV.smoothstep_equilibrium(), res['T'][-1], EV_TOL_T))
    for m in STEP_MODELS:
        run = _ev_run(m)
        res = result_of(run, out)
        if res is not None and need_columns(run, ['time', 'T'], out):
            fn = EV.smooth_time_exact if m == 'StepTimeSmooth' else EV.step_time_exact
            out.append(at_most(f'{m} の室温の最大誤差（全部の行）', max(abs(v - fn(t)) for t, v in zip(res['time'], res['T'])), EV_TOL_T))
    return out


EV_BROKEN = ('BrokenTwoWhens', 'BrokenDerInWhen', 'BrokenNoEventWhen')


def events_live_broken():
    """壊したモデル: 結果が出ない（文面は版で違うので見ない）。式と変数の数が読めれば、BrokenTwoWhens の数だけ。"""
    out = []
    for m in EV_BROKEN:
        run = _ev_run(m, simulate=True)
        out.append(Check(f'{m} は結果を出さない', 0.0, 1.0 if run['result'] is not None else 0.0, 0.0, run['result'] is None and not run['ok']))
        if m == 'BrokenTwoWhens' and run['check']['equations'] is not None:
            out += [compare('BrokenTwoWhens の式の数', 3.0, float(run['check']['equations']), 0), compare('BrokenTwoWhens の変数の数', 2.0, float(run['check']['variables']), 0)]
    return out


def events_live_all():
    """STRICT の照合: 必須で読む列は状態（T・onTime・E）と、離散の変数（heater・nOn・nSwitch・nReset。1.27.2 の csv に在り値も合った、S265）。事象の数・刻み・棄却は LANG-DIAG に出すだけ。"""
    return (guarded('events の入切', events_live_thermo) + guarded('events のカウンターと reinit', events_live_counters)
            + guarded('events の滑らかな置き換え', events_live_smooth) + guarded('events の壊した例', events_live_broken))


def events_live_version_dependent():
    """版で変わりうる形: when の条件が最初から真（ThermoNoInit）、事象の反復が尽きる（BrokenLoop）。結果が出たときだけ値を見る（STRICT は要求しない）。"""
    out = []
    run = _ev_run('ThermoNoInit')
    res = run['result']
    if res is None:
        out.append(Check('ThermoNoInit は、この版では結果が出なかった（診断は LANG-DIAG）', 0.0, 0.0, 0.0, True))
    elif need_columns(run, ['T'], out):
        print(f"LANG-DIAG|ThermoNoInit|rows: {len(res['time'])}, last time: {res['time'][-1]}, T max: {max(res['T'])}")       # 常に通る Check の値は CI のログに出ない（S264）。1.27.2 の値をここで読む
        out.append(Check(f'ThermoNoInit の最高温度は {max(res["T"]):.3g}（0 なら、入らないまま。値は見ない）', 0.0, max(res['T']), 0.0, True))
    run = _ev_run('BrokenLoop')
    res = run['result']
    if res is None:
        out.append(Check('BrokenLoop は、この版では結果が出なかった（診断は LANG-DIAG）', 0.0, 0.0, 0.0, True))
    elif need_columns(run, ['time'], out):
        print(f"LANG-DIAG|BrokenLoop|rows: {len(res['time'])}, last time: {res['time'][-1]}, last T: {res['T'][-1] if 'T' in res else None}")       # 1.27.2 の最後の行（S265）
        out.append(Check(f'BrokenLoop は途中で止まる（最後の時刻 {res["time"][-1]:.4g}。StopTime より前なら ok。結果が出たときだけ）', EV.STOP, res['time'][-1], 0.0, res['time'][-1] < EV.STOP))
    return out


def events_band_rows():
    """対話の表: 帯 (Tlow, Thigh) ごとの (入切の数, 周期, デューティ, 20000 s までの積算時間)。omc なし。"""
    return [(lo, hi, EV.count_switches(lo, hi)[0], EV.period(lo, hi), EV.duty(lo, hi), EV.on_time(EV.STOP, lo, hi)) for lo, hi in ((3.0, 6.0), (4.0, 5.0), (4.4, 4.6), (4.45, 4.55))]


# --- diag（S270: L2-9 初期化の失敗・L3-2 診断のフラグ） ---

# 初期化の例（Init*）。STRICT が値を求めるのは、診断が出ない形（初期条件の数が状態の数と同じ）。初期値は与えた条件で厳密に決まる。
# 手元の版が警告する・止める形（DI_OBSERVED）は、ほかの版で結果が出たとき、値を LANG-DIAG に出すだけにする（S269 の FnHoldExt と同じ。1.27.2 は run 52511427736 で動いた）
DI_COUNTS = {'InitFew': 2, 'InitOver': 1, 'InitAlg': 2, 'InitStart': 1, 'InitNonlin': 1}        # 式の数 = 変数の数（初期条件は数えない）
DI_GOOD = {'few_fixed': ('InitFew', 'TW(fixed=true)'), 'over_free': ('InitOver', 'T(fixed=false)'), 'alg_free': ('InitAlg', 'Qh(fixed=false)'), 'start': ('InitStart', ''), 'nl': ('InitNonlin', '')}
DI_OBSERVED = {'few': ('InitFew', ''), 'over': ('InitOver', ''), 'over_start10': ('InitOver', 'T(start=10)'), 'alg': ('InitAlg', ''), 'start_fixed': ('InitStart', 'T(fixed=true)'),
               'nl_neg': ('InitNonlin', 'T(start=-300)'), 'nl_none': ('InitNonlin', 'Q=-1000')}
DI_FLAG_RUNS = (('few', '-d=initialization', ''), ('few', '', '-lv=LOG_INIT'), ('nl_none', '', '-lv=LOG_NLS'))      # L3-2: 旗を付けた実行（文面を LANG-DIAG に出す）
DI_RECORD_FILES = ('init_cases.csv', 'init_values.csv', 'init_diag.json')


def diag_init_record_checks():
    """初期化の記録（手元の omc）が、数え方と厳密に決まる量と合っているか。omc を使わない。"""
    tol = tolerance_of(DIAG_SHARE, 'Grow1')
    out = []
    for r in read_rows(DIAG_SHARE, 'init_cases.csv'):
        diff = int(r['states']) - int(r['given'])
        out.append(compare(f"{r['label']} の（与えた条件 - 状態）", float(r['difference']), -float(diff), 0))
        out.append(compare(f"{r['label']} の『not fully specified』は差が負のときだけ", 1.0 if int(r['difference']) < 0 else 0.0, 1.0 if r['says_not_fully'] == 'True' or r['says_assuming_fixed'] == 'True' else 0.0, 0))
        out.append(compare(f"{r['label']} の『over specified』は差が正のときだけ", 1.0 if int(r['difference']) > 0 else 0.0, 1.0 if r['says_over'] == 'True' or r['says_redundant'] == 'True' else 0.0, 0))
        if r['model'] in DI_COUNTS and not r['options'] and not r['flags']:
            out.append(compare(f"{r['label']} の式の数", float(DI_COUNTS[r['model']]), float(r['equations']), 0))
            out.append(compare(f"{r['label']} の変数の数", float(DI_COUNTS[r['model']]), float(r['variables']), 0))
    v = {r['name']: float(r['value']) for r in read_rows(DIAG_SHARE, 'init_values.csv')}
    for label in ('few', 'few_fixed', 'few_d', 'few_lv'):
        out += [compare(f'{label} の TA の最初の行', 3.0, v[f'{label} TA_first'], 0), compare(f'{label} の TW の最初の行（start が使われる）', 8.0, v[f'{label} TW_first'], 0),
                at_most(f'{label} の厳密解との最大誤差（全部の行）', v[f'{label} max_error_vs_exact_all_rows'], tol)]
    for label in ('over_start10', 'over_free'):
        out += [compare(f'{label} の T の最初の行（定常）', 10.0, v[f'{label} T_first'], tol), at_most(f'{label} の T と 10 の最大差（全部の行）', v[f'{label} max_T_minus_10_all_rows'], tol)]
    lo, hi = DG.nonlin_roots()
    out += [compare('nl の T の最初の行（正の解）', hi, v['nl T_first'], 1e-6), compare('nl_neg の T の最初の行（負の解）', lo, v['nl_neg T_first'], 1e-6),
            at_most('nl の最初の行の初期の式の残差', abs(v['nl residual_of_T_first']), 1e-6), at_most('nl_neg の最初の行の初期の式の残差', abs(v['nl_neg residual_of_T_first']), 1e-6),
            Check('Q = -1000 の初期の式には実数の解が無い（f の最大値が負）', 0.0, DG.nonlin_max_residual(-1000.0), 0.0, DG.nonlin_max_residual(-1000.0) < 0 and DG.nonlin_roots(-1000.0) == [])]
    out += [compare('alg_free の T の最初の行', 0.0, v['alg_free T_first'], tol), compare('alg_free の Qh の最初の行（Kp × Tset）', DG.AL_KP * DG.AL_TSET, v['alg_free Qh_first'], tol),
            at_most('alg_free の T の厳密解との最大誤差（全部の行）', v['alg_free max_error_T_vs_exact_all_rows'], tol),
            compare('start の T の最初の行（initial equation が start に勝つ）', 0.0, v['start T_first'], tol), at_most('start の厳密解との最大誤差（初期値 0、全部の行）', v['start max_error_vs_exact_T0_0_all_rows'], tol)]
    return out


def _di_run(label, options='', flags=''):
    model, mods = DI_GOOD.get(label) or DI_OBSERVED[label]
    return run_language_model(DIAG_SHARE, model, mods=mods, options=options, flags=flags)


def diag_init_live_all():
    """STRICT の照合: 診断が出ない形の、式と変数の数・初期値（与えた条件で決まる）・厳密解との最大誤差。結果の列は、状態は必須、代数変数 Qh は在れば見る。"""
    tol = tolerance_of(DIAG_SHARE, 'Grow1')
    out = []
    for label, (model, _mods) in DI_GOOD.items():
        run = _di_run(label)
        c = run['check']
        out += [compare(f'{label} の式の数', float(DI_COUNTS[model]), float(c['equations'] if c['equations'] is not None else -1), 0),
                compare(f'{label} の変数の数', float(DI_COUNTS[model]), float(c['variables'] if c['variables'] is not None else -1), 0)]
        res = result_of(run, out)
        if res is None:
            continue
        if label == 'few_fixed' and need_columns(run, ['time', 'TA', 'TW'], out):
            out += [compare('few_fixed の TA の最初の行', 3.0, res['TA'][0], tol), compare('few_fixed の TW の最初の行', 8.0, res['TW'][0], tol),
                    at_most('few_fixed の厳密解との最大誤差（全部の行）', max(max(abs(a - e[0]), abs(b - e[1])) for t, a, b in zip(res['time'], res['TA'], res['TW']) for e in [DG.two_state_exact(t, 3.0, 8.0)]), tol)]
        elif label == 'over_free' and need_columns(run, ['time', 'T'], out):
            out += [compare('over_free の T の最初の行（der(T) = 0 の定常）', 10.0, res['T'][0], tol), at_most('over_free の T と 10 の最大差（全部の行）', max(abs(v - 10.0) for v in res['T']), tol)]
        elif label == 'alg_free' and need_columns(run, ['time', 'T'], out):
            out += [compare('alg_free の T の最初の行', 0.0, res['T'][0], tol), at_most('alg_free の T の厳密解との最大誤差（全部の行）', max(abs(v - DG.alg_exact(t)[0]) for t, v in zip(res['time'], res['T'])), tol)]
            out += [compare('alg_free の Qh の最初の行（式が決める）', DG.AL_KP * DG.AL_TSET, v, tol) for v in last_values({**run, 'result': {k: x[:1] for k, x in res.items()}}, ['Qh'], out).values()]      # 1.27.2 の csv にも Qh の列が在った（run 52511427736）ので必須（S278）
        elif label == 'start' and need_columns(run, ['time', 'T'], out):
            out += [compare('start の T の最初の行（initial equation が start に勝つ）', 0.0, res['T'][0], tol),
                    at_most('start の厳密解との最大誤差（初期値 0、全部の行）', max(abs(v - DG.room_exact(t, 0.0)) for t, v in zip(res['time'], res['T'])), tol)]
        elif label == 'nl' and need_columns(run, ['time', 'T'], out):
            # どの解が選ばれても、初期の式の解であること（残差が 0）と、定常で動かないこと
            out += [at_most('nl の最初の行の初期の式の残差（どの根でも 0）', abs(DG.nonlin_residual(res['T'][0])), 1e-6), at_most('nl の T の最大と最小の差（定常）', max(res['T']) - min(res['T']), tol)]
    return out


def diag_init_observe():
    """手元の版が警告する・止める形と、旗を付けた実行の文面。結果が出たときの値と、旗の出力を LANG-DIAG に出すだけ（照合しない。常に通る Check の値は CI のログに出ない）。"""
    out = []
    for label in DI_OBSERVED:
        run = _di_run(label)
        res = run['result']
        if res is None:
            out.append(_l22_note(f'{label}: この版では結果が出なかった（診断は LANG-DIAG）'))
            continue
        cols = [c for c in res if c != 'time' and not c.startswith('der(')]
        print(f"LANG-DIAG|{label}|rows: {len(res['time'])}, first: " + ', '.join(f'{c}={res[c][0]:.9g}' for c in cols) + ', last: ' + ', '.join(f'{c}={res[c][-1]:.9g}' for c in cols))
        out.append(_l22_note(f'{label}: 結果が出た。値は照合しない（手元の版は警告か停止。値は LANG-DIAG）'))
    for label, options, flags in DI_FLAG_RUNS:
        run = _di_run(label, options=options, flags=flags)
        tag = (options + ' ' + flags).strip()
        for line in run.get('sim_messages', '').splitlines():
            if line.strip():
                print(f'LANG-DIAG|{label} {tag}|{line.rstrip()}'.replace('Error:', 'Error -'))
        out.append(_l22_note(f'{label} {tag}: 結果は{"出なかった" if run["result"] is None else "出た"}（旗の文面は LANG-DIAG）'))
    return out


# --- annot（S266。language L1-4・L2-5） ---
# L1-4: 同じ式の部屋に、注釈だけ変えた Annot* のモデル。L2-5: 単位の型で書いた部屋（Unit*）と、単位の検査（UnitCheck*）。
# STRICT が必須にするのは、式と変数の数、状態 T の厳密解との差、同じ式のモデルどうしの T の差、構文の誤りが結果を出さないことだけ。
# HideResult で列が消えるか・Evaluate と -override・experiment の既定・単位の検査の警告・uses の警告・旗の名前は、版で変わるので、起きたことを LANG-DIAG に出すだけ（落とさない）

import annot as AN  # noqa: E402

ANNOT = 'annot'
ANNOT_STRICT = ('AnnotPlain', 'AnnotRich', 'AnnotHide', 'AnnotEval', 'AnnotNoExp')       # どの版でも、同じ式の部屋として通るはず
ANNOT_UNITS = ('UnitRoomPlain', 'UnitRoomDegC', 'UnitRoomDegF', 'UnitTrapWrong', 'UnitTrapRight')
ANNOT_UNIT_TOL = 1e-5      # K。Tolerance 1e-10 は 294 K の値には相対 3e-8 K 程度で、手元の測定の最大誤差は 1.4e-7 K。罠の値の違い（260 K）を見落とさない
ANNOT_EULER_ERROR, ANNOT_EULER_TOL = 0.0939, 5e-4      # 度。s = "euler" の T の最大誤差。手元 0.0939352、1.27.2 の run は 9.394e-02（S273）
ANNOT_CHECKS = ('UnitCheckGood', 'UnitCheckBad', 'UnitCheckTrap', 'UnitCheckDot', 'UnitCheckString', 'UnitBadOff')


def _an_experiment(model):
    """注釈の無い AnnotNoExp と、構文の誤りの BrokenAnnot は、AnnotPlain の値で動かす。"""
    return experiment_of(ANNOT, 'AnnotPlain' if model in ('AnnotNoExp', 'BrokenAnnot') else model)


def _an_run(model, flags=''):
    """experiment の値と method を明示して動かす（版の既定に任せない）。"""
    e = _an_experiment(model)
    run = O.run_language_model(ANNOT, model, stop_time=e['stop'], tolerance=e['tolerance'], intervals=int(round((e['stop'] - e['start']) / e['interval'])), method=METHOD, flags=flags)
    say(run)
    return run


def _an_defaults(model, **given):
    """引数を渡さずに動かす（omc が experiment の注釈か自分の既定を使う。method も任せる）。"""
    run = O.run_language_model(ANNOT, model, method=None, defaults=True, **{'stop_time': None, 'tolerance': None, 'intervals': None, **given})
    say(run)
    return run


def _an_line(model, text):
    """起きたことを CI のログに残す（say は、結果が出たモデルの simulate の messages を出さない）。"""
    for line in str(text).splitlines():
        if line.strip():
            print(f'LANG-DIAG|{model}|{line.rstrip().replace("Error:", "Error -")}')


def _an_note(name):
    """落とさない記録の Check（版で変わる形）。"""
    return Check(name, 0.0, 0.0, 0.0, True)


def annot_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。"""
    out = []
    tol = tolerance_of(ANNOT, 'AnnotPlain')
    for r in read_rows(ANNOT, 'counts.csv'):
        if r['equations'] == '':
            continue
        want = 3.0 if r['model'] in ('UnitCheckDot', 'UnitCheckString') else 2.0
        out += [compare(f"{r['model']}{r['flags']} の式の数", want, float(r['equations']), 0), compare(f"{r['model']}{r['flags']} の変数の数", want, float(r['variables']), 0)]
    for r in read_rows(ANNOT, 'accuracy.csv'):
        if r['model'] != 'AnnotFlags':
            out.append(at_most(f"{r['model']} の T の最大誤差（全部の行）", float(r['max_T_error_all_rows']), tol))
    out += [at_most(f"{r['model']}{r['flags']} の T の差（AnnotPlain との最大差、全部の行）", float(r['max_T_difference_vs_AnnotPlain']), tol) for r in read_rows(ANNOT, 'hide.csv')]
    for r in read_rows(ANNOT, 'override.csv'):
        out.append(compare(f"{r['model']} の -override=Q=1000 の最後の T", float(r['T_last_exact_Q1000'] if r['model'] == 'AnnotPlain' else r['T_last_exact_Q500']), float(r['T_last']), tol))
    for r in read_rows(ANNOT, 'units.csv'):
        if r['max_T_error_all_rows'] != '':
            out.append(at_most(f"{r['model']} の T の最大誤差（全部の行）", float(r['max_T_error_all_rows']), ANNOT_UNIT_TOL))
        if r['max_T_difference_vs_UnitRoomPlain'] != '' and r['model'] != 'UnitTrapWrong':
            out.append(at_most(f"{r['model']} の T の差（UnitRoomPlain との最大差、全部の行）", float(r['max_T_difference_vs_UnitRoomPlain']), ANNOT_UNIT_TOL))
    return out


def annot_live_room():
    """同じ式の部屋: 式と変数の数、T の厳密解との最大誤差（全部の行）、AnnotPlain との T の差。列は time と T（状態）だけを必須で読む。"""
    out = []
    plain = None
    tol = tolerance_of(ANNOT, 'AnnotPlain')
    for m in ANNOT_STRICT:
        run = _an_run(m)
        out += [compare(f'{m} の式の数', 2.0, float(run['check']['equations'] if run['check']['equations'] is not None else -1), 0),
                compare(f'{m} の変数の数', 2.0, float(run['check']['variables'] if run['check']['variables'] is not None else -1), 0)]
        res = result_of(run, out)
        if res is None or not need_columns(run, ['time', 'T'], out):
            continue
        out.append(at_most(f'{m} の T の厳密解との最大誤差（全部の行）', AN.room_error(res), tol))
        if m != 'AnnotHide' and need_columns(run, ['Qloss'], out):          # S273: 1.27.2 の csv にも在った（計算された変数）。HideResult の列は無い
            out.append(at_most(f'{m} の Qloss = G (T - Tout) の厳密解との最大誤差（全部の行）', max(abs(v - AN.qloss_exact(x)) for x, v in zip(res['time'], res['Qloss'])), AN.G * tol))
        if m == 'AnnotPlain':
            plain = res
        elif plain is not None:
            out.append(at_most(f'{m} と AnnotPlain の T の最大差（全部の行。同じ式なら同じ結果）', AN.max_difference(plain, res), 2 * tol))
    return out


def annot_live_broken():
    """構文の誤り（experiment の StopTime に値が無い）は、どの版でも結果を出さない。診断の文面は見ない。"""
    run = _an_run('BrokenAnnot')
    return [Check('BrokenAnnot は結果を出さない', 0.0, 1.0 if run['result'] is not None else 0.0, 0.0, run['result'] is None and not run['ok'])]


def annot_live_units():
    """単位の型で書いた部屋: 式と変数の数、T（K）の厳密解との最大誤差、displayUnit・quantity・min を付けても同じ結果、罠の値（22 を K と読む）。"""
    out = []
    plain = None
    got = {}
    for m in ANNOT_UNITS:
        run = _an_run(m)
        out += [compare(f'{m} の式の数', 2.0, float(run['check']['equations'] if run['check']['equations'] is not None else -1), 0),
                compare(f'{m} の変数の数', 2.0, float(run['check']['variables'] if run['check']['variables'] is not None else -1), 0)]
        res = result_of(run, out)
        if res is None or not need_columns(run, ['time', 'T'], out):
            continue
        tset = AN.TSET_WRONG if m == 'UnitTrapWrong' else AN.TSET_K
        out.append(at_most(f'{m} の T（K）の厳密解との最大誤差（全部の行）', AN.unit_room_error(res, tset), ANNOT_UNIT_TOL))
        if need_columns(run, ['Q'], out):          # S273: 1.27.2 の csv にも在った（計算された変数）
            out.append(at_most(f'{m} の Q = Kp (Tset - T) の厳密解との最大誤差（全部の行）', max(abs(v - AN.unit_q_exact(x, tset)) for x, v in zip(res['time'], res['Q'])), AN.KP * ANNOT_UNIT_TOL))
        got[m] = res
        if m == 'UnitRoomPlain':
            plain = res
        elif plain is not None and m != 'UnitTrapWrong':
            out.append(at_most(f'{m} と UnitRoomPlain の T の最大差（全部の行。displayUnit・quantity・min は式を変えない）', AN.max_difference(plain, res), ANNOT_UNIT_TOL))
    if 'UnitTrapWrong' in got and 'UnitTrapRight' in got:
        out.append(Check('罠: 22 を K と読んだ室温（最後）は、K で書いた室温より 100 K 以上低い', 100.0, got['UnitTrapRight']['T'][-1] - got['UnitTrapWrong']['T'][-1], 0.0,
                         got['UnitTrapRight']['T'][-1] - got['UnitTrapWrong']['T'][-1] >= 100.0))
    return out


def annot_live_all():
    """STRICT の照合（omc が動く）。必須は、式と変数の数、状態 T と計算された Qloss・Q の厳密解との差、同じ式のモデルどうしの差、旗・ベンダー・uses を付けた室の T、構文の誤りが結果を出さないこと（1.27.2 の run で在ると確かめたものだけ）。"""
    return guarded('annot の部屋', annot_live_room) + guarded('annot の旗・ベンダー・uses', annot_live_variants) + guarded('annot の壊した例', annot_live_broken) + guarded('annot の単位', annot_live_units)


def _an_hide():
    """HideResult = true で Qloss の列が消えるか。-ignoreHideResult で戻るか。起きたことだけ。"""
    out = []
    plain = _an_run('AnnotPlain')
    hide = _an_run('AnnotHide')
    if plain['result'] is not None and hide['result'] is not None:
        a, b = 'Qloss' in plain['result'], 'Qloss' in hide['result']
        _an_line('AnnotHide', f'HideResult: Qloss column in AnnotPlain {a}, in AnnotHide {b}')
        out.append(_an_note(f'Qloss の列: 注釈なし {"在る" if a else "無い"}、HideResult = true {"在る" if b else "無い"}（起きたことだけ）'))
    shown = _an_run('AnnotHide', flags='-ignoreHideResult')
    if shown['result'] is not None:
        c = 'Qloss' in shown['result']
        _an_line('AnnotHide', f'-ignoreHideResult: Qloss column {c}')
        out.append(_an_note(f'-ignoreHideResult を付けると Qloss の列は {"在る" if c else "無い"}（起きたことだけ）'))
    return out


def _an_override():
    """Evaluate = true の Q は -override で変わるか。起きたことだけ。"""
    out = []
    for m in ('AnnotPlain', 'AnnotEval'):
        run = _an_run(m, flags='-override=Q=1000')
        _an_line(f'{m}+override', 'sim_messages: ' + run['sim_messages'].replace('\n', ' / '))
        if run['result'] is not None and need_columns(run, ['T'], out):
            last = run['result']['T'][-1]
            out.append(_an_note(f'{m} に -override=Q=1000: 最後の T = {last:.4f}（Q = 500 のとき {AN.room_exact(AN.STOP):.4f}、1000 のとき {AN.room_exact(AN.STOP, 1000.0):.4f}）'))
    return out


def _an_defaults_cases():
    """experiment の既定が simulate に使われるか。引数を渡すと勝つか。注釈が無いときの omc の既定。起きたことだけ。"""
    out = []
    for model, given in (('AnnotPlain', {}), ('AnnotPlain', {'stop_time': 10000.0}), ('AnnotPlain', {'tolerance': 1e-6}), ('AnnotNoExp', {})):
        run = _an_defaults(model, **given)
        o = AN.parse_options(run['sim_options'])
        last = run['result']['time'][-1] if run['result'] is not None else None
        text = f'{model} {given or "no arguments"}: stopTime {o.get("stopTime")}, numberOfIntervals {o.get("numberOfIntervals")}, tolerance {o.get("tolerance")}, last time {last}'
        _an_line(model, 'defaults: ' + text)
        out.append(_an_note(text))
    return out


def annot_live_variants():
    """旗・ベンダー固有の注記・uses を付けた同じ式の部屋（S273: 1.27.2 でも結果が出て、T の誤差が手元と同じ形だった）。
    T は必須（旗の室は euler の誤差 0.094 度、ほかは厳密解との差が許容の中）。警告の文と実行の旗は LANG-DIAG に出すだけ。"""
    out = []
    tol = tolerance_of(ANNOT, 'AnnotPlain')
    for m in ('AnnotFlags', 'AnnotVendor', 'AnnotUsesOld', 'AnnotUsesNone'):
        run = _an_run(m)
        out += [compare(f'{m} の式の数', 2.0, float(run['check']['equations'] if run['check']['equations'] is not None else -1), 0),
                compare(f'{m} の変数の数', 2.0, float(run['check']['variables'] if run['check']['variables'] is not None else -1), 0)]
        res = result_of(run, out)
        if res is None or not need_columns(run, ['time', 'T'], out):
            continue
        err = AN.room_error(res)
        _an_line(m, f'T max error {err:.3e}; simulationOptions: {run["sim_options"]}')
        if m == 'AnnotFlags':
            _an_line(m, f'statistics in messages: {"STATISTICS" in run["sim_messages"]}')
            out.append(compare(f'{m} の T の最大誤差（全部の行。注釈の euler の誤差）', ANNOT_EULER_ERROR, err, ANNOT_EULER_TOL))
        else:
            out.append(at_most(f'{m} の T の厳密解との最大誤差（全部の行）', err, tol))
    return out


def _an_unit_checks():
    """単位の検査: 警告が出るか（UnitCheckBad・UnitBadOff）、罠・単位の文字列で出るか。起きたことだけ。"""
    out = []
    for m in ANNOT_CHECKS:
        run = _an_run(m)
        warned = 'INCONSISTENT' in run['diag']
        stages = [k for k, v in run['stages'].items() if 'INCONSISTENT' in v]
        _an_line(m, f'unit warning: {warned}, stages: {stages}, warnings: {run["diag"].count("Warning:")}')
        out.append(_an_note(f'{m}: 単位の不一致の警告 {"あり" if warned else "なし"}（出た段 {stages or "なし"}。起きたことだけ）'))
    return out


def annot_live_version_dependent():
    """版で変わる形。起きたことを LANG-DIAG に出し、落とさない（STRICT は要求しない）。"""
    return (guarded('annot の HideResult', _an_hide) + guarded('annot の Evaluate', _an_override) + guarded('annot の experiment の既定', _an_defaults_cases)
            + guarded('annot の単位の検査', _an_unit_checks))


def annot_unit_rows():
    """対話の表: 設定温度 (℃) ごとの (K で書いた設定温度, 最後の室温 K, 最後の室温 ℃)。22 を K と読む罠を含む。omc なし。"""
    rows = []
    for c in (18.0, 20.0, 22.0, 24.0):
        tset = AN.ZERO_C + c
        t = AN.unit_room_exact(AN.USTOP, tset)
        rows.append((c, tset, t, AN.to_celsius(t)))
    wrong = AN.unit_room_exact(AN.USTOP, AN.TSET_WRONG)
    rows.append((22.0, AN.TSET_WRONG, wrong, AN.to_celsius(wrong)))
    return rows


# --- Documentation 注釈（S273。language L3-4） ---
# DocRoom・DocPkg.Room は AnnotPlain と同じ式の部屋で、Documentation の文字列だけが違う。BrokenDoc は info の文字列に \ の無い " を書いた構文の誤り。
# STRICT が必須にするのは、式と変数の数、状態 T の厳密解との差、2 つの部屋の T の差、構文の誤りが結果を出さないこと（1.27.2 の run 52521479302 で動いた）と、API の戻り値の一部（下）。
# getDocumentationAnnotation などの戻り値は、S281 から必須（手元の 1.28.0-dev と CI の 1.27.2 で同じだった量だけ。doc_live_api の説明）。3 つ目の infoHeader は 1.27.2 で読んでいないので見ない

DOC_ROOMS = ('DocRoom', 'DocPkg.Room')


def doc_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。式と変数の数、T の厳密解との差、.mo に書いた文字列と API が返した文字列の同じさ、タグの数。omc を使わない。"""
    out = []
    tol = tolerance_of(ANNOT, 'AnnotPlain')
    for r in read_rows(ANNOT, 'doc_runs.csv'):
        if r['equations'] == '':
            continue
        out += [compare(f"{r['model']} の式の数", 2.0, float(r['equations']), 0), compare(f"{r['model']} の変数の数", 2.0, float(r['variables']), 0),
                at_most(f"{r['model']} の T の最大誤差（全部の行）", float(r['max_T_error_all_rows']), tol)]
        if r['max_T_difference_vs_AnnotPlain'] != '':
            out.append(at_most(f"{r['model']} と AnnotPlain の T の最大差（全部の行）", float(r['max_T_difference_vs_AnnotPlain']), tol))
    src = {**AN.documentation_sources('DocRoom'), **AN.documentation_sources('DocPkg')}
    for r in read_rows(ANNOT, 'doc.csv'):
        want = src.get(r['class'], {'info': '', 'revisions': ''})
        tags = AN.html_counts(want['info'])
        out += [compare(f"{r['class']} の info の文字数（.mo に書いた数と API が返した数）", float(len(want['info'])), float(r['api_info_chars']), 0),
                compare(f"{r['class']} の revisions の文字数", float(len(want['revisions'])), float(r['api_revisions_chars']), 0),
                compare(f"{r['class']} の info の li の数", float(tags['li']), float(r['li']), 0)]
    return out


def doc_live_room():
    """Documentation を付けた 2 つの部屋: 式と変数の数、T の厳密解との最大誤差（全部の行）、2 つの部屋の T の差。列は time と T（状態）だけを必須で読む。"""
    out, got = [], {}
    tol = tolerance_of(ANNOT, 'AnnotPlain')
    for m in DOC_ROOMS:
        run = _an_run(m)
        out += [compare(f'{m} の式の数', 2.0, float(run['check']['equations'] if run['check']['equations'] is not None else -1), 0),
                compare(f'{m} の変数の数', 2.0, float(run['check']['variables'] if run['check']['variables'] is not None else -1), 0)]
        res = result_of(run, out)
        if res is None or not need_columns(run, ['time', 'T'], out):
            continue
        out.append(at_most(f'{m} の T の厳密解との最大誤差（全部の行）', AN.room_error(res), tol))
        got[m] = res
    if len(got) == 2:
        out.append(at_most(f'{DOC_ROOMS[0]} と {DOC_ROOMS[1]} の T の最大差（全部の行。同じ式なら同じ結果）', AN.max_difference(got[DOC_ROOMS[0]], got[DOC_ROOMS[1]]), 2 * tol))
    return out


def doc_live_broken():
    """info の文字列に、\\ の無い " を書いた構文の誤りは、どの版でも結果を出さない。診断の文面は見ない。"""
    run = _an_run('BrokenDoc')
    return [Check('BrokenDoc は結果を出さない', 0.0, 1.0 if run['result'] is not None else 0.0, 0.0, run['result'] is None and not run['ok'])]


def doc_live_all():
    """STRICT の照合（omc が動く）。必須は、式と変数の数、状態 T の厳密解との差、2 つの部屋の T の差、構文の誤りが結果を出さないこと。API の戻り値は要求しない。"""
    return guarded('doc の部屋', doc_live_room) + guarded('doc の壊した例', doc_live_broken)


DOC_CLASS_SHOWN = ('DocPkg', 'DocPkg.UsersGuide', 'DocPkg.UsersGuide.Overview', 'DocPkg.UsersGuide.ReleaseNotes')      # list() が DocumentationClass = true を出すクラス（中のクラスを持つ DocPkg も含む）


def doc_live_api():
    """API の戻り値。クラスごとに LANG-DIAG に出し（info・revisions が .mo に書いた文字列と同じか、タグの数、クラスのコメント、Documentation の中の名前、list の文）、
    S281 から、手元の 1.28.0-dev と CI の 1.27.2（run 52521479302）で同じだった量を必須の照合にする: info と revisions が .mo に書いた文字列と同じこと（存在しないクラスと
    Documentation の無いクラスは空）、クラスのコメントと Documentation の名前の一覧が記録（doc.csv）と同じこと、list が DocumentationClass = true を出すクラスが決まった 4 つだけであること。
    戻り値の 3 つ目（infoHeader）は 1.27.2 で読んでいないので見ない。"""
    out = []
    src = {**AN.documentation_sources('DocRoom'), **AN.documentation_sources('DocPkg')}
    rec = {r['class']: r for r in read_rows(ANNOT, 'doc.csv')}
    for first, cls in AN.DOC_CLASSES:
        q = O.query_language_model(ANNOT, first, AN.doc_statements(cls, [f'list({cls})']), files=AN.DOC_FILES)
        info, rev = q['files'].get('info.html') or '', q['files'].get('rev.html') or ''
        want = src.get(cls, {'info': '', 'revisions': ''})
        shown = 'DocumentationClass = true' in q['outputs'][-1]
        _an_line(cls, f'Documentation: info equal {info == want["info"]} ({len(info)} of {len(want["info"])} chars); revisions equal {rev == want["revisions"]} ({len(rev)} of {len(want["revisions"])} chars)')
        _an_line(cls, f'tags: {AN.html_counts(info)}')
        _an_line(cls, f'class comment: {q["outputs"][4]}')
        _an_line(cls, f'Documentation modifier names: {q["outputs"][5]}; list shows Documentation: {bool(re.search(r"Documentation\s*[(]", q["outputs"][-1]))}, DocumentationClass: {shown}')
        comment = q['outputs'][4].strip()
        comment = comment[1:-1] if comment.startswith('"') and comment.endswith('"') else comment
        names = re.findall(r'"([^"]*)"', q['outputs'][5])
        out += [Check(f'{cls}: API が返した info は .mo に書いた文字列と同じ（{len(want["info"])} 文字）', float(len(want['info'])), float(len(info)), 0.0, info == want['info']),
                Check(f'{cls}: API が返した revisions は .mo に書いた文字列と同じ（{len(want["revisions"])} 文字）', float(len(want['revisions'])), float(len(rev)), 0.0, rev == want['revisions']),
                Check(f'{cls}: list は DocumentationClass = true を{"出す" if cls in DOC_CLASS_SHOWN else "出さない"}', 1.0 if cls in DOC_CLASS_SHOWN else 0.0, 1.0 if shown else 0.0, 0.0, shown == (cls in DOC_CLASS_SHOWN)),
                Check(f'{cls}: クラスのコメントは記録と同じ', 0.0, 0.0, 0.0, comment == rec[cls]['class_comment']),
                Check(f'{cls}: Documentation の名前の一覧は記録と同じ（{rec[cls]["modifier_names"] or "なし"}）', 0.0, 0.0, 0.0, ' '.join(names) == rec[cls]['modifier_names'])]
    return out


# --- analysis（S275。language L1-6・L2-10） ---
# L1-6: 小さな部屋（1 室・2 室）と、PID を式で書いて閉じた形（P・PI・PID）と、放射の部屋を、omc の linearize で A・B・C・D にして、手計算の行列と照合する。
# L2-10: A から極（固有値）・伝達関数・ステップ応答を、標準ライブラリだけの Python で求め、omc の時間応答と照合する。
# STRICT が必須にするのは、式と変数の数、状態の時間応答の（手計算の行列から作った）ステップ応答との最大誤差、放射の部屋の T の RK4 との最大誤差と、
# S283 から linearize の結果のうち、CI の omc 1.27.2（run 52532929014）と手元の 1.28.0-dev.beta.2 で同じだった量: 状態・入力・出力の数と名前の並び、手計算の行列との要素ごとの相対差、
# 放射の部屋の A・B と線形化した点、記号の線形化。linearize の起きたこと（行列の値・ファイルの形）は、これまでどおり LANG-DIAG に出す（1.27.2 と手元で 2 つの要素の最後の桁が違った）。
# 必須にしないのは、linearize が出すメッセージの文（`Linearization will be performed ...`）。1.27.2 のログに無い。

import analysis as AL  # noqa: E402

ANALYSIS = 'analysis'
AL_COUNTS = {'LinRoom1': 3, 'LinRoom2': 4, 'LinLoopP': 4, 'LinLoopPI': 6, 'LinLoopPID': 7, 'LinNoIO': 3, 'LinRad': 3}      # 式の数 = 変数の数
AL_RESPONSE = ('LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID')
AL_HAND = {'LinRoom1': AL.room1_hand, 'LinRoom2': AL.room2_hand, 'LinLoopP': lambda: AL.loop_hand('P'), 'LinLoopPI': lambda: AL.loop_hand('PI'), 'LinLoopPID': lambda: AL.loop_hand('PID')}
AL_GAIN = {'LinRoom1': 0.5, 'LinRoom2': 0.5, 'LinLoopP': 1.0, 'LinLoopPI': 1.0, 'LinLoopPID': 1.0}      # 入力の高さ（部屋は u(start = 0.5)、閉ループは r(start = 1)）
AL_COLUMN = {'LinRoom1': 'T', 'LinRoom2': 'Tbedroom', 'LinLoopP': 'T', 'LinLoopPI': 'T', 'LinLoopPID': 'T'}
AL_RAD_TOL = 1e-5        # K。Tolerance 1e-10 は 300 K の値には相対 3e-10 程度で、手元の測定の最大誤差は 7.7e-8 K
AL_LIN_RTOL = 1e-4       # 数値の線形化（有限差分）の要素ごとの相対誤差の許容。最大は 9.25e-6（手元・1.27.2 とも。LinLoopPID）で、許容はその 10.8 倍。1e-5 の桁の誤差は通し、1e-3 の誤りは落とす
AL_SYMBOLIC_RTOL = 1e-12  # 記号の線形化（--generateSymbolicLinearization）の相対誤差の許容。最大は 1.8e-16（手元・1.27.2 とも）で、許容は 4 桁上。絶対の許容は付けない（6e-7 の要素も相対で見る）
AL_RESP_OMC_TOL = 1e-4   # 線形化した行列から作ったステップ応答と omc の時間応答の最大差の許容（有限差分の誤差が時間応答に出る。手元の測定の最大は 2.7e-6）
AL_STATES = {'LinRoom1': 'T', 'LinRoom2': 'Tbedroom Tliving', 'LinLoopP': 'T', 'LinLoopPI': 'T xI', 'LinLoopPID': 'T xI xf', 'LinRad': 'T', 'LinNoIO': 'T'}
AL_IO = {'LinRoom1': ('u', 'y'), 'LinRoom2': ('u', 'y'), 'LinLoopP': ('r', 'y'), 'LinLoopPI': ('r', 'y'), 'LinLoopPID': ('r', 'y'), 'LinRad': ('u', 'y'), 'LinNoIO': ('', '')}      # 入力・出力の名前（無ければ ''）


AL_RUNS = {}      # analysis_live_all の 1 回の呼び出しの中だけの、omc の実行の結果（同じモデルを同じ引数で 2 回掛けない。S276 の依頼）


def _al_run(model, mods='', simulate=True, linearize_at=None, options=''):
    """experiment の値と method を明示して動かす。linearize_at を渡すと、同じ omc の実行の中で線形化もする（その結果は必須にしない）。
    同じ (model, mods, linearize_at, options) は、analysis_live_all の中では 1 回しか動かさない（simulate の結果を持つ実行を、線形化だけの要求にも使う）。"""
    key = (model, mods, linearize_at, options)
    if key in AL_RUNS and (AL_RUNS[key]['simulate'] or not simulate):
        return AL_RUNS[key]
    run = _al_run_omc(model, mods, simulate, linearize_at, options)
    AL_RUNS[key] = run
    return run


def _al_run_omc(model, mods='', simulate=True, linearize_at=None, options=''):
    e = experiment_of(ANALYSIS, model)
    extra = {'linearize_at': linearize_at} if linearize_at is not None else {}
    if linearize_at is not None:
        options = f'{AL.DUMP_FLAG} {options}'.strip()      # 1.27 の手引きは、この旗の既定を none と書く。ファイルを書かせる形を明示する
    if options:
        extra['options'] = options
    run = O.run_language_model(ANALYSIS, model, mods=mods, stop_time=e['stop'], tolerance=e['tolerance'], intervals=int(round((e['stop'] - e['start']) / e['interval'])), method=METHOD,
                               simulate=simulate, **extra)
    say(run)
    if run.get('result') is not None:
        times = run['result']['time']
        print(f'LANG-DIAG|{label_of(run)}|rows: {len(times)}, last time: {times[-1]}')       # 行数は版・設定で変わりうる（最後の時刻が 2 行ある。L2-12）。1.27.2 の行数は run 52568212029 のログで確かめた（8 回とも 102 行、最後の時刻 20000.0。S289）
    return run


def al_relative_ok(got, want, rtol=AL_LIN_RTOL, atol=1e-12):
    """行列 got の要素が、want の要素と相対 rtol 以内か（want が 0 の要素は絶対 atol 以内）。"""
    return all(abs(a - b) <= rtol * abs(b) + atol for rg, rw in zip(got, want) for a, b in zip(rg, rw)) and len(got) == len(want)


def al_worst_relative(got, want):
    return max([abs(a - b) / abs(b) if b else abs(a) for rg, rw in zip(got, want) for a, b in zip(rg, rw)] + [0.0])


def _al_counts(model, run, out, label=None):
    want = float(AL_COUNTS[model.split('(')[0]])
    c = run['check']
    out += [compare(f'{label or model} の式の数', want, float(c['equations'] if c['equations'] is not None else -1), 0),
            compare(f'{label or model} の変数の数', want, float(c['variables'] if c['variables'] is not None else -1), 0)]


def analysis_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。"""
    out = []
    counts = {r['case']: r for r in read_rows(ANALYSIS, 'counts.csv')}
    lin = read_json(ANALYSIS, 'linearize.json')
    for case, r in counts.items():
        base = case.split('(')[0].split('@')[0].split('+')[0]
        out += [compare(f'{case} の式の数', float(AL_COUNTS[base]), float(r['equations']), 0), compare(f'{case} の変数の数', float(AL_COUNTS[base]), float(r['variables']), 0)]
        if base in AL_STATES:
            out.append(Check(f'{case} の状態の並び（名前順）', 0.0, 0.0, 0.0, r['states'] == AL_STATES[base]))
        if base in AL_IO:
            out.append(Check(f'{case} の入力・出力の名前', 0.0, 0.0, 0.0, (r['inputs'], r['outputs']) == AL_IO[base]))
    for case, hand in (('LinRoom1', AL.room1_hand()), ('LinRoom2', AL.room2_hand()), ('LinLoopP', AL.loop_hand('P')), ('LinLoopPI', AL.loop_hand('PI')), ('LinLoopPID', AL.loop_hand('PID'))):
        for name in 'ABCD':
            out.append(Check(f'{case} の {name}（手計算との要素ごとの最大の相対差）', 0.0, al_worst_relative(lin[case][name], hand[name]), AL_LIN_RTOL, al_relative_ok(lin[case][name], hand[name])))
    sym = lin['LinLoopPID+symbolic']
    for name in 'ABCD':
        out.append(Check(f'LinLoopPID の記号の線形化の {name}（手計算との要素ごとの最大の相対差）', 0.0, al_worst_relative(sym[name], AL.loop_hand('PID')[name]), 1e-12, al_relative_ok(sym[name], AL.loop_hand('PID')[name], 1e-12)))
    for r in read_rows(ANALYSIS, 'response.csv'):
        tol = tolerance_of(ANALYSIS, r['model'])
        out += [at_most(f"{r['model']} の {r['column']} の最大誤差（手計算の行列の伝達関数のステップ応答、全部の行）", float(r['max_error_vs_tf_of_hand_matrices']), tol),
                at_most(f"{r['model']} の {r['column']} の最大差（omc の行列の伝達関数のステップ応答、全部の行）", float(r['max_error_vs_tf_of_omc_matrices']), AL_RESP_OMC_TOL)]
    for r in read_rows(ANALYSIS, 'rad.csv'):
        tag = f"LinRad({r['mods']})@{float(r['linearized_at']):g}"
        t = float(r['T_at_linearization_omc'])
        out += [at_most(f'{tag} の T の最大誤差（RK4、全部の行）', float(r['max_T_error_all_rows']), AL_RAD_TOL), compare(f'{tag} の線形化した時刻の T', float(r['T_reference']), t, AL_RAD_TOL),
                Check(f'{tag} の A（-(4 Gr T^3 + Gc)/C との相対差）', 0.0, abs(float(r['A_omc']) - AL.rad_a(t)) / abs(AL.rad_a(t)), AL_LIN_RTOL, al_relative_ok([[float(r['A_omc'])]], [[AL.rad_a(t)]])),
                Check(f'{tag} の B（1/C との相対差）', 0.0, abs(float(r['B_omc']) - AL.RAD_B) / AL.RAD_B, AL_LIN_RTOL, al_relative_ok([[float(r['B_omc'])]], [[AL.RAD_B]]))]
    for r in read_rows(ANALYSIS, 'sweep.csv'):
        kind = 'P' if r['model'] == 'LinLoopP' else 'PI'
        small = min(abs(x) for x in AL.eigenvalues(AL.loop_hand(kind, kp=float(r['Kp']))['A']))
        out.append(Check(f"{r['model']}(Kp={r['Kp']}) の極（omc の A と手計算の A の固有値の最大差）", 0.0, float(r['max_pole_diff']), AL_LIN_RTOL * small, float(r['max_pole_diff']) <= AL_LIN_RTOL * small))
    for r in read_rows(ANALYSIS, 'poles.csv'):
        h = complex(float(r['hand_re']), float(r['hand_im']))
        out.append(Check(f"{r['model']} の極 {r['index']}（omc の A の固有値と手計算の A の固有値の差）", 0.0, float(r['abs_diff']), AL_LIN_RTOL * abs(h), float(r['abs_diff']) <= AL_LIN_RTOL * abs(h)))
    return out


def analysis_live_response():
    """部屋と閉ループ: 式と変数の数、状態の時間応答と、手計算の行列の伝達関数のステップ応答との最大誤差（全部の行）。"""
    out = []
    for m in AL_RESPONSE:
        run = _al_run(m, linearize_at=0.0)
        _al_counts(m, run, out)
        res = result_of(run, out)
        if res is None or not need_columns(run, ['time', AL_COLUMN[m]], out):
            continue
        y = AL.step_of(AL_HAND[m](), res['time'], AL_GAIN[m])
        out.append(at_most(f'{m} の {AL_COLUMN[m]} の最大誤差（手計算の行列の伝達関数のステップ応答、全部の行）', max(abs(v - e) for v, e in zip(res[AL_COLUMN[m]], y)), tolerance_of(ANALYSIS, m)))
    return out


def analysis_live_rad():
    """放射の部屋: 式と変数の数と、T の RK4 との最大誤差（全部の行）。T0 = 300・350 の 2 つ。"""
    out = []
    for t0 in (300.0, 350.0):
        mods = f'T0={t0:g}'
        run = _al_run('LinRad', mods, linearize_at=0.0)
        _al_counts('LinRad', run, out, f'LinRad({mods})')
        res = result_of(run, out)
        if res is None or not need_columns(run, ['time', 'T'], out):
            continue
        ref = AL.rad_series(res['time'], t0)
        out.append(at_most(f'LinRad({mods}) の T の最大誤差（RK4、全部の行）', max(abs(v - e) for v, e in zip(res['T'], ref)), AL_RAD_TOL))
    return out


def analysis_live_noio():
    """入力も出力も持たない部屋: 検査は通り（式と変数の数は 3）、状態 T は一定の入力 0.5 の部屋の厳密解と合う。"""
    out = []
    run = _al_run('LinNoIO', linearize_at=0.0)
    _al_counts('LinNoIO', run, out)
    res = result_of(run, out)
    if res is not None and need_columns(run, ['time', 'T'], out):
        out.append(at_most('LinNoIO の T の最大誤差（厳密解、全部の行）', AL.column_error(res, 'T', AL.room1_exact), tolerance_of(ANALYSIS, 'LinNoIO')))
    return out


def analysis_live_all():
    """STRICT の照合（omc が動く）。必須は、式と変数の数、状態の時間応答の誤差、放射の部屋の T の誤差と、linearize の結果のうち 1.27.2 と手元で同じだった量（_al_required）。
    linearize の結果は、同じ omc の呼び出しで得て、起きたことを LANG-DIAG に出す。
    omc の呼び出しは 10 回: 部屋と閉ループ 5、放射 2、入出力の無い部屋 1（どれも simulate と linearize を 1 回に）、放射の 20000 s での線形化 1、記号の線形化 1。"""
    AL_RUNS.clear()
    try:
        return (guarded('analysis の部屋と閉ループ', analysis_live_response) + guarded('analysis の放射の部屋', analysis_live_rad) + guarded('analysis の入出力の無い部屋', analysis_live_noio)
                + analysis_live_linearize())
    finally:
        AL_RUNS.clear()


def _al_same(name, got, want):
    return Check(f'{name}（今 {got}、期待 {want}）', 1.0, 1.0 if got == want else 0.0, 0.0, got == want)


def _al_required(label, model, mods, at, ss, symbolic):
    """linearize の結果のうち必須の量（S283）。CI の omc 1.27.2 と手元の 1.28.0-dev.beta.2 で同じだったもの: 状態・入力・出力の数と名前の並び、手計算の行列との要素ごとの最大の相対差
    （数値の線形化は AL_LIN_RTOL、記号の線形化は AL_SYMBOLIC_RTOL）、放射の部屋の線形化した点の T と A・B の式との相対差。"""
    states = AL_STATES[model].split()
    inp, outp = AL_IO[model]
    out = [_al_same(f'{label} の状態・入力・出力の数（n, m, p）', (ss['n'], ss['m'], ss['p']), (len(states), int(bool(inp)), int(bool(outp)))),
           _al_same(f'{label} の状態・入力・出力の名前の並び', (ss['states'], ss['inputs'], ss['outputs']), (states, [inp] if inp else [], [outp] if outp else []))]
    rtol, atol = (AL_SYMBOLIC_RTOL, 0.0) if symbolic else (AL_LIN_RTOL, 1e-12)
    hand = AL_HAND[model]() if model in AL_HAND else AL.room1_hand() if model == 'LinNoIO' else None      # 入力・出力の無い部屋は、A だけが 1 室と同じ
    if hand is not None:
        for k in ('A',) if model == 'LinNoIO' else 'ABCD':
            out.append(Check(f'{label} の {k}（手計算との要素ごとの最大の相対差）', 0.0, al_worst_relative(ss[k], hand[k]), rtol, al_relative_ok(ss[k], hand[k], rtol, atol)))
    if model == 'LinRad':
        t0 = float(mods.split('=')[1])
        point = ss['x0'][0]
        want_a, a, b = AL.rad_a(point), ss['A'][0][0], ss['B'][0][0]
        out += [compare(f'{label} の線形化した点の T', AL.rad_series([at], t0)[0], point, AL_RAD_TOL),
                Check(f'{label} の A（-(4 Gr T^3 + Gc)/C との相対差）', 0.0, abs(a - want_a) / abs(want_a), AL_LIN_RTOL, al_relative_ok([[a]], [[want_a]])),
                Check(f'{label} の B（1/C との相対差）', 0.0, abs(b - AL.RAD_B) / AL.RAD_B, AL_LIN_RTOL, al_relative_ok([[b]], [[AL.RAD_B]]))]
    return out


def _al_observe(model, mods='', at=0.0, options='', label=None):
    """linearize の結果を LANG-DIAG に出し、必須の量（_al_required）を照合する。返り値は [起きたことの記録, 必須の照合…]。
    ファイルが無いのは、1.27.2 でも書いたので、落ちる照合 1 つ。値の言い方・最後の桁の違いは、記録だけ（落とさない）。"""
    label = label or (model + (f'({mods})' if mods else '') + (f'@{at:g}' if at else '') + (' symbolic' if options else ''))
    run = _al_run(model, mods, simulate=False, linearize_at=at, options=options)
    text = run.get('linearized') or ''
    if not text.strip():
        _an_line(label, 'linearize: no linearized_model.mo was written')
        return [_an_note(f'{label}: linearize はファイルを書かなかった（起きたこと）'), Check(f'{label} の linearize はファイルを書かなかった', 1.0, 0.0, 0.0, False)]
    ss = AL.parse_linearized(text)
    _an_line(label, f'linearize: n={ss["n"]}, m={ss["m"]}, p={ss["p"]}, states={" ".join(ss["states"])}, inputs={" ".join(ss["inputs"])}, outputs={" ".join(ss["outputs"])}, x0={ss["x0"]}')
    for name in 'ABCD':
        _an_line(label, f'{name} = {ss[name]}')
    base = model
    note = ''
    if base in AL_HAND and ss['states'] == AL_HAND[base]()['states']:
        hand = AL_HAND[base]()
        worst = max(al_worst_relative(ss[k], hand[k]) for k in 'ABCD')
        note = f'、手計算との要素ごとの最大の相対差 {worst:.2e}'
        _an_line(label, f'worst relative difference to the hand matrices: {worst:.3e}')
    elif base in AL_HAND:
        _an_line(label, f'states differ from the hand order {AL_HAND[base]()["states"]}')
        note = f'、状態の並びが手計算（{" ".join(AL_HAND[base]()["states"])}）と違う'
    if model == 'LinRad':
        t = ss['x0'][0]
        _an_line(label, f'A = {ss["A"][0][0]:.6e}; -(4 Gr T^3 + Gc)/C at the linearization point {t:.6f} K = {AL.rad_a(t):.6e}')
        note += f'、A {ss["A"][0][0]:.4e}（T = {t:.4f} K の手計算 {AL.rad_a(t):.4e}）'
    return [_an_note(f'{label}: 状態 {" ".join(ss["states"])}、n={ss["n"]}・m={ss["m"]}・p={ss["p"]}{note}（起きたこと）')] + _al_required(label, model, mods, at, ss, bool(options))


def analysis_live_linearize():
    """linearize の結果（S283 から必須の量を含む）。起きたことを LANG-DIAG に出し、必須の量を照合する。analysis_live_all の中から呼ぶ（その実行の結果を使い回す）。"""
    out = []
    for m in AL_RESPONSE + ('LinNoIO',):
        out += guarded(f'analysis の linearize（{m}）', lambda m=m: _al_observe(m))
    for mods, at in (('T0=300', 0.0), ('T0=350', 0.0), ('T0=350', 20000.0)):
        out += guarded(f'analysis の linearize（LinRad {mods} {at:g}）', lambda mods=mods, at=at: _al_observe('LinRad', mods, at))
    out += guarded('analysis の linearize（記号の線形化）', lambda: _al_observe('LinLoopPID', options='--generateSymbolicLinearization'))
    return out


def analysis_pole_rows(kind, gains):
    """表: (Kp, 極の一覧)。手計算の行列の固有値（omc なし）。"""
    return [(kp, AL.eigenvalues(AL.loop_hand(kind, kp=kp)['A'])) for kp in gains]


def analysis_step_chart(kinds=('P', 'PI', 'PID'), kp=AL.KP, horizon=8000.0):
    """閉ループのステップ応答（高さ 1 K、手計算の行列の伝達関数から）。"""
    ts = [horizon * i / 200 for i in range(201)]
    colors = {'P': BLUE, 'PI': RED, 'PID': GREEN}
    series = [{'name': f'{k}', 'x': ts, 'y': AL.step_of(AL.loop_hand(k, kp=kp), ts), 'color': colors[k]} for k in kinds]
    return chart(series, title='Step response of the closed loop', desc='Room temperature for a 1 K step of the set point, for P, PI and PID control.',
                 x_label='time (s)', y_label='temperature rise (K)', y_min=0, y_max=2.0)


# --- compare（S283。language L2-12 結果の比較の作法） ---
# 手元の omc の記録（data/language-analysis/compare_*.csv）だけを使う。omc のセルは増やさない（STRICT の omc の呼び出しは analysis の 10 回のまま）。
# 3 つの結果: ref（200 区間・許容 1e-10）、coarse（30 区間）、tol6（許容 1e-6）。grid は ref から事象の行を除き、100 s ごとの行だけにした結果。
CMP_KEYS = ('coarse', 'tol6', 'grid')
CMP_LABEL = {'coarse': 'coarse（30 区間）', 'tol6': 'tol6（許容 1e-6）', 'grid': 'grid（ref の 100 s ごとの行だけ）'}
CMP_QUANTITIES = ('T の最大差（K）', 'heater の最大差', '切替の時刻の最大のずれ（s）', '行数の差', '最後の時刻の差（s）')
CMP_TIME_TOL = 1e-6        # s。2 つの実行は同じ事象の時刻を 1e-10 s ほどずらして書く
CMP_CACHE = {}


def compare_result(key):
    """key の結果 {'time', 'T', 'heater'}（compare_rows.csv）。'grid' は ref の 100 s ごとの行だけ。"""
    if key not in CMP_CACHE:
        if key == 'grid':
            ref = compare_result('ref')
            keep = [i for i, t in enumerate(ref['time']) if abs(t / 100 - round(t / 100)) < 1e-9]
            CMP_CACHE[key] = {c: [v[i] for i in keep] for c, v in ref.items()}
        else:
            res = {'time': [], 'T': [], 'heater': []}
            for r in read_rows(ANALYSIS, 'compare_rows.csv'):
                if r['key'] == key:
                    for c in res:
                        res[c].append(float(r[c] if c != 'time' else r['time']))
            CMP_CACHE[key] = res
    return CMP_CACHE[key]


def compare_value(quantity, key, hold=(), at='both'):
    """選んだ量の、ref との差。None は「測れない」（grid には事象の行が無く、切替の時刻が無い）。"""
    ref, new = compare_result('ref'), compare_result(key)
    if quantity == '行数の差':
        return float(abs(len(ref['time']) - len(new['time'])))
    if quantity == '最後の時刻の差（s）':
        return abs(ref['time'][-1] - new['time'][-1])
    if quantity == '切替の時刻の最大のずれ（s）':
        try:
            return max(AL.jump_time_errors(ref, new, 'heater', CMP_TIME_TOL))
        except ValueError:
            return None
    col = 'T' if quantity.startswith('T') else 'heater'
    return AL.compare_results(ref, new, [col], at=at, time_tol=CMP_TIME_TOL, hold=hold).diff[col].max


def compare_table(quantity, tol, hold=(), at='both'):
    """表: (結果の名前, 値, 許容, 判定)。判定は '通る' '落ちる' '測れない'。"""
    out = []
    for key in CMP_KEYS:
        v = compare_value(quantity, key, hold, at)
        out.append((CMP_LABEL[key], v, tol, '測れない' if v is None else ('通る' if v <= tol else '落ちる')))
    return out


def compare_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。"""
    out = []
    ref, coarse = compare_result('ref'), compare_result('coarse')
    for r in read_rows(ANALYSIS, 'compare_runs.csv'):
        out.append(at_most(f"{r['key']} の T の最大誤差（厳密解、全部の行）", float(r['max_T_error_all_rows']), SAFETY * float(r['tolerance'])))
    out.append(compare('ref の行数（events の記録と同じ設定）', float(len(read_rows('data', 'thermo_rows.csv'))), float(len(ref['time'])), 0))
    exact = lambda res: {'time': res['time'], 'T': [EV.temperature(t) for t in res['time']]}      # noqa: E731
    floor = AL.compare_results(exact(ref), exact(coarse), ['T']).diff['T'].max
    out.append(compare('coarse と ref の T の最大差（厳密解を同じ行で取って比べた補間の差）', floor, AL.compare_results(ref, coarse, ['T']).diff['T'].max, 1e-6))
    out.append(at_most('coarse と ref の切替の時刻のずれ（s）', max(AL.jump_time_errors(ref, coarse, 'heater', CMP_TIME_TOL)), 1e-6))
    out.append(at_most('ref の切替の時刻の誤差（厳密解、s）', max(abs(a - b[0]) for a, b in zip(AL.jump_times(ref, 'heater', 0.5), EV.switch_times())), 1e-3))
    return out


# --- events（S272。language L3-1 状態機械） ---
# 同じサーモスタットを when と Integer（SmWhen）・MSL の StateGraph（SmStateGraph）・仕様 17 章の状態機械（SmSpec）で書いた 3 本。
# STRICT で必須にするのは、SmWhen・SmStateGraph・SmSpec・SmSpec(dt=10) の式・変数の数、室温 T の厳密解との最大誤差、暖房の時間 onTime の最後の値、切り替えの回数（S279。1.27.2 の run 52516679096 で 4 本とも動いた）。
# 壊した 5 本は起きたことを LANG-DIAG に出すだけ（診断の有無は版で変わる。値は見ない）。
SM_SHARE = 'events/sm'
SM_TOL_SWITCH = 1e-3          # 入切の時刻の許容（s）。測った最大は 1.3e-5 s（事象の時刻は二分法で決まる）。時計の 1 周期（1 s）の取り違えよりずっと小さい
SM_GOOD = (('SmWhen', '', 'mode', 2.0, None), ('SmStateGraph', '', 'heating.active', 1.0, None), ('SmSpec', '', 'h', 1.0, 1.0), ('SmSpec', 'dt=10', 'h', 1.0, 10.0))
SM_EQUATIONS = (3, 57, 35, 35)      # SM_GOOD の式・変数の数（1.27.2 と手元で同じ）
SM_BROKEN = ('BrokenSmNoRoot', 'BrokenSmNoInitial', 'BrokenSmSamePriority', 'BrokenSmNoInitialState', 'BrokenSmNoClock')


def sm_switches(res, col, on_value):
    """入切の変数 col が変わった行の (時刻, 'on'|'off')。時刻 0 の行の変化（初期化）は数えない。"""
    t, v = res['time'], res[col]
    return [(t[i], 'on' if v[i] == on_value else 'off') for i in range(1, len(t)) if v[i] != v[i - 1] and t[i] > 0]


def sm_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。SmSpec の参照は、時計の tick に載った入切（language_events.clocked_*）。"""
    out = []
    for r in read_rows(EV_SHARE, 'sm_runs.csv'):
        if r['model'].startswith('Broken'):
            continue
        tag = r['model'] + (f"({r['mods']})" if r['mods'] else '')
        dt = float(r['mods'].split('=')[1]) if r['mods'] else (1.0 if r['model'] == 'SmSpec' else None)
        exact_on = EV.on_time(EV.STOP) if dt is None or r['model'] != 'SmSpec' else EV.clocked_on_time(EV.STOP, dt)
        out.append(compare(f'{tag} の入切の数', 7.0, float(r['switchings']), 0))
        out.append(compare(f'{tag} の積算時間（最後）', exact_on, float(r['onTime_end']), EV_TOL_TIME))
        out.append(at_most(f'{tag} の室温の最大誤差（全部の行）', float(r['max_T_error_all_rows']), EV_TOL_T))
        out.append(at_most(f'{tag} の入切の時刻の最大誤差', float(r['max_switch_time_error']), SM_TOL_SWITCH))
    return out


def _sm_say(label, text):
    print(f'LANG-DIAG|{label}|{text}')


def _sm_run(model, mods=''):
    run = run_language_model(SM_SHARE, model, mods=mods, flags=EV_STATS)
    _events_say(run)
    return run


def sm_live_required():
    """STRICT で必須: SmWhen（when と Integer）。式・変数の数 3、室温と積算時間は連続のサーモスタットの厳密解と合う。mode（Integer）の列は在れば最後の値を見る。"""
    out = []
    run = _sm_run('SmWhen')
    out += [compare('SmWhen の式の数', 3.0, float(run['check']['equations'] if run['check']['equations'] is not None else -1), 0),
            compare('SmWhen の変数の数', 3.0, float(run['check']['variables'] if run['check']['variables'] is not None else -1), 0)]
    _thermo_checks(run, out)
    if run['result'] is not None and 'mode' in run['result']:
        out.append(compare('SmWhen の最後の mode（1 = 休止）', 1.0, run['result']['mode'][-1], 0))
        _sm_say('SmWhen', f"switchings: {len(sm_switches(run['result'], 'mode', 2.0))}")
    return out


def _sm_strict(model, mods, col, on_value, dt, n):
    """STRICT で必須（S279）: 式・変数の数 n、室温の最大誤差（全部の行。連続の解、dt があれば時計の tick に載った解）、暖房の時間の最後の値、切り替えの数 7。
    許容は SmWhen と同じ（EV_TOL_T = 1e-6、EV_TOL_TIME = 1e-2）。1.27.2 の最大誤差は 2.14e-8・9.81e-9・1.33e-7 なので、7.5 倍以上の余裕がある。
    入切の時刻の誤差は LANG-DIAG に出すだけ（必須にしない）。"""
    out = []
    label = model + (f'({mods})' if mods else '')
    run = _sm_run(model, mods)
    c = run['check']
    out += [compare(f'{label} の式の数', float(n), float(c['equations'] if c['equations'] is not None else -1), 0),
            compare(f'{label} の変数の数', float(n), float(c['variables'] if c['variables'] is not None else -1), 0)]
    res = result_of(run, out)
    if res is None or not need_columns(run, ['time', 'T', 'onTime', col], out):
        return out
    exact_t = EV.temperature if dt is None else (lambda t: EV.clocked_temperature(t, dt))
    exact_on = EV.on_time(EV.STOP) if dt is None else EV.clocked_on_time(EV.STOP, dt)
    ref = EV.switch_times() if dt is None else EV.clocked_switch_times(dt)
    got = sm_switches(res, col, on_value)
    err = max(abs(v - exact_t(t)) for t, v in zip(res['time'], res['T']))
    sw_err = max((abs(a[0] - b[0]) for a, b in zip(got, ref)), default=0.0)
    _sm_say(label, f"equations: {c['equations']}, variables: {c['variables']}, rows: {len(res['time'])}, max |T - exact|: {err:.3g}, onTime last: {res['onTime'][-1]:.6g}, {len(got)} switchings, max switch time error {sw_err:.3g}")
    out += [at_most(f'{label} の室温の最大誤差（全部の行。事象の時刻の許容）', err, EV_TOL_T),
            compare(f'{label} の積算時間（最後）', exact_on, res['onTime'][-1], EV_TOL_TIME),
            compare(f'{label} の入切の数', 7.0, float(len(got)), 0)]
    return out


def _sm_observe_broken(model):
    run = _sm_run(model)
    res = run['result']
    if res is None:
        _sm_say(model, f"no result (ok: {run['ok']}, equations: {run['check']['equations']})")
        return Check(f'{model} は結果が出なかった（診断は LANG-DIAG）', 0.0, 0.0, 0.0, True)
    t_max = max(res['T']) if 'T' in res else None
    on = res['onTime'][-1] if 'onTime' in res else None
    _sm_say(model, f"equations: {run['check']['equations']}, rows: {len(res['time'])}, T max: {t_max}, onTime last: {on}, warnings: {run['diag'].count('Warning:')}")
    return Check(f'{model} は結果が出た（T の最高 {t_max}。値は見ない）', 0.0, 0.0, 0.0, True)


def _sm_soft(name, fn):
    """fn() の照合。予想外の例外で止まっても落とさず（後ろのノートを止めない。S272）、起きたことを LANG-DIAG に出す。omc が無いときだけ上へ通す。"""
    try:
        return [fn()]
    except FileNotFoundError:
        raise
    except Exception as e:      # noqa: BLE001
        _sm_say(name, f'exception: {type(e).__name__}: {e}')
        return [Check(f'{name} は例外で止まった（{type(e).__name__}: {e}。値は見ない）', 0.0, 0.0, 0.0, True)]


def sm_live_graphs():
    """STRICT で必須（S279）: StateGraph と仕様 17 章の状態機械（dt = 1 s と 10 s）。1 本の例外で、残りの 2 本を止めない。"""
    out = []
    for (model, mods, col, on_value, dt), n in zip(SM_GOOD[1:], SM_EQUATIONS[1:]):
        out += guarded(f'events の状態機械（{model}{"(" + mods + ")" if mods else ""}）', lambda a=(model, mods, col, on_value, dt, n): _sm_strict(*a))
    return out


def sm_live_version_dependent():
    """壊した 5 本。起きたことを LANG-DIAG に出し、落とさない（診断の有無・結果の長さは版で変わる）。"""
    out = []
    for model in SM_BROKEN:
        out += _sm_soft(model, lambda m=model: _sm_observe_broken(m))
    return out


def sm_live_all():
    return guarded('events の状態機械（SmWhen）', sm_live_required) + sm_live_graphs() + sm_live_version_dependent()


def sm_delay_rows():
    """入切の遅れの表（SmSpec dt=1 と dt=10 の、連続のサーモスタットとの差の最大、記録から）。omc なし。"""
    out = []
    for dt in (1, 10):
        mods = '' if dt == 1 else f'dt={dt}'
        rows = [r for r in read_rows(EV_SHARE, 'sm_switches.csv') if r['model'] == 'SmSpec' and r['mods'] == mods]
        out.append((dt, [float(r['omc_time']) - float(r['exact_continuous']) for r in rows]))
    return out


# --- data（S280。language L1-7 結果ファイルの読み方・L2-11 時系列を入力にする） ---
# L1-7: ResultRoom と ThermoWhen を csv と mat（MATv4）で 1 回ずつ。STRICT が必須にするのは、csv の式と変数の数、状態 T の厳密解との最大誤差だけ。
#   mat の中身（行列の名前・並び・別名の符号）と、csv との照合は、最初の 1.27.2 の run までは LANG-DIAG に出して記録するだけ（落とさない。読み手が ValueError にした形も出す）。
# L2-11: TableRoom（MSL の CombiTimeTable）。必須は、線形・一定・ファイル（txt）・外挿（LastTwoPoints で 8 時間）の 4 通りの T の厳密解との最大誤差だけ。
#   式と変数の数・滑らか・周期・壊した形・事象の数は、最初の 1.27.2 の run までは LANG-DIAG に出すだけ（MSL の表を使うモデルの数は版で変わりうる）。
# omc の実行は全部で 12 回（L1-7 が 4、L2-11 が 8）。

import data_io as DIO  # noqa: E402

DATA = 'data'
DATA_TOL_T = 1e-7             # K。Tolerance 1e-10 の 1000 倍。手元の測定の最大誤差は 1.3e-8（TableRoom）・1.0e-8（ResultRoom）
DATA_TOL_Y = 1e-9             # 表から読んだ出力 Tout・Q の許容（手元の最大は 5e-13）
DATA_FILES = (('data', 'ResultRoom', 20000.0, 20), ('events', 'ThermoWhen', 20000.0, 200))
DATA_TABLE_STRICT = ('linear', 'constant', 'file_txt', 'last2')
DATA_TABLE_OBSERVED = ('smooth', 'periodic')
DATA_TABLE_BROKEN = ('nonmonotone', 'missing_file')
DATA_STATS = '-lv=LOG_STATS'


def _data_say(label, text):
    for line in str(text).splitlines():
        if line.strip():
            print(f'LANG-DIAG|{label}|{line.rstrip().replace("Error:", "Error -")}')


def _data_run(share, model, stop, intervals, mods='', fmt='csv', inputs=(), flags=''):
    """experiment と同じ値（許容 1e-10）と method を明示して動かす。mat のときは、結果のバイト列も持ち帰る（読み手の形を LANG-DIAG に出すため）。"""
    run = O.run_language_model(share, model, mods=mods, stop_time=stop, tolerance=1e-10, intervals=intervals, method=METHOD, flags=flags, inputs=inputs,
                               output_format=fmt, result_bytes=(fmt == 'mat'))
    say(run)
    st = EV.parse_stats(run.get('sim_messages', '')) if flags else None
    if st and st['time_events'] is not None:
        print(f'LANG-DIAG|{label_of(run)}|stats: {st["state_events"]} state events, {st["time_events"]} time events, {st["steps"]} steps, {st["error_test_failures"]} error test failures')
    return run


def data_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。コミットした .mat を、標準ライブラリだけの読み手で読んで照合する。"""
    out = []
    for r in read_rows(DATA, 'files.csv'):
        out.append(at_most(f"{r['model']} の csv と mat の最大差（全部の行・全部の csv の列、絶対）", float(r['max_csv_mat_difference']), 1e-11))
        out.append(compare(f"{r['model']} の mat の列の数（csv の列 + パラメータ）", float(r['csv_columns']) + len(r['mat_only_columns'].split()), float(r['mat_columns']), 0))
    room = DIO.read_mat_result(ROOT / 'data/language-data/ResultRoom.mat')
    out.append(at_most('ResultRoom.mat の T の最大誤差（全部の行）', max(abs(v - DIO.result_room_exact(t)) for t, v in zip(room['time'], room['T'])), DATA_TOL_T))
    out.append(at_most('ResultRoom.mat の Tneg + T（符号を反転した別名。全部の行）', max(abs(a + b) for a, b in zip(room['Tneg'], room['T'])), 0.0))
    out.append(compare('ResultRoom.mat の tau（パラメータ）', 4000.0, room['tau'][0], 0))
    thermo = DIO.read_mat_result(ROOT / 'data/language-data/ThermoWhen.mat')
    out.append(at_most('ThermoWhen.mat の T の最大誤差（全部の行。L1-3 の厳密な折れ線の解）', max(abs(v - EV.temperature(t)) for t, v in zip(thermo['time'], thermo['T'])), EV_TOL_T))
    for r in read_rows(DATA, 'tables.csv'):
        if r['max_T_error_all_rows']:
            out.append(at_most(f"{r['key']} の T の最大誤差（全部の行）", float(r['max_T_error_all_rows']), DATA_TOL_T))
            out.append(at_most(f"{r['key']} の Tout の表との最大差（全部の行）", float(r['max_Tout_error_all_rows']), DATA_TOL_Y))
            out.append(at_most(f"{r['key']} の Q の表との最大差（全部の行）", float(r['max_Q_error_all_rows']), DATA_TOL_Y))
    out += [compare(f"{r['key']} の T が、表をモデルに書いた結果と同じ", 0.0, float(r['max_T_difference_vs_inline']), 0) for r in read_rows(DATA, 'files_read.csv')]
    out += [at_most(f"{r['model']} の T の最大誤差（全部の行）", float(r['max_T_error_all_rows']), DATA_TOL_T) for r in read_rows(DATA, 'byhand.csv')]
    return out


def _data_mat_observe(label, csv_run, mat_run):
    """mat の結果を、csv と比べ、読み手の形を LANG-DIAG に出す。落とさない（1.27.2 の mat の形は最初の run まで未確認）。"""
    raw = mat_run.get('result_bytes')
    if raw is None:
        _data_say(label, 'no result file')
        return Check(f'{label} は結果のファイルが無い（診断は LANG-DIAG。値は見ない）', 0.0, 0.0, 0.0, True)
    try:
        lay = DIO.mat_layout(raw)
    except ValueError as e:
        _data_say(label, f'the reader could not read the file ({len(raw)} bytes): {e}')
        return Check(f'{label} は読み手が読めなかった（{e}。値は見ない）', 0.0, 0.0, 0.0, True)
    names, info = lay['names'], lay['info']
    _data_say(label, f"bytes: {len(raw)}, Aclass: {lay['aclass']}, variables: {len(names)}, data_1: {lay['data_1'][0]} x {lay['data_1'][1]}, data_2: {lay['data_2'][0]} x {lay['data_2'][1]}")
    _data_say(label, 'dataInfo (name:table,index,interp,extrap): ' + '; '.join(f'{n}:{",".join(str(v) for v in i)}' for n, i in zip(names, info)))
    res = mat_run['result']
    if res is None or csv_run['result'] is None:
        return Check(f'{label} の結果が読めなかった（値は見ない）', 0.0, 0.0, 0.0, True)
    diffs = DIO.compare_columns(csv_run['result'], res, relative=True) if len(csv_run['result']['time']) == len(res['time']) else {}
    worst = max(diffs, key=diffs.get) if diffs else ''
    _data_say(label, f"rows csv/mat: {len(csv_run['result']['time'])}/{len(res['time'])}, columns csv/mat: {len(csv_run['result'])}/{len(res)}, only in mat: {[n for n in res if n not in csv_run['result']]}, "
                     f"max relative difference vs csv: {diffs[worst] if diffs else 'rows differ'} ({worst})")
    return Check(f'{label} を csv と比べた（最大の相対差 {diffs[worst] if diffs else "行数が違う"}。値は見ない）', 0.0, 0.0, 0.0, True)


def data_live_formats():
    """L1-7: 2 つのモデルを csv と mat で。必須は csv の式と変数の数・T の厳密解との最大誤差。mat は起きたことを出す。"""
    out = []
    want = {r['model']: r for r in read_rows(DATA, 'files.csv')}
    for share, model, stop, n in DATA_FILES:
        csv_run = _data_run(share, model, stop, n)
        c = csv_run['check']
        out += [compare(f'{model} の式の数', float(want[model]['equations']), float(c['equations'] if c['equations'] is not None else -1), 0),
                compare(f'{model} の変数の数', float(want[model]['variables']), float(c['variables'] if c['variables'] is not None else -1), 0)]
        res = result_of(csv_run, out)
        if res is not None and need_columns(csv_run, ['time', 'T'], out):
            exact = DIO.result_room_exact if model == 'ResultRoom' else EV.temperature
            out.append(at_most(f'{model} の csv の T の厳密解との最大誤差（全部の行）', max(abs(v - exact(t)) for t, v in zip(res['time'], res['T'])), DATA_TOL_T if model == 'ResultRoom' else EV_TOL_T))
            dup = DIO.repeated_times(res)
            _data_say(f'{model}(csv)', f'rows: {len(res["time"])}, times that appear twice: {len(dup)}')
        out += guarded(f'{model} の mat', lambda s=share, m=model, st=stop, k=n, cr=csv_run: [_data_mat_observe(f'{m}(mat)', cr, _data_run(s, m, st, k, fmt='mat'))])
    return out


def _data_table_run(key):
    mods, stop, _kw, inputs = DIO.TABLE_RUNS[key]
    return _data_run(DATA, 'TableRoom', stop, int(stop / 100), mods=mods, inputs=inputs, flags=DATA_STATS)


def _data_table_strict(key):
    """必須（S280）: T の厳密解との最大誤差。Tout・Q の列は、在れば表との差も見る（S284: 跳びのある節点の近くの行は左右どちらでも。一定の補間の節点の行は LANG-DIAG に出す）。式と変数の数は出すだけ。"""
    out = []
    run = _data_table_run(key)
    _data_say(f'TableRoom({key})', f"equations: {run['check']['equations']}, variables: {run['check']['variables']}")
    res = result_of(run, out)
    if res is None or not need_columns(run, ['time', 'T'], out):
        return out
    out.append(at_most(f'TableRoom({key}) の T の厳密解との最大誤差（全部の行）', DIO.exact_error(key, res), DATA_TOL_T))
    ys = [c for c in ('Tout', 'Q') if c in res]
    for c in ('Tout', 'Q'):
        if c not in res:
            out.append(Check(f'TableRoom({key}) の {c} の列が無い（この版の csv には出ない。値は見ない。在る列: {columns_of(res)}）', 0.0, 0.0, 0.0, True))
    if ys:
        # S284: 跳びのある節点から NODE_TOL 秒以内の行は、表の左の値か右の値のどちらかと合えば良い（1.27.2 の最初の run で、一定の補間が跳びの大きさだけ外れた）。ほかの行は 1e-9
        chk = DIO.y_checks(key, res)
        out += [at_most(f'TableRoom({key}) の {c} の表との最大差（全部の行。跳びのある節点から {DIO.NODE_TOL:g} s 以内の行は左右どちらの値でも）', chk[c][0], DATA_TOL_Y) for c in ys]
        _data_say(f'TableRoom({key})', 'rows judged by the node rule: ' + ', '.join(f'{c} {chk[c][1]} rows near {chk[c][2]} jumping nodes' for c in ys))
        if DIO.TABLE_RUNS[key][2].get('mode') == 'constant':
            for line in DIO.node_lines(key, res):
                _data_say(f'TableRoom({key})', line)
    return out


def data_live_tables():
    out = []
    for key in DATA_TABLE_STRICT:
        out += guarded(f'TableRoom({key})', lambda k=key: _data_table_strict(k))
    return out


def _data_table_observe(key):
    run = _data_table_run(key)
    res = run['result']
    if res is None:
        _data_say(f'TableRoom({key})', f"no result (ok: {run['ok']}, equations: {run['check']['equations']})")
        _data_say(f'TableRoom({key})', (run.get('sim_messages') or run.get('diag') or '').strip()[:1200])
        return Check(f'TableRoom({key}) は結果が出なかった（診断は LANG-DIAG。値は見ない）', 0.0, 0.0, 0.0, True)
    err = DIO.exact_error(key, res)
    _data_say(f'TableRoom({key})', f"rows: {len(res['time'])}, last time: {res['time'][-1]}, T last: {res['T'][-1]}, max |T - exact|: {err}")
    return Check(f'TableRoom({key}) は結果が出た（値は見ない）', 0.0, 0.0, 0.0, True)


def _data_broken_observe(key):
    mods, stop = DIO.TABLE_BROKEN[key]
    run = _data_run(DATA, 'TableRoom', stop, int(stop / 100), mods=mods, inputs=())
    res = run['result']
    _data_say(f'TableRoom({key})', f"ok: {run['ok']}, equations: {run['check']['equations']}, has result: {res is not None}" + (f", last time: {res['time'][-1]}" if res else ''))
    _data_say(f'TableRoom({key})', (run.get('sim_messages') or '').strip()[:1200])
    return Check(f'TableRoom({key}) の壊した形（起きたことは LANG-DIAG。値は見ない）', 0.0, 0.0, 0.0, True)


def data_live_version_dependent():
    """版で変わりうる形。起きたことを LANG-DIAG に出し、落とさない（滑らか・周期・壊した形）。"""
    out = []
    for key in DATA_TABLE_OBSERVED:
        out += _sm_soft(f'TableRoom({key})', lambda k=key: _data_table_observe(k))
    for key in DATA_TABLE_BROKEN:
        out += _sm_soft(f'TableRoom({key})', lambda k=key: _data_broken_observe(k))
    return out


def data_live_all():
    return data_live_formats() + data_live_tables()


# --- ext（S285。language L3-3 外部関数） ---
# モデルは src/Modelica/language-experiments/data/ext/（share は 'data/ext'）。動く 4 つ（ExtLoss・ExtLossH・ExtInterp・ExtObject）と壊した 3 つ（BrokenExtType・BrokenExtName・BrokenExtC）。
# STRICT の必須（S285。事実の 29）: Include に C の本体を書いた 3 つ（ExtLoss・ExtInterp・ExtObject）の、状態 T の厳密解との最大誤差と、C の関数で書いた T と Modelica の関数で書いた Tmo の最大差だけ（全部の行）。
#   式と変数の数・列・C のコンパイラの文面・止まった段・ExternalObject の呼ばれた回数・IncludeDirectory のヘッダから読む形（ExtLossH）は、最初の 1.27.2 の run までは LANG-DIAG に出すだけ。
# omc の実行は全部で 7 回（必須 3、観察 4）。

import ext as EX  # noqa: E402

EXT_SHARE = EX.SHARE


def _ext_run(model):
    stop, n = {**EX.RUNS, **EX.BROKEN}[model]
    run = O.run_language_model(EXT_SHARE, model, stop_time=stop, tolerance=EX.TOLERANCE, intervals=n, method=METHOD)
    say(run)
    return run


def _ext_report(model, run):
    """起きたことを LANG-DIAG に出す（版・C のコンパイラで変わる量。落とさない）。"""
    c = run['check']
    _data_say(model, f"equations: {c['equations']}, variables: {c['variables']}, has result: {run['result'] is not None}")
    if run['result'] is not None:
        res = run['result']
        _data_say(model, f"rows: {len(res['time'])}, columns: {len(res)}")
        if all(k in res for k in ('T', 'Tmo')):
            err = EX.errors(model, res)
            _data_say(model, 'max |T - exact|: %.6g, max |T - Tmo|: %.6g' % (err['T_exact'], err['T_twin']) + ''.join(f', max |{k.split("_")[0]} - {k.split("_")[0]}Mo|: {err[k]:.6g}' for k in ('Tout_twin', 'Q_twin') if k in err))
        made, freed = EX.object_messages(run.get('sim_messages', ''))
        if made or freed:
            _data_say(model, f'ExternalObject: constructed with {made} points, destroyed after {freed} evaluations')
            for line in run.get('sim_messages', '').splitlines():
                if 'ext_tab_' in line:
                    _data_say(model, line)
    else:
        f = EX.failure(run)
        _data_say(model, f"stage: {f['stage']}, compiler: {EX.compiler_of(run) or 'unknown'}, line: {f['line']}")


def _ext_strict(model):
    """必須: T の厳密解との最大誤差と、T と Tmo の最大差（全部の行）。"""
    out = []
    run = _ext_run(model)
    _ext_report(model, run)
    res = result_of(run, out)
    if res is None or not need_columns(run, ['time', 'T', 'Tmo'], out):
        return out
    err = EX.errors(model, res)
    out.append(at_most(f'{model} の T の厳密解との最大誤差（全部の行）', err['T_exact'], DATA_TOL_T))
    out.append(at_most(f'{model} の T と、同じ計算を Modelica の関数で書いた Tmo の最大差（全部の行）', err['T_twin'], DATA_TOL_T))
    return out


def ext_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。"""
    out = []
    for r in read_rows('data/ext', 'runs.csv'):
        out.append(at_most(f"{r['model']} の T の厳密解との最大誤差（全部の行）", float(r['max_T_error_all_rows']), DATA_TOL_T))
        out.append(at_most(f"{r['model']} の T と Tmo の最大差（全部の行）", float(r['max_T_minus_Tmo']), DATA_TOL_T))
    for r in read_rows('data/ext', 'broken.csv'):
        out.append(compare(f"{r['model']} は検査が通る（1 = 通る）", 1.0, 1.0 if r['check_completed'] == 'True' else 0.0, 0))
        out.append(compare(f"{r['model']} は結果が出ない（0 = 出ない）", 0.0, 1.0 if r['has_result'] == 'True' else 0.0, 0))
    return out


def ext_live_required():
    out = []
    for model in EX.REQUIRED:
        out += guarded(f'ext {model}', lambda m=model: _ext_strict(m))
    return out


def _ext_observe(model):
    run = _ext_run(model)
    _ext_report(model, run)
    return Check(f'{model}（起きたことは LANG-DIAG。値は見ない）', 0.0, 0.0, 0.0, True)


def ext_live_version_dependent():
    """観察だけ（版・C のコンパイラで変わりうる形）: IncludeDirectory のヘッダから読む形と、壊した 3 つ。落とさない。"""
    out = []
    for model in ('ExtLossH', *EX.BROKEN):
        out += _sm_soft(model, lambda m=model: _ext_observe(m))
    return out


def ext_live_all():
    return ext_live_required()
# --- events（S286。language L3-8 Blocks と Complex の部品選び） ---
# 同じサーモスタットを MSL の Logical（Hysteresis・OnOffController）で、同じ P 制御を Math・Nonlinear の部品と式 1 本で、1 次の室の周波数応答を Complex で書く（events/blocks/）。
# STRICT で必須: 連続な状態（T・onTime）の厳密解との最大誤差（全部の行）、Complex の値（列が在るものだけ）、壊した 3 本は結果が出ないこと。
# LANG-DIAG に出すだけ: 式と変数の数（MSL の部品は版で数が変わりうる）・事象の数と種類・刻み・切り替えの回数と時刻・Boolean の出力の行・初期の入切（1.27.2 で動いたことのないモデルの不連続な量。S284）。
BL_SHARE = 'events/blocks'
# (モデル, mods, 入切の列, T の初期値, 初期の入切（None なら T < Tlow）, Tlow, Thigh)。refresh_language_blocks.py の THERMO と同じ並び（記録の 7 行）
BL_THERMO = (('BlkHyst', '', 'heaterOn.y', 0.0, None, 3.0, 6.0), ('BlkHyst', 'T0=4.5', 'heaterOn.y', 4.5, True, 3.0, 6.0), ('BlkHyst', 'T0=4.5,hyst.pre_y_start=true', 'heaterOn.y', 4.5, False, 3.0, 6.0),
             ('BlkOnOff', '', 'ctrl.y', 0.0, None, 3.0, 6.0), ('BlkOnOff', 'T0=4.5', 'ctrl.y', 4.5, False, 3.0, 6.0), ('BlkOnOff', 'T0=4.5,ctrl.pre_y_start=true', 'ctrl.y', 4.5, True, 3.0, 6.0),
             ('BlkOnOff', 'band=1', 'ctrl.y', 0.0, None, 4.0, 5.0))
BL_THERMO_LIVE = (BL_THERMO[0], BL_THERMO[2], BL_THERMO[3])          # STRICT で動かす 3 本
BL_P = (('BlkLimiter', '', 500.0), ('BlkLimiter', 'lim.strict=true', 500.0), ('BlkPBlocks', '', None), ('BlkMinMax', '', 500.0), ('BlkMinMax', 'Qmax=1e9,Qmin=-1e9', None))
BL_P_LIVE = (BL_P[0], BL_P[2], BL_P[3])                              # STRICT で動かす 3 本
BL_BROKEN = ('BrokenBlkBand', 'BrokenBlkType', 'BrokenBlkComplex')
BL_FREQ = (1e-5, 1e-4, 1e-3)          # rad/s。室の角周波数 1/tau（tau = 10000 s）の 0.1・1・10 倍
BL_TOL_COMPLEX = 1e-12                # 倍精度の丸め（相対 1e-16）の 1e4 倍。手元の測定の最大差は 2.2e-16
BL_TOL_P = 1e-7                       # K。Tolerance 1e-10 の 1000 倍（tolerance_of）。手元の測定の最大誤差は 1.8e-9
BL_OMC_RUNS = len(BL_THERMO_LIVE) + len(BL_P_LIVE) + 1 + len(BL_BROKEN)      # STRICT の omc の実行の数（10）


def _bl_run(model, mods=''):
    run = run_language_model(BL_SHARE, model, mods=mods, flags=EV_STATS)
    _events_say(run)
    return run


def _bl_thermo(model, mods, col, t0, on0, lo, hi):
    out = []
    run = _bl_run(model, mods)
    label = label_of(run)
    res = result_of(run, out)
    if res is None or not need_columns(run, ['time', 'T', 'onTime'], out):
        return out
    c = run['check']
    err = max(abs(v - EV.temperature(t, lo, hi, t0, on0)) for t, v in zip(res['time'], res['T']))
    out.append(at_most(f'{label} の室温の最大誤差（全部の行。事象の時刻の許容）', err, EV_TOL_T))
    out.append(compare(f'{label} の積算時間（最後）', EV.on_time(EV.STOP, lo, hi, t0, on0), res['onTime'][-1], EV_TOL_TIME))
    if col in res:       # Boolean の出力の列。値は版で違いうるので LANG-DIAG に出すだけ
        got, ref = sm_switches(res, col, 1.0), EV.switch_times(lo, hi, EV.STOP, t0, on0)
        sw_err = max((abs(a[0] - b[0]) for a, b in zip(got, ref)), default=0.0)
        _sm_say(label, f"equations: {c['equations']}, variables: {c['variables']}, rows: {len(res['time'])}, on at start: {res[col][0]}, {len(got)} switchings (exact {len(ref)}), max switch time error {sw_err:.3g}")
    else:
        _sm_say(label, f'{col} の列が無い（この版の csv に在る列: {columns_of(res)}）')
    return out


def _bl_p(model, mods, qmax):
    out = []
    run = _bl_run(model, mods)
    label = label_of(run)
    res = result_of(run, out)
    if res is None or not need_columns(run, ['time', 'T'], out):
        return out
    c = run['check']
    err = max(abs(v - EV.p_control_exact(t, qmax=qmax)) for t, v in zip(res['time'], res['T']))
    _sm_say(label, f"equations: {c['equations']}, variables: {c['variables']}, rows: {len(res['time'])}, max |T - exact|: {err:.3g}")
    out.append(at_most(f'{label} の室温の最大誤差（全部の行）', err, tolerance_of(BL_SHARE, model)))
    return out


def _bl_complex():
    out = []
    run = _bl_run('BlkComplex')
    _sm_say('BlkComplex', f"equations: {run['check']['equations']}, variables: {run['check']['variables']}, has result: {run['result'] is not None}")
    if run['result'] is None:        # Complex の演算子の展開は版で違いうる。結果が出ない版は、起きたことを残して落とさない（最初の 1.27.2 の run まで）
        return [Check('BlkComplex は、この版では結果が出なかった（診断は LANG-DIAG。値は見ない）', 0.0, 0.0, 0.0, True)]
    want = {}
    for k, w in enumerate(BL_FREQ, 1):
        want[f'gain{k}'], want[f'phase{k}'] = EV.rc_closed_form(w)
    want['reBack'], want['imBack'] = EV.rc_response(BL_FREQ[1])[0]      # gain exp(j phase) で組み直した H(j / tau) = 0.5 - 0.5 j
    got = last_values(run, list(want), out, optional=True)
    _sm_say('BlkComplex', ', '.join(f'{n}: {v:.12g}' for n, v in got.items()))
    return out + [at_most(f'BlkComplex の {n} と閉じた式の差', abs(got[n] - want[n]), BL_TOL_COMPLEX) for n in got]


def _bl_broken(model):
    run = _bl_run(model)
    _sm_say(model, f"ok: {run['ok']}, check completed: {run['check']['completed']}, equations: {run['check']['equations']}, has result: {run['result'] is not None}")
    return [Check(f'{model} は結果を出さない', 0.0, 1.0 if run['result'] is not None else 0.0, 0.0, run['result'] is None and not run['ok'])]


def blocks_live_all():
    """STRICT の照合。omc の実行は 10 回（thermostat 3・P 制御 3・Complex 1・壊した 3）。"""
    out = []
    for a in BL_THERMO_LIVE:
        out += guarded(f'events/blocks の {a[0]}({a[1]})', lambda a=a: _bl_thermo(*a))
    for model, mods, qmax in BL_P_LIVE:
        out += guarded(f'events/blocks の {model}({mods})', lambda a=(model, mods, qmax): _bl_p(*a))
    out += guarded('events/blocks の BlkComplex', _bl_complex)
    for model in BL_BROKEN:
        out += guarded(f'events/blocks の {model}', lambda m=model: _bl_broken(m))
    return out


def blocks_record_checks():
    """記録（手元の omc）が、厳密に決まる量と合っているか。omc を使わない。"""
    out = []
    rows = {(r['model'], r['mods']): r for r in read_rows(BL_SHARE, 'blocks_runs.csv')}
    for model, mods, col, t0, on0, lo, hi in BL_THERMO:
        r, tag = rows[(model, mods)], model + (f'({mods})' if mods else '')
        out.append(at_most(f'{tag} の室温の最大誤差（全部の行）', float(r['max_T_error_all_rows']), EV_TOL_T))
        out.append(compare(f'{tag} の積算時間（最後）', EV.on_time(EV.STOP, lo, hi, t0, on0), float(r['onTime_end']), EV_TOL_TIME))
        out.append(compare(f'{tag} の切り替えの数', float(len(EV.switch_times(lo, hi, EV.STOP, t0, on0))), float(r['switchings']), 0))
        out.append(at_most(f'{tag} の切り替えの時刻の最大誤差', float(r['max_switch_time_error']), SM_TOL_SWITCH))
        out.append(compare(f'{tag} の最初の入切（1 は入）', 1.0 if (t0 < lo if on0 is None else on0) else 0.0, float(r['on_at_start']), 0))
    for model, mods, qmax in BL_P:
        r, tag = rows[(model, mods)], model + (f'({mods})' if mods else '')
        out.append(at_most(f'{tag} の室温の最大誤差（全部の行）', float(r['max_T_error_all_rows']), BL_TOL_P))
    for r in read_rows(BL_SHARE, 'blocks_complex.csv'):
        w = float(r['w'])
        gain, phase = EV.rc_closed_form(w)
        for key, want in (('gain_omc', gain), ('phase_omc', phase), ('gain_cdiv', gain), ('phase_cdiv', phase)):
            out.append(at_most(f'w = {w:g} の {key} と閉じた式の差（記録は有効数字 9 桁）', abs(float(r[key]) - want), 1e-8))
    rebuilt = read_json(BL_SHARE, 'blocks_diag.json')['BlkComplex']['rebuilt']
    out += [at_most(f'BlkComplex の {k} と 0.5 - 0.5 j の差（記録）', abs(rebuilt[k] - v), BL_TOL_COMPLEX) for k, v in zip(('reBack', 'imBack'), EV.rc_response(BL_FREQ[1])[0])]
    return out


def blocks_package_rows():
    """MSL の Blocks の下の数（記録 msl_blocks.csv から）: [(package, blocks, partial blocks, other, blocks in sub-packages)]。"""
    from collections import Counter
    c = Counter()
    for r in read_rows(BL_SHARE, 'msl_blocks.csv'):
        sub = r['parent'] != ''
        kind = 'block' if r['restriction'] == 'block' and r['partial'] == '0' else ('partial' if r['partial'] == '1' else 'other')
        c[(r['package'], 'sub' if sub and kind == 'block' else kind)] += 1
    names = sorted({p for p, _ in c})
    return [(p, c[(p, 'block')], c[(p, 'partial')], c[(p, 'other')], c[(p, 'sub')]) for p in names]


def blocks_band_rows(reference=4.5, widths=(0.2, 1.0, 3.0)):
    """OnOffController の reference と bandwidth から、同じ入切の uLow・uHigh と、20000 s までの入切の数・周期（閉じた式。omc なし）。"""
    return [(w, reference - w / 2, reference + w / 2, len(EV.switch_times(reference - w / 2, reference + w / 2)), EV.period(reference - w / 2, reference + w / 2)) for w in widths]


def blocks_limit_rows(qmaxes=(200.0, 350.0, 500.0, 800.0, 1000.0)):
    """P 制御（Kp = 250 W/K、設定 4 度）の出力の上限ごとの、制限から出る時刻と、20000 s の室温（閉じた式。omc なし）。上限が Kp × 設定 以上なら制限は働かない。"""
    return [(q, None if q >= EV.KP * EV.TSET else EV.p_cut_time(EV.KP, EV.TSET, q), EV.p_control_exact(20000.0, qmax=q)) for q in qmaxes]


def blocks_frequency_rows(ratios=(0.1, 0.5, 1.0, 2.0, 10.0), tau=10000.0):
    """w tau = ratio のときの 1 / (1 + j w tau) の (ratio, 実部, 虚部, ゲイン, 位相（度）)。"""
    import math
    return [(x, *EV.rc_response(x / tau, tau)[0], EV.rc_response(x / tau, tau)[1], math.degrees(EV.rc_response(x / tau, tau)[2])) for x in ratios]


# --- names（S288。language L2-6 媒体の構造と選び方） ---
# 4 つの媒体（MediaLab.Examples の WaterConstant・GlycolTable・AirIdeal・WaterIF97）を、同じ加熱のモデルに入れ、3 つの点の h・d・cp を読む（names/MediaLab.mo）。記録は data/language-names/media/。
# STRICT で必須（S288。1.27.2 で動いたことのないモデルなので、連続な量だけ）: 3 つの点の h・d・cp の積分の状態（Ih・Id・Icp。時間の一次式なので積分器が厳密）と、版に依らない参照値
#   （定数・IAPWS の検証値・NASA の式・同じ最小二乗の多項式）との相対の差、加熱の状態 h(t) と h0 + Q t / m の最大差（全部の行）、物性一定の水の T(t) の厳密解との最大差。
# LANG-DIAG に出すだけ: 式と変数の数・行の数・列（BaseProperties を使う書き方は版で数が変わりうる）。壊した 3 本と関数の形は STRICT で動かさない（記録は手元の 1.28.0-dev.beta.2）。
# omc の実行は 4 回（媒体 1 つに 1 回）。

import media as MD  # noqa: E402

MD_SHARE = MD.SHARE
MD_OMC_RUNS = len(MD.MODELS)
MD_FILE_TOL = 1e-7        # 記録に書いた参照値（9 桁）を、手の計算でやり直した値と比べる相対の許容


def media_model(key):
    return MD.MODELS[key]


def media_record_checks():
    """記録（手元の omc）が、版に依らない参照値と合っているか。omc を使わない。"""
    out = []
    for r in read_rows(MD_SHARE, 'media/points.csv'):
        label = f"{r['model']} の点 {r['probe']} の {r['quantity']}"
        out.append(at_most(f'{label} の参照値との相対の差（記録）', float(r['relative_difference']), float(r['tolerance_relative'])))
        if r['probe'] in 'abc' and r['quantity'] in MD.QUANTITIES:
            p, T = MD.point_of(r['model'], r['probe'])
            want = MD.expected_point(r['model'], p, T)[r['quantity']]
            out.append(at_most(f'{label} の参照値を手の計算でやり直した値との相対の差', abs(float(r['reference']) - want) / abs(want), MD_FILE_TOL))
    for r in read_rows(MD_SHARE, 'media/heat.csv'):
        if r['model'] not in MD.MODELS:
            continue
        out.append(at_most(f"{r['model']} の h(t) と h0 + Q t / m の最大差（全部の行）", float(r['max_h_error_all_rows']), MD.STATE_RTOL * MD.h_scale(r['model'])))
        if r['max_T_error_all_rows']:
            out.append(at_most(f"{r['model']} の T(t) の厳密解との最大差（全部の行）", float(r['max_T_error_all_rows']), tolerance_of(MD_SHARE, MD.MODELS[r['model']])))
    diag = read_json(MD_SHARE, 'media/diag.json')
    nr, wx, oor = diag['NoRedeclare'], diag['WrongXSize'], diag['OutOfRange']
    out.append(Check('NoRedeclare は結果を出さず、診断に「Medium is partial」を含む', 1.0, 1.0 if (not nr['has_result'] and 'Medium is partial' in nr['diag']) else 0.0, 0.0,
                     not nr['has_result'] and 'Medium is partial' in nr['diag']))
    out.append(Check('WrongXSize は結果が出て、診断が空（質量分率の大きさは検査されない）', 1.0, 1.0 if (wx['has_result'] and not wx['diag']) else 0.0, 0.0, wx['has_result'] and not wx['diag']))
    out.append(compare('WrongXSize の state.X の先頭 2 つ（記録）', 0.8, wx['last_row']['state.X[1]'] + wx['last_row']['state.X[2]'], 1e-12))
    out.append(Check('OutOfRange は結果を出さず、初期化の assert（g5）で止まる', 1.0, 1.0 if (not oor['has_result'] and 'g5' in oor['build_log']) else 0.0, 0.0,
                     not oor['has_result'] and 'g5' in oor['build_log']))
    return out


def _md_strict(key):
    """必須: 3 つの点の積分の状態と、加熱の状態。"""
    out = []
    model = media_model(key)
    run = run_language_model(MD_SHARE, model)
    c = run['check']
    _data_say(model, f"equations: {c['equations']}, variables: {c['variables']}, has result: {run['result'] is not None}")
    res = result_of(run, out)
    state_t = ['medium.T'] if key == 'WaterConstant' else []
    need = ['time', 'medium.h', *state_t, *[f'{pt}.I{q}' for pt in 'abc' for q in MD.QUANTITIES]]
    if res is None or not need_columns(run, need, out):
        return out
    _data_say(model, f'rows: {len(res["time"])}, columns: {len(res)}')
    pts = MD.read_points(res)
    for pt in 'abc':
        p, T = MD.point_of(key, pt)
        want = MD.expected_point(key, p, T)
        for q in MD.QUANTITIES:
            if q in want:
                out.append(at_most(f'{key} の点 {pt} の {q} の参照値との相対の差', abs(pts[pt][q] - want[q]) / abs(want[q]), MD.rtol_of(key, q)))
    if key == 'AirIdeal':
        out.append(at_most(f'{key} の h(c) - h(a) と cp の積分との相対の差', abs((pts['c']['h'] - pts['a']['h']) / MD.air_dh(300.0, MD.T2[key]) - 1.0), MD.RTOL_CONSTANT))
    err = MD.heat_errors(model, res)
    out.append(at_most(f'{key} の h(t) と h0 + Q t / m の最大差（全部の行）', err['h_error'], MD.STATE_RTOL * MD.h_scale(key)))
    if 'T_error' in err:
        out.append(at_most(f'{key} の T(t) の厳密解との最大差（全部の行）', err['T_error'], tolerance_of(MD_SHARE, model)))
    return out


def media_live_all():
    """STRICT の照合。omc の実行は 4 回（媒体 1 つに 1 回）。"""
    out = []
    for key in MD.MODELS:
        out += guarded(f'media {key}', lambda k=key: _md_strict(k))
    return out


def media_point_rows(key):
    """記録の表（points.csv）の 1 つの媒体: [(点, h, d, cp, 参照値との相対の差の最大)]（h・d・cp は omc の値）。"""
    rows = [r for r in read_rows(MD_SHARE, 'media/points.csv') if r['model'] == key and r['probe'] in 'abc' and r['quantity'] in MD.QUANTITIES]
    out = []
    for pt in 'abc':
        got = {r['quantity']: r for r in rows if r['probe'] == pt}
        out.append((pt, *[float(got[q]['omc']) if q in got else None for q in MD.QUANTITIES], max(float(r['relative_difference']) for r in got.values())))
    return out


def media_pressure_rows(p_mpa, T=300.0):
    """温度 T のときの圧力 p（MPa）の d: [(媒体, d または None)]。物性一定の水・Glycol47・空気は閉じた式、IF97 は記録の 2 点（3 MPa・80 MPa）だけ。"""
    p = p_mpa * 1e6
    rows = [('WaterConstant', MD.const_water(p, T)['d']), ('GlycolTable', MD.glycol(p, T)['d']), ('AirIdeal', MD.air(p, T)['d'])]
    ref = {3.0: MD.if97(3e6, 300.0)['d'], 80.0: MD.if97(80e6, 300.0)['d']}
    return rows + [('WaterIF97（IAPWS の表の 2 点だけ）', ref.get(float(p_mpa)))]


def media_temperature_rows(T, p=3e6):
    """温度 T（K）、圧力 p のときの d と cp: [(媒体, d, cp)]。物性一定の水・Glycol47・空気は閉じた式。IF97 は表の点（3 MPa の 300 K・500 K）だけ。"""
    rows = [(k, f(p, T)['d'], f(p, T)['cp']) for k, f in (('WaterConstant', MD.const_water), ('GlycolTable', MD.glycol), ('AirIdeal', MD.air))]
    ref = MD.IAPWS_TABLE5.get((p, float(T)))
    return rows + [('WaterIF97（IAPWS の表の点だけ）', MD.if97(p, float(T))['d'] if ref else None, MD.if97(p, float(T))['cp'] if ref else None)]
