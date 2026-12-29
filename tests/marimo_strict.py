"""STRICT（MODELICALEARNING_STRICT_OMC=1）のノートが、途中で止まった omc で失敗することの試験（S095、S094 の M1）。

marimo が要るので core の群には置かない（core は skip を失敗にする）。名前を test_ で始めないのは browser_ui.py と同じ流儀。
scripts/marimo_check.sh が .venv-marimo の Python で動かす（CI の marimo ジョブと openmodelica ジョブの最後の step）。
代役の omc は tests/test_marimo_common.py のもの。実 omc は使わない。
"""
import ast
import inspect
import os
import re
import runpy
import stat
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.test_marimo_common import FAKE_OMC  # noqa: E402


class StrictNotebookTest(unittest.TestCase):
    def run_notebook(self, **env):
        with tempfile.TemporaryDirectory() as tmp:
            omc = Path(tmp) / 'omc'
            omc.write_text(FAKE_OMC, encoding='utf-8')
            omc.chmod(omc.stat().st_mode | stat.S_IXUSR)
            full = {**os.environ, 'PATH': f'{tmp}:{os.environ["PATH"]}', 'MODELICALEARNING_STRICT_OMC': '1', **env}
            return subprocess.run([sys.executable, str(ROOT / 'src/marimo/ch05_euler_stability.py')],
                                  env=full, capture_output=True, text=True, timeout=300)

    def test_strict_notebook_passes_when_the_fake_run_is_complete(self):
        # 失敗の試験が「どんな代役でも落ちる」ことで通らないように、正しい代役では通ることも見る
        done = self.run_notebook()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_strict_notebook_fails_when_omc_stops_early(self):
        done = self.run_notebook(FAKE_LAST='2.5', FAKE_FAILED_RECORD='1')
        self.assertNotEqual(done.returncode, 0, done.stdout + done.stderr)


class MarkdownIndentTest(unittest.TestCase):
    """mo.md に渡す文字列で、見出し・箇条書き・番号つきの行が 4 空白以上字下げされたまま残らないこと（S101）。

    f-string に複数行の値（箇条書きなど）を埋めると、marimo が行う cleandoc の後に字下げが残り、
    見出しが生の `###` で出る・箇条書きが入れ子になる。表の行（`|`）は、表の途中なら字下げされていても描画されるので見ない。
    ただし空行の直後の行（表の最初の行・地の文）が 4 空白以上残ると、コードブロックになって生の `|` や `` ` `` で出る（S153、ブラウザで開いて見つけた。
    `"\n".join(` の先頭が 0 字下げで、cleandoc が字下げを引ききれなかった）。
    """
    BAD = re.compile(r'^ {4,}(#{1,6} |[-*] |\d+\. )')
    TABLE_START = re.compile(r'^ {4,}\S')

    def scan(self, paths):
        # S277: 字下げを見るだけなので omc のセルは動かさない（STRICT のとき、これが全ノートの omc のセルをもう一度動かし step の 46% を使っていた）。
        # STRICT は _common が import の時点で環境変数から読んで持つので、環境変数と、それを写した 2 つのモジュールの値を、走査のあいだだけ外す（終われば元に戻る）。
        # 見なくなる範囲: 11 の omc のセル（ch05・ch08・ch09・ch10 と dd_language の analysis・arrays・data・diag・events・names・units に 1 つずつ）の mo.md 22 個。
        # どれも「未実行」の 1 行と、数・版・固定の文を埋めた短い文で、omc の結果の複数行は入らない（失敗は require が落とす）。字下げの落とし穴の形は無い
        import _common
        import _dd_language
        with mock.patch.dict(os.environ), mock.patch.object(_common, 'STRICT', False), mock.patch.object(_dd_language, 'STRICT', False):
            os.environ.pop('MODELICALEARNING_STRICT_OMC', None)
            return self._scan(paths)

    def _scan(self, paths):
        import marimo as mo
        seen = []
        real = mo.md
        mo.md = lambda text, *a, **k: (seen.append(text), real(text, *a, **k))[1]
        found = []
        try:
            for path in paths:
                seen.clear()
                sys.path.insert(0, str(path.parent))
                try:
                    runpy.run_path(str(path), run_name='__main__')
                except SystemExit:
                    pass
                finally:
                    sys.path.remove(str(path.parent))
                for text in seen:
                    prev = ''
                    for line in inspect.cleandoc(text).split('\n'):
                        if self.BAD.match(line) or (self.TABLE_START.match(line) and not prev.strip()):
                            found.append(f'{path.name}: {line.strip()[:60]}')
                        prev = line
        finally:
            mo.md = real
        return found

    def test_no_notebook_leaves_indented_heading_or_list_lines(self):
        notes = sorted((ROOT / 'src/marimo').glob('ch*.py')) + sorted((ROOT / 'src/marimo').glob('dd_*.py'))
        self.assertEqual(self.scan(notes), [])

    def test_the_scan_does_not_run_omc_even_when_strict_is_set(self):
        # S277: CI の openmodelica ジョブ（STRICT=1、omc あり）では、この走査が全ノートの omc のセルをもう一度動かし、step の 46% を使っていた。
        # 呼ばれたら記録して失敗する omc を PATH の先頭に置き、STRICT を立てた状態で、omc のセルを持つ 2 本を走査する。走査のあと、STRICT の設定は元に戻っていること
        import _common
        import _dd_language
        notes = [ROOT / 'src/marimo/ch05_euler_stability.py', ROOT / 'src/marimo/dd_language_units.py']
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / 'calls.txt'
            omc = Path(tmp) / 'omc'
            omc.write_text('#!/bin/sh\necho "$@" >> "$FAKE_OMC_LOG"\nexit 1\n', encoding='utf-8')
            omc.chmod(omc.stat().st_mode | stat.S_IXUSR)
            env = {'PATH': f'{tmp}:{os.environ["PATH"]}', 'MODELICALEARNING_STRICT_OMC': '1', 'FAKE_OMC_LOG': str(log)}
            with mock.patch.dict(os.environ, env), mock.patch.object(_common, 'STRICT', True), mock.patch.object(_dd_language, 'STRICT', True):
                try:
                    found = self.scan(notes)
                finally:
                    calls = log.read_text(encoding='utf-8') if log.exists() else ''
                    restored = (os.environ.get('MODELICALEARNING_STRICT_OMC'), _common.STRICT, _dd_language.STRICT)
        self.assertEqual(calls, '', 'omc was called by the indentation scan')
        self.assertEqual(found, [])
        self.assertEqual(restored, ('1', True, True))


class ArrayDisplayTest(unittest.TestCase):
    """mo.ui.array を、そのまま mo.hstack・mo.vstack に並べたり、セルの最後の式にしたりしないこと（S154、ブラウザで開いて見つけた）。

    そのままだと marimo は配列を JSON の木（`"array": [ 4 Items`、`0:`、`1:`）として出す。部品としては動くが、学習者には部品に見えない。
    `array.vstack()`・`array.hstack()`（中の部品を並べる）か `array[i]` を使う。
    """

    @staticmethod
    def stacked_arrays(source):
        tree = ast.parse(source)
        arrays = {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
                  and ast.unparse(n.value.func) == 'mo.ui.array' for t in n.targets if isinstance(t, ast.Name)}
        found = []
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ('hstack', 'vstack') and n.args and isinstance(n.args[0], ast.List):
                found += [e.id for e in n.args[0].elts if isinstance(e, ast.Name) and e.id in arrays]
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Name) and n.value.id in arrays:
                found.append(n.value.id)
        return found

    def test_the_check_sees_a_bare_array_in_hstack(self):
        # 検査自身が、誤りの形を見つけられること（直す前の ch30 の形）
        bad = 'rows = mo.ui.array([mo.ui.slider(0, 1)])\nmo.hstack([rows, 1])\n'
        good = 'rows = mo.ui.array([mo.ui.slider(0, 1)])\nmo.hstack([rows.vstack(), 1])\n'
        self.assertEqual(self.stacked_arrays(bad), ['rows'])
        self.assertEqual(self.stacked_arrays(good), [])

    def test_no_notebook_shows_an_array_as_a_json_tree(self):
        found = []
        for path in sorted((ROOT / 'src/marimo').glob('*.py')):
            found += [f'{path.name}: {name}' for name in self.stacked_arrays(path.read_text(encoding='utf-8'))]
        self.assertEqual(found, [])


class SliderGridTest(unittest.TestCase):
    """mo.ui.slider(start, stop, step=…, value=…) の既定値と上端が、start から step の整数倍で、小数の桁が step より多くないこと（S154、ブラウザで開いて見つけた）。

    つまみを動かした値は、start + k*step を step の桁に丸めた値になる。`273.15, 283.15, step=1, value=278.15` だと、動かした後の値は 278 で、
    既定の 278.15 には戻れない（本文の条件に戻れず、出力が最初と違う）。そういうときは `steps=[…]` で値の一覧を渡す。
    """

    @staticmethod
    def off_grid(source):
        found = []
        for n in ast.walk(ast.parse(source)):
            if not (isinstance(n, ast.Call) and ast.unparse(n.func) == 'mo.ui.slider'):
                continue
            a = dict(zip(('start', 'stop', 'step'), n.args))
            a.update({k.arg: k.value for k in n.keywords})
            try:
                start, stop, step, value = (ast.literal_eval(a[k]) if k in a else None for k in ('start', 'stop', 'step', 'value'))
            except ValueError:
                continue  # 値が式（steps= や変数）のものは、この検査では見ない
            if start is None or stop is None:
                continue
            step = 1 if step is None else step
            D = lambda x: Decimal(str(x))
            digits = lambda x: max(0, -D(x).as_tuple().exponent)
            if any((D(v) - D(start)) % D(step) != 0 for v in (value, stop) if v is not None) \
                    or any(digits(v) > digits(step) for v in (start, stop, value) if v is not None):
                found.append(ast.unparse(n)[:80])
        return found

    def test_the_check_sees_an_off_grid_default(self):
        self.assertEqual(len(self.off_grid('mo.ui.slider(273.15, 283.15, step=1, value=278.15)')), 1)
        self.assertEqual(self.off_grid('mo.ui.slider(0.1, 1.0, step=0.1, value=0.2)'), [])
        self.assertEqual(self.off_grid('mo.ui.slider(steps=[273.15, 274.15], value=273.15)'), [])

    def test_every_slider_default_is_on_its_grid(self):
        found = []
        for path in sorted((ROOT / 'src/marimo').glob('*.py')):
            found += [f'{path.name}: {c}' for c in self.off_grid(path.read_text(encoding='utf-8'))]
        self.assertEqual(found, [])


if __name__ == '__main__':
    unittest.main()
