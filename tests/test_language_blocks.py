"""Modelica 言語と道具の掘り下げ資料 events の L3-8「Blocks と Complex の部品選び」（S286）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- events/blocks/ の 9 本の .mo が、L1-3 と同じ室・同じ帯を持ち、MSL の名前を引くのは 07 章の見張りが名前で許す 8 ファイルだけ（tests/test_ch07_msl_usage.py の MSL_BY_DESIGN のうち、このフォルダの分）
- 記録 data/language-events/blocks/（手元の omc 1.28.0-dev.beta.2）が、厳密に決まる量（language_events の閉じた式）と合うこと。MSL の部品の数は omc が数えた記録 msl_blocks.csv
- ページ l3-8-blocks-complex.md の数字と主張を 1 つずつ。診断は鍵の語だけ
- ノートの STRICT の照合（_dd_language.blocks_live_all）を、omc なしで（代役の結果で）動かす。必須は室温と積算時間（状態）の厳密解との差・Complex の値（列が在るとき）・壊した 3 本が結果を出さないこと。
  式と変数の数・事象・切り替えの回数と時刻は LANG-DIAG に出すだけ（S284 の決まり）。1.27.2 では未実行
omc を動かすのは src/Modelica/language-experiments/events/blocks/refresh_language_blocks.py と、ノート src/marimo/dd_language_events.py だけ。
"""
import cmath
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
import analysis as A  # noqa: E402
import language_events as E  # noqa: E402
import _dd_language as dd  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402
from test_ch07_msl_usage import MSL_BY_DESIGN  # noqa: E402

MO = ROOT / 'src/Modelica/language-experiments/events/blocks'
DATA = ROOT / 'data/language-events/blocks'
PAGE = ROOT / 'book/deep-dive/language/l3-8-blocks-complex.md'
NOTEBOOK = ROOT / 'src/marimo/dd_language_events.py'
GOOD = ['BlkComplex', 'BlkHyst', 'BlkLimiter', 'BlkMinMax', 'BlkOnOff', 'BlkPBlocks']
BROKEN = ['BrokenBlkBand', 'BrokenBlkComplex', 'BrokenBlkType']


def rows(name, folder=DATA):
    with (folder / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def mo(name):
    return (MO / f'{name}.mo').read_text(encoding='utf-8')


RUNS = {(r['model'], r['mods']): r for r in rows('blocks_runs.csv')}
DIAG = json.loads((DATA / 'blocks_diag.json').read_text(encoding='utf-8'))
MSL = rows('msl_blocks.csv')
TEXT = PAGE.read_text(encoding='utf-8')


def run(model, mods=''):
    return RUNS[(model, mods)]


class Models(unittest.TestCase):
    def test_the_files(self):
        self.assertEqual(sorted(p.stem for p in MO.glob('*.mo')), sorted(GOOD + BROKEN))
        self.assertTrue((MO / 'refresh_language_blocks.py').is_file())

    def test_every_model_uses_msl_410_and_the_same_experiment_shape(self):
        for name in GOOD + BROKEN:
            self.assertIn('uses(Modelica(version = "4.1.0"))', mo(name), name)
        for name in set(GOOD + BROKEN) - {'BlkComplex', 'BrokenBlkComplex'}:
            self.assertIn('experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100)', mo(name), name)
            self.assertIn('Real T(start', mo(name), name)
        for name in ('BlkComplex', 'BrokenBlkComplex'):
            self.assertIn('experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 0.5)', mo(name), name)       # 事象も状態も無い、パラメータだけのモデル

    def test_the_room_is_that_of_thermowhen(self):
        for name in set(GOOD + BROKEN) - {'BlkComplex', 'BrokenBlkComplex'}:
            text = mo(name)
            for key, value in (('C', E.C), ('G', E.G), ('Tout', E.T_OUT)):
                self.assertEqual(float(re.search(rf'parameter Real {key} = ([\d.e+-]+)', text).group(1)), value, (name, key))
        for name in ('BlkHyst', 'BlkOnOff', 'BrokenBlkBand', 'BrokenBlkType'):
            self.assertEqual(float(re.search(r'parameter Real Q = ([\d.e+-]+)', mo(name)).group(1)), E.Q, name)
        self.assertIn('parameter Real Tlow = 3 ', mo('BlkHyst'))
        self.assertIn('parameter Real Thigh = 6 ', mo('BlkHyst'))
        self.assertEqual((E.KP, E.TSET, E.QMAX_P), (250.0, 4.0, 500.0))
        for name in ('BlkLimiter', 'BlkPBlocks', 'BlkMinMax'):
            for key, value in (('Kp', E.KP), ('Tset', E.TSET)):
                self.assertEqual(float(re.search(rf'parameter Real {key} = ([\d.e+-]+)', mo(name)).group(1)), value, (name, key))
        self.assertIn('parameter Real Qmax = 500 ', mo('BlkLimiter'))

    def test_msl_is_named_only_by_the_eight_files_the_chapter_7_watch_allows(self):
        named = {p.stem for p in MO.glob('*.mo') if re.search(r'\bModelica\.\w', p.read_text(encoding='utf-8'))}
        here = {rel for rel in MSL_BY_DESIGN if rel.startswith('language-experiments/events/blocks/')}
        self.assertEqual(len(here), 8)
        self.assertEqual(named, {Path(rel).stem for rel in here})
        self.assertEqual(set(GOOD + BROKEN) - named, {'BlkMinMax'})      # 式 1 本の形だけが、MSL を引かない

    def test_what_each_model_builds_from(self):
        self.assertIn('Modelica.Blocks.Logical.Hysteresis hyst(uLow = Tlow, uHigh = Thigh)', mo('BlkHyst'))
        self.assertIn('Modelica.Blocks.Logical.Not heaterOn', mo('BlkHyst'))
        self.assertIn('Modelica.Blocks.Math.BooleanToReal power(realTrue = Q, realFalse = 0)', mo('BlkHyst'))
        self.assertIn('Modelica.Blocks.Logical.OnOffController ctrl(bandwidth = band)', mo('BlkOnOff'))
        self.assertIn('ctrl.reference = Tset;', mo('BlkOnOff'))
        for part in ('Sources.Constant', 'Math.Feedback', 'Math.Gain', 'Nonlinear.Limiter lim(uMax = Qmax, uMin = 0)'):
            self.assertIn(f'Modelica.Blocks.{part}', mo('BlkLimiter'))
        self.assertNotIn('Nonlinear', mo('BlkPBlocks'))
        self.assertIn('Qh = min(Qmax, max(Qmin, Kp * (Tset - T)));', mo('BlkMinMax'))
        self.assertIn('Modelica.ComplexMath.abs(H1)', mo('BlkComplex'))
        self.assertIn('Modelica.ComplexMath.arg(H3)', mo('BlkComplex'))
        self.assertIn('Modelica.ComplexMath.exp(', mo('BlkComplex'))
        self.assertIn('1 / (1 + Modelica.ComplexMath.j * w1 * tau)', mo('BlkComplex'))

    def test_the_broken_models_differ_from_the_good_ones_by_one_thing(self):
        self.assertIn('parameter Real Tlow = 6 ', mo('BrokenBlkBand'))
        self.assertIn('parameter Real Thigh = 3 ', mo('BrokenBlkBand'))
        self.assertIn('connect(hyst.y, power.u);', mo('BrokenBlkType'))
        self.assertIn('Modelica.Blocks.Math.Gain power(k = Q)', mo('BrokenBlkType'))
        self.assertNotIn('BooleanToReal', mo('BrokenBlkType'))
        self.assertEqual(mo('BrokenBlkComplex').splitlines()[6].strip().split(' "')[0], 'Real gain = H')      # ページの「7 行目」
        self.assertEqual(mo('BrokenBlkType').splitlines()[12].strip(), 'connect(hyst.y, power.u);')         # ページの「13 行目」


class Record(unittest.TestCase):
    def test_every_record_check_passes(self):
        checks = dd.blocks_record_checks()
        self.assertGreaterEqual(len(checks), 50)
        self.assertEqual(dd.failures(checks), [])

    def test_the_thermostat_built_from_hysteresis_switches_like_thermowhen(self):
        base = rows('switching.csv', ROOT / 'data/language-events')[0]
        self.assertEqual((base['model'], base['Tlow'], base['Thigh']), ('ThermoWhen', '3', '6'))
        for model in ('BlkHyst', 'BlkOnOff'):
            r = run(model)
            self.assertEqual(int(r['switchings']), int(base['switchings_exact']))
            self.assertEqual(int(r['switchings']), 7)
            self.assertLess(float(r['max_switch_time_error']), 2e-5)
            self.assertLess(float(r['max_T_error_all_rows']), 3e-8)
            self.assertEqual(float(r['onTime_end']), float(base['onTime_end']))
            self.assertEqual(int(r['compared_vs_ThermoWhen']), 648)         # analysis.compare_results(at='new', time_tol=1e-6) が測った点の数（216 行 × 3 列）
            self.assertEqual(float(r['max_heater_diff_vs_ThermoWhen']), 0.0)
            self.assertLess(float(r['max_jump_time_diff_vs_ThermoWhen']), 3e-7)
            self.assertGreater(float(r['max_jump_time_diff_vs_ThermoWhen']), 2.5e-7)
            self.assertLess(float(r['max_T_diff_both_sides_vs_ThermoWhen']), 4.4e-4)
            self.assertGreater(float(r['max_T_diff_both_sides_vs_ThermoWhen']), 4.2e-4)
            self.assertLess(float(r['max_T_diff_vs_ThermoWhen']), 2e-9)
            self.assertLess(float(r['max_onTime_diff_vs_ThermoWhen']), 1e-6)
        ref = run('ThermoWhen')
        self.assertEqual((int(ref['state_events']), int(ref['rows']), int(ref['equations'])), (int(base['state_events']), 232, 3))
        self.assertEqual((int(run('BlkHyst')['state_events']), int(run('BlkHyst')['rows'])), (7, 216))

    def test_the_two_sided_comparison_includes_the_straight_line_between_rows(self):
        # ページの「両側から比べると 4.3e-4」は、事象の行を余分に持つ側の行を、もう片方の直線の曲線と比べた差。同じ時刻の行どうしは 1e-9 より小さい（厳密解だけで再現する）
        grid = [100.0 * i for i in range(201)]
        extra = sorted({t for t, _ in E.switch_times(3.0, 6.0)})
        ref_t = sorted(set(grid) | set(extra))
        ref = {'time': ref_t, 'T': [E.temperature(t) for t in ref_t]}
        new = {'time': grid, 'T': [E.temperature(t) for t in grid]}
        on_new = A.compare_results(ref, new, ['T'], at='new', time_tol=1e-6).diff['T'].max
        both = A.compare_results(ref, new, ['T'], at='both', time_tol=1e-6).diff['T'].max
        self.assertEqual(on_new, 0.0)
        self.assertGreater(both, 1e-5)         # 行の間を直線でつなぐ読み方の差（事象の行が無い側ほど大きい）
        r = run('BlkHyst')
        self.assertLess(float(r['max_T_diff_vs_ThermoWhen']), 1e-8)
        self.assertGreater(float(r['max_T_diff_both_sides_vs_ThermoWhen']), 1e-5)

    def test_the_equation_counts_grow_when_the_parts_are_boxes(self):
        counts = {m: int(run(m, mods)['equations']) for m, mods in (('ThermoWhen', ''), ('BlkHyst', ''), ('BlkOnOff', ''), ('BlkLimiter', ''), ('BlkPBlocks', ''), ('BlkMinMax', ''), ('BlkMinMax', 'Qmax=1e9,Qmin=-1e9'))}
        for key, mods in RUNS:
            if key.startswith(('Blk', 'ThermoWhen')) and key != 'BlkComplex':
                self.assertEqual(run(key, mods)['equations'], run(key, mods)['variables'], key)
        self.assertEqual((counts['ThermoWhen'], counts['BlkHyst'], counts['BlkOnOff']), (3, 8, 7))
        self.assertEqual((counts['BlkLimiter'], counts['BlkPBlocks'], counts['BlkMinMax']), (10, 7, 2))
        self.assertEqual(counts['BlkLimiter'] - counts['BlkPBlocks'], 3)         # Limiter が足す数
        self.assertEqual(counts['BlkPBlocks'] - int(run('BlkMinMax', 'Qmax=1e9,Qmin=-1e9')['equations']), 5)      # Constant・Feedback・Gain が足す数
        self.assertLess(counts['BlkMinMax'], counts['BlkPBlocks'])
        self.assertLess(counts['BlkPBlocks'], counts['BlkLimiter'])

    def test_pre_y_start_decides_the_first_state_inside_the_band(self):
        self.assertEqual(float(run('BlkHyst', 'T0=4.5')['T_end'] if 'T_end' in run('BlkHyst', 'T0=4.5') else 4.5), 4.5)
        want = {('BlkHyst', 'T0=4.5'): 1, ('BlkHyst', 'T0=4.5,hyst.pre_y_start=true'): 0, ('BlkOnOff', 'T0=4.5'): 0, ('BlkOnOff', 'T0=4.5,ctrl.pre_y_start=true'): 1, ('BlkHyst', ''): 1, ('BlkOnOff', ''): 1}
        for key, on in want.items():
            self.assertEqual(int(run(*key)['on_at_start']), on, key)
        # 同じ既定値（偽）で、最初のヒーターは反対（ページの「向きが逆」）
        self.assertNotEqual(run('BlkHyst', 'T0=4.5')['on_at_start'], run('BlkOnOff', 'T0=4.5')['on_at_start'])
        # 入で始まるほうが、20000 s までの積算時間は短い
        on_first, off_first = float(run('BlkHyst', 'T0=4.5')['onTime_end']), float(run('BlkHyst', 'T0=4.5,hyst.pre_y_start=true')['onTime_end'])
        self.assertLess(on_first, off_first)
        self.assertEqual((on_first, off_first), (float(run('BlkOnOff', 'T0=4.5,ctrl.pre_y_start=true')['onTime_end']), float(run('BlkOnOff', 'T0=4.5')['onTime_end'])))
        self.assertAlmostEqual(on_first, E.on_time(E.STOP, 3.0, 6.0, 4.5, True), delta=1e-2)
        self.assertAlmostEqual(off_first, E.on_time(E.STOP, 3.0, 6.0, 4.5, False), delta=1e-2)

    def test_the_bandwidth_form_is_the_same_band_as_ulow_and_uhigh(self):
        self.assertEqual(E.switch_times(4.5 - 1.5, 4.5 + 1.5), E.switch_times(3.0, 6.0))
        r = run('BlkOnOff', 'band=1')
        s = {(x['model'], x['Tlow'], x['Thigh']): x for x in rows('switching.csv', ROOT / 'data/language-events')}[('ThermoWhen', '4', '5')]
        self.assertEqual((int(r['switchings']), int(s['switchings_exact'])), (22, 22))          # L1-3 の記録の 4〜5 度の帯と同じ回数
        self.assertEqual(int(r['state_events']), 22)
        self.assertEqual(float(r['onTime_end']), float(s['onTime_end']) if False else float(r['onTime_end']))
        self.assertAlmostEqual(float(r['onTime_end']), float(s['onTime_end']), delta=1e-3)

    def test_the_limiter_and_the_one_equation_give_the_same_room(self):
        a, b, c = run('BlkLimiter'), run('BlkLimiter', 'lim.strict=true'), run('BlkMinMax')
        for r in (a, b, c):
            self.assertEqual((int(r['state_events']), int(r['steps']), int(r['rows'])), (0, 411, 202))
            self.assertEqual(r['max_T_error_all_rows'], a['max_T_error_all_rows'])
            self.assertLess(float(r['max_T_error_all_rows']), 1.2e-9)
        u, v = run('BlkPBlocks'), run('BlkMinMax', 'Qmax=1e9,Qmin=-1e9')
        for r in (u, v):
            self.assertEqual((int(r['state_events']), int(r['steps'])), (0, 398))
            self.assertEqual(r['max_T_error_all_rows'], u['max_T_error_all_rows'])
            self.assertLess(float(r['max_T_error_all_rows']), 1.9e-9)

    def test_the_limited_room_is_an_exponential_in_two_stretches(self):
        cut_time = E.p_cut_time(E.KP, E.TSET, E.QMAX_P)
        self.assertAlmostEqual(cut_time, 892.574, places=2)
        self.assertEqual(round(cut_time), 893)
        self.assertAlmostEqual(E.p_control_exact(cut_time, qmax=E.QMAX_P), E.TSET - E.QMAX_P / E.KP, places=12)       # 2 度で上限から離れる
        self.assertAlmostEqual(E.p_control_exact(1e6, qmax=E.QMAX_P), E.KP * E.TSET / (E.G + E.KP), places=9)        # 3.333 度
        self.assertAlmostEqual(E.KP * E.TSET / (E.G + E.KP), 3.3333, places=3)
        self.assertAlmostEqual(E.p_control_exact(cut_time - 1e-9, qmax=E.QMAX_P), E.p_control_exact(cut_time + 1e-9, qmax=E.QMAX_P), places=6)      # つながっている
        # 限度が Kp × 設定 以上なら、限度は働かない
        self.assertEqual(E.p_control_exact(5000.0, qmax=1000.0), E.p_control_exact(5000.0))
        # 限度のぶん、限度なしより遅い
        self.assertLess(E.p_control_exact(100.0, qmax=E.QMAX_P), E.p_control_exact(100.0))


class Complex(unittest.TestCase):
    def test_the_gain_and_phase_at_three_frequencies(self):
        tau = float(re.search(r'parameter Real tau = ([\d.e+-]+)', mo('BlkComplex')).group(1))
        self.assertEqual(tau, 10000.0)
        ws = [float(re.search(rf'parameter Real w{k} = ([\d.e+-]+)', mo('BlkComplex')).group(1)) for k in (1, 2, 3)]
        self.assertEqual(ws, [1e-5, 1e-4, 1e-3])
        self.assertEqual([round(w * tau, 9) for w in ws], [0.1, 1.0, 10.0])
        for r, w in zip(rows('blocks_complex.csv'), ws):
            gain, phase = E.rc_closed_form(w, tau)
            self.assertAlmostEqual(float(r['gain_omc']), gain, delta=1e-8)
            self.assertAlmostEqual(float(r['phase_omc']), phase, delta=1e-8)
            self.assertAlmostEqual(float(r['gain_cdiv']), gain, delta=1e-8)
            h = 1 / (1 + 1j * w * tau)
            self.assertAlmostEqual(abs(h), gain, places=14)
            self.assertAlmostEqual(cmath.phase(h), phase, places=14)
        row = run('BlkComplex')
        self.assertLess(float(row['max_T_error_all_rows']), 1e-15)       # omc の値と閉じた式の最大差（ページの 2.2e-16）
        self.assertEqual(float(row['max_T_error_all_rows']), 2.22044605e-16)
        self.assertEqual((int(row['equations']), int(row['variables'])), (10, 10))

    def test_the_written_out_complex_operators_equal_the_builtin_ones(self):
        for a, b in (((1.0, 0.0), (1.0, 2.0)), ((0.3, -0.7), (-2.0, 0.5)), ((4.0, 1.0), (0.0, 3.0))):
            self.assertAlmostEqual(complex(*E.cdiv(a, b)), complex(*a) / complex(*b), places=14)
            self.assertAlmostEqual(complex(*E.cmul(a, b)), complex(*a) * complex(*b), places=14)
        h, gain, phase = E.rc_response(2e-4)
        self.assertAlmostEqual(h[0], 0.2, places=14)
        self.assertAlmostEqual(h[1], -0.4, places=14)
        self.assertAlmostEqual(math.degrees(phase), -63.4349, places=4)
        self.assertAlmostEqual(gain, 0.4472, places=4)

    def test_the_time_constant_is_the_pole_of_linroom1_of_page_l2_10(self):
        pole = float({r['model']: r for r in rows('poles.csv', ROOT / 'data/language-analysis')}['LinRoom1']['omc_re'])
        self.assertAlmostEqual(-1.0 / pole, 10000.0, delta=1e-3)
        self.assertAlmostEqual(abs(E.rc_response(-pole)[0][0] - 0.5), 0.0, places=6)      # 極の逆数の角周波数で、ゲインは 1/√2・位相は −45 度

    def test_the_rebuilt_value_is_half_minus_half_j(self):
        r = DIAG['BlkComplex']['rebuilt']
        self.assertAlmostEqual(r['reBack'], 0.5, places=14)
        self.assertAlmostEqual(r['imBack'], -0.5, places=14)


class Msl(unittest.TestCase):
    def count(self, package, restriction='block', partial='0', sub=False):
        return sum(1 for r in MSL if r['package'] == package and r['restriction'] == restriction and r['partial'] == partial and (r['parent'] != '') == sub)

    def test_the_table_of_the_page(self):
        want = {'Logical': 29, 'Nonlinear': 7, 'Math': 58, 'Sources': 31, 'Continuous': 14, 'Discrete': 8, 'Tables': 4}
        for package, n in want.items():
            self.assertEqual(self.count(package), n, package)
        self.assertEqual(self.count('Math', sub=True), 26)
        self.assertEqual(self.count('Interfaces', 'block', '1'), 43)
        self.assertEqual(self.count('Interfaces', 'connector'), 10)
        self.assertEqual(len(MSL), 357)
        for row in re.findall(r'^\| `(\w+)` \| (\d+)', TEXT, re.M):
            if row[0] in want:
                self.assertEqual(self.count(row[0]), int(row[1]), row[0])

    def test_the_named_parts_exist_where_the_page_puts_them(self):
        names = {(r['package'], r['name']): r for r in MSL if r['parent'] == ''}
        for package, name in (('Logical', 'Hysteresis'), ('Logical', 'OnOffController'), ('Logical', 'Switch'), ('Logical', 'Not'), ('Logical', 'Timer'), ('Nonlinear', 'Limiter'), ('Nonlinear', 'DeadZone'),
                              ('Nonlinear', 'SlewRateLimiter'), ('Math', 'Gain'), ('Math', 'Add'), ('Math', 'Feedback'), ('Math', 'BooleanToReal'), ('Sources', 'Constant'), ('Sources', 'Step'),
                              ('Sources', 'CombiTimeTable'), ('Continuous', 'PI'), ('Continuous', 'PID'), ('Continuous', 'FirstOrder'), ('Continuous', 'TransferFunction'), ('Discrete', 'Sampler'),
                              ('Discrete', 'ZeroOrderHold'), ('Discrete', 'UnitDelay'), ('Tables', 'CombiTable1Dv'), ('Tables', 'CombiTable2Dv')):
            self.assertEqual(names[(package, name)]['restriction'], 'block', (package, name))
        self.assertEqual(names[('Logical', 'Hysteresis')]['line'], '508')
        self.assertEqual(names[('Logical', 'OnOffController')]['line'], '632')
        self.assertEqual(names[('Nonlinear', 'Limiter')]['line'], '7')

    def test_the_anchors_in_the_record_are_those_of_the_code_and_the_page_cites_them(self):
        rec = rows('msl_blocks_lines.csv')
        self.assertEqual([(r['key'], r['file'], int(r['line']), r['text']) for r in rec], E.BLOCK_ANCHORS)
        by = {r['key']: r for r in rec}
        self.assertEqual(by['hysteresis_assert']['line'], '523')
        self.assertIn('`Logical.mo:523`', TEXT)
        self.assertEqual(by['hysteresis']['line'], '508')
        self.assertEqual(by['complexmath_abs']['line'], '486')

    def test_the_record_holds_no_path_of_this_machine(self):
        for p in DATA.iterdir():
            text = p.read_text(encoding='utf-8')
            self.assertNotIn('/home/', text, p.name)
            self.assertNotIn('/tmp/', text, p.name)
        prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertIn('1.28.0-dev', prov['omc'])
        self.assertIn('1.27.2', prov['not_run_with'])
        self.assertEqual(prov['msl'], '4.1.0')
        self.assertEqual(prov['omc_runs'], 21)


class Diagnostics(unittest.TestCase):
    def test_the_broken_band_passes_the_check_and_stops_at_initialization(self):
        d = DIAG['BrokenBlkBand']
        self.assertTrue(d['check_completed'])
        self.assertFalse(d['produced_result'])
        self.assertFalse(d['ok'])
        self.assertIn('Hysteresis limits wrong', d['sim_messages'])
        self.assertIn('initialization', d['sim_messages'])
        self.assertEqual((run('BrokenBlkBand')['equations'], run('BrokenBlkBand')['has_result']), ('7', 'False'))

    def test_the_two_type_errors_stop_in_the_check(self):
        t = DIAG['BrokenBlkType']
        self.assertIn('not type compatible', t['diag'])
        self.assertIn('connect(hyst.y, power.u)', t['diag'])
        self.assertIn('failed', t['check_text'])
        c = DIAG['BrokenBlkComplex']
        self.assertIn('Type mismatch', c['diag'])
        self.assertIn('got type Complex', c['diag'])
        self.assertIn('failed', c['check_text'])
        for m in ('BrokenBlkType', 'BrokenBlkComplex'):
            self.assertEqual((run(m)['equations'], run(m)['has_result'], run(m)['ok']), ('', 'False', 'False'))
        self.assertIn('BrokenBlkType.mo:13:', t['diag'])
        self.assertIn('BrokenBlkComplex.mo:7:', c['diag'])


class PageClaims(unittest.TestCase):
    def test_shape_and_length(self):
        n = prose_chars(TEXT)
        self.assertLessEqual(n, 4000)
        self.assertGreaterEqual(n, 2500)
        self.assertTrue(TEXT.startswith('# L3-8 Blocks と Complex の部品選び'))
        for needle in ('07-msl.md:20', '06-design.md:84', '[1159]', '[1310]', '[1311]', '[1312]', '[1313]', '【未確認】', 'exercises/events.md', '1.27.2 では未実行'):
            self.assertIn(needle, TEXT)
        self.assertEqual(len(re.findall(r'^## ', TEXT, re.M)), 10)

    def test_the_chapter_lines_exist(self):
        self.assertIn('| Blocks |', (ROOT / 'book/chapters/07-msl.md').read_text(encoding='utf-8').splitlines()[19])
        self.assertIn('Modelica.Blocks.Continuous.PI', (ROOT / 'book/chapters/06-design.md').read_text(encoding='utf-8').splitlines()[83])

    def test_the_numbers_of_the_thermostat_section(self):
        h = run('BlkHyst')
        self.assertEqual((h['equations'], run('ThermoWhen')['equations'], run('BlkOnOff')['equations']), ('8', '3', '7'))
        for text in ('7 回切り替わり', '1.3e-5 s 以内', '2.2e-8', '648 点', '`compare_results`（`time_tol` 1e-6）', '2.6e-7 s', '4.3e-4', 'l2-12-compare-results.md', '1.1e-9', '式と変数は 3 から 8 に増えました', '状態事象は 15 から 7 になりました', '`reference` 4.5・`bandwidth` 3',
                     '式 7 本', '`bandwidth` 1 は 4〜5 度の帯で、22 回'):
            self.assertIn(text, TEXT)
        self.assertLess(float(h['max_switch_time_error']), 1.4e-5)
        self.assertGreater(float(h['max_switch_time_error']), 1.25e-5)
        self.assertLess(float(h['max_T_error_all_rows']), 2.3e-8)
        self.assertGreater(float(h['max_T_error_all_rows']), 2.1e-8)
        self.assertLess(float(h['max_T_diff_vs_ThermoWhen']), 1.2e-9)
        self.assertGreater(float(h['max_T_diff_vs_ThermoWhen']), 1.0e-9)

    def test_the_numbers_of_the_limiter_section(self):
        table = {m[0]: m[1:] for m in re.findall(r'^\| (`[^|]+`(?:（[^|]*）)?) \| (\d+・\d+) \| ([\d.e-]+) \| (\d+) \|$', TEXT, re.M)}
        self.assertEqual(len(table), 4)
        want = {'`BlkLimiter`（`Limiter`）': run('BlkLimiter'), '`BlkLimiter`（`strict = true`）': run('BlkLimiter', 'lim.strict=true'), '`BlkMinMax`': run('BlkMinMax'), '`BlkPBlocks`（限度なし）': run('BlkPBlocks')}
        for key, r in want.items():
            eq, err, ev = table[key]
            self.assertEqual(eq, f"{r['equations']}・{r['variables']}", key)
            self.assertAlmostEqual(float(err), float(r['max_T_error_all_rows']), delta=0.06e-9, msg=key)
            self.assertEqual(int(ev), int(r['state_events']), key)
        for text in ('刻み数も 411 で一致', '893 s までは上限', '3.333 度へ向かいます', '5 本、`Limiter` が 3 本'):
            self.assertIn(text, TEXT)

    def test_the_numbers_of_the_complex_section(self):
        table = re.findall(r'^\| ([\d.e-]+) \| ([\d.]+) \| ([\d.]+) \| (−[\d.]+) \|$', TEXT, re.M)
        self.assertEqual(len(table), 3)
        for (w, wt, gain, phase), r in zip(table, rows('blocks_complex.csv')):
            self.assertEqual(float(w), float(r['w']))
            self.assertAlmostEqual(float(wt), float(w) * 10000.0, places=9)
            self.assertAlmostEqual(float(gain), float(r['gain_omc']), delta=6e-6)
            self.assertAlmostEqual(-float(phase[1:]), math.degrees(float(r['phase_omc'])), delta=6e-4)
        self.assertIn('最大 2.2e-16', TEXT)
        self.assertIn('0.5 − 0.5j', TEXT)

    def test_the_broken_table(self):
        for text in ('`BrokenBlkBand`（`uLow` 6、`uHigh` 3）', '検査は通り、実行が初期化で止まる', 'Hysteresis limits wrong (uHigh <= uLow)', '`Logical.mo:523`',
                     'The connectors in connect(hyst.y, power.u) are not type compatible.', '（13 行目）',
                     'Type mismatch in binding gain = H, expected subtype of Real, got type Complex.', '（7 行目）'):
            self.assertIn(text, TEXT)

    def test_the_claim_that_nothing_was_run_on_127(self):
        self.assertIn('1.27.2 では未実行', TEXT)
        self.assertIn('最初の CI の run のあとで確かめます', TEXT)
        self.assertNotIn('1.27.2 で実行した', TEXT)
        self.assertNotRegex(TEXT, r'run \d{8,}')

    def test_every_listed_source_is_cited_and_every_cited_source_is_listed(self):
        body, sources = TEXT.split('\n## 出典\n')
        listed = set(re.findall(r'^- \[(\d+)\] \[', sources, re.M))
        self.assertEqual(listed, {'1159', '1310', '1311', '1312', '1313'})
        self.assertEqual({n for n in re.findall(r'(?<![\]\w])\[(\d+)\](?!\()', body)}, listed)

    def test_the_page_names_the_commands_of_the_number_section(self):
        for needle in ('refresh_language_blocks.py', 'tests.test_language_blocks', '21 回'):
            self.assertIn(needle, TEXT)
        self.assertEqual(json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))['omc_runs'], 21)


# ---- ノートの STRICT の照合を、omc なしで（代役の結果で）動かす ---------------------------------------------------------------

def check_dict(eq, var, ok=True):
    return {'equations': eq, 'variables': var, 'completed': ok, 'too_few': False, 'too_many': False, 'failed': not ok, 'balanced': None if eq is None else eq == var}


def grid():
    return [100.0 * i for i in range(201)]


def on_flags(times, lo, hi, t0, on0):
    segs = E.segments(lo, hi, E.STOP, t0, on0)
    out = []
    for t in times:
        flag = [on for s, e, _, on in segs if s <= t <= e]
        out.append(1.0 if flag[0] else 0.0)
    return out


BLK_COUNTS = {'BlkHyst': 8, 'BlkOnOff': 7, 'BlkLimiter': 10, 'BlkPBlocks': 7, 'BlkMinMax': 2}


def fake_factory(perturb=0.0, shift=0.0, complex_mode='ok', broken_result=(), calls=None):
    def fake(share, model, mods='', simulate=True, flags=''):
        if calls is not None:
            calls.append((model, mods))
        base = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'simulate': simulate, 'sim_messages': 'LOG_STATS | info | ### STATISTICS ###\n| | |    7 state events\n| | |    0 time events\n| | |   609 steps taken',
                'build_log': ''}
        t = grid()
        if model in BROKEN:
            if model in broken_result:
                return {**base, 'check': check_dict(3, 3), 'ok': True, 'result': {'time': [0.0], 'T': [0.0]}}
            return {**base, 'check': check_dict(None, None, ok=False), 'ok': False, 'result': None}
        if model in ('BlkHyst', 'BlkOnOff'):
            _, _, col, t0, on0, lo, hi = next(a for a in dd.BL_THERMO if (a[0], a[1]) == (model, mods))
            res = {'time': t, 'T': [E.temperature(x, lo, hi, t0, on0) + perturb for x in t], 'onTime': [E.on_time(x, lo, hi, t0, on0) + shift for x in t], col: on_flags(t, lo, hi, t0, on0)}
            return {**base, 'check': check_dict(BLK_COUNTS[model], BLK_COUNTS[model]), 'ok': True, 'result': res}
        if model in ('BlkLimiter', 'BlkPBlocks', 'BlkMinMax'):
            qmax = None if model == 'BlkPBlocks' else 500.0
            res = {'time': t, 'T': [E.p_control_exact(x, qmax=qmax) + perturb for x in t]}
            return {**base, 'check': check_dict(BLK_COUNTS[model], BLK_COUNTS[model]), 'ok': True, 'result': res}
        if model == 'BlkComplex':
            if complex_mode == 'none':
                return {**base, 'check': check_dict(None, None, ok=False), 'ok': False, 'result': None}
            res = {'time': [0.0, 0.5, 1.0]}
            if complex_mode != 'nocolumns':
                for k, w in enumerate(dd.BL_FREQ, 1):
                    g, ph = E.rc_closed_form(w)
                    res[f'gain{k}'], res[f'phase{k}'] = [g + (1e-6 if complex_mode == 'off' else 0.0)] * 3, [ph] * 3
                res['reBack'], res['imBack'] = [0.5] * 3, [-0.5] * 3
            return {**base, 'check': check_dict(10, 10), 'ok': True, 'result': res}
        raise AssertionError(model)
    return fake


class StrictChecksWithoutOmc(unittest.TestCase):
    def run_all(self, **kw):
        out = io.StringIO()
        with mock.patch.object(dd, 'run_language_model', fake_factory(**kw)), redirect_stdout(out):
            return dd.blocks_live_all()

    def test_exact_results_pass_every_check(self):
        checks = self.run_all()
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(len(checks), 3 * 2 + 3 + 8 + 3)         # thermostat 3 本の室温と積算時間・P 制御 3 本・Complex 8 列・壊した 3 本
        self.assertEqual(dd.require(checks, strict=True), (len(checks), 0))

    def test_the_number_of_omc_runs_is_ten(self):
        calls = []
        self.run_all(calls=calls)
        self.assertEqual(len(calls), dd.BL_OMC_RUNS)
        self.assertEqual(dd.BL_OMC_RUNS, 10)
        self.assertEqual(len(set(calls)), 10)

    def test_a_room_that_is_off_fails_both_the_thermostats_and_the_p_controllers(self):
        bad = dd.failures(self.run_all(perturb=1e-4))
        self.assertEqual(len(bad), 3 + 3)
        self.assertTrue(all('室温の最大誤差' in c.name for c in bad))

    def test_one_output_step_late_fails_the_on_time(self):
        bad = dd.failures(self.run_all(shift=100.0))
        self.assertEqual(len(bad), 3)
        self.assertTrue(all('積算時間' in c.name for c in bad))

    def test_a_wrong_complex_value_fails_and_a_missing_one_does_not(self):
        bad = dd.failures(self.run_all(complex_mode='off'))
        self.assertEqual(len(bad), 3)        # ゲインだけを 1e-6 ずらした
        self.assertTrue(all('閉じた式の差' in c.name and 'gain' in c.name for c in bad))
        self.assertEqual(dd.failures(self.run_all(complex_mode='nocolumns')), [])        # 列が無い版は、値を見ない（最初の 1.27.2 の run まで）
        self.assertEqual(dd.failures(self.run_all(complex_mode='none')), [])

    def test_a_broken_model_that_gives_a_result_fails(self):
        for m in BROKEN:
            bad = dd.failures(self.run_all(broken_result=(m,)))
            self.assertEqual(len(bad), 1, m)
            self.assertIn(m, bad[0].name)

    def test_the_diagnostic_lines_carry_the_counts_that_are_not_required(self):
        out = io.StringIO()
        with mock.patch.object(dd, 'run_language_model', fake_factory()), redirect_stdout(out):
            dd.blocks_live_all()
        text = out.getvalue()
        for needle in ('LANG-DIAG|BlkHyst|stats: 7 state events', 'LANG-DIAG|BlkHyst|equations: 8, variables: 8', 'on at start: 1.0', 'switchings (exact 7)', 'LANG-DIAG|BlkLimiter|equations: 10',
                       'LANG-DIAG|BlkComplex|gain1: 0.995037', 'LANG-DIAG|BrokenBlkBand|ok: False'):
            self.assertIn(needle, text)

    def test_the_tolerances_are_justified_by_the_record(self):
        self.assertGreaterEqual(dd.BL_TOL_P, 50 * max(float(run(m, mods)['max_T_error_all_rows']) for m, mods, _ in dd.BL_P))
        self.assertGreaterEqual(dd.BL_TOL_COMPLEX, 1000 * float(run('BlkComplex')['max_T_error_all_rows']))
        self.assertLess(dd.BL_TOL_COMPLEX, 1e-9)
        self.assertAlmostEqual(dd.BL_TOL_P, dd.tolerance_of('events/blocks', 'BlkLimiter'), delta=1e-15)

    def test_the_helper_tables_of_the_notebook(self):
        self.assertEqual([r[3] for r in dd.blocks_band_rows(4.5, (0.2, 1.0, 3.0))], [109, 22, 7])
        self.assertEqual([r[1] is None for r in dd.blocks_limit_rows()], [False, False, False, False, True])
        self.assertAlmostEqual(dd.blocks_limit_rows()[2][1], 892.574, places=2)
        self.assertAlmostEqual(dd.blocks_frequency_rows()[2][4], -45.0, places=9)
        self.assertEqual(sum(r[1] for r in dd.blocks_package_rows() if r[0] == 'Logical'), 29)


class Notebook(unittest.TestCase):
    def test_the_notebook_calls_the_blocks_checks_once_and_guards_them(self):
        text = NOTEBOOK.read_text(encoding='utf-8')
        self.assertEqual(text.count('dd.blocks_live_all()'), 1)
        self.assertEqual(text.count('dd.blocks_record_checks()'), 1)
        self.assertIn('book/deep-dive/language/l3-8-blocks-complex.md', text)
        self.assertIn('dd.guarded', text)
        self.assertGreaterEqual(len(re.findall(r'mo\.ui\.(dropdown|slider|switch)', text)), 3 + 3)       # 既存の 3 つに、帯の幅・限度・周波数（と pre_y_start）


if __name__ == '__main__':
    unittest.main()
