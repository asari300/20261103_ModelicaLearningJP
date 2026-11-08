"""src/Modelica/external/verify_buildings.py の判定（S025）。OpenModelica も Buildings も使わず、つじつまの合う合成のデータで確かめる。"""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('verify_buildings', ROOT / 'src/Modelica/external/verify_buildings.py')
vb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vb)
LOG_OK = 'Check of Buildings.Examples.SimpleHouse completed successfully.'
N = 1441


def synthetic(**override):
    t = [60.0 * i for i in range(N)]
    heater_q = [700.0 if i < 1000 else 0.0 for i in range(N)]
    wall_t = [293.15 + 1.0e-5 * x for x in t]
    q_wall = vb.C_WALL * 1.0e-5   # C dT/dt（一定）
    data = {
        'time': t,
        'senTemZonAir.T': [294.15 + 0.4 * ((-1) ** (i // 200)) for i in range(N)],
        'walCap.T': wall_t,
        'walCap.port.Q_flow': [q_wall] * N,
        'weaBus.TDryBul': [268.15 + 5.0 * i / N for i in range(N)],
        'heaWat.u': [1.0 if q else 0.0 for q in heater_q],
        'heaWat.Q_flow': heater_q,
        'rad.Q_flow': [-q for q in heater_q],       # Buildings の放熱器は出した熱の符号が反対
        'rad.QRad_flow': [0.0] * N,
        'rad.QCon_flow': [-q for q in heater_q],
        'vavDam.y': [0.25 + 0.5 * i / N for i in range(N)],
        'win.Q_flow': [0.0] * N,
        'walRes.Q_flow': [0.0] * N,
        'conRes.Q_flow': [q_wall] * N,
    }
    data['zon.T'] = list(data['senTemZonAir.T'])
    data.update(override)
    return data


class BuildingsCheck(unittest.TestCase):
    def problems(self, **override):
        return vb.check(LOG_OK, synthetic(**override))[0]

    def test_consistent_run_passes(self):
        self.assertEqual(self.problems(), [])

    def test_a_radiator_that_takes_heat_from_the_room_is_reported(self):
        flipped = [700.0 if i < 1000 else 0.0 for i in range(N)]
        self.assertIn('radiator delivers negative', ' '.join(self.problems(**{'rad.Q_flow': flipped})))

    def test_zone_temperature_out_of_range_is_reported(self):
        hot = [300.0] * N
        messages = ' '.join(self.problems(**{'senTemZonAir.T': hot, 'zon.T': hot}))
        self.assertIn('outside 15-25 C', messages)

    def test_heater_running_above_the_upper_threshold_is_reported(self):
        hot = [296.0] * N
        self.assertIn('hysteresis', ' '.join(self.problems(**{'senTemZonAir.T': hot, 'zon.T': hot})))

    def test_wall_that_stores_more_than_flowed_in_is_reported(self):
        jump = [293.15 + (2.0 if i == N - 1 else 1.0e-5 * 60 * i) for i in range(N)]
        self.assertIn('wall energy', ' '.join(self.problems(**{'walCap.T': jump})))

    def test_a_failed_check_model_is_reported(self):
        problems, _ = vb.check('Error: something', synthetic())
        self.assertIn('checkModel', ' '.join(problems))


if __name__ == '__main__':
    unittest.main()
