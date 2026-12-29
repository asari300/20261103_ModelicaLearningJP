"""Modelica 言語と道具の掘り下げ資料 events の 2 ページ（L1-3・L2-7）の、書き手とは独立の監査の試験（S265）。

標準ライブラリだけ、通信しない、omc を呼ばない。記録 data/language-events-audit-2026-12/ は、監査役が手元の omc 1.28.0-dev.beta.2 で動かした結果
（omc_recheck.json・omc_probes.json・omc_noband.json・probes/*.mo）と、language_events.py を使わずに書いた計算（indep_numbers.py）、
CI の omc 1.27.2（run 52464546783）のログの写し（data/language-ci-1272/diag_run52464546783.csv）。

書き手の試験（test_language_events.py）が見ていなかった点:

- 切替の時刻・周期・デューティ・入切の数 n・事象の数 2n+1 を、この試験の中の閉じた式（log）で。厳密解との差を全部の行で
- 「15 = 2 × 7 + 1」の中身（LOG_EVENTS: 最初の 1 回と、7 回の入切の時刻ごとに同じ時刻の事象が 2 回）
- `when` の開始時の扱い: 仕様は start 属性、omc は実際の初期値。start 属性と初期値が違うと食い違う（ThermoStartMismatch）。edge で受ける形は ThermoNoInit と同じ
- reinit: 2 つの when に同じ変数の reinit を書いても omc は誤りにしない。仕様は 1 つの when 方程式
- 帯の無い切替 NoBand が止まらないこと（Chattering と、LOG_EVENTS の事象 196 万回）
- noEvent・smooth の範囲: 許容誤差・固定刻みでの最大誤差の表（ページの表と記録の一致）。RK4 で連続な折れ点に noEvent を付けると誤差が増える
- StepTimeIf の事象の種類が版で違う（1.28.0-dev は時間事象、1.27.2 は状態事象）
- 1.27.2 の csv: 必須の列（heater・nOn・nSwitch・nReset ほか）の有無、壊した 3 本の診断の語、BrokenLoop に統計の行が無いこと
- run 52464546783 が台帳（ci_runs.csv・ci_jobs.csv）にあり、結論が failure、落ちたのが openmodelica だけであること
"""
import csv
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'data/language-events-audit-2026-12'))
import test_deep_dive_shape as shape  # noqa: E402

AUDIT = ROOT / 'data/language-events-audit-2026-12'
CI = ROOT / 'data/language-ci-1272/diag_run52464546783.csv'
RUN = '52464546783'
PAGES = ROOT / 'book/deep-dive/language'
T13 = (PAGES / 'l1-3-discrete-events.md').read_text(encoding='utf-8')
T27 = (PAGES / 'l2-7-smooth-noevent.md').read_text(encoding='utf-8')
EX = (PAGES / 'exercises/events.md').read_text(encoding='utf-8')

TAU = 200000.0 / 50.0          # C / G
TEQ = 10.0                     # 500 W / 50 W/K
T_END = 20000.0


def read_csv(path):
    with Path(path).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def jload(name):
    return json.loads((AUDIT / name).read_text(encoding='utf-8'))


RECHECK = jload('omc_recheck.json')['runs']
PROBES = jload('omc_probes.json')
NOBAND = jload('omc_noband.json')


def thermostat(lo, hi):
    """Closed form: heater on -> 10 degC, off -> 0 degC.  Returns the switching times up to T_END, starting at T = 0 with the heater on."""
    times, t, T, on = [], 0.0, 0.0, True
    while True:
        if on:
            dt = TAU * math.log((TEQ - T) / (TEQ - hi))
            T = hi
        else:
            dt = TAU * math.log(T / lo)
            T = lo
        t += dt
        if t > T_END:
            return times
        times.append(t)
        on = not on


def exact(t, lo, hi, times):
    """Exact (T, onTime) at time t for the switching times above."""
    T, on_time, t0, on = 0.0, 0.0, 0.0, True
    for ts in times + [float('inf')]:
        if t <= ts:
            dt = t - t0
            if on:
                return TEQ + (T - TEQ) * math.exp(-dt / TAU), on_time + dt
            return T * math.exp(-dt / TAU), on_time
        dt = ts - t0
        if on:
            T, on_time = hi, on_time + dt
        else:
            T = lo
        t0, on = ts, not on
    raise AssertionError


def stats(run):
    return RECHECK[run]['stats']


def ci_blocks():
    blocks = {}
    for r in read_csv(CI):
        blocks.setdefault(r['model'], []).append(r['text'])
    return blocks


BLOCKS = ci_blocks()


def ci_columns(model):
    for t in BLOCKS[model]:
        if t.startswith('columns: '):
            return t[len('columns: '):].split(', ')
    return None


def ci_stats(model):
    for t in BLOCKS[model]:
        m = re.fullmatch(r'stats: (\d+) state events, (\d+) time events, (\d+) steps, (\d+) error test failures', t)
        if m:
            return tuple(int(x) for x in m.groups())
    return None


class IndependentNumbers(unittest.TestCase):
    def test_the_switching_times_are_the_closed_form_ones(self):
        times = thermostat(3.0, 6.0)
        self.assertEqual(len(times), 7)
        self.assertAlmostEqual(times[0], TAU * math.log(2.5), places=6)           # 4000 ln 2.5 = 3665.16
        for got, want in zip(times, (3665.16, 6437.75, 8676.21, 11448.80, 13687.27, 16459.86, 18698.32)):
            self.assertAlmostEqual(got, want, places=2)
        rec = RECHECK['ThermoWhen']['series']
        change = [rec['time'][i] for i in range(1, len(rec['time'])) if rec['heater'][i] != rec['heater'][i - 1]]
        change = sorted(set(round(t, 4) for t in change))
        self.assertEqual(len(change), 7)
        for got, want in zip(change, times):
            self.assertAlmostEqual(got, want, delta=2e-4)

    def test_period_and_duty_follow_from_the_two_stretches(self):
        fall, rise = TAU * math.log(2), TAU * math.log(7 / 4)
        self.assertAlmostEqual(fall + rise, 5011.05, places=2)
        self.assertAlmostEqual(rise / (fall + rise), 0.4467, places=4)
        for w, want in ((1.0, 0.4497), (0.2, 0.4500), (0.1, 0.4500)):
            lo, hi = 4.5 - w / 2, 4.5 + w / 2
            on, off = TAU * math.log((TEQ - lo) / (TEQ - hi)), TAU * math.log(hi / lo)
            self.assertAlmostEqual(on / (on + off), want, places=4)
        lo, hi = 4.5 - 5e-5, 4.5 + 5e-5
        on, off = TAU * math.log((TEQ - lo) / (TEQ - hi)), TAU * math.log(hi / lo)
        self.assertAlmostEqual(on / (on + off), 0.45, places=8)                    # the limit is 4.5 / 10

    def test_the_rows_of_every_band_match_the_exact_solution_on_all_rows(self):
        for label, lo, hi in (('ThermoWhen', 3.0, 6.0), ('ThermoWhen(Tlow=4,Thigh=5)', 4.0, 5.0),
                              ('ThermoWhen(Tlow=4.4,Thigh=4.6)', 4.4, 4.6), ('ThermoWhen(Tlow=4.45,Thigh=4.55)', 4.45, 4.55)):
            times = thermostat(lo, hi)
            s = RECHECK[label]['series']
            et, eo = 0.0, 0.0
            for t, T, on in zip(s['time'], s['T'], s['onTime']):
                xT, xo = exact(t, lo, hi, times)
                et, eo = max(et, abs(T - xT)), max(eo, abs(on - xo))
            self.assertLess(et, 1e-6, label)
            self.assertLess(eo, 1e-3, label)
            n = len(times)
            st = stats(label)['state_events']
            self.assertEqual(st, 2 * n + 1, label)                                  # 2n + 1 events, see the LOG_EVENTS test below

    def test_the_ratios_of_the_page_sentence_and_the_n_times_width_product(self):
        a, b = stats('ThermoWhen'), stats('ThermoWhen(Tlow=4.45,Thigh=4.55)')
        n_a, n_b = len(thermostat(3.0, 6.0)), len(thermostat(4.45, 4.55))
        self.assertEqual((n_a, n_b), (7, 218))
        self.assertAlmostEqual(n_b / n_a, 31.14, places=2)
        self.assertAlmostEqual(b['steps'] / a['steps'], 12.93, places=2)
        for lo, hi in ((3, 6), (4, 5), (4.4, 4.6), (4.45, 4.55)):
            self.assertTrue(21 <= len(thermostat(lo, hi)) * (hi - lo) <= 22.01)

    def test_the_energy_meter_and_the_counters(self):
        times = thermostat(3.0, 6.0)
        on_total = times[0] + (times[2] - times[1]) + (times[4] - times[3]) + (times[6] - times[5])
        self.assertAlmostEqual(on_total, 10380.55, places=2)
        self.assertAlmostEqual(500.0 * on_total - 2 * 2e6, 1190276.19, delta=0.05)
        reinit = RECHECK['ThermoReinit']['series']
        self.assertEqual(reinit['nReset'][-1], 2)
        self.assertLessEqual(max(reinit['E']), 2e6 + 1e-3)
        self.assertEqual((RECHECK['ThermoCount']['series']['nOn'][-1], RECHECK['ThermoCount']['series']['nSwitch'][-1]), (3, 7))

    def test_when_if_pre_and_start_on_are_the_same_rows(self):
        base = RECHECK['ThermoWhen']['series']
        for other in ('ThermoIfPre', 'ThermoStartOn'):
            s = RECHECK[other]['series']
            self.assertEqual(s['time'], base['time'], other)
            self.assertEqual(max(abs(x - y) for x, y in zip(s['T'], base['T'])), 0.0, other)
            self.assertEqual(max(abs(x - y) for x, y in zip(s['onTime'], base['onTime'])), 0.0, other)

    def test_the_smooth_step_differences_are_quartered_when_the_width_is_halved(self):
        sharp = RECHECK['StepTimeIf']['series']['T'][-1]
        diffs = []
        for lab in ('StepTimeSmooth(h=25)', 'StepTimeSmooth(h=50)', 'StepTimeSmooth', 'StepTimeSmooth(h=200)', 'StepTimeSmooth(h=400)'):
            diffs.append(RECHECK[lab]['series']['T'][-1] - sharp)
        for lo, hi in zip(diffs, diffs[1:]):
            self.assertAlmostEqual(hi / lo, 4.0, delta=0.01)
        self.assertAlmostEqual(diffs[0], 8.7e-6, delta=2e-7)
        self.assertAlmostEqual(diffs[-1], 2.23e-3, delta=2e-5)

    def test_the_two_ramp_equilibria(self):
        # P = 500 * clip((Ts + w - T) / (2 w), 0, 1), loss 50 T: equilibrium of 500 * (4.5 - T) / 1 = 50 T  ->  T = 4.5 * 500 / 550
        self.assertAlmostEqual(500 * 4.5 / 550, 4.0909, places=4)
        self.assertAlmostEqual(RECHECK['RampIf']['series']['T'][-1], 500 * 4.5 / 550, places=6)
        # smoothstep: solve 500 * (1 - s(x)) = 50 T with x = (T - 3.5) / 1, s = 3x^2 - 2x^3 by bisection
        lo, hi = 3.5, 4.5
        for _ in range(80):
            mid = (lo + hi) / 2
            x = (mid - 3.5) / 1.0
            f = 500 * (1 - (3 * x * x - 2 * x ** 3)) - 50 * mid
            lo, hi = (mid, hi) if f > 0 else (lo, mid)
        self.assertAlmostEqual(lo, 4.0628, places=4)
        self.assertAlmostEqual(RECHECK['RampSmoothStep']['series']['T'][-1], lo, places=6)


class WhatTheSentencesSay(unittest.TestCase):
    def test_15_events_are_one_first_event_and_two_at_each_of_the_seven_switching_times(self):
        text = PROBES['events:ThermoWhen']['sim_messages']
        times = [float(x) for x in re.findall(r'state event at time=([0-9.]+)', text)]
        self.assertEqual(len(times), 15)
        self.assertAlmostEqual(times[0], 1426.70, places=2)
        self.assertEqual((text.count('[1] T > Thigh'), text.count('[2] T < Tlow')), (8, 7))     # T > Thigh at 4 switching times twice, T < Tlow once first and at 3 switching times twice
        pairs = times[1:]
        self.assertEqual(pairs[0::2], pairs[1::2])                                   # the same instant twice
        for got, want in zip(pairs[0::2], thermostat(3.0, 6.0)):
            self.assertAlmostEqual(got, want, delta=1e-3)
        self.assertAlmostEqual(times[0], TAU * math.log(10 / 7), places=2)                  # 4000 ln(10/7) = 1426.70: T reaches 3

    def test_the_start_condition_is_the_actual_initial_value_not_the_start_attribute(self):
        mismatch = PROBES['start:ThermoStartMismatch()']
        self.assertEqual(mismatch['stats']['state_events'], 0)
        self.assertEqual(mismatch['max_row']['T'], 0.0)                              # T(start=10) with the initial equation T = 0: never heated
        on = PROBES['start:ThermoStartMismatchOn()']
        self.assertEqual(on['stats']['state_events'], 15)
        self.assertAlmostEqual(on['max_row']['T'], 10.0, places=6)
        self.assertEqual(PROBES['start:ThermoNoInit']['stats']['state_events'], 0)
        edge_low, edge_high = PROBES['start:IfEdge(lowStart=true)'], PROBES['start:IfEdge(lowStart=false)']
        self.assertEqual((edge_low['stats']['state_events'], edge_high['stats']['state_events']), (0, 15))
        self.assertEqual(edge_low['max_row']['T'], 0.0)                              # the edge form is ThermoNoInit when the condition is true at the start
        self.assertIn('Warning: The initial conditions are not fully specified', edge_low['diag'])

    def test_the_if_pre_form_of_the_page_is_not_the_edge_form_of_the_specification(self):
        self.assertIn('`edge` で受けず', T13)
        self.assertIn('`edge` で受けると下の `ThermoNoInit` と同じ動き', T13)
        self.assertEqual(PROBES['start:ThermoIfPre']['stats']['state_events'], 15)
        self.assertIn('`start` 属性で評価した値', T13)

    def test_reinit_in_two_whens_is_accepted_by_omc_and_the_specification_allows_only_one_when_equation(self):
        two, els = PROBES['reinit:ReinitTwoWhens'], PROBES['reinit:ReinitElsewhen']
        self.assertTrue(two['ok'] and els['ok'])
        self.assertEqual(two['diag'], '')
        self.assertEqual(two['stats']['state_events'], els['stats']['state_events'])
        self.assertIn('1 つの `when` 方程式', T13)
        self.assertIn('2 つの `when` に書いても omc は誤りにしませんでした', T13)

    def test_the_no_band_thermostat_does_not_finish(self):
        # no LOG_EVENTS: still running at the 30 s limit with the chattering message at 4000 ln(10/6) = 2043.30 s
        for key in ('stop2000_noEventEmit', 'stop3000_noEventEmit'):
            r = NOBAND[key]
            self.assertTrue(r['killed_at_limit'], key)
            self.assertEqual(r['result_file_bytes'], 0, key)
            self.assertIn('Chattering detected around time 2043.30249579', r['log_head_chars'], key)
            self.assertIn('The zero-crossing was: T < Ts', r['log_head_chars'], key)
        self.assertAlmostEqual(TAU * math.log(10 / 6), 2043.3025, places=4)
        ev = NOBAND['stop3000_events_noEventEmit']
        self.assertGreater(ev['events_in_log'], 1900000)
        self.assertAlmostEqual(float(ev['last_event_time']) - float(ev['first_event_time']), 0.0003, places=4)
        for s in ('NoBand', '2043.30 s', 'Chattering detected', '30 s 待っても終わらず止めました'):
            self.assertIn(s, T13)
        self.assertNotIn('記録は取っていません', T13)

    def test_the_noevent_range_table_of_l2_7_is_the_recorded_one(self):
        def err(model, method, tol, n):
            return PROBES[f'solver:{model}:{method}:tol={tol}:n={n}']['max_err_all_rows']
        rows = {
            '| `dassl` 許容 1e-10 |': ((3.2e-9, 4.2e-9), (1.0e-9, 2.3e-9)),
            '| `dassl` 許容 1e-3 |': ((9.1e-3, 3.4e-2), (3.4e-3, 3.0e-3)),
            '| `dassl` 許容 0.1 |': ((0.13, 1.05), (4.0e-2, 5.4e-2)),
        }
        for key, (step, ramp) in rows.items():
            self.assertIn(key, T27)
            tol = key.split('許容 ')[1].split(' ')[0]
            tol = {'1e-10': '1e-10', '1e-3': '0.001', '0.1': '0.1'}[tol]
            got = (err('StepTimeIf', 'dassl', tol, 120), err('StepTimeNoEvent', 'dassl', tol, 120), err('RampIf', 'dassl', tol, 200), err('RampNoEvent', 'dassl', tol, 200))
            for g, w in zip(got, step + ramp):
                self.assertAlmostEqual(g / w, 1.0, delta=0.06, msg=(key, g, w))
        rk = (err('StepTimeIf', 'rungekutta', '1e-10', 120), err('StepTimeNoEvent', 'rungekutta', '1e-10', 120), err('RampIf', 'rungekutta', '1e-10', 200), err('RampNoEvent', 'rungekutta', '1e-10', 200))
        for g, w in zip(rk, (3.5e-10, 1.1e-4, 3.1e-9, 1.1e-6)):
            self.assertAlmostEqual(g / w, 1.0, delta=0.06)
        self.assertGreater(rk[3] / rk[2], 300)                                      # noEvent on a continuous kink still costs accuracy with RK4
        self.assertGreater(rk[1] / rk[0], 1e5)
        # with the variable step and the tight tolerance noEvent does not break the result (the page sentence)
        self.assertLess(err('StepTimeNoEvent', 'dassl', '1e-10', 120), 1e-8)
        # the 6000 s jump sits on the output grid for 120 intervals, not for 83: euler is the same only on the grid
        self.assertEqual(round(err('StepTimeIf', 'euler', '1e-10', 120), 6), round(err('StepTimeNoEvent', 'euler', '1e-10', 120), 6))
        self.assertGreater(err('StepTimeNoEvent', 'euler', '1e-10', 83), 3 * err('StepTimeIf', 'euler', '1e-10', 83))
        self.assertIn('区間 120 の `euler` で 2 つの `StepTime` が同じなのは', T27)

    def test_smooth_zero_alone_gives_no_event_and_the_ramp_if_gives_one(self):
        self.assertEqual(PROBES['events:RampSmooth0']['stats']['state_events'], 0)
        self.assertEqual(PROBES['events:RampIf']['stats']['state_events'], 1)
        self.assertNotIn('noEvent', (ROOT / 'src/Modelica/language-experiments/events/RampSmooth0.mo').read_text(encoding='utf-8').split('equation')[1])

    def test_the_step_time_if_event_kind_differs_between_the_versions(self):
        new = PROBES['events:StepTimeIf']['stats']
        self.assertEqual((new['state_events'], new['time_events']), (0, 1))
        self.assertIn('time event at time=6000', PROBES['events:StepTimeIf']['sim_messages'])
        old = ci_stats('StepTimeIf')
        self.assertEqual(old[:2], (1, 0))
        self.assertEqual((old[2], new['steps'], old[3], new['error_test_failures']), (316, 316, 4, 4))
        self.assertIn('実装の質の問題とし', T27)
        self.assertNotIn('根を探す必要のない時間事象になります', T27)

    def test_broken_loop_stops_with_the_event_iteration_limit_and_the_last_row_breaks_the_equations(self):
        r = RECHECK['BrokenLoop']
        s = r['series']
        self.assertEqual(r['rows'], 9)
        self.assertAlmostEqual(s['time'][5], TAU * math.log(10 / 9), places=2)         # 421.44 s: T reaches 1 and the equations stop having a solution
        self.assertEqual((s['time'][-1], s['heater'][-1]), (600.0, 1.0))
        self.assertGreater(s['T'][-1], 1.0)                                         # the 600 s row has T above 1 with the heater still on: it does not satisfy the equations
        self.assertIn('too many, i.e. 20, event iterations', r['sim_messages'])
        self.assertIn('421.44 s', T13)

    def test_the_count_warning_is_in_both_versions_and_the_page_says_so(self):
        self.assertIn('The initial conditions are not fully specified', RECHECK['ThermoCount']['stages']['sim'])
        self.assertTrue(any('The initial conditions are not fully specified' in t for t in BLOCKS['ThermoCount']))
        fixed = PROBES['start:ThermoCountFixed']
        self.assertEqual(fixed['diag'], '')
        self.assertEqual(fixed['max_row'].get('nOn', 3.0), 3.0)
        self.assertIn('初期条件が足りない', T13)

    def test_stages_of_the_four_broken_examples(self):
        two, der, noe, loop = (RECHECK[m] for m in ('BrokenTwoWhens', 'BrokenDerInWhen', 'BrokenNoEventWhen', 'BrokenLoop'))
        self.assertEqual(two['stages']['check'], '')
        self.assertIn('Too many equations, over-determined system', two['stages']['sim'])
        self.assertIn('too many', two['check_text'].lower())
        for r, word in ((der, 'Invalid left-hand side of when-equation: C*der(T)'), (noe, 'is not a discrete-time expression')):
            self.assertIn(word, r['stages']['check'])
            self.assertIn(word, r['stages']['sim'])
            self.assertFalse(r['has_result'])
        self.assertTrue(loop['has_result'])
        self.assertEqual((loop['stages']['check'], loop['stages']['sim']), ('', ''))


class CiCopy(unittest.TestCase):
    MODELS = ('ThermoWhen', 'ThermoIfPre', 'ThermoStartOn', 'ThermoWhen(Tlow=4,Thigh=5)', 'ThermoCount', 'ThermoReinit', 'RampIf', 'RampMinMax',
              'RampNoEvent', 'RampSmooth0', 'RampSmoothStep', 'StepTimeIf', 'StepTimeNoEvent', 'StepTimeSmooth', 'BrokenTwoWhens', 'BrokenDerInWhen',
              'BrokenNoEventWhen', 'ThermoNoInit', 'BrokenLoop')

    def test_the_copy_has_the_19_labels_and_is_clean(self):
        self.assertEqual(sorted(BLOCKS), sorted(self.MODELS))
        text = CI.read_text(encoding='utf-8')
        for bad in ('/home/', '/runner', 'runner@', '@users.noreply', '/Users/', '/var/lib/jenkins', 'jenkins', 'clang ', 'Error -'):
            self.assertNotIn(bad, text, bad)
        self.assertTrue(all(len(r['text']) <= 324 for r in read_csv(CI)))
        for m, lines in BLOCKS.items():
            self.assertEqual(lines[0], 'omc OpenModelica 1.27.2', m)

    def test_the_statistics_of_1_27_2_are_those_of_the_page_table(self):
        want = {'ThermoWhen': (15, 0, 661, 9), 'ThermoIfPre': (15, 0, 661, 9), 'ThermoStartOn': (15, 0, 661, 9), 'ThermoCount': (15, 0, 661, 9),
                'ThermoWhen(Tlow=4,Thigh=5)': (45, 0, 1370, 14), 'ThermoReinit': (17, 0, 838, 0), 'ThermoNoInit': (0, 0, 18, 0),
                'RampIf': (1, 0, 497, 3), 'RampMinMax': (0, 0, 374, 16), 'RampNoEvent': (0, 0, 374, 16), 'RampSmooth0': (0, 0, 374, 16),
                'RampSmoothStep': (0, 0, 378, 11), 'StepTimeIf': (1, 0, 316, 4), 'StepTimeNoEvent': (0, 0, 324, 22), 'StepTimeSmooth': (0, 0, 344, 18)}
        for m, w in want.items():
            self.assertEqual(ci_stats(m), w, m)
        self.assertIsNone(ci_stats('BrokenLoop'))                                   # 1.27.2 prints no statistics line for the failed run
        # the same numbers as the local 1.28.0-dev for all but the three step-time models
        for m in ('ThermoWhen', 'ThermoIfPre', 'ThermoStartOn', 'ThermoCount', 'ThermoReinit', 'ThermoNoInit', 'RampIf', 'RampMinMax', 'RampNoEvent', 'RampSmooth0', 'RampSmoothStep'):
            s = RECHECK[m]['stats']
            self.assertEqual((s['state_events'], s['time_events'], s['steps'], s['error_test_failures']), want[m], m)
        for m in ('StepTimeNoEvent', 'StepTimeSmooth'):
            self.assertNotEqual(RECHECK[m]['stats']['steps'], want[m][2], m)
        for row in ('| `ThermoWhen`・`ThermoIfPre`・`ThermoStartOn`・`ThermoCount` | 15・0・661・9 | 同じ |', '| `StepTimeIf` | 0・1・316・4 | 1・0・316・4 |',
                    '| `StepTimeNoEvent` | 0・0・318・21 | 0・0・324・22 |', '| `StepTimeSmooth` | 0・0・342・18 | 0・0・344・18 |'):
            self.assertIn(row, T13 + T27)

    def test_every_required_column_of_the_strict_checks_is_in_the_1_27_2_csv(self):
        # a required column that the 1.27.2 csv lacks turns the openmodelica job of main red (S258, S259, S261)
        want = {'ThermoWhen': ('time', 'T', 'onTime', 'heater'), 'ThermoIfPre': ('time', 'T', 'onTime', 'heater'), 'ThermoStartOn': ('time', 'T', 'onTime', 'heater'),
                'ThermoWhen(Tlow=4,Thigh=5)': ('time', 'T', 'onTime', 'heater'), 'ThermoCount': ('time', 'T', 'onTime', 'nOn', 'nSwitch', 'heater'),
                'ThermoReinit': ('time', 'E', 'T', 'onTime', 'nReset', 'heater'), 'ThermoNoInit': ('time', 'T', 'heater'), 'BrokenLoop': ('time', 'T', 'Tsensor', 'heater'),
                'RampIf': ('time', 'T', 'P'), 'RampMinMax': ('time', 'T', 'P'), 'RampNoEvent': ('time', 'T', 'P'), 'RampSmooth0': ('time', 'T', 'P'),
                'RampSmoothStep': ('time', 'T', 'P', 'x'), 'StepTimeIf': ('time', 'T', 'P'), 'StepTimeNoEvent': ('time', 'T', 'P'), 'StepTimeSmooth': ('time', 'T', 'P', 'x')}
        for m, cols in want.items():
            for c in cols:
                self.assertIn(c, ci_columns(m), (m, c))
        for m in ('BrokenTwoWhens', 'BrokenDerInWhen', 'BrokenNoEventWhen'):
            self.assertIsNone(ci_columns(m), m)

    def test_the_strict_events_section_has_no_optional_discrete_column_any_more(self):
        src = (ROOT / 'src/marimo/_dd_language.py').read_text(encoding='utf-8')
        sec = src[src.index('def events_live_thermo'):src.index('def events_band_rows')]
        self.assertNotIn('optional=True', sec)
        for c in ('heater', 'nOn', 'nSwitch', 'nReset'):
            self.assertIn(f"'{c}'", sec)

    def test_the_broken_diagnostics_have_the_words_of_the_page_and_the_two_differences(self):
        two, der, noe = ('\n'.join(BLOCKS[m]) for m in ('BrokenTwoWhens', 'BrokenDerInWhen', 'BrokenNoEventWhen'))
        self.assertIn('Too many equations, over-determined system. The model has 3 equation(s) and 2 variable(s).', two)
        self.assertIn('Check of BrokenTwoWhens completed successfully.', two)
        self.assertNotIn('1 equation(s) too many', two)                              # the 1.28.0-dev check adds this line
        self.assertIn('1 equation(s) too many', RECHECK['BrokenTwoWhens']['check_text'])
        self.assertIn('Invalid left-hand side of when-equation: C * der(T).', der)
        self.assertIn('is not a discrete-time expression', noe)
        self.assertIn('C * der(T)', T13)

    def test_broken_loop_has_a_check_that_passes_and_the_columns_but_no_statistics(self):
        text = '\n'.join(BLOCKS['BrokenLoop'])
        self.assertIn('Class BrokenLoop has 3 equation(s) and 3 variable(s).', text)
        self.assertEqual(ci_columns('BrokenLoop'), ['time', 'T', 'der(T)', 'Tsensor', 'heater'])
        self.assertNotIn('Error', text)

    def test_the_run_is_in_the_ci_tables_as_a_failure_of_openmodelica_only(self):
        runs = {r['run']: r for r in read_csv(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        r = runs[RUN]
        self.assertEqual((r['sha'], r['conclusion'], r['jobs'], r['branch'], r['jobs_not_success']), ('5520a69', 'failure', '15', 'main', 'openmodelica:failure;precice:skipped'))
        jobs = [j for j in read_csv(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if j['run'] == RUN]
        self.assertEqual(len(jobs), 15)
        self.assertEqual({j['job'] for j in jobs if j['conclusion'] == 'failure'}, {'openmodelica'})
        self.assertEqual({j['job'] for j in jobs if j['conclusion'] == 'skipped'}, {'precice'})
        prov = (ROOT / 'data/language-ci-1272/provenance.md').read_text(encoding='utf-8')
        self.assertIn(f'run {RUN}', prov)
        self.assertIn('**failure**', prov)
        self.assertIn('BrokenFinalRedeclare.Use', prov)
        for page in (T13, T27):
            self.assertEqual(set(re.findall(r'(?<![0-9.])(5[0-2]\d{9})(?![0-9])', page)), {RUN, '52487171643', '52490696887'} if page is T13 else {RUN})        # S272: L1-3 は 1.27.2 の最後の行の run も引く
            self.assertIn('別のノートの 1 件で失敗', page)                              # the page does not say that the whole job passed
            self.assertNotIn('1.27.2 では未実行', page)


class PagesAndSpec(unittest.TestCase):
    def test_lengths(self):
        for t in (T13, T27):
            self.assertTrue(2500 <= shape.prose_chars(t) <= 4000, shape.prose_chars(t))

    def test_the_spec_sections_that_the_sentences_rely_on_were_read(self):
        rows = read_csv(AUDIT / 'spec_checks.csv')
        self.assertEqual({r['source'] for r in rows}, {'1155', '1156', '310'})
        for r in rows:
            self.assertTrue(r['section_read'] and r['what_the_section_says'] and r['verdict'], r)
        for s in ('[1155]', '[1156]', '[310]'):
            self.assertIn(s, T13 + T27)
        sections = ' '.join(r['section_read'] for r in rows)
        for s in ('8.3.5', '8.3.6', '8.5', '3.7.5', '-mei'):
            self.assertIn(s, sections)

    def test_the_sqrt_example_is_cited_from_3_3_not_3_7_3(self):
        self.assertIn('3.3 の sqrt の例', T27)
        self.assertNotIn('3.7.3 の sqrt の例', T27)

    def test_the_glossary_and_the_notebook_say_the_same_as_the_pages(self):
        gl = (ROOT / 'book/glossary.md').read_text(encoding='utf-8')
        self.assertIn('`elsewhen` の枝は数えない', gl)
        self.assertIn('同じ時刻に 2 回出る', gl)
        nb = (ROOT / 'src/marimo/dd_language_events.py').read_text(encoding='utf-8')
        self.assertIn(f'run {RUN}', nb)
        self.assertNotIn('それまでは未実行', nb)

    def test_the_writers_tests_that_pinned_the_old_wording_were_updated(self):
        w = (ROOT / 'tests/test_language_events.py').read_text(encoding='utf-8')
        self.assertNotIn("assertIn('1.27.2 では未実行', text)", w)
        self.assertIn('4000, S.prose_chars(text)', w)


if __name__ == '__main__':
    unittest.main()
