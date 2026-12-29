"""Modelica 言語と道具の掘り下げ資料 events の L3-1「状態機械」（S272）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- 3 つの書き方（when と Integer・MSL の StateGraph・仕様 17 章の状態機械）の .mo が、同じ室・同じサーモスタット（L1-3 の ThermoWhen）の定数を持つこと。
  MSL の名前を引くのは、07 章の見張りが名前で許す 3 ファイルだけ（tests/test_ch07_msl_usage.py の MSL_BY_DESIGN のうち、このフォルダの分）
- 17 章の状態機械の入切は時計の刻みに載る。その厳密な解（language_events.clocked_*）の性質と、記録（data/language-events/sm_*、手元の omc 1.28.0-dev.beta.2）との一致
- ページ l3-1-state-machines.md の数字と主張を 1 つずつ。診断は鍵の語だけ
- ノートの STRICT の照合（_dd_language.sm_live_all）を、omc なしで（代役の結果で）動かす。必須なのは SmWhen・SmStateGraph・SmSpec（dt = 1 と 10）の式と変数の数・室温・暖房の時間・切り替えの回数（S279。1.27.2 の run 52516679096 で動いた）。壊した 5 本は落とさない
omc を動かすのは src/Modelica/language-experiments/events/sm/refresh_language_sm.py と、ノート src/marimo/dd_language_events.py だけ。
"""
import csv
import io
import json
import math
import re
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import language_events as E  # noqa: E402
import _dd_language as dd  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402
from test_ch07_msl_usage import MSL_BY_DESIGN  # noqa: E402

SM = ROOT / 'src/Modelica/language-experiments/events/sm'
DATA = ROOT / 'data/language-events'
PAGE = ROOT / 'book/deep-dive/language/l3-1-state-machines.md'
NOTEBOOK = ROOT / 'src/marimo/dd_language_events.py'
GOOD = ['SmSpec', 'SmStateGraph', 'SmWhen']
BROKEN = ['BrokenSmNoClock', 'BrokenSmNoInitial', 'BrokenSmNoInitialState', 'BrokenSmNoRoot', 'BrokenSmSamePriority']


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def mo(name):
    return (SM / f'{name}.mo').read_text(encoding='utf-8')


RUNS = {(r['model'], r['mods']): r for r in rows('sm_runs.csv')}
SWITCHES = rows('sm_switches.csv')
DIAG = json.loads((DATA / 'sm_diag.json').read_text(encoding='utf-8'))
TEXT = PAGE.read_text(encoding='utf-8')


class Models(unittest.TestCase):
    def test_the_files(self):
        self.assertEqual(sorted(p.stem for p in SM.glob('*.mo')), sorted(GOOD + BROKEN))
        self.assertTrue((SM / 'refresh_language_sm.py').is_file())

    def test_every_model_uses_msl_410_and_the_same_experiment(self):
        for name in GOOD + BROKEN:
            text = mo(name)
            self.assertIn('uses(Modelica(version = "4.1.0"))', text, name)
            self.assertIn('experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100)', text, name)
            self.assertIn('Real T(start = 0, fixed = true)', text, name)

    def test_the_room_and_the_thermostat_are_those_of_thermowhen(self):
        for name in GOOD + BROKEN:
            text = mo(name)
            for key, value in (('C', E.C), ('G', E.G), ('Tout', E.T_OUT), ('Q', E.Q), ('Tlow', E.TLOW), ('Thigh', E.THIGH)):
                m = re.search(rf'parameter Real {key} = ([\d.e+-]+)', text)
                self.assertEqual(float(m.group(1)), value, (name, key))

    def test_msl_is_named_only_by_the_three_files_the_chapter_7_watch_allows(self):
        named = {p.stem for p in SM.glob('*.mo') if re.search(r'\bModelica\.\w', p.read_text(encoding='utf-8'))}
        here = {rel for rel in MSL_BY_DESIGN if rel.startswith('language-experiments/events/sm/')}
        self.assertEqual(len(here), 3)
        self.assertEqual(named, {Path(rel).stem for rel in here})

    def test_what_each_model_does_and_what_the_broken_ones_leave_out(self):
        self.assertIn('when {T > Thigh and pre(mode) == 2, T < Tlow and pre(mode) == 1} then', mo('SmWhen'))
        sg = mo('SmStateGraph')
        for part in ('inner Modelica.StateGraph.StateGraphRoot', 'Modelica.StateGraph.InitialStep heating', 'Modelica.StateGraph.Step idle', 'toIdle(condition = T > Thigh)', 'toHeating(condition = T < Tlow)'):
            self.assertIn(part, sg)
        sp = mo('SmSpec')
        for part in ('initialState(heating);', 'transition(heating, idle, Ts > Thigh);', 'transition(idle, heating, Ts < Tlow);', 'Clock tick = Clock(dt)', 'sample(T, tick)', 'hold(hc)', 'activeState(heating)'):
            self.assertIn(part, sp)
        self.assertIn('parameter Real dt = 1', sp)
        self.assertNotIn('inner Modelica.StateGraph.StateGraphRoot', mo('BrokenSmNoRoot'))
        self.assertIn('Modelica.StateGraph.Step heating', mo('BrokenSmNoInitial'))
        self.assertNotIn('InitialStep', mo('BrokenSmNoInitial'))
        self.assertNotIn('initialState(', mo('BrokenSmNoInitialState'))
        self.assertEqual(mo('BrokenSmSamePriority').count('transition(heating, idle,'), 2)
        self.assertNotIn('priority =', mo('BrokenSmSamePriority'))
        self.assertNotIn('sample(', mo('BrokenSmNoClock'))
        self.assertNotIn('hold(', mo('BrokenSmNoClock'))
        self.assertNotIn('Clock(', mo('BrokenSmNoClock'))


class ExactClockedThermostat(unittest.TestCase):
    def test_a_tiny_period_is_the_continuous_thermostat(self):
        a, b = E.clocked_switch_times(1e-6), E.switch_times()
        self.assertEqual([k for _, k in a], [k for _, k in b])
        for (ta, _), (tb, _) in zip(a, b):
            self.assertAlmostEqual(ta, tb, delta=1e-4)
        self.assertAlmostEqual(E.clocked_on_time(E.STOP, 1e-6), E.on_time(E.STOP), delta=1e-2)

    def test_every_switch_is_on_the_clock_grid_and_after_the_continuous_crossing(self):
        for dt in (1.0, 10.0):
            s = E.clocked_switch_times(dt)
            self.assertEqual(len(s), 7)
            for (t, _), (c, _) in zip(s, E.switch_times()):
                self.assertAlmostEqual(t / dt, round(t / dt), places=9)
                self.assertGreaterEqual(t, c - 1e-9)

    def test_the_page_values_for_dt_1_and_10(self):
        self.assertEqual([t for t, _ in E.clocked_switch_times(1.0)], [3666.0, 6440.0, 8679.0, 11452.0, 13691.0, 16464.0, 18703.0])
        self.assertEqual([t for t, _ in E.clocked_switch_times(10.0)], [3670.0, 6450.0, 8700.0, 11480.0, 13720.0, 16500.0, 18750.0])
        self.assertEqual([k for _, k in E.clocked_switch_times(1.0)], ['off', 'on', 'off', 'on', 'off', 'on', 'off'])
        self.assertAlmostEqual(E.clocked_on_time(E.STOP, 1.0), 10383.0, places=6)
        self.assertAlmostEqual(E.clocked_on_time(E.STOP, 10.0), 10410.0, places=6)
        self.assertAlmostEqual(E.clocked_on_time(E.STOP, 1.0) - E.on_time(E.STOP), 2.45, places=2)

    def test_the_delay_from_the_continuous_switch_grows_at_every_switch_for_these_two_periods(self):
        for dt, first, last in ((1.0, 0.84, 4.68), (10.0, 4.84, 51.68)):
            delays = [t - c for (t, _), (c, _) in zip(E.clocked_switch_times(dt), E.switch_times())]
            self.assertEqual(delays, sorted(delays))
            self.assertEqual(len(set(round(d, 6) for d in delays)), 7)
            self.assertAlmostEqual(delays[0], first, places=2)
            self.assertAlmostEqual(delays[-1], last, places=2)

    def test_the_first_delay_is_less_than_one_period_and_the_later_ones_are_not(self):
        delays = [t - c for (t, _), (c, _) in zip(E.clocked_switch_times(1.0), E.switch_times())]
        self.assertLess(delays[0], 1.0)
        self.assertGreater(delays[1], 1.0)

    def test_the_room_is_continuous_at_a_switch_and_follows_the_old_goal_until_it(self):
        for dt in (1.0, 10.0):
            t_sw = E.clocked_switch_times(dt)[0][0]
            self.assertAlmostEqual(E.clocked_temperature(t_sw - 1e-7, dt), E.clocked_temperature(t_sw + 1e-7, dt), places=6)
            self.assertGreater(E.clocked_temperature(t_sw, dt), E.THIGH)        # 6 度を行き過ぎている
        self.assertGreater(E.clocked_temperature(3665.9, 1.0), E.temperature(3665.9))


class Record(unittest.TestCase):
    def test_the_record_matches_the_exact_quantities(self):
        checks = dd.sm_record_checks()
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(len(checks), 16)            # 減ると、比べなくなったことに気づける

    def test_equation_and_variable_counts(self):
        want = {('SmWhen', ''): 3, ('SmStateGraph', ''): 57, ('SmSpec', ''): 35, ('SmSpec', 'dt=10'): 35}
        for key, n in want.items():
            self.assertEqual((RUNS[key]['equations'], RUNS[key]['variables']), (str(n), str(n)), key)

    def test_the_switch_rows(self):
        self.assertEqual(len(SWITCHES), 28)
        for r in SWITCHES:
            exact = E.switch_times() if r['model'] != 'SmSpec' else E.clocked_switch_times(float(r['mods'].split('=')[1]) if r['mods'] else 1.0)
            i = int(r['index']) - 1
            self.assertAlmostEqual(float(r['omc_time']), exact[i][0], delta=1e-3, msg=str(r))
            self.assertEqual(r['direction'], exact[i][1])
            self.assertAlmostEqual(float(r['exact_continuous']), E.switch_times()[i][0], delta=1e-3)

    def test_three_ways_of_writing_agree_on_the_continuous_switches(self):
        for i in range(7):
            a, b = (next(float(r['omc_time']) for r in SWITCHES if r['model'] == m and int(r['index']) == i + 1) for m in ('SmWhen', 'SmStateGraph'))
            self.assertAlmostEqual(a, b, delta=1e-3)
        w, g = RUNS[('SmWhen', '')], RUNS[('SmStateGraph', '')]
        self.assertLess(abs(float(w['onTime_end']) - float(g['onTime_end'])), 1e-2)
        self.assertLess(max(float(w['max_T_error_all_rows']), float(g['max_T_error_all_rows'])), dd.EV_TOL_T)

    def test_the_clocked_run_is_exact_against_the_clocked_solution_not_the_continuous_one(self):
        for mods in ('', 'dt=10'):
            r = RUNS[('SmSpec', mods)]
            self.assertLess(float(r['max_T_error_all_rows']), dd.EV_TOL_T)
            self.assertGreater(float(r['onTime_end']) - E.on_time(E.STOP), 2.0)

    def test_the_broken_rows(self):
        self.assertEqual(RUNS[('BrokenSmNoInitial', '')]['onTime_end'], '0')
        self.assertEqual(RUNS[('BrokenSmNoInitial', '')]['T_max'], '0')
        self.assertEqual((RUNS[('BrokenSmNoInitialState', '')]['has_result'], RUNS[('BrokenSmNoInitialState', '')]['ok']), ('False', 'False'))
        self.assertEqual(float(RUNS[('BrokenSmNoClock', '')]['onTime_end']), 20000.0)
        self.assertEqual(RUNS[('BrokenSmNoClock', '')]['T_max'], '0')
        self.assertLess(abs(float(RUNS[('BrokenSmNoRoot', '')]['onTime_end']) - E.on_time(E.STOP)), 1e-2)
        self.assertEqual(RUNS[('BrokenSmSamePriority', '')]['onTime_end'], RUNS[('SmSpec', '')]['onTime_end'])

    def test_the_diagnostics_by_keywords(self):
        self.assertIn('automatically generated', DIAG['BrokenSmNoRoot']['diag'])
        self.assertIn('1 warning', DIAG['BrokenSmNoRoot']['check_text'])
        self.assertEqual(DIAG['BrokenSmNoInitial']['diag'], '')
        self.assertEqual(DIAG['BrokenSmSamePriority']['diag'], '')
        self.assertIn('Inferred clock', DIAG['BrokenSmNoClock']['sim_messages'])
        self.assertIn('Error building simulator', DIAG['BrokenSmNoInitialState']['diag'])
        self.assertIn('completed successfully', DIAG['BrokenSmNoInitialState']['check_text'])
        self.assertFalse(DIAG['BrokenSmNoInitialState']['produced_result'])

    def test_provenance_and_no_absolute_paths(self):
        prov = json.loads((DATA / 'sm_provenance.json').read_text(encoding='utf-8'))
        self.assertIn('1.28.0-dev', prov['omc'])
        self.assertIn('1.27.2', prov['not_run_with'])
        for name in ('sm_runs.csv', 'sm_switches.csv', 'sm_diag.json', 'sm_provenance.json'):
            text = (DATA / name).read_text(encoding='utf-8')
            self.assertNotIn('/home/', text, name)
            self.assertNotIn('/var/lib/jenkins', text, name)
        self.assertEqual(len(rows('sm_runs.csv')), 9)
        for r in rows('sm_runs.csv'):
            self.assertEqual(len(r), 16)


class PageClaims(unittest.TestCase):
    def test_size_and_shape(self):
        n = prose_chars(TEXT)
        self.assertGreaterEqual(n, 2500)
        self.assertLessEqual(n, 3900)
        for needle in ('07-msl.md:23', '[1242]', '[1243]', '【未確認】', 'exercises/events.md'):
            self.assertIn(needle, TEXT)

    def test_the_prerequisite_line_of_chapter_7_is_the_stateGraph_row(self):
        line = (ROOT / 'book/chapters/07-msl.md').read_text(encoding='utf-8').splitlines()[22]
        self.assertTrue(line.startswith('| StateGraph |'))

    def test_numbers_of_the_page_are_those_of_the_record(self):
        for needle in ('3665.16 s', '6437.75 s', '8676.21 s', '18698.32 s', '10380.55 s', '2.2e-8', '2.1e-8', '1.3e-5 s', '9.8e-9', '10383 s', '10410 s', '2.45 s',
                       '0.84 s', '4.68 s', '4.84 s', '51.68 s', '3666、6440、8679、11452、13691、16464、18703 s', '式 57 本・変数 57 個', '式 3 本・変数 3 個'):
            self.assertIn(needle, TEXT, needle)
        self.assertEqual(float(f"{float(RUNS[('SmWhen', '')]['max_T_error_all_rows']):.2g}"), 2.2e-8)
        self.assertEqual(float(f"{float(RUNS[('SmStateGraph', '')]['max_T_error_all_rows']):.2g}"), 2.1e-8)
        self.assertEqual(float(f"{float(RUNS[('SmSpec', '')]['max_T_error_all_rows']):.2g}"), 9.8e-9)
        self.assertEqual(max(float(r['max_switch_time_error']) for r in RUNS.values() if r['model'] in ('SmWhen', 'SmStateGraph')) < 1.4e-5, True)
        self.assertEqual((RUNS[('SmWhen', '')]['state_events'], RUNS[('SmStateGraph', '')]['state_events']), ('7', '15'))
        self.assertIn('| `when` と Integer | 3・3 |', TEXT)
        self.assertIn('| `StateGraph` | 57・57 |', TEXT)
        self.assertIn('| 17 章の状態機械 | 35・35 |', TEXT)

    def test_the_continuous_exact_values_of_the_topic_section(self):
        s = E.switch_times()
        for t, text in ((s[0][0], '3665.16'), (s[1][0], '6437.75'), (s[2][0], '8676.21'), (s[6][0], '18698.32'), (E.on_time(E.STOP), '10380.55')):
            self.assertEqual(f'{t:.2f}', text)

    def test_the_claims_about_the_broken_models(self):
        self.assertIn('手元は 1 件、1.27.2 は同じ文が 3 件', TEXT)
        self.assertIn('診断は空で、どのステップも活性にならず', TEXT)
        self.assertIn('手元は暖房の時間が 20000 s まで進むのに室温は 0 度のまま', TEXT)
        self.assertIn('1.27.2 は結果が 3 行で終わり', TEXT)
        self.assertIn('C のコンパイルで止まって結果が出ません', TEXT)
        self.assertIn('原因は調べていません', TEXT)

    def test_what_the_page_does_not_claim_about_1_272(self):
        self.assertNotIn('1.27.2 では未実行', TEXT)
        self.assertNotIn('次の run', TEXT)
        self.assertIn('遅延遷移（`immediate = false`）', TEXT.split('## 出典')[1])
        # 1.27.2 の値は run のログにあるものだけ。NoClock が手元と違うこと・原因は未確認であることを、出典の節に書く
        src = TEXT.split('## 出典')[1]
        self.assertIn('run 52516679096', src)
        self.assertRegex(src, r'【未確認】.*`BrokenSmNoClock` が 3 行で終わった理由')

    def test_the_spec_facts_are_in_the_text_of_chapter_17_as_the_page_says(self):
        for needle in ('クロックつき', '優先度は違わなければならず', '暗黙の `previous`', '`initialState` で初期の状態を 1 つ'):
            self.assertIn(needle, TEXT)

    def test_links_and_references(self):
        for target in re.findall(r'\]\(([^)#]+\.md)', TEXT):
            self.assertTrue((PAGE.parent / target).resolve().is_file(), target)
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        self.assertIn('[1242] https://specification.modelica.org/maint/3.6/state-machines.html', refs)
        self.assertIn('[1243] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/StateGraph.mo', refs)
        self.assertIn('l3-1-state-machines.md', (PAGE.parent / 'index.md').read_text(encoding='utf-8'))


# ---- ノートの STRICT の照合を、omc なしで（代役の結果で）動かす ---------------------------------------------------------------

def check_dict(eq, var, ok=True):
    return {'equations': eq, 'variables': var, 'completed': ok, 'too_few': False, 'too_many': False, 'failed': not ok, 'balanced': None if eq is None else eq == var}


GRID = [100.0 * i for i in range(201)]


def fake_factory(perturb=0.0, with_mode=True, only=None, boom=None, wrong=None, eq=None, no_col=None, extra_switch=False):
    """wrong: perturb を足す SmWhen 以外のモデルのラベル（'SmStateGraph' など）。eq: 式の数を替えるラベル。no_col: 状態の列を落とすラベル。extra_switch: SmStateGraph の列に 1 回多く切り替える"""
    def fake(share, model, mods='', simulate=True, flags=''):
        base = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'simulate': simulate, 'sim_messages': 'x', 'build_log': ''}
        if boom == model:
            raise RuntimeError('boom')
        if model == 'SmWhen':
            res = {'time': GRID, 'T': [E.temperature(t) + (perturb if wrong in (None, 'SmWhen') else 0.0) for t in GRID], 'onTime': [E.on_time(t) for t in GRID]}
            if with_mode:
                res['mode'] = [1.0] * len(GRID)
            return {**base, 'check': check_dict(3, 3), 'ok': True, 'result': res}
        if model.startswith('BrokenSm') and model != 'BrokenSmNoInitial':
            return {**base, 'check': check_dict(None, None, ok=False), 'ok': False, 'result': None}
        dt = None if model != 'SmSpec' else (10.0 if mods == 'dt=10' else 1.0)
        label = model + (f'({mods})' if mods else '')
        fn = E.temperature if dt is None else (lambda t: E.clocked_temperature(t, dt))
        if model == 'BrokenSmNoInitial':
            res = {'time': GRID, 'T': [fn(t) for t in GRID], 'onTime': [0.0] * len(GRID)}
            return {**base, 'check': check_dict(57, 57), 'ok': True, 'result': res}
        segs = E.segments() if dt is None else E.clocked_segments(dt)
        on = E.on_time if dt is None else (lambda t: E.clocked_on_time(t, dt))
        col = 'heating.active' if model == 'SmStateGraph' else 'h'
        state = switching_column(segs, GRID)
        if extra_switch and model == 'SmStateGraph':
            state[3] = 1.0 - state[3]
        add = perturb if wrong == label else 0.0
        res = {'time': GRID, 'T': [fn(t) + add for t in GRID], 'onTime': [on(t) + add for t in GRID]}
        if no_col != label:
            res[col] = state
        n = 57 if model == 'SmStateGraph' else 35
        n = n + 1 if eq == label else n
        return {**base, 'check': check_dict(n, n), 'ok': True, 'result': res}
    return fake


CI_COPY = ROOT / 'data/language-ci-1272/diag_run52516679096.csv'


def ci_lines(model):
    with CI_COPY.open(newline='', encoding='utf-8') as f:
        return [r['text'] for r in csv.DictReader(f) if r['model'] == model]


class Ci1272(unittest.TestCase):
    """S279: run 52516679096（main 6b4dac1、omc 1.27.2）のログの写し。ページの 1.27.2 の値と、STRICT の許容が、この値に余裕を持つこと。"""

    def test_the_copy_has_the_11_models_and_no_paths(self):
        with CI_COPY.open(newline='', encoding='utf-8') as f:
            rows_ = list(csv.DictReader(f))
        self.assertEqual({r['model'] for r in rows_}, {'FnHoldExt', 'FnRecordCopy', 'SmWhen', 'SmStateGraph', 'SmSpec', 'SmSpec(dt=10)', *BROKEN})
        for r in rows_:
            self.assertNotRegex(r['text'], r'/home/|/runner|runner@|@|/var/lib/jenkins')
            self.assertLessEqual(len(r['text']), 324)
        for m in ({r['model'] for r in rows_} - {'FnHoldExt', 'FnRecordCopy'}):
            self.assertEqual(ci_lines(m)[0], 'omc OpenModelica 1.27.2')

    def test_the_required_values_are_inside_the_strict_tolerances_with_room(self):
        want = {'SmStateGraph': (57, 2.14e-08, 10380.6, 'continuous'), 'SmSpec': (35, 9.81e-09, 10383.0, 'clock 1'), 'SmSpec(dt=10)': (35, 1.33e-07, 10410.0, 'clock 10')}
        for model, (n, err, on, ref) in want.items():
            line = next(x for x in ci_lines(model) if x.startswith('equations:'))
            m = re.fullmatch(r'equations: (\d+), variables: (\d+), rows: (\d+), max \|T - exact\|: ([\d.e+-]+), onTime last: ([\d.e+-]+), (\d+) switchings, max switch time error ([\d.e+-]+)', line)
            self.assertTrue(m, line)
            self.assertEqual((int(m.group(1)), int(m.group(2)), int(m.group(6))), (n, n, 7))
            self.assertEqual(float(m.group(4)), err)
            self.assertLess(float(m.group(4)) * 5, dd.EV_TOL_T, model)           # 許容は測った最大の 5 倍より大きい
            exact_on = E.on_time(E.STOP) if ref == 'continuous' else E.clocked_on_time(E.STOP, float(ref.split()[1]))
            self.assertEqual(f'{exact_on:.6g}', f'{float(m.group(5)):.6g}', model)      # ログは 6 桁に丸めて出す。厳密な値を同じ桁に丸めると合う
        sw = ci_lines('SmWhen')
        self.assertIn('stats: 7 state events, 0 time events, 609 steps, 9 error test failures', sw)
        self.assertIn('switchings: 7', sw)
        self.assertIn('Class SmWhen has 3 equation(s) and 3 variable(s).', sw)

    def test_the_values_of_the_page_are_those_of_the_log(self):
        src = TEXT.split('## 出典')[1]
        for needle in ('2.14e-8', '10380.6 s', '1.28e-5 s', '9.81e-9', '10383 s', '1.33e-7', '10410 s', '60005 行', '6005 行', '232 行'):
            self.assertIn(needle, src, needle)
        self.assertIn('equations: 56, rows: 232, T max: 6.000000000000294, onTime last: 10380.55238870835, warnings: 3', ci_lines('BrokenSmNoRoot'))
        self.assertEqual(sum(x.endswith('automatically generated.') and 'Warning:' in x for x in ci_lines('BrokenSmNoRoot')), 3)
        self.assertIn('equations: 57, rows: 202, T max: 0.0, onTime last: 0.0, warnings: 0', ci_lines('BrokenSmNoInitial'))
        self.assertIn('equations: 37, rows: 60005, T max: 6.000836994716669, onTime last: 10383.00000000005, warnings: 0', ci_lines('BrokenSmSamePriority'))
        self.assertIn('Class BrokenSmNoInitialState has 6 equation(s) and 6 variable(s).', ci_lines('BrokenSmNoInitialState'))
        self.assertTrue(any("use of undeclared identifier 'BrokenSmNoInitialState_Heating'" in x for x in ci_lines('BrokenSmNoInitialState')))
        self.assertFalse(any(x.startswith('equations:') for x in ci_lines('BrokenSmNoInitialState')))
        self.assertIn('equations: 31, rows: 3, T max: 0.0, onTime last: 0.0, warnings: 0', ci_lines('BrokenSmNoClock'))


def switching_column(segs, grid):
    """代役の結果の状態の列（heating.active・h）: 暖房中は 1、休止は 0。"""
    out = []
    for t in grid:
        for s in segs:
            if t <= s[1]:
                out.append(1.0 if s[3] else 0.0)
                break
    return out


class StrictChecksWithoutOmc(unittest.TestCase):
    def test_the_required_part_passes_and_counts(self):
        with mock.patch.object(dd, 'run_language_model', fake_factory()):
            checks = dd.sm_live_all()
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(dd.require(checks, strict=True), (len(checks), 0))
        self.assertGreaterEqual(len(checks), 20)
        for label in ('SmStateGraph', 'SmSpec', 'SmSpec(dt=10)'):
            mine = [c.name for c in checks if c.name.startswith(label + ' の') or c.name.startswith(label + ' ')]
            for what in ('式の数', '変数の数', '室温の最大誤差', '積算時間', '入切の数'):
                self.assertTrue(any(what in n for n in mine), (label, what))

    def test_a_wrong_room_temperature_in_smwhen_fails(self):
        with mock.patch.object(dd, 'run_language_model', fake_factory(perturb=1e-4)):
            bad = dd.failures(dd.sm_live_required())
        self.assertTrue(any('室温の最大誤差' in c.name for c in bad))

    def test_a_missing_mode_column_does_not_fail(self):
        with mock.patch.object(dd, 'run_language_model', fake_factory(with_mode=False)):
            self.assertEqual(dd.failures(dd.sm_live_required()), [])

    def test_the_broken_five_never_fail_even_when_they_raise(self):
        def fake(share, model, mods='', simulate=True, flags=''):
            if model.startswith('BrokenSm'):
                raise RuntimeError('boom')
            return fake_factory()(share, model, mods, simulate, flags)
        with mock.patch.object(dd, 'run_language_model', fake):
            checks = dd.sm_live_all()
        self.assertEqual(dd.failures(checks), [])      # 壊した 5 本は観察だけ。例外で止まっても落とさない（後ろのノートを止めない）
        self.assertEqual(sum('RuntimeError' in c.name for c in checks), 5)

    def test_the_three_that_became_required_fail_when_they_are_wrong(self):
        for label, what in (('SmStateGraph', '室温の最大誤差'), ('SmSpec', '室温の最大誤差'), ('SmSpec(dt=10)', '室温の最大誤差'),
                            ('SmStateGraph', '積算時間'), ('SmSpec', '積算時間'), ('SmSpec(dt=10)', '積算時間')):
            with mock.patch.object(dd, 'run_language_model', fake_factory(perturb=0.1, wrong=label)):
                bad = dd.failures(dd.sm_live_all())
            self.assertTrue(any(c.name.startswith(label) and what in c.name for c in bad), (label, what, [c.name for c in bad]))
            self.assertTrue(all(c.name.startswith(label) for c in bad), (label, [c.name for c in bad]))

    def test_a_wrong_count_a_missing_column_and_a_wrong_switching_number_fail(self):
        for label in ('SmStateGraph', 'SmSpec', 'SmSpec(dt=10)'):
            with mock.patch.object(dd, 'run_language_model', fake_factory(eq=label)):
                bad = dd.failures(dd.sm_live_all())
            self.assertEqual({c.name.split(' の')[1] for c in bad if c.name.startswith(label)}, {'式の数', '変数の数'}, label)
            with mock.patch.object(dd, 'run_language_model', fake_factory(no_col=label)):
                bad = dd.failures(dd.sm_live_all())
            self.assertTrue(any(c.name.startswith(label) and '列が無い' in c.name for c in bad), label)
        with mock.patch.object(dd, 'run_language_model', fake_factory(extra_switch=True)):
            bad = dd.failures(dd.sm_live_all())
        self.assertTrue(any(c.name.startswith('SmStateGraph') and '入切の数' in c.name for c in bad))

    def test_an_exception_in_a_required_model_fails_and_the_rest_still_run(self):
        def fake(share, model, mods='', simulate=True, flags=''):
            if model == 'SmStateGraph':
                raise RuntimeError('boom')
            return fake_factory()(share, model, mods, simulate, flags)
        with mock.patch.object(dd, 'run_language_model', fake):
            checks = dd.sm_live_all()
        bad = dd.failures(checks)
        self.assertEqual(len(bad), 1)
        self.assertIn('RuntimeError', bad[0].name)
        self.assertTrue(any(c.name.startswith('SmSpec(dt=10) の入切の数') for c in checks))

    def test_the_observed_values_are_printed_for_the_ci_log(self):
        buf = io.StringIO()
        with redirect_stdout(buf), mock.patch.object(dd, 'run_language_model', fake_factory()):
            dd.sm_live_all()
        out = buf.getvalue()
        self.assertIn('LANG-DIAG|SmStateGraph|equations: 57, variables: 57', out)
        self.assertIn('LANG-DIAG|SmSpec(dt=10)|', out)
        self.assertIn('LANG-DIAG|BrokenSmNoInitialState|no result', out)

    def test_the_tolerance_of_the_switch_time_is_justified(self):
        self.assertGreaterEqual(dd.SM_TOL_SWITCH, 10 * max(float(r['max_switch_time_error']) for r in RUNS.values() if r['max_switch_time_error']))
        self.assertLess(dd.SM_TOL_SWITCH, 1.0)


class CiLedger(unittest.TestCase):
    """L1-3・L2-4・L3-1 が引く 1.27.2 の値の run（S272。S279 で 52516679096 を足した）。台帳 data/ci-run-numbers-2026-12/ に、結論と 15 ジョブの全成功の行が在ること。"""

    def test_the_runs_are_in_the_ledger_as_all_success(self):
        d = ROOT / 'data/ci-run-numbers-2026-12'
        runs = {r['run']: r for r in csv.DictReader((d / 'ci_runs.csv').open(newline='', encoding='utf-8'))}
        jobs = [r for r in csv.DictReader((d / 'ci_jobs.csv').open(newline='', encoding='utf-8'))]
        for run in ('52487171643', '52490696887', '52516679096'):
            self.assertEqual((runs[run]['conclusion'], runs[run]['jobs'], runs[run]['jobs_not_success'], runs[run]['branch']), ('success', '15', '', 'main'))
            mine = [j for j in jobs if j['run'] == run]
            self.assertEqual(len(mine), 15)
            self.assertEqual({j['conclusion'] for j in mine}, {'success'})
            self.assertIn('openmodelica', {j['job'] for j in mine})
        order = [int(r) for r in runs]
        self.assertEqual(order, sorted(order))


class Notebook(unittest.TestCase):
    def test_the_notebook_runs_the_checks_in_the_one_omc_cell(self):
        text = NOTEBOOK.read_text(encoding='utf-8')
        self.assertEqual(text.count('dd.events_live_all()'), 1)
        self.assertEqual(text.count('dd.sm_live_all()'), 1)
        self.assertLess(text.index('mo.stop(not (run_omc.value or dd.STRICT))'), text.index('dd.sm_live_all()'))
        self.assertIn('book/deep-dive/language/l3-1-state-machines.md', text)
        self.assertIn('sm_record_checks', text)


if __name__ == '__main__':
    unittest.main()
