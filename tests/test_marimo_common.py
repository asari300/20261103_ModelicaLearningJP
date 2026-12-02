"""src/marimo/_common.py の run_modelica が、途中で止まった omc の実行を成功にしないことの試験（S095、S094 の M1）。

実 omc は使わない。PATH の先頭に置いた代役の `omc`（シェルスクリプト）が、モデルの結果 CSV を途中まで（または最後まで）書く。
実 omc の出力の形（`resultFile = ""`、終了コード 0）は S094 のレビューと S095 の作業記録に残してある。
実 Modelica の成功は CI の openmodelica ジョブが見る。
"""
import importlib.util
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _common  # noqa: E402

# .mos から fileNamePrefix と stopTime を読み、時刻 0..stopTime（FAKE_LAST までで止める）を cwd に書く
FAKE_OMC = r'''#!/bin/sh
mos=$1
prefix=$(sed -n 's/.*fileNamePrefix="\([A-Za-z0-9_]*\)".*/\1/p' "$mos")
stop=$(sed -n 's/.*stopTime=\([0-9.]*\).*/\1/p' "$mos")
last=${FAKE_LAST:-$stop}
printf 'time,x\n' > "${prefix}_res.csv"
for t in 0 $(awk -v l="$last" 'BEGIN{for(i=1;i<=10;i++) printf "%g ", l*i/10}'); do printf '%s,1\n' "$t" >> "${prefix}_res.csv"; done
if [ "${FAKE_FAILED_RECORD:-0}" = 1 ]; then
  printf 'record SimulationResult\n    resultFile = "",\n    messages = "Simulation execution failed for model: %s\n"\nend SimulationResult;\n' "$prefix"
else
  printf 'record SimulationResult\n    resultFile = "/tmp/%s_res.csv",\n    messages = ""\nend SimulationResult;\n' "$prefix"
fi
exit "${FAKE_EXIT:-0}"
'''


def run_with_fake_omc(**env):
    with tempfile.TemporaryDirectory() as tmp:
        omc = Path(tmp) / 'omc'
        omc.write_text(FAKE_OMC, encoding='utf-8')
        omc.chmod(omc.stat().st_mode | stat.S_IXUSR)
        with mock.patch.dict(os.environ, {'PATH': f'{tmp}:{os.environ["PATH"]}', **env}):
            return _common.run_modelica('RC', 5)


class RunModelicaTest(unittest.TestCase):
    def test_complete_run_is_returned(self):
        res = run_with_fake_omc()
        self.assertEqual(res['time'][-1], 5.0)

    def test_stopped_early_with_exit_code_0_and_failed_record_raises(self):
        # 実 omc の assert 途中停止: 終了コード 0、結果 CSV は途中まで、simulate の返り値は resultFile = ""
        with self.assertRaises(RuntimeError):
            run_with_fake_omc(FAKE_LAST='2.5', FAKE_FAILED_RECORD='1')

    def test_stopped_early_without_any_message_raises(self):
        # 返り値の形に頼らず、結果の最後の時刻が stopTime に届かないことだけで落ちる
        with self.assertRaises(RuntimeError):
            run_with_fake_omc(FAKE_LAST='2.5')

    def test_stopped_early_with_exit_code_1_raises(self):
        with self.assertRaises(RuntimeError):
            run_with_fake_omc(FAKE_LAST='2.5', FAKE_EXIT='1')

    def test_complete_csv_with_exit_code_1_raises(self):
        with self.assertRaises(RuntimeError):
            run_with_fake_omc(FAKE_EXIT='1')

    def test_missing_omc_is_not_a_failure(self):
        # 「omc が無い」（未実行）は RuntimeError（失敗）と区別できる FileNotFoundError のまま
        with mock.patch.object(_common, 'omc_path', return_value=None):
            with self.assertRaises(FileNotFoundError):
                _common.run_modelica('RC', 5)


@unittest.skipUnless(importlib.util.find_spec('marimo'), 'marimo が無い（CI の marimo / openmodelica ジョブが同じ経路を通す）')
class StrictNotebookTest(unittest.TestCase):
    def run_notebook(self, **env):
        with tempfile.TemporaryDirectory() as tmp:
            omc = Path(tmp) / 'omc'
            omc.write_text(FAKE_OMC, encoding='utf-8')
            omc.chmod(omc.stat().st_mode | stat.S_IXUSR)
            full = {**os.environ, 'PATH': f'{tmp}:{os.environ["PATH"]}', 'MODELICALEARNING_STRICT_OMC': '1', **env}
            return subprocess.run([sys.executable, str(ROOT / 'src/marimo/ch05_euler_stability.py')],
                                  env=full, capture_output=True, text=True, timeout=300)

    def test_strict_notebook_fails_when_omc_stops_early(self):
        done = self.run_notebook(FAKE_LAST='2.5', FAKE_FAILED_RECORD='1')
        self.assertNotEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == '__main__':
    unittest.main()
