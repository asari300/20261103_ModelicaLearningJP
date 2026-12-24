"""最適化 L3 の確かめる問い（book/deep-dive/optimization/exercises/l3.md）の、解答の数字の計算（S180）。

解答の数字は、(a) 記録の CSV（omc・FMU・SciPy・SALib・Optuna・GitHub の API の、手元の実行の記録。ここでは CSV を読むだけで、ツールは呼ばない）の値、
(b) src/Python/optimization/ の関数を既定以外の引数で呼んだ結果（標準ライブラリだけ）、(c) 手計算の式の値、のどれか。
問題文に書いて与えた数字（本文・CSV の値）は、解答で繰り返してよいので、ここには足さない。
CHECKS は問いごとの数字、FACTS は数字にならない主張（向き・順位・問いが表に写した値が CSV と合うこと・ページに書いてあること）の検査。
page_has は、問いが引いたページの文の断片が今もページにあることを見る（ページを書き換えたとき、問いが古くならないための見張り）。
"""
import csv
import datetime
import math
import random
import statistics

from opt_ex_common import ROOT, matches, parse, registry

import adjoint
import autodiff
import cost
import doe
import parallel

CHECKS, FACTS, check, fact = registry()
PAGES = ROOT / 'book/deep-dive/optimization'


def rows(rel):
    with (ROOT / 'data' / rel).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def pick(rel, **where):
    """CSV の、列の値が文字列で一致する唯一の行（複数・無しなら落ちる）。"""
    hit = [r for r in rows(rel) if all(r[k] == str(v) for k, v in where.items())]
    assert len(hit) == 1, (rel, where, len(hit))
    return hit[0]


def num(rel, column, **where):
    return float(pick(rel, **where)[column])


def page_has(name, *snippets):
    text = next(PAGES.glob(f'{name}-*.md')).read_text(encoding='utf-8')
    return all(s in text for s in snippets)


def _l3():
    return parse(ROOT / 'book/deep-dive/optimization/exercises/l3.md')


def problem(pid):
    """l3.md の問いの本文（問題文が条件を書いているか、解答が言い過ぎていないかの見張りに使う。S182）。"""
    return _l3()[1][pid][1]


def answer(pid):
    return _l3()[2][pid]


def given(pairs):
    """問いの表に書き写した（文字列, CSV の値）が、桁まで合う。"""
    return all(matches(s, v) for s, v in pairs)


def days(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


# --- L3-1 -----------------------------------------------------------------------------------------------------------

@fact('L3-1-1')
def _():
    p = lambda case: pick('optimization-om/override_probe.csv', case=case)
    return (all(p(c)['rc'] == '0' for c in ('none', 'a', 'b', 'unknown', 'both'))
            and (p('none')['y_a'], p('none')['y_b']) == ('2', '6') and (p('a')['y_a'], p('a')['y_b']) == ('5', '15')
            and (p('b')['y_a'], p('b')['y_b'], p('b')['warnings']) == ('2', '6', 'not_possible:b')
            and p('unknown')['warnings'] == 'not_found:nonsense' and (p('both')['y_a'], p('both')['y_b'], p('both')['warnings']) == ('4', '12', 'again:a')
            and page_has('l3-1', 'not possible to override', 'not found in model'))


NR = 6 ** 6


@check('L3-1-2')
def _():
    ok = [r for r in rows('optimization-om/sweep_grid.csv') if r['status'] == 'ok']
    bad = pick('optimization-om/sweep_grid.csv', r='0.0', cap='2.0')
    return [NR, cost.wall_time(NR, 0.02), cost.wall_time(NR, 12.0), cost.wall_time(NR, 0.02) / 60, cost.wall_time(NR, 12.0) / 86400, 12.0 / 0.02,
            math.log10(12.0 / 0.02), cost.wall_time(NR, 0.02, 4), cost.cpu_time(NR, 0.02), math.ceil(NR / 4), float(bad['rc']), len(ok)]


@fact('L3-1-2')
def _():
    g = rows('optimization-om/sweep_grid.csv')
    zero = [r for r in g if r['r'] == '0.0']
    return (len(g) == 42 and len(zero) == 6 and all(r['rc'] == '255' and r['status'] == 'error' for r in zero)
            and page_has('l3-1', '約 3 桁違います', 'status = error'))


@fact('L3-1-3')
def _():
    p = lambda case: pick('optimization-om/override_probe.csv', case=case)
    return (p('a')['y_a'] == '5' and p('file')['y_a'] == '4' and p('both')['y_a'] == '4' and p('both')['warnings'] == 'again:a'
            and page_has('l3-1', '併用できない', 'あとから読むファイルが勝つ', '同じ名前を 2 回指定したと警告'))


# --- L3-2 -----------------------------------------------------------------------------------------------------------

@check('L3-2-1')
def _():
    c, h, p = 5, 60, 6
    replay, restore = c * (h + p), h + c * p
    c20 = 20
    long_h = 600  # 比が約 n になるのは、履歴が 候補 × 予測区間 より十分長いとき（S182: 解答の条件が逆だった）
    return [h + p, replay / restore, c20 * (h + p), h + c20 * p, c20 * (h + p) / (h + c20 * p), (h + p) / p,
            long_h + p, long_h + c * p, c * (long_h + p) / (long_h + c * p), c * p]


@fact('L3-2-1')
def _():
    a = pick('optimization-fmi/mpc_replay.csv', strategy='replay the history for every candidate', fmu='omc CS')
    b = pick('optimization-fmi/mpc_replay.csv', strategy='restore the state once, set it for every candidate and set C, G, T0 again')
    ok = all(r['candidates'] == '5' and r['history_steps'] == '60' and r['horizon_steps'] == '6' for r in (a, b))
    ratio = lambda n, h, p=6: n * (h + p) / (h + n * p)
    # 比が候補数 n に近い（5% 以内）のは履歴が長いとき。候補を増やしても n に近づかない（上限 (h+p)/p）
    cond = abs(ratio(5, 600) - 5) < 0.25 and ratio(1000, 60) < 11 and ratio(20, 60) < 20 / 2
    # 90 回は状態を戻せる書き出し（-d=fmuExperimental）の記録。既定の omc の CS は canGetAndSetFMUstate が false（L3-2-2）
    flag = 'fmuExperimental' in b['fmu'] and 'fmuExperimental' in problem('L3-2-1') and '十分多い' not in answer('L3-2-1')
    return (ok and cond and flag and a['dostep_calls'] == '330' and b['dostep_calls'] == '90' and 5 * (60 + 6) == 330 and 60 + 5 * 6 == 90
            and page_has('l3-2', '「候補数 × (履歴 + 予測区間)」', '「履歴 + 候補数 × 予測区間」'))


@fact('L3-2-2')
def _():
    f = lambda fmu, flag: pick('optimization-fmi/capability_flags.csv', fmu=fmu, flag=flag)['value']
    c = lambda fmu, call: pick('optimization-fmi/fmi_calls.csv', fmu=fmu, call=call)
    return (f('omc CS', 'providesDirectionalDerivative') == 'false' and f('omc CS (-d=fmuExperimental)', 'providesDirectionalDerivative') == 'true'
            and f('omc CS', 'canGetAndSetFMUstate') == 'false' and f('omc CS (-d=fmuExperimental)', 'canGetAndSetFMUstate') == 'true'
            and c('omc CS', 'fmi2GetDirectionalDerivative')['status'] == 'error 3' and c('omc CS (-d=fmuExperimental)', 'fmi2GetDirectionalDerivative')['status'] == 'error 3'
            and 'Function not implemented' in c('omc CS (-d=fmuExperimental)', 'fmi2GetDirectionalDerivative')['detail']
            and c('omc CS', 'fmi2GetFMUstate')['status'] == 'ok' and c('omc CS (-d=fmuExperimental)', 'fmi2GetFMUstate')['status'] == 'ok'
            and '1e-300' in c('omc CS', 'fmi2SetFMUstate')['detail'] and 'error 3' in c('omc CS', 'fmi2SetFMUstate')['detail']
            and page_has('l3-2', 'Function not implemented'))


def _fd(h):
    return num('optimization-fmi/sensitivity_fd.csv', 'rel_error', relative_step=h, fmu='C thermal FMU (CS)')


@check('L3-2-3')
def _():
    return [_fd('0.1') / _fd('0.001'), 100 ** 2, _fd('1e-09') / _fd('1e-07')]


@fact('L3-2-3')
def _():
    table = {'0.1': '7.188e-04', '0.001': '7.186e-08', '1e-05': '1.273e-10', '1e-07': '5.181e-10', '1e-09': '1.915e-06'}
    errs = {h: _fd(h) for h in table}
    return (given((s, errs[h]) for h, s in table.items()) and min(errs, key=errs.get) == '1e-05'
            and all(r['fmu_runs'] == '2' for r in rows('optimization-fmi/sensitivity_fd.csv')))


# --- L3-3 -----------------------------------------------------------------------------------------------------------

def _ida(parameter, column, tol='1e-10'):
    return num('optimization-om/sens_ida.csv', column, tolerance=tol, parameter=parameter)


@check('L3-3-1')
def _():
    g, c = _ida('G', 'ida'), _ida('C', 'ida')
    cf = _ida('C', 'closed_form')
    return [100 * g, 1e6 * c, 1e6 * cf, abs(c - cf) / abs(cf), abs(g), abs(c), abs(g) / abs(c)]


@fact('L3-3-1')
def _():
    return (given([('-3.96361678e-02', _ida('G', 'ida')), ('-5.51817534e-06', _ida('C', 'ida')), ('-3.96361676e-02', _ida('G', 'closed_form')),
                   ('-5.51819162e-06', _ida('C', 'closed_form')), ('2.95e-06', _ida('C', 'rel_error'))])
            and abs(100 * _ida('G', 'ida')) < abs(1e6 * _ida('C', 'ida')) and abs(_ida('G', 'ida')) > abs(_ida('C', 'ida')))


def _fdv(tol, h, parameter='G'):
    return num('optimization-om/sens_fd.csv', 'rel_error', tolerance=tol, parameter=parameter, h=h)


@check('L3-3-2')
def _():
    return [_fdv('1e-10', '1e-08') / _fdv('1e-10', '1e-05'), _ida('C', 'rel_error') / _ida('C', 'rel_error', '1e-8')]


@fact('L3-3-2')
def _():
    # S206: ページの指針を「許容誤差より小さな h を使わない」から「床は積分の許容誤差で決まる」に直したので、見張る文も同じ強さで差し替えた（緩めていない）
    t6 = {'0.1': '7.26e-04', '0.001': '1.08e-05', '1e-05': '1.09e-05', '1e-08': '1.07e-05'}
    t10 = {'0.1': '7.19e-04', '0.001': '1.01e-07', '1e-05': '5.35e-10', '1e-08': '5.52e-08'}
    ida = [('2.02e-05', _ida('G', 'rel_error', '1e-6')), ('2.47e-07', _ida('G', 'rel_error', '1e-8')), ('3.32e-09', _ida('G', 'rel_error')),
           ('1.72e-05', _ida('C', 'rel_error', '1e-6')), ('5.03e-07', _ida('C', 'rel_error', '1e-8')), ('2.95e-06', _ida('C', 'rel_error'))]
    flat = [_fdv('1e-6', h) for h in ('0.001', '0.0001', '1e-05', '1e-06', '1e-08')]
    g10 = {h: _fdv('1e-10', h) for h in ('0.1', '0.01', '0.001', '0.0001', '1e-05', '1e-06', '1e-08')}
    g = [_ida('G', 'rel_error', t) for t in ('1e-6', '1e-8', '1e-10')]
    c = [_ida('C', 'rel_error', t) for t in ('1e-6', '1e-8', '1e-10')]
    return (given([(s, _fdv('1e-6', h)) for h, s in t6.items()]) and given([(s, _fdv('1e-10', h)) for h, s in t10.items()]) and given(ida)
            and max(flat) < 1.1e-5 and min(flat) > 1.05e-5 and min(g10, key=g10.get) == '1e-05'
            and g[0] > g[1] > g[2] and c[2] > c[1] and page_has('l3-3', '原因は切り分けていません', '下げ止まりの床は積分の許容誤差で決まる'))


@fact('L3-3-3')
def _():
    t = lambda case: pick('optimization-om/sens_traps.csv', case=case)
    return ('C=0 G=0 Q=0 TOut=0' in t('dassl_with_idaSensitivity')['result'] and t('built_without_calculateSensitivities')['rc'] == '255'
            and 'IDASensInit' in t('built_without_calculateSensitivities')['result'] and 'sensitivity columns: 0' in t('csv_output_with_sensitivities')['result']
            and t('probe_parameters_with_sensitivities')['result'].endswith('a g') and 'd y_b / d a at 1 s = 3' in t('probe_dependent_follows')['result']
            and page_has('l3-3', '`--calculateSensitivities` なしでビルドすると', 'mat 形式にしてください'))


# --- L3-4 -----------------------------------------------------------------------------------------------------------

def _opt(case, np, column):
    return pick('optimization-om/opt_runs.csv', case=case, np=np)[column]


def _ref(item):
    return num('optimization-om/opt_reference.csv', 'value', item=item)


@check('L3-4-1')
def _():
    u1 = _ref('batch const u=1 (implicit Euler, 16 intervals)')
    x = float(_opt('batch_class', '1', 'value'))
    j = float(_opt('room_class', '1', 'value'))
    j6 = _ref('room J, q = 6 kW for 24 h (implicit Euler, 96 intervals)')
    return [u1 - x, 100 * (u1 - x) / u1, j / j6, x]


@fact('L3-4-1')
def _():
    runs = rows('optimization-om/opt_runs.csv')
    return (all(r['ipopt_exit'] == 'Optimal Solution Found.' for r in runs)
            and given([('0.4835', float(_opt('batch_class', '1', 'value'))), ('0.4835', float(_opt('batch_class_min', '1', 'value'))),
                       ('0.5578', float(_opt('batch_mayer', '1', 'value'))), ('-0.5578', float(_opt('batch_mayer', '1', 'ipopt_objective'))),
                       ('0.5077316161', _ref('batch const u=1 (implicit Euler, 16 intervals)')), ('426.65', float(_opt('room_class', '1', 'value'))),
                       ('208.78', _ref('room J, q = 6 kW for 24 h (implicit Euler, 96 intervals)')), ('14.3191', float(_opt('room_mayer', '1', 'ipopt_objective')))])
            and float(_opt('batch_class', '1', 'ipopt_objective')) == 0.0 and float(_opt('batch_class_min', '1', 'ipopt_objective')) == 0.0
            and _opt('room_class', '1', 'control_min') == _opt('room_class', '1', 'control_max') == '3'
            and page_has('l3-4', '1.28.0-dev.beta.2', 'この教材が固定する 1.27.2 では', '最適解として使わないでください'))


def _np(problem, np, intervals):
    return float(pick('unknowns-2026-12/np_refine.csv', problem=problem, np=np, intervals=intervals)['ipopt_objective'])


@check('L3-4-2')
def _():
    a, b, c = (_np('room', '1', n) for n in ('96', '192', '384'))
    d1, d2 = b - a, c - b
    return [d1, d2, d2 / d1, c + d2, c + d2 - _np('room', '3', '384')]


@fact('L3-4-2')
def _():
    tab = [('14.31912', _np('room', '1', '96')), ('14.52683', _np('room', '1', '192')), ('14.62989', _np('room', '1', '384')),
           ('14.73234', _np('room', '3', '96')), ('14.73232', _np('room', '3', '192')), ('14.73232', _np('room', '3', '384'))]
    return given(tab) and page_has('l3-4', '連続の真の値は解析で求めていない', 'optimizerNP` が 1 なら 1 次（暗黙 Euler と同じ）')


@fact('L3-4-3')
def _():
    return (given([('0.5578488381', float(_opt('batch_mayer', '1', 'value'))), ('0.5735303425', float(_opt('batch_mayer', '3', 'value')))])
            and float(_opt('batch_class', '1', 'ipopt_objective')) == 0.0 == float(_opt('batch_class', '3', 'ipopt_objective'))
            and matches('0.5578488381', _ref('batch optimum (implicit Euler, 16 intervals)'))
            and matches('0.5077', _ref('batch const u=1 (implicit Euler, 16 intervals)'))
            and 'Missing token: SEMICOLON' in pick('optimization-om/opt_no_optimica.csv', case='load_without_optimica_flag')['message']
            and page_has('l3-4', 'Missing token: SEMICOLON', '`-g=Optimica` は、Optimica の構文を使わない注釈の形にも必要です'))


# --- L3-5 -----------------------------------------------------------------------------------------------------------

CHECK_DAY = '2026-12-17'


def _push(repo):
    return pick('optimization-tools/repos.csv', repo=repo)['pushed']


@check('L3-5-1')
def _():
    d = days(_push('OpenModelica/OMSysIdent'), CHECK_DAY)
    return [d, d / 365.25, days(_push('OpenModelica/OMSens'), CHECK_DAY)]


@fact('L3-5-1')
def _():
    r = lambda name: pick('optimization-tools/repos.csv', repo='OpenModelica/' + name)
    d = lambda item: pick('optimization-tools/omc_distribution.csv', item=item)['present']
    return ((r('OMSysIdent')['archived'], r('OMSysIdent')['pushed'], r('OMSysIdent')['latest_release_tag']) == ('false', '2021-10-14', '（なし）')
            and (r('OMOptim')['archived'], r('OMOptim')['pushed']) == ('true', '2026-12-07')
            and (r('OMSens')['archived'], r('OMSens')['pushed'], r('OMSens')['latest_release_tag'], r('OMSens')['latest_release_date']) == ('false', '2026-12-12', 'v1.0.3', '2026-12-12')
            and (r('OMPython')['archived'], r('OMPython')['pushed'], r('OMPython')['latest_release_tag'], r('OMPython')['latest_release_date']) == ('false', '2026-11-18', 'v4.1.0', '2026-09-01')
            and d('OMSysIdent (any file named OMSysIdent*)') == 'no' and d('OMOptim (command)') == 'no' and d('Python module OMPython (system python3)') == 'no'
            and d('libomsensplugin.so (the OMSens_Qt plugin for OMEdit)') == 'yes'
            # ページは OMSysIdent を「FMU のパラメータ推定」と書かず、libomsensplugin.so は OMSens_Qt の部品で OMSens 全体かは【未確認】（S182）
            and 'OMSens_Qt' in problem('L3-5-1') and 'FMU のパラメータ推定' not in problem('L3-5-1') + answer('L3-5-1')
            and not page_has('l3-5', 'FMU のパラメータ推定') and page_has('l3-5', '全体を含むかは【未確認】')
            and page_has('l3-5', '確認は 2026-12-17 です', 'Ceres ソルバーを使うこと', '4 を実行するのは、依存を入れてよいと決めたときです', '1 点ずつの掃引には足りています'))


@check('L3-5-2')
def _():
    return [days(_push('OpenModelica/OMOptim'), CHECK_DAY), days(_push('OpenModelica/OMSysIdent'), CHECK_DAY), days(_push('OpenModelica/OMSysIdent'), CHECK_DAY) / 365.25]


@fact('L3-5-2')
def _():
    return page_has('l3-5', 'latest の同じ頁には、OMOptim の節も CasADi の節もありません', '1.28 の後で OpenModelica から取り除かれた', '理由は確かめておらず')


# --- L3-6 -----------------------------------------------------------------------------------------------------------

def _sobol(n, column):
    return num('optimization-libs-run/sobol_ishigami.csv', column, N=n, second_order='without')


@check('L3-6-1')
def _():
    d = 3
    rows_ = [128 * (2 * d + 2), 512 * (d + 2), _sobol('128', 'own_rms_error') / _sobol('128', 'salib_rms_error'),
             _sobol('1024', 'own_rms_error') / _sobol('1024', 'salib_rms_error'), _sobol('8192', 'own_rms_error') / _sobol('8192', 'salib_rms_error')]
    return rows_ + [0.0115 / 0.00095, 0.0115 / 0.00085, 0.00085, 0.00095, 512]


@fact('L3-6-1')
def _():
    tab = [('0.0538', _sobol('128', 'salib_rms_error')), ('0.1234', _sobol('128', 'own_rms_error')), ('0.0063', _sobol('1024', 'salib_rms_error')),
           ('0.0318', _sobol('1024', 'own_rms_error')), ('0.0009', _sobol('8192', 'salib_rms_error')), ('0.0115', _sobol('8192', 'own_rms_error')),
           ('640', _sobol('128', 'model_runs')), ('5120', _sobol('1024', 'model_runs')), ('5000', _sobol('1024', 'own_model_runs')),
           ('40960', _sobol('8192', 'model_runs')), ('500', _sobol('128', 'own_model_runs')), ('50000', _sobol('8192', 'own_model_runs'))]
    dc = pick('optimization-libs-run/defaults_check.csv', library='SALib', item='sobol.sample rows for D=3, N=128 (second order on, off)')
    return (given(tab) and dc['observed'] == '1024, 640' and 1024 * 5 == 5120 and 512 * 5 == 2560 and 1024 * 5 > 5000
            and 0.00085 < 0.0009 < 0.00095
            and page_has('l3-6', '行数は N(2D+2)', '`calc_second_order=False` を渡したときの行数です')
            and page_has('l3-15', '標本だけを入れ替える実験はしていません', '実行数が近いと、SALib の誤差は自作の約 1/2 から 1/13 です'))


@check('L3-6-2')
def _():
    return [num('optimization-libs-run/sobol_formula.csv', 'own_formula_S1_x1_raw_Y', N='128') - num('optimization-libs-run/sobol_formula.csv', 'salib_S1_x1', N='128')]


@fact('L3-6-2')
def _():
    f = lambda n, c: num('optimization-libs-run/sobol_formula.csv', c, N=n)
    tab = [('0.2861', f('128', 'salib_S1_x1')), ('0.3135', f('128', 'own_formula_S1_x1_raw_Y')), ('0.0275', f('128', 'max_abs_diff_S1_raw_Y')),
           ('1.1e-16', f('128', 'max_abs_diff_S1_standardised_Y')), ('1.1e-16', f('128', 'max_abs_diff_ST_raw_Y')), ('0.0001', f('1024', 'max_abs_diff_S1_raw_Y')),
           ('2.8e-17', f('1024', 'max_abs_diff_ST_raw_Y')), ('0.0000', f('8192', 'max_abs_diff_S1_raw_Y'))]
    diff = f('128', 'own_formula_S1_x1_raw_Y') - f('128', 'salib_S1_x1')
    return given(tab) and diff <= f('128', 'max_abs_diff_S1_raw_Y') + 1e-4 and page_has('l3-6', '推定の前に出力を標準化します', '小さい N で 1 次指数が変わります')


@fact('L3-6-3')
def _():
    pts = doe.latin_hypercube(5, 10, random.Random(180))
    return (len(pts) == 5 and all(len(p) == 10 for p in pts) and all(doe.strata_hit(pts, a, 5) == 5 for a in range(10))
            and page_has('l3-6', '「`lhs(10, 5)` は 10 点 5 因子」: pyDOE の第 1 引数は因子の数です', '1.8.0 は `import pydoe`（小文字）です'))


# --- L3-7 -----------------------------------------------------------------------------------------------------------

@fact('L3-7-1')
def _():
    return (page_has('l3-7', 'LocalDAECollocationAlg', 'DAE で不連続が無ければ前者、モデルが大きくパラメータが少なく不連続があれば後者', 'Nelder–Mead 法', 'Help Center v10.27.0',
                     '[L3-4](l3-4-omc-optimize.md) の OpenModelica も選点法と Ipopt', '同じ入力から同じ数字が出るかは確かめていません')
            and page_has('l1-15', 'サーモスタット', '勾配 0'))


EPS = 2.22e-16


@check('L3-7-2')
def _():
    k = EPS ** (1 / 3)
    return [k, k * 50, k * 20 / 10, k / 3.2e-6]


@fact('L3-7-2')
def _():
    return (page_has('l3-7', 'eps の 3 乗根 × max(x の絶対値, x_typical/10)', '`fmincon`（最適化の既定）、`lsqnonlin`（パラメータ推定の既定）')
            and page_has('l3-3', '最良の刻みを 3.2e-06') and matches('6.06e-06', EPS ** (1 / 3)))


# --- L3-8 -----------------------------------------------------------------------------------------------------------

@check('L3-8-1')
def _():
    return [31.92 / 40, 31.92 / 80]


@fact('L3-8-1')
def _():
    r = pick('optimization-om/sweep_grid.csv', r='3.0', cap='4.0')
    return (matches('31.92', float(r['energy_kwh'])) and matches('53.03', float(r['deviation_kh']))
            and page_has('l3-8', 'KPI は床面積で割る', 'KPI はゾーンの数で割る', '評価の重みを足し合わせた J のような量は、BOPTEST のコアの KPI にありません'))


@check('L3-8-2')
def _():
    d = days(pick('optimization-tools/repos.csv', repo='lbl-srg/GenOpt')['pushed'], CHECK_DAY)
    return [d, d / 365.25]


@fact('L3-8-2')
def _():
    r = pick('optimization-tools/repos.csv', repo='lbl-srg/GenOpt')
    return ((r['pushed'], r['latest_release_tag'], r['latest_release_date']) == ('2016-10-17', 'v3.1.1', '2016-03-30') and r['archived'] == 'false'
            and page_has('l3-8', 'Hooke–Jeeves（複数の出発点も可）、粒子群を勧め、Nelder–Mead 法と Discrete Armijo Gradient は勧めない', '「GenOpt に差分進化がある」: マニュアルの一覧にありません',
                         '動くかは確かめていません'))


# --- L3-9 -----------------------------------------------------------------------------------------------------------

@check('L3-9-1')
def _():
    ps = (1, 2, 3, 4, 5, 6, 8, 12, 24)
    waits = [11 * math.ceil(12 / p) for p in ps]
    ideal = [132 / 11 / math.ceil(12 / p) for p in (4, 5, 6, 12, 24)]
    return waits + ideal + [cost.wall_time(132, 1.0, 5)]


@fact('L3-9-1')
def _():
    return (given([('132', 12 * 11)]) and all(math.ceil(12 / p) * 11 == w for p, w in ((1, 132), (2, 66), (4, 33), (12, 11)))
            and pick('optimization-extra-a/par_equal.csv', quantity='evaluations')['value'] == '60'
            and page_has('l3-9', '世代 × `⌈個体数 / P⌉`', '`P = 12` を超えても、これ以上は短くなりません', '初期集団を含めて 11 回'))


@check('L3-9-2')
def _():
    out = []
    for seeds in (10, 50):
        r = parallel.synchronous_study('rastrigin', pop=12, generations=4, seeds=seeds, seed0=180000)
        out += [r['deferred']['median'], r['immediate']['median'], r['deferred']['evals']]
        if seeds == 50:
            out += [r['deferred']['worst'], r['immediate']['worst']]
    # S206: 1000 通りの種の記録（data/deep-dive-bodies-2026-12-o3/de_deferred_1000seeds.csv）の、評価 60 回の中央値
    big = next(r for r in rows('deep-dive-bodies-2026-12-o3/de_deferred_1000seeds.csv') if r['evals'] == '60')
    return out + [float(big['seeds']), float(big['median_deferred']), float(big['median_immediate'])]


@fact('L3-9-2')
def _():
    a = parallel.synchronous_study('rastrigin', pop=12, generations=4, seeds=10, seed0=180000)
    b = parallel.synchronous_study('rastrigin', pop=12, generations=4, seeds=50, seed0=180000)
    page = {(r['problem'], r['variant']): r for r in rows('optimization-extra-a/par_de.csv')}
    return (a['immediate']['median'] < a['deferred']['median'] and b['deferred']['median'] < b['immediate']['median']
            and b['deferred']['worst'] > b['immediate']['worst']
            and matches('1.28', float(page[('rastrigin', 'deferred')]['median'])) and matches('0.94', float(page[('rastrigin', 'immediate')]['median']))
            and page[('rastrigin', 'deferred')]['evaluations'] == '252' and page_has('l3-9', '1.28', '0.94'))


@check('L3-9-3')
def _():
    return [0.04 / 0.11, 0.05 / 0.09, 0.24 / 0.17, 0.28 / 0.16, 2.5 / 1.07, 2.8 / 0.94]


@fact('L3-9-3')
def _():
    return page_has('l3-9', '| 約 0.3 ms | 0.04〜0.05 s | 0.21〜0.24 s | 0.09〜0.11 s | 0.4〜0.5 倍（遅い） |', '| 約 1.9 ms | 0.24〜0.28 s | 0.21〜0.22 s | 0.16〜0.17 s | 1.5〜1.7 倍 |',
                    '| 約 19 ms | 2.5〜2.8 s | 1.4〜1.6 s | 0.94〜1.07 s | 2.5〜2.7 倍 |', '3 回測った範囲', '切り分けていません')


# --- L3-10 ----------------------------------------------------------------------------------------------------------

@fact('L3-10-1')
def _():
    # L2-12 の混合整数は、緩和が凸な二次計画（目的に 0.002 q² の項）。LPSolve は線形計画なので、「受ける範囲」と言い切らない（S182）
    return (page_has('l2-12', '凸な二次計画', '0.002 q²') and 'は、この `LPSolve` が受ける範囲' not in answer('L3-10-1')
            and page_has('l3-10', '2016 年のブログ', 'NLPQL は逐次二次計画法の一種の名前です（L2-2 の SQP に当たる）', '今の版の機能の一覧ではありません',
                    '`LPSolve` が整数計画を受け付ける', 'MapleSim のモデルにそのまま使えるかは書いていません', '自動取得に 403 を返しました',
                    '取れなかったことを、機能が無いことと読む'))


@check('L3-10-2')
def _():
    return [12 * (5 + 1), 4 ** 5, 4 ** 5 / (12 * (5 + 1))]


@fact('L3-10-2')
def _():
    m = lambda p, o, c: float(pick('optimization-libs-run/morris_room.csv', parameter=p, output=o)[c])
    e = {p: m(p, 'energy', 'own_median_mu_star') for p in ('R', 'cap', 'setpoint', 'cop', 'capacity')}
    d = {p: m(p, 'deviation', 'own_median_mu_star') for p in ('R', 'cap', 'setpoint', 'cop', 'capacity')}
    top = lambda x: sorted(x, key=x.get, reverse=True)[:3]
    lo = lambda p: (m(p, 'energy', 'own_min'), m(p, 'energy', 'own_max'))
    return (top(e) == ['R', 'cop', 'setpoint'] and top(d) == ['R', 'cap', 'setpoint']
            and given([('23.95', e['R']), ('6.81', e['cap']), ('8.91', e['setpoint']), ('23.41', e['cop']), ('1.00', e['capacity']), ('58.68', d['R']),
                       ('38.90', d['cap']), ('37.20', d['setpoint']), ('0.00', d['cop']), ('4.56', d['capacity']),
                       ('15.68', lo('R')[0]), ('31.66', lo('R')[1]), ('1.51', lo('cap')[0]), ('15.62', lo('cap')[1]), ('5.42', lo('setpoint')[0]), ('10.56', lo('setpoint')[1]),
                       ('17.99', lo('cop')[0]), ('31.76', lo('cop')[1]), ('0.42', lo('capacity')[0]), ('1.18', lo('capacity')[1]),
                       ('28.74', m('R', 'deviation', 'own_min')), ('105.19', m('R', 'deviation', 'own_max')), ('12.67', m('cap', 'deviation', 'own_min')),
                       ('72.57', m('cap', 'deviation', 'own_max')), ('20.21', m('setpoint', 'deviation', 'own_min')), ('55.22', m('setpoint', 'deviation', 'own_max')),
                       ('3.18', m('capacity', 'deviation', 'own_min')), ('6.90', m('capacity', 'deviation', 'own_max'))])
            and lo('cap')[0] < lo('setpoint')[0] and lo('cap')[1] > lo('setpoint')[1]
            and page_has('l3-10', '標準のライセンスでは 3 パラメータまで、それ以上は Optimization の option が要る')
            and page_has('l3-6', '行数 N(g+1)') and page_has('l3-15', '順位を 1 つの種で決めてはいけません', '12 軌道'))


# --- L3-11 ----------------------------------------------------------------------------------------------------------

class _Counting(adjoint.Room):
    """simulate を呼んだ回数を数える（二重数の実行も 1 回と数える）。"""
    calls = 0

    def simulate(self, p):
        type(self).calls += 1
        return super().simulate(p)


def _gap_and_calls(n):
    p = adjoint.test_point(n)
    ga = adjoint.Room(96, n).gradient_adjoint(p)
    out = {}
    for name in ('forward', 'central'):
        r = _Counting(96, n)
        _Counting.calls = 0
        r.gradient_fd(p, central=(name == 'central'))
        out[name] = _Counting.calls
    return ga, out


@check('L3-11-1')
def _():
    g, runs = autodiff.gradient(lambda q: q[0] * q[1] + autodiff.sin(q[0]) + q[1] ** 2, [0.5, 2.0])
    p = adjoint.test_point(8)
    ga = adjoint.Room(96, 8).gradient_adjoint(p)
    gd = autodiff.room_gradient(p)
    gap = max(abs(a - b) for a, b in zip(ga, gd)) / max(abs(a) for a in ga)
    ad8 = 8 + 0.0
    central8, forward8 = 2 * 8, 8 + 1
    central96, forward96 = 2 * 96, 96 + 1
    return [g[0], g[1], gap, central8, central96, forward96, forward8 / ad8, forward96 / 96.0]


@fact('L3-11-1')
def _():
    g, runs = autodiff.gradient(lambda q: q[0] * q[1] + autodiff.sin(q[0]) + q[1] ** 2, [0.5, 2.0])
    ok = runs == 2 and abs(g[0] - (2.0 + math.cos(0.5))) < 1e-12 and abs(g[1] - 4.5) < 1e-12
    p = adjoint.test_point(8)
    ga, calls = _gap_and_calls(8)
    gd = autodiff.room_gradient(p)
    gap = max(abs(a - b) for a, b in zip(ga, gd)) / max(abs(a) for a in ga)
    _Counting.calls = 0
    autodiff.gradient(lambda q: _Counting(96, 8).simulate(q)[1], p)
    dual_calls = _Counting.calls  # _gap_and_calls が数え直すので、先に控える
    ga96, calls96 = _gap_and_calls(96)
    return (ok and gap < 1e-12 and matches('6.9e-16', num('optimization-extra-b/ad_summary.csv', 'value', quantity='ad_gap_n8')) and calls == {'forward': 9, 'central': 16}
            and dual_calls == 8 and calls96 == {'forward': 97, 'central': 192}
            and page_has('l3-11', '| 自動微分（N = 8） | 7e-16 |', 'パラメータが `N` 個なら、微分の種を 1 つずつ変えた `N` 回の実行で勾配が揃います'))


@check('L3-11-2')
def _():
    hs = ('0.1', '0.001', '1e-05', '1e-07', '1e-09', '1e-11', '1e-13')
    e = [num('optimization-extra-b/ad_fd_error.csv', 'max_relative_gap_to_adjoint', h=h) for h in hs]
    return [e[i + 1] / e[i] for i in range(6)] and [e[i + 1] / e[i] for i in range(6)] + [math.sqrt(EPS)]


@fact('L3-11-2')
def _():
    hs = ('0.1', '0.001', '1e-05', '1e-07', '1e-09', '1e-11', '1e-13')
    given_ = ['3.210e-14', '3.517e-12', '2.346e-10', '2.204e-08', '2.354e-06', '2.805e-04', '8.652e-02']
    e = [num('optimization-extra-b/ad_fd_error.csv', 'max_relative_gap_to_adjoint', h=h) for h in hs]
    r = [e[i + 1] / e[i] for i in range(6)]
    return (given(zip(given_, e)) and min(e) == e[0] and 60 < min(r) and max(r) > 300 and not all(95 <= x <= 105 for x in r)
            and page_has('l3-11', '目的関数が 2 次式なので、中心差分の打ち切り誤差は 0 に近く', '丸め誤差が `1/h` で増えます', '自動微分には `h` がありません'))


@fact('L3-11-3')
def _():
    t = rows('optimization-extra-b/omc_tunable_probe.csv')
    return (len(t) == 6 and all(r['variability'] == 'fixed' for r in t)
            and pick('optimization-extra-b/omc_fmi3_export.csv', request='buildModelFMU(version="3.0")')['result'] == 'Error: Unknown FMU version 3.0. Only version 1.0 & 2.0 are supported.'
            and page_has('l3-11', 'パラメータを変えて繰り返し動かすなら、L3-1 の `-override` か、パラメータを入力に出す形になります',
                         '`fmi3GetAdjointDerivative` は、`v_seedᵀ·J` を返します', '方向微分は列ごと、随伴は行ごと'))


# --- L3-15 ----------------------------------------------------------------------------------------------------------

def _g2(solver, column):
    return num('optimization-libs-run/global_2d.csv', column, solver=solver)


_DE = 'differential_evolution rand1bin F 0.5 CR 0.9 pop 20, budget '


def _se(p, n=200):
    return 100 * math.sqrt(p * (1 - p) / n)


@check('L3-15-1')
def _():
    out = []
    for b in ('200', '500', '1000'):
        s = _g2(_DE + b, 'success_percent')
        o = _g2(_DE + b, 'own_success_percent')
        se_o, se_s = _se(o / 100), _se(s / 100)
        out += [s - o, se_o, se_s, math.hypot(se_o, se_s), (s - o) / math.hypot(se_o, se_s)]
    return out


@fact('L3-15-1')
def _():
    t = [('11.5', _g2(_DE + '200', 'success_percent')), ('5.5', _g2(_DE + '200', 'own_success_percent')), ('2.3', _g2(_DE + '200', 'se_percent')),
         ('56.0', _g2(_DE + '500', 'success_percent')), ('50.5', _g2(_DE + '500', 'own_success_percent')), ('3.5', _g2(_DE + '500', 'se_percent')),
         ('96.0', _g2(_DE + '1000', 'success_percent')), ('98.5', _g2(_DE + '1000', 'own_success_percent')), ('1.4', _g2(_DE + '1000', 'se_percent'))]
    z = [(_g2(_DE + b, 'success_percent') - _g2(_DE + b, 'own_success_percent')) / math.hypot(_se(_g2(_DE + b, 'own_success_percent') / 100), _se(_g2(_DE + b, 'success_percent') / 100))
         for b in ('200', '500', '1000')]
    return (given(t) and all(_g2(_DE + b, 'trials') == 200 for b in ('200', '500', '1000')) and z[0] > 2 and abs(z[1]) < 2 and abs(z[2]) < 2 and z[2] < 0 < z[1]
            and page_has('l3-15', '合わせた標準誤差 2.8', '範囲外の扱い（自作は端に切り、SciPy は引き直す', '差は約 1 標準誤差', '200 の差は残ります'))


@check('L3-15-2')
def _():
    d2, s2 = _g2('differential_evolution defaults', 'median_evaluations'), _g2(_DE + '1000', 'median_evaluations')
    d5 = num('optimization-libs-run/global_5d.csv', 'median_evaluations', solver='differential_evolution defaults')
    s5 = num('optimization-libs-run/global_5d.csv', 'median_evaluations', solver=_DE + '10000')
    diff2 = _g2('differential_evolution defaults', 'success_percent') - _g2(_DE + '1000', 'success_percent')
    se2 = math.hypot(_g2('differential_evolution defaults', 'se_percent'), _g2(_DE + '1000', 'se_percent'))
    pc = lambda solver, c: num('optimization-libs-run/global_5d.csv', c, solver=solver)
    diff5 = pc('differential_evolution defaults', 'success_percent') - pc(_DE + '10000', 'success_percent')
    se5 = math.hypot(pc('differential_evolution defaults', 'se_percent'), pc(_DE + '10000', 'se_percent'))
    return [d2 / s2, d5 / s5, diff2, se2, diff2 / se2, diff5, se5, diff5 / se5, pc('differential_evolution defaults', 'max_evaluations')]


@fact('L3-15-2')
def _():
    f5 = lambda solver, c: num('optimization-libs-run/global_5d.csv', c, solver=solver)
    t = [('94.5', _g2('differential_evolution defaults', 'success_percent')), ('1.6', _g2('differential_evolution defaults', 'se_percent')),
         ('1953.0', _g2('differential_evolution defaults', 'median_evaluations')), ('96.0', _g2(_DE + '1000', 'success_percent')),
         ('1.4', _g2(_DE + '1000', 'se_percent')), ('1000.0', _g2(_DE + '1000', 'median_evaluations')),
         ('95.0', f5('differential_evolution defaults', 'success_percent')), ('4.9', f5('differential_evolution defaults', 'se_percent')),
         ('14368.5', f5('differential_evolution defaults', 'median_evaluations')), ('52.5', f5(_DE + '10000', 'success_percent')),
         ('7.9', f5(_DE + '10000', 'se_percent')), ('8510.0', f5(_DE + '10000', 'median_evaluations'))]
    return (given(t) and (f5('differential_evolution defaults', 'trials'), f5(_DE + '10000', 'trials')) == (20, 40) and f5(_DE + '10000', 'max_evaluations') == 10000
            and page_has('l3-15', '同じ設定の予算 1000 の 96.0% より評価が約 2 倍かかり、成功率は上がりません', '評価は約 1.7 倍です'))


def _id(call, start, coordinates='log', solver=None):
    hit = [r for r in rows('optimization-libs-run/ident_runs.csv') if r['call'] == call and r['start'] == start and r['coordinates'] == coordinates and (solver is None or r['solver'] == solver)]
    assert len(hit) == 1, (call, start, coordinates, len(hit))
    return hit[0]


@check('L3-15-3')
def _():
    b = int(_id('BFGS (closed-form gradient)', 'near', solver='minimize')['evaluations'])
    return [b, int(_id('BFGS (jac=None)', 'near', solver='minimize')['evaluations']) / b]


@fact('L3-15-3')
def _():
    # 数え方が揃っていない（S182）: BFGS の jac=None は閉形式の (1 + 2 変数) 倍、least_squares は差分でも閉形式でも同じ回数
    cnt = lambda call, st, s: int(_id(call, st, solver=s)['evaluations'])
    same_count = all(cnt(f'{m}, jac=2-point', st, 'least_squares') == cnt(f'{m}, closed-form Jacobian', st, 'least_squares') for m in ('lm', 'trf') for st in ('near', 'far'))
    triple = all(cnt('BFGS (jac=None)', st, 'minimize') == 3 * cnt('BFGS (closed-form gradient)', st, 'minimize') for st in ('near', 'far'))
    order = cnt('BFGS (closed-form gradient)', 'near', 'minimize') > cnt('trf, jac=2-point', 'near', 'least_squares') > cnt('lm, jac=2-point', 'near', 'least_squares')
    near =[('lm, jac=2-point', 'least_squares', 8), ('trf, jac=2-point', 'least_squares', 9), ('BFGS (jac=None)', 'minimize', 45)]
    far = [('trf, jac=2-point', 'least_squares', 8), ('lm, jac=2-point', 'least_squares', 10), ('BFGS (jac=None)', 'minimize', 57)]
    ok = all(int(_id(c, 'near', solver=s)['evaluations']) == n for c, s, n in near) and all(int(_id(c, 'far', solver=s)['evaluations']) == n for c, s, n in far)
    same = lambda r: (r['G_w_per_k'], r['C_j_per_k']) == ('100.9607', '986844.2')
    nm = _id('Nelder-Mead (defaults)', 'near')
    raw = _id('BFGS (jac=None)', 'near', coordinates='raw')
    return (ok and same_count and triple and order and all(same(_id(c, st, solver=s)) for c, s, _ in near for st in ('near',)) and all(same(_id(c, 'far', solver=s)) for c, s, _ in far)
            and (nm['evaluations'], nm['G_w_per_k'], nm['C_j_per_k']) == ('66', '100.9632', '986839.7')
            and (raw['evaluations'], raw['G_w_per_k'], raw['C_j_per_k'], raw['scipy_status']) == ('240', '100.9487', '987016.3', '2')
            and page_has('l3-15', '評価は目的関数（または残差）を呼んだ回数です', '座標の尺度を合わせる効果は、ライブラリでも同じです'))
