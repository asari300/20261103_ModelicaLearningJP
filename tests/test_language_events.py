"""Modelica 言語と道具の掘り下げ資料 events（L1-3 離散事象の書き方、L2-7 不連続の滑らかな置き換え、S260）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- 厳密な量（入切の時刻・周期・デューティ・積算時間・帯の平衡・滑らかな段の室温）が、数値積分と食い違わないこと。.mo の定数が Python の定数と同じこと
- 記録（data/language-events/、手元の omc 1.28.0-dev.beta.2）が、厳密な量と合うこと。事象の数・刻み・棄却の数は版・ソルバーで変わるので、厳密な量としては照合せず、
  記録とページが同じであることだけを見る（ページの数字は記録から写す）
- ページの数字・診断の鍵の語・主張を 1 つずつ。「確かめる問い」の形と解答の数字の再計算
- ノートの STRICT の照合（_dd_language.events_live_*）を、omc なしで（代役の結果で）動かす。必須で読む列は状態（T・onTime・E）だけ。入切の変数・カウンターは、列が無くても落ちない
omc を動かすのは src/Modelica/language-experiments/events/refresh_language_events.py と、ノート src/marimo/dd_language_events.py だけ。
"""
import csv
import json
import math
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
import language_events as E  # noqa: E402
import _dd_language as dd  # noqa: E402

DATA = ROOT / 'data/language-events'
MO = ROOT / 'src/Modelica/language-experiments/events'
PAGES = ROOT / 'book/deep-dive/language'
P3 = PAGES / 'l1-3-discrete-events.md'
P7 = PAGES / 'l2-7-smooth-noevent.md'
EXERCISES = PAGES / 'exercises/events.md'
NOTEBOOK = ROOT / 'src/marimo/dd_language_events.py'


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def page(p):
    return p.read_text(encoding='utf-8')


SWITCH = rows('switching.csv')
SMOOTH = {(r['model'], r['mods']): r for r in rows('smooth.csv')}
COUNTERS = {r['name']: r for r in rows('counters.csv')}
COUNTS = {(r['model'], r['mods']): r for r in rows('counts.csv')}
DIAG = json.loads((DATA / 'diag.json').read_text(encoding='utf-8'))
MODELS = ['BrokenDerInWhen', 'BrokenLoop', 'BrokenNoEventWhen', 'BrokenTwoWhens', 'RampIf', 'RampMinMax', 'RampNoEvent', 'RampSmooth0', 'RampSmoothStep', 'StepTimeIf',
          'StepTimeNoEvent', 'StepTimeSmooth', 'ThermoCount', 'ThermoIfPre', 'ThermoNoInit', 'ThermoReinit', 'ThermoStartOn', 'ThermoWhen']


def rk4(f, y, t0, t1, n):
    h = (t1 - t0) / n
    t = t0
    for _ in range(n):
        k1 = f(t, y)
        k2 = f(t + h / 2, y + h / 2 * k1)
        k3 = f(t + h / 2, y + h / 2 * k2)
        k4 = f(t + h, y + h * k3)
        y += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t += h
    return y


class ModelsAndExperiments(unittest.TestCase):
    def test_every_model_uses_msl_410_only_and_has_an_experiment(self):
        files = sorted(MO.glob('*.mo'))
        self.assertEqual([p.stem for p in files], MODELS)
        for p in files:
            text = p.read_text(encoding='utf-8')
            self.assertIn('uses(Modelica(version = "4.1.0"))', text, p.name)
            stop = '12000' if p.stem.startswith('StepTime') else '20000'
            self.assertIn(f'experiment(StartTime = 0, StopTime = {stop}, Tolerance = 1e-10, Interval = 100)', text, p.name)
            self.assertNotIn('Modelica.', text.replace('uses(Modelica(', ''), p.name)         # MSL の部品を使わない（07 章の見張りの外）

    def test_the_constants_of_the_python_module_are_those_of_the_models(self):
        for model in ('ThermoWhen', 'RampIf', 'StepTimeIf'):
            text = (MO / f'{model}.mo').read_text(encoding='utf-8')
            for name, value in (('C', E.C), ('G', E.G), ('Tout', E.T_OUT), ('Q', E.Q)):
                m = re.search(rf'parameter Real {name} = ([\d.e+-]+)', text)
                self.assertEqual(float(m.group(1)), value, (model, name))
        text = (MO / 'ThermoWhen.mo').read_text(encoding='utf-8')
        self.assertEqual((float(re.search(r'Tlow = ([\d.]+)', text).group(1)), float(re.search(r'Thigh = ([\d.]+)', text).group(1))), (E.TLOW, E.THIGH))
        text = (MO / 'RampIf.mo').read_text(encoding='utf-8')
        self.assertEqual((float(re.search(r'Ts = ([\d.]+)', text).group(1)), float(re.search(r'Real w = ([\d.]+)', text).group(1))), (E.TS, E.W))
        text = (MO / 'StepTimeSmooth.mo').read_text(encoding='utf-8')
        self.assertEqual((float(re.search(r't1 = ([\d.]+)', text).group(1)), float(re.search(r'Real h = ([\d.]+)', text).group(1))), (E.T1, E.H))
        self.assertEqual(float(re.search(r'Elimit = ([\d.e+]+)', (MO / 'ThermoReinit.mo').read_text(encoding='utf-8')).group(1)), E.E_LIMIT)

    def test_the_state_variables_of_the_models_say_fixed_true(self):
        for model in MODELS:
            text = (MO / f'{model}.mo').read_text(encoding='utf-8')
            self.assertIn('Real T(start = 0, fixed = true)', text, model)


class ExactThermostat(unittest.TestCase):
    def test_switching_times_of_the_page(self):
        s = E.switch_times()
        self.assertEqual([k for _, k in s], ['off', 'on', 'off', 'on', 'off', 'on', 'off'])
        self.assertAlmostEqual(s[0][0], 4000 * math.log(2.5), places=9)          # 3665.16
        self.assertAlmostEqual(E.fall_time(6, 3), 4000 * math.log(2), places=9)    # 2772.59
        self.assertAlmostEqual(E.rise_time(3, 6), 4000 * math.log(7 / 4), places=9)  # 2238.46
        self.assertAlmostEqual(E.period(), 5011.05, places=2)
        self.assertAlmostEqual(E.duty(), 0.4467, places=4)
        for (t0, _), (t1, _) in zip(s, s[1:]):                                       # 入切は、切 → 入 → 切の順に交互
            self.assertGreater(t1, t0)

    def test_the_temperature_is_continuous_and_bounded_by_the_band(self):
        for t, kind in E.switch_times():
            self.assertAlmostEqual(E.temperature(t - 1e-6), E.temperature(t + 1e-6), delta=1e-8)
            self.assertAlmostEqual(E.temperature(t), E.THIGH if kind == 'off' else E.TLOW, places=9)
        lows = [E.temperature(t) for t in range(0, 20001, 50)]
        self.assertLessEqual(max(lows), E.THIGH + 1e-9)
        self.assertGreaterEqual(min(lows[100:]), E.TLOW - 1e-9)        # 最初に 3 度を越えたあとは、帯の中

    def test_the_on_time_and_the_temperature_agree_with_numerical_integration(self):
        for t_end in (1000.0, 3665.0, 7000.0):
            segs = E.segments(E.TLOW, E.THIGH, t_end)
            y = 0.0
            for a, b, _, on in segs:                  # 区間ごとに RK4（右辺は区間の中で連続）
                y = rk4(lambda t, v, on=on: (E.Q * on + E.G * (E.T_OUT - v)) / E.C, y, a, b, 2000)
            self.assertAlmostEqual(y, E.temperature(t_end), delta=1e-10)
            self.assertAlmostEqual(E.on_time(t_end), sum(b - a for a, b, _, on in segs if on), places=9)

    def test_duty_tends_to_the_center_over_the_on_target(self):
        for lo, hi in ((4.0, 5.0), (4.4, 4.6), (4.45, 4.55)):
            self.assertAlmostEqual(E.duty(lo, hi), (lo + hi) / 2 / E.T_ON, delta=1e-3)
        self.assertAlmostEqual(E.duty(4.45, 4.55), 0.45, delta=1e-5)

    def test_counts_for_the_four_bands(self):
        self.assertEqual([E.count_switches(lo, hi) for lo, hi in ((3, 6), (4, 5), (4.4, 4.6), (4.45, 4.55))], [(7, 3), (22, 11), (109, 54), (218, 109)])

    def test_a_band_that_starts_inside_begins_with_the_heater_off(self):
        self.assertEqual(E.switch_times(3, 6, 20000, 4.5)[0][1], 'on')          # 4.5 度から: 切 → 3 度で入
        self.assertAlmostEqual(E.switch_times(3, 6, 20000, 4.5)[0][0], E.fall_time(4.5, 3), places=9)

    def test_the_energy_meter_resets_twice_and_ends_at_the_page_value(self):
        n, e_end = E.energy_meter()
        self.assertEqual(n, 2)
        self.assertAlmostEqual(e_end, 500 * E.on_time(E.STOP) - 2 * 2e6, places=6)
        self.assertAlmostEqual(e_end, 1190276.19, places=1)
        self.assertGreater(E.Q * E.on_time(E.STOP) / E.E_LIMIT % 1, 0.1)             # 境目（整数）に近くない: 時刻の小さなずれで回数が変わらない
        self.assertLess(E.Q * E.on_time(E.STOP) / E.E_LIMIT % 1, 0.9)


class ExactSmoothing(unittest.TestCase):
    def test_ramp_equilibrium_balances_the_heat(self):
        eq = E.ramp_equilibrium()
        self.assertAlmostEqual(E.Q * (E.TS + E.W - eq) / (2 * E.W) + E.G * (E.T_OUT - eq), 0.0, places=9)
        self.assertAlmostEqual(eq, 4.0909, places=4)
        self.assertAlmostEqual(eq - E.TS, 0.0909, places=4)
        self.assertAlmostEqual(E.ramp_equilibrium(4.0, 1.0), 1250 / 300, places=9)       # 問 L2-7-1
        self.assertAlmostEqual(E.rise_time(0, 3), 4000 * math.log(10 / 7), places=9)

    def test_ramp_exact_follows_the_ode(self):
        def f(t, y):
            p = E.Q * min(1.0, max(0.0, (E.TS + E.W - y) / (2 * E.W)))
            return (p + E.G * (E.T_OUT - y)) / E.C
        y = 0.0
        t_a = E.rise_time(0, E.TS - E.W)
        y = rk4(f, y, 0.0, t_a, 4000)
        self.assertAlmostEqual(y, E.TS - E.W, places=8)
        for t in (t_a, 3000.0, 5000.0, 20000.0):
            ref = rk4(f, E.TS - E.W, t_a, t, 20000) if t > t_a else E.TS - E.W
            self.assertAlmostEqual(E.ramp_exact(t), ref, delta=1e-8)

    def test_smooth_step_equilibrium_is_the_root_and_the_reference_converges_to_it(self):
        eq = E.smoothstep_equilibrium()
        self.assertAlmostEqual(E.Q * (1 - E.smoothstep((eq - (E.TS - E.W)) / (2 * E.W))) + E.G * (E.T_OUT - eq), 0.0, places=9)
        self.assertAlmostEqual(eq, 4.0628, places=4)
        self.assertAlmostEqual(E.smoothstep_reference(20000.0), eq, delta=1e-9)
        self.assertAlmostEqual(E.smoothstep_reference(5000.0, dt=0.5), E.smoothstep_reference(5000.0, dt=0.25), delta=1e-9)    # 刻みを半分にしても 1e-9 以内
        series = E.smoothstep_series([0.0, 1000.0, 5000.0, 5000.0, 20000.0])
        self.assertAlmostEqual(series[2], E.smoothstep_reference(5000.0), delta=1e-12)
        self.assertEqual(series[2], series[3])

    def test_smoothstep_has_zero_slope_at_both_ends_and_the_linear_ramp_does_not(self):
        h = 1e-6
        self.assertAlmostEqual((E.smoothstep(h) - E.smoothstep(0)) / h, 0.0, delta=1e-5)
        self.assertAlmostEqual((E.smoothstep(1) - E.smoothstep(1 - h)) / h, 0.0, delta=1e-5)
        self.assertAlmostEqual(E.smoothstep(0.5), 0.5, places=12)
        ramp = lambda x: min(1.0, max(0.0, x))  # noqa: E731
        self.assertAlmostEqual((ramp(h) - ramp(0)) / h, 1.0, places=6)             # 直線の段の端の傾きは 1: 0 階までの連続

    def test_the_time_step_formulas_are_continuous_and_follow_the_ode(self):
        for fn in (E.step_time_exact,):
            self.assertAlmostEqual(fn(E.T1 - 1e-9), fn(E.T1 + 1e-9), places=8)
        for h in (25.0, 100.0, 400.0):
            for t in (E.T1 - h, E.T1, E.T1 + h):
                self.assertAlmostEqual(E.smooth_time_exact(t - 1e-7, E.T1, h), E.smooth_time_exact(t + 1e-7, E.T1, h), places=6)

            def f(t, y, h=h):
                x = min(1.0, max(0.0, (t - (E.T1 - h)) / (2 * h)))
                return (E.Q * (1 - x * x * (3 - 2 * x)) + E.G * (E.T_OUT - y)) / E.C
            ref = rk4(f, 0.0, 0.0, 12000.0, 120000)
            self.assertAlmostEqual(E.smooth_time_exact(12000.0, E.T1, h), ref, delta=1e-9)

    def test_the_smoothing_error_grows_with_the_square_of_the_width(self):
        diff = {h: E.smooth_time_exact(12000.0, E.T1, h) - E.step_time_exact(12000.0) for h in (25.0, 50.0, 100.0, 200.0, 400.0)}
        self.assertTrue(all(d > 0 for d in diff.values()))
        for a, b in ((25.0, 50.0), (50.0, 100.0), (100.0, 200.0), (200.0, 400.0)):
            self.assertAlmostEqual(diff[b] / diff[a], 4.0, delta=0.1, msg=(a, b))
        self.assertAlmostEqual(diff[200.0], 5.58e-4, delta=5e-7)
        self.assertAlmostEqual(diff[100.0], 1.39e-4, delta=5e-7)

    def test_stats_parser_reads_the_wording_of_this_version_and_returns_none_otherwise(self):
        text = '15 state events\n 0 time events\n 661 steps taken\n 788 calls of functionODE\n 9 error test failures'
        self.assertEqual(E.parse_stats(text), {'state_events': 15, 'time_events': 0, 'steps': 661, 'calls': 788, 'error_test_failures': 9})
        self.assertEqual(E.parse_stats('nothing here'), {'state_events': None, 'time_events': None, 'steps': None, 'calls': None, 'error_test_failures': None})


class Record(unittest.TestCase):
    def test_the_record_agrees_with_the_exact_quantities(self):
        checks = dd.events_record_checks()
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(dd.require(checks, strict=True), (len(checks), 0))
        self.assertEqual(len(checks), 45)            # 減ると、比べなくなったことに気づける

    def test_every_record_row_is_a_finished_run(self):
        for (model, mods), r in COUNTS.items():
            broken = model.startswith('Broken')
            self.assertEqual(r['has_result'] == 'True', model in ('BrokenLoop',) or not broken, model)
        self.assertEqual({m for m, _ in COUNTS}, set(MODELS))

    def test_when_and_if_pre_give_the_same_run(self):
        a, b = SWITCH[0], [r for r in SWITCH if r['model'] == 'ThermoIfPre'][0]
        for key in ('state_events', 'steps', 'onTime_end', 'max_T_error_all_rows', 'max_onTime_error_all_rows', 'switchings_exact'):
            self.assertEqual(a[key], b[key], key)
        self.assertEqual((COUNTS[('ThermoWhen', '')]['equations'], COUNTS[('ThermoWhen', '')]['variables']), ('3', '3'))
        self.assertEqual((COUNTS[('ThermoIfPre', '')]['equations'], COUNTS[('ThermoIfPre', '')]['variables']), ('3', '3'))

    def test_events_are_twice_the_switchings_plus_one_in_every_band(self):
        for r in SWITCH:
            self.assertEqual(int(r['state_events']), 2 * int(r['switchings_exact']) + 1, r)

    def test_a_narrower_band_gives_more_switchings_events_and_steps(self):
        when = [r for r in SWITCH if r['model'] == 'ThermoWhen']
        widths = [float(r['Thigh']) - float(r['Tlow']) for r in when]
        self.assertEqual(widths, sorted(widths, reverse=True))
        for key in ('switchings_exact', 'state_events', 'steps'):
            vals = [int(r[key]) for r in when]
            self.assertEqual(vals, sorted(vals), key)
        self.assertTrue(all(float(r['max_T_error_all_rows']) <= dd.EV_TOL_T for r in SWITCH))
        self.assertTrue(all(float(r['max_onTime_error_all_rows']) <= dd.EV_TOL_TIME for r in SWITCH))

    def test_counters_edge_and_change_count_the_exact_numbers(self):
        self.assertEqual((float(COUNTERS['ThermoCount nOn_last']['omc']), float(COUNTERS['ThermoCount nSwitch_last']['omc'])), (3.0, 7.0))
        self.assertEqual(E.count_switches(), (7, 3))

    def test_reinit_resets_twice_and_the_meter_never_exceeds_the_limit(self):
        self.assertEqual(float(COUNTERS['ThermoReinit nReset_last']['omc']), 2.0)
        self.assertAlmostEqual(float(COUNTERS['ThermoReinit E_last']['omc']), 1190276.19, delta=0.01)
        self.assertLessEqual(float(COUNTERS['ThermoReinit E_max_all_rows']['omc']) - E.E_LIMIT, dd.EV_TOL_ENERGY)

    def test_a_when_whose_condition_is_true_at_the_start_never_fires(self):
        self.assertEqual(float(COUNTERS['ThermoNoInit T_max']['omc']), 0.0)
        self.assertEqual(float(COUNTERS['ThermoNoInit state_events']['omc']), 0.0)
        self.assertEqual(float(COUNTERS['ThermoNoInit onTime_last']['omc']), 0.0)
        text = (MO / 'ThermoNoInit.mo').read_text(encoding='utf-8')
        self.assertNotIn('when initial()', text)
        self.assertIn('start = false', text)
        start_on = (MO / 'ThermoStartOn.mo').read_text(encoding='utf-8')
        self.assertIn('start = true', start_on)
        self.assertNotIn('when initial()', start_on)
        self.assertEqual(float(COUNTERS['ThermoStartOn T_max']['omc']), 6.0)
        self.assertAlmostEqual(float(COUNTERS['ThermoStartOn onTime_last']['omc']), float(SWITCH[0]['onTime_end']), delta=1e-3)       # ThermoWhen と同じ結果

    def test_the_broken_models_give_no_result_and_say_their_key_words(self):
        two = DIAG['BrokenTwoWhens']
        self.assertFalse(two['produced_result'])
        self.assertEqual((two['equations'], two['variables']), (3, 2))
        self.assertIn('Too many equations', two['diag'])
        self.assertTrue(two['too_many'])
        for name, word in (('BrokenDerInWhen', 'Invalid left-hand side of when-equation'), ('BrokenNoEventWhen', 'is not a discrete-time expression')):
            self.assertFalse(DIAG[name]['produced_result'], name)
            self.assertIn(word, DIAG[name]['diag'], name)
        self.assertIn("'noEvent(T > Thigh)'", DIAG['BrokenNoEventWhen']['diag'])
        self.assertIn('C*der(T)', DIAG['BrokenDerInWhen']['diag'])

    def test_the_event_iteration_loop_stops_early_with_the_limit_of_20(self):
        loop = DIAG['BrokenLoop']
        self.assertIn('too many, i.e. 20, event iterations', loop['sim_messages'])
        self.assertLess(loop['last_time'], E.STOP)
        self.assertEqual(loop['last_time'], 600.0)
        self.assertEqual(E.rise_time(0, 1.0), 4000 * math.log(10 / 9))             # 矛盾が始まる 1 度（Thigh − Boost）に達する時刻

    def test_no_absolute_paths_or_build_paths_in_the_record(self):
        for p in DATA.rglob('*'):      # events/blocks/（S286）の記録も見る
            if p.is_dir():
                continue
            text = p.read_text(encoding='utf-8')
            self.assertNotIn('/home/', text, p.name)
            self.assertNotIn('/var/lib/jenkins', text, p.name)
        self.assertIn('1.28.0-dev', json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))['omc'])
        self.assertIn('1.27.2', json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))['not_run_with'])

    def test_the_ramp_table_of_the_page(self):
        want = {'RampIf': (1, 497, 3), 'RampMinMax': (0, 374, 16), 'RampNoEvent': (0, 374, 16), 'RampSmooth0': (0, 374, 16), 'RampSmoothStep': (0, 378, 11)}
        for m, (ev, steps, fails) in want.items():
            r = SMOOTH[(m, '')]
            self.assertEqual((int(r['state_events']), int(r['steps']), int(r['error_test_failures'])), (ev, steps, fails), m)
            self.assertLess(float(r['max_T_error_all_rows']), 3e-9, m)
        self.assertEqual(SMOOTH[('RampMinMax', '')]['steps'], SMOOTH[('RampNoEvent', '')]['steps'])
        self.assertEqual(SMOOTH[('RampSmooth0', '')]['steps'], SMOOTH[('RampNoEvent', '')]['steps'])
        self.assertAlmostEqual(float(SMOOTH[('RampIf', '')]['T_end']), E.ramp_equilibrium(), delta=1e-6)
        self.assertAlmostEqual(float(SMOOTH[('RampSmoothStep', '')]['T_end']), E.smoothstep_equilibrium(), delta=1e-6)
        self.assertLess(int(SMOOTH[('RampMinMax', '')]['steps']), int(SMOOTH[('RampIf', '')]['steps']))
        self.assertGreater(int(SMOOTH[('RampMinMax', '')]['error_test_failures']), int(SMOOTH[('RampIf', '')]['error_test_failures']))

    def test_the_time_table_of_the_page(self):
        want = {'StepTimeIf': (0, 1, 316, 4, 401), 'StepTimeNoEvent': (0, 0, 318, 21, 448), 'StepTimeSmooth': (0, 0, 342, 18, 471)}
        for m, (st, ti, steps, fails, calls) in want.items():
            r = SMOOTH[(m, '')]
            self.assertEqual((int(r['state_events']), int(r['time_events']), int(r['steps']), int(r['error_test_failures']), int(r['f_calls'])), (st, ti, steps, fails, calls), m)
            self.assertLess(float(r['max_T_error_all_rows']), 5e-9, m)
        self.assertAlmostEqual(float(SMOOTH[('StepTimeIf', '')]['max_T_error_all_rows']), 3.2e-9, delta=5e-11)
        self.assertAlmostEqual(float(SMOOTH[('StepTimeNoEvent', '')]['max_T_error_all_rows']), 4.2e-9, delta=1e-10)
        a, b = SMOOTH[('StepTimeIf', '')], SMOOTH[('StepTimeNoEvent', '')]
        self.assertAlmostEqual(float(a['T_end']), float(b['T_end']), delta=1e-6)
        self.assertGreater(int(b['error_test_failures']), 4 * int(a['error_test_failures']))        # 5 倍ほど
        self.assertAlmostEqual(float(SMOOTH[('StepTimeSmooth', '')]['T_end']) - float(a['T_end']), 1.39e-4, delta=1e-6)
        self.assertAlmostEqual(float(SMOOTH[('StepTimeSmooth', 'h=400')]['T_end']) - float(a['T_end']), 2.23e-3, delta=1e-5)


class PagesAndClaims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p3, cls.p7 = page(P3), page(P7)

    def test_the_length_is_within_the_range_and_the_sources_are_cited(self):
        sys.path.insert(0, str(ROOT / 'tests'))
        import test_deep_dive_shape as S
        for text in (self.p3, self.p7):
            self.assertTrue(2500 <= S.prose_chars(text) <= 4000, S.prose_chars(text))
        for n in (1155, 1156):
            self.assertIn(f'[{n}]', self.p3)
            self.assertIn(f'[{n}]', self.p7)
        self.assertIn('[310]', self.p3)

    def test_the_version_caveat_is_stated_and_the_one_run_number_is_the_ledger_row(self):
        # S265: 1.27.2 は CI の run 52464546783 で動いた。ページの「未実行」は事実（動かした run と、ジョブ全体は別のノートで失敗したこと）に直った
        for text in (self.p3, self.p7):
            self.assertNotIn('1.27.2 では未実行', text)
            self.assertIn('1.28.0-dev.beta.2', text)
            # S272: L1-3 は、1.27.2 の BrokenLoop・ThermoNoInit の最後の行を引くので、あとの 2 つの run（どちらも success 15/15）も出典の節に書く。L2-7 は S265 の 1 つだけ
            self.assertEqual(set(re.findall(r'\b5\d{10}\b', text)), {'52464546783', '52487171643', '52490696887'} if text is self.p3 else {'52464546783'})
            self.assertIn('1.27.2 は CI', text)
            self.assertIn('別のノートの 1 件で失敗', text)

    def test_exact_numbers_of_the_thermostat_in_the_text(self):
        for s in ('3665.16 s', '2772.59 s', '2238.46 s', '5011.05 s', '0.4467', '4000 ln 2.5'):
            self.assertIn(s, self.p3)
        self.assertAlmostEqual(E.switch_times()[0][0], 3665.16, places=2)
        self.assertAlmostEqual(E.fall_time(6, 3), 2772.59, places=2)
        self.assertAlmostEqual(E.rise_time(3, 6), 2238.46, places=2)

    def test_switchings_are_nearly_inversely_proportional_to_the_width(self):
        # ページの「ほぼ反比例」は、記録した 4 つの幅の（入切 × 幅）が 15 % 以内で一定、ということ
        bands = [r for r in SWITCH if r['model'] == 'ThermoWhen']
        self.assertEqual(len(bands), 4)
        products = [int(r['switchings_exact']) * (float(r['Thigh']) - float(r['Tlow'])) for r in bands]
        self.assertLess(max(products) / min(products), 1.15, products)

    def test_the_band_table_is_the_record(self):
        for r in SWITCH:
            if r['model'] != 'ThermoWhen':
                continue
            lo, hi = float(r['Tlow']), float(r['Thigh'])
            cells = [f'{lo:g}〜{hi:g}', r['switchings_exact'], r['state_events'], r['steps'], f'{float(r["period_exact"]):.2f}', f'{float(r["duty_exact"]):.4f}']
            self.assertIn('| ' + ' | '.join(cells) + ' |', self.p3, cells)

    def test_30_times_narrower_band_gives_31_times_the_switchings_and_13_times_the_steps(self):
        w = {(r['Tlow'], r['Thigh']): r for r in SWITCH if r['model'] == 'ThermoWhen'}
        wide, narrow = w[('3', '6')], w[('4.45', '4.55')]
        self.assertAlmostEqual(3 / 0.1, 30, places=6)
        self.assertEqual(round(int(narrow['switchings_exact']) / int(wide['switchings_exact'])), 31)
        self.assertEqual(round(int(narrow['steps']) / int(wide['steps'])), 13)
        self.assertIn('入切は 31 倍、刻みは 13 倍', self.p3)

    def test_when_and_if_are_equal_in_what_the_page_says(self):
        self.assertIn('式 3 本・変数 3 個', self.p3)
        self.assertIn('2.1e-8', self.p3)
        self.assertIn('10380.55 s', self.p3)
        self.assertAlmostEqual(float(SWITCH[0]['max_T_error_all_rows']), 2.1e-8, delta=5e-10)
        self.assertAlmostEqual(float(SWITCH[0]['onTime_end']), 10380.55, delta=5e-3)
        self.assertIn('2 × 7 + 1', self.p3)
        self.assertIn('15 回', self.p3)

    def test_the_mistakes_of_the_page_are_those_of_the_record(self):
        self.assertIn('室温は 0 のまま、事象は 0 回', self.p3)
        self.assertIn('式 3 本・変数 2 個', self.p3)
        self.assertIn('Too many equations, over-determined system.', self.p3)
        self.assertIn('Invalid left-hand side of when-equation: C*der(T).', self.p3)
        self.assertIn('20 回の事象の反復', self.p3)
        self.assertIn('600 s の行まで', self.p3)
        self.assertIn('1.27.2 は 500 s の行まで', self.p3)           # CI の run 52487171643・52490696887 の LANG-DIAG|BrokenLoop|rows: 8, last time: 500.0（S272）
        src = self.p3.split('## 出典')[1]
        self.assertIn('LANG-DIAG|BrokenLoop|rows: 8, last time: 500.0, last T: 1.175030973484919', src)
        self.assertIn('LANG-DIAG|ThermoNoInit|rows: 202, last time: 20000.0, T max: 0.0', src)
        self.assertNotIn('次の run のログに出す', src)
        self.assertNotIn('最後の行は次の run のログで読む', self.p3)
        self.assertIn('1190276 J', self.p3)
        self.assertIn('3 回と 7 回', self.p3)
        self.assertIn('2 回戻り', self.p3)

    def test_the_l27_page_numbers(self):
        for s in ('4.0909', '0.0909', '4.0628', '1.73343', '1.73357', '8.7e-6・3.5e-5・1.39e-4・5.6e-4・2.2e-3', '4 回から 21 回', '401 から 448', '3 から 16', '497 から 374'):
            self.assertIn(s, self.p7, s)
        self.assertIn("When-condition 'noEvent(T > Thigh)' is not a discrete-time expression.", self.p7)
        diffs = [E.smooth_time_exact(12000.0, E.T1, h) - E.step_time_exact(12000.0) for h in (25.0, 50.0, 100.0, 200.0, 400.0)]
        for want, got in zip((8.7e-6, 3.5e-5, 1.39e-4, 5.6e-4, 2.2e-3), diffs):
            self.assertAlmostEqual(got / want, 1.0, delta=0.03)

    def test_the_l27_table_rows_are_the_record(self):
        for m, label in (('RampIf', '`if` 式'), ('RampMinMax', '`min`・`max`'), ('RampNoEvent', '`noEvent(if …)`'), ('RampSmooth0', '`smooth(0, if …)`')):
            r = SMOOTH[(m, '')]
            cells = [m, label, r['state_events'], r['steps'], r['error_test_failures']]
            self.assertIn('| ' + ' | '.join(cells) + ' |', self.p7, cells)
        for m in ('StepTimeIf', 'StepTimeNoEvent'):
            r = SMOOTH[(m, '')]
            self.assertIn(f'| {r["steps"]} | {r["error_test_failures"]} | {r["f_calls"]} |', self.p7, m)

    def test_the_page_says_min_max_make_no_events_in_the_record_and_smooth_is_a_claim(self):
        self.assertEqual(int(SMOOTH[('RampMinMax', '')]['state_events']), 0)
        self.assertIn('`min`・`max` は、事象を作る関数の表に入っていません', self.p7)
        self.assertIn('実際に連続微分可能でなければ偽の宣言', self.p7)
        self.assertIn('smooth(1, …)', self.p7)
        self.assertIn('smooth(0, …)', self.p7)

    def test_noevent_in_a_discontinuity_does_not_break_the_result_but_costs_rejections(self):
        a, b = SMOOTH[('StepTimeIf', '')], SMOOTH[('StepTimeNoEvent', '')]
        self.assertLess(float(b['max_T_error_all_rows']), 1e-8)
        self.assertEqual((int(a['error_test_failures']), int(b['error_test_failures'])), (4, 21))
        self.assertGreater(int(b['f_calls']), int(a['f_calls']))
        self.assertIn('結果は壊れませんでした', self.p7)

    def test_the_links_of_the_pages_point_to_files_that_exist(self):
        for text, base in ((self.p3, P3), (self.p7, P7)):
            for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', text):
                if target.startswith('http'):
                    continue
                self.assertTrue((base.parent / target).resolve().exists(), (base.name, target))
        self.assertIn('solvers/l1-7-dae-events.md', self.p7)
        self.assertEqual(page(ROOT / 'book/deep-dive/solvers/l1-7-dae-events.md').splitlines()[115].strip(), '- Filippov のすべり、ゼノ現象、`smooth`・`noEvent` の使い分けは、まだ扱っていません。')
        self.assertIn('その 116 行目', self.p7)


# ---- 確かめる問い -------------------------------------------------------------------------------------------------------

NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')
KINDS = {'手計算', '実行', '誤り'}


def tokens(text):
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'`[^`]*\.(?:py|md|csv|json)`', '', text)
    text = re.sub(r'\bL[123]-\d+(?:-\d+)?', '', text)
    return [t.replace('−', '-') for t in NUM.findall(text)]


def significant(token):
    body = token.lstrip('-')
    return '.' in body or 'e' in body or int(body) >= 10


def matches(token, value):
    body = token.lstrip('-')
    digits = re.split('e', body)[0].replace('.', '').lstrip('0')
    want = float(body)
    if value is None or not math.isfinite(value):
        return False
    if token.startswith('-') and not value < 0:       # 負の数は、値も負のときだけ合う（S286。大きさだけでなく向きも見る）
        return False
    low = len(digits.rstrip('0')) or 1
    for sig in range(low, max(low, len(digits)) + 1):
        if float(f'{abs(value):.{sig}g}') == want:
            return True
    return float(f'{abs(value):.1g}') == want and len(digits) <= 1


def parse_exercises():
    text = EXERCISES.read_text(encoding='utf-8')
    body, _, answers = text.partition('\n## 解答\n')
    problems = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S)}
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S)}
    return text, problems, ans


CHECKS = {}


def check(pid):
    def deco(fn):
        CHECKS[pid] = fn
        return fn
    return deco


@check('L1-3-1')
def _():
    return [E.switch_times()[0][0], E.fall_time(6, 3), E.rise_time(3, 6), E.period(), E.duty(), E.TAU]


@check('L1-3-2')
def _():
    sw = E.count_switches(4.4, 4.6)
    ev = [int(r['state_events']) for r in SWITCH if r['model'] == 'ThermoWhen' and r['Tlow'] == '4.4'][0]
    return [sw[0], sw[1], E.period(4.4, 4.6), 2 * sw[0] + 1, ev, E.period(4.4, 4.6) / 100]


@check('L1-3-3')
def _():
    return [0.0, 6.0, float(COUNTERS['ThermoStartOn onTime_last']['omc'])]


@check('L2-7-1')
def _():
    return [E.rise_time(0, 3), E.ramp_equilibrium(4.0, 1.0), E.ramp_equilibrium(4.0, 1.0) - 4.0, 3.0, E.TAU, 1250.0, 300.0, 250.0]


@check('L2-7-2')
def _():
    d200 = E.smooth_time_exact(12000.0, E.T1, 200.0) - E.step_time_exact(12000.0)
    d100 = E.smooth_time_exact(12000.0, E.T1, 100.0) - E.step_time_exact(12000.0)
    return [d200, d100, d200 / d100, 25.0, 400.0]


@check('L2-7-3')
def _():
    a, b = SMOOTH[('StepTimeIf', '')], SMOOTH[('StepTimeNoEvent', '')]
    return [float(a['max_T_error_all_rows']), float(b['max_T_error_all_rows']), float(a['error_test_failures']), float(b['error_test_failures']), float(a['f_calls']), float(b['f_calls']), 1e-8]


@check('L3-1-1')
def _():
    c = E.clocked_switch_times(10.0)
    s = E.switch_times()
    return [s[0][0], c[0][0], c[0][0] - s[0][0], s[1][0], c[1][0], c[1][0] - s[1][0]]


@check('L3-8-1')
def _():
    h, gain, phase = E.rc_response(2e-4)
    return [h[0], h[1], gain, math.degrees(phase)]


@check('L3-8-2')
def _():
    return [4.0 - 350.0 / 250.0, E.p_cut_time(250.0, 4.0, 350.0), E.p_control_exact(20000.0, 250.0, 4.0, 350.0)]


@check('L3-8-3')
def _():
    runs = {(r['model'], r['mods']): r for r in csv.DictReader((DATA / 'blocks/blocks_runs.csv').open(newline='', encoding='utf-8'))}
    return [float(runs[('BlkHyst', 'T0=4.5')]['onTime_end']), float(runs[('BlkHyst', 'T0=4.5,hyst.pre_y_start=true')]['onTime_end'])]


@check('L3-1-2')
def _():
    runs = {r['model']: r for r in csv.DictReader((DATA / 'sm_runs.csv').open(newline='', encoding='utf-8'))}
    return [float(runs['BrokenSmNoInitial']['onTime_end']), float(runs['BrokenSmNoInitial']['T_max']), float(runs['SmStateGraph']['onTime_end']), 6.0]


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.ans = parse_exercises()

    def test_shape(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（Modelica 言語と道具の掘り下げ資料）events'))
        self.assertEqual(set(self.problems), set(self.ans))
        self.assertEqual(list(self.problems), ['L1-3-1', 'L1-3-2', 'L1-3-3', 'L2-7-1', 'L2-7-2', 'L2-7-3', 'L3-1-1', 'L3-1-2', 'L3-8-1', 'L3-8-2', 'L3-8-3'])
        for pid, (kinds, body) in self.problems.items():
            self.assertTrue(set(kinds.split('・')) <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
        self.assertIn('## L1-3 ', self.text)
        self.assertIn('## L2-7 ', self.text)
        self.assertIn('## L3-1 ', self.text)
        self.assertIn('## L3-8 ', self.text)
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(CHECKS), set(self.problems))

    def test_practice_problems_name_the_call(self):
        for pid, (kinds, body) in self.problems.items():
            if '実行' in kinds.split('・'):
                self.assertRegex(body, r'[a-z_]+\.[a-z_]+\(', pid)

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for pid, (kinds, body) in self.problems.items():
            given = {t.lstrip('-') for t in tokens(body)}
            got = [t for t in tokens(self.ans[pid]) if significant(t) and t.lstrip('-') not in given]
            values = CHECKS[pid]()
            for t in got:
                self.assertTrue(any(matches(t, v) for v in values), f'{pid}: 解答の数字 {t} に対応する計算が無い')
            for v in values:
                self.assertTrue(any(matches(t, v) for t in tokens(self.ans[pid])), f'{pid}: 計算した値 {v!r} が解答に書かれていない')
            verified += len(set(got))
        self.assertGreaterEqual(verified, 15)

    def test_problem_answers_name_the_cause(self):
        self.assertIn('不具合ではありません', self.ans['L1-3-3'])
        self.assertIn('`when initial()', self.ans['L1-3-3'])
        self.assertIn('`start` を真にする', self.ans['L1-3-3'])
        self.assertIn('壊れません', self.ans['L2-7-3'])
        self.assertIn('固定刻みでは', self.ans['L2-7-3'])
        self.assertIn('設定値 4 度から', self.ans['L2-7-1'])

    def test_the_given_numbers_of_the_problems_are_not_those_of_the_page(self):
        self.assertIn('帯を 4.4〜4.6 度に狭めた', self.problems['L1-3-2'][1])       # 本文の表の行と同じ帯（答えは表で確かめられる）
        self.assertIn('4 ± 1', self.problems['L2-7-1'][1])                           # 本文は 4 ± 0.5
        self.assertNotEqual((E.TS, E.W), (4.0, 1.0))


# ---- ノートの STRICT の照合を、omc なしで（代役の結果で）動かす ---------------------------------------------------------------

def check_dict(eq, var, ok=True):
    return {'equations': eq, 'variables': var, 'completed': ok, 'too_few': False, 'too_many': False, 'failed': not ok, 'balanced': None if eq is None else eq == var}


def grid(stop):
    t = [100.0 * i for i in range(int(stop / 100) + 1)]
    return t


def thermo_result(lo, hi, with_discrete=True, stop=E.STOP, perturb=0.0, shift=0.0):
    t = grid(stop)
    res = {'time': t, 'T': [E.temperature(x, lo, hi) + perturb for x in t], 'onTime': [E.on_time(x, lo, hi) + shift for x in t]}
    if with_discrete:
        res['heater'] = [0.0] * len(t)
    return res


def stats_text(ev, ti=0):
    return f'LOG_STATS | info | ### STATISTICS ###\n| | events\n| | |    {ev} state events\n| | |    {ti} time events\n| | |   661 steps taken\n| | |   9 error test failures'


SMOOTH_REF = E.smoothstep_series(grid(E.STOP))


def fake_factory(with_discrete=True, perturb=0.0, shift=0.0, only_states=False, break_models=(), wrong_count=None):
    def fake(share, model, mods='', simulate=True, flags=''):
        base = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'simulate': simulate, 'sim_messages': stats_text(15), 'build_log': ''}
        if model.startswith('Broken') and model != 'BrokenLoop':
            eq, var = (3, 2) if model == 'BrokenTwoWhens' else (None, None)
            if wrong_count:
                eq = wrong_count
            return {**base, 'check': check_dict(eq, var, ok=False), 'ok': False, 'result': None}
        if model == 'BrokenLoop':
            return {**base, 'check': check_dict(3, 3), 'ok': True, 'result': {'time': [0.0, 421.4, 600.0], 'T': [0.0, 1.0, 1.39]}}
        if model == 'ThermoNoInit':
            return {**base, 'check': check_dict(3, 3), 'ok': True, 'result': {'time': grid(E.STOP), 'T': [0.0] * 201, 'onTime': [0.0] * 201}}
        res = None
        counts = (3, 3)
        if model in ('ThermoWhen', 'ThermoIfPre', 'ThermoStartOn', 'ThermoCount', 'ThermoReinit'):
            lo, hi = (4.0, 5.0) if mods == 'Tlow=4,Thigh=5' else (E.TLOW, E.THIGH)
            res = thermo_result(lo, hi, with_discrete and not only_states, perturb=perturb, shift=shift)
            if model == 'ThermoCount':
                counts = (5, 5)
                if with_discrete and not only_states:
                    res['nOn'], res['nSwitch'] = [3.0] * 201, [7.0] * 201
            if model == 'ThermoReinit':
                counts = (5, 5)
                res['E'] = [E.Q * v - E.E_LIMIT * (E.Q * v // E.E_LIMIT) for v in res['onTime']]
                if with_discrete and not only_states:
                    res['nReset'] = [2.0] * 201
        elif model.startswith('Ramp'):
            t = grid(E.STOP)
            counts = (3, 3) if model == 'RampSmoothStep' else (2, 2)
            ref = SMOOTH_REF if model == 'RampSmoothStep' else [E.ramp_exact(x) for x in t]
            res = {'time': t, 'T': [v + perturb for v in ref]}
            if wrong_count and model == 'RampIf':
                counts = (wrong_count, wrong_count)
        elif model.startswith('StepTime'):
            t = grid(E.STOP_STEP)
            fn = E.smooth_time_exact if model == 'StepTimeSmooth' else E.step_time_exact
            counts = (3, 3) if model == 'StepTimeSmooth' else (2, 2)
            res = {'time': t, 'T': [fn(x) + perturb for x in t]}
        if model in break_models:
            return {**base, 'check': check_dict(*counts), 'ok': True, 'result': {'time': [0.0, 1.0], 'T': [0.0, 0.0]}}
        return {**base, 'check': check_dict(*counts), 'ok': True, 'result': res}
    return fake


class StrictChecksWithoutOmc(unittest.TestCase):
    def run_all(self, **kw):
        with mock.patch.object(dd, 'run_language_model', fake_factory(**kw)):
            return dd.events_live_all()

    def test_exact_results_pass_every_check(self):
        checks = self.run_all()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreaterEqual(len(checks), 35)
        self.assertEqual(dd.require(checks, strict=True), (len(checks), 0))

    def test_a_csv_with_only_the_states_fails_on_the_discrete_columns_that_are_required_since_s265(self):
        # S260 は「在れば見る」だった。1.27.2 の csv に heater・nOn・nSwitch・nReset が在り値も合った（run 52464546783）ので、必須に戻した
        bad = dd.failures(self.run_all(only_states=True))
        names = ' / '.join(c.name for c in bad)
        for col in ('heater', 'nOn', 'nSwitch', 'nReset'):
            self.assertIn(f'{col} の列が無い', names)
        self.assertEqual(len(bad), 4)

    def test_a_missing_state_column_fails_and_says_which_columns_exist(self):
        def fake(share, model, mods='', simulate=True, flags=''):
            run = fake_factory()(share, model, mods, simulate, flags)
            if model == 'ThermoWhen' and mods == '':
                run = {**run, 'result': {k: v for k, v in run['result'].items() if k != 'onTime'}}
            return run
        with mock.patch.object(dd, 'run_language_model', fake):
            bad = dd.failures(dd.events_live_all())
        self.assertEqual(len(bad), 1)
        self.assertIn('onTime の列が無い', bad[0].name)
        self.assertIn('在る列', bad[0].name)

    def test_a_switch_that_is_one_output_step_late_fails(self):
        bad = dd.failures(self.run_all(shift=100.0))
        self.assertTrue(any('積算時間' in c.name for c in bad))
        bad = dd.failures(self.run_all(perturb=1e-4))
        self.assertTrue(any('室温の最大誤差' in c.name for c in bad))

    def test_a_perturbation_inside_the_event_tolerance_passes_and_one_outside_fails(self):
        self.assertEqual(dd.failures(self.run_all(perturb=0.2 * dd.EV_TOL_T)), [])
        self.assertTrue(dd.failures(self.run_all(perturb=5 * dd.EV_TOL_T)))

    def test_a_wrong_equation_count_fails(self):
        bad = dd.failures(self.run_all(wrong_count=4))
        self.assertTrue(any('RampIf の式の数' in c.name for c in bad))

    def test_a_broken_model_that_produces_a_result_fails(self):
        bad = dd.failures(self.run_all(break_models=('RampIf',)))      # 壊れてはいないが、結果が全く違うモデルは、厳密解との差で落ちる
        self.assertTrue(bad)
        with mock.patch.object(dd, 'run_language_model', lambda share, model, mods='', simulate=True, flags='': {**fake_factory()(share, model, mods, simulate, flags), 'ok': True,
                                                                                                                  'result': {'time': [0.0], 'T': [0.0]}} if model == 'BrokenDerInWhen' else fake_factory()(share, model, mods, simulate, flags)):
            bad = dd.failures(dd.events_live_broken())
        self.assertEqual([c.name for c in bad], ['BrokenDerInWhen は結果を出さない'])

    def test_a_missing_count_in_another_version_does_not_fail_the_broken_check(self):
        def fake(share, model, mods='', simulate=True, flags=''):
            run = fake_factory()(share, model, mods, simulate, flags)
            if model in dd.EV_BROKEN:
                run = {**run, 'check': check_dict(None, None, ok=True)}
            return run
        with mock.patch.object(dd, 'run_language_model', fake):
            self.assertEqual(dd.failures(dd.events_live_broken()), [])

    def test_the_version_dependent_forms_never_fail_when_the_result_is_missing_or_present(self):
        def fake_none(share, model, mods='', simulate=True, flags=''):
            return {**fake_factory()(share, model, mods, simulate, flags), 'ok': False, 'result': None, 'diag': 'x'}
        with mock.patch.object(dd, 'run_language_model', fake_none):
            self.assertEqual(dd.failures(dd.events_live_version_dependent()), [])
        with mock.patch.object(dd, 'run_language_model', fake_factory()):
            self.assertEqual(dd.failures(dd.events_live_version_dependent()), [])
        def fake_hot(share, model, mods='', simulate=True, flags=''):          # when が最初から働いた版を想定: 室温が上がっても落とさない
            run = fake_factory()(share, model, mods, simulate, flags)
            if model == 'ThermoNoInit':
                run = {**run, 'result': thermo_result(E.TLOW, E.THIGH)}
            return run
        with mock.patch.object(dd, 'run_language_model', fake_hot):
            self.assertEqual(dd.failures(dd.events_live_version_dependent()), [])

    def test_an_unexpected_exception_becomes_one_failing_check_and_the_rest_runs(self):
        def fake(share, model, mods='', simulate=True, flags=''):
            if model == 'ThermoCount':
                raise RuntimeError('boom')
            return fake_factory()(share, model, mods, simulate, flags)
        with mock.patch.object(dd, 'run_language_model', fake):
            checks = dd.events_live_all()
        bad = dd.failures(checks)
        self.assertEqual(len(bad), 1)
        self.assertIn('RuntimeError', bad[0].name)
        self.assertGreater(len(checks), 20)

    def test_the_stats_are_printed_to_the_log_and_never_compared(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf), mock.patch.object(dd, 'run_language_model', fake_factory()):
            dd.events_live_smooth()
        self.assertIn('stats: 15 state events', buf.getvalue())
        self.assertEqual(dd.failures(self.run_all()), [])        # 事象の数が 15 でも 1 でも落ちない

    def test_the_tolerances_are_justified_by_the_record(self):
        self.assertGreaterEqual(dd.EV_TOL_T, 10 * max(float(r['max_T_error_all_rows']) for r in SWITCH))      # 測った最大（3.2e-8）の 30 倍ほど
        self.assertGreaterEqual(dd.EV_TOL_TIME, 100 * max(float(r['max_onTime_error_all_rows']) for r in SWITCH))
        self.assertLess(dd.EV_TOL_T, 1e-4)
        self.assertLess(dd.EV_TOL_TIME, 100.0 / 100)         # 入切 1 回の取り違え（出力の間隔 100 s）よりずっと小さい
        self.assertEqual(dd.EV_TOL_ENERGY, 5.0)
        self.assertAlmostEqual(dd.tolerance_of('events', 'ThermoWhen'), 1e-7, delta=1e-20)


class Notebook(unittest.TestCase):
    def test_the_notebook_exists_and_calls_the_strict_checks_once(self):
        text = NOTEBOOK.read_text(encoding='utf-8')
        self.assertEqual(text.count('dd.events_live_all()'), 1)
        self.assertIn('dd.events_live_version_dependent', text)
        self.assertIn('dd.guarded', text)
        for page in ('l1-3-discrete-events.md', 'l2-7-smooth-noevent.md', 'exercises/events.md'):
            self.assertIn(f'book/deep-dive/language/{page}', text)


if __name__ == '__main__':
    unittest.main()
