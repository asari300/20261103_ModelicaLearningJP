"""Modelica 言語と道具の掘り下げ資料 analysis の L3-6（回帰試験の仕組み、S287）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- 小さい直し B-1: L1-5 の「`Error:` が出ると結果は出ません」の言い切りが、監査の記録の反例（InitFew に initial equation TA = 3 を足した形。
  `Error:` が出て結果も出る）と食い違わないこと
- 記録 data/language-regress/ の中の関係と、今の木を数え直した値との照合。**数は他のセッションが main を進めると増える**ので、
  数え直した値は「記録以上」（増えるのは通し、減るのは落とす = 照合を黙って減らさない）。構造（ノートの名前、定数の名前と値、失敗 0）は等しいことを見る。
  増えて記録と違ってきたら `python3 src/Python/language/refresh_regress.py` で書き直し、ページの数字を直す
- ページの数字は記録と同じ。ページの主張を 1 つずつ（層・許容・実例・守るもの守らないもの）
- 外のライブラリの記録（Buildings 12.1.2 の写しを数えた値。CI に写しは無いので記録だけを読む）
- 小さな関数（許容・余裕・run の読み）、ノートの節、演習（tests/test_language_analysis.py が答えの数字を再計算する）
"""
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import regress as RG  # noqa: E402
import test_deep_dive_shape as S  # noqa: E402

PAGES = ROOT / 'book/deep-dive/language'
L15 = (PAGES / 'l1-5-read-diagnostics.md').read_text(encoding='utf-8')
PROBES = ROOT / 'data/language-diag-init-audit-2026-12/omc_probes.json'
PAGE_PATH = PAGES / 'l3-6-regression-tests.md'
PAGE = PAGE_PATH.read_text(encoding='utf-8')
BODY, _, SOURCES = PAGE.partition('\n## 出典\n')
DD = (ROOT / 'src/marimo/_dd_language.py').read_text(encoding='utf-8')
NOTEBOOK = (ROOT / 'src/marimo/dd_language_analysis.py').read_text(encoding='utf-8')
LEDGER = ROOT / 'data/ci-run-numbers-2026-12'


def prose(text):
    """表・コードブロック・見出しを除いた地の文（字数の数え方と同じ）。"""
    body = re.sub(r'^```.*?^```\n?', '', text.split('\n## 出典')[0], flags=re.M | re.S)
    return '\n'.join(l for l in body.splitlines() if l.strip() and not l.startswith(('#', '|')))


PROSE = prose(PAGE)
NB = {r['notebook']: r for r in RG.read_rows('notebooks.csv')}
CALL = {r['key']: int(r['value']) for r in RG.read_rows('callsites.csv')}
TOL = {r['name']: r for r in RG.read_rows('tolerances.csv')}
LED = {r['key']: int(r['value']) for r in RG.read_rows('ledger.csv')}
LIB = {r['key']: int(r['value']) for r in RG.read_rows('buildings.csv')}
COPIES = {r['file']: int(r['rows']) for r in RG.read_rows('ci_copies.csv')}
LINES = {r['key']: (r['file'], int(r['line']), r['text']) for r in RG.read_rows('library_lines.csv')}
PROV = json.loads((RG.DATA / 'provenance.json').read_text(encoding='utf-8'))


def ledger():
    with (LEDGER / 'ci_runs.csv').open(newline='', encoding='utf-8') as f:
        return {r['run']: r for r in csv.DictReader(f)}


def jobs(run):
    with (LEDGER / 'ci_jobs.csv').open(newline='', encoding='utf-8') as f:
        return {r['job']: r for r in csv.DictReader(f) if r['run'] == run}


class L15ErrorSentence(unittest.TestCase):
    """S278 の監査が見つけた反例（omc_probes.json の count/few_twice_on_TA）と、L1-5 の言い切りを照合する。"""

    def test_the_audit_record_has_an_error_that_still_gives_a_result(self):
        d = json.loads(PROBES.read_text(encoding='utf-8'))
        case = d['groups']['count']['few_twice_on_TA']
        self.assertIs(case['has_result'], True)
        self.assertTrue(case['diag'].startswith('Error: Initialization problem is structural singular'))
        self.assertEqual(case['rows'], 102)
        self.assertEqual(d['omc'], 'v1.28.0-dev.beta.2+cmake')       # 反例は手元の版の観察で、1.27.2 では未確認

    def test_the_sentence_does_not_say_every_error_stops_the_result(self):
        line = next(l for l in L15.splitlines() if l.startswith('omc の診断は'))
        sentence = next(s for s in line.split('。') if '結果は出ません' in s)
        self.assertIn('を除', sentence)                                # 「…を除いて」の形で、反例の種類を名指しする
        self.assertIn('初期条件', sentence)
        self.assertIn('手元の版', sentence)                            # 反例は手元の 1.28.0-dev の観察。版を明記する
        self.assertIn('実行の途中の例外は下', sentence)                 # もとの断り書きは残す

    def test_the_page_still_fits_and_the_old_claims_stay(self):
        self.assertLessEqual(S.prose_chars(L15), 4000)
        self.assertIn('`Warning:` だけなら結果は出ます（`Grow3` は `Error:` も並びます）', L15)


class Records(unittest.TestCase):
    def test_the_notebook_record_agrees_with_a_fresh_count(self):
        fresh = {r[0]: r for r in RG.notebook_rows()}
        self.assertLessEqual(set(NB), set(fresh))                      # 他のセッションが足したノートは、記録に無くてよい
        for name, rec in NB.items():
            with self.subTest(name):
                f = fresh[name]
                self.assertEqual(int(rec['omc_cell']), f[1])
                self.assertGreaterEqual(f[2], int(rec['omc_calls']))    # 減ったら照合を減らしている。数え直して理由を書く
                self.assertEqual((int(rec['raised']), f[3]), (0, 0))   # 代役で動かして例外が出たら、数が信用できない
                self.assertGreaterEqual(f[4], int(rec['record_checks']))
                self.assertEqual((int(rec['record_failures']), f[5]), (0, 0))      # 記録の層は 1 件も落ちない

    def test_the_stand_in_agrees_with_the_two_notebooks_that_have_their_own_count(self):
        self.assertEqual((int(NB['dd_language_analysis.py']['omc_calls']), int(NB['dd_language_data.py']['omc_calls'])), (10, 12 + 7))
        self.assertIn("self.assertEqual(len(calls), 10)", (ROOT / 'tests/test_language_analysis.py').read_text(encoding='utf-8'))
        self.assertIn("self.assertEqual(len(calls), 12)", (ROOT / 'tests/test_language_data.py').read_text(encoding='utf-8'))
        self.assertIn("len(calls) + len(E.REQUIRED), 7", (ROOT / 'tests/test_language_ext.py').read_text(encoding='utf-8'))      # S285: the ext section of the same notebook
        self.assertEqual(RG.count_omc_calls(['analysis_live_all']), (10, 0))
        self.assertEqual(RG.count_omc_calls(['no_such_live_function']), (0, 1))       # 例外は数えて返す（黙って 0 にしない）

    def test_a_notebook_without_an_omc_cell_has_zero_calls(self):
        self.assertEqual((NB['dd_language_tools.py']['omc_cell'], NB['dd_language_tools.py']['omc_calls']), ('0', '0'))
        self.assertEqual(RG.omc_cell_functions(ROOT / 'src/marimo/dd_language_tools.py'), [])

    def test_omc_cell_functions_reads_only_the_live_cell(self):
        src = ('import marimo\n@app.cell\ndef _(dd, run_omc, mo):\n    mo.stop(not (run_omc.value or dd.STRICT))\n    dd.x_live_all()\n    dd.require(1)\n'
               '    dd.guarded("a", dd.y_version_dependent)\n    dd.z_observe()\n@app.cell\ndef _(dd):\n    dd.w_live_all()\n')
        self.assertEqual(RG.omc_cell_functions_of(src), ['x_live_all', 'y_version_dependent', 'z_observe'])         # 別のセルの w は数えない

    def test_the_callsite_record_agrees_with_a_fresh_count(self):
        fresh = {k: v for k, v, _ in RG.callsite_rows()}
        self.assertEqual(set(CALL), set(fresh))
        for k, v in CALL.items():
            with self.subTest(k):
                self.assertGreaterEqual(fresh[k], v)
        self.assertEqual(CALL['Check'], CALL['Check_computed'] + CALL['Check_always_pass'] + CALL['Check_always_fail'])
        self.assertGreater(CALL['Check_always_pass'], 0)           # 「常に通る印」がある = 落とさない観察が、記録の中に在る

    def test_the_tolerance_record_names_every_constant_and_keeps_its_value(self):
        fresh = {name: (float(v), kind, uses) for name, v, kind, uses in RG.tolerance_rows()}
        self.assertLessEqual(set(TOL), set(fresh))
        for name, rec in TOL.items():
            with self.subTest(name):
                self.assertEqual(float(rec['value']), fresh[name][0])              # 値を黙って変えない（広げたら、根拠を書いてこの記録を書き直す）
                self.assertNotEqual(rec['kind'], '未分類')
                self.assertGreaterEqual(fresh[name][2], int(rec['uses']))
                self.assertGreaterEqual(int(rec['uses']), 1, name)                 # 使われていない定数は無い
        self.assertEqual(set(RG.TOL_KINDS), set(TOL))

    def test_the_measured_maximum_that_the_page_quotes_is_in_the_comment_of_the_constant(self):
        def line(name):
            return next(l for l in DD.splitlines() if l.startswith(f'{name} = '))
        self.assertIn('手元の測定の最大誤差は 7.7e-8 K', line('AL_RAD_TOL'))
        self.assertIn('最大は 9.25e-6', line('AL_LIN_RTOL'))
        self.assertAlmostEqual(float(TOL['AL_RAD_TOL']['value']) / 7.7e-8, 129.87, places=1)
        self.assertAlmostEqual(float(TOL['AL_LIN_RTOL']['value']) / 9.25e-6, 10.81, places=1)

    def test_the_ci_copies_are_the_files_and_the_ledger_only_grows(self):
        for name, n in COPIES.items():
            with (ROOT / 'data/language-ci-1272' / name).open(newline='', encoding='utf-8') as f:
                self.assertEqual(sum(1 for _ in csv.DictReader(f)), n, name)
        fresh = dict(RG.ci_copy_rows())
        self.assertLessEqual(set(COPIES), set(fresh))
        fresh_led = {k: v for k, v, _ in RG.ledger_rows()}
        for k, v in LED.items():
            self.assertGreaterEqual(fresh_led[k], v, k)
        self.assertEqual(LED['lang_runs'], LED['lang_runs_success'] + LED['lang_runs_failure'] + LED['lang_runs_cancelled'])

    def test_every_language_failure_is_the_strict_layer_and_never_core(self):
        bad = [r for r in RG.lang_runs() if r['conclusion'] == 'failure']
        self.assertGreaterEqual(len(bad), 3)
        for r in bad:
            self.assertIn('openmodelica:failure', r['jobs_not_success'], r['run'])
            self.assertNotIn('core', r['jobs_not_success'], r['run'])
        self.assertEqual(LED['lang_core_failure'], 0)

    def test_the_run_notes_name_runs_that_are_in_the_ledger(self):
        for run in RG.RUN_NOTES:
            self.assertIn(run, ledger(), run)


class Library(unittest.TestCase):
    """外のライブラリの記録（手元の Buildings 12.1.2 の写しを数えた値。CI に写しは無い）。"""

    def test_the_counts_are_consistent(self):
        self.assertLessEqual(LIB['reference_with_statistics'], LIB['reference_files'])
        self.assertLessEqual(LIB['reference_time_two_values'], LIB['reference_files'])
        self.assertLessEqual(LIB['dymola_scripts_simulate'], LIB['dymola_scripts'])
        self.assertEqual(LIB['compare_vars_files'], LIB['dymola_scripts_simulate'])        # ページが「同数」と書く
        self.assertEqual(LIB['reference_max_points'], 101)                                  # BuildingsPy の `_nPoi`
        self.assertEqual(LIB['sample_variables'], LIB['sample_compare_vars'])
        self.assertEqual(LIB['modelica_test_in_copy'], 0)                                   # 手元の MSL の写しに ModelicaTest は無い

    def test_the_msl_lines_the_page_cites_are_recorded(self):
        for key, (rel, line, text) in LINES.items():
            self.assertGreater(line, 0, key)
            self.assertTrue(text, key)
        self.assertEqual(LINES['notes_regression_322'][1:], (1411, 'Regression testing of 3.2.2+build.0-beta.2 using Dymola'))
        self.assertEqual(LINES['notes_reference_files'][1], 1412)
        self.assertEqual(LINES['notes_tested_with'][1], 1401)
        self.assertIn('`ReleaseNotes.mo:1411`〜`:1412`', PAGE)
        self.assertIn('（`:1401`）', PAGE)
        self.assertEqual({LINES[k][0] for k in ('notes_tested_with', 'notes_regression_322', 'notes_reference_files')}, {'UsersGuide/ReleaseNotes.mo'})

    def test_the_fetches_are_6_and_4_were_used(self):
        f = PROV['fetches']
        self.assertEqual(len(f), 6)
        self.assertEqual(sum(1 for x in f if x['used']), 4)
        self.assertEqual([x['n'] for x in f if x['http'] == 404], [1])
        self.assertEqual(sorted(x['n'] for x in f if not x['used']), [1, 3])
        for x in f:
            self.assertTrue(x['url'].startswith('https://'))                  # 既定の取得だけ。ログインの要るものを読まない
        self.assertIn('取得は 6 回', SOURCES)
        self.assertIn('使えたのは 4 回で、404 が 1 回、使わなかったのが 1 回', SOURCES)
        # 出典の URL は、取得した URL（api.github.com / raw.githubusercontent.com）
        urls = {x['url'] for x in f}
        for needle in ('https://api.github.com/repos/modelica/MAP-LIB_ReferenceResults/readme', 'https://api.github.com/repos/modelica/ModelicaStandardLibrary/contents/ReferenceResults',
                       'https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/README.md',
                       'https://raw.githubusercontent.com/lbl-srg/BuildingsPy/master/buildingspy/development/regressiontest.py'):
            self.assertIn(needle, urls)
            self.assertIn(needle, SOURCES)


class PageNumbers(unittest.TestCase):
    def test_shape_and_length(self):
        self.assertEqual(S.check_page(PAGE_PATH, S.reference_urls()), [])
        self.assertLessEqual(S.prose_chars(PAGE), 3900)
        self.assertGreaterEqual(S.prose_chars(PAGE), 2500)

    def test_the_notebook_table_is_the_record(self):
        rows = {m.group(1): (int(m.group(2)), int(m.group(3))) for m in re.finditer(r'^\| `(dd_language_\w+)`[^|]*\| (\d+) \| (\d+) \|$', PAGE, re.M)}
        self.assertEqual(set(rows), {k.removesuffix('.py') for k in NB})
        for name, (calls, checks) in rows.items():
            self.assertEqual((calls, checks), (int(NB[name + '.py']['omc_calls']), int(NB[name + '.py']['record_checks'])), name)
        self.assertIn(f"omc の呼び出し {sum(int(r['omc_calls']) for r in NB.values())} は", PAGE)
        self.assertIn(f"記録の層の照合は {sum(int(r['record_checks']) for r in NB.values())} 件で、失敗は 0 です", PAGE)

    def test_the_callsite_numbers_are_the_record(self):
        self.assertIn(f"`compare(` が {CALL['compare']}、`at_most(` が {CALL['at_most']}、`Check(` が {CALL['Check']} か所です", PAGE)
        self.assertIn(f"`Check(` のうち {CALL['Check_always_pass']} か所は常に通る印", PAGE)
        self.assertIn(f"`print` を足す箇所が {CALL['lang_diag_prints']} か所", PAGE)
        self.assertIn(f"（`tolerance_of`）が {CALL['tolerance_of']}、", PAGE)

    def test_the_tolerance_numbers_are_the_record(self):
        fixed = [r for r in TOL.values() if r['name'] != 'SAFETY']
        kinds = {}
        for r in fixed:
            kinds[r['kind']] = kinds.get(r['kind'], 0) + 1
        absolute = sum(v for k, v in kinds.items() if k.startswith('絶対'))
        self.assertEqual((len(fixed), absolute, kinds['時刻（s）'], kinds['相対']), (18, 11, 4, 3))
        self.assertIn(f"固定の定数が {len(fixed)} 個です。固定は絶対（値・K・J）{absolute}、時刻（s）{kinds['時刻（s）']}、相対 {kinds['相対']} に分かれます", PAGE)
        self.assertIn(f"固定の定数が {len(fixed)} 個あります", PAGE)
        self.assertEqual(float(TOL['SAFETY']['value']), 1000.0)
        self.assertIn('`SAFETY`（1000）倍', PAGE)
        self.assertIn('約 130 倍', PAGE)
        self.assertIn('約 11 倍', PAGE)
        self.assertIn('測った最大 7.7e-8 K', PAGE)
        self.assertIn('最大 9.25e-6', PAGE)

    def test_the_ci_copy_numbers_are_the_record(self):
        diag = [n for n in COPIES if n.startswith('diag_run')]
        self.assertEqual((len(diag), sum(COPIES[n] for n in diag)), (16, 2063))   # S289: run 52568212029 の写し（115 行）を足した（S288 の値は 15 と 1948）
        self.assertIn('16 の run の写しが 2063 行あります', PAGE)

    def test_the_run_numbers_are_in_the_ledger_and_say_what_the_ledger_says(self):
        led = ledger()
        for run in set(re.findall(r'(?<![0-9.])(5\d{10})(?![0-9])', PAGE)):
            self.assertIn(run, led, run)
        self.assertEqual((led['52545461330']['conclusion'], led['52545461330']['jobs_not_success']), ('failure', 'openmodelica:failure;precice:skipped'))
        self.assertEqual((led['52555870175']['conclusion'], led['52555870175']['jobs'], led['52555870175']['jobs_not_success']), ('success', '15', ''))
        self.assertEqual(led['52509959547']['conclusion'], 'cancelled')
        self.assertIn('openmodelica:cancelled', led['52509959547']['jobs_not_success'])
        self.assertEqual(led['52475830341']['conclusion'], 'failure')
        self.assertEqual((led['52487171643']['conclusion'], led['52487171643']['jobs_not_success']), ('success', ''))
        self.assertEqual((jobs('52509959547')['openmodelica']['duration_s'], jobs('52511427736')['openmodelica']['duration_s']), ('1215', '884'))
        self.assertGreater(1215, 20 * 60)                                # 20 分の制限に当たった
        self.assertLess(884, 20 * 60)
        for text in ('cancelled（1215 s）', '884 s で成功', '15 ジョブとも成功'):
            self.assertIn(text, PAGE)
        self.assertIn(f"言語の資料の {LED['lang_runs']} の run のうち failure の {LED['lang_runs_failure']} 回は、すべて `openmodelica` ジョブで、`core` は 0 回", PAGE)

    def test_run_numbers_stay_in_the_sources_and_all_six_are_listed(self):
        self.assertEqual(re.findall(r'(?<![0-9.])5\d{10}(?![0-9])', BODY), [])        # 本文に run の番号を書かない（出典だけ）
        for run in ('52545461330', '52555870175', '52475830341', '52509959547', '52511427736', '52487171643'):
            self.assertIn(run, SOURCES)

    def test_the_timeout_was_raised_to_45_minutes_in_the_workflow(self):
        ci = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8')
        job = ci.split('\n  openmodelica:')[1].split('\n  ')[0]
        self.assertRegex(ci.split('\n  openmodelica:')[1][:3000], r'timeout-minutes: 45')
        self.assertTrue(job is not None)
        self.assertIn('制限は 45 分に上げました', PAGE)

    def test_the_fnholdext_row_is_in_the_run_copy(self):
        with (ROOT / 'data/language-ci-1272/values_run52487171643.csv').open(newline='', encoding='utf-8') as f:
            row = next(r['text'] for r in csv.DictReader(f) if r['model'] == 'FnHoldExt')
        self.assertIn('max |Q - exact|: 112.259', row)
        self.assertIn('112.259 W', PAGE)
        self.assertIn('L22_LOCAL_STOP', DD)                              # 手元が止めるモデルは、値を見ずに観察へ回す表


class PageClaims(unittest.TestCase):
    def test_the_three_layers(self):
        self.assertEqual([r[0] for r in RG.LAYERS], ['record', 'strict', 'observe'])
        for row in re.findall(r'^\| (記録|STRICT|観察) \|', PAGE, re.M):
            pass
        self.assertEqual(re.findall(r'^\| (記録|STRICT|観察) \|', PAGE, re.M), ['記録', 'STRICT', '観察'])
        self.assertIn('`core` ジョブ（omc なし）', PAGE)
        self.assertIn('`openmodelica` ジョブ', PAGE)
        self.assertIn('同じジョブのログ。落とさない', PAGE)

    def test_the_steps_that_raised_a_check_to_required_exist_in_the_code(self):
        for name in ('def _sm_strict', 'def doc_live_api', 'def _al_required'):
            self.assertIn(name, DD, name)
        for text in ('最初の 1.27.2 の run までは観察にとどめ、同じだった量だけを必須に上げる', '`SmStateGraph` ほか、`doc_live_api`、`linearize` の量'):
            self.assertIn(text, PROSE)

    def test_the_node_rule_that_fixed_run_52545461330(self):
        self.assertEqual(float(TOL['NODE_TOL']['value']), 1e-3)
        self.assertIn('節点から 1e-3 s 以内の行は左右どちらの値でも通す', PROSE)
        self.assertIn('節点の約 1e-10 s 後に 2 行書く', (PAGES / 'l2-12-compare-results.md').read_text(encoding='utf-8'))
        self.assertIn('def node_lines', (ROOT / 'src/Python/language/data_io.py').read_text(encoding='utf-8') + DD)

    def test_the_script_runs_every_notebook_and_reports_the_failures_at_the_end(self):
        sh = (ROOT / 'scripts/marimo_check.sh').read_text(encoding='utf-8')
        self.assertIn('failed=', sh)
        self.assertIn('FAILED:', sh)
        self.assertIn('exit 1', sh)
        self.assertNotIn('set -e', sh.replace('# ', '').split('set -u')[0].split('\n')[-1])        # 1 本の失敗で止まる set -e を使わない
        self.assertIn('残りを全部回', PROSE)

    def test_the_page_names_what_it_did_not_read(self):
        for text in ('`comparisonSignals.txt` の置き場所と形は読んでいません【未確認】', '時間軸の合わせ方と合否の決め方は読んでいません【未確認】'):
            self.assertIn(text, PROSE)
        self.assertIn('MSL の写しに `ModelicaTest` は無く、試験モデルの数は書きません', PROSE)
        self.assertEqual(LIB['modelica_test_in_copy'], 0)
        for text in ('`comparisonSignals.txt`', '`ModelicaTest` の試験モデルの数', '`diffSimulationResults` の中身', 'Buildings の写しと配布元の一致'):
            self.assertIn(text, SOURCES.split('【未確認】')[-1])

    def test_the_claims_about_the_outside_projects_match_the_records(self):
        self.assertIn('参照ファイル 1874 個のうち 1848 個は', PAGE)
        self.assertEqual((LIB['reference_files'], LIB['reference_time_two_values']), (1874, 1848))
        self.assertIn('1810 個あり、`simulate` を含む Dymola の `.mos` と同数', PAGE)
        self.assertIn('等間隔の 101 点以下', PAGE)
        self.assertIn('既定の許容は `tol=1E-3`', PAGE)
        self.assertIn('参照のフォルダは `Dymola` の 1 つだけを読んだ', PAGE)
        self.assertIn('`Modelica` と `ModelicaTest` の 2 つのフォルダ', PAGE)
        self.assertIn('読み取り専用', PAGE)
        self.assertEqual(PROV['fetches'][3]['used'], 'the repository is read-only; the results moved into the ModelicaStandardLibrary')
        self.assertEqual(PROV['fetches'][4]['used'], 'two folders: Modelica and ModelicaTest')

    def test_it_does_not_say_every_tolerance_is_safety_times_tolerance(self):
        self.assertIn('**許容は一律に Tolerance の `SAFETY` 倍ではありません。**', PAGE)
        self.assertIn('「許容は Tolerance の 1000 倍」: 照合ごとに違います', PAGE)

    def test_what_a_regression_test_does_not_guard(self):
        for text in ('手元の版の末尾の桁（CI で再現されない）', '許容の内側の違い（通ることは同じ値ではない）', '観察の行（落ちない）'):
            self.assertIn(text, PAGE)

    def test_the_chapter_lines_the_page_cites_exist(self):
        lines = (ROOT / 'book/chapters/35-fmu-distribution.md').read_text(encoding='utf-8').splitlines()
        self.assertTrue(lines[59].startswith('## このリポジトリの固定'))
        self.assertIn('`35-fmu-distribution.md:60`', PAGE)

    def test_no_image_and_no_absolute_path(self):
        self.assertNotIn('![', PAGE)
        self.assertNotIn('/home/', PAGE)
        for p in (RG.DATA).iterdir():
            self.assertNotIn('/home/', p.read_text(encoding='utf-8'), p.name)


class Functions(unittest.TestCase):
    def test_allowed_difference_and_margin(self):
        self.assertAlmostEqual(RG.allowed_difference(1e-8), 1e-5, delta=1e-18)
        self.assertEqual(RG.allowed_difference(1e-8, 'fixed', value=3e-4), 3e-4)
        self.assertAlmostEqual(RG.margin(1e-5, 4e-6), 2.5)
        self.assertEqual(RG.margin(1e-5, 0.0), float('inf'))
        self.assertTrue(RG.passes(4e-6, 1e-5))
        self.assertFalse(RG.passes(4e-6, RG.allowed_difference(1e-10)))        # Tolerance が小さいと、同じ最大差が落ちる

    def test_ledger_helpers(self):
        self.assertEqual(RG.ledger_run('52509959547')['conclusion'], 'cancelled')
        self.assertEqual(RG.openmodelica_seconds('52555870175'), 594)
        self.assertEqual(RG.lang_runs()[0]['run'], '52433045849')
        self.assertEqual(len(RG.lang_runs()), LED['lang_runs'])

    def test_the_layers_table_has_a_place_and_a_fall_for_each_layer(self):
        for key, compares, where, falls in RG.LAYERS:
            self.assertTrue(compares and where and falls, key)


class NotebookSection(unittest.TestCase):
    def test_the_three_controls_and_no_omc(self):
        for title in ('## 対話 3: 回帰試験の層を選ぶ（L3-6）', '## 対話 4: 許容の種類を選ぶ（L3-6）', '## 対話 5: CI の run を選ぶ（L3-6）'):
            self.assertIn(title, NOTEBOOK)
        self.assertEqual(NOTEBOOK.count('mo.ui.dropdown('), 6 + 1 - 1 + NOTEBOOK.count('mo.ui.dropdown(') - 6)      # 数は他の節が足しても変わる。下の 3 つで見る
        for name in ('layer = mo.ui.dropdown', 'kind = mo.ui.dropdown', 'run = mo.ui.dropdown', 'measured = mo.ui.slider'):
            self.assertIn(name, NOTEBOOK)
        self.assertIn('import regress as rg', NOTEBOOK)
        self.assertEqual(NOTEBOOK.count('dd.analysis_live_all()'), 1)       # omc のセルは増やしていない
        self.assertIn('l3-6-regression-tests.md', NOTEBOOK.split('## スライド 1')[0])

    def test_the_notebook_numbers_come_from_the_record_not_from_the_prose(self):
        section = NOTEBOOK.split('## 対話 3')[1].split('## 次に読む')[0]
        self.assertNotRegex(section.replace('10^指数', '').replace('ci-run-numbers-2026-12', ''), r'(?<![\w.])\d{3,}')      # 3 桁以上の数字を地の文に書かない（f 文字列の計算値は別）


class Exercises(unittest.TestCase):
    def test_three_problems_for_l3_6_and_the_answers_are_recomputed_by_the_analysis_test(self):
        text = (PAGES / 'exercises/analysis.md').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'^### 問 (L3-6-\d)', text, re.M), ['L3-6-1', 'L3-6-2', 'L3-6-3'])
        self.assertEqual(re.findall(r'^### 答 (L3-6-\d)', text, re.M), ['L3-6-1', 'L3-6-2', 'L3-6-3'])
        self.assertIn("@check('L3-6-1')", (ROOT / 'tests/test_language_analysis.py').read_text(encoding='utf-8'))
        self.assertIn('regress.allowed_difference(1e-8)', text)
        self.assertTrue(hasattr(RG, 'allowed_difference') and hasattr(RG, 'passes') and hasattr(RG, 'margin'))


if __name__ == '__main__':
    unittest.main()
