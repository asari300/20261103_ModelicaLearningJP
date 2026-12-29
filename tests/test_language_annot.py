"""Modelica 言語と道具の掘り下げ資料 annot（L1-4 annotation は何を決めるか、L2-5 単位と displayUnit、S266）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- 厳密な量（部屋の室温・熱損失、単位の型の部屋の室温（K）と、22 を K と読んだ罠の値）が、数値積分と食い違わないこと。.mo の定数が Python の定数と同じこと。
  「注記だけが違う」モデルの式が文字どおり同じであること
- 記録（data/language-annot/、手元の omc 1.28.0-dev.beta.2）が、厳密な量と合うこと。列が消えるか・-override が効くか・experiment の既定・旗と uses の警告・単位の警告は
  版で変わるので、厳密な量としては照合せず、記録とページが同じであることだけを見る（ページの数字は記録から写す）
- ページの数字・診断の鍵の語・主張を 1 つずつ。「確かめる問い」の形と解答の数字の再計算
- ノートの STRICT の照合（_dd_language.annot_live_*）を、omc なしで（代役の結果で）動かす。必須は、式と変数の数、状態 T の厳密解との差、同じ式のモデルどうしの差、
  構文の誤りが結果を出さないことだけ。それ以外は落ちない。omc_run の defaults=True が、今までの呼び出しの simulate の文を変えないこと
omc を動かすのは src/Modelica/language-experiments/annot/refresh_language_annot.py と、ノート src/marimo/dd_language_units.py だけ。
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
import annot as A  # noqa: E402
import omc_run as O  # noqa: E402
import _dd_language as dd  # noqa: E402
import test_deep_dive_shape as S  # noqa: E402

DATA = ROOT / 'data/language-annot'
MO = ROOT / 'src/Modelica/language-experiments/annot'
PAGES = ROOT / 'book/deep-dive/language'
P4 = PAGES / 'l1-4-annotations.md'
P5 = PAGES / 'l2-5-units-displayunit.md'
EXERCISES = PAGES / 'exercises/annot.md'
NOTEBOOK = ROOT / 'src/marimo/dd_language_units.py'


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def page(p):
    return p.read_text(encoding='utf-8')


def mo(name):
    return (MO / f'{name}.mo').read_text(encoding='utf-8')


COUNTS = {(r['model'], r['flags']): r for r in rows('counts.csv')}
ACC = {r['model']: r for r in rows('accuracy.csv')}
HIDE = {(r['model'], r['flags']): r for r in rows('hide.csv')}
EXPERIMENT = {(r['model'], r['case']): r for r in rows('experiment.csv')}
OVERRIDE = {r['model']: r for r in rows('override.csv')}
FLAGS = {r['model']: r for r in rows('flags.csv')}
UNITS = {r['model']: r for r in rows('units.csv')}
DIAG = json.loads((DATA / 'diag.json').read_text(encoding='utf-8'))
ROOM = ['AnnotEval', 'AnnotFlags', 'AnnotHide', 'AnnotNoExp', 'AnnotPlain', 'AnnotRich', 'AnnotUsesNone', 'AnnotUsesOld', 'AnnotVendor']
UNIT_MODELS = ['UnitRoomPlain', 'UnitRoomDegC', 'UnitRoomDegF', 'UnitTrapWrong', 'UnitTrapRight']
CHECK_MODELS = ['UnitBadOff', 'UnitCheckBad', 'UnitCheckDot', 'UnitCheckGood', 'UnitCheckString', 'UnitCheckTrap']
MODELS = sorted(ROOM + UNIT_MODELS + CHECK_MODELS + ['BrokenAnnot'])
DOC_MODELS = ['BrokenDoc', 'DocPkg', 'DocRoom']          # L3-4（S273）。CI の 1.27.2 の run には無い（run 52495073518 のあとに足した）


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
    def test_every_model_file_is_listed_and_uses_msl_410_only(self):
        files = sorted(p.stem for p in MO.glob('*.mo'))
        self.assertEqual(files, sorted(MODELS + DOC_MODELS))
        for name in files:
            text = mo(name)
            version = {'AnnotUsesOld': '3.2.3', 'AnnotUsesNone': '9.9.9'}.get(name, '4.1.0')
            self.assertIn(f'uses(Modelica(version = "{version}"))', text, name)
            self.assertNotIn('Modelica.', text.replace('uses(Modelica(', ''), name)         # MSL の部品を使わない（07 章の見張りの外）
            self.assertNotIn('Modelica.Units', text, name)

    def test_the_models_that_differ_only_by_annotations_have_the_same_equations_and_parameters(self):
        base = A.equation_section('AnnotPlain')
        self.assertIn('C * der(T) = Q - Qloss;', base)
        self.assertIn('Qloss = G * (T - Tout);', base)
        for name in ROOM:
            self.assertEqual(A.equation_section(name), base, name)
            for p in ('C = 2e5', 'G = 50', 'Tout = 0', 'Q = 500'):
                self.assertRegex(mo(name), rf'parameter Real {p}\b', (name, p))
            self.assertIn('Real T(start = 0, fixed = true)', mo(name), name)

    def test_each_annotation_is_where_the_page_says(self):
        for name in ROOM:
            text = mo(name)
            self.assertEqual('HideResult' in text, name == 'AnnotHide', name)
            self.assertEqual('Evaluate' in text, name == 'AnnotEval', name)
            self.assertEqual('__OpenModelica_simulationFlags' in text, name == 'AnnotFlags', name)
            self.assertEqual('__Acme' in text, name == 'AnnotVendor', name)
            self.assertEqual('experiment(' in text, name != 'AnnotNoExp', name)
        self.assertIn('Real Qloss "Heat lost to the outside (W)" annotation(HideResult = true);', mo('AnnotHide'))
        self.assertIn('parameter Real Q = 500 "Heater power (W)" annotation(Evaluate = true);', mo('AnnotEval'))
        self.assertIn('__OpenModelica_simulationFlags(lv = "LOG_STATS", s = "euler")', mo('AnnotFlags'))
        rich = mo('AnnotRich')
        for key in ('Documentation(', 'Icon(', 'Placement(', 'Dialog(', 'choices('):
            self.assertIn(key, rich, key)
        self.assertIn('StopTime = ,', mo('BrokenAnnot'))
        for name in ROOM:
            if name != 'AnnotNoExp':
                self.assertIn('experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200)', mo(name), name)

    def test_the_constants_of_the_python_module_are_those_of_the_models(self):
        text = mo('AnnotPlain')
        for name, value in (('C', A.C), ('G', A.G), ('Tout', A.TOUT), ('Q', A.Q)):
            self.assertEqual(float(re.search(rf'parameter Real {name} = ([\d.e+-]+)', text).group(1)), value, name)
        self.assertEqual((A.STOP, A.INTERVAL, A.TOLERANCE), (20000.0, 200.0, 1e-10))
        text = mo('UnitRoomPlain')
        for name, value in (('C', A.UC), ('G', A.UG), ('Kp', A.KP), ('Tout', A.UTOUT), ('Tset', A.TSET_K)):
            self.assertEqual(float(re.search(rf'parameter \w+ {name} = ([\d.e+-]+)', text).group(1)), value, name)
        self.assertEqual(float(re.search(r'Temperature T\(start = ([\d.]+)', text).group(1)), A.UT0)
        self.assertIn('experiment(StartTime = 0, StopTime = 2000, Tolerance = 1e-10, Interval = 20)', text)
        self.assertEqual((A.USTOP, A.UINTERVAL), (2000.0, 20.0))
        self.assertEqual(float(re.search(r'Tset = ([\d.]+) "Set point: 22', mo('UnitTrapWrong')).group(1)), A.TSET_WRONG)
        self.assertIn('Tset = 22 + 273.15', mo('UnitTrapRight'))

    def test_the_unit_models_have_the_same_equations_and_differ_where_the_page_says(self):
        base = A.equation_section('UnitRoomPlain')
        self.assertIn('Q = Kp * (Tset - T);', base)
        for name in UNIT_MODELS + ['UnitCheckGood', 'UnitCheckTrap']:
            self.assertEqual(A.equation_section(name), base, name)
        self.assertIn('type Temperature = Real(unit = "K");', mo('UnitRoomPlain'))
        self.assertIn('Real(unit = "K", displayUnit = "degC", quantity = "ThermodynamicTemperature", min = 0)', mo('UnitRoomDegC'))
        self.assertIn('Real(unit = "K", displayUnit = "degF", quantity = "ThermodynamicTemperature", min = 0)', mo('UnitRoomDegF'))
        self.assertEqual(A.equation_section('UnitCheckBad'), base.replace('Q = Kp * (Tset - T);', 'Q = Kp * (Tset - T) + Tset;'))
        self.assertEqual(A.equation_section('UnitBadOff'), A.equation_section('UnitCheckBad'))
        for name in CHECK_MODELS:
            self.assertEqual('__OpenModelica_commandLineOptions = "--unitChecking"' in mo(name), name != 'UnitBadOff', name)
        self.assertIn('unit = "W/(m2.K)"', mo('UnitCheckDot'))
        self.assertIn('unit = "W/(m2K)"', mo('UnitCheckString'))
        self.assertEqual(A.equation_section('UnitCheckDot'), A.equation_section('UnitCheckString'))


class ExactSolutions(unittest.TestCase):
    def test_the_room_follows_the_ode_and_the_loss_is_g_times_the_difference(self):
        for q in (500.0, 1000.0):
            for t in (0.0, 5000.0, 20000.0):
                y = rk4(lambda _t, T: (q - A.G * (T - A.TOUT)) / A.C, 0.0, 0.0, t, 4000)
                self.assertAlmostEqual(y, A.room_exact(t, q), places=9)
        self.assertAlmostEqual(A.qloss_exact(5000.0), 50 * A.room_exact(5000.0), places=12)
        self.assertAlmostEqual(A.qloss_exact(1e9), 500.0, places=6)         # 平衡では損失がヒーターの出力に等しい
        self.assertAlmostEqual(A.room_exact(20000.0, 2000.0) / A.room_exact(20000.0, 1000.0), 2.0, places=12)

    def test_the_unit_room_follows_the_ode(self):
        for tset in (A.TSET_K, A.TSET_WRONG, 297.15):
            for t in (0.0, 200.0, 2000.0):
                f = lambda _t, T, s=tset: (A.KP * (s - T) + A.UG * (A.UTOUT - T)) / A.UC       # noqa: E731
                self.assertAlmostEqual(rk4(f, A.UT0, 0.0, t, 4000), A.unit_room_exact(t, tset), places=8)
        self.assertAlmostEqual(A.unit_tau(), 190.476, places=3)
        self.assertAlmostEqual(A.unit_inf(A.TSET_K), 294.1024, places=4)
        self.assertAlmostEqual(A.unit_inf(A.TSET_WRONG), 33.9595, places=4)
        self.assertAlmostEqual(A.TSET_K - A.ZERO_C, 22.0, places=12)

    def test_the_trap_cools_the_room_with_a_large_negative_heater_power(self):
        self.assertLess(A.unit_q_exact(2000.0, A.TSET_WRONG), -11000.0)
        self.assertGreater(A.unit_q_exact(2000.0, A.TSET_K), 0.0)
        self.assertAlmostEqual(A.to_celsius(A.unit_room_exact(2000.0, A.TSET_WRONG)), -239.18, places=2)
        self.assertGreater(A.unit_room_exact(2000.0, A.TSET_K) - A.unit_room_exact(2000.0, A.TSET_WRONG), 260.0)

    def test_the_parser_reads_the_options_record_and_the_quoted_flags(self):
        s = r"startTime = 0.0, stopTime = 2e4, numberOfIntervals = 100, tolerance = 1e-10, method = 'dassl', fileNamePrefix = 'run', options = '', outputFormat = 'csv', variableFilter = '.*', cflags = '', simflags = '-lv=\\'LOG_STATS\\' -s=\\'euler\\''"
        o = A.parse_options(s)
        self.assertEqual((o['stopTime'], o['numberOfIntervals'], o['tolerance'], o['method']), ('2e4', '100', '1e-10', 'dassl'))
        self.assertEqual(o['simflags'], "-lv='LOG_STATS' -s='euler'")
        self.assertEqual(A.parse_options("stopTime = 1.0, simflags = ''")['simflags'], '')

    def test_max_difference_refuses_results_of_different_lengths(self):
        with self.assertRaises(ValueError):
            A.max_difference({'time': [0.0], 'T': [0.0]}, {'time': [0.0, 1.0], 'T': [0.0, 0.0]})
        self.assertEqual(A.max_difference({'time': [0, 1], 'T': [1.0, 2.0]}, {'time': [0, 1], 'T': [1.0, 2.5]}), 0.5)


class Record(unittest.TestCase):
    def test_the_record_agrees_with_the_exact_quantities(self):
        checks = dd.annot_record_checks()
        self.assertGreaterEqual(len(checks), 60)
        self.assertEqual(dd.failures(checks), [])

    def test_every_good_model_is_a_finished_run_and_the_counts_are_the_page_counts(self):
        for name in ROOM + UNIT_MODELS + CHECK_MODELS:
            r = COUNTS[(name, '')]
            self.assertEqual((r['ok'], r['has_result']), ('True', 'True'), name)
            want = '3' if name in ('UnitCheckDot', 'UnitCheckString') else '2'
            self.assertEqual((r['equations'], r['variables']), (want, want), name)
        self.assertEqual(COUNTS[('AnnotHide', '-ignoreHideResult')]['has_result'], 'True')

    def test_the_room_models_have_the_same_error_and_the_page_value(self):
        for name in ('AnnotPlain', 'AnnotRich', 'AnnotHide', 'AnnotEval', 'AnnotNoExp', 'AnnotVendor', 'AnnotUsesOld', 'AnnotUsesNone'):
            self.assertAlmostEqual(float(ACC[name]['max_T_error_all_rows']), 4.8e-9, delta=1e-10, msg=name)
            self.assertAlmostEqual(float(ACC[name]['T_last']), A.room_exact(A.STOP), places=6)
        self.assertEqual(len({ACC[n]['max_T_error_all_rows'] for n in ('AnnotPlain', 'AnnotRich', 'AnnotHide', 'AnnotEval')}), 1)
        for key, r in HIDE.items():
            self.assertEqual(float(r['max_T_difference_vs_AnnotPlain']), 0.0, key)       # 全部の行で 0（同じ数字）

    def test_only_hideresult_removes_a_column_and_the_flag_brings_it_back(self):
        for (name, flags), r in HIDE.items():
            self.assertEqual(r['has_Qloss'], 'False' if (name, flags) == ('AnnotHide', '') else 'True', (name, flags))
        self.assertEqual(COUNTS[('AnnotHide', '')]['columns'], 'time T der(T)')
        for name in ('AnnotPlain', 'AnnotRich', 'AnnotEval', 'AnnotNoExp', 'AnnotVendor', 'AnnotFlags', 'AnnotUsesOld', 'AnnotUsesNone'):
            self.assertEqual(COUNTS[(name, '')]['columns'], 'time T der(T) Qloss', name)

    def test_experiment_is_the_default_of_simulate_and_an_argument_wins(self):
        a = EXPERIMENT[('AnnotPlain', '引数なし')]
        self.assertEqual((a['stopTime'], a['numberOfIntervals'], a['tolerance'], float(a['last_time'])), ('2e4', '100', '1e-10', 20000.0))
        b = EXPERIMENT[('AnnotPlain', 'stopTime だけ 10000')]
        self.assertEqual((b['stopTime'], b['numberOfIntervals'], b['tolerance'], float(b['last_time'])), ('1e4', '100', '1e-10', 10000.0))
        c = EXPERIMENT[('AnnotPlain', 'tolerance だけ 1e-6')]
        self.assertEqual((c['stopTime'], c['numberOfIntervals'], c['tolerance'], float(c['last_time'])), ('2e4', '100', '1e-6', 20000.0))
        d = EXPERIMENT[('AnnotNoExp', '引数なし')]
        self.assertEqual((d['stopTime'], d['numberOfIntervals'], d['tolerance'], float(d['last_time'])), ('1.0', '500', '1e-6', 1.0))
        self.assertEqual(A.NOEXP_STOP, 1.0)
        self.assertEqual((A.NOEXP_INTERVALS, A.NOEXP_TOLERANCE), (500, 1e-6))

    def test_evaluate_true_blocks_override_and_the_plain_parameter_does_not(self):
        p, e = OVERRIDE['AnnotPlain'], OVERRIDE['AnnotEval']
        self.assertEqual((p['warned_not_possible'], e['warned_not_possible']), ('False', 'True'))
        self.assertAlmostEqual(float(p['T_last']), A.room_exact(A.STOP, 1000.0), places=6)
        self.assertAlmostEqual(float(e['T_last']), A.room_exact(A.STOP, 500.0), places=6)
        self.assertIn('It is not possible to override the following quantity: Q', DIAG['AnnotEval+override']['sim_messages'])
        self.assertIn('structural, final, protected or evaluated', DIAG['AnnotEval+override']['sim_messages'])

    def test_the_simulation_flags_annotation_reaches_the_run_and_changes_the_numbers(self):
        f, p = FLAGS['AnnotFlags'], FLAGS['AnnotPlain']
        self.assertEqual((f['simflags'], f['statistics_in_messages']), ("-lv='LOG_STATS' -s='euler'", 'True'))
        self.assertEqual((p['simflags'], p['statistics_in_messages']), ('', 'False'))
        self.assertAlmostEqual(float(f['max_T_error_all_rows']), 0.094, delta=0.0005)
        self.assertGreater(float(f['max_T_error_all_rows']), 1e6 * float(p['max_T_error_all_rows']))
        self.assertAlmostEqual(float(ACC['AnnotFlags']['T_last']), 9.94079, places=4)

    def test_uses_with_another_version_warns_and_changes_no_result(self):
        old, none = DIAG['AnnotUsesOld']['diag'], DIAG['AnnotUsesNone']['diag']
        for key in ('Warning:', 'requested package Modelica of version 3.2.3', 'Modelica 4.1.0 is used instead', 'conversion script'):
            self.assertIn(key, old, key)
        for key in ('Warning:', 'version 9.9.9', 'already loaded with version 4.1.0', 'not loaded'):
            self.assertIn(key, none, key)
        self.assertEqual(ACC['AnnotUsesOld']['max_T_error_all_rows'], ACC['AnnotPlain']['max_T_error_all_rows'])
        self.assertEqual(ACC['AnnotUsesNone']['max_T_error_all_rows'], ACC['AnnotPlain']['max_T_error_all_rows'])
        self.assertEqual(DIAG['AnnotUsesOld']['stages']['load'], old)           # 警告は読み込みの段で出た

    def test_the_vendor_annotation_is_silent(self):
        self.assertEqual(ACC['AnnotVendor']['max_T_error_all_rows'], ACC['AnnotPlain']['max_T_error_all_rows'])
        self.assertEqual(float(HIDE[('AnnotVendor', '')]['max_T_difference_vs_AnnotPlain']), 0.0)

    def test_the_broken_annotation_gives_no_result_and_says_its_key_words(self):
        d = DIAG['BrokenAnnot']
        self.assertEqual((d['ok'], d['produced_result']), (False, False))
        self.assertIn('No viable alternative near token', d['diag'])
        self.assertIn('Class BrokenAnnot not found', d['diag'])
        self.assertIn('BrokenAnnot.mo:13:42', d['diag'])
        self.assertEqual(mo('BrokenAnnot').splitlines()[12].index('StopTime = ,') + 1, 31)           # 13 行目。診断の列 42 は、コンマの位置
        self.assertEqual(mo('BrokenAnnot').splitlines()[12].index(',', mo('BrokenAnnot').splitlines()[12].index('StopTime = ,') + 11) + 1, 42)
        self.assertEqual(COUNTS[('BrokenAnnot', '')]['has_result'], 'False')

    def test_displayunit_changes_no_result_and_the_trap_is_the_exact_value(self):
        for m in ('UnitRoomDegC', 'UnitRoomDegF', 'UnitTrapRight'):
            self.assertEqual(float(UNITS[m]['max_T_difference_vs_UnitRoomPlain']), 0.0, m)
            self.assertEqual(UNITS[m]['T_last'], UNITS['UnitRoomPlain']['T_last'], m)
        self.assertAlmostEqual(float(UNITS['UnitRoomPlain']['T_last']), 294.1018, places=4)
        self.assertAlmostEqual(float(UNITS['UnitRoomPlain']['max_T_error_all_rows']), 1.4e-7, delta=5e-9)
        self.assertAlmostEqual(float(UNITS['UnitTrapWrong']['T_last']), 33.966, places=3)
        self.assertAlmostEqual(float(UNITS['UnitTrapWrong']['max_T_difference_vs_UnitRoomPlain']), 260.136, places=3)
        self.assertGreater(float(UNITS['UnitRoomPlain']['max_T_error_all_rows']), 1e-7)       # Tolerance の 1000 倍（1e-7）では足りない型の値。許容は 1e-5
        self.assertLess(max(float(r['max_T_error_all_rows']) for r in UNITS.values() if r['max_T_error_all_rows']), dd.ANNOT_UNIT_TOL / 10)

    def test_the_unit_warning_is_on_the_bad_equation_only_and_the_stages_are_what_the_page_says(self):
        warned = {m for m, r in UNITS.items() if r['inconsistent_warning'] == 'True'}
        self.assertEqual(warned, {'UnitCheckBad', 'UnitBadOff'})
        for m in ('UnitCheckBad', 'UnitBadOff'):
            self.assertEqual(UNITS[m]['warnings'], '2', m)
            d = DIAG[m]
            self.assertIn('Check of', d['check_text'])
            self.assertIn('with 2 warning(s)', d['check_text'])
            self.assertIn('INCONSISTENT due to specified unit information: Q = Kp*(Tset - T) + Tset', d['diag'])
            self.assertIn('sub-expression "Kp*(Tset - T)" has unit "W"', d['diag'])
            self.assertIn('sub-expression "Tset" has unit "K"', d['diag'])
            self.assertIn('INCONSISTENT', d['stages']['check'])
            self.assertEqual((d['equations'], d['variables'], d['produced_result']), (2, 2, True))
        self.assertIn('INCONSISTENT', DIAG['UnitCheckBad']['stages']['sim'])          # 注記を付けると、simulate の段でも警告が出た
        self.assertEqual(DIAG['UnitBadOff']['stages']['sim'], '')                       # 付けないと、検査（checkModel）の段だけ
        for m in ('UnitCheckString', 'UnitCheckTrap'):
            self.assertEqual(DIAG[m]['diag'], '', m)

    def test_no_absolute_paths_or_build_paths_in_the_record(self):
        for p in DATA.iterdir():
            text = p.read_text(encoding='utf-8')
            self.assertNotRegex(text, r'/home/|/tmp/|/var/lib|jenkins', p.name)
        self.assertEqual(json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))['omc'], 'v1.28.0-dev.beta.2+cmake')


CI = ROOT / 'data/language-ci-1272/diag_run52495073518.csv'


def ci_lines():
    out = {}
    with CI.open(newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            out.setdefault(r['model'], []).append(r['text'])
    return out


class CiTranscript(unittest.TestCase):
    """CI の omc 1.27.2 の run 52495073518 の写しを、ページが 1.27.2 について言うことと突き合わせる（全部の行から数える）。"""

    @classmethod
    def setUpClass(cls):
        cls.ci = ci_lines()

    def test_the_transcript_has_the_labels_and_no_private_text(self):
        self.assertEqual(sorted(k for k in self.ci if '+' not in k), MODELS)
        self.assertEqual(sorted(k for k in self.ci if '+' in k), ['AnnotEval+override', 'AnnotPlain+override'])
        text = CI.read_text(encoding='utf-8')
        self.assertNotRegex(text, r'/home/|/runner|runner@|/tmp/|jenkins')
        self.assertTrue(all(lines[0].startswith('omc OpenModelica 1.27.2') for k, lines in self.ci.items() if '+' not in k))

    def test_the_columns_are_the_columns_of_the_local_record(self):
        for m in MODELS:
            if m == 'BrokenAnnot':
                continue
            cols = [t for t in self.ci[m] if t.startswith('columns:')][0].removeprefix('columns: ').split(', ')
            want = COUNTS[(m, '')]['columns'].split()
            self.assertEqual(cols, want, m)
        self.assertNotIn('Qloss', [t for t in self.ci['AnnotHide'] if t.startswith('columns:')][0])
        self.assertIn('HideResult: Qloss column in AnnotPlain True, in AnnotHide False', self.ci['AnnotHide'])
        self.assertIn('-ignoreHideResult: Qloss column True', self.ci['AnnotHide'])

    def test_the_defaults_and_the_override_are_those_of_the_page(self):
        plain = self.ci['AnnotPlain']
        for want in ('defaults: AnnotPlain no arguments: stopTime 2e4, numberOfIntervals 100, tolerance 1e-10, last time 20000.0',
                     "defaults: AnnotPlain {'stop_time': 10000.0}: stopTime 1e4, numberOfIntervals 100, tolerance 1e-10, last time 10000.0",
                     "defaults: AnnotPlain {'tolerance': 1e-06}: stopTime 2e4, numberOfIntervals 100, tolerance 1e-6, last time 20000.0"):
            self.assertIn(want, plain)
        self.assertIn('defaults: AnnotNoExp no arguments: stopTime 1.0, numberOfIntervals 500, tolerance 1e-6, last time 1.0', self.ci['AnnotNoExp'])
        warn = self.ci['AnnotEval+override'][0]
        self.assertIn('It is not possible to override the following quantity: Q', warn)
        self.assertNotIn('not possible', self.ci['AnnotPlain+override'][0])

    def test_the_flag_the_vendor_and_the_uses_lines(self):
        flags = ' '.join(self.ci['AnnotFlags'])
        self.assertIn('T max error 9.394e-02', flags)
        self.assertRegex(flags, r"simflags = '-lv=.{1,3}LOG_STATS.{1,3} -s=.{1,3}euler")
        self.assertIn('statistics in messages: True', self.ci['AnnotFlags'])
        self.assertAlmostEqual(0.09394, dd.ANNOT_EULER_ERROR, delta=dd.ANNOT_EULER_TOL)
        for m in ('AnnotVendor', 'AnnotUsesOld', 'AnnotUsesNone'):
            self.assertTrue(any(t.startswith('T max error 4.759e-09') for t in self.ci[m]), m)
        self.assertEqual([t for t in self.ci['AnnotVendor'] if 'Warning' in t], [])
        self.assertTrue(any('requested package Modelica of version 3.2.3' in t for t in self.ci['AnnotUsesOld']))
        self.assertTrue(any('version 9.9.9, but this package was already loaded with version 4.1.0' in t for t in self.ci['AnnotUsesNone']))

    def test_the_unit_warning_is_three_pairs_on_the_bad_equation_and_none_elsewhere(self):
        for m in ('UnitCheckBad', 'UnitBadOff'):
            lines = self.ci[m]
            self.assertEqual(sum(t.count('INCONSISTENT') for t in lines), 3, m)
            self.assertEqual(sum(t.count('Warning:') for t in lines), 6, m)
            self.assertTrue(all('Kp * (Tset - T)' in t for t in lines if 'INCONSISTENT' in t))      # 手元は `Kp*(Tset - T)`
            self.assertIn('- sub-expression "Kp * (Tset - T)" has unit "W"', lines)
            self.assertIn('- sub-expression "Tset" has unit "K"', lines)
        self.assertIn("unit warning: True, stages: ['check', 'sim'], warnings: 6", self.ci['UnitCheckBad'])
        self.assertIn("unit warning: True, stages: ['check'], warnings: 6", self.ci['UnitBadOff'])
        for m in ('UnitCheckGood', 'UnitCheckTrap', 'UnitCheckDot', 'UnitCheckString'):
            self.assertIn('unit warning: False, stages: [], warnings: 0', self.ci[m], m)
        self.assertEqual(DIAG['UnitCheckBad']['diag'].count('Warning:'), 2)             # 手元の版は 1 組

    def test_the_equation_counts_and_the_broken_model(self):
        for m in MODELS:
            if m == 'BrokenAnnot':
                continue
            want = COUNTS[(m, '')]['equations']
            self.assertTrue(any(t.startswith(f'Class {m} has {want} equation(s) and {want} variable(s).') for t in self.ci[m]), m)
        broken = ' '.join(self.ci['BrokenAnnot'])
        self.assertIn('BrokenAnnot.mo:13:42-13:43:writable] Error: No viable alternative near token: ,', broken)
        self.assertIn('Class BrokenAnnot not found in scope <top>.', broken)
        self.assertNotIn('columns:', broken)


class OmcRunDefaults(unittest.TestCase):
    """src/Python/language/omc_run.py の defaults=True（S266）は、今までの呼び出しの simulate の文を変えない。"""

    def sim(self, **args):
        return {'share': 'annot', 'simulate': True, 'args': {'stopTime': args.get('stop'), 'tolerance': args.get('tol'), 'numberOfIntervals': args.get('n'),
                                                           **({'method': '"dassl"'} if args.get('method', True) else {})}, 'flags': args.get('flags', '')}

    def simulate_line(self, **args):
        text = O._mos('AnnotPlain', 'AnnotPlain', '', '/x', self.sim(**args))
        return next(l for l in text.splitlines() if l.startswith('simulate('))

    def test_an_explicit_call_gives_the_same_line_as_before(self):
        self.assertEqual(self.simulate_line(stop=20000.0, tol=1e-10, n=100),
                         'simulate(AnnotPlain, stopTime=20000.0, tolerance=1e-10, numberOfIntervals=100, method="dassl", outputFormat="csv", fileNamePrefix="run");')
        self.assertEqual(self.simulate_line(stop=1.0, tol=1e-6, n=5, flags='-lv=LOG_STATS'),
                         'simulate(AnnotPlain, stopTime=1.0, tolerance=1e-06, numberOfIntervals=5, method="dassl", outputFormat="csv", fileNamePrefix="run", simflags="-lv=LOG_STATS");')

    def test_a_none_argument_is_left_out_and_nothing_at_all_gives_a_bare_call(self):
        self.assertEqual(self.simulate_line(stop=10000.0, method=False), 'simulate(AnnotPlain, stopTime=10000.0, outputFormat="csv", fileNamePrefix="run");')
        self.assertEqual(self.simulate_line(method=False), 'simulate(AnnotPlain, outputFormat="csv", fileNamePrefix="run");')

    def test_the_old_check_still_refuses_missing_arguments_unless_defaults_is_asked_for(self):
        with mock.patch.object(O, 'omc_path', return_value='/nonexistent/omc'):
            with self.assertRaises(ValueError):
                O.run_language_model('annot', 'AnnotPlain', omc='/nonexistent/omc')
            with self.assertRaises(FileNotFoundError):                 # defaults=True は検査を通り、omc が無いことで止まる（omc は動かない）
                O.run_language_model('annot', 'AnnotPlain', omc='/nonexistent/omc', defaults=True, method=None, stop_time=None, tolerance=None, intervals=None)


class PagesAndClaims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p4, cls.p5 = page(P4), page(P5)

    def test_the_length_is_within_the_range_and_the_sources_are_cited(self):
        for text in (self.p4, self.p5):
            self.assertTrue(2500 <= S.prose_chars(text) <= 4000, S.prose_chars(text))          # S281: 3900 から、repo の上限 4000 へ
        for n in (1212, 1215, 1216):
            self.assertIn(f'[{n}]', self.p4)
        for n in (1213, 1214, 1215):
            self.assertIn(f'[{n}]', self.p5)

    def test_the_version_is_stated_and_the_run_number_is_only_in_the_sources(self):
        for text in (self.p4, self.p5):
            body, _, sources = text.partition('## 出典')
            self.assertNotIn('1.27.2 では未実行', text)                 # S273: CI の run で動いた
            self.assertIn('1.28.0-dev.beta.2', text)
            self.assertNotRegex(body, r'run\s*\d{6,}|\b5\d{10}\b')
            self.assertIn('run 52495073518', sources)
            self.assertIn('diag_run52495073518.csv', sources)
            self.assertIn('CI の omc 1.27.2', body)
            self.assertNotIn('1.27.2 で実行した', text)

    def test_the_l14_numbers_of_the_page_are_the_record(self):
        for s in ('式 2 本・変数 2 個', '室温の最大誤差（全部の行）は 4.8e-9', '`AnnotPlain` との最大差は手元では全部の行で 0', '終了時刻 20000 s、区間数 100、許容誤差 1e-10',
                  '`stopTime = 10000` だけを渡すと、終了時刻だけが 10000 s になり、区間数 100 と許容誤差はそのまま', '1 s、500 区間、許容誤差 1e-6',
                  '9.933 度', '19.865 度', '最大誤差が 0.094 度', '3.2.3', '9.9.9', '`No viable alternative near token`'):
            self.assertIn(s, self.p4, s)
        self.assertAlmostEqual(float(ACC['AnnotEval']['T_last']), 9.933, places=3)
        self.assertAlmostEqual(float(OVERRIDE['AnnotPlain']['T_last']), 19.865, places=3)

    def test_the_l14_page_names_the_one_effect_of_hideresult_and_the_flag_that_undoes_it(self):
        self.assertIn('変わったのは、`HideResult = true` を付けた `Qloss` の列が結果の csv から消えたことだけです', self.p4)
        self.assertIn('`-ignoreHideResult` を付けて動かすと列は戻りました', self.p4)
        self.assertIn('ignoreSimulationFlagsAnnotation', self.p4)

    def test_the_l14_table_of_three_kinds_lists_the_annotations_of_the_models(self):
        for key in ('`Documentation`・`Icon`・`Placement`・`Dialog`・`choices`', '`HideResult`・`Evaluate`', '`experiment`・`uses`・`__OpenModelica_simulationFlags`・`__OpenModelica_commandLineOptions`'):
            self.assertIn(key, self.p4, key)
        self.assertIn('[L3-4](l3-4-documentation.md)', self.p4)          # S281: L3-4 が出来たので、リンクにした
        self.assertNotIn('準備中', self.p4)

    def test_the_l14_mistakes_are_those_of_the_record(self):
        self.assertIn('`BrokenAnnot`', self.p4)
        self.assertIn('`StopTime = ,`', self.p4)
        self.assertIn('実行時の `-override` が効かなくなります', self.p4)
        self.assertIn('読み込みの順で変わりました', self.p4)          # S281: uses の警告は、読み込みの順で変わる（試験は tests/test_language_annot_audit.py）
        self.assertIn('起きたことは、この 1 組の実行だけです', self.p4)

    def test_the_l25_numbers_of_the_page_are_the_record(self):
        for s in ('式 2 本・変数 2 個', '2000 s 後の室温は 294.1018 K', '厳密解との最大誤差 1.4e-7 K、全部の行', '3 つの結果の最大差は全部の行で 0', '約 190 s', '`Tinf` は 294.10 K',
                  '33.966 K', '-11966 W', '294.10 K です（最後の室温の差は 260 K）', '警告を 1 組出しました', '警告なしでした', '許容 1e-5 K'):
            self.assertIn(s, self.p5, s)
        self.assertAlmostEqual(A.unit_q_exact(2000.0, A.TSET_WRONG), -11966.11, places=2)
        self.assertAlmostEqual(A.unit_inf(A.TSET_WRONG), 33.96, places=2)
        self.assertAlmostEqual(A.unit_tau(), 190.0, delta=1.0)

    def test_the_l25_page_says_what_the_unit_string_grammar_and_the_silent_strings_were(self):
        for s in ('`W/(m2.K)`', '`W/(m2K)`', '`N.m`', '`Nm`', '`J/(kg.K)`', '`J.kg-1.K-1`', '`degC`', '`UnitCheckDot`・`UnitCheckString`', 'どちらも警告なし'):
            self.assertIn(s, self.p5, s)
        self.assertEqual(DIAG['UnitCheckString']['diag'], '')
        self.assertEqual(UNITS['UnitCheckDot']['inconsistent_warning'], 'False')

    def test_the_l25_page_does_not_claim_more_than_the_record_about_the_version(self):
        self.assertNotIn('原因は確かめていません', self.p5)          # S281: 手元の 1.28.0-dev の原因は読んだ。1.27.2 の原因は【未確認】
        self.assertIn('既定は偽', self.p5)
        self.assertIn('【未確認】旗を付けない検査が警告を出す 1.27.2 での原因', self.p5)
        self.assertIn('1.27.2 が同じ警告の組を 3 回出す理由', self.p5)
        self.assertIn('単位の警告は、実行を止めません', self.p5)

    def test_the_links_of_the_pages_point_to_files_that_exist(self):
        for text, base in ((self.p4, P4), (self.p5, P5)):
            for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', text):
                if target.startswith('http'):
                    continue
                self.assertTrue((base.parent / target).resolve().exists(), (base.name, target))
        self.assertEqual(page(ROOT / 'book/chapters/03-language.md').splitlines()[52][:19], '4. `annotation(...)')
        self.assertEqual(page(ROOT / 'book/chapters/03-language.md').splitlines()[33], '## 式の導出と単位の確認')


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
    want = abs(float(token))
    if value is None or not math.isfinite(value):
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


@check('L1-4-1')
def _():
    return [A.room_exact(5000.0), A.qloss_exact(5000.0), A.Q]


@check('L1-4-2')
def _():
    return [A.room_exact(20000.0, 1000.0), 1.0 - math.exp(-5.0), A.TOUT + 1000.0 / A.G, A.room_exact(20000.0, 2000.0), float(OVERRIDE['AnnotPlain']['T_last']), 1e-7]


@check('L1-4-3')
def _():
    return [float(OVERRIDE['AnnotEval']['T_last']), A.room_exact(20000.0, 1000.0), A.Q]


@check('L2-5-1')
def _():
    return [A.ZERO_C + 24.0, A.KP + A.UG, A.unit_inf(A.ZERO_C + 24.0), A.to_celsius(A.unit_inf(A.ZERO_C + 24.0)), A.unit_tau()]


@check('L2-5-2')
def _():
    return [A.unit_room_exact(2000.0, 22.0), A.unit_room_exact(2000.0, 295.15), A.unit_room_exact(2000.0, 22.0) - A.unit_room_exact(2000.0, 295.15), A.unit_q_exact(2000.0, 22.0), A.ZERO_C]


@check('L2-5-3')
def _():
    return [float(UNITS['UnitTrapWrong']['T_last']), A.to_celsius(float(UNITS['UnitTrapWrong']['T_last'])), A.ZERO_C, A.TSET_K]


_HTML = '<html><h4>Room</h4><p>See the <a href="modelica://DocPkg.UsersGuide.Overview">overview</a>.</p><ul><li>one</li><li>two</li></ul></html>'


@check('L3-4-1')
def _():
    c = A.html_counts(_HTML)
    return [float(_HTML.count('"')), float(c['h4']), float(c['p']), float(c['ul']), float(c['li']), float(c['a'])]


@check('L3-4-2')
def _():
    src = A.documentation_sources('DocRoom')['DocRoom']
    c = A.html_counts(src['info'])
    return [float(len(src['info'])), float(c['li']), float(c['code']), float(len(src['revisions']))]


@check('L3-4-3')
def _():
    broken = json.loads((DATA / 'doc_diag.json').read_text(encoding='utf-8'))['BrokenDoc']
    line, col = re.search(r'BrokenDoc\.mo:(\d+):(\d+)', broken['diag']).groups()
    return [float(line), float(col)]


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.ans = parse_exercises()

    def test_shape(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（Modelica 言語と道具の掘り下げ資料）annot'))
        self.assertEqual(set(self.problems), set(self.ans))
        self.assertEqual(list(self.problems), ['L1-4-1', 'L1-4-2', 'L1-4-3', 'L2-5-1', 'L2-5-2', 'L2-5-3', 'L3-4-1', 'L3-4-2', 'L3-4-3'])
        for pid, (kinds, body) in self.problems.items():
            self.assertTrue(set(kinds.split('・')) <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
        self.assertIn('## L1-4 ', self.text)
        self.assertIn('## L2-5 ', self.text)
        self.assertIn('## L3-4 ', self.text)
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
        self.assertIn('`Evaluate = true` のパラメータは翻訳時に値が使われ、`-override` が効かない', self.ans['L1-4-3'])
        self.assertIn('`warned_not_possible` は True', self.ans['L1-4-3'])
        self.assertIn('冷やす向きの出力', self.ans['L2-5-2'])
        self.assertIn('`displayUnit` は表示だけで、値は `unit`（K）で読まれる', self.ans['L2-5-3'])
        self.assertIn('単位の検査は、数の取り違えを見つけない', self.ans['L2-5-3'])
        self.assertIn('`\\"` と書く', self.ans['L3-4-3'])
        self.assertIn('`produced_result` は false', self.ans['L3-4-3'])
        self.assertEqual(UNITS['UnitCheckTrap']['inconsistent_warning'], 'False')
        self.assertEqual(OVERRIDE['AnnotEval']['warned_not_possible'], 'True')

    def test_the_given_numbers_of_the_problems_are_not_the_ones_of_the_page(self):
        self.assertIn('設定温度を 24 度 C にした', self.problems['L2-5-1'][1])            # 本文は 22 度 C
        self.assertIn('5000 s 後', self.problems['L1-4-1'][1])                           # 本文の記録は 20000 s


# ---- ノートの STRICT の照合を、omc なしで（代役の結果で）動かす ---------------------------------------------------------------

def check_dict(eq, var, ok=True):
    return {'equations': eq, 'variables': var, 'completed': ok, 'too_few': False, 'too_many': False, 'failed': not ok, 'balanced': None if eq is None else eq == var}


OPTIONS = "startTime = 0.0, stopTime = {stop}, numberOfIntervals = {n}, tolerance = {tol}, method = 'auto', fileNamePrefix = 'run', options = '', outputFormat = 'csv', variableFilter = '.*', cflags = '', simflags = ''"


def fake_factory(perturb=0.0, qloss_perturb=0.0, q_perturb=0.0, unit_perturb=0.0, drop=(), wrong_count=None, tset_wrong_for=(), broken_result=False, hide_column=True):
    def fake(share, model, stop_time=None, tolerance=None, intervals=None, method=None, flags='', defaults=False, simulate=True, mods='', omc=None, keep=False):
        unit = model.startswith('Unit')
        stop = stop_time if stop_time is not None else (1.0 if model == 'AnnotNoExp' else 20000.0)
        n = intervals if intervals is not None else (500 if model == 'AnnotNoExp' else 100)
        base = {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'simulate': simulate, 'sim_messages': '', 'build_log': '',
                'sim_options': OPTIONS.format(stop=stop, n=n, tol=tolerance if tolerance is not None else 1e-6), 'stages': {}}
        if model == 'BrokenAnnot' and not broken_result:
            return {**base, 'check': check_dict(None, None, ok=False), 'ok': False, 'result': None}
        t = [stop * i / n for i in range(n + 1)]
        if unit:
            tset = A.TSET_WRONG if (model in ('UnitTrapWrong', 'UnitCheckTrap') or model in tset_wrong_for) else A.TSET_K
            res = {'time': t, 'T': [A.unit_room_exact(x, tset) + (unit_perturb if model != 'UnitRoomPlain' else 0.0) for x in t],
                   'Q': [A.unit_q_exact(x, tset) + (q_perturb if model == 'UnitRoomDegC' else 0.0) for x in t]}
            count = 3 if model in ('UnitCheckDot', 'UnitCheckString') else 2
            diag = 'Warning: The following equation is INCONSISTENT due to specified unit information: Q' if model in ('UnitCheckBad', 'UnitBadOff') else ''
            stages = {'check': diag, 'sim': diag if model == 'UnitCheckBad' else ''}
        else:
            q = 1000.0 if ('-override=Q=1000' in flags and model != 'AnnotEval') else 500.0
            res = {'time': t, 'T': [A.room_exact(x, q) + (perturb if model == 'AnnotRich' else 0.0) + (0.0939 if model == 'AnnotFlags' else 0.0) for x in t],
                   'Qloss': [A.qloss_exact(x, q) + (qloss_perturb if model == 'AnnotRich' else 0.0) for x in t]}
            if model == 'AnnotHide' and hide_column and '-ignoreHideResult' not in flags:
                del res['Qloss']
            count = 2
            diag, stages = '', {}
            if model == 'AnnotEval' and '-override' in flags:
                base['sim_messages'] = 'It is not possible to override the following quantity: Q'
        for key in drop:
            if key[0] == model:
                res.pop(key[1], None)
        c = wrong_count if (wrong_count and model == 'AnnotPlain') else count
        return {**base, 'check': check_dict(c, c), 'ok': True, 'result': res, 'diag': diag, 'stages': stages}
    return fake


class StrictChecksWithoutOmc(unittest.TestCase):
    def run_all(self, **kw):
        with mock.patch.object(dd.O, 'run_language_model', fake_factory(**kw)):
            return dd.annot_live_all()

    def test_exact_results_pass_every_check(self):
        checks = self.run_all()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreaterEqual(len(checks), 35)
        self.assertEqual(dd.require(checks, strict=True), (len(checks), 0))

    def test_only_what_the_page_says_is_required(self):
        names = ' '.join(c.name for c in self.run_all())
        for key in ('式の数', '変数の数', 'T の厳密解との最大誤差', 'T の最大差', 'BrokenAnnot は結果を出さない', 'T（K）の厳密解', 'displayUnit・quantity・min は式を変えない', '罠',
                    'Qloss = G (T - Tout)', 'Q = Kp (Tset - T)', 'AnnotFlags の T の最大誤差', 'AnnotVendor の T', 'AnnotUsesOld の T', 'AnnotUsesNone の T'):
            self.assertIn(key, names)
        for key in ('HideResult', 'Evaluate', 'override', 'experiment', 'simulationFlags', 'INCONSISTENT', '警告', 'ignoreHideResult'):
            self.assertNotIn(key, names)               # 版で変わる形は、必須の照合に入っていない
        self.assertFalse(any(m in names for m in ('UnitCheck', 'UnitBadOff')))
        self.assertNotIn('AnnotHide の Qloss', names)          # HideResult の列は、どの版でも無い

    def test_a_csv_without_a_computed_column_fails_since_the_ci_run_showed_it_in_1272(self):
        bad = dd.failures(self.run_all(drop=[('AnnotPlain', 'Qloss'), ('UnitRoomPlain', 'Q')]))
        self.assertEqual(len(bad), 2)
        self.assertIn('Qloss の列が無い', bad[0].name)
        self.assertIn('Q の列が無い', bad[1].name)
        self.assertEqual(dd.failures(self.run_all(hide_column=True)), [])          # AnnotHide の Qloss は、どの版でも無いので読まない

    def test_a_missing_state_column_fails_and_says_which_columns_exist(self):
        bad = dd.failures(self.run_all(drop=[('AnnotRich', 'T')]))
        self.assertEqual(len(bad), 1)
        self.assertIn('T の列が無い', bad[0].name)
        self.assertIn('在る列', bad[0].name)

    def test_a_result_that_moves_by_more_than_the_tolerance_fails(self):
        self.assertTrue(any('AnnotRich' in c.name for c in dd.failures(self.run_all(perturb=1e-4))))
        self.assertEqual(dd.failures(self.run_all(perturb=0.2 * dd.tolerance_of('annot', 'AnnotPlain'))), [])
        self.assertTrue(any('UnitRoomDegC' in c.name for c in dd.failures(self.run_all(unit_perturb=1e-3))))
        self.assertEqual(dd.failures(self.run_all(unit_perturb=0.2 * dd.ANNOT_UNIT_TOL)), [])

    def test_the_computed_variables_are_required_since_the_ci_run_showed_them(self):
        self.assertEqual(dd.failures(self.run_all(qloss_perturb=0.2 * dd.AN.G * dd.tolerance_of('annot', 'AnnotPlain'))), [])
        self.assertTrue(any('AnnotRich の Qloss' in c.name for c in dd.failures(self.run_all(qloss_perturb=1e-3))))
        self.assertTrue(any('UnitRoomDegC の Q' in c.name for c in dd.failures(self.run_all(q_perturb=1.0))))
        self.assertEqual(dd.failures(self.run_all(q_perturb=0.2 * dd.AN.KP * dd.ANNOT_UNIT_TOL)), [])

    def test_a_flag_room_must_show_the_euler_error_and_the_others_the_exact_solution(self):
        with mock.patch.object(dd.O, 'run_language_model', fake_factory()):
            checks = dd.annot_live_variants()
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(len(checks), 4 * 3)
        self.assertAlmostEqual(dd.ANNOT_EULER_ERROR, float(ACC['AnnotFlags']['max_T_error_all_rows']), delta=dd.ANNOT_EULER_TOL)

    def test_a_wrong_equation_count_fails(self):
        bad = dd.failures(self.run_all(wrong_count=3))
        self.assertTrue(any('AnnotPlain の式の数' in c.name for c in bad))

    def test_a_broken_annotation_that_produces_a_result_fails(self):
        bad = dd.failures(self.run_all(broken_result=True))
        self.assertEqual([c.name for c in bad], ['BrokenAnnot は結果を出さない'])

    def test_a_unit_model_that_reads_the_trap_value_for_the_right_one_fails(self):
        bad = dd.failures(self.run_all(tset_wrong_for=('UnitRoomDegC',)))
        self.assertTrue(any('UnitRoomDegC' in c.name for c in bad))
        bad = dd.failures(self.run_all(tset_wrong_for=('UnitTrapRight',)))
        self.assertTrue(any('罠' in c.name or 'UnitTrapRight' in c.name for c in bad))

    def test_an_unexpected_exception_becomes_one_failing_check_and_the_rest_runs(self):
        base = fake_factory()

        def fake(share, model, **kw):
            if model == 'AnnotEval':
                raise RuntimeError('boom')
            return base(share, model, **kw)
        with mock.patch.object(dd.O, 'run_language_model', fake):
            checks = dd.annot_live_all()
        bad = dd.failures(checks)
        self.assertEqual(len(bad), 1)
        self.assertIn('RuntimeError', bad[0].name)
        self.assertGreater(len(checks), 20)

    def test_the_version_dependent_forms_never_fail_whatever_the_version_does(self):
        def none(share, model, **kw):
            return {**fake_factory()(share, model, **kw), 'ok': False, 'result': None, 'diag': 'x'}
        with mock.patch.object(dd.O, 'run_language_model', none):
            self.assertEqual(dd.failures(dd.annot_live_version_dependent()), [])
        with mock.patch.object(dd.O, 'run_language_model', fake_factory()):
            self.assertEqual(dd.failures(dd.annot_live_version_dependent()), [])
        with mock.patch.object(dd.O, 'run_language_model', fake_factory(hide_column=False, perturb=5.0)):          # 列が消えない版・結果が大きく違う版
            self.assertEqual(dd.failures(dd.annot_live_version_dependent()), [])

    def test_what_happened_is_printed_to_the_log(self):
        buf = io.StringIO()
        with redirect_stdout(buf), mock.patch.object(dd.O, 'run_language_model', fake_factory()):
            checks = dd.annot_live_version_dependent() + dd.annot_live_variants()
        out = buf.getvalue()
        for key in ('LANG-DIAG|AnnotHide|HideResult: Qloss column in AnnotPlain True, in AnnotHide False', 'LANG-DIAG|AnnotHide|-ignoreHideResult: Qloss column True',
                    'LANG-DIAG|AnnotEval+override|sim_messages: It is not possible to override', 'LANG-DIAG|AnnotPlain|defaults: AnnotPlain no arguments: stopTime 20000.0',
                    'LANG-DIAG|AnnotNoExp|defaults: AnnotNoExp no arguments', 'LANG-DIAG|UnitCheckBad|unit warning: True, stages: [\'check\', \'sim\']',
                    'LANG-DIAG|UnitBadOff|unit warning: True, stages: [\'check\']', 'LANG-DIAG|UnitCheckString|unit warning: False', 'LANG-DIAG|AnnotFlags|T max error'):
            self.assertIn(key, out, key)
        self.assertGreaterEqual(len(checks), 15)

    def test_the_defaults_runs_pass_no_arguments_to_omc(self):
        seen = []

        def fake(share, model, **kw):
            seen.append((model, kw.get('defaults'), kw.get('stop_time'), kw.get('tolerance'), kw.get('intervals'), kw.get('method')))
            return fake_factory()(share, model, **kw)
        with mock.patch.object(dd.O, 'run_language_model', fake), redirect_stdout(io.StringIO()):
            dd.guarded('x', dd._an_defaults_cases)
        self.assertEqual(seen, [('AnnotPlain', True, None, None, None, None), ('AnnotPlain', True, 10000.0, None, None, None), ('AnnotPlain', True, None, 1e-6, None, None),
                                ('AnnotNoExp', True, None, None, None, None)])

    def test_the_explicit_runs_pass_the_annotation_values_and_the_method(self):
        seen = []

        def fake(share, model, **kw):
            seen.append((model, kw.get('stop_time'), kw.get('tolerance'), kw.get('intervals'), kw.get('method')))
            return fake_factory()(share, model, **kw)
        with mock.patch.object(dd.O, 'run_language_model', fake):
            dd.annot_live_all()
        self.assertIn(('AnnotNoExp', 20000.0, 1e-10, 100, 'dassl'), seen)            # 注釈の無いモデルは AnnotPlain の値
        self.assertIn(('UnitRoomPlain', 2000.0, 1e-10, 100, 'dassl'), seen)
        self.assertTrue(all(s[4] == 'dassl' for s in seen))

    def test_the_tolerances_are_justified_by_the_record(self):
        self.assertAlmostEqual(dd.tolerance_of('annot', 'AnnotPlain'), 1e-7, delta=1e-20)
        self.assertGreaterEqual(dd.tolerance_of('annot', 'AnnotPlain'), 10 * max(float(r['max_T_error_all_rows']) for m, r in ACC.items() if m != 'AnnotFlags'))
        self.assertGreaterEqual(dd.ANNOT_UNIT_TOL, 50 * max(float(r['max_T_error_all_rows']) for r in UNITS.values() if r['max_T_error_all_rows']))
        self.assertLess(dd.ANNOT_UNIT_TOL, 1e-3)                                           # 罠の値の違い（260 K）より、ずっと小さい

    def test_the_helper_tables_of_the_notebook(self):
        rows_ = dd.annot_unit_rows()
        self.assertEqual(len(rows_), 5)
        self.assertEqual([r[0] for r in rows_], [18.0, 20.0, 22.0, 24.0, 22.0])
        self.assertAlmostEqual(rows_[2][2], float(UNITS['UnitRoomPlain']['T_last_exact']), places=4)
        self.assertAlmostEqual(rows_[4][2], float(UNITS['UnitTrapWrong']['T_last_exact']), places=4)
        self.assertLess(rows_[4][3], -239.0)


class Notebook(unittest.TestCase):
    def test_the_notebook_exists_and_calls_the_strict_checks_once(self):
        text = NOTEBOOK.read_text(encoding='utf-8')
        self.assertEqual(text.count('dd.annot_live_all()'), 1)
        self.assertIn('dd.annot_live_version_dependent', text)
        self.assertIn('dd.guarded', text)
        for p in ('l1-4-annotations.md', 'l2-5-units-displayunit.md', 'exercises/annot.md'):
            self.assertIn(f'book/deep-dive/language/{p}', text)


if __name__ == '__main__':
    unittest.main()
