"""Modelica 言語と道具の掘り下げ資料の marimo ノートブック src/marimo/dd_language_*.py と、共有の部品 src/marimo/_dd_language.py の試験（S249）。
marimo を import しない（core で回る）。omc は動かさない。

- 静的: ノートの形（セルだけ・外部 URL なし・`/home/` なし・ページへのリンク・omc は run_button か STRICT の後ろ）、README と入口に載っていること
- CI の 1.27.2 で落ちない形: モデルの experiment 注釈を読んで method・許容誤差・区間数を必ず渡す。照合は厳密に決まる量で、許容は Tolerance の 1000 倍。
  STRICT の照合（arrays_live_*）を、**omc を使わずに**、合成した結果（ODE の厳密解から作った表）と、版の違う印字で動かし、
  正しい結果では通り、1 つでもずれると「何の量が、記録いくつ、今いくつ、許容いくつ」を並べて落ちること
- ノートの地の文の主張（5.4）を 1 つずつ
実際の marimo の実行と、実際の omc での照合は CI の openmodelica ジョブ（MODELICALEARNING_STRICT_OMC=1 sh scripts/marimo_check.sh）。
"""
import ast
import os
import re
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_language as dd  # noqa: E402

A, O = dd.A, dd.O
NOTEBOOKS = sorted((ROOT / 'src/marimo').glob('dd_language_*.py'))
PAGES = ROOT / 'book/deep-dive/language'
PAGE_OF = {'dd_language_arrays.py': ('l1-1-arrays-for.md', 'l1-2-record-enum.md', 'l2-1-array-rules.md', 'l2-2-functions.md'),
           'dd_language_diag.py': ('l1-5-read-diagnostics.md', 'l2-8-singular-systems.md', 'l2-9-init-failures.md', 'l3-2-diag-flags.md'),
           'dd_language_events.py': ('l1-3-discrete-events.md', 'l2-7-smooth-noevent.md', 'l3-1-state-machines.md', 'l3-8-blocks-complex.md'),
           'dd_language_units.py': ('l1-4-annotations.md', 'l2-5-units-displayunit.md', 'l3-4-documentation.md'),
           'dd_language_names.py': ('l2-3-name-lookup.md', 'l2-4-inner-outer.md', 'l2-6-media-structure.md'),
           'dd_language_analysis.py': ('l1-6-linearize.md', 'l2-10-poles-tf.md', 'l2-12-compare-results.md', 'l3-6-regression-tests.md'),
           'dd_language_data.py': ('l1-7-result-files.md', 'l2-11-time-tables.md', 'l3-3-external-functions.md'),
           'dd_language_tools.py': ('l3-5-library-conventions.md', 'l3-7-omedit.md', 'l2-13-performance.md')}
# S282: 読むだけのページのノート。omc のセル（run_button・STRICT の照合）を持たない。OMEdit も omc も動かさない。この表のノートは、下の omc の形の検査を外し、代わりに「omc を呼ばない」ことを見る
NO_OMC = {'dd_language_tools.py'}
# ノートごとの、STRICT の照合を呼ぶ式（omc のセルで 1 回だけ。run_button か STRICT の後ろ）
LIVE_CALL = {'dd_language_arrays.py': 'dd.arrays_live_all()', 'dd_language_diag.py': 'dd.diag_live_all()', 'dd_language_events.py': 'dd.events_live_all()', 'dd_language_units.py': 'dd.annot_live_all()', 'dd_language_names.py': 'dd.names_live_all()', 'dd_language_analysis.py': 'dd.analysis_live_all()', 'dd_language_data.py': 'dd.data_live_all()'}
PATH_REF = re.compile(r'(?:\.\./\.\./)?((?:book|data|src|doc)/[A-Za-z0-9_./-]+\.(?:md|svg|csv|py|json))')
EXTERNAL = re.compile(r'(?:<(?:script|link|iframe|img)\b[^>]*\b(?:src|href)\s*=\s*["\']?(?:https?:)?//|@import|fonts\.(?:googleapis|gstatic)\.com|https?://)', re.I)


def read(path):
    return Path(path).read_text(encoding='utf-8')


class NotebookFiles(unittest.TestCase):
    def test_the_notebooks_exist(self):
        self.assertEqual({p.name for p in NOTEBOOKS}, set(PAGE_OF))

    def test_each_is_a_marimo_script_made_of_cells_only(self):
        for path in NOTEBOOKS:
            text = read(path)
            with self.subTest(path.name):
                tree = ast.parse(text)
                self.assertRegex(text, r'(?m)^app = marimo\.App\(')
                self.assertRegex(text, r'if __name__ == "__main__":\n    app\.run\(\)\n$')
                self.assertEqual({n.name for n in tree.body if isinstance(n, ast.FunctionDef)}, {'_'})
                self.assertNotIn('subprocess', text)             # omc を呼ぶのは部品（_dd_language → omc_run）だけ

    def test_a_notebook_without_omc_never_calls_it(self):
        for name in NO_OMC:
            text = read(ROOT / 'src/marimo' / name)
            with self.subTest(name):
                for word in ('subprocess', 'omc_run', 'run_button', 'dd.STRICT', '_dd_language', 'omc_path'):
                    self.assertNotIn(word, text)
                self.assertRegex(text, r'(?m)^# no-mo: ')

    def test_omc_runs_only_behind_the_button_or_strict_and_says_not_run(self):
        for path in NOTEBOOKS:
            if path.name in NO_OMC:
                continue
            text = read(path)
            with self.subTest(path.name):
                self.assertIn('mo.ui.run_button(', text)
                self.assertIn('mo.stop(not (run_omc.value or dd.STRICT))', text)
                self.assertIn('dd.common.omc_path() is None', text)
                self.assertIn('assert dd.common.omc_path() or not dd.STRICT', text)
                self.assertLess(text.index('mo.stop(not (run_omc.value or dd.STRICT))'), text.index(LIVE_CALL[path.name]))
                self.assertEqual(text.count(LIVE_CALL[path.name]), 1)
                self.assertIn('dd.require(', text)                  # STRICT のとき、合わなければ落ちる

    def test_no_external_url_and_no_absolute_home_path(self):
        for path in NOTEBOOKS + [ROOT / 'src/marimo/_dd_language.py']:
            text = read(path)
            with self.subTest(path.name):
                self.assertIsNone(EXTERNAL.search(text))
                self.assertNotIn('/home/', text)

    def test_the_shared_part_does_not_import_marimo(self):
        text = read(ROOT / 'src/marimo/_dd_language.py')
        self.assertNotRegex(text, r'(?m)^\s*(import|from) marimo')

    def test_referenced_paths_exist_and_the_page_is_linked_near_the_top(self):
        for path in NOTEBOOKS:
            text = read(path)
            with self.subTest(path.name):
                for ref in sorted(set(PATH_REF.findall(text))):
                    self.assertTrue((ROOT / ref).is_file(), ref)
                head = text[:text.index('## スライド 1')]
                for page in PAGE_OF[path.name]:
                    self.assertIn(f'book/deep-dive/language/{page}', head)
                for word in ('動かすもの', '見るもの', '確かめること'):
                    self.assertIn(word, head)

    def test_listed_in_the_readme_and_the_index(self):
        readme, index = read(ROOT / 'src/marimo/README.md'), read(PAGES / 'index.md')
        for name in PAGE_OF:
            with self.subTest(name):
                self.assertIn(f'[{name}]({name})', readme)
                self.assertIn(f'src/marimo/{name}', index)
        self.assertIn('[_dd_language.py](_dd_language.py)', readme)

    def test_the_notebook_a_page_names_exists(self):
        for page in PAGES.glob('l*.md'):
            for name in re.findall(r'src/marimo/(dd_language_\w+\.py)', read(page)):
                with self.subTest(f'{page.name}: {name}'):
                    self.assertIn(name, PAGE_OF)
                    self.assertTrue((ROOT / 'src/marimo' / name).is_file())


class ExperimentAnnotationAndMethod(unittest.TestCase):
    """CI の 1.27.2 と手元の 1.28 で既定の積分法・刻みが違う。モデルの注釈と method を、必ず実行に渡す。"""

    def test_every_wall_model_gives_stop_tolerance_and_interval(self):
        for model in ('WallDirect', 'WallFaceFlux'):
            self.assertEqual(dd.experiment_of('arrays', model), {'start': 0.0, 'stop': 7200.0, 'tolerance': 1e-10, 'interval': 60.0})
        self.assertEqual(dd.experiment_of('arrays', 'WallSteady')['interval'], 60.0)
        self.assertEqual(dd.METHOD, 'dassl')
        self.assertAlmostEqual(dd.tolerance_of('arrays', 'WallDirect'), 1e-7, delta=1e-20)       # Tolerance の 1000 倍

    def test_run_language_model_passes_method_and_the_annotation_to_omc(self):
        seen = {}

        def fake(share, model, **kw):
            seen.update(kw, share=share, model=model)
            return {'model': model, 'mods': kw.get('mods', ''), 'omc': 'vX', 'check_text': '', 'diag': '', 'check': {}, 'ok': True, 'result': None}

        with mock.patch.object(O, 'run_language_model', fake):
            dd.run_language_model('arrays', 'WallDirect', mods='N=4')
        self.assertEqual((seen['method'], seen['stop_time'], seen['tolerance'], seen['intervals'], seen['mods']), ('dassl', 7200.0, 1e-10, 120, 'N=4'))
        seen.clear()
        with mock.patch.object(O, 'run_language_model', fake):
            dd.run_language_model('arrays', 'WallDirect', mods='N=4', simulate=False)
        self.assertNotIn('stop_time', seen)          # 検査だけのときは実行の引数を渡さない

    def test_the_script_given_to_omc_names_the_method_and_the_options(self):
        sim = {'share': 'arrays', 'simulate': True, 'args': {'stopTime': 7200.0, 'tolerance': 1e-10, 'numberOfIntervals': 120, 'method': '"dassl"'}, 'flags': ''}
        mos = O._mos('WallDirect', 'WallDirect_N_4', 'N=4', '/x', sim)
        self.assertIn('loadModel(Modelica, {"4.1.0"})', mos)
        self.assertIn('loadString("model WallDirect_N_4 = WallDirect(N=4);")', mos)
        self.assertIn('method="dassl"', mos)
        self.assertIn('tolerance=1e-10', mos)
        self.assertIn('numberOfIntervals=120', mos)
        self.assertIn('checkModel(WallDirect_N_4)', mos)
        self.assertNotIn('Buildings', mos)

    def test_without_omc_the_run_raises_file_not_found_so_that_strict_fails(self):
        with mock.patch.object(O, 'omc_path', return_value=None):
            with self.assertRaises(FileNotFoundError):
                dd.run_language_model('arrays', 'ArrayOps')

    def test_a_model_that_omc_rejects_is_a_result_not_an_exception(self):
        # 壊したモデルでは omc が何も出さない（検査が失敗、結果なし）。代役の omc で、例外にならず ok が偽になること
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / 'omc'
            fake.write_text('#!/bin/sh\necho "v0.0.0-fake"\nexit 0\n', encoding='utf-8')
            fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
            run = O.run_language_model('arrays', 'BrokenMissingEq', stop_time=10.0, tolerance=1e-10, intervals=10, omc=str(fake))
        self.assertFalse(run['ok'])
        self.assertIsNone(run['result'])
        self.assertEqual(run['omc'], 'v0.0.0-fake')
        self.assertFalse(run['check']['completed'])

    def fake_omc(self, tmp, body):
        fake = Path(tmp) / 'omc'
        fake.write_text('#!/bin/sh\ncase "$1" in --version) echo "v0.0.0-fake"; exit 0;; esac\n' + body, encoding='utf-8')
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        return str(fake)

    def test_a_result_file_is_read_even_when_the_record_fields_are_empty(self):
        # S252: CI の omc 1.27.2 で、simulate のあとの getErrorString・フィールド参照が空のまま result が None になった。結果の有無は run_res.csv の中身で決める
        body = ("printf 'time,T[1]\\n0,0\\n60,0.5\\n' > run_res.csv\n"
                "printf 'record SimulationResult\\n    resultFile = \"\",\\n    simulationOptions = \"\",\\n    messages = \"LOG_X | info | hello\\nsecond line\\n\",\\n    timeFrontend = 0.1\\nend SimulationResult;\\n'\n")
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            run = O.run_language_model('arrays', 'WallDirect', mods='N=2', stop_time=60.0, tolerance=1e-10, intervals=1, omc=self.fake_omc(tmp, body))
        self.assertEqual(run['result'], {'time': [0.0, 60.0], 'T[1]': [0.0, 0.5]})
        self.assertIn('hello', run['sim_messages'])
        self.assertIn('second line', run['sim_messages'])
        self.assertIn('record SimulationResult', run['omc_stdout'])

    def test_a_simulation_without_a_result_keeps_what_omc_printed(self):
        body = "printf 'record SimulationResult\\n    resultFile = \"\",\\n    messages = \"LOG_STDOUT | error | boom\\n\",\\n    timeFrontend = 0.1\\nend SimulationResult;\\n'\necho 'warning on stderr' >&2\n"
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            run = O.run_language_model('arrays', 'WallDirect', mods='N=2', stop_time=60.0, tolerance=1e-10, intervals=1, omc=self.fake_omc(tmp, body))
        self.assertIsNone(run['result'])
        self.assertFalse(run['ok'])
        self.assertIn('boom', run['sim_messages'])
        self.assertIn('boom', run['omc_stdout'])
        self.assertIn('warning on stderr', run['omc_stderr'])
        self.assertNotIn('/tmp', run['omc_stdout'] + run['omc_stderr'] + run['sim_messages'])

    def test_say_prints_the_simulation_messages_and_the_tail_of_stdout_when_a_requested_result_is_missing(self):
        import contextlib
        import io
        stdout = '\n'.join(f'line {i}' for i in range(100)) + '\nError: late'
        run = {'model': 'WallDirect', 'mods': 'N=2', 'omc': 'v1', 'check_text': 'Check of X completed successfully.', 'diag': '', 'simulate': True, 'result': None,
               'sim_messages': 'LOG_STDOUT | error | boom\nsecond', 'omc_stdout': stdout, 'omc_stderr': 'on stderr'}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            dd.say(run)
        lines = out.getvalue().splitlines()
        self.assertTrue(all(l.startswith('LANG-DIAG|WallDirect(N=2)|') for l in lines))
        text = '\n'.join(lines)
        for word in ('boom', 'second', 'line 99', 'Error - late', 'on stderr'):
            self.assertIn(word, text)
        self.assertNotIn('line 10\n', text + '\n')                 # 末尾の 40 行まで
        self.assertFalse(any('Error:' in l for l in lines))
        out = io.StringIO()                                          # 結果が出ている、または頼んでいないときは、増やさない
        with contextlib.redirect_stdout(out):
            dd.say({**run, 'result': {'time': [0.0]}})
            dd.say({**run, 'simulate': False})
        self.assertNotIn('boom', out.getvalue())

    def test_the_build_log_is_read_before_the_folder_is_removed_and_printed_when_no_result(self):
        # S253: CI の 1.27.2 で "Failed to build model: RangeProbe" だけが残り、原因が読めなかった。作業フォルダの *.log の末尾を、消す前に読む
        import contextlib
        import io
        body = ("seq 1 100 | sed 's/^/make line /' > RangeProbe.log\necho 'cc: error: bad thing in /home/someone/x.c' >> RangeProbe.log\n"
                "printf 'record SimulationResult\\n    resultFile = \"\",\\n    messages = \"Failed to build model: RangeProbe\\n\",\\n    timeFrontend = 0.1\\nend SimulationResult;\\n'\n")
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            run = O.run_language_model('arrays', 'RangeProbe', stop_time=1.0, tolerance=1e-10, intervals=1, omc=self.fake_omc(tmp, body))
        self.assertIsNone(run['result'])
        lines = run['build_log'].splitlines()
        self.assertLessEqual(len(lines), 41)                       # 末尾 40 行（ファイル名の見出しを足してよい）
        self.assertIn('RangeProbe.log', run['build_log'])
        self.assertIn('cc: error: bad thing', run['build_log'])
        self.assertNotIn('make line 1\n', run['build_log'] + '\n')
        self.assertNotIn('/home/', run['build_log'])                # 伏せる
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            dd.say({**run, 'simulate': True})
        text = out.getvalue()
        self.assertIn('LANG-DIAG|RangeProbe|--- build log ---', text)
        self.assertIn('cc: error: bad thing', text)
        self.assertTrue(all(l.startswith('LANG-DIAG|RangeProbe|') for l in text.splitlines()))

    def test_no_build_log_when_the_result_exists_or_no_log_was_written(self):
        body = "printf 'time,x\\n0,0\\n1,1\\n' > run_res.csv\necho hello > RangeProbe.log\n"
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            run = O.run_language_model('arrays', 'RangeProbe', stop_time=1.0, tolerance=1e-10, intervals=1, omc=self.fake_omc(tmp, body))
        self.assertIsNotNone(run['result'])
        self.assertEqual(run['build_log'], '')                       # 結果が出たときは読まない
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            run = O.run_language_model('arrays', 'RangeProbe', stop_time=1.0, tolerance=1e-10, intervals=1, omc=self.fake_omc(tmp, 'true\n'))
        self.assertEqual(run['build_log'], '')

    def test_the_script_prints_the_error_string_between_marks_after_each_stage(self):
        # S254: CI の 1.27.2 では writeFile(..., getErrorString()) が空を書き、診断が 1 行も取れなかった。標準出力に目印つきで getErrorString() を出す
        sim = {'share': 'arrays', 'simulate': True, 'args': {'stopTime': 1.0, 'tolerance': 1e-10, 'numberOfIntervals': 1, 'method': '"dassl"'}, 'flags': ''}
        mos = O._mos('WallDirect', 'WallDirect_N_4', 'N=4', '/x', sim)
        for stage in ('load', 'wrap', 'check1', 'check', 'sim'):
            self.assertIn(f'"@@LANGERR:{stage}@@"; getErrorString(); "@@LANGEND@@";', mos)
        self.assertIn('"@@LANGERR:checkmodel@@"; checkModel(WallDirect_N_4); "@@LANGEND@@";', mos)          # checkModel の文も標準出力に（失敗時に戻り値が空でも）
        self.assertIn('writeFile("err_check.txt", getErrorString())', mos)         # 従来の形も残す
        self.assertLess(mos.index('@@LANGERR:sim@@'), mos.index('writeFile("err_sim.txt"'))     # 標準出力の形が先（読むと消えるので、先に読んだほうが取る）

    def test_a_diagnostic_that_is_only_on_stdout_comes_back_in_diag_and_in_the_log(self):
        # 代役の omc: err_*.txt は書かず、標準出力にだけ診断（改行は生のものと \n に変えたものの両方）を出す
        import contextlib
        import io
        body = ("printf '\"@@LANGERR:load@@\"\\n\"\"\\n\"@@LANGEND@@\"\\n'\n"
                "printf '\"@@LANGERR:checkmodel@@\"\\n\"Check of X completed successfully.\\nThe model has 7 equation(s) and 8 variables(s).\"\\n\"@@LANGEND@@\"\\n'\n"
                "printf '\"@@LANGERR:check@@\"\\n\"Error: Too few equations, 1 missing\\n  second \\\\\"quoted\\\\\" line\"\\n\"@@LANGEND@@\"\\n'\n"
                "printf '\"@@LANGERR:sim@@\"\\n\"Warning: Subscript out of bounds\\\\nin the simulation\"\\n\"@@LANGEND@@\"\\n'\n")
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            run = O.run_language_model('arrays', 'BrokenMissingEq', stop_time=10.0, tolerance=1e-10, intervals=10, omc=self.fake_omc(tmp, body))
        self.assertIn('Too few equations, 1 missing', run['diag'])
        self.assertIn('second "quoted" line', run['diag'])                     # \" を戻す
        self.assertIn('Subscript out of bounds', run['diag'])
        self.assertIn('in the simulation', run['diag'])                       # \n を戻す
        self.assertEqual(run['diag'].count('Too few equations'), 1)
        self.assertEqual(run['check']['equations'], 7)                        # check.txt が空でも、標準出力の checkModel の文から読む
        self.assertIn('The model has 7 equation(s)', run['check_text'])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            dd.say({**run, 'simulate': True})
        self.assertIn('LANG-DIAG|BrokenMissingEq|Error - Too few equations, 1 missing', out.getvalue())

    def test_the_same_diagnostic_on_stdout_and_in_the_file_is_kept_once(self):
        # 1.28.0-dev: getErrorString は読むと消えるので、片方にだけ出るはずだが、両方に出ても重ねない
        body = ("printf 'Error: dup message' > err_check.txt\n"
                "printf '\"@@LANGERR:check@@\"\\n\"Error: dup message\"\\n\"@@LANGEND@@\"\\n'\n")
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            run = O.run_language_model('arrays', 'BrokenMissingEq', stop_time=10.0, tolerance=1e-10, intervals=10, omc=self.fake_omc(tmp, body))
        self.assertEqual(run['diag'].count('dup message'), 1)

    def test_diagnostic_lines_are_printed_with_the_prefix(self):
        run = {'model': 'BrokenMissingEq', 'mods': '', 'omc': 'v1', 'check_text': 'Check of X failed with 1 error(s).', 'diag': 'Error: too few\n  second line'}
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            dd.say(run)
        lines = out.getvalue().splitlines()
        self.assertEqual(lines[0], 'LANG-DIAG|BrokenMissingEq|omc v1')
        self.assertEqual(lines[1], 'LANG-DIAG|BrokenMissingEq|Check of X failed with 1 error(s).')
        self.assertTrue(all(l.startswith('LANG-DIAG|BrokenMissingEq|') for l in lines))
        self.assertEqual(len(lines), 4)
        self.assertFalse(any('Error:' in l for l in lines))           # ブラウザの検査が例外と数える形にしない
        self.assertIn('LANG-DIAG|BrokenMissingEq|Error - too few', lines)


def synthetic(n, perturb=0.0):
    """N 個の ODE の厳密解から作った omc の結果の表（時刻 0〜7200 s、60 s ごと、終端は 2 行）。perturb は全部の値に足す。"""
    times = [60.0 * i for i in range(121)] + [7200.0]
    out = {'time': times}
    cells = [A.semi_discrete(n, t) for t in times]
    for i in range(1, n + 1):
        out[f'T[{i}]'] = [c[i - 1] + perturb for c in cells]
    return out


def canned(counts=None, perturb=0.0, steady_error=0.0):
    """omc の代役: run_language_model の返り値を、式の数と合成した結果で作る。counts は {(model, mods): (式, 変数)} の差し替え。"""
    counts = counts or {}

    def fake(share, model, mods='', simulate=True, flags=''):
        n = int(mods.split('=')[1]) if mods.startswith('N=') else None
        style = {'WallDirect': 'direct', 'WallFaceFlux': 'faceflux', 'WallSteady': 'steady'}.get(model)
        if style:
            eq, var = counts.get((model, mods), A.predicted_counts(style, n))
            result = None
            if simulate and model != 'WallSteady':
                result = synthetic(n, perturb)
            elif simulate:
                s = A.steady(n)
                result = {'time': [0.0, 60.0], **{f'T[{i}]': [s[i - 1] + steady_error] * 2 for i in range(1, n + 1)}}
            ok = n >= 2
            return {'model': model, 'mods': mods, 'omc': 'vFake', 'check_text': '', 'diag': '', 'check': {'equations': eq, 'variables': var, 'completed': ok}, 'ok': ok, 'result': result}
        if model in ('ArrayOps', 'RangeProbe', *dd.VERSION_DEPENDENT):
            vals = {'ArrayOps': {'dotLoop': 7.5, 'dotSum': 7.5, 'z[3]': 1.5, 'y[5]': 2.5}, 'RangeProbe': {'nFill': 5, 'nA': 4, 'lastA': 4, 'nB': 5, 'firstB': 0},
                    **dd.VERSION_DEPENDENT}[model]
            return {'model': model, 'mods': '', 'omc': 'vFake', 'check_text': '', 'diag': '', 'check': {'equations': 1, 'variables': 1, 'completed': True}, 'ok': True,
                    'result': {'time': [0.0, 1.0], **{k: [v, v] for k, v in vals.items()}}}
        eq_var = dd.BROKEN[model]
        return {'model': model, 'mods': '', 'omc': 'vFake', 'check_text': '', 'diag': '', 'check': {'equations': None if eq_var is None else eq_var[0], 'variables': None if eq_var is None else eq_var[1], 'completed': eq_var is not None},
                'ok': False, 'result': None}

    return fake


class StrictChecksWithoutOmc(unittest.TestCase):
    """STRICT の照合を、代役の結果で動かす。CI で落ちるときの出力も、ここで形を決める。"""

    def run_all(self, **kw):
        with mock.patch.object(dd, 'run_language_model', canned(**kw)):
            return dd.arrays_live_all()

    def test_exact_results_pass_every_check(self):
        checks = self.run_all()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreater(len(checks), 60)
        names = ' '.join(c.name for c in checks)
        for word in ('WallDirect N=32 の式の数', 'WallFaceFlux N=2 の変数の数', 'ODE の厳密解との最大差', '連続の解析解との最大誤差', '定常 N=32', '2 通りの書き方', 'dotLoop', 'BrokenMissingEq は結果を出さない', 'N=1 は検査が通らない'):
            self.assertIn(word, names)

    def test_a_result_off_by_more_than_the_tolerance_fails_with_the_numbers(self):
        checks = self.run_all(perturb=1e-5)           # 許容（1e-7）より大きく、全部の値がずれた
        bad = dd.failures(checks)
        self.assertTrue(any('ODE の厳密解との最大差' in c.name for c in bad))
        with self.assertRaises(AssertionError) as caught:
            dd.require(checks, strict=True)
        message = str(caught.exception)
        for word in ('記録', '今', '許容', '合わない'):
            self.assertIn(word, message)
        self.assertEqual(dd.require(checks, strict=False)[1], len(bad))

    def test_a_result_inside_the_tolerance_passes(self):
        # 手元の測定（Tolerance の 10 倍ほど = 1e-9）は通り、許容（1e-7）の少し内側でも通る。ずれの大きさで通る・通らないが変わる
        self.assertEqual(dd.failures(self.run_all(perturb=1e-9)), [])
        self.assertEqual(dd.failures(self.run_all(perturb=5e-8)), [])

    def test_a_simulation_without_a_result_fails_with_a_readable_list_not_a_type_error(self):
        # S252: CI の 1.27.2 で正しいモデルの result が None になり、`rows_of` が TypeError で落ちて、残りのモデルの診断がログに残らなかった
        def fake(share, model, mods='', simulate=True, flags=''):
            run = canned()(share, model, mods, simulate, flags)
            if model in ('WallDirect', 'WallFaceFlux', 'WallSteady', 'ArrayOps', 'RangeProbe') and simulate:
                run = {**run, 'result': None, 'ok': False, 'diag': 'first diagnostic line\nsecond'}
            return run

        with mock.patch.object(dd, 'run_language_model', fake):
            checks = dd.arrays_live_all()                              # 例外にしない
            bad = [c.name for c in dd.failures(checks)]
            with self.assertRaises(AssertionError) as caught:
                dd.require(checks, strict=True)
        self.assertEqual(len([n for n in bad if '結果が出なかった' in n]), 5 + 3 + 2 + 2)       # 過渡 5 つの N、定常 3、2 通りの書き方 2、ArrayOps と RangeProbe 2
        self.assertTrue(all('first diagnostic line' in n for n in bad if '結果が出なかった' in n))
        message = str(caught.exception)
        for word in ('WallDirect(N=2)', 'WallDirect(N=32)', 'WallSteady(N=4)', 'WallFaceFlux(N=8)', 'ArrayOps', 'RangeProbe', '結果が出なかった'):
            self.assertIn(word, message)

    def test_a_version_dependent_model_without_a_result_does_not_fail_but_says_so(self):
        # S253: 範囲の式に直接添字を付ける形は、CI の 1.27.2 でビルドに失敗した。STRICT が要求しない別のモデルにして、結果が無くても落とさない
        def fake(share, model, mods='', simulate=True, flags=''):
            run = canned()(share, model, mods, simulate, flags)
            if model in dd.VERSION_DEPENDENT:
                run = {**run, 'result': None, 'ok': False, 'diag': '', 'build_log': 'make: *** error'}
            return run

        with mock.patch.object(dd, 'run_language_model', fake):
            checks = dd.arrays_live_all()
        self.assertEqual(dd.failures(checks), [])
        names = [c.name for c in checks if 'この版では結果が出なかった' in c.name]
        self.assertEqual(len(names), len(dd.VERSION_DEPENDENT))
        self.assertTrue(all(any(m in n for n in names) for m in dd.VERSION_DEPENDENT))

    def test_a_version_dependent_model_with_a_result_must_have_the_right_value(self):
        def fake(share, model, mods='', simulate=True, flags=''):
            run = canned()(share, model, mods, simulate, flags)
            if model == 'RangeSubscriptFirst':
                run = {**run, 'result': {'time': [0.0, 1.0], 'firstB': [1.0, 1.0]}}
            return run

        with mock.patch.object(dd, 'run_language_model', fake):
            bad = dd.failures(dd.arrays_live_all())
        self.assertEqual(len(bad), 1)
        self.assertIn('firstB', bad[0].name)
        self.assertEqual(dd.failures(self.run_all()), [])           # 結果が正しければ通る

    def test_the_rewritten_range_probe_still_fails_without_a_result(self):
        def fake(share, model, mods='', simulate=True, flags=''):
            run = canned()(share, model, mods, simulate, flags)
            if model == 'RangeProbe':
                run = {**run, 'result': None, 'ok': False, 'diag': 'x'}
            return run

        with mock.patch.object(dd, 'run_language_model', fake):
            bad = [c.name for c in dd.failures(dd.arrays_live_all())]
        self.assertEqual(len(bad), 1)
        self.assertIn('RangeProbe は結果が出なかった', bad[0])

    def test_a_wrong_equation_count_fails(self):
        checks = self.run_all(counts={('WallFaceFlux', 'N=4'): (8, 9)})
        bad = [c.name for c in dd.failures(checks)]
        self.assertIn('WallFaceFlux N=4 の式の数', bad)
        self.assertIn('WallFaceFlux N=4 の式の数（記録）', bad)

    def test_a_steady_state_that_is_not_the_line_fails(self):
        bad = dd.failures(self.run_all(steady_error=1e-6))
        self.assertTrue(any('定常' in c.name for c in bad))

    def test_a_broken_model_that_produces_a_result_fails(self):
        def fake(share, model, mods='', simulate=True, flags=''):
            run = canned()(share, model, mods, simulate, flags)
            if model == 'BrokenExtraEq':
                run = {**run, 'ok': True, 'result': {'time': [0.0], 'T[1]': [0.0]}}
            return run

        with mock.patch.object(dd, 'run_language_model', fake):
            bad = dd.failures(dd.arrays_live_broken())
        self.assertEqual([c.name for c in bad], ['BrokenExtraEq は結果を出さない'])

    def test_a_missing_count_in_another_version_does_not_fail_the_broken_check(self):
        # 版によって式と変数の数の印字が読めなくても、結果が出ないことだけで通る（文面は見ない）
        def fake(share, model, mods='', simulate=True, flags=''):
            run = canned()(share, model, mods, simulate, flags)
            if model in dd.BROKEN:
                run = {**run, 'check': {'equations': None, 'variables': None, 'completed': True}}
            return run

        with mock.patch.object(dd, 'run_language_model', fake):
            self.assertEqual(dd.failures(dd.arrays_live_broken()), [])

    def test_strict_does_not_depend_on_this_version_s_digits(self):
        # 手元の記録の末尾の桁（2.863779e-02 など）に合わせていない: 記録との差は許容（1e-7）で見る
        bad = dd.failures(self.run_all())
        self.assertEqual(bad, [])
        record = float([r for r in dd.read_rows('arrays', 'errors.csv') if r['N'] == '4'][0]['max_error_vs_continuum'])
        self.assertNotEqual(record, A.space_error(4))        # 記録と厳密解からの値は末尾の桁が違い、それでも通る
        self.assertLess(abs(record - A.space_error(4)), dd.tolerance_of('arrays', 'WallDirect'))


class RecordChecks(unittest.TestCase):
    def test_the_record_agrees_with_the_exact_quantities(self):
        checks = dd.arrays_record_checks()
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(len(checks), 40)             # 計数 13 行 × 2 + 誤差 5 行 × 2 + 定常 3 + 書き方 1。減ると、比べなくなったことに気づける
        self.assertEqual(dd.require(checks, strict=True), (40, 0))

    def test_describe_names_the_quantity_the_record_the_value_and_the_tolerance(self):
        c = dd.compare('N=4 の誤差', 0.0286, 0.05, 1e-7)
        self.assertFalse(c.ok)
        text = dd.describe(c)
        for word in ('N=4 の誤差', '記録 0.0286', '今 0.05', '許容 1e-07'):
            self.assertIn(word, text)
        self.assertTrue(dd.at_most('x', 1e-9, 1e-7).ok)
        self.assertFalse(dd.at_most('x', 2e-7, 1e-7).ok)


class NotebookClaims(unittest.TestCase):
    """ノートの地の文の主張を 1 つずつ（5.4）。"""

    @classmethod
    def setUpClass(cls):
        cls.text = read(ROOT / 'src/marimo/dd_language_arrays.py')
        cls.diag = dd.read_json('arrays', 'diag.json')

    def test_two_ways_of_writing_give_n_and_2n_plus_1_equations_and_the_same_wall(self):
        self.assertIn('N と 2N+1', self.text)
        for n in A.SIZES:
            self.assertEqual(A.predicted_counts('direct', n)[0], n)
            self.assertEqual(A.predicted_counts('faceflux', n)[0], 2 * n + 1)
        self.assertLessEqual(float(dd.read_rows('arrays', 'styles.csv')[0]['max_diff_all_rows']), dd.tolerance_of('arrays', 'WallDirect'))

    def test_halving_the_cell_width_cuts_the_error_to_about_a_quarter_from_n_4_on(self):
        self.assertIn('約 1/4（2 次）', self.text)
        rows = dd.arrays_error_rows()
        self.assertEqual([r[0] for r in rows], list(A.SIZES))
        for (_, _, order), (n, _, _) in zip(rows[1:], rows[1:]):
            self.assertTrue(1.8 <= order <= 2.2, (n, order))
        errors = [r[1] for r in rows]
        self.assertTrue(all(b < a for a, b in zip(errors, errors[1:])))
        for a, b in zip(errors, errors[1:]):
            self.assertTrue(0.2 < b / a < 0.3, (a, b))        # 約 1/4

    def test_the_expected_orders_are_those_of_the_record(self):
        record = {int(r['N']): float(r['max_error_vs_continuum']) for r in dd.read_rows('arrays', 'errors.csv')}
        got = dd.arrays_orders(record)
        for n, o in got.items():
            self.assertTrue(1.8 <= o <= 2.2, (n, o))

    def test_missing_and_extra_equation_models_give_no_result_and_unbalanced_counts(self):
        self.assertIn('結果が出ず、式と変数の数がずれる', self.text)
        for name in ('BrokenMissingEq', 'BrokenExtraEq'):
            d = self.diag[name]
            self.assertFalse(d['produced_result'])
            self.assertNotEqual(d['equations'], d['variables'])
        self.assertLess(self.diag['BrokenMissingEq']['equations'], self.diag['BrokenMissingEq']['variables'])
        self.assertGreater(self.diag['BrokenExtraEq']['equations'], self.diag['BrokenExtraEq']['variables'])
        self.assertEqual(dd.BROKEN['BrokenMissingEq'], (7, 8))
        self.assertEqual(dd.BROKEN['BrokenExtraEq'], (9, 8))

    def test_index_overrun_and_range_minus_stop_before_counting(self):
        self.assertIn('添字の範囲外は、数を数える前に止まる', self.text)
        for name in ('BrokenIndexOverrun', 'BrokenRangeMinus'):
            d = self.diag[name]
            self.assertIsNone(d['equations'])
            self.assertFalse(d['completed'])
        self.assertIsNone(dd.BROKEN['BrokenIndexOverrun'])

    def test_the_named_variable_is_not_the_one_without_an_equation(self):
        self.assertIn('足りない式の持ち主とは限らない', self.text)
        self.assertIn('Variable T[1] does not have any remaining equation', self.diag['BrokenMissingEq']['diag'])
        source = read(ROOT / 'src/Modelica/language-experiments/arrays/BrokenMissingEq.mo')
        self.assertIn('for i in 2:N - 2 loop', source)       # 式が届かないのは T[N - 1]
        self.assertIn('C * der(T[1]) =', source)             # T[1] には式がある

    def test_the_explanation_of_ranges_and_for(self):
        for phrase in ('`1:N - 1` は `1:(N - 1)`', '`(1:N) .- 1` が 0 から N - 1 まで', '`algorithm` の `for` は代入を順に実行し'):
            self.assertIn(phrase, self.text)
        v = {r['name']: float(r['value']) for r in dd.read_rows('arrays', 'arrayops.csv')}
        n = 5
        self.assertEqual((v['nA'], v['lastA'], v['nB'], v['firstB']), (n - 1, n - 1, n, 0))
        counts = {(r['model'], r['N']): int(r['equations']) for r in dd.read_rows('arrays', 'counts.csv')}
        self.assertEqual(counts[('ArrayOps', '5')], 2 * n + 2)          # for 方程式 N + 和 1 + algorithm の N + 1

    def test_the_error_table_covers_one_to_two_hours_on_every_row(self):
        self.assertIn('1 時間から 2 時間までの全部の行', self.text)
        self.assertEqual((A.T_FROM, A.STOP), (3600.0, 7200.0))
        self.assertEqual({r['rows'] for r in dd.read_rows('arrays', 'errors.csv')}, {'62'})

    def test_the_provenance_says_the_ci_version_is_checked_after_the_merge(self):
        # S259: main に入ったあと、CI の run 52441958705 で 1.27.2 を実行した。「あとで確かめる」「それまでは未実行」は事実に置き換えた
        self.assertIn('run 52441958705 の `openmodelica` ジョブで実行した', self.text)
        self.assertNotIn('main に入ったあとの run で確かめる', self.text)
        self.assertNotIn('それまでは未実行', self.text)


class Profile(unittest.TestCase):
    def test_profile_chart_and_the_error_rows_need_no_omc(self):
        svg = dd.arrays_profile_chart(8, 3600.0)
        self.assertTrue(svg.startswith('<?xml') or svg.startswith('<svg'))
        for n in A.SIZES:
            for t in (600.0, 3600.0, 7200.0):
                exact = A.semi_discrete(n, t)
                self.assertEqual(len(exact), n)
                self.assertTrue(all(0.0 <= v <= 1.0 for v in exact))      # 1 K から 0 K の間（限界の外へ出ない）


if __name__ == '__main__':
    unittest.main()
