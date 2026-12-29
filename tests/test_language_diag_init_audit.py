"""Modelica 言語と道具の掘り下げ資料 diag の L2-9・L3-2 の、書き手とは独立の監査の試験（S278）。

標準ライブラリだけ、通信しない、omc を呼ばない。記録 data/language-diag-init-audit-2026-12/ は、監査役が手元の omc 1.28.0-dev.beta.2 で動かした結果（omc_probes.json）、
書き手の diag.py を使わずに書いた計算（indep_numbers.py）、仕様の引用の対応（spec_checks.csv）。1.27.2 は CI の run 52511427736 の写し（data/language-ci-1272/diag_run52511427736.csv）。

書き手の試験（test_language_diag_init.py）が見ていなかった点:

- 厳密解を diag.py と別の書き方で（行列の指数関数、10 進の Newton）、結果の全部の行に。結果の行数が 102（時刻 20000 が 2 回）であること
- start が非線形の初期の式のどの解を選ぶか: 境目は f が最大になる T、解が消える Q の境目
- 「多いが矛盾しない」形の許容（start と定常の差 1e-5 までは通る）と、$START.T が T の start の値であること
- 差が 0 でも条件が同じ変数に重なると足りない（structural singular。Error: が出ても結果が出る）、足した条件と名指しされた変数が別の変数になる例
- fixed の既定（パラメータの start だけ、fixed = false のパラメータ）
- 旗: LOG_INIT_V が固定とみなした変数を挙げないこと、-lv=-LOG_STDOUT、解の無い系への -d=initialization・--tearingMethod、getErrorString の 2 回目の読み
- 1.27.2 の写し: 診断の鍵の語・値が手元の記録と同じであること、違う所（検査の数の行・dassl の警告・LOG_NLS の関数評価の回数）、台帳
- L3-2 が引く run の番号のそれぞれが、表の行を実際に写しに持つこと（arrays だけの run 2 つは持たない）
"""
import contextlib
import csv
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'data/language-diag-init-audit-2026-12'))
import indep_numbers as IN  # noqa: E402
import test_deep_dive_shape as shape  # noqa: E402

AUDIT = ROOT / 'data/language-diag-init-audit-2026-12'
CI = ROOT / 'data/language-ci-1272'
REC = ROOT / 'data/language-diag'
PAGES = ROOT / 'book/deep-dive/language'
RUN = '52511427736'
T29 = (PAGES / 'l2-9-init-failures.md').read_text(encoding='utf-8')
T32 = (PAGES / 'l3-2-diag-flags.md').read_text(encoding='utf-8')
EX = (PAGES / 'exercises/diag.md').read_text(encoding='utf-8')
P = json.loads((AUDIT / 'omc_probes.json').read_text(encoding='utf-8'))
G = P['groups']
LOCAL = json.loads((REC / 'init_diag.json').read_text(encoding='utf-8'))


def read_csv(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


CI_ROWS = read_csv(CI / f'diag_run{RUN}.csv')
BLOCK = {}
for _r in CI_ROWS:
    BLOCK.setdefault(_r['model'], []).append(_r['text'])


def ci(label):
    return '\n'.join(BLOCK[label])


def inconsistent_residual(v):
    m = re.search(r'0 != ([-0-9.e]+) = \$START\.T - T', v['messages'])
    return float(m.group(1)) if m else None


class IndependentNumbers(unittest.TestCase):
    def test_the_probe_ran_on_the_local_version_and_has_every_group(self):
        self.assertIn('1.28.0-dev', P['omc'])
        self.assertEqual(set(G), {'base', 'over', 'count', 'params', 'nlstart', 'flags', 'errstr'})

    def test_the_two_state_error_is_the_writers_value_and_the_result_has_a_row_more_than_the_intervals(self):
        init = {r['name']: float(r['value']) for r in read_csv(REC / 'init_values.csv')}
        for label in ('few', 'few_fixed'):
            v = G['base'][label]
            self.assertAlmostEqual(v['max_error_TA_TW'], init['few max_error_vs_exact_all_rows'], delta=1e-12)
            self.assertEqual(f"{v['max_error_TA_TW']:.1e}", '6.8e-09')
            self.assertEqual((v['rows'], v['distinct_times'], v['repeated_times']), (102, 101, [20000.0]))     # 100 intervals, and the stop time is written twice
            self.assertAlmostEqual(v['first']['TA'], 3.0, places=12)
            self.assertAlmostEqual(v['first']['TW'], 8.0, places=12)
            self.assertAlmostEqual(v['first']['der(TA)'], IN.few_derivatives(3.0, 8.0)[0], places=12)
            self.assertAlmostEqual(v['first']['der(TW)'], IN.few_derivatives(3.0, 8.0)[1], places=12)

    def test_the_matrix_exponential_agrees_with_a_step_series_on_the_grid(self):
        series = IN.few_series(101)
        for k in (0, 1, 50, 100):
            self.assertAlmostEqual(IN.few_at(200.0 * k)[0], series[k][0], places=9)
            self.assertAlmostEqual(IN.few_at(200.0 * k)[1], series[k][1], places=9)

    def test_the_heater_room_and_the_start_case_over_all_rows(self):
        a = G['base']['alg_free']
        self.assertEqual((f"{a['max_error_T']:.1e}", a['first']['Qh'], a['first']['der(T)']), ('6.2e-09', 2000.0, 0.01))
        self.assertAlmostEqual(IN.heater(0.0)[1], 2000.0, places=9)
        self.assertEqual(f"{G['base']['start']['max_error_T']:.1e}", '4.8e-09')
        self.assertEqual(G['base']['start']['first']['T'], 0.0)
        self.assertEqual(G['base']['over_start10']['max_abs_T_minus_10'], 0.0)
        self.assertEqual(G['base']['over_free']['max_abs_T_minus_10'], 0.0)
        t = G['base']['alg_tfree']
        self.assertAlmostEqual(t['first']['T'], IN.TSET, places=9)
        self.assertAlmostEqual(t['first']['der(T)'], IN.G * (IN.TOUT - IN.TSET) / IN.C, places=12)
        self.assertEqual(t['first']['Qh'], 0.0)

    def test_the_roots_by_newton_in_decimal_are_the_page_values_and_omc_finds_exactly_them(self):
        lo, hi = IN.roots_nl()
        self.assertEqual((round(hi, 4), round(lo, 4)), (299.3147, -324.9332))
        self.assertIn('（299.3147 K と -324.9332 K）', T29)
        self.assertAlmostEqual(G['base']['nl']['first']['T'], hi, places=9)
        self.assertAlmostEqual(G['base']['nl_neg']['first']['T'], lo, places=9)
        self.assertEqual(round(float(IN.f_max(IN.Decimal(-1000))), 1), -107.3)
        self.assertEqual(IN.roots_nl(IN.Decimal(-1000)), [])

    def test_start_chooses_the_root_by_the_side_of_the_maximum_of_f(self):
        star = float(IN.t_star())
        self.assertEqual(round(star, 2), -107.72)
        self.assertIn('T = -107.72 K', T29)
        lo, hi = IN.roots_nl()
        seen = 0
        for st, v in G['nlstart']['start'].items():
            self.assertTrue(v['has_result'], st)
            want = lo if float(st) < star - 1e-8 else hi          # start = the maximum itself (to 9 digits) goes to the positive root
            self.assertAlmostEqual(v['first']['T'], want, places=9, msg=st)
            seen += 1
        self.assertGreaterEqual(seen, 20)
        below = [float(s) for s in G['nlstart']['start'] if float(s) < star - 1e-8]
        above = [float(s) for s in G['nlstart']['start'] if float(s) >= star - 1e-8]
        self.assertGreater(len(below), 5)
        self.assertGreater(len(above), 10)
        self.assertLess(star - max(below), 1e-3)         # the sweep brackets the maximum within 1e-3 K
        self.assertLess(min(above) - star, 1e-6)

    def test_the_roots_disappear_at_the_heater_power_where_the_maximum_is_zero(self):
        qc = float(IN.q_critical())
        self.assertAlmostEqual(qc, -892.67665, places=4)
        for q, v in G['nlstart']['q'].items():
            self.assertEqual(v['has_result'], float(q) > qc, q)
        self.assertIn(-892.6, [float(q) for q in G['nlstart']['q']])
        self.assertIn(-892.7, [float(q) for q in G['nlstart']['q']])
        lo, hi = IN.roots_nl(IN.Decimal(-890))
        self.assertAlmostEqual(G['nlstart']['q']['-890']['first']['T'], hi, places=8)
        sweep = G['nlstart']['q_minus890_start']
        self.assertAlmostEqual(sweep['-130']['first']['T'], lo, places=8)
        for st in ('-100', '-80', '300'):
            self.assertAlmostEqual(sweep[st]['first']['T'], hi, places=8)
        self.assertAlmostEqual(G['nlstart']['q']['-892.6']['first']['T'], -104.369, places=3)
        for s in ('-104.37', '-892.6', '-892.7'):
            self.assertIn(s, T29)

    def test_the_start_value_symbol_is_the_start_value_and_the_tolerance_of_a_consistent_start_is_about_1e_minus_5(self):
        for st, v in G['over'].items():
            diff = float(st) - 10.0
            if v['has_result']:
                self.assertLessEqual(abs(diff), 1.0000001e-5, st)
                self.assertIn('over specified', v['diag'])
                self.assertIn('not evaluable parameters/start values during compile time', v['diag'])
            else:
                self.assertGreater(abs(diff), 1.5e-5, st)
                self.assertAlmostEqual(inconsistent_residual(v), diff, places=9, msg=st)       # $START.T - T = start - 10
        passed = sorted(float(s) - 10.0 for s, v in G['over'].items() if v['has_result'])
        failed = sorted(abs(float(s) - 10.0) for s, v in G['over'].items() if not v['has_result'])
        self.assertAlmostEqual(passed[0], -1e-5, places=12)
        self.assertAlmostEqual(passed[-1], 1e-5, places=12)
        self.assertAlmostEqual(failed[0], 2e-5, places=12)
        self.assertIn('1e-5 なら通り、2e-5 なら矛盾でした', T29)


class CountsAreNotEnough(unittest.TestCase):
    def test_two_conditions_on_one_variable_give_a_difference_of_zero_and_a_structural_singular_error(self):
        c = G['count']['few_twice_on_TA']
        self.assertIn('Error: Initialization problem is structural singular', c['diag'])
        self.assertIn('not fully specified', c['diag'])
        self.assertIn('over specified', c['diag'])
        self.assertTrue(c['has_result'])
        self.assertEqual(c['first']['TW'], 8.0)             # TW has no condition, its start is used
        self.assertIn('`initial equation TA = 3` を足すと', T29)
        self.assertIn('| `InitFew` + `initial equation TA = 3` | 0 | `Error: Initialization problem is structural singular`', T29)

    def test_a_second_equation_on_the_wall_replaces_its_start_value(self):
        c = G['count']['few_eq_der_TW']
        self.assertEqual(c['diag'], '')
        self.assertAlmostEqual(c['first']['TW'], IN.GAW * 3.0 / (IN.GAW + IN.GWO), places=9)      # CW der(TW) = 0: GAW (TA - TW) = GWo TW
        self.assertAlmostEqual(c['first']['der(TW)'], 0.0, places=15)

    def test_the_named_variable_is_not_the_one_that_got_the_extra_condition(self):
        c = G['count']['few_fixed_and_der_TW']
        self.assertFalse(c['has_result'])
        self.assertIn('0 != -7.4 = $START.TA - TA', c['messages'])
        ta = 8.0 + IN.GWO * 8.0 / IN.GAW                 # TA that der(TW) = 0 asks for when TW is fixed at 8: GAW (TA - 8) = GWo * 8
        self.assertAlmostEqual(3.0 - ta, -7.4, places=9)
        c2 = G['count']['few_both_fixed_and_eq_TA']
        self.assertTrue(c2['has_result'])
        self.assertIn('over specified', c2['diag'])
        self.assertEqual((c2['first']['TA'], c2['first']['TW']), (3.0, 8.0))

    def test_the_removed_equation_is_named_by_the_compile_flag_and_it_is_not_always_the_start(self):
        over = G['flags']['over -d=initialization']
        self.assertIn('so they are removed from the initialization system:\n         T = $START.T.', over['diag'])
        self.assertIn('redundant', over['diag'])
        alg = G['flags']['alg -d=initialization']
        self.assertIn('T = $START.T.', alg['diag'])
        self.assertIn('0 != -20 = $START.T - T', alg['messages'])
        st = G['flags']['start_fixed -d=initialization']
        self.assertIn('T = 0.0.', st['diag'])             # the initial equation is the one removed here
        self.assertIn('0 != 3 = T', st['messages'])
        self.assertIn('取り除かれた式として `T = $START.T` を挙げる', T29)

    def test_fixed_of_a_parameter_defaults_to_true(self):
        p = G['params']
        d = p['param_start_only']
        self.assertIn('Parameter p has no value, and is fixed during initialization (fixed=true), using available start value (start=2) as default value.', d['diag'])
        self.assertAlmostEqual(d['last']['T'], 2.0, places=6)
        self.assertEqual(p['param_free_with_initial_equation']['diag'], '')
        self.assertAlmostEqual(p['param_free_with_initial_equation']['last']['T'], 7.0, places=6)
        self.assertIn('not fully specified', p['param_free_without_equation']['diag'])
        self.assertIn('パラメータが true、状態や代数変数など残りが false', T29)
        # the state and the algebraic variable default to fixed = false: InitStart (T(start = 3), no fixed) and InitAlg with Qh(start = 0) both start from the equations
        self.assertEqual(G['base']['start']['first']['T'], 0.0)
        self.assertEqual(G['base']['alg_free']['first']['Qh'], 2000.0)


class Flags(unittest.TestCase):
    def test_the_verbose_run_flag_lists_every_state_value_but_does_not_say_which_start_was_assumed(self):
        m = G['flags']['few -lv=LOG_INIT_V']['messages']
        self.assertIn('[2] Real TW(start=8, nominal=1) = 8 (pre: 8)', m)
        self.assertNotIn('Assuming fixed', m)
        self.assertNotIn('fixed = true', m)
        plain = G['flags']['few -lv=LOG_INIT']['messages']
        self.assertNotIn('TW', plain)
        self.assertIn('Assuming fixed start value', G['flags']['few -d=initialization']['diag'])
        self.assertIn('`-lv=LOG_INIT_V` は全部の状態の値（`TW(start=8) = 8`）を並べるが、固定とみなした変数は挙げない', T32)

    def test_the_always_on_stream_can_be_switched_off(self):
        self.assertIn('Integration method dassl is deprecated', G['flags']['few -lv=LOG_INIT']['messages'])
        self.assertNotIn('Integration method dassl is deprecated', G['flags']['few -lv=-LOG_STDOUT']['messages'])
        self.assertIn('（`-lv=-LOG_STDOUT` で止められます）', T32)

    def test_flags_do_not_change_the_values(self):
        base = G['base']['few']
        for k, v in G['flags'].items():
            if k.startswith('few ') and v['has_result']:
                self.assertEqual(v['TA_TW_last'], [base['last']['TA'], base['last']['TW']], k)

    def test_nothing_is_added_by_the_compile_flag_or_the_tearing_method_when_there_is_no_root(self):
        plain = G['base']['nl_none']['messages']
        for k in ('nl_none -d=initialization', 'nl_none --tearingMethod=omcTearing'):
            v = G['flags'][k]
            self.assertFalse(v['has_result'])
            self.assertEqual(v['diag'], '')
            self.assertEqual(v['messages'].replace('P_fl', 'X'), plain.replace('P_nl_none', 'X'), k)
        self.assertIn('no suitable start values', G['flags']['nl_none -lv=LOG_INIT']['messages'])
        self.assertIn('`-d=initialization` と `--tearingMethod=omcTearing` は何も変えない（同じ失敗）', T32)

    def test_the_failed_iteration_ends_near_the_maximum_of_f(self):
        m = G['flags']['nl_none -lv=LOG_NLS']['messages']
        self.assertIn('number of iterations           : 4418', m)
        self.assertIn('Solution status: FAILED', m)
        last = float(re.search(r'T  =\s+(-107\.\d+)', m).group(1))
        self.assertLess(abs(last - float(IN.t_star())), 0.02)

    def test_the_error_string_is_empty_when_read_a_second_time(self):
        self.assertTrue(G['errstr']['first_read_has_text'])
        self.assertEqual(G['errstr']['second_read'], '')
        self.assertIn('一度読むと空になります', T32)

    def test_the_probe_record_keeps_no_machine_specific_text(self):
        text = (AUDIT / 'omc_probes.json').read_text(encoding='utf-8')
        for bad in ('/home/', '/tmp/', 'jenkins', 'initprobe_'):
            self.assertNotIn(bad, text, bad)


class Copy1272(unittest.TestCase):
    PAIRS = {'few': 'few', 'few_fixed': 'few_fixed', 'over': 'over', 'over_start10': 'over_start10', 'over_free': 'over_free', 'alg': 'alg', 'alg_free': 'alg_free',
             'start': 'start', 'start_fixed': 'start_fixed', 'nl': 'nl', 'nl_neg': 'nl_neg', 'nl_none': 'nl_none'}
    LABELS = {'few': 'InitFew', 'few_fixed': 'InitFew(TW(fixed=true))', 'over': 'InitOver', 'over_start10': 'InitOver(T(start=10))', 'over_free': 'InitOver(T(fixed=false))', 'alg': 'InitAlg',
              'alg_free': 'InitAlg(Qh(fixed=false))', 'start': 'InitStart', 'start_fixed': 'InitStart(T(fixed=true))', 'nl': 'InitNonlin', 'nl_neg': 'InitNonlin(T(start=-300))', 'nl_none': 'InitNonlin(Q=-1000)'}
    KEYS = ('not fully specified', 'over specified', 'inconsistent due to the following equation', 'not evaluable parameters/start values', 'Solving non-linear system 3 failed at time=0.',
            'simulation terminated by an assertion at initialization')

    def test_the_copy_has_21_labels_and_is_clean(self):
        self.assertEqual(len(BLOCK), 21)
        self.assertEqual(len(CI_ROWS), 153)
        text = (CI / f'diag_run{RUN}.csv').read_text(encoding='utf-8')
        for bad in ('/home/', '/tmp/', 'jenkins', '/runner', 'Error -', 'clang', 'noreply', 'Z LANG-DIAG'):
            self.assertNotIn(bad, text, bad)

    def test_key_words_and_results_are_those_of_the_local_records_for_every_case(self):
        for case, label in self.LABELS.items():
            local = LOCAL[case]
            text = ci(label)
            self.assertIn('Check of', text, label)
            self.assertIn('completed successfully', text, label)
            self.assertEqual(('columns:' in text), local['produced_result'], label)
            local_text = local['stages']['sim'] + '\n' + local['sim_messages']
            for key in self.KEYS:
                self.assertEqual(key in text, key in local_text, (label, key))
        for case, line in (('over', '0 != -10 = $START.T - T'), ('alg', '0 != -20 = $START.T - T'), ('start_fixed', '0 != 3 = T')):
            self.assertIn(line, ci(self.LABELS[case]))
            self.assertIn(line, LOCAL[case]['sim_messages'])

    def test_the_counts_are_the_local_ones_in_the_words_of_1272(self):
        for case, label in self.LABELS.items():
            lc = LOCAL[case]['check_text']
            m = re.search(r'globally balanced with (\d+) equation\(s\)', lc)
            self.assertRegex(ci(label), rf'Class \S+ has {m.group(1)} equation\(s\) and {m.group(1)} variable\(s\)\.', label)
            self.assertNotIn('globally balanced', ci(label))

    def test_the_values_the_notebook_printed_are_the_local_ones(self):
        v = {r['name']: float(r['value']) for r in read_csv(REC / 'init_values.csv')}
        self.assertEqual(ci('few'), 'rows: 102, first: TA=3, TW=8, last: TA=15.0576853, TW=10.385337')
        self.assertEqual((v['few TA_last'], v['few TW_last']), (15.0576853, 10.385337))
        self.assertEqual(ci('over_start10'), 'rows: 102, first: T=10, last: T=10')
        self.assertEqual(ci('nl_neg'), 'rows: 102, first: T=-324.933238, last: T=-324.933238')
        self.assertEqual(v['nl_neg T_first'], -324.933238)
        self.assertAlmostEqual(G['base']['nl_neg']['first']['T'], -324.933238, places=6)

    def test_the_three_flag_runs_and_what_differs_from_the_local_version(self):
        self.assertIn('Assuming fixed start value for the following 1 variables:', ci('InitFew#2'))
        self.assertIn('TW:VARIABLE(start = 8.0 fixed = true )', ci('InitFew#2'))
        self.assertIn('### START INITIALIZATION ###', ci('few -lv=LOG_INIT'))
        self.assertIn('### END INITIALIZATION ###', ci('few -lv=LOG_INIT'))
        nls = ci('nl_none -lv=LOG_NLS')
        local = LOCAL['nl_none_nls']['sim_messages']
        for text in (nls, local):
            self.assertIn('number of iterations           : 4418', text)
            self.assertIn('number of jacobian evaluations : 2749', text)
            self.assertIn('T  =        -107.7376', text)
        self.assertIn('number of function evaluations : 6421', nls)
        self.assertIn('number of function evaluations : 6415', local)
        for label in ('few -d=initialization', 'few -lv=LOG_INIT', 'nl_none -lv=LOG_NLS'):
            self.assertNotIn('dassl', ci(label), label)
        for case in ('few_d', 'few_lv', 'nl_none_nls'):
            self.assertIn('Integration method dassl is deprecated', LOCAL[case]['sim_messages'], case)
        for s in ('| `dassl` の警告 |', '6415 回（反復は 4418 回） | 6421 回（反復は 4418 回）'):
            self.assertIn(s, T29)

    def test_the_ledger_and_the_provenance_have_the_run(self):
        runs = {r['run']: r for r in read_csv(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        r = runs[RUN]
        self.assertEqual((r['sha'], r['branch'], r['event'], r['conclusion'], r['jobs'], r['jobs_not_success']), ('7e27bbe', 'main', 'push', 'success', '15', ''))
        jobs = [j for j in read_csv(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if j['run'] == RUN]
        self.assertEqual(len(jobs), 15)
        self.assertTrue(all(j['conclusion'] == 'success' for j in jobs))
        self.assertEqual([j['job'] for j in jobs], sorted(j['job'] for j in jobs))
        prov = (CI / 'provenance.md').read_text(encoding='utf-8')
        section = prov.split(f'## run {RUN}')[1]
        for s in ('7e27bbe', '15 ジョブすべて success', f'diag_run{RUN}.csv', '6415', '6421', 'LOG_INIT_V'):
            self.assertIn(s, section)

    def test_the_extraction_script_keeps_the_first_pass_and_the_listed_labels(self):
        spec = {}
        exec(compile((AUDIT / 'extract_ci_1272_init.py').read_text(encoding='utf-8'), 'extract_ci_1272_init.py', 'exec'), spec)
        mark = 'LANG-DIAG|InitFew(TW(fixed=true))|omc OpenModelica 1.27.2'
        lines = [mark, 'LANG-DIAG|InitFew(TW(fixed=true))|columns: time', 'LANG-DIAG|InitOver|omc OpenModelica 1.27.2', 'LANG-DIAG|InitOver|Error - x',
                 'LANG-DIAG|InitOver|--- omc stdout (last 40 lines) ---', 'LANG-DIAG|InitOver|hidden', 'LANG-DIAG|Other|keep out', 'LANG-DIAG|few|rows: 1', 'LANG-DIAG|InitOver|omc OpenModelica 1.27.2',
                 'LANG-DIAG|InitOver|second block', mark, 'LANG-DIAG|InitOver|second pass']
        log = ''.join(f'openmodelica\tstep\t2026-12-29T11:00:00.0000000Z {x}\n' for x in lines) + 'core\tstep\t2026-12-29T11:00:00.0000000Z LANG-DIAG|InitOver|not this job\n'
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / 'log.txt', Path(tmp) / 'out.csv'
            src.write_text(log, encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                import sys as _s
                old = _s.argv
                _s.argv = ['x', str(src), str(dst)]
                try:
                    spec['main']()
                finally:
                    _s.argv = old
            got = [(r['model'], r['line'], r['text']) for r in read_csv(dst)]
        self.assertEqual(got, [('InitFew(TW(fixed=true))', '1', 'omc OpenModelica 1.27.2'), ('InitFew(TW(fixed=true))', '2', 'columns: time'), ('InitOver', '1', 'omc OpenModelica 1.27.2'),
                               ('InitOver', '2', 'Error: x'), ('few', '1', 'rows: 1'), ('InitOver#2', '1', 'omc OpenModelica 1.27.2'), ('InitOver#2', '2', 'second block')])


class Pages(unittest.TestCase):
    def test_sizes(self):
        self.assertLessEqual(shape.prose_chars(T29), 4000)
        self.assertLessEqual(shape.prose_chars(T32), 4000)

    def test_every_row_of_the_first_table_says_the_1272_is_the_same_and_this_is_the_run_record(self):
        rows = re.findall(r'^\| (`Init\w+`(?:（`[^`]+`）)?) \| [+-]?\d \| .+? \| .+? \| (.+?) \|$', T29, re.M)
        self.assertEqual(len(rows), 11)
        self.assertEqual({r[1] for r in rows}, {'同じ'})
        self.assertNotIn('1.27.2 の run', T29.split('## 出典')[0])                  # the run number is written in the sources only
        self.assertNotIn(RUN, T29.split('## 出典')[0])
        self.assertIn(f'run {RUN}', T29.split('## 出典')[1])

    def test_the_second_table_is_only_local_and_says_so(self):
        self.assertIn('| 足し方を変えた例（手元のみ） |', T29)
        self.assertIn('足し方を変えた表と境目の実験は手元だけで、1.27.2 では未実行', T29)
        self.assertIn('【未確認】どの式を取り除くかの規則', T29)

    def test_the_old_unconfirmed_items_that_were_settled_are_gone(self):
        src = T29.split('## 出典')[1]
        self.assertNotIn('1.27.2 の文面。', src)
        self.assertNotIn('`$START` は、`start` の値を表す名前に見える', src)
        self.assertIn('矛盾しない `start` や初期の式を診断つきで取り除いてよい', src)

    def test_l3_2_cites_the_runs_that_have_its_rows_and_not_the_two_that_have_none(self):
        cited = re.findall(r'(\d{11})', T32.split('- 確認日')[1].splitlines()[0])
        self.assertEqual(cited, ['52452157985', '52464546783', '52470382787', '52475830341', '52487171643', '52490696887', '52495073518', RUN])
        rows_of_the_table = {'52452157985': ('diag_run52452157985.csv', ('Grow1', 'SingFew', 'ConnDoubleFix', 'SingFixed')), '52464546783': ('diag_run52464546783.csv', ('StepTimeIf',)),
                             '52470382787': ('diag_run52470382787.csv', ('BrokenFinalRedeclare.Use',)), '52475830341': ('diag_run52475830341.csv', ('FnHoldExt',)),
                             '52487171643': ('values_run52487171643.csv', ('BrokenAssert', 'BrokenLoop', 'FnHoldExt')), '52490696887': ('values_run52490696887.csv', ('BrokenFinalRedeclare.Use',)),
                             '52495073518': ('values_run52495073518.csv', ('UnitBadOff',)), RUN: (f'diag_run{RUN}.csv', ('few -d=initialization', 'few -lv=LOG_INIT', 'nl_none -lv=LOG_NLS'))}
        for run, (name, models) in rows_of_the_table.items():
            have = {r['model'] for r in read_csv(CI / name)}
            for m in models:
                self.assertIn(m, have, (run, m))
        table_models = {m for _, ms in rows_of_the_table.values() for m in ms} - {'few -d=initialization', 'few -lv=LOG_INIT', 'nl_none -lv=LOG_NLS'}
        for run in ('52433045849', '52441958705'):
            have = {r['model'] for r in read_csv(CI / f'diag_run{run}.csv')}
            self.assertEqual(have & table_models, set(), run)         # these two runs hold the arrays models only: nothing the page quotes
            self.assertNotIn(run, T32)

    def test_the_exercise_answer_about_the_decimals_is_right(self):
        ci_t, local_t = '4.779542230744856', '4.77954223'
        self.assertTrue(ci_t.startswith(local_t))
        self.assertEqual(len(local_t.split('.')[1]), 8)
        self.assertIn('小数第 8 位（4.77954223）まで同じです', EX)
        self.assertNotIn('小数第 8 位（4.7795422）', EX)

    def test_the_exercise_numbers_of_l2_9_and_l3_2_are_the_independent_ones(self):
        self.assertAlmostEqual(IN.few_derivatives(3.0, 8.0)[0], 0.005, places=12)           # L2-9-1 (b)
        lo, hi = IN.roots_nl()
        self.assertEqual((round(lo, 4), round(hi, 4)), (-324.9332, 299.3147))                # L2-9-2 (a)
        self.assertEqual(round(float(IN.f_max(IN.Decimal(-1000))), 1), -107.3)               # (b)
        self.assertEqual(IN.KP * (IN.TSET - 0.0), 2000.0)                                    # L2-9-3
        self.assertEqual(round(float(IN.t_star()), 2), -107.72)                              # L3-2-1
        self.assertAlmostEqual(float((IN.GC / (4 * IN.GR)) ** (IN.Decimal(1) / 3)), 107.7217345, places=6)
        self.assertIn('-(1250000)^(1/3) = -107.72 K', EX)

    def test_the_spec_record_has_the_sentences_the_pages_rest_on(self):
        rows = read_csv(AUDIT / 'spec_checks.csv')
        self.assertGreaterEqual(len(rows), 12)
        text = ' '.join(r['quoted words'] for r in rows)
        for s in ('fixed defaults to true', 'may be treated as fixed with a diagnostic', 'may be removed with a diagnostic', '2n+m', 'can be disabled with -lv=-LOG_STDOUT', 'LOG_INIT_V'):
            self.assertIn(s, text)
        self.assertTrue(all(r['verdict'] for r in rows))


if __name__ == '__main__':
    unittest.main()
