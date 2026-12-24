"""ソルバーの掘り下げ資料 L3 の「確かめる問い」（book/deep-dive/solvers/exercises/l3.md、S176）の形と、解答の数字の検査。標準ライブラリだけ、通信しない。

L1・L2 の検査（test_solver_exercises.py）と同じ仕組みで、同じ照合の関数（tokens・matches・parse・csv_value）を使う。
解答の数字は、(a) 記録の CSV（omc・Rumoca・FMPy・OpenFOAM の手元の実行の記録。ここでは CSV を読むだけで、ツールは呼ばない）の値、
(b) src/Python/solvers/ の関数を既定以外の引数で呼んだ結果、(c) 手計算の式の値、のどれか。問題の文に書いて与えた数字は、解答で繰り返してよい。
CHECKS は問いごとの数字、FACTS は数字にならない主張（向き・順位・ページに書いてあること）の検査。
`python3 tests/test_solver_exercises_l3.py --dump` は、各問いの値を表示する（解答を書くときに使う）。
"""
import csv
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/solvers'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
EXDIR = ROOT / 'book/deep-dive/solvers/exercises'
BOOK = ROOT / 'book/deep-dive/solvers'

import audit_l3 as al3  # noqa: E402
import cosim  # noqa: E402
import fixed_rt  # noqa: E402
import parallel_cost  # noqa: E402
import rk  # noqa: E402
import stability as st  # noqa: E402
from test_solver_exercises import csv_value, log2, matches, parse, significant, tokens  # noqa: E402

KINDS = {'手計算', '実行', '解釈', '選ぶ', '誤り', '段'}
PAGES = [f'L3-{n}' for n in range(1, 13)]
CHECKS, FACTS = {}, {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


def fact(pid):
    def reg(fn):
        FACTS[pid] = fn
        return fn
    return reg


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
    """ページの本文に、数字・名前の断片が書かれていること（ページの書き換えで問いが古くならないための見張り）。"""
    text = next(BOOK.glob(f'{name}-*.md')).read_text(encoding='utf-8')
    return all(s in text for s in snippets)


def from_page(name, snippet, number):
    """ページに書かれた断片が見つかれば、その中の数を返す（見つからなければ nan で、解答の照合が落ちる）。"""
    text = next(BOOK.glob(f'{name}-*.md')).read_text(encoding='utf-8')
    return float(number) if snippet in text else float('nan')


_FR = []


def fr_ref():
    if not _FR:
        _FR.append(fixed_rt.reference())
    return _FR[0]


# --- L3-1 ---------------------------------------------------------------------------------------------------------------

@check('L3-1-1')
def _():
    d = pick('solver-om/methods.csv', model='RoomControl', method='dassl', build='default')
    f = pick('solver-om/flags.csv', model='RoomControl', method='dassl', flags='-noRootFinding')
    return [int(f['steps']) / int(d['steps']), int(f['f_calls']) / int(d['f_calls']), int(f['jac_calls']) / int(d['jac_calls']),
            float(f['max_error']) / float(d['max_error'])]


@fact('L3-1-1')
def _():
    d = pick('solver-om/methods.csv', model='RoomControl', method='dassl', build='default')
    f = pick('solver-om/flags.csv', model='RoomControl', method='dassl', flags='-noRootFinding')
    given = [(d['steps'], '2021'), (d['f_calls'], '2329'), (d['jac_calls'], '1671'), (d['max_error'], '0.0122'),
             (f['steps'], '3277'), (f['f_calls'], '3642'), (f['jac_calls'], '2732'), (f['max_error'], '0.03754')]
    return all(a == b for a, b in given) and page_has('l3-1', '-noRootFinding')


def _tol(model, t):
    return num('solver-om/tolerance.csv', 'max_error', model=model, method='dassl', tolerance=t)


@check('L3-1-2')
def _():
    out = []
    for m in ('RC', 'Stiff2', 'RoomControl'):
        e = [_tol(m, t) for t in ('1e-4', '1e-6', '1e-8', '1e-10')]
        out += [e[i] / e[i + 1] for i in range(3)]
    return out + [_tol('RoomControl', '1e-4') / _tol('RoomControl', '1e-3')]


@fact('L3-1-2')
def _():
    """100 分の 1 の 9 つの比は、どれも 80〜120 に入らない。RoomControl は 1e-3 から 1e-5 で最大誤差が下がらない。"""
    ratios = []
    for m in ('RC', 'Stiff2', 'RoomControl'):
        e = [_tol(m, t) for t in ('1e-4', '1e-6', '1e-8', '1e-10')]
        ratios += [e[i] / e[i + 1] for i in range(3)]
    rc = [_tol('RoomControl', t) for t in ('1e-3', '1e-4', '1e-5')]
    table = {('RC', '1e-4'): '9.439e-05', ('RC', '1e-6'): '2.719e-06', ('RC', '1e-8'): '4.069e-08', ('RC', '1e-10'): '8.673e-10',
             ('Stiff2', '1e-4'): '0.0002519', ('Stiff2', '1e-6'): '1.899e-06', ('Stiff2', '1e-8'): '4.207e-08', ('Stiff2', '1e-10'): '1.168e-09',
             ('RoomControl', '1e-3'): '0.01092', ('RoomControl', '1e-4'): '0.02466', ('RoomControl', '1e-5'): '0.02488', ('RoomControl', '1e-6'): '0.0122',
             ('RoomControl', '1e-8'): '0.0007213', ('RoomControl', '1e-10'): '5.205e-06'}
    given = all(matches(s, _tol(m, t)) for (m, t), s in table.items())
    return given and len(ratios) == 9 and not any(80 <= r <= 120 for r in ratios) and min(ratios) > 1 and rc[0] < rc[1] < rc[2]


@check('L3-1-3')
def _():
    d = pick('solver-om/methods.csv', model='Stiff2', method='cvode', build='default')
    b = pick('solver-om/flags.csv', model='Stiff2', method='cvode', flags='-cvodeLinearMultistepMethod=CV_BDF')
    return [int(b['steps']) / int(d['steps']), int(b['f_calls']) / int(d['f_calls']), float(b['max_error']) / float(d['max_error'])]


@fact('L3-1-3')
def _():
    a = pick('solver-om/flags.csv', model='Stiff2', method='cvode', flags='-cvodeLinearMultistepMethod=CV_ADAMS')
    b = pick('solver-om/flags.csv', model='Stiff2', method='cvode', flags='-cvodeLinearMultistepMethod=CV_BDF')
    d = pick('solver-om/methods.csv', model='Stiff2', method='cvode', build='default')
    return (a['note'], b['note']) == ('cvode_lmm=CV_BDF', 'cvode_lmm=CV_ADAMS') and (a['steps'], a['f_calls'], a['max_error']) == (d['steps'], d['f_calls'], d['max_error']) \
        and (d['steps'], d['f_calls'], d['max_error'], b['steps'], b['f_calls'], b['max_error']) == ('581', '607', '5.523e-07', '9419', '9677', '2.37e-05')


# --- L3-2 ---------------------------------------------------------------------------------------------------------------

@check('L3-2-1')
def _():
    nominal = 300.0
    modelon_atol, om_atol = 1e-4 * 0.01 * nominal, 1e-6 * nominal
    modelon, om = modelon_atol + 1e-4 * nominal, om_atol + 1e-6 * nominal
    return [modelon_atol, om_atol, modelon, om, modelon / om, 1e-3 * 0.01]


@fact('L3-2-1')
def _():
    return page_has('l3-2', '10^-6', '`rtol` の 0.01 倍に状態の公称値を掛けた値', '全体の許容誤差に 0.01 を掛けて使う', 'Modelon が 1e-4', 'MapleSim が 1e-5')


@check('L3-2-2')
def _():
    return [st.amplification(rk.TRAPEZOID, -1000), st.amplification(rk.BACKWARD_EULER, -1000)]


@fact('L3-2-2')
def _():
    return page_has('l3-2', 'DAE なら ode23t', '固定で ODE なら ode3、DAE なら ode14x', 'auto が daessc を選び', '剛ければ ode15s、剛くなければ ode45', '最初の選択') \
        and page_has('l3-2', 'ode15s は安定だが振動を減衰させがち、ode23t は振動をよく捉えるが安定性が下がる')


# --- L3-3 ---------------------------------------------------------------------------------------------------------------

@check('L3-3-1')
def _():
    scale = lambda y: 1e-6 + y * 1e-3
    return [scale(1.0), scale(1e-3), scale(1e-6), 1e-6 / 1e-3, 1e-3 * 1e-6, 1e-6 / (1e-3 * 1e-6), scale(293.15), scale(20.0), scale(293.15) / scale(20.0)]


@fact('L3-3-1')
def _():
    return page_has('l3-3', '`rtol` が 1e-3、`atol` が 1e-6', '係数と刻みの規則を SciPy に合わせた', '1e-3 より大きくするのは勧めない')


@check('L3-3-2')
def _():
    return [from_page('l3-5', '`SUNDIALS_VERSION` | なし | 5.4.0', 5.4), from_page('l3-3', '版は 7.9.0 で', 7.9), from_page('l3-6', '5.3.0', 5.3), from_page('l3-5', 'OpenModelica 1.27.2', 1.27)]


@fact('L3-3-2')
def _():
    return page_has('l3-3', 'NDF 修正と準定数刻み', '固定先頭係数', 'superseded by daskr.tgz', 'DDASPK を勧めます') and page_has('l3-5', '5.4.0') and page_has('l3-6', '5.3.0') and page_has('l3-3', '7.9.0')


# --- L3-4 ---------------------------------------------------------------------------------------------------------------

def _rum(model, solver):
    return pick('solver-rumoca/runs.csv', model=model, solver=solver)


@check('L3-4-1')
def _():
    return [float(_rum(m, 'bdf')['max_error']) / float(_rum(m, 'rk-like')['max_error']) for m in ('Decay', 'RC', 'Stiff2', 'RoomControl')] \
        + [float(_rum('RoomControl', 'bdf')['switch_time_error_s']) / float(_rum('RoomControl', 'rk-like')['switch_time_error_s'])]


@fact('L3-4-1')
def _():
    """auto は 4 モデルとも bdf と同じ出力で、bdf のほうが小さいのは 2 モデル（Decay・Stiff2）、rk-like のほうが小さいのは 2 モデル（RC・RoomControl）。"""
    ms = ('Decay', 'RC', 'Stiff2', 'RoomControl')
    same = all(_rum(m, 'auto')['same_as_bdf'] == 'yes' and _rum(m, 'auto')['max_error'] == _rum(m, 'bdf')['max_error'] for m in ms)
    bdf_wins = [m for m in ms if float(_rum(m, 'bdf')['max_error']) < float(_rum(m, 'rk-like')['max_error'])]
    given = {m: (_rum(m, 'bdf')['max_error'], _rum(m, 'rk-like')['max_error'], _rum(m, 'velimplicit')['max_error']) for m in ms}
    shown = {'Decay': ('1.94e-07', '5.015e-07', '1.839e-05'), 'RC': ('2.52e-06', '3.537e-07', '0.0001839'), 'Stiff2': ('1.283e-06', '1.855e-06', '0.0009271'),
             'RoomControl': ('0.0002786', '2.169e-05', '6.64e-06')}
    intervals = {m: _rum(m, 'bdf')['dt'] for m in ms}                       # S179: 問題文の出力間隔を記録の列から確かめる
    return intervals == {'Decay': '0.1', 'RC': '0.01', 'Stiff2': '0.01', 'RoomControl': '60'} and same and bdf_wins == ['Decay', 'Stiff2'] and all(matches(a, float(b)) for m in ms for a, b in zip(shown[m], given[m])) \
        and (_rum('RoomControl', 'bdf')['switch_time_error_s'], _rum('RoomControl', 'rk-like')['switch_time_error_s']) == ('0.1787', '0.01402')


def _dt(model, solver, dt):
    return pick('solver-rumoca/dt.csv', model=model, solver=solver, dt=dt)


def _rtol(model, solver, tol):
    return num('solver-rumoca/tolerance.csv', 'max_error', model=model, solver=solver, how='--rtol --atol', tolerance=tol)


@check('L3-4-2')
def _():
    a, b, c = (float(_dt('Stiff2', 'bdf', d)['max_error']) for d in ('0.1', '0.01', '0.001'))
    return [b / a, c / b, _rtol('Stiff2', 'bdf', '1e-6') / _rtol('Stiff2', 'bdf', '1e-8'), _rtol('Stiff2', 'bdf', '1e-8') / _rtol('Stiff2', 'bdf', '1e-10')]


@fact('L3-4-2')
def _():
    same = {_dt('Stiff2', 'bdf', d)['value_at_1s'] for d in ('0.1', '0.01', '0.001', '(none)')} == {'0.36787965074964857'}
    dec = [float(_dt('Decay', 'bdf', d)['max_error']) for d in ('0.1', '0.01', '0.001')]
    st2 = [float(_dt('Stiff2', 'bdf', d)['max_error']) for d in ('0.1', '0.01', '0.001')]
    given = (_dt('Stiff2', 'bdf', '0.1')['max_error'], _dt('Stiff2', 'bdf', '0.01')['max_error'], _dt('Stiff2', 'bdf', '0.001')['max_error'])
    return same and page_has('l3-4', 'Optional fixed output interval') and given == ('1.278e-06', '1.283e-06', '2.866e-06') and dec[0] <= dec[1] <= dec[2] and st2[0] < st2[1] < st2[2] \
        and (_rtol('Stiff2', 'bdf', '1e-6'), _rtol('Stiff2', 'bdf', '1e-8'), _rtol('Stiff2', 'bdf', '1e-10')) == (1.283e-06, 6.772e-08, 1.128e-09)


@check('L3-4-3')
def _():
    w = {s: float(_rum('RoomControl', s)['wall_s']) for s in ('rk-like', 'velimplicit')}
    others = [(float(_rum(m, 'velimplicit')['max_error']) / float(min((_rum(m, s) for s in ('bdf', 'rk-like')), key=lambda r: float(r['max_error']))['max_error'])) for m in ('Decay', 'RC', 'Stiff2')]
    return [w['velimplicit'] / w['rk-like'], float(_rum('RoomControl', 'velimplicit')['max_error'])] + others


@fact('L3-4-3')
def _():
    e = {s: float(_rum('RoomControl', s)['switch_time_error_s']) for s in ('auto', 'bdf', 'rk-like', 'velimplicit')}
    wall = {s: float(_rum('RoomControl', s)['wall_s']) for s in ('auto', 'bdf', 'rk-like', 'velimplicit')}
    ok05 = sorted(s for s in e if e[s] <= 0.05)
    ok005 = sorted(s for s in e if e[s] <= 0.005)
    best = min((s for s in ok05), key=lambda s: wall[s])
    vdp = {r['solver']: r for r in rows('solver-rumoca/vdp.csv')}
    # S179: 切替の多い RoomControl の記録は 1 つだけで、そこでは velimplicit が最大誤差・切替時刻とも最小。切替のない 3 モデルでは最大
    sw = {m: _rum(m, 'velimplicit')['switches'] for m in ('Decay', 'RC', 'Stiff2', 'RoomControl')}
    return sw == {'Decay': '', 'RC': '', 'Stiff2': '', 'RoomControl': '127'} and min(e, key=e.get) == 'velimplicit' \
        and wall['velimplicit'] / wall['rk-like'] > 3000 and _rum('RoomControl', 'velimplicit')['wall_s'] == '1.8e+02' \
        and ok05 == ['rk-like', 'velimplicit'] and ok005 == ['velimplicit'] and best == 'rk-like' and e == {'auto': 0.1787, 'bdf': 0.1787, 'rk-like': 0.01402, 'velimplicit': 0.004284} \
        and wall['rk-like'] == 0.047 and wall['velimplicit'] == 180.0 and vdp['velimplicit']['completed'] == 'no' and float(vdp['bdf']['wall_s']) < 0.1 and float(vdp['rk-like']['wall_s']) >= 4 \
        and all(_rum(m, 'velimplicit')['max_error'] != '' for m in ('Decay', 'RC', 'Stiff2', 'RoomControl')) \
        and float(_rum('RoomControl', 'velimplicit')['max_error']) < min(float(_rum('RoomControl', s)['max_error']) for s in ('bdf', 'rk-like')) \
        and all(float(_rum(m, 'velimplicit')['max_error']) > max(float(_rum(m, s)['max_error']) for s in ('bdf', 'rk-like')) for m in ('Decay', 'RC', 'Stiff2'))


# --- L3-5 ---------------------------------------------------------------------------------------------------------------

def _fmu(name, step):
    return num('solver-om/fmu_error.csv', 'max_error_K', fmu=name, step_s=step)


@check('L3-5-1')
def _():
    return [_fmu('ThermalPlantCVODE', '1') / _fmu('ThermalPlantCVODE', '3'), _fmu('ThermalPlantTightCVODE', '1') / _fmu('ThermalPlantTightCVODE', '3'),
            math.log(_fmu('ThermalPlant', '10') / _fmu('ThermalPlant', '3')) / math.log(10 / 3), math.log(_fmu('ThermalPlant', '3') / _fmu('ThermalPlant', '1')) / math.log(3), max(_fmu('ThermalNative', s) for s in ('10', '3', '1')),
            _fmu('ThermalPlant', '1') / _fmu('ThermalPlantCVODE', '1')]


@fact('L3-5-1')
def _():
    given = [(_fmu('ThermalPlant', s), _fmu('ThermalPlantCVODE', s), _fmu('ThermalPlantTightCVODE', s), _fmu('ThermalNative', s)) for s in ('10', '3', '1')]
    return given == [(0.9601, 0.0005793, 3.423e-07, 5.684e-14), (0.2794, 0.0002734, 5.724e-08, 1.705e-13), (0.09235, 0.0005306, 1.348e-07, 3.979e-13)]


def _me(rtol):
    return num('solver-fmu-types/me_error.csv', 'max_error_K', solver='CVode', setting='relative_tolerance', relative_tolerance=rtol)


@check('L3-5-2')
def _():
    cs = num('solver-om/fmu_tolerance.csv', 'max_error_K', fmu='ThermalPlantCVODE', how='fmi2SetupExperiment tolerance = 0.001')
    tight = num('solver-om/fmu_tolerance.csv', 'max_error_K', fmu='ThermalPlantTightCVODE', how='experiment(Tolerance=1e-10) at export')
    rows10, rows01 = (int(pick('solver-om/fmu_error.csv', fmu='ThermalPlantCVODE', step_s=s)['outputs']) for s in ('10', '0.1'))
    return [_me('0.001') / _me('1e-10'), cs / tight, _fmu('ThermalPlantCVODE', '10') / _fmu('ThermalPlantCVODE', '0.1'), rows01 / rows10]


@fact('L3-5-2')
def _():
    cs = {h: num('solver-om/fmu_tolerance.csv', 'max_error_K', fmu='ThermalPlantCVODE', how=f'fmi2SetupExperiment tolerance = {h}') for h in ('0.001', '1e-06', '1e-10')}
    tight = num('solver-om/fmu_tolerance.csv', 'max_error_K', fmu='ThermalPlantTightCVODE', how='experiment(Tolerance=1e-10) at export')
    return set(cs.values()) == {0.0005793} and tight < 1e-4 and cs['0.001'] > 1e-4 and _fmu('ThermalPlantCVODE', '0.1') < 1e-4 \
        and (_me('0.001'), _me('1e-10')) == (0.128, 1.676e-07) and (pick('solver-om/fmu_error.csv', fmu='ThermalPlantCVODE', step_s='10')['outputs'], pick('solver-om/fmu_error.csv', fmu='ThermalPlantCVODE', step_s='0.1')['outputs']) == ('61', '6001')


@check('L3-5-3')
def _():
    lam = 10.0 / 1000.0                                      # G / C
    out = []
    for h in (30.0, 10.0):
        exact, euler = math.exp(-lam * h), 1 - lam * h
        errs = [50.0 * (exact ** n - euler ** n) for n in range(1, round(600 / h) + 1)]
        n = max(range(len(errs)), key=lambda i: errs[i]) + 1
        out += [euler, exact, n * h, errs[n - 1]]
    e30 = [50.0 * (math.exp(-0.3 * n) - 0.7 ** n) for n in (1, 2, 4)]
    return out + [out[3] / out[7], lam] + e30


@fact('L3-5-3')
def _():
    """手計算の最大誤差が、記録（CSV）の最大誤差と 4 桁で一致する。T の厳密解は 343.15 - 50 exp(-t/100)。"""
    return abs(50 * (math.exp(-0.9) - 0.7 ** 3) - _fmu('ThermalPlant', '30')) < 5e-4 and abs(50 * (math.exp(-1.0) - 0.9 ** 10) - _fmu('ThermalPlant', '10')) < 5e-5 \
        and 293.15 + 500 / 10 == 343.15


# --- L3-6 ---------------------------------------------------------------------------------------------------------------

@check('L3-6-1')
def _():
    e10, e1 = _fmu('ThermalPlant', '10'), _fmu('ThermalPlant', '1')
    e3 = _fmu('ThermalPlant', '3')
    return [e10 / e1, math.log(e10 / e3) / math.log(10 / 3), math.log(e3 / e1) / math.log(3)]


@fact('L3-6-1')
def _():
    ev = lambda **w: num('solver-fmu-types/me_error.csv', 'max_error_K', solver='Euler', **w)
    return ev(setting='step_size smaller than output_interval', output_interval_s='10', step_size_s='1') == 0.9601 \
        and ev(setting='step_size smaller than output_interval', output_interval_s='10', step_size_s='0.1') == 0.9601 \
        and ev(setting='relative_tolerance with Euler', relative_tolerance='0.001') == 0.9601 and ev(setting='relative_tolerance with Euler', relative_tolerance='1e-10') == 0.9601 \
        and _fmu('ThermalPlant', '3') == 0.2794 and _fmu('ThermalPlant', '1') < 0.1 < _fmu('ThermalPlant', '3')


T_HIT = 1.5334140413                                         # 最初の衝突の時刻（L3-6 の本文）


@check('L3-6-2')
def _():
    delays = [math.ceil(T_HIT / h - 1e-9) * h - T_HIT for h in (0.1, 0.01, 0.001)]
    cv = lambda interval, rtol: pick('solver-fmu-types/me_events.csv', model='Ball', solver='CVode', output_interval_s=interval, relative_tolerance=rtol)['event_time_error_s']
    grid = [round(math.ceil(T_HIT / h - 1e-9) * h, 6) for h in (0.1, 0.01, 0.001)]
    return grid + delays + [float(cv('0.1', '')) / float(cv('0.1', '1e-08')), float(cv('0.1', '')) / float(cv('0.01', ''))]


@fact('L3-6-2')
def _():
    ball = lambda interval: float(pick('solver-fmu-types/me_events.csv', model='Ball', solver='Euler', output_interval_s=interval, relative_tolerance='')['event_time_error_s'])
    delays = [math.ceil(T_HIT / h - 1e-9) * h - T_HIT for h in (0.1, 0.01, 0.001)]
    # CSV は有効数字 4 桁なので、相対 1e-3 で照合する
    cv = lambda interval, rtol: pick('solver-fmu-types/me_events.csv', model='Ball', solver='CVode', output_interval_s=interval, relative_tolerance=rtol)['event_time_error_s']
    shown = {('0.1', ''): '1.802e-06', ('0.01', ''): '1.299e-06', ('0.1', '1e-08'): '1.965e-08'}
    return all(abs(a - ball(s)) < 1e-3 * ball(s) for a, s in zip(delays, ('0.1', '0.01', '0.001'))) and page_has('l3-6', '1.5334140413') \
        and all(cv(i, r) == v for (i, r), v in shown.items())


# --- L3-7 ---------------------------------------------------------------------------------------------------------------

@check('L3-7-1')
def _():
    e = {s: [cosim.run_explicit(s, n) for n in (16, 32, 64)] for s in cosim.SCHEMES}
    slope = {s: log2(e[s][1], e[s][2]) for s in e}
    return [*(e[s][0] for s in cosim.SCHEMES), *(slope[s] for s in cosim.SCHEMES), e['gs-hold'][0] / e['jacobi-hold'][0], e['jacobi-linear'][0] / e['gs-linear'][0]]


@fact('L3-7-1')
def _():
    """5 つの H（n = 4〜64）のすべてで、保持は Jacobi 型が小さく、外挿は Gauss–Seidel 型（外挿と補間）が小さい。"""
    ns = (4, 8, 16, 32, 64)
    hold = all(cosim.run_explicit('jacobi-hold', n) < cosim.run_explicit('gs-hold', n) for n in ns)
    lin = all(cosim.run_explicit('gs-linear', n) < cosim.run_explicit('jacobi-linear', n) for n in ns)
    return hold and lin


def gs_limit(r):
    """部品が Euler の Gauss–Seidel 型の限界 λH。f(x) = 1 - x + r x^2/(1+r)^2 が 1 に届く x と、-1 に届く x の小さいほう。"""
    c = r / (1 + r) ** 2
    hit_one = 1 / c
    if 8 * c < 1:
        hit_minus = (1 - math.sqrt(1 - 8 * c)) / (2 * c)
        return min(hit_one, hit_minus)
    return hit_one


@check('L3-7-2')
def _():
    lam = 400.0 * (1 / 1e6 + 1 / 4e6)
    return [lam, 2 / lam, gs_limit(4.0), gs_limit(4.0) / lam, gs_limit(16.0), gs_limit(1.0), 1 / (4.0 / 25.0), 4.0 / 25.0, 1 / (16.0 / 289.0)]


@fact('L3-7-2')
def _():
    near = lambda r: abs(gs_limit(r) - cosim.analytic_limit('gs-euler', r)) < 2e-3
    return all(near(r) for r in (1.0, 4.0, 16.0, 100.0)) and abs(cosim.analytic_limit('jacobi-euler', 4.0) - 2.0) < 2e-3 and abs(cosim.lam() - 1.25e-4) < 1e-12 \
        and 8 * (16 / 17 ** 2) < 1 < 8 * (4 / 25) and abs(st.real_limit(rk.EULER) - 2.0) < 1e-3


@check('L3-7-3')
def _():
    e = lambda s, n: cosim.run_explicit(s, n)
    return [cosim.lam(), cosim.lam() * 1000, cosim.stability_limit('jacobi-linear', 4.0), e('jacobi-linear', 16), e('gs-linear', 16), e('jacobi-hold', 64), e('gs-hold', 64),
            cosim.run_implicit('jacobi', 4000.0)[0]]


@fact('L3-7-3')
def _():
    """条件（状態を戻せない、最大誤差 0.02 K 以下）を満たす最小の刻み数は、保持が 64、外挿が 16（Jacobi 型・Gauss–Seidel 型とも）。反復連成の H = 4000 は 0.02 K を超える。"""
    ok = lambda s: min(n for n in (4, 8, 16, 32, 64) if cosim.run_explicit(s, n) <= 0.02)
    imp = cosim.run_implicit('jacobi', 4000.0)[0]
    # S179: 外挿は入力の微分を渡して使うので、canInterpolateInputs が true の FMU に限る（OpenModelica の FMU は true、C 製は false）
    if not (page_has('l3-5', '| `canInterpolateInputs` | true | true | （なし。既定 false） |') and page_has('l3-7', 'canInterpolateInputs')):
        return False
    shown = {'jacobi-hold': ('0.07626', '0.03788', '0.01887'), 'gs-hold': ('0.1024', '0.05155', '0.02586'),
             'jacobi-linear': ('0.01427', '0.003658', '0.0009259'), 'gs-linear': ('0.01392', '0.003612', '0.0009201')}
    if not all(matches(s, cosim.run_explicit(k, n)) for k, v in shown.items() for s, n in zip(v, (16, 32, 64))):
        return False
    return (ok('jacobi-hold'), ok('jacobi-linear'), ok('gs-linear')) == (64, 16, 16) and cosim.run_explicit('gs-hold', 64) > 0.02 and imp > 0.02


# --- L3-8 ---------------------------------------------------------------------------------------------------------------

@check('L3-8-1')
def _():
    tn = 0.02
    w = 2 * math.pi / tn
    lim = tn / math.pi
    return [lim, w, 2 / w, st.imaginary_limit(rk.RK4) / w, st.imaginary_limit(rk.RK4) / 2, st.imaginary_limit(rk.DOPRI5) / w, st.imaginary_limit(rk.DOPRI5) / 2,
            st.imaginary_limit(rk.RK4), st.imaginary_limit(rk.DOPRI5)]


@fact('L3-8-1')
def _():
    return abs(0.02 / math.pi - 2 / (2 * math.pi / 0.02)) < 1e-15 and page_has('l3-8', 'Δt/Tn < 1/π')


@check('L3-8-2')
def _():
    sp = [float(r['ci_error_K']) for r in rows('recorded-convergence/convergence_space.csv')]
    tm = [float(r['ci_difference_K']) for r in rows('recorded-convergence/convergence_time.csv')]
    return [log2(sp[0], sp[1]), log2(sp[1], sp[2]), log2(tm[0], tm[1]), log2(tm[1], tm[2]), sp[1] / sp[2], tm[0] / tm[2]]


@fact('L3-8-2')
def _():
    sp = [r['ci_error_K'] for r in rows('recorded-convergence/convergence_space.csv')]
    tm = [r['ci_difference_K'] for r in rows('recorded-convergence/convergence_time.csv')]
    return sp == ['0.098342', '0.024771', '0.0063351'] and tm == ['0.0069695', '0.0034818', '0.0017403'] and page_has('l3-8', 'GAMG、tolerance 1e-6、relTol 0.1、maxIter 10')


# --- L3-9 ---------------------------------------------------------------------------------------------------------------

@check('L3-9-1')
def _():
    v = lambda **w: int(pick('solver-borrow/cvode_events.csv', **w)['switches'])
    return [127 - v(fmpy='0.3.26', variant='stock'), 127 - v(fmpy='0.3.26', variant='maximum step 100 s'), 127 - v(fmpy='0.3.26', variant='maximum step 10 s'), 127 - 124]


@fact('L3-9-1')
def _():
    c = lambda **w: pick('solver-borrow/cvode_events.csv', **w)
    e = lambda step: pick('solver-borrow/events_borrow.csv', step_s=step, variant='RK4, event indicators checked at the end of each step')
    none = pick('solver-borrow/events_borrow.csv', variant='RK4, no event handling')
    return [c(fmpy='0.3.26', variant='stock')['switches'], c(fmpy='0.3.26', variant='maximum step 100 s')['switches'], c(fmpy='0.3.26', variant='maximum step 10 s')['switches'],
            c(fmpy='0.3.26', variant='CVode re-initialised after every state event')['switches'], c(fmpy='0.3.32', variant='stock')['switches']] == ['68', '106', '125', '127', '127'] \
        and (e('10')['switches'], e('1')['switches'], e('1')['max_switch_time_error_s'], none['switches'], none['final_T_K']) == ('124', '127', '137.6', '0', '308.15')


@check('L3-9-2')
def _():
    r = {k: pick('solver-borrow/rhs_borrow.csv', integrator='Dormand-Prince 5(4)', setting=k) for k in ('rtol = 0.001, atol = 1e-06', 'rtol = 1e-06, atol = 1e-09', 'rtol = 1e-09, atol = 1e-12')}
    rej = [(int(x['f_calls']) - 1) / 6 - int(x['steps']) for x in r.values()]
    n = 200
    return rej + [n + 1, 3 * (n + 1)]


@fact('L3-9-2')
def _():
    r = [pick('solver-borrow/rhs_borrow.csv', integrator='Dormand-Prince 5(4)', setting=k) for k in ('rtol = 0.001, atol = 1e-06', 'rtol = 1e-06, atol = 1e-09', 'rtol = 1e-09, atol = 1e-12')]
    return [(x['steps'], x['f_calls']) for x in r] == [('6', '37'), ('13', '79'), ('43', '265')] and all((int(x['f_calls']) - 1) % 6 == 0 for x in r) and page_has('l3-9', 'n + 1 回')


@check('L3-9-3')
def _():
    tight = pick('solver-om/fmu_tolerance.csv', fmu='ThermalPlantCVODE', how='fmi2SetupExperiment tolerance = 0.001')['max_error_K']
    none = pick('solver-borrow/events_borrow.csv', variant='RK4, no event handling')['final_T_K']
    ev = pick('solver-borrow/events_borrow.csv', step_s='1', variant='RK4, event indicators checked at the end of each step')['max_switch_time_error_s']
    return [float(tight), float(none), float(ev)]


@fact('L3-9-3')
def _():
    return page_has('l3-9', '1. ME の FMU', '5. ツールの設定', '貸すのは境界の値の交換・補間・加速です', '決まるのは ME だけです') and (pick('solver-borrow/events_borrow.csv', variant='RK4, no event handling')['switches'] == '0')


# --- L3-10 --------------------------------------------------------------------------------------------------------------

@check('L3-10-1')
def _():
    ref = fr_ref()
    r = {(m, s): fixed_rt.run(m, s, ref) for m, s in (('euler', 80), ('euler', 160), ('rk4', 40), ('rk4', 80), ('be1', 20), ('be1', 160))}
    edge = {m: next(k for k in range(20, 401) if fixed_rt.run(m, k, ref)['stable']) for m in ('euler', 'rk4')}      # 発散しない最小の歩数（S205）
    star = al3.steady()
    settled = {'euler': al3.first_settled('euler', star, 90), 'rk4': al3.first_settled('rk4', star, 63)}            # 定常解に落ち着く最小の歩数（S209）
    return [r[('euler', 160)]['max_error'], r[('rk4', 80)]['max_error'], 2 / 175.4, 2.7853 / 175.4, r[('be1', 20)]['max_error'], r[('be1', 160)]['max_error'],
            r[('be1', 20)]['max_error'] / r[('be1', 160)]['max_error'], 1 / 80, 1 / 160, 1 / 40, 1 / 20, edge['euler'], edge['rk4'], 1 / edge['euler'], 1 / edge['rk4'],
            settled['euler'], settled['rk4'], 1 / settled['euler'], 1 / settled['rk4']]


@fact('L3-10-1')
def _():
    ref = fr_ref()
    st_ = lambda m, s: fixed_rt.run(m, s, ref)['stable']
    # S179: 問題に与えた「最大の固有値 -175.4」（u = 0 のまわりの線形部分: 三重対角 Toeplitz の c*(2 + 2 cos(pi/(n+1))) の大きさ）を式から確かめる
    lam_max = fixed_rt.C * (2 + 2 * math.cos(math.pi / (fixed_rt.N + 1)))
    return abs(lam_max - 175.4) < 0.05 and [st_('euler', 80), st_('euler', 160), st_('rk4', 40), st_('rk4', 80), st_('be1', 20)] == [False, True, False, True, True] \
        and 1 / 80 > 2 / 175.4 > 1 / 160 and 1 / 40 > 2.7853 / 175.4 > 1 / 80 and abs(st.real_limit(rk.RK4) - 2.7853) < 1e-4


@check('L3-10-2')
def _():
    n = fixed_rt.N
    f, lu, sv = 3 * n, fixed_rt.LU_OPS, fixed_rt.SOLVE_OPS
    it = f + lu + sv
    ref = fr_ref()
    r = fixed_rt.run('beN', 80, ref)
    return [lu, sv, it, 5 * it + f, 4 * it + f, 3 * it + f, r['ops'], r['ops'] / 80, r['worst_step_ops'], r['worst_step_ops'] / (r['ops'] / 80), 1 / 20]


@fact('L3-10-2')
def _():
    ref = fr_ref()
    worst = {s: fixed_rt.run('beN', s, ref)['worst_step_ops'] for s in (20, 40, 80, 160, 320)}
    be1 = {s: fixed_rt.run('be1', s, ref) for s in (20, 40, 80, 160, 320)}
    return worst == {20: 840, 40: 684, 80: 684, 160: 528, 320: 528} and all(r['worst_step_ops'] == 156 and r['ops'] == 156 * s for s, r in be1.items()) \
        and fixed_rt.F_OPS == 60 and fixed_rt.run('rk4', 80, ref)['worst_step_ops'] == 240


@check('L3-10-3')
def _():
    ref = fr_ref()
    t = 15e-6                                                # 仮定: 1 演算 15 マイクロ秒
    dt = 1 / 160
    out = []
    for m, steps in (('euler', 160), ('be1', 160), ('rk4', 160), ('beN', 160)):
        r = fixed_rt.run(m, steps, ref)
        out += [r['ops'] / steps * t * 1e3, r['worst_step_ops'] * t * 1e3]
    return out + [dt * 1e3, dt / (528 * 1) * 1e6, 63264 / 160]


@fact('L3-10-3')
def _():
    ref = fr_ref()
    t, dt = 15e-6, 1 / 160
    r = {m: fixed_rt.run(m, 160, ref) for m in ('euler', 'be1', 'rk4', 'beN')}
    avg_ok = all(x['ops'] / 160 * t < dt for x in r.values())
    worst_ok = {m: x['worst_step_ops'] * t <= dt for m, x in r.items()}
    best = min((m for m in r if worst_ok[m]), key=lambda m: r[m]['max_error'])
    return avg_ok and worst_ok == {'euler': True, 'be1': True, 'rk4': True, 'beN': False} and best == 'rk4' and [r[m]['ops'] for m in ('euler', 'be1', 'rk4', 'beN')] == [9600, 24960, 38400, 63264] \
        and all(x['stable'] for x in r.values()) \
        and all(matches(s, r[m]['max_error']) for m, s in (('euler', '0.000124'), ('be1', '0.000119'), ('rk4', '7.98e-08'), ('beN', '0.000131'))) \
        and [r[m]['worst_step_ops'] for m in ('euler', 'be1', 'rk4', 'beN')] == [60, 156, 240, 528]


# --- L3-11 --------------------------------------------------------------------------------------------------------------

@check('L3-11-1')
def _():
    n = 500
    t = {r['method']: r for r in parallel_cost.table(n)}
    ex, im = t['explicit'], t['implicit']
    return [ex['work'], ex['span'], im['work'], im['span'], ex['speedups'][3], ex['speedups'][4], im['speedups'][3], im['speedups'][4], ex['limit'], im['limit'], 2 * (n - 1), 3 * n - 2]


@fact('L3-11-1')
def _():
    n = 500
    w, s = 3 * n + 2 * (n - 1) + (3 * n - 2), 3 + 2 * (n - 1) + (3 * n - 2)
    t = {r['method']: r for r in parallel_cost.table(n)}
    return (t['implicit']['work'], t['implicit']['span']) == (w, s) and abs(parallel_cost.speedup(w, s, 8) - t['implicit']['speedups'][3]) < 1e-12 and parallel_cost.WORKERS == (1, 2, 4, 8, 64) \
        and page_has('l3-11', '`S + (W-S)/P`', '`ceil(M/P)`')


@check('L3-11-2')
def _():
    sp = lambda m, p: m / math.ceil(m / p)
    return [sp(100, 8), math.ceil(100 / 8), sp(100, 10), sp(100, 64), sp(1000, 64), sp(33, 16), sp(33, 32), sp(33, 32) / sp(33, 16)]


@fact('L3-11-2')
def _():
    """台数倍になる（M / ceil(M/P) = P）のは、P が M を割り切るときだけ（M ≤ 200、P ≤ 64 で全数）。"""
    eq = lambda m, p: m == p * math.ceil(m / p)
    return all(eq(m, p) == (m % p == 0) for m in range(1, 201) for p in range(1, 65))


@check('L3-11-3')
def _():
    n = 2000
    t = {r['method']: r for r in parallel_cost.table(n)}
    im = t['implicit']
    return [im['work'], im['span'], im['limit'], im['speedups'][4], math.ceil(1000 / 64), 1000 / math.ceil(1000 / 64)]


# --- L3-12 --------------------------------------------------------------------------------------------------------------

@check('L3-12-1')
def _():
    return [from_page('l3-12', '`absTol = relTol = 1e-6`', 1e-6)]


@fact('L3-12-1')
def _():
    return page_has('l3-12', 'CVODE（`absTol = relTol = 1e-6`）に自動で切り替わります', 'Runge-Kutta 4(5)', 'Crank-Nicolson 2(3)', '決定論的な実時間の用途には向かない') \
        and page_has('l3-12', 'プラットフォームは活発に開発されており')


@check('L3-12-2')
def _():
    y = 2 * math.pi * 300 * 1e-3
    return [y, st.amplification(rk.HEUN, 1j * y), st.imaginary_limit(rk.HEUN), st.amplification(rk.RK4, 1j * y), st.imaginary_limit(rk.RK4) / 1e-3, st.imaginary_limit(rk.RK4) / 1e-3 / (2 * math.pi), st.imaginary_limit(rk.RK4)]


@fact('L3-12-2')
def _():
    return st.imaginary_limit(rk.HEUN) == 0 and page_has('l3-12', '2 次の Runge–Kutta・刻み 1 ms で、約 300 Hz', '[816]')


# --- 検査 ---------------------------------------------------------------------------------------------------------------

def load():
    return parse(EXDIR / 'l3.md')


class SolverExercisesL3(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.answers = load()

    def test_shape_and_counts(self):
        self.assertTrue(self.text.startswith('# 確かめる問い L3'))
        self.assertEqual(set(self.problems), set(self.answers), '問いと答えの ID が合わない')
        per_kind = {k: 0 for k in KINDS}
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, f'{pid}: 種類 {kinds}')
            for k in ks:
                per_kind[k] += 1
            self.assertGreater(len(body.strip()), 40, pid)
        for page in PAGES:
            n = sum(1 for p in self.problems if p.startswith(page + '-'))
            self.assertTrue(2 <= n <= 3, f'{page}: 問いが {n} 個')
            self.assertTrue(any('段' in self.problems[p][0].split('・') for p in self.problems if p.startswith(page + '-')), f'{page}: 「段」の問いが無い')
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]), '問いが ID の順でない')
        self.assertTrue(26 <= len(self.problems) <= 34, len(self.problems))
        self.assertTrue(all(per_kind[k] >= 5 for k in KINDS), per_kind)   # S176 は 4 に下げていた（解釈が 4 問）。S179 で 5 に戻した
        self.assertEqual(len(re.findall(r'^### 問 L3-', self.text, re.M)), len(self.problems), '見出しの数と解析した問いの数が違う')
        self.assertNotIn('バージョン', self.text)                          # 表記: このリポジトリのページ・用語集は「版」（S184。最適化の L3 の試験と同じ）

    def test_answer_numbers_are_recomputed(self):
        verified, bad = 0, []
        for pid, (kinds, body) in self.problems.items():
            given = {t.lstrip('-') for t in tokens(body)}
            ans = self.answers[pid]
            got = [t for t in tokens(ans) if significant(t) and t.lstrip('-') not in given]
            values = CHECKS[pid]() if pid in CHECKS else []
            for t in got:
                if not any(matches(t, v) for v in values):
                    bad.append(f'{pid}: 解答の数字 {t} に対応する計算が無い（CHECKS に足すか、問題文に書いて与える）')
            for v in values:
                if not any(matches(t, v) for t in tokens(ans)):
                    bad.append(f'{pid}: 計算した値 {v!r} が解答に書かれていない')
            verified += len(set(got))
            if pid in FACTS and not FACTS[pid]():
                bad.append(f'{pid}: FACT が成り立たない')
        self.assertEqual('\n'.join(bad), '')
        self.assertGreater(verified, 100)

    def test_audit_wording(self):
        """S179 の監査で直した問いと解答の言い回しが残っていること（直す前は、どれも失敗する）。"""
        must = {
            'L3-4-3': ['どのモデルでも最も正確', '切替の多いモデルの記録は RoomControl の 1 つだけ', '約 3800 倍'],
            'L3-5-1': ['通信刻みを小さくすると減るか', 'むしろ増える'],
            'L3-5-2': ['CS の CVODE の FMU を使い続け'],
            'L3-6-2': ['ほとんど上がらない'],
            'L3-7-3': ['`canInterpolateInputs` が true', '保持の Jacobi 型の 64'],
            'L3-9-1': ['一部の記録でだけ当たる', '1 s で 127 回と、刻みを縮めると数は合う'],
            'L3-9-3': ['経路 4 ではない'],
        }
        text = self.text
        for pid, phrases in must.items():
            chunk = '\n'.join([self.problems[pid][1], self.answers[pid]])
            for p in phrases:
                self.assertIn(p, chunk, f'{pid}: 「{p}」が無い')
        for bad in ('切替の多い問題では必ず最も正確', '刺激の強い', '3830 倍', '通信刻みによらず、どの水準か'):
            self.assertNotIn(bad, text)

    def test_every_check_has_a_problem(self):
        self.assertTrue(set(CHECKS) <= set(self.problems) and set(FACTS) <= set(self.problems), sorted((set(CHECKS) | set(FACTS)) - set(self.problems)))

    def test_run_problems_name_the_call_and_optional_ones_say_so(self):
        self.assertIn('数値の出どころ', self.text)
        for pid, (kinds, body) in self.problems.items():
            if '実行' in kinds.split('・'):
                self.assertRegex(body, r'[a-z_]+\.[a-z_]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')
            if re.search(r'omc 1\.27\.2|Rumoca v0\.10\.4|FMPy 0\.3\.26', body) and '（任意）' in body:
                self.assertNotIn('実行', kinds.split('・'), f'{pid}: ツールが要る問いを必須の実行にしない')

    def test_listed_page_links_exist(self):
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXDIR / target).resolve().is_file(), target)

    def test_entry_lists_the_file_with_the_count(self):
        index = (BOOK / 'index.md').read_text(encoding='utf-8')
        row = re.search(r'\[(?:[^\]]*)\]\(exercises/l3\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口に l3.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid in sorted(CHECKS, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]):
            try:
                print(pid, [float(f'{v:.5g}') for v in CHECKS[pid]()])
            except Exception as e:  # noqa: BLE001
                print(pid, 'ERROR', repr(e))
        for pid in sorted(FACTS, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]):
            try:
                print(pid, 'FACT', FACTS[pid]())
            except Exception as e:  # noqa: BLE001
                print(pid, 'FACT ERROR', repr(e))
    else:
        unittest.main()
