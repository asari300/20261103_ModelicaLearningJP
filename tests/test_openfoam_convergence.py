"""src/OpenFOAM/solid-slab/convergence.py の判定（S015）。OpenFOAM は使わず、同じ離散化の 1 次元モデルの解を合成の T ファイルにして確かめる。"""
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLAB = ROOT / 'src/OpenFOAM/solid-slab'
spec = importlib.util.spec_from_file_location('slab_convergence', SLAB / 'convergence.py')
convergence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(convergence)
check = convergence.check


def make_case(root, name, values, dt):
    case = Path(root) / name
    (case / 'system').mkdir(parents=True)
    (case / '100').mkdir()
    (case / 'system/controlDict').write_text(f'application foamRun;\nendTime 100;\ndeltaT {dt!r};\n')
    body = '\n'.join(f'{v!r}' for v in values)
    (case / '100/T').write_text(f'FoamFile {{ object T; }}\ninternalField   nonuniform List<scalar> \n{len(values)}\n(\n{body}\n)\n;\n')
    return str(case)


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = convergence.main(argv)
    return code, out.getvalue()


class ConvergenceTest(unittest.TestCase):
    def spatial_cases(self, root, offset80=0.0):
        cases = []
        for n in (20, 40, 80):
            values = check.fv_1d(100, 0.025, n)
            if n == 80:
                values = [v + offset80 for v in values]
            cases.append(make_case(root, f'n{n}', values, 0.025))
        return cases

    def test_second_order_in_space_passes(self):
        with tempfile.TemporaryDirectory() as d:
            code, out = run(['--spatial', *self.spatial_cases(d)])
        self.assertEqual(code, 0, out)

    def test_error_that_does_not_shrink_like_dx_squared_fails(self):
        with tempfile.TemporaryDirectory() as d:
            code, out = run(['--spatial', *self.spatial_cases(d, offset80=0.01)])
        self.assertEqual(code, 1, out)

    def test_first_order_in_time_passes_and_a_frozen_solution_fails(self):
        with tempfile.TemporaryDirectory() as d:
            dts = (1.0, 0.5, 0.25, 0.125)
            cases = [make_case(d, f'dt{dt}', check.fv_1d(100, dt, 40), dt) for dt in dts]
            code, out = run(['--temporal', *cases])
            self.assertEqual(code, 0, out)
            same = [make_case(d, f'same{dt}', check.fv_1d(100, 1.0, 40), dt) for dt in dts]
            code, out = run(['--temporal', *same])
            self.assertEqual(code, 1, out)

    def test_wrong_last_time_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            case = make_case(d, 'c', check.fv_1d(100, 1.0, 20), 1.0)
            (Path(case) / '100').rename(Path(case) / '50')
            with self.assertRaises(ValueError):
                convergence.load(case)


if __name__ == '__main__':
    unittest.main()
