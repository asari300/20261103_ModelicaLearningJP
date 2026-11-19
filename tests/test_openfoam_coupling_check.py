"""src/OpenFOAM/solid-slab/check_coupling.py の判定（S015）。OpenFOAM は使わず、同じ離散化の 1 次元の連成モデルが書いた合成のケースで確かめる。"""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('slab_coupling', ROOT / 'src/OpenFOAM/solid-slab/check_coupling.py')
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)
check = cc.check
DT, CAP, STEPS = 10.0, 100000.0, 30


def synthetic_case(root, flip_cold=False, shift_0d=0.0, bump_slab=0.0, nan_cell=False, zero_hot=False):
    root = Path(root)
    temp, t0d = [check.T_COLD] * check.N, check.T_COLD
    lines = []
    for k in range(1, STEPS + 1):
        temp = check.fv_step(temp, DT, check.T_HOT, t0d)
        half = 0.5 / check.N
        q_hot = check.K * (check.T_HOT - temp[0]) / half
        q_cold = check.K * (t0d - temp[-1]) / half  # 固体への流入（正が入る向き）
        folder = root / format(k * DT, '.12g')
        folder.mkdir()
        shown_temp = [v + bump_slab for v in temp] if k == STEPS else temp
        if nan_cell and k == STEPS:
            shown_temp = shown_temp[:7] + [float('nan')] + shown_temp[8:]
        body = '\n'.join(repr(v) for v in shown_temp)
        (folder / 'T').write_text(f'FoamFile {{ object T; }}\ninternalField   nonuniform List<scalar> \n{check.N}\n(\n{body}\n)\n;\nboundaryField\n{{\n hot {{ type fixedValue; value uniform 310; }}\n}}\n')
        shown = -q_cold if flip_cold else q_cold
        (folder / 'wallHeatFlux.at_exchange').write_text(f'FoamFile {{ object wallHeatFlux; }}\ninternalField uniform 0;\nboundaryField\n{{\n hot {{ type calculated; value uniform {0.0 if zero_hot else q_hot!r}; }}\n cold {{ type calculated; value uniform {shown!r}; }}\n insulated {{ type calculated; value uniform 0; }}\n}}\n')
        power = -q_cold
        t0d += power * DT / CAP
        lines.append(json.dumps({'step': k, 'time_s': k * DT, 'power_w': power, 'temperature_k': t0d + (shift_0d if k == STEPS else 0.0),
                                 'external_energy_j': power * DT, 'cfd_energy_j': -power * DT, 'dt_s': DT, 'capacity_j_k': CAP, 'area_m2': 1.0}))
    (root / 'coupling.jsonl').write_text('\n'.join(lines) + '\n')


class CouplingCheck(unittest.TestCase):
    def verdict(self, **kwargs):
        with tempfile.TemporaryDirectory() as d:
            synthetic_case(d, **kwargs)
            return cc.verdict(cc.analyse(d))

    def test_consistent_coupled_run_passes(self):
        self.assertEqual(self.verdict(), [])

    def test_the_zero_d_model_warms_up_in_the_right_direction(self):
        with tempfile.TemporaryDirectory() as d:
            synthetic_case(d)
            res = cc.analyse(d)
        self.assertGreater(res['t0d_end'], check.T_COLD)
        self.assertLessEqual(res['qcold_max'], cc.SOLVER_FLUX_TOL)

    def test_wrong_sign_of_the_cold_wall_flux_is_reported(self):
        messages = ' '.join(self.verdict(flip_cold=True))
        self.assertIn('cold wall', messages)

    def test_slab_that_stores_more_energy_than_flowed_in_is_reported(self):
        messages = ' '.join(self.verdict(bump_slab=0.5))
        self.assertIn('slab energy balance', messages)

    def test_a_run_where_nothing_reaches_the_zero_d_passes(self):
        # 教材のコマンド（--dt 1 --steps 10）では 10 s で cold 面に熱が届かない。ext = 0 でも割り算で落ちない
        global STEPS
        old, STEPS = STEPS, 3
        try:
            self.assertEqual(self.verdict(), [])
        finally:
            STEPS = old

    def test_zero_d_temperature_that_disagrees_with_the_energy_is_reported(self):
        messages = ' '.join(self.verdict(shift_0d=0.01))
        self.assertIn('0D energy balance', messages)

    def test_a_nonfinite_cell_is_rejected_not_passed(self):
        with tempfile.TemporaryDirectory() as d:
            synthetic_case(d, nan_cell=True)
            with self.assertRaises(ValueError):
                cc.analyse(d)

    def test_a_nonfinite_value_in_coupling_jsonl_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            synthetic_case(d)
            path = Path(d) / 'coupling.jsonl'
            path.write_text(path.read_text().replace('"power_w": ', '"power_w": NaN, "was": ', 1))
            with self.assertRaises(ValueError):
                cc.analyse(d)

    def test_no_heat_through_the_hot_wall_fails_with_a_reason_instead_of_dividing_by_zero(self):
        with tempfile.TemporaryDirectory() as d:
            synthetic_case(d, zero_hot=True)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = cc.main(d)
        self.assertEqual(code, 1)
        self.assertIn('FAIL:', out.getvalue())


if __name__ == '__main__':
    unittest.main()
