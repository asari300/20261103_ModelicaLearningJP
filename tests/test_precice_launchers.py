"""precice-slab/run.py と heater.py の起動まわり（S033）。OpenFOAM も preCICE も使わず、偽の実行ファイルと偽の precice モジュールで確かめる。"""
import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEATER = ROOT / 'src/Python/precice/heater.py'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fake_exe(path, body):
    path.write_text(f'#!{sys.executable}\n{body}\n')
    path.chmod(0o755)


class PreciceSlabRun(unittest.TestCase):
    def test_a_failing_participant_stops_the_other_and_returns_quickly(self):
        run = load('precice_slab_run', ROOT / 'src/OpenFOAM/precice-slab/run.py')
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            bin_dir = d / 'bin'
            bin_dir.mkdir()
            fmu = d / 'data/cache/thermal-native/ThermalNative.fmu'
            fmu.parent.mkdir(parents=True)
            fmu.touch()
            fake_exe(bin_dir / 'blockMesh', 'pass')
            fake_exe(bin_dir / 'fmiprecice', 'raise SystemExit(1)')  # 室がすぐ失敗する
            fake_exe(bin_dir / 'laplacianFoam', f'import os, time\nopen({str(d / "foam.pid")!r}, "w").write(str(os.getpid()))\ntime.sleep(60)')
            run.ROOT = d  # FMU の探索と既定の作業場所だけを差し替える（ケースの雛形は HERE のまま）
            old_path = os.environ['PATH']
            os.environ['PATH'] = f'{bin_dir}{os.pathsep}{old_path}'
            start = time.monotonic()
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run.main([str(d / 'work')])
            finally:
                os.environ['PATH'] = old_path
            elapsed = time.monotonic() - start
            self.assertEqual(code, 1)
            self.assertLess(elapsed, 10)
            pid = int((d / 'foam.pid').read_text())
            with self.assertRaises(ProcessLookupError):  # 偽の laplacianFoam が孤児で残っていない
                os.kill(pid, 0)


class HeaterPath(unittest.TestCase):
    def test_config_path_does_not_depend_on_the_working_directory(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'numpy.py').write_text('def zeros(shape): return None\n')
            (d / 'precice.py').write_text(
                'from pathlib import Path\n'
                'class Participant:\n'
                '    def __init__(self, name, config, rank, size):\n'
                f'        Path({str(d / "seen")!r}).write_text("ok" if Path(config).is_file() else "missing " + config)\n'
                '        raise SystemExit(0)\n')
            env = {**os.environ, 'PYTHONPATH': str(d)}
            subprocess.run([sys.executable, str(HEATER)], cwd=d, env=env, check=True, timeout=30)
            self.assertEqual((d / 'seen').read_text(), 'ok')


if __name__ == '__main__':
    unittest.main()
