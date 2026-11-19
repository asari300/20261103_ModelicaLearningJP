"""src/OpenFOAM/precice-slab/check.py の判定（S020）。OpenFOAM も preCICE も使わず、同じ順序の連成を 1 次元モデルで計算して作った合成のケースで確かめる。"""
import contextlib
import importlib.util
import io
import math
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('precice_slab_check', ROOT / 'src/OpenFOAM/precice-slab/check.py')
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)
slab = pc.slab
WINDOWS = 40


def synthetic_case(root, bump_slab=0.0, scale_q=1.0, room_offset=0.0, nan_cell=False):
    root = Path(root)
    cells, room, q = [pc.T_SLAB0] * pc.N, pc.T_ROOM0, 0.0
    rows = [(0.0, 0.0, room)]
    for n in range(1, WINDOWS + 1):
        used = q
        room = room + (pc.T_ENV + used / pc.G - room) * (1 - math.exp(-pc.G * pc.DT / pc.C))
        cells = slab.fv_step(cells, pc.DT, pc.T_HOT, room)
        q = pc.K * (cells[-1] - room) / pc.HALF
        shown = [v + bump_slab for v in cells] if n == WINDOWS else cells
        if nan_cell and n == WINDOWS:
            shown = shown[:7] + [float('nan')] + shown[8:]
        folder = root / 'solid' / format(n * pc.DT, '.12g')
        folder.mkdir(parents=True)
        body = '\n'.join(repr(v) for v in shown)
        (folder / 'T').write_text(f'FoamFile {{ object T; }}\ninternalField   nonuniform List<scalar> \n{pc.N}\n(\n{body}\n)\n;\nboundaryField\n{{\n hot {{ type fixedValue; value uniform 310; }}\n interface {{ type fixedValue; value uniform {room!r}; }}\n}}\n')
        rows.append((n * pc.DT, used * scale_q, room + (room_offset if n == WINDOWS else 0.0)))
    (root / 'room.csv').write_text('"time","Q","T"\n' + '\n'.join(f'{t!r},{q_!r},{r!r}' for t, q_, r in rows) + f'\n{rows[-1][0]!r},{rows[-1][1]!r},{rows[-1][2]!r}\n')


class PreciceSlabCheck(unittest.TestCase):
    def verdict(self, **kwargs):
        with tempfile.TemporaryDirectory() as d:
            synthetic_case(d, **kwargs)
            return pc.verdict(pc.analyse(d))

    def test_consistent_coupled_run_passes(self):
        self.assertEqual(self.verdict(), [])

    def test_the_duplicate_last_row_of_room_csv_is_tolerated(self):
        with tempfile.TemporaryDirectory() as d:
            synthetic_case(d)
            self.assertEqual(len(pc.read_room(d)), WINDOWS + 1)

    def test_a_slab_that_stores_more_energy_than_flowed_in_is_reported(self):
        self.assertIn('slab energy balance', ' '.join(self.verdict(bump_slab=0.5)))

    def test_heat_flux_that_does_not_reach_the_room_is_reported(self):
        self.assertIn('Heat-Flux read by the room', ' '.join(self.verdict(scale_q=1.01)))

    def test_room_temperature_that_is_not_the_fmu_update_is_reported(self):
        self.assertIn('analytic FMU update', ' '.join(self.verdict(room_offset=0.01)))

    def test_the_steady_state_is_a_hot_slab_between_the_two_temperatures(self):
        self.assertTrue(pc.T_ENV < pc.STEADY < pc.T_HOT)
        self.assertAlmostEqual(pc.STEADY, 309.1976190476, places=8)

    def test_a_nonfinite_cell_or_room_value_is_rejected_not_passed(self):
        with tempfile.TemporaryDirectory() as d:
            synthetic_case(d, nan_cell=True)
            with self.assertRaises(ValueError):
                pc.analyse(d)
        with tempfile.TemporaryDirectory() as d:
            synthetic_case(d)
            path = Path(d) / 'room.csv'
            lines = path.read_text().split('\n')
            lines[5] = lines[5].rsplit(',', 1)[0] + ',nan'
            path.write_text('\n'.join(lines))
            with self.assertRaises(ValueError):
                pc.analyse(d)

    def test_a_one_row_room_csv_fails_with_a_reason_instead_of_dividing_by_zero(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'room.csv').write_text('time,Q,T\n0,0,293.15\n')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = pc.main(d)
        self.assertEqual(code, 1)
        self.assertIn('FAIL:', out.getvalue())


if __name__ == '__main__':
    unittest.main()
