"""L3-3 外部関数（S285）の試験。omc を呼ばない。記録（data/language-data/ext/）・モデルと C のソース・ページの主張・ノートの照合（代役の結果）・演習。

- モデル: src/Modelica/language-experiments/data/ext/ の 7 つ（動く 4・壊した 3）と C のヘッダ。コンパイルした物（.o・.so・.a・生成した .c）をコミットしていない
- 記録: runs.csv・broken.csv・object.csv・generated.txt・provenance.json が、ページの数字と合う
- ext.py: 厳密解・誤差・止まった段の読み取り・行優先の添字
- ノート: STRICT の必須は、Include に C を書いた 3 つの T の厳密解との最大誤差と T と Tmo の最大差だけ。壊した 3 つ・ヘッダから読む形・ExternalObject の回数は LANG-DIAG に出すだけ
- ページの主張（主張の試験）: 地の文の定性的な主張を 1 つずつ
"""
import csv
import io
import json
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
import ext as E  # noqa: E402
import _dd_language as dd  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

MO = ROOT / 'src/Modelica/language-experiments/data/ext'
REC = ROOT / 'data/language-data/ext'
PAGE = ROOT / 'book/deep-dive/language/l3-3-external-functions.md'
TEXT = PAGE.read_text(encoding='utf-8')
BODY = TEXT.split('\n## 出典')[0]
SRC = TEXT.split('\n## 出典')[1]
NOTE = (ROOT / 'src/marimo/dd_language_data.py').read_text(encoding='utf-8')


def rows(name):
    with (REC / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def rows_of(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


RUNS = {r['model']: r for r in rows('runs.csv')}
BROKEN = {r['model']: r for r in rows('broken.csv')}


def sci(x):
    """4.75767692e-09 -> '4.8e-9' (the form of the page: two significant digits, no zero padding of the exponent)."""
    m, e = f'{float(x):.1e}'.split('e')
    return f'{m}e{int(e)}'


class Files(unittest.TestCase):
    def test_the_models_and_the_c_sources_are_committed(self):
        names = {p.name for p in MO.glob('*.mo')}
        self.assertEqual(names, {'ExtLoss.mo', 'ExtLossH.mo', 'ExtInterp.mo', 'ExtObject.mo', 'BrokenExtType.mo', 'BrokenExtName.mo', 'BrokenExtC.mo'})
        self.assertEqual(set(E.RUNS) | set(E.BROKEN), {n[:-3] for n in names})
        header = (MO / 'Resources/Include/ext_loss.h').read_text(encoding='utf-8')
        self.assertIn('static double ext_loss(double G, double Ti, double To)', header)
        self.assertLess(len(header.splitlines()), 20)

    def test_nothing_compiled_or_generated_is_committed(self):
        for folder in (MO, REC):
            bad = [p.name for p in folder.rglob('*') if p.is_file() and (p.suffix in {'.o', '.so', '.a', '.c', '.dll', '.exe', '.makefile', '.libs'} or p.name.endswith('_res.csv'))]
            self.assertEqual(bad, [], folder)

    def test_the_models_do_not_use_the_standard_library_and_have_no_absolute_path(self):
        for p in MO.glob('*.mo'):
            text = p.read_text(encoding='utf-8')
            self.assertIsNone(re.search(r'\bModelica\.\w', text), p.name)        # 07 章の見張り（ModelicaFormatMessage・ModelicaUtilities.h は関数名とヘッダ名で、`Modelica.` ではない）
            self.assertNotIn('/home/', text)
            self.assertNotIn('uses(', text, p.name)

    def test_the_experiment_annotations_are_the_runs_of_the_record(self):
        for model, (stop, n) in {**E.RUNS, **E.BROKEN}.items():
            e = dd.experiment_of('data/ext', model)
            self.assertEqual((e['stop'], e['tolerance'], round((e['stop'] - e['start']) / e['interval'])), (stop, E.TOLERANCE, n), model)

    def test_the_working_models_hold_the_c_the_page_shows(self):
        loss = (MO / 'ExtLoss.mo').read_text(encoding='utf-8')
        self.assertIn('annotation(Include = "static double ext_loss(double G, double Ti, double To)', loss)
        self.assertIn('external "C" q = ext_loss(G, Ti, To)', loss)
        self.assertIn('return G * (Ti - To);', loss)
        hdr = (MO / 'ExtLossH.mo').read_text(encoding='utf-8')
        self.assertIn('Include = "#include \\"ext_loss.h\\""', hdr)
        self.assertIn('IncludeDirectory = "modelica://ExtLossH/Resources/Include"', hdr)
        self.assertNotIn('static double', hdr)
        interp = (MO / 'ExtInterp.mo').read_text(encoding='utf-8')
        self.assertIn('external "C" v = ext_interp(x, y, size(x, 1), u)', interp)
        self.assertIn('static double ext_interp(const double *x, const double *y, size_t n, double u)', interp)

    def test_the_external_object_has_exactly_a_constructor_and_a_destructor_and_each_function_has_its_include(self):
        text = (MO / 'ExtObject.mo').read_text(encoding='utf-8')
        cls = re.search(r'class ExtTab.*?end ExtTab;', text, re.S).group(0)
        self.assertIn('extends ExternalObject;', cls)
        self.assertEqual(re.findall(r'^    function (\w+)', cls, re.M), ['constructor', 'destructor'])
        self.assertEqual(text.count('annotation(Include ='), 3)             # constructor・destructor・readTab（Include の無い関数には extern の宣言が作られ、static の定義とぶつかった）
        self.assertIn('malloc(', cls)
        self.assertIn('free(t->x);', cls)
        self.assertIn('ModelicaFormatMessage(', cls)
        self.assertEqual(cls.count('malloc('), 2)
        self.assertGreaterEqual(cls.count('free('), 3)                       # 失敗の分岐の 1 つと、destructor の 2 つ

    def test_the_broken_models_differ_from_the_working_one_in_one_place_each(self):
        base = (MO / 'ExtLoss.mo').read_text(encoding='utf-8')
        typ = (MO / 'BrokenExtType.mo').read_text(encoding='utf-8')
        self.assertIn('static double ext_loss(double G, const double *Ti, double To)', typ)
        self.assertIn('return G * (Ti[0] - To);', typ)
        name = (MO / 'BrokenExtName.mo').read_text(encoding='utf-8')
        self.assertIn('annotation(Include = "double ext_missing(double G, double Ti, double To);");', name)
        self.assertNotIn('return', name.split('end lossC;')[0])             # 定義が無い
        syn = (MO / 'BrokenExtC.mo').read_text(encoding='utf-8')
        self.assertIn('return G * (Ti - To;', syn)
        self.assertIn('return G * (Ti - To);', base)


class Record(unittest.TestCase):
    def test_the_working_models(self):
        self.assertEqual(list(RUNS), ['ExtLoss', 'ExtLossH', 'ExtInterp', 'ExtObject'])
        want = {'ExtLoss': ('4', '4', '22'), 'ExtLossH': ('4', '4', '22'), 'ExtInterp': ('6', '6', '182'), 'ExtObject': ('6', '6', '182')}
        for m, r in RUNS.items():
            self.assertEqual((r['equations'], r['variables'], r['rows']), want[m], m)
            self.assertIn('1.28.0-dev.beta.2', r['omc'])
            self.assertLess(float(r['max_T_error_all_rows']), 1e-7, m)
            self.assertEqual(float(r['max_T_minus_Tmo']), 0.0, m)
        for m in E.TABLE_MODELS:
            self.assertEqual((float(RUNS[m]['max_Tout_minus_ToutMo']), float(RUNS[m]['max_Q_minus_QMo'])), (0.0, 0.0))

    def test_the_header_form_gives_the_result_of_the_inline_form(self):
        self.assertEqual(RUNS['ExtLossH']['max_T_error_all_rows'], RUNS['ExtLoss']['max_T_error_all_rows'])
        self.assertEqual(RUNS['ExtObject']['max_T_error_all_rows'], RUNS['ExtInterp']['max_T_error_all_rows'])

    def test_the_broken_models_pass_the_check_and_give_no_result(self):
        self.assertEqual(list(BROKEN), ['BrokenExtType', 'BrokenExtName', 'BrokenExtC'])
        for m, r in BROKEN.items():
            self.assertEqual((r['equations'], r['variables'], r['check_completed'], r['has_result'], r['compiler']), ('4', '4', 'True', 'False', 'clang'), m)
        self.assertEqual({m: r['stage'] for m, r in BROKEN.items()}, {'BrokenExtType': 'c-compile', 'BrokenExtName': 'link', 'BrokenExtC': 'c-compile'})
        self.assertIn("passing 'double' to parameter of incompatible type 'const double *'", BROKEN['BrokenExtType']['first_error_line'])
        self.assertIn("undefined reference to `ext_missing'", BROKEN['BrokenExtName']['first_error_line'])
        self.assertIn("expected ')'", BROKEN['BrokenExtC']['first_error_line'])
        for r in BROKEN.values():
            self.assertNotIn('/home/', r['first_error_line'])

    def test_the_external_object_counts(self):
        (o,) = rows('object.csv')
        self.assertEqual((o['model'], o['points_of_each_constructed_table'], o['evaluations_counted_by_each_destructor']), ('ExtObject', '6 6', '966 966'))
        self.assertEqual(o['stdout_message_lines'], '5')           # 警告 1（dassl）と、constructor 2・destructor 2

    def test_the_provenance(self):
        p = json.loads((REC / 'provenance.json').read_text(encoding='utf-8'))
        self.assertEqual((p['omc_runs'], p['method'], p['tolerance'], p['share'], p['compilers_seen']), (7, 'dassl', 1e-10, 'data/ext', ['clang']))
        self.assertIn('1.28.0-dev.beta.2', p['omc'])
        self.assertIn('1.27.2', p['note'])

    def test_the_generated_text_is_the_record_of_what_the_page_says(self):
        g = (REC / 'generated.txt').read_text(encoding='utf-8')
        self.assertNotIn('/home/', g)
        self.assertIn('extern double ext_interp(const double* (*_x*), const double* (*_y*), size_t, double (*_u*));', g)
        self.assertIn('extern void * ext_tab_new(const double* (*_x*), const double* (*_y*), size_t);', g)
        self.assertIn("static declaration of 'ext_tab_free' follows non-static declaration", g)
        self.assertIn('-I<REPO>/src/Modelica/language-experiments/data/ext/Resources/Include', g)
        self.assertIn('#include "ModelicaUtilities.h"', g)

    def test_the_ci_log_has_a_c_compiler(self):
        t = (ROOT / 'data/language-ci-1272/clang_run52555870175.txt').read_text(encoding='utf-8')
        self.assertIn('Setting up clang', t)
        self.assertIn('clang  -Os', t)
        self.assertIsNone(re.search(r'/home/|runner@|/runner', t))


# ---- S288: CI の 1.27.2（run 52575472434）で読めた事実と、手元の記録との行ごとの比較 ----

CI_CSV = ROOT / 'data/language-ci-1272/diag_run52575472434.csv'
CI = {}
for _r in rows_of(CI_CSV):
    CI.setdefault(_r['model'], []).append((int(_r['line']), _r['text']))


def ci_text(model):
    return '\n'.join(t for _, t in CI[model])


def ci_number(model, label):
    return float(re.search(re.escape(label) + r': ([0-9.e+-]+)', ci_text(model)).group(1))


class CI1272(unittest.TestCase):
    def test_the_copy_is_the_seven_models_and_has_no_login_host_or_runner_text(self):
        self.assertEqual(set(CI), {'ExtLoss', 'ExtLossH', 'ExtInterp', 'ExtObject', 'BrokenExtType', 'BrokenExtName', 'BrokenExtC'})
        raw = CI_CSV.read_text(encoding='utf-8')
        self.assertIsNone(re.search(r'/home/|/runner|runner@|@users\.noreply|/Users/|/var/lib/jenkins', raw))
        for m in CI:
            self.assertEqual(CI[m][0], (1, 'omc OpenModelica 1.27.2'), m)

    def test_the_four_models_that_run_have_the_counts_the_rows_and_the_columns_of_the_local_record(self):
        for m in ('ExtLoss', 'ExtLossH', 'ExtInterp', 'ExtObject'):
            rec = RUNS[m]
            text = ci_text(m)
            self.assertIn(f"equations: {rec['equations']}, variables: {rec['variables']}, has result: True", text, m)
            self.assertIn(f"rows: {rec['rows']}, columns: {rec['columns']}", text, m)
            self.assertIn(f"Class {m} has {rec['equations']} equation(s) and {rec['variables']} variable(s).", text, m)
            self.assertEqual(ci_number(m, 'max |T - Tmo|'), float(rec['max_T_minus_Tmo']), m)
        self.assertEqual(ci_number('ExtInterp', 'max |Tout - ToutMo|'), 0.0)
        self.assertEqual(ci_number('ExtObject', 'max |Q - QMo|'), 0.0)

    def test_the_largest_error_is_not_the_same_digit_for_digit_but_inside_the_required_tolerance(self):
        for m in ('ExtLoss', 'ExtLossH'):
            ci, local = ci_number(m, 'max |T - exact|'), float(RUNS[m]['max_T_error_all_rows'])
            self.assertEqual(ci, 4.7446e-09)
            self.assertGreater(abs(ci - local) / local, 2e-3, m)         # 手元の 4.7577e-9 と、3 桁目から違う
            self.assertLess(max(ci, local), 1e-7)
            self.assertEqual((sci(ci), sci(local)), ('4.7e-9', '4.8e-9'))
        for m in ('ExtInterp', 'ExtObject'):
            ci, local = ci_number(m, 'max |T - exact|'), float(RUNS[m]['max_T_error_all_rows'])
            self.assertLess(abs(ci - local) / local, 1e-5, m)          # 印字が 6 桁なので、そこまで同じ
            self.assertEqual(sci(ci), '1.3e-8')

    def test_the_external_object_was_constructed_twice_and_destroyed_twice_as_in_the_local_record(self):
        text = ci_text('ExtObject')
        self.assertIn('ExternalObject: constructed with [6, 6] points, destroyed after [966, 966] evaluations', text)
        obj = rows('object.csv')[0]
        self.assertEqual((obj['points_of_each_constructed_table'], obj['evaluations_counted_by_each_destructor']), ('6 6', '966 966'))
        self.assertEqual(text.count('ext_tab_new: 6 points'), 2)
        self.assertEqual(text.count('ext_tab_free: 966 evaluations'), 2)

    def test_the_three_broken_models_stop_at_the_same_stage_with_the_same_key_words_and_other_positions(self):
        local = {m: BROKEN[m]['first_error_line'] for m in BROKEN}
        for m in BROKEN:
            self.assertIn(f"Class {m} has 4 equation(s) and 4 variable(s).", ci_text(m))             # checkModel は通る
            self.assertNotIn('columns:', ci_text(m))                                                  # 結果は出ない
        t, n, c = ci_text('BrokenExtType'), ci_text('BrokenExtName'), ci_text('BrokenExtC')
        self.assertIn("run_functions.c:21:29: error: passing 'double' to parameter of incompatible type 'const double *'", t)
        self.assertIn("run_functions.c:27:31: error: passing 'double' to parameter of incompatible type 'const double *'", local['BrokenExtType'])
        self.assertIn('1 error generated.', t)
        self.assertEqual(re.findall(r"undefined reference to `ext_missing'", n), ["undefined reference to `ext_missing'"] * 2)
        self.assertEqual(re.findall(r'\(\.text\+(0x[0-9a-f]+)\)', n), ['0x1', '0x16'])
        self.assertIn('(.text+0x71)', local['BrokenExtName'])
        self.assertIn('clang: error: linker command failed with exit code 1', n)
        self.assertIn("./run_includes.h:9:22: error: expected ')'", c)
        self.assertEqual(local['BrokenExtC'], "./run_includes.h:9:22: error: expected ')'")
        self.assertEqual(BROKEN['BrokenExtType']['stage'], 'c-compile')
        self.assertEqual(BROKEN['BrokenExtName']['stage'], 'link')
        self.assertEqual(BROKEN['BrokenExtC']['stage'], 'c-compile')
        self.assertIn('run_functions.o] Error 1', t)
        self.assertIn('omc_main_target] Error 1', n)

    def test_the_run_is_in_the_run_tables_with_the_numbers_the_page_gives(self):
        runs = {r['run']: r for r in rows_of(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        r = runs['52575472434']
        self.assertEqual((r['created_at'], r['event'], r['branch'], r['sha'], r['conclusion'], r['jobs'], r['jobs_not_success']), ('2026-12-29T17:30:55Z', 'push', 'main', 'dea3cea', 'success', '15', ''))
        keys = [int(k) for k in runs]
        self.assertEqual(keys, sorted(keys))
        jobs = [j for j in rows_of(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if j['run'] == '52575472434']
        self.assertEqual(len(jobs), 15)
        self.assertEqual({j['conclusion'] for j in jobs}, {'success'})
        self.assertEqual(next(j for j in jobs if j['job'] == 'openmodelica')['duration_s'], '779')
        prov = (ROOT / 'data/language-ci-1272/provenance.md').read_text(encoding='utf-8')
        self.assertIn('## run 52575472434（S288、2026-12-30）', prov)
        self.assertIn('4.7446e-09', prov)
        self.assertIn('run_functions.c:21:29', prov)


class ExtPy(unittest.TestCase):
    def test_exact_is_the_room_of_the_page(self):
        # ExtLoss: T = 10 (1 - exp(-t / 4000)); ExtInterp: the table room of L2-11 read linearly from 10 degrees
        self.assertAlmostEqual(E.exact('ExtLoss', [4000.0])[0], 10 * (1 - 2.718281828459045 ** -1), places=12)
        self.assertEqual(E.exact('ExtLoss', [0.0]), [0.0])
        self.assertEqual(E.exact('ExtInterp', [0.0]), [10.0])
        self.assertAlmostEqual(E.exact('ExtInterp', [9000.0])[0], 16.12429377792337, places=9)
        self.assertEqual(E.exact('ExtObject', [9000.0]), E.exact('ExtInterp', [9000.0]))

    def test_errors_take_every_row(self):
        t = [0.0, 10000.0, 20000.0]
        ex = E.exact('ExtLoss', t)
        res = {'time': t, 'T': list(ex), 'Tmo': list(ex)}
        self.assertEqual(E.errors('ExtLoss', res), {'T_exact': 0.0, 'T_twin': 0.0})
        res['T'][1] += 3e-3
        self.assertAlmostEqual(E.errors('ExtLoss', res)['T_exact'], 3e-3, places=15)
        self.assertAlmostEqual(E.errors('ExtLoss', res)['T_twin'], 3e-3, places=15)

    def test_errors_of_the_table_models_need_the_four_columns_and_a_version_may_leave_them_out(self):
        t = [0.0, 9000.0, 18000.0]
        ex = E.exact('ExtInterp', t)
        res = {'time': t, 'T': list(ex), 'Tmo': list(ex)}
        self.assertEqual(set(E.errors('ExtInterp', res)), {'T_exact', 'T_twin'})
        res.update({'Tout': [1.0, 2.0, 3.0], 'ToutMo': [1.0, 2.0, 3.5], 'Q': [0.0, 0.0, 0.0], 'QMo': [0.0, 0.25, 0.0]})
        e = E.errors('ExtInterp', res)
        self.assertEqual((e['Tout_twin'], e['Q_twin']), (0.5, 0.25))

    def test_object_messages(self):
        text = 'LOG_STDOUT | info | ext_tab_new: 6 points\nLOG_STDOUT | info | ext_tab_new: 6 points\nLOG_STDOUT | info | ext_tab_free: 966 evaluations\nLOG_STDOUT | info | ext_tab_free: 12 evaluations'
        self.assertEqual(E.object_messages(text), ([6, 6], [966, 12]))
        self.assertEqual(E.object_messages('no message'), ([], []))

    def fake(self, check=True, result=None, diag='', build=''):
        return {'check': {'completed': check}, 'check_text': '' if check else 'Check of X failed', 'result': result, 'diag': diag, 'build_log': build}

    def test_the_stage_of_a_failure_is_read_from_the_first_line_that_says_why(self):
        self.assertEqual(E.failure(self.fake(result={'time': [0.0]}))['stage'], 'ok')
        self.assertEqual(E.failure(self.fake(check=False))['stage'], 'check')
        link = self.fake(diag='Error: Error building simulator. Build log: clang -O2\nx_functions.c:(.text+0x71): undefined reference to `f\'')
        self.assertEqual(E.failure(link)['stage'], 'link')
        comp = self.fake(diag='Error building simulator. Build log: clang -O2', build='x_functions.c:27:31: error: passing double\n...')
        self.assertEqual(E.failure(comp)['stage'], 'c-compile')
        self.assertEqual(E.failure(self.fake(diag='Error building simulator.'))['stage'], 'build')
        self.assertEqual(E.failure(self.fake(diag='something else'))['stage'], 'run')
        # the line `Build log: clang ... -Werror=...error:...` is the header of the log, not the reason
        self.assertEqual(E.failure(self.fake(diag='Error building simulator. Build log: clang -Wno-error: x'))['stage'], 'build')

    def test_the_compiler_is_the_first_word_of_the_build_log(self):
        self.assertEqual(E.compiler_of({'diag': 'Error: Error building simulator. Build log: clang  -O2 -DX'}), 'clang')
        self.assertEqual(E.compiler_of({'diag': 'no log'}), '')

    def test_arrays_go_to_c_row_major(self):
        self.assertEqual([E.row_major_offset((3, 4), i) for i in ((1, 1), (1, 4), (2, 1), (2, 3), (3, 1), (3, 4))], [0, 3, 4, 6, 8, 11])
        self.assertEqual(E.row_major_offset((2, 3, 4), (2, 3, 4)), 1 * 12 + 2 * 4 + 3)
        self.assertEqual(E.row_major_offset((5,), (5,)), 4)
        for dims, idx in (((3, 4), (4, 1)), ((3, 4), (0, 1)), ((3, 4), (1,))):
            with self.assertRaises(ValueError):
                E.row_major_offset(dims, idx)

    def test_the_default_type_map_is_the_table_of_the_specification(self):
        self.assertEqual(E.TYPE_MAP['Real'], ('double', 'double *'))
        self.assertEqual(E.TYPE_MAP['Integer'], E.TYPE_MAP['Boolean'])
        self.assertEqual(E.TYPE_MAP['String'], ('const char *', 'const char **'))
        self.assertEqual(E.TYPE_MAP['Real[m, n]'][0].count('size_t'), 2)
        self.assertEqual(E.TYPE_MAP['ExternalObject'], ('void *', 'void *'))


def fake_run(model, shift=0.0, twin_shift=0.0, with_result=True, messages=''):
    stop, n = {**E.RUNS, **E.BROKEN}[model]
    t = [stop * i / n for i in range(n + 1)]
    ex = E.exact(model, t) if model in E.RUNS else None
    res = {'time': t, 'T': [v + shift for v in ex], 'Tmo': [v + twin_shift for v in ex]} if (with_result and ex) else None
    return {'model': model, 'mods': '', 'omc': 'fake', 'check': {'completed': True, 'equations': 4, 'variables': 4}, 'check_text': 'Check of X completed successfully.', 'diag': '' if res else 'Error building simulator. Build log: clang -O2\nx_functions.c:1:1: error: boom',
            'ok': res is not None, 'result': res, 'simulate': True, 'sim_messages': messages, 'omc_stdout': '', 'omc_stderr': '', 'build_log': '', 'method': 'dassl'}


class Notebook(unittest.TestCase):
    def setUp(self):
        out = redirect_stdout(io.StringIO())
        out.__enter__()
        self.addCleanup(out.__exit__, None, None, None)

    def test_the_record_checks_pass_and_cover_the_working_and_the_broken_models(self):
        checks = dd.ext_record_checks()
        self.assertEqual(len(checks), 2 * 4 + 2 * 3)
        self.assertEqual(dd.failures(checks), [])

    def test_the_required_models_are_the_three_that_write_their_c_in_the_include(self):
        self.assertEqual(E.REQUIRED, ('ExtLoss', 'ExtInterp', 'ExtObject'))
        self.assertNotIn('ExtLossH', E.REQUIRED)
        self.assertEqual(dd.DATA_TOL_T, 1e-7)

    def test_the_required_checks_pass_for_the_exact_solution_and_are_only_about_T(self):
        with mock.patch.object(dd, '_ext_run', lambda m: fake_run(m)):
            checks = dd.ext_live_all()
        self.assertEqual(len(checks), 6)
        self.assertEqual(dd.failures(checks), [])
        for c in checks:
            self.assertTrue(('の T の厳密解との最大誤差（全部の行）' in c.name) or ('の T と、同じ計算を Modelica の関数で書いた Tmo の最大差（全部の行）' in c.name), c.name)
            for w in ('式', '変数', '列', '事象', '回数', 'ExtLossH', 'Broken', 'stage', '段'):
                self.assertNotIn(w, c.name)

    def test_a_wrong_T_or_a_difference_between_C_and_Modelica_fails_with_what_it_measured(self):
        with mock.patch.object(dd, '_ext_run', lambda m: fake_run(m, shift=1e-5 if m == 'ExtInterp' else 0.0, twin_shift=2e-5 if m == 'ExtObject' else 0.0)):
            bad = dd.failures(dd.ext_live_all())
        names = [c.name for c in bad]
        self.assertTrue(any(n.startswith('ExtInterp の T の厳密解との最大誤差') for n in names), names)
        self.assertTrue(any(n.startswith('ExtInterp の T と、同じ計算') for n in names), names)      # Tmo はずれていないので、T がずれた分の差
        self.assertTrue(any(n.startswith('ExtObject の T と、同じ計算') for n in names), names)
        self.assertFalse(any(n.startswith('ExtLoss ') for n in names))
        text = dd.describe(bad[0])
        self.assertIn('記録', text)
        self.assertIn('今', text)
        self.assertIn('許容', text)

    def test_no_result_fails_only_the_required_model_and_the_others_still_run(self):
        calls = []

        def run(m):
            calls.append(m)
            return fake_run(m, with_result=(m != 'ExtInterp'))
        with mock.patch.object(dd, '_ext_run', run):
            checks = dd.ext_live_all()
        self.assertEqual(calls, ['ExtLoss', 'ExtInterp', 'ExtObject'])
        self.assertEqual([c.name.split()[0] for c in dd.failures(checks)], ['ExtInterp'])

    def test_an_exception_in_one_model_is_a_failed_check_and_does_not_stop_the_rest(self):
        def run(m):
            if m == 'ExtLoss':
                raise RuntimeError('boom')
            return fake_run(m)
        with mock.patch.object(dd, '_ext_run', run):
            checks = dd.ext_live_all()
        self.assertEqual(len(dd.failures(checks)), 1)
        self.assertIn('RuntimeError', dd.failures(checks)[0].name)

    def test_the_observed_forms_never_fail_and_ask_omc_four_times(self):
        calls = []

        def run(m):
            calls.append(m)
            return fake_run(m, with_result=False)           # 1.27.2 might build none of them
        with mock.patch.object(dd, '_ext_run', run):
            checks = dd.ext_live_version_dependent()
        self.assertEqual(calls, ['ExtLossH', 'BrokenExtType', 'BrokenExtName', 'BrokenExtC'])
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(len(calls) + len(E.REQUIRED), 7)         # the notebook runs omc 7 times for L3-3

    def test_an_exception_in_an_observed_form_does_not_fail_but_a_missing_omc_does(self):
        with mock.patch.object(dd, '_ext_run', mock.Mock(side_effect=RuntimeError('x'))):
            self.assertEqual(dd.failures(dd.ext_live_version_dependent()), [])
        with mock.patch.object(dd, '_ext_run', mock.Mock(side_effect=FileNotFoundError('omc'))):
            with self.assertRaises(FileNotFoundError):
                dd.ext_live_version_dependent()

    def test_the_diag_lines_say_what_happened(self):
        buf = io.StringIO()
        msg = 'LOG_STDOUT | info | ext_tab_new: 6 points\nLOG_STDOUT | info | ext_tab_new: 6 points\nLOG_STDOUT | info | ext_tab_free: 966 evaluations\nLOG_STDOUT | info | ext_tab_free: 966 evaluations'
        with redirect_stdout(buf), mock.patch.object(dd, '_ext_run', lambda m: fake_run(m, messages=msg if m == 'ExtObject' else '')):
            dd.ext_live_all()
        text = buf.getvalue()
        self.assertIn('LANG-DIAG|ExtObject|ExternalObject: constructed with [6, 6] points, destroyed after [966, 966] evaluations', text)
        self.assertIn('LANG-DIAG|ExtLoss|rows: 21', text)
        buf = io.StringIO()
        with redirect_stdout(buf), mock.patch.object(dd, '_ext_run', lambda m: fake_run(m, with_result=False)):
            dd.ext_live_version_dependent()
        self.assertIn('LANG-DIAG|BrokenExtC|stage: c-compile, compiler: clang, line: x_functions.c:1:1: error: boom', buf.getvalue())

    def test_the_notebook_calls_them_in_the_omc_cell_and_the_record_in_the_check_cell(self):
        self.assertEqual(NOTE.count('dd.ext_live_all()'), 1)
        self.assertEqual(NOTE.count('dd.ext_live_version_dependent'), 1)
        self.assertEqual(NOTE.count('dd.ext_record_checks()'), 1)
        self.assertLess(NOTE.index('mo.stop(not (run_omc.value or dd.STRICT))'), NOTE.index('dd.ext_live_all()'))
        for needle in ('l3-3-external-functions.md', 'dd.EX.TYPE_MAP', 'dd.EX.row_major_offset', 'data/ext', 'ExtLossH'):
            self.assertIn(needle, NOTE)
        self.assertGreaterEqual(NOTE.count('mo.ui.'), 3 + 3)      # 対話の部品: 前の 3 つ + L3-3 の 3 つ（モデル・型・添字のスライダー 4 本）


class Page(unittest.TestCase):
    def test_shape(self):
        n = prose_chars(TEXT)
        self.assertGreaterEqual(n, 2500)
        self.assertLessEqual(n, 4000)
        for h in ('## 題材', '## 書き方 1', '## 引数の対応', '## ExternalObject', '## ヘッダから読む形（観察）', '## 壊した 3 つ', '## よくある誤り', '## 数値例（この教材で実行したもの）', '## もっと深く', '## 出典'):
            self.assertIn(h, TEXT, h)
        self.assertNotIn('1.27.2 では未実行', TEXT)             # S288: CI の run 52575472434 で 7 モデルが動いた
        self.assertIn('CI の 1.27.2 は run 52575472434（main の dea3cea）で 7 つとも動かし', TEXT)
        self.assertIn('- 確認日: 2026-12-30', SRC)

    def test_the_numbers_are_the_record(self):
        ext, itp, obj, hdr = RUNS['ExtLoss'], RUNS['ExtInterp'], RUNS['ExtObject'], RUNS['ExtLossH']
        for needle in (f"最大誤差は {sci(ext['max_T_error_all_rows'])}", f"全部の行（{ext['rows']} 行）で 0", f"（式 {ext['equations']}・変数 {ext['variables']}）",
                       f"最大誤差は {sci(itp['max_T_error_all_rows'])}", f"全部の行（{itp['rows']} 行）で 0", f"誤差 {sci(hdr['max_T_error_all_rows'])}、差 0",
                       f"`T` の最大誤差は {sci(obj['max_T_error_all_rows'])}", 'ext_tab_new: 6 points', 'ext_tab_free: 966 evaluations', '実行は 9 回でした（調べに 2 回、記録に 7 回）', '1e-7（許容誤差の 1000 倍）'):
            self.assertIn(needle, BODY, needle)
        self.assertEqual(sci(ext['max_T_error_all_rows']), '4.8e-9')
        self.assertEqual(sci(itp['max_T_error_all_rows']), '1.3e-8')

    def test_the_stage_table_is_the_record(self):
        for m, stage_word, key in (('BrokenExtType', 'C のコンパイル', "passing 'double' to parameter of incompatible type 'const double *'"), ('BrokenExtName', 'リンク', "undefined reference to 'ext_missing'"), ('BrokenExtC', 'C のコンパイル', "expected ')'")):
            row = next(l for l in TEXT.splitlines() if l.startswith(f'| `{m}`'))
            self.assertIn(f'| {stage_word} |', row, m)
            self.assertIn(key, row)
            self.assertEqual(BROKEN[m]['stage'], 'link' if stage_word == 'リンク' else 'c-compile')
        self.assertIn('3 つとも `checkModel` は通り（式 4・変数 4）、結果は出ません。', TEXT)

    def test_claims_about_what_the_specification_says(self):
        # 12.9 を読んだ範囲（出典 [1300]）で言えること。仕様の文は取得した HTML の該当の行（データの cache は残さない）に基づく
        for needle in ('中身は C89 の記述とします [1300]', 'プロトタイプは自動で作られず', '`Integer`・`Boolean`・列挙型→`int`、`String`→`const char *`', '成分の参照・定数・`size(配列, 次元)` だけ', '`size_t` です [1300]', '配列は行優先で渡り、入力は `const` のポインタです',
                       '書き換えてはいけません', 'constructor は最初の使用の前に 1 回、destructor は最後の使用の後に 1 回呼ばれます [1300]', '`void *` です'):
            self.assertIn(needle, BODY, needle)
        self.assertIn('[1300]', SRC)
        self.assertIn('FORTRAN 77 は読んでいない', SRC)

    def test_claims_about_what_happened_and_what_is_not_claimed(self):
        self.assertIn('0 は手元の 1 回の結果で', BODY)
        self.assertIn('呼ばれた回数 966 は、ソルバーの刻みで決まる数で、教材の主張にはしません', BODY)
        self.assertIn('この解決の規則は 1 つの配置の観察で、別の読み込み方は【未確認】です', BODY)
        self.assertIn('CI の 1.27.2 でも同じ結果（誤差 4.7e-9、差 0）が出ましたが、観察にとどめ、必須にしません', BODY)
        self.assertIn('`Library`（コンパイル済みのライブラリ）は読んだだけで、動かしていません', BODY)
        self.assertIn('static declaration of \'ext_tab_free\' follows non-static declaration', BODY)
        self.assertIn('関数ごとに `Include` を付けます', BODY)
        self.assertIn('`clang -Os` で呼んでいました（手元の 1.28.0-dev は `-O2`', BODY)
        for needle in ('C89 モードでのコンパイル', '`IncludeDirectory` の解決は 1 つの配置だけ'):
            self.assertIn(needle, SRC)
        self.assertNotIn('1.27.2 での 7 モデルの結果', SRC)

    def test_links_and_names_exist(self):
        for rel in re.findall(r'\]\((\.\./[^)#]+|exercises/[^)#]+|l\d-\d+-[^)#]+)\)', TEXT):
            self.assertTrue((PAGE.parent / rel).exists(), rel)
        for needle in ('src/Modelica/language-experiments/data/ext/ExtLoss.mo', 'data/language-data/ext/runs.csv', 'data/language-ci-1272/clang_run52555870175.txt', 'data/language-ci-1272/diag_run52575472434.csv'):
            self.assertIn(needle, TEXT)
            self.assertTrue((ROOT / needle).exists(), needle)

    def test_the_page_is_in_the_entries_and_the_ledger(self):
        index = (ROOT / 'book/deep-dive/language/index.md').read_text(encoding='utf-8')
        self.assertIn('| L3-3 | [外部関数](l3-3-external-functions.md) |', index)
        self.assertIn('[L3-3](l3-3-external-functions.md)', index)
        refs = (ROOT / 'book/references.md').read_text(encoding='utf-8')
        self.assertIn('[1300] https://specification.modelica.org/maint/3.6/functions.html', refs)
        ids = {s['id']: s for s in json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))['sources']}
        self.assertEqual((ids[1300]['url'], ids[1300]['read_level'], ids[1300]['checked_on']), ('https://specification.modelica.org/maint/3.6/functions.html', 'partial', '2026-12-30'))
        self.assertIn('12.9.7', ids[1300]['checks'][0]['how'])
        cov = {r['id']: r for r in rows_of(ROOT / 'data/curriculum-gaps-2026-12/coverage.csv')}
        self.assertEqual((cov['L15']['状態'], cov['L15']['場所']), ('有', 'book/deep-dive/language/l3-3-external-functions.md:1'))
        self.assertEqual(TEXT.splitlines()[0].count('外部関数'), 1)

    def test_the_notebook_page_table_names_the_page(self):
        self.assertIn('l3-3-external-functions.md', (ROOT / 'tests/test_marimo_dd_language.py').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
