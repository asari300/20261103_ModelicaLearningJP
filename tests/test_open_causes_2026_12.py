"""「原因は切り分けていない」としていた項目を、再計算・omc の実行・ソースの読みで解消した結果 data/open-causes-2026-12/ の性質と、ページの数字の照合（S178）。

標準ライブラリだけ。omc・FMPy・Rumoca・ネットワークは使わない。omc の実行結果は CSV を読むだけ（再実行は src/Modelica/open-causes-2026-12/refresh_open_causes_2026_12.py）。
"""
import csv
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/open-causes-2026-12'
BOOK = ROOT / 'book'
for sub in ('src/Python/optimization', 'src/Python/solvers', 'src/Python/figures'):
    sys.path.insert(0, str(ROOT / sub))
import open_causes_opt as oo  # noqa: E402
import open_causes_solvers as osv  # noqa: E402
import fig_open_causes_2026_12 as fig  # noqa: E402


def table(name):
    with (DATA / name).open(newline='') as f:
        return list(csv.DictReader(f))


def page(rel):
    return (BOOK / 'deep-dive' / rel).read_text(encoding='utf-8')


class EulerStepStatistics(unittest.TestCase):
    """L3-1: omc 1.27.2 の euler の歩数 99212 は、イベントごとに累積の歩数を足し直した統計の重複で、実際の歩数は 757。"""

    def test_reported_steps_follow_the_formula_in_all_six_runs(self):
        rows = table('euler_steps.csv')
        self.assertEqual(len(rows), 6)
        for r in rows:
            self.assertEqual(int(r['reported_steps']), int(r['predicted_steps']), msg=(r['method'], r['intervals']))
            self.assertEqual(int(r['predicted_steps']), int(r['sum_of_calls_at_events']) + int(r['main_loop_calls']))

    def test_the_page_numbers_are_in_the_table(self):
        e = {(r['method'], r['intervals']): r for r in table('euler_steps.csv')}
        self.assertEqual((e['euler', '500']['main_loop_calls'], e['euler', '500']['reported_steps']), ('757', '99212'))
        self.assertEqual((e['rungekutta', '500']['main_loop_calls'], e['rungekutta', '500']['reported_steps']), ('755', '98237'))
        for rel in ('solvers/l3-1-openmodelica-solvers.md',):
            text = page(rel)
            for s in ('757', '99212', '755', '98237'):
                self.assertIn(s, text)

    def test_the_euler_row_is_not_a_step_count(self):
        # 実際の歩数 757 に対し、報告の歩数は 131 倍。イベントが無ければ報告と実際は一致するはずの量
        e = {(r['method'], r['intervals']): r for r in table('euler_steps.csv')}
        self.assertGreater(int(e['euler', '500']['reported_steps']), 100 * int(e['euler', '500']['main_loop_calls']))

    def test_provenance_names_the_version_and_the_date(self):
        p = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertIn('1.27.2', json.dumps(p))
        self.assertIn('2026-12-23', json.dumps(p))


class HorizonPastMidnight(unittest.TestCase):
    """L1-9: N = 16 で逸脱が戻るのは、1 日の終わりを越えて予報を繰り返す先読みのため。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = {(r['horizon_end'], int(r['n'])): r for r in table('horizon_cut.csv')}

    def test_cut_horizon_does_not_come_back(self):
        d = [float(self.rows['cut', n]['deviation_kh']) for n in (8, 16, 24)]
        self.assertLess(max(d) - min(d), 1e-3)
        self.assertAlmostEqual(d[0], 12.69, places=2)

    def test_repeated_forecast_comes_back(self):
        d = {n: float(self.rows['repeat', n]['deviation_kh']) for n in (4, 8, 16, 24)}
        self.assertLess(d[8], d[4])
        self.assertGreater(d[16], d[8])
        self.assertGreater(d[24], d[16])

    def test_first_72_steps_do_not_depend_on_n_from_4(self):
        j = [float(self.rows['repeat', n]['j_first_72']) for n in (4, 8, 16, 24)]
        self.assertLess(max(j) - min(j), 1e-3)
        self.assertGreater(float(self.rows['repeat', 24]['j_last_24']), float(self.rows['repeat', 4]['j_last_24']))

    def test_tolerance_is_not_the_cause(self):
        t = {r['tol']: float(r['deviation_kh']) for r in table('horizon_tolerance.csv')}
        self.assertLess(abs(t['1e-05'] - t['1e-09']), 1e-3)

    def test_recomputation_matches_the_csv(self):
        r = oo.run_truncated(16, 3.0)
        self.assertAlmostEqual(r['dev'], float(self.rows['cut', 16]['deviation_kh']), places=3)


class BfgsStall(unittest.TestCase):
    """L1-12: s = 10000 の BFGS が止まらないのは、目的関数の丸めで直線探索が x を動かさないため。"""

    @classmethod
    def setUpClass(cls):
        cls.st = oo.stall_study()

    def test_the_stall_point_is_the_minimum(self):
        self.assertTrue(self.st['same_as_reference'])
        self.assertLess(self.st['raw_gradient'], 1e-8)

    def test_the_rounding_of_f_hides_the_decrease(self):
        self.assertGreater(abs(self.st['f_change_float']), 1e5 * self.st['f_change_predicted'])
        self.assertGreater(abs(self.st['f_change_float']), self.st['ulp_f'])
        self.assertTrue(self.st['armijo_x_unchanged'])

    def test_the_absolute_tolerance_is_reachable_only_for_small_scales(self):
        self.assertAlmostEqual(self.st['cutoff_scale'], 118, delta=1)
        by = {r['scale']: r for r in self.st['runs']}
        self.assertEqual(by[100.0]['stopped'], 'converged')
        self.assertEqual(by[10000.0]['iterations'], 1000)

    def test_csv_agrees(self):
        rows = {r['item']: r for r in table('stall_study.csv')}
        self.assertEqual(rows['scale 10000']['iterations'], '1000')
        self.assertAlmostEqual(float(rows['scale above which 1e-6 cannot be reached']['value']), 117.9, places=1)


class NelderMeadClip(unittest.TestCase):
    """L2-6: Nelder-Mead の 2 回の失敗は、単体の最初の辺が立方体の外へ出て、外の点が縁へ寄せられるため。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = {(int(r['seed']), r['edge']): r for r in table('nm_clip.csv')}

    def test_the_two_stuck_runs_are_the_two_of_the_page(self):
        stuck = sorted(s for (s, e), r in self.rows.items() if e == 'out' and float(r['best_minus_floor']) > 100)
        self.assertEqual(stuck, [143, 150])
        self.assertAlmostEqual(float(self.rows[150, 'out']['best_minus_floor']), 2117.5, places=1)

    def test_they_evaluate_outside_and_repeat_points(self):
        for seed, repeats in ((143, 16), (150, 29)):
            r = self.rows[seed, 'out']
            self.assertEqual((int(r['outside']), int(r['repeats']), int(r['evaluations'])), (35 if seed in (143, 150) else 0, repeats, 36))

    def test_an_inward_first_edge_removes_the_failure(self):
        self.assertLess(float(self.rows[143, 'in']['best_minus_floor']), 0.05)
        self.assertLess(float(self.rows[150, 'in']['best_minus_floor']), 0.8)

    def test_recomputation_matches(self):
        fresh = {(r['seed'], r['edge']): r for r in oo.nm_clip_rows(reps=10)}
        self.assertAlmostEqual(fresh[143, 'out']['best_minus_floor'], float(self.rows[143, 'out']['best_minus_floor']), places=2)


class PulsePhases(unittest.TestCase):
    """L2-10: 5・6 時間で悪くなるのは G の情報が減るからではなく、G と C の相関が強まるから。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = {int(r['hours']): r for r in table('phase_info.csv')}

    def test_the_information_of_g_keeps_growing(self):
        f = [float(self.rows[h]['f_gg']) for h in range(1, 7)]
        self.assertEqual(f, sorted(f))

    def test_the_correlation_grows_and_sd_g_turns_up_after_4_hours(self):
        c = [abs(float(self.rows[h]['corr'])) for h in range(1, 7)]
        self.assertEqual(c, sorted(c))
        sd = {h: float(self.rows[h]['sd_g_percent']) for h in range(1, 7)}
        self.assertEqual(min(sd, key=sd.get), 4)
        self.assertLess(sd[3], sd[2])

    def test_phase_shares_of_the_3_hour_pulse(self):
        r = self.rows[3]
        self.assertAlmostEqual(float(r['cool_share_gg']), 0.84, delta=0.005)
        self.assertAlmostEqual(1 - float(r['cool_share_cc']), 0.83, delta=0.005)

    def test_recomputation_matches(self):
        fresh = {r['hours']: r for r in oo.phase_rows(hours=(3, 5))}
        self.assertAlmostEqual(fresh[5]['sd_g_percent'], float(self.rows[5]['sd_g_percent']), places=3)


class VelimplicitFixedStep(unittest.TestCase):
    """L3-4: velimplicit の --dt 0.001 だけ 0.1323 になるのは、固定の内部刻み 1 ms の初期の過渡が出力に入るため。"""

    def test_recomputation_reproduces_the_recorded_errors(self):
        recorded = {}
        with (ROOT / 'data/solver-rumoca/dt.csv').open(newline='') as f:
            for r in csv.DictReader(f):
                if r['solver'] == 'velimplicit' and r['model'] == 'Stiff2' and r['dt'] != '(none)':
                    recorded[float(r['dt'])] = r
        self.assertEqual(sorted(recorded), [0.001, 0.01, 0.1])
        for row in osv.velimplicit_dt_rows():
            self.assertAlmostEqual(row['max_error'], float(recorded[row['dt']]['max_error']), delta=1e-3 * row['max_error'])

    def test_t_equal_1_does_not_depend_on_dt(self):
        states = osv.backward_euler_states()
        self.assertAlmostEqual(states[1000][0], (1 / 1.001) ** 1000, places=12)
        self.assertAlmostEqual(states[1000][0], 0.36806330428877765, places=12)

    def test_the_largest_error_of_dt_0_001_is_at_the_first_output(self):
        rows = {r['dt']: r for r in osv.velimplicit_dt_rows()}
        self.assertAlmostEqual(rows[0.001]['time_of_max_error'], 0.001, places=9)
        self.assertAlmostEqual(rows[0.001]['max_error'], 0.1323, places=4)


class PagesAndLedger(unittest.TestCase):
    def test_each_claim_is_in_a_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            values = fig.build(Path(tmp))
        texts = ''.join((ROOT / c).read_text(encoding='utf-8') for c in fig.CHAPTERS)
        for c in fig.CLAIMS(values):
            self.assertIn(c, texts, msg=c)

    def test_the_old_open_sentences_are_gone(self):
        gone = {'optimization/l1-9-multistep-mpc.md': '16 刻みで戻る原因は切り分けていません', 'optimization/l1-12-stop-scale-start.md': '勾配の丸め誤差が、スケールした 1e-6 より大きくなったためと考えられます',
                'optimization/l2-6-gp-bo.md': '出発点が `J` の平らな領域に入ったためと考えられます', 'optimization/l2-10-experiment-design.md': '（切り分けていません）',
                'solvers/l3-1-openmodelica-solvers.md': 'euler の歩数が多い（99212）理由は未確認です', 'solvers/l3-4-rumoca-solvers.md': '（原因は調べていません）'}
        for rel, s in gone.items():
            self.assertNotIn(s, page(rel), msg=rel)

    def test_new_references_stay_in_the_assigned_range(self):
        refs = (BOOK / 'references.md').read_text(encoding='utf-8')
        for n in (932, 933, 934, 935, 936):
            self.assertRegex(refs, rf'(?m)^\[{n}\] ')
        for rel in ('solvers/l3-1-openmodelica-solvers.md', 'solvers/l3-3-libraries.md', 'solvers/l3-4-rumoca-solvers.md'):
            nums = {int(n) for n in re.findall(r'(?m)^- \[(\d+)\]', page(rel))}
            self.assertTrue({n for n in nums if n >= 932} <= set(range(932, 950)), msg=rel)

    def test_cdaskr_is_stated_as_a_variant_and_the_version_link_stays_open(self):
        text = page('solvers/l3-3-libraries.md')
        self.assertIn('DDASKR', text)
        self.assertIn('【未確認】', text)

    def test_the_ledger_has_a_result_for_the_settled_rows(self):
        ledger = (ROOT / 'doc/audit/2026-12-23-s172-unknowns-ledger.md').read_text(encoding='utf-8')
        self.assertIn('S178', ledger)


if __name__ == '__main__':
    unittest.main()
