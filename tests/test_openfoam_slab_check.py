"""src/OpenFOAM/solid-slab/check.py の読み取りと合否（S011）。OpenFOAM は使わず、合成の T ファイルで確かめる。"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('slab_check', ROOT / 'src/OpenFOAM/solid-slab/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def write_case(root, time, values):
    (root / '0').mkdir()
    (root / time).mkdir()
    body = '\n'.join(f'{v!r}' for v in values)
    (root / time / 'T').write_text(f'FoamFile {{ object T; }}\ninternalField   nonuniform List<scalar> \n{len(values)}\n(\n{body}\n)\n;\n')


class SlabCheck(unittest.TestCase):
    def run_case(self, time, values):
        with tempfile.TemporaryDirectory() as d:
            write_case(Path(d), time, values)
            return check.main(d)

    def test_transient_model_passes_and_offset_fails(self):
        model = check.fv_1d(100, 1.0)
        self.assertEqual(self.run_case('100', model), 0)
        self.assertEqual(self.run_case('100', [v + 0.05 for v in model]), 1)

    def test_steady_linear_passes_and_offset_fails(self):
        linear = [310 - 10 * (i + 0.5) / 20 for i in range(20)]
        self.assertEqual(self.run_case('20000', linear), 0)
        self.assertEqual(self.run_case('20000', [v + 0.02 for v in linear]), 1)

    def test_a_nonfinite_cell_is_rejected_not_passed(self):
        # max(abs(..)) は途中の NaN を無視するので、読む所で止める（S033）。過渡・定常とも
        model = check.fv_1d(100, 1.0)
        linear = [310 - 10 * (i + 0.5) / 20 for i in range(20)]
        for time, values in (('100', model), ('20000', linear)):
            for bad in (float('nan'), float('inf')):
                with self.assertRaises(ValueError):
                    self.run_case(time, values[:7] + [bad] + values[8:])

    def test_wrong_cell_count_is_rejected(self):
        with self.assertRaises(ValueError):
            self.run_case('100', [300.0] * 19)


if __name__ == '__main__':
    unittest.main()
