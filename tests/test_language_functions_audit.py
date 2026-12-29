"""L2-2「関数の規則」の独立の監査（S271）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- 独立の計算（data/language-functions-audit-2026-12/indep_fn.py。書き手の arrays.py を使わない）が、ページ・演習・書き手の記録と合う
- 手元の omc で足した実験（omc_probes.json。事象・record の書き換えの形・導関数の作られ方・smoothOrder・ベクトル化）が、ページの文と合う
- 仕様の節との突き合わせ（spec_checks.csv）、CI の omc 1.27.2 の写し（run 52475830341・52487171643）、台帳・字数
- ノートの新しい LANG-DIAG の行を、omc なしの代役の結果で動かす
書き手の試験（test_language_arrays_l22.py）が見ていなかった点: 事象・時刻の禁止・record の書き換えの形・導関数の作られ方・smoothOrder・
ベクトル化の大きさの違い・厳密解の独立の再計算（書き手は arrays.py の厳密解を使う）・1.27.2 の Q の値の形・演習の数字。
"""
import contextlib
import csv
import io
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
import _dd_language as dd  # noqa: E402

AUDIT = ROOT / 'data/language-functions-audit-2026-12'
PAGE = ROOT / 'book/deep-dive/language/l2-2-functions.md'
EX = ROOT / 'book/deep-dive/language/exercises/arrays.md'


def read(path):
    return Path(path).read_text(encoding='utf-8')


def csv_rows(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


PAGE_TEXT = read(PAGE)
PAGE_LINES = PAGE_TEXT.splitlines()
INDEP = {r['quantity']: float(r['value']) for r in csv_rows(AUDIT / 'indep_fn.csv')}
PROBES = json.loads(read(AUDIT / 'omc_probes.json'))
RECORD_DATA = {r['model']: r for r in csv_rows(ROOT / 'data/language-arrays/l22_counts.csv')}


def e1(x):
    m, _, e = f'{float(x):.1e}'.partition('e')
    return f'{m}e{int(e)}'


def prose_chars(text):
    body = text.split('\n## 出典')[0]
    body = re.sub(r'^```.*?^```\n?', '', body, flags=re.M | re.S)
    return sum(len(re.sub(r'\s', '', l)) for l in body.splitlines() if l.strip() and not l.startswith(('#', '|')))


class IndependentNumbers(unittest.TestCase):
    """書き手の arrays.py を使わない計算（indep_fn.py。omc の結果の csv の全部の行を、別に書いた厳密解と比べた）。"""

    def test_the_wall_and_the_array_output_from_first_principles(self):
        r = [0.1 / 1.4, 0.1 / 0.8, 0.05 / 0.12]
        g3, g2 = 1 / sum(r), 1 / sum(r[:2])
        self.assertAlmostEqual(INDEP['wall_G3'], g3, places=12)
        self.assertAlmostEqual(INDEP['wall_G2'], g2, places=12)
        for want in (f'{g3:.3f}', f'{g2:.3f}', f'{2e4 / g3:.0f}', f'{2e4 / g2:.0f}'):
            self.assertIn(want, PAGE_TEXT)
        self.assertIn(f"{e1(INDEP['wall_err_T3'])} K と {e1(INDEP['wall_err_T2'])} K", PAGE_TEXT)
        for i, shown in enumerate(('0.0714', '0.125', '0.4167')):
            self.assertIn(shown, PAGE_TEXT)
            self.assertAlmostEqual(INDEP[f'arrayout_R{i + 1}'], r[i], places=12)
        self.assertLess(INDEP['arrayout_err_T'], 1e-9)

    def test_the_record_function_and_the_time_constants(self):
        self.assertAlmostEqual(INDEP['record_G'], 14, places=9)
        self.assertAlmostEqual(INDEP['record_Gt'], 28, places=9)
        self.assertAlmostEqual(INDEP['record_C'], 2240 * 840 * 0.1, places=6)
        self.assertAlmostEqual(INDEP['record_tau'], 13440, places=6)
        self.assertAlmostEqual(INDEP['record_tau_thin'], 3360, places=6)
        self.assertAlmostEqual(INDEP['record_tau'] / INDEP['record_tau_thin'], 4, places=9)
        for shown in ('13440 s と 3360 s', '4 分の 1', f"{e1(INDEP['record_err_T'])} K と {e1(INDEP['record_err_Tt'])} K"):
            self.assertIn(shown, PAGE_TEXT)
        for q in ('recordout_err_T', 'recordout_err_Tt'):
            self.assertLess(INDEP[q], 1e-9 * 2)

    def test_the_record_copy_gives_the_unchanged_layer_and_the_page_says_047_k(self):
        self.assertEqual(f"{INDEP['recordcopy_err_Tt_vs_half']:.2f}", '0.47')
        self.assertIn('最大 0.47 K', PAGE_TEXT)
        self.assertLess(INDEP['recordcopy_err_Tt_vs_unchanged'], 1e-9)       # 薄い層の温度は、厚いままの層の厳密解と一致する = 書き換えが効いていない

    def test_the_three_calls_of_psat_and_the_relative_error(self):
        def psat(tc, a=17.62, b=243.12, p0=611.2):
            return p0 * math.exp(a * tc / (b + tc))
        for key, want in (('psat_default', psat(20)), ('psat_named', psat(20, b=237.7, a=17.27)), ('psat_full', psat(20, 17.62, 243.12, 600.0))):
            self.assertAlmostEqual(INDEP[key], want, places=9)
            self.assertIn(f'{want:.1f} Pa', PAGE_TEXT)
        for m in ('FnDefaults', 'FnInline'):
            for col in ('pDefault', 'pNamed', 'pFull'):
                self.assertEqual(e1(INDEP[f'{m}_err_{col}_rel']), '4.5e-10')
        self.assertEqual(INDEP['inline_vs_defaults_max_diff'], 0.0)
        for i, shown in enumerate(('872', '1702', '3160')):
            self.assertEqual(f"{INDEP[f'vector_ps{i + 1}']:.0f}", shown)
            self.assertEqual(e1(INDEP[f'vector_err_p{i + 1}_rel']), '4.2e-10')
        self.assertIn('872・1702・3160 Pa', PAGE_TEXT)

    def test_the_interpolation_against_the_piecewise_exact_solution(self):
        self.assertEqual(e1(INDEP['interp_err_T']), '8.1e-10')
        self.assertIn('8.1e-10 K', PAGE_TEXT)

    def test_the_hold_table_of_the_page_is_the_independent_one_on_every_row(self):
        for m in ('FnHoldSmooth', 'FnHoldRamp', 'FnHoldNoDer', 'FnHoldInterp', 'FnHoldExtDer'):
            line = next(l for l in PAGE_LINES if l.startswith(f'| {m} '))
            self.assertIn(f"{e1(INDEP[f'{m}_err_Q'])} W", line, m)
            self.assertLess(INDEP[f'{m}_err_T'], 1e-13, m)
            self.assertEqual(INDEP[f'{m}_rows'], 242.0 if m in ('FnHoldInterp', 'FnHoldExtDer') else (146.0 if m == 'FnHoldSmooth' else 182.0), m)       # どれも 1 行余る（終わりの時刻が 2 回）
        self.assertAlmostEqual(INDEP['FnHoldExtDer_Q_max'], INDEP['FnHoldExt_exact_Q_max'], delta=1e-10)
        # 角（折れ線の境界）の行は、どちらの側の Q でも受ける。Q が不連続なので「厳密」を一意に決められない行
        self.assertIn('2 corner rows', next(r for r in csv_rows(AUDIT / 'indep_fn.csv') if r['quantity'] == 'FnHoldRamp_err_Q')['note'])
        self.assertIn('5 corner rows', next(r for r in csv_rows(AUDIT / 'indep_fn.csv') if r['quantity'] == 'FnHoldInterp_err_Q')['note'])

    def test_the_exact_q_of_the_external_hold_and_the_1272_value(self):
        # 厳密解の Q の範囲（1.148〜62.69 W）は、CI のログの exact Q min・max と同じ
        self.assertEqual(f"{INDEP['FnHoldExt_exact_Q_min']:.6g}", '1.14817')
        self.assertEqual(f"{INDEP['FnHoldExt_exact_Q_max']:.6g}", '62.6877')
        # 1.27.2 の Q の最小・最大 ±111.111 は、C × 4 K / 3600 s
        self.assertAlmostEqual(INDEP['FnHoldExt_C_times_4K_over_3600s'], 1e5 * 4 / 3600, places=9)
        self.assertEqual(f"{INDEP['FnHoldExt_C_times_4K_over_3600s']:.6g}", '111.111')
        # 同じ 111.111 は、FnHoldRamp の傾きの区間の Q でもある（C × (22 - 18) / 3600）。偶然の一致で、1.27.2 が ramp の導関数を使ったという意味ではない
        self.assertAlmostEqual(INDEP['FnHoldRamp_Q_max'], 1e5 * 4 / 3600, places=6)

    def test_the_numbers_of_the_exercises(self):
        r = 0.2 / 1.4 + 0.05 / 0.04
        self.assertEqual((f'{r:.4f}', f'{1 / r:.4f}', f'{2e4 * r:.0f}'), ('1.3929', '0.7179', '27857'))
        for want in ('1.3929', '0.7179', '27857', '約 7.7 時間'):
            self.assertIn(want, read(EX))
        self.assertAlmostEqual(2e4 * r / 3600, 7.7, delta=0.05)
        p20, p25 = INDEP['psat_default'], 611.2 * math.exp(17.62 * 25 / (243.12 + 25))
        self.assertEqual((f'{p20:.1f}', f'{p25:.1f}', f'{p25 / p20:.4f}'), ('2332.6', '3160.1', '1.3547'))
        self.assertEqual(f"{INDEP['psat_named'] - p20:.1f}", '2.3')
        for want in ('2332.6', '3160.1', '1.3547', '2334.9', '2.3 Pa'):
            self.assertIn(want, read(EX))


class Probes(unittest.TestCase):
    """手元の omc 1.28.0-dev.beta.2 で足した実験（omc_probes.json）。"""

    def test_the_version_of_the_probes(self):
        self.assertIn('1.28.0-dev', PROBES['omc'])

    def test_if_inside_a_function_makes_no_event_and_the_same_if_in_the_model_does(self):
        ev = PROBES['events']
        for cls in ('TimeFn', 'StateFn'):
            self.assertEqual((ev[cls]['state_events'], ev[cls]['time_events']), (0, 0), cls)
        self.assertEqual((ev['TimeInline']['state_events'], ev['TimeInline']['time_events']), (0, 2))       # time <= 3600 と time >= 7200
        self.assertEqual((ev['StateInline']['state_events'], ev['StateInline']['time_events']), (1, 0))      # T < 0.5 を 1 回またぐ
        for cls in ('TimeFn', 'TimeGen', 'TimeInline', 'StateFn', 'StateGen', 'StateInline'):
            self.assertTrue(ev[cls]['has_result'], cls)
            self.assertEqual(ev[cls]['warnings'], [], cls)
        self.assertIn('事象は 2 回（時刻）と 1 回（状態）数えられ、関数の中では 0 回で', PAGE_TEXT)

    def test_generate_events_true_does_not_make_events_in_this_version_although_the_specification_says_it_does(self):
        ev = PROBES['events']
        self.assertEqual((ev['TimeGen']['state_events'], ev['TimeGen']['time_events']), (0, 0))
        self.assertEqual((ev['StateGen']['state_events'], ev['StateGen']['time_events']), (0, 0))
        self.assertIn('`GenerateEvents = true` を付けても 0 回', PAGE_TEXT)
        spec = [r for r in csv_rows(AUDIT / 'spec_checks.csv') if 'GenerateEvents = true' in r['claim']][0]
        self.assertIn('従わない', spec['verdict'])

    def test_the_record_copy_forms_that_work_and_that_do_not(self):
        rc = PROBES['record_copy']
        works = {k for k, v in rc.items() if v['Par']['Gt'][-1] == 28.0}
        self.assertEqual(works, {'B', 'D', 'E'})                       # 全要素を個別に、局所変数で変えてから渡す、record の生成関数
        for k, v in rc.items():
            self.assertEqual(v['Par']['G'], [14.0, 14.0, 14.0], k)      # 元の層（パラメータ）はどの形でも 14
            # 変数の record（d = 0.1 + 0.1 time）でも、パラメータと同じ結果（効く形は Gt = 2 G、効かない形は Gt = G）
            for g, gt in zip(v['Var']['G'], v['Var']['Gt']):
                self.assertAlmostEqual(gt, 2 * g if k in works else g, places=9, msg=k)
        for k in ('A', 'F', 'H', 'I'):
            self.assertEqual(rc[k]['Par']['Gt'], [14.0, 14.0, 14.0], k)  # 1 要素を変える前に、全体を出力へ代入した形は、書き換えが落ちる
        self.assertEqual(rc['C']['Par']['Gt'][-1], 14.0)                 # 先に d を変えて、あとで全体を代入する形は、仕様でも d が上書きされて 14
        for k, v in rc.items():
            self.assertEqual(v['Par']['messages'] + v['Var']['messages'], [], k)       # 警告も出ない（黙って効かない）

    def test_the_page_table_of_the_record_forms_is_the_probe(self):
        rows = {l.split('|')[1].strip(): l.split('|')[2].strip() for l in PAGE_LINES if l.startswith('| `') and ('half' in l or 'tmp' in l)}
        want = {'A': ('half := lay; half.d := lay.d / 2;', 'しない'), 'F': ('output Layer half = lay;', 'しない'), 'H': ('half := lay; half.d := half.d / 2;', 'しない'),
                'B': ('half.k := lay.k;', 'した'), 'D': ('tmp := lay;', 'した'), 'E': ('half := Layer(k = lay.k', 'した'), 'C': ('half.d := lay.d / 2; half := lay;', 'しない')}
        self.assertEqual(len(rows), 7)
        rc = PROBES['record_copy']
        for k, (head, verdict) in want.items():
            line = [(a, b) for a, b in rows.items() if head in a]
            self.assertEqual(len(line), 1, k)
            self.assertTrue(line[0][1].startswith(verdict), k)
            self.assertEqual(line[0][1].startswith('した'), rc[k]['Par']['Gt'][-1] == 28.0, k)

    def test_the_first_dump_of_the_back_end_already_has_no_call_for_the_failing_form(self):
        d = PROBES['first_backend_dump']
        for k in ('A', 'F', 'H'):
            self.assertEqual(d[k], ['thin.d = conc.d'], k)             # 呼び出しが消え、元の層の d が写されている
        self.assertEqual(d['E'], ['thin.d = 0.5 * conc.d'])            # 生成関数の形は、呼び出しが展開されて半分の d になる
        for k in ('B', 'D'):
            self.assertEqual(d[k], [], k)                              # 効く 2 つの形は、thin.d の式が無い = 関数の呼び出しが残っている（展開されていない）
        self.assertIn('どの段で書き換えが落ちたかは【未確認】', PAGE_TEXT)

    def test_how_the_differentiated_function_was_made(self):
        dv = PROBES['derivative']
        self.assertEqual(dv['FnHoldSmooth']['functions_in_generated_c'], ['omc_FnHoldSmooth_sched'])
        self.assertEqual(dv['FnHoldSmooth']['derivative_functions_called_by_the_model'], [])         # 関数は展開され、導関数は式で作られた
        self.assertIn('cos(', dv['FnHoldSmooth']['derivative_of_T_in_the_initialization_code'])
        self.assertEqual(dv['FnHoldRamp']['derivative_functions_called_by_the_model'], ['omc_FnHoldRamp_ramp__der'])         # 書いた導関数
        self.assertEqual(dv['FnHoldExtDer']['derivative_functions_called_by_the_model'], ['omc_FnHoldExtDer_erfC__der'])
        for m in ('FnHoldNoDer', 'FnHoldInterp', 'HoldRampSO'):
            called = dv[m]['derivative_functions_called_by_the_model']
            self.assertEqual(len(called), 1, m)
            self.assertIn('DER', called[0], m)                                                        # omc が $DER$ の関数を作って呼んだ
        for m in ('FnHoldExt', 'HoldExtSO'):
            self.assertEqual(dv[m]['functions_in_generated_c'], [], m)
            self.assertTrue(any('is non-existent' in x for x in dv[m]['messages']), m)
            self.assertTrue(any('Pantelides' in x for x in dv[m]['messages']), m)
        self.assertAlmostEqual(PROBES['smoothorder']['HoldRampSO']['Q_max'], 1e5 * 4 / 3600, places=9)
        self.assertFalse(PROBES['smoothorder']['HoldExtSO']['has_result'])
        self.assertIn('`smoothOrder = 2` を付けた `external` の erf も止めました', PAGE_TEXT)

    def test_the_counts_of_equations_agree_with_the_hand_prediction(self):
        for m, n in PROBES['counts'].items():
            self.assertEqual(n, int(RECORD_DATA[m]['predicted_equations']), m)
            self.assertEqual(n, int(RECORD_DATA[m]['equations']), m)

    def test_vectorization_rules(self):
        v = PROBES['vector']
        self.assertEqual([v['SameSize']['last_row'][f's[{i}]'] for i in (1, 2, 3)], [11.0, 22.0, 33.0])
        self.assertEqual([v['ArrayAndScalar']['last_row'][f's[{i}]'] for i in (1, 2, 3)], [11.0, 12.0, 13.0])
        # 12.4.6 の 4 番目の手順: 大きさの違う配列は不正。手元の版は検査して止めず、3 つ目の要素に何かを足した値を出す
        self.assertTrue(v['SizeMismatch']['has_result'])
        self.assertEqual(v['SizeMismatch']['messages'], [])
        self.assertEqual(v['SizeMismatch']['last_row']['s[3]'], 3.0)
        self.assertFalse(v['TwoOutputs']['has_result'])
        self.assertTrue(any('Type mismatch' in m for m in v['TwoOutputs']['messages']))


class SpecChecks(unittest.TestCase):
    """仕様 3.6 の原文（12 章・3 章・11 章。取得は 3 回）と、ページの文の突き合わせ（spec_checks.csv）。"""

    def test_the_table(self):
        rows = csv_rows(AUDIT / 'spec_checks.csv')
        self.assertEqual(len(rows), 23)
        self.assertEqual([int(r['id']) for r in rows], list(range(1, 24)))
        verdicts = {}
        for r in rows:
            verdicts[r['verdict']] = verdicts.get(r['verdict'], 0) + 1
        self.assertEqual(verdicts, {'合う': 18, '合う（仕様より緩い）': 2, '合う（仕様）・手元の omc は従わない': 1, '一部合う': 1, '節が見つからない': 1})
        for r in rows:
            if r['page_line'].isdigit():
                self.assertTrue(PAGE_LINES[int(r['page_line']) - 1].strip(), r['id'])

    def test_the_lines_of_the_table_hold_the_claims(self):
        marks = {1: '`protected`', 6: '`time`', 7: '`if`', 8: '`GenerateEvents = true`', 11: '`FnRecordCopy`', 15: '指数の低減', 16: '`smoothOrder`', 19: '`Inline = true`', 21: '`impure`'}
        for r in csv_rows(AUDIT / 'spec_checks.csv'):
            if int(r['id']) in marks:
                self.assertIn(marks[int(r['id'])], PAGE_LINES[int(r['page_line']) - 1] if r['page_line'].isdigit() else '', r['id'])

    def test_time_is_decided_by_chapter_3_and_the_unconfirmed_note_is_gone_from_the_body(self):
        body = PAGE_TEXT.split('\n## 出典\n')[0]
        self.assertNotIn('どこで禁じられているかは【未確認】', PAGE_TEXT)
        self.assertIn('（3.6.7）[1237]', body)
        self.assertIn('禁止の一覧（12.2）に `time` は無く', body)
        self.assertIn('関数での使用を禁じる文は見つかりませんでした', body)

    def test_the_references_in_the_ledger_and_the_table_of_counts(self):
        ledger = {s['id']: s for s in json.loads(read(ROOT / 'doc/research/sources-book.json'))['sources']}
        for i, url in ((1237, 'operators-and-expressions'), (1238, 'statements-and-algorithm-sections')):
            self.assertTrue(ledger[i]['url'].endswith(f'/maint/3.6/{url}.html'))
            self.assertEqual(ledger[i]['read_level'], 'partial')
            self.assertIn('S271', ledger[i]['checks'][0]['how'])
            self.assertIn(f'[{i}]', PAGE_TEXT)
            self.assertRegex(read(ROOT / 'book/references.md'), rf'(?m)^\[{i}\] https://specification\.modelica\.org/maint/3\.6/{url}\.html .*〔一部、2026-12-29〕$')
        self.assertTrue(any('S271' in c['how'] for c in ledger[1200]['checks']))
        counts = read(ROOT / 'book/references.md')
        n_partial = sum(1 for s in ledger.values() if s.get('read_level') == 'partial')
        self.assertGreater(n_partial, 100)
        self.assertRegex(counts, r'\| `一部` \|[^\n]*\| 1[2-9]\d \|')


class Ci1272(unittest.TestCase):
    """CI の omc 1.27.2 の run 52475830341 と 52487171643 の写し。"""

    @staticmethod
    def copy(run):
        return csv_rows(ROOT / f'data/language-ci-1272/diag_run{run}.csv')

    def test_the_second_copy_differs_from_the_first_by_the_one_line_of_the_values(self):
        a, b = self.copy('52475830341'), self.copy('52487171643')
        extra = [r for r in b if r not in a]
        self.assertEqual(len(b) - len(a), 1)
        self.assertEqual([(r['model'], r['line']) for r in extra], [('FnHoldExt', '6')])
        self.assertEqual([r for r in a if r not in b], [])
        for bad in ('/home/', 'jenkins', '/runner', '@users.noreply'):
            self.assertNotIn(bad, '\n'.join(r['text'] for r in b))

    def test_the_values_of_the_1272_run_and_the_page(self):
        line = [r['text'] for r in self.copy('52487171643') if r['model'] == 'FnHoldExt' and r['text'].startswith('rows:')][0]
        m = re.fullmatch(r'rows: (\d+), max \|T - exact\|: ([0-9.e+-]+), max \|Q - exact\|: ([0-9.]+) \(rows measured (\d+)\), Q min: (-?[0-9.]+), Q max: ([0-9.]+), exact Q min: ([0-9.]+), exact Q max: ([0-9.]+)', line)
        self.assertTrue(m, line)
        rows, et, eq, measured, qmin, qmax, xmin, xmax = m.groups()
        self.assertEqual((rows, measured), ('242', '242'))
        self.assertLess(float(et), 1e-13)
        self.assertEqual((float(qmin), float(qmax)), (-111.111, 111.111))
        self.assertEqual(f"{INDEP['FnHoldExt_exact_Q_min']:.6g} {INDEP['FnHoldExt_exact_Q_max']:.6g}", f'{xmin} {xmax}')
        # 最大のずれ 112.259 = 1.27.2 の Q の最小 -111.111 と、厳密解の最小 1.14817 の差（厳密解が最小の行で Q が負の側に出た）。最大に近い側（111.111 と 62.69 の差 48.4）ではない
        self.assertAlmostEqual(float(eq), 111.111 + float(xmin), places=3)
        self.assertEqual(eq, '112.259')
        for want in ('52487171643', '112.259', '-111.111', '111.111', '1.148〜62.69', '242 行', 'C × 4 / 3600 = 111.111 W'):
            self.assertIn(want, PAGE_TEXT)

    def test_the_page_cites_the_three_runs_and_no_other(self):
        self.assertEqual(set(re.findall(r'(?<![0-9.])(\d{11})(?![0-9])', PAGE_TEXT)), {'52475830341', '52487171643', '52516679096'})      # S279 が 52516679096 を足した
        self.assertIn('main の d731e01', PAGE_TEXT)

    def test_the_run_is_in_the_ledger(self):
        runs = {r['run']: r for r in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        r = runs['52487171643']
        self.assertEqual((r['sha'], r['branch'], r['conclusion'], r['jobs'], r['jobs_not_success']), ('d731e01', 'main', 'success', '15', ''))
        jobs = [j for j in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if j['run'] == '52487171643']
        self.assertEqual(len(jobs), 15)
        self.assertTrue(all(j['conclusion'] == 'success' for j in jobs))
        self.assertEqual(next(j for j in jobs if j['job'] == 'openmodelica')['job_id'], '162375980435')
        self.assertIn('run 52487171643', read(ROOT / 'data/language-ci-1272/provenance.md'))


class Notebook(unittest.TestCase):
    """ノートが次の run のログに出す LANG-DIAG の行（S271）を、omc なしの代役の結果で。"""

    def sawtooth(self):
        t = [60.0 * i for i in range(241)]
        q = [111.111 if i % 2 == 0 else -111.111 for i in range(241)]
        return {'time': t, 'T': [20.0 + 2e-3 * i for i in range(241)], 'Q': q, 'der(T)': [v / 1e5 for v in q]}

    def test_the_shape_of_q_is_printed_for_the_values_that_1272_gave(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            dd._l22_print_q_shape('FnHoldExt', self.sawtooth())
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 4)
        self.assertTrue(all(l.startswith('LANG-DIAG|FnHoldExt|') for l in lines))
        self.assertIn('Q rows: positive 121, negative 120, zero 0; distinct |Q| (1), most frequent: 111.1 x241', lines[0])
        self.assertIn('sign or zero changes: 240, first at t = 60', lines[0])
        self.assertIn('0:111.1, 720:111.1', lines[1])
        self.assertIn('max |C der(T) - Q| over the rows: 0', lines[2])
        self.assertIn('C dT/dt by the finite difference of the T column: min 3.33333, max 3.33333', lines[3])
        for l in lines:
            self.assertNotIn('Error:', l)

    def test_it_does_not_fail_without_a_der_column_or_with_two_rows(self):
        res = {'time': [0.0, 1.0], 'T': [1.0, 2.0], 'Q': [0.0, 5.0]}
        with contextlib.redirect_stdout(io.StringIO()) as out:
            dd._l22_print_q_shape('FnHoldExt', res)
        self.assertEqual(len(out.getvalue().splitlines()), 3)

    def test_the_record_copy_values_are_printed_or_the_columns_are_told(self):
        res = {'time': [0.0, 1.0], 'T': [0.0, 0.5], 'Tt': [0.0, 0.5], 'G': [14.0, 14.0], 'Gt': [14.0, 14.0], 'Ct': [188160.0, 188160.0]}
        with contextlib.redirect_stdout(io.StringIO()) as out:
            dd._l22_print_record_copy(res)
            dd._l22_print_record_copy(None)
            dd._l22_print_record_copy({'time': [0.0], 'T': [0.0]})
        a, b, c = out.getvalue().splitlines()
        self.assertEqual(a, 'LANG-DIAG|FnRecordCopy|rows: 2, G: 14, Gt: 14 (28 if the change takes effect, 14 if not), Ct: 188160 (94080 or 188160), T - Tt at the last row: 0')
        self.assertEqual(b, 'LANG-DIAG|FnRecordCopy|no value: no result')
        self.assertTrue(c.startswith('LANG-DIAG|FnRecordCopy|no value: columns time, T'))

    def test_the_new_lines_are_printed_in_the_version_dependent_cell_and_never_fail_it(self):
        base = None
        sys.path.insert(0, str(ROOT / 'tests'))
        import test_language_arrays_l22 as w
        base = w.fake_run()
        saw = self.sawtooth()

        def run(share, model, mods='', simulate=True, flags=''):
            r = base(share, model, mods, simulate, flags)
            if model == 'FnHoldExt':
                r = {**r, 'ok': True, 'result': saw}
            if model == 'FnRecordCopy':
                r = {**r, 'result': {**r['result'], 'G': [14.0] * 61, 'Gt': [14.0] * 61, 'Ct': [188160.0] * 61}}
            return r
        out = io.StringIO()
        with mock.patch.object(dd, 'run_language_model', run), contextlib.redirect_stdout(out):
            checks = dd.arrays_l22_version_dependent()
        self.assertEqual(dd.failures(checks), [], [dd.describe(c) for c in dd.failures(checks)])
        text = out.getvalue()
        for word in ('LANG-DIAG|FnHoldExt|rows: 241', 'LANG-DIAG|FnHoldExt|Q rows:', 'LANG-DIAG|FnHoldExt|Q samples', 'LANG-DIAG|FnHoldExt|max |C der(T) - Q|', 'LANG-DIAG|FnRecordCopy|rows: 61, G: 14, Gt: 14'):
            self.assertIn(word, text)


class PageAndShare(unittest.TestCase):
    def test_the_page_stays_within_the_limit_and_keeps_the_shape(self):
        n = prose_chars(PAGE_TEXT)
        self.assertGreaterEqual(n, 2500)
        self.assertLessEqual(n, 4000)

    def test_the_share_holds_the_probe_models_the_audit_wrote(self):
        for name in ('Events', 'RecordCopy', 'SmoothOrder', 'Vector'):
            text = read(AUDIT / f'probes/{name}.mo')
            self.assertTrue(text.startswith('within ;'), name)
            self.assertIn(f'package {name}', text)
        text = read(AUDIT / 'probes/RecordCopy.mo')
        self.assertEqual(text.count('function halved'), 8)
        self.assertEqual(text.count('  model Par'), 8)
        self.assertEqual(text.count('  model Var'), 8)

    def test_no_absolute_path_or_login_in_the_records(self):
        for p in list(AUDIT.glob('*.json')) + list(AUDIT.glob('*.csv')) + list(AUDIT.glob('probes/*.mo')):          # .py は、版を伏せる正規表現に /home/ を含むので除く
            text = read(p)
            for bad in ('/home/', '/tmp/', '@users.noreply'):
                self.assertNotIn(bad, text, p.name)


if __name__ == '__main__':
    unittest.main()
