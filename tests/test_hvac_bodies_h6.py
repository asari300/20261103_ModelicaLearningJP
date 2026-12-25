"""hvac 掘り下げ資料の第 6 バッチ 4 ページ（蓄熱槽 L2-11・L3-5、公称値 L2-6、ゼロ流量 L2-7）と確かめる問い 12 問の本文の独立の監査（S236、記号 h6）。

標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。
監査で再現した誤りを再計算で固定し、直したページの文が再計算の値と合うことを見る。
足した記録は data/hvac-bodies-audit-2026-12-h6/（手元の omc 1.28.0-dev.beta.2 で作った CSV・txt と、記録を作る build_h6_records.py・run_h6_omc.py。この試験は読むだけ）。
環境変数 H6_BEFORE_DIR に「<ファイル名>.before」を置いたフォルダを渡すと、直す前の本文で試験を回せる（直す前に落ちることの確認用。通常は未設定）。
"""
import csv
import json
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'data/hvac-bodies-audit-2026-12-h6'))
import nominal as N             # noqa: E402
import storage as S             # noqa: E402
import build_h6_records as B    # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
REC = ROOT / 'data/hvac-bodies-audit-2026-12-h6'
BEFORE = os.environ.get('H6_BEFORE_DIR')

L211, L35, L26, L27 = ('l2-11-stratified-storage.md', 'l3-5-storage-components.md', 'l2-6-nominal-values.md', 'l2-7-flow-regularization.md')
PAGES = (L211, L35, L26, L27)


def read(path):
    path = Path(path)
    if BEFORE and (Path(BEFORE) / (path.name + '.before')).is_file():
        return (Path(BEFORE) / (path.name + '.before')).read_text(encoding='utf-8')
    return path.read_text(encoding='utf-8')


def page(name):
    return read(DEEP / name)


def exercise(name):
    return read(DEEP / 'exercises' / name)


def prose_chars(text):
    body = text.split('\n## 出典')[0]
    body = re.sub(r'^```.*?^```\n?', '', body, flags=re.M | re.S)
    lines = [ln for ln in body.splitlines() if ln.strip() and not ln.startswith(('#', '|'))]
    return sum(len(re.sub(r'\s', '', ln)) for ln in lines)


def sentence(text, key):
    """The first sentence (up to 。) of the prose that contains key."""
    for line in text.split('\n## 出典')[0].splitlines():
        if line.startswith(('#', '|')):
            continue
        for s in line.split('。'):
            if key in s:
                return s
    raise AssertionError(f'no sentence with {key!r}')


def csv_rows(name):
    with (REC / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


class Records(unittest.TestCase):
    def test_the_records_are_git_trackable_names_and_hold_no_machine_name(self):
        for p in (q for q in REC.iterdir() if q.is_file()):
            self.assertNotEqual(p.suffix, '.log', p.name)
            text = p.read_text(encoding='utf-8')
            for bad in ('/home/', '/tmp/', 'Users/'):
                self.assertNotIn(bad, text, p.name)

    def test_the_records_equal_a_recomputation(self):
        # build_h6_records.py is deterministic: the CSV files are what its functions return now
        def round_rows(rows):
            return [{k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()} for r in rows]
        for name, func in (('storage_ablation.csv', B.ablation_rows), ('storage_inversion.csv', B.inversion_rows), ('newton_starts.csv', B.newton_start_rows),
                           ('dp_form_excess.csv', B.excess_rows)):
            got = [{k: ('' if v is None else str(v)) for k, v in r.items()} for r in round_rows(func())]
            self.assertEqual(got, csv_rows(name), name)


class StorageModelsLoadMsl410(unittest.TestCase):
    def test_omc_loads_modelica_4_1_0_even_when_4_0_0_is_asked_first(self):
        lines = (REC / 'omc_libs.txt').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertIn('getVersion(Modelica) = 4.1.0', line)
            self.assertIn('Modelica [Modelica 4.1.0+maint.om]', line)
            self.assertNotIn('4.0.0+', line)

    def test_the_storage_records_and_the_refresh_script_say_4_1_0(self):
        prov = json.loads((ROOT / 'data/hvac-storage-omc/provenance.json').read_text(encoding='utf-8'))
        self.assertTrue(prov['modelica'].startswith('4.1.0'), prov['modelica'])
        self.assertNotIn('is not loaded', prov['modelica'])
        script = (ROOT / 'src/Modelica/hvac-experiments/storage/refresh_hvac_storage.py').read_text(encoding='utf-8')
        self.assertIn('loadModel(Modelica, {"4.1.0"})', script)
        self.assertNotIn('"4.0.0"', script)

    def test_l35_states_modelica_4_1_0(self):
        text = page(L35)
        self.assertNotIn('Modelica 4.0.0', text)
        self.assertIn('Modelica は 4.1.0', text)
        self.assertIn('getVersion(Modelica)', text)


class TestL211(unittest.TestCase):
    def test_aixlib_adds_the_water_conductivity_to_lambda_eff(self):
        # HeatTransferLambdaEff.mo line 33: k = (lambda_eff if dT > 0 else 0 + lambdaWater 0.64) A/h; storage.py and the exercise L3-5-1 add 0.64
        self.assertEqual(S.LAM_AIXLIB, 0.64)
        s = sentence(page(L211), 'HeatTransferLambdaEff')
        self.assertIn('0.64', s)
        self.assertIn('足した', s)
        self.assertNotIn('置き換え', s)

    def test_more_layers_is_not_wrong_because_of_the_numerical_diffusion(self):
        # numerical diffusion falls as 1/N (196.8, 49.2, 19.7, 2.0 times the water's diffusivity; it does not stop there), so it cannot be the reason against more layers
        ratios = [S.numerical_diffusivity(0.25, n) / S.ALPHA_W for n in (10, 40, 100, 1000)]
        self.assertEqual([round(r, 1) for r in ratios], [196.8, 49.2, 19.7, 2.0])
        self.assertEqual(ratios, sorted(ratios, reverse=True))
        bullet = next(ln for ln in page(L211).splitlines() if ln.startswith('- 「層を増やすほど正しい」'))
        self.assertAlmostEqual(ratios[0] / ratios[3], 100.0, places=9)
        self.assertIn('反比例', bullet)
        self.assertNotIn('近づき', bullet)
        self.assertIn('実機の混合は N を増やしても再現されません', bullet)
        self.assertNotIn('代用', bullet)

    def test_the_courant_number_is_not_called_c_like_the_heat_capacity(self):
        text = page(L211)
        self.assertIn('`Co = ṁ Δt N/(ρV)`', text)
        self.assertNotIn('`C = ṁ', text)
        self.assertNotIn('`1 − C`', text)
        self.assertNotIn('`C > 1`', text)
        self.assertIn('`Co`', exercise('storage.md'))
        self.assertNotIn('`C` = 1.5', exercise('storage.md'))

    def test_the_stability_exercise_blames_the_decision_not_the_eigenvalue(self):
        # for a fixed N the eigenvalue 1 - C = -0.5 has modulus below 1, yet the transient leaves [20, 60] degC by 1e5 K
        lo, hi = S.euler_overshoot(10, 0.25, 1.5)
        self.assertGreater(abs(lo), 1e5)
        self.assertGreater(abs(hi), 1e5)
        ex = exercise('storage.md')
        self.assertNotIn('誤りは「`C < 2` なら安定」の部分', ex)
        self.assertNotIn('誤りは「`Co < 2` なら安定」の部分', ex)
        self.assertIn('安定だから', ex.split('### 答 L2-11-3')[1].split('###')[0])
        self.assertIn('途中', ex.split('### 答 L2-11-3')[1].split('###')[0])


class TestL35(unittest.TestCase):
    def test_the_9_3e_minus_6_is_the_omc_tolerance(self):
        rows = {(r['solver'], r['tolerance']): float(r['max_diff_to_python_K']) for r in csv_rows('storage_tolerance.csv')}
        self.assertGreater(rows[('cvode', '1e-8')], 5e-6)
        self.assertLess(rows[('cvode', '1e-11')], 2e-8)
        self.assertLess(rows[('dassl', '1e-11')], 1e-8)
        text = page(L35)
        s = sentence(text, '残った最大')
        self.assertIn('20 層', s)
        self.assertIn('許容誤差', s)
        self.assertNotIn('分けていません', text)
        self.assertIn('1.3e-8', text)
        self.assertIn('8.3e-9', text)

    def test_the_ablation_is_cumulative_and_the_leave_one_out_numbers_are_given(self):
        rows = {r['python_model']: float(r['largest_difference_K']) for r in csv_rows('storage_ablation.csv')}
        self.assertEqual([round(rows[k], 4) for k in ('advection only', '+ conduction', 'without loss')], [0.0773, 0.0526, 0.0526])
        self.assertAlmostEqual(rows['without buoyancy'], 0.0026, places=4)
        self.assertAlmostEqual(rows['without conduction'], 0.0275, places=4)
        self.assertLess(rows['full (conduction, loss, buoyancy tau 1 s)'], 5e-6)
        # the removal of one element from the full model: loss > conduction > buoyancy, the same order as the cumulative steps
        self.assertGreater(rows['without loss'], rows['without conduction'])
        self.assertGreater(rows['without conduction'], rows['without buoyancy'])
        text = page(L35)
        self.assertNotIn('Python から要素を外すと', text)
        self.assertIn('足していくと', text)
        for number in ('0.0026 K', '0.0275 K', '0.0526 K'):
            self.assertIn(number, text)

    def test_the_chain_column_is_the_chain_without_the_other_elements(self):
        text = page(L35)
        self.assertIn('式の鎖は伝導・損失・浮力を切った値', text)
        for number in ('0.7710', '0.8875'):
            self.assertIn(number, text)
        times, rr = S.simulate(10, [S.c2k(60.0)] * 10, -0.25, S.c2k(20.0), 1.3 * S.RHO * S.VOL / 0.25, out_dt=10.0, tau=1.0)
        vol, _ = S.usable_from_run(times, [r[0] for r in rr], -0.25, S.c2k(50.0))
        self.assertEqual(f'{vol:.4f}', '0.7710')

    def test_the_inversion_during_discharge_is_caused_by_the_lid_loss(self):
        rows = {r['python_model']: float(r['largest_inversion_K']) for r in csv_rows('storage_inversion.csv')}
        self.assertAlmostEqual(rows['no buoyancy, loss as in the model'], 0.0071, places=4)
        self.assertAlmostEqual(rows['buoyancy tau 1 s'], 0.0033, places=4)
        self.assertEqual(rows['no buoyancy, no top and bottom loss'], 0.0)
        text = page(L35)
        for number in ('0.0071 K', '0.0033 K'):
            self.assertIn(number, text)
        self.assertIn('蓋の損失', text)


class TestL26(unittest.TestCase):
    def test_the_5_37_percent_has_its_base_m_flow_nominal(self):
        gap, at = N.reg_gap_max(0.3)
        self.assertEqual((round(gap * 100, 2), round(at * 100, 2)), (5.37, 1.19))
        # against k sqrt(dp) at 100 Pa the flow is 53 % low, so the base must be named
        self.assertAlmostEqual(N.flow_at(100.0, 1.0, 1e4) / N.sqrt_law(100.0, 1.0, 1e4), 0.466, places=3)
        self.assertIn('m_flow_nominal', sentence(page(L26), '5.37'))

    def test_the_scaling_sentence_does_not_mix_5000_and_100_pa(self):
        flows = [N.flow_at(5000.0, m, 1e4) for m in (0.1, 1.0, 10.0)]
        self.assertEqual([f'{f:.3g}' for f in flows], ['0.0707', '0.707', '7.07'])
        ratios = [N.flow_at(100.0, m, 1e4) / N.sqrt_law(100.0, m, 1e4) for m in (0.1, 1.0, 10.0)]
        for r in ratios:
            self.assertAlmostEqual(r, 0.466, places=3)
        s = sentence(page(L26), '0.0707')
        self.assertIn('比例して変わり', s)

    def test_the_dtmax_check_does_not_involve_the_nominal_values_only_above_the_floor(self):
        rows = {r['setting']: r['value'] for r in csv_rows('omc_controls.csv') if r['control'] == 'far_from_nominal'}
        for m_nom in ('0.01', '1', '100'):
            self.assertIn('rc=255; stopped at 239.006 K', rows[f'm_flow_nominal={m_nom}, m_flow=0.001'])
        self.assertIn('rc=0; T_out=21.20 C', rows['m_flow_nominal=100000, m_flow=0.001'])
        # 1e-4 m_flow_nominal / 1e3 = 1e-7 m_flow_nominal: 1e5 gives 0.01 kg/s, above the actual 0.001 kg/s
        self.assertAlmostEqual(N.M_SMALL_FRACTION * 1e5 / 1e3, 0.01)
        self.assertAlmostEqual(20.0 + 1000.0 / (0.001 * 4184.0), 259.0, delta=0.5)
        text = page(L26)
        s = sentence(text, '`max(m_flow_small/1e3')
        self.assertIn('下限', s)
        self.assertIn('1e-7', s)
        self.assertIn('1e5', text)
        self.assertIn('21.2', text)

    def test_the_alias_warning_comes_with_the_buildings_volume_models_only(self):
        rows = {r['setting']: r['value'] for r in csv_rows('omc_controls.csv') if r['control'] == 'alias_warning'}
        self.assertEqual(rows, {'ZeroFlowBld': '1', 'FarFromNominal': '1', 'BldSweep': '0', 'BareBld': '0', 'NominalAttribute1': '0', 'MixingNearZero': '0', 'ZeroFlowMsl': '0'})

    def test_the_tolerance_exercise_does_not_say_the_target_exceeds_the_flow(self):
        # tolerance * nominal = 1e-3 is 50 % of the final flow 2e-3, not more than it; the recorded error 1.8e-3 is 89 %
        self.assertAlmostEqual(1e-6 * 1e3 / 2e-3, 0.5)
        ex = exercise('nominal.md')
        self.assertNotIn('目安が流量の大きさを超え', ex)
        answer = ex.split('### 答 L2-6-3')[1].split('###')[0]
        self.assertIn('50 %', answer)
        self.assertIn('89 %', answer)
        self.assertIn('目安（流量の 50 %）を上回る誤差', answer)


class TestL27(unittest.TestCase):
    def test_flow_to_pressure_is_given_for_both_forms(self):
        rows = {float(r['flow_over_m_nominal']): r for r in csv_rows('dp_form_excess.csv')}
        self.assertEqual([f"{float(rows[x]['m_flow_form']):.3g}" for x in (0.01, 0.03, 0.1, 0.2)], ['11.3', '3.82', '1.37', '1.03'])
        self.assertEqual([f"{float(rows[x]['dp_form']):.3g}" for x in (0.01, 0.03, 0.1, 0.2)], ['21.3', '7.13', '2.18', '1.19'])
        text = page(L27)
        self.assertIn('11.3・3.82・1.37・1.03 倍', text)
        self.assertIn('21.3・7.13・2.18・1.19 倍', text)
        self.assertIn('`basicFlowFunction_m_flow`', sentence(text, '11.3'))

    def test_the_inverse_annotation_is_used_by_omc(self):
        rows = {r['setting']: float(r['value']) for r in csv_rows('omc_controls.csv') if r['control'] == 'inverse_annotation'}
        self.assertAlmostEqual(rows['InvTest'], 5.0 / 3.0, places=6)
        self.assertAlmostEqual(rows['NoInvTest'], 2.5, places=6)
        text = page(L27)
        self.assertNotIn('確かめていません【未確認】', text)
        self.assertIn('1.667', text)
        self.assertIn('偽の逆関数', text)

    def test_the_300_pa_example_uses_the_exact_flow(self):
        m = N.flow_at(300.0, 1.0, 1e4)
        self.assertAlmostEqual(m, 0.13457, places=5)
        self.assertEqual(f'{N.bld_dp_flow(0.1346, N.bld_k(1.0, 1e4), N.bld_m_turbulent(1.0)):.0f}', '210')
        self.assertEqual(f'{N.bld_dp_flow(0.135, N.bld_k(1.0, 1e4), N.bld_m_turbulent(1.0)):.0f}', '211')
        text = page(L27)
        self.assertIn('0.1346 kg/s', text)
        self.assertNotIn('0.135 kg/s', text)
        self.assertEqual(f"{N.flow_from_m_form(100.0, 1.0, 1e4):.4f}", '0.0783')

    def test_narrow_width_fails_only_from_outside_the_width(self):
        rows = [r for r in csv_rows('newton_starts.csv') if r['deltaM'] == '0.01']
        got = {float(r['start_over_dp_t']): r['iterations'] for r in rows}
        self.assertEqual((got[0.1], got[0.5], got[0.9]), ('3', '5', '7'))
        for frac in (1.0, 1.1, 5.0):
            self.assertEqual(got[frac], '')
        # every deltaM: starts outside the width fail, starts inside converge (undamped Newton, one node between two equal resistances)
        for r in csv_rows('newton_starts.csv'):
            outside = float(r['start_over_dp_t']) >= 1.0
            self.assertEqual(r['iterations'] == '', outside, r)
        s = sentence(page(L27), '0.1・0.5・0.9 Pa')
        self.assertIn('3・5・7 回', s)
        # the tabled initial values (5-1000 Pa) are all outside the 1 Pa width
        self.assertTrue(all(p >= 1.0 for p in (5.0, 50.0, 500.0, 1000.0)))

    def test_the_mixing_floor_is_the_mean_of_the_junction_and_the_sink(self):
        rows = {r['setting']: r['value'] for r in csv_rows('omc_controls.csv') if r['control'] == 'mixing_floor_sink60'}
        self.assertEqual(rows, {'--flowThreshold default': '55.00', '--flowThreshold 1e-3': '55.00'})
        self.assertAlmostEqual((50.0 + 60.0) / 2, 55.0)
        self.assertAlmostEqual((50.0 + 20.0) / 2, 35.0)
        text = page(L27)
        self.assertNotIn('35 °C の内訳', text)
        s = sentence(text, 'シンクの 20 °C')
        self.assertIn('平均', s)
        self.assertIn('55 °C', text)

    def test_the_msl_stop_is_the_orifice_not_the_volume(self):
        # Interfaces.mo line 344: the assert 'Reversing flow occurs even though allowFlowReversal is false' is in PartialTwoPortTransport (the orifice)
        text = page(L27)
        self.assertNotIn('MSL の絞りと体積も', text)
        s = sentence(text, 'Reversing flow')
        self.assertIn('SimpleGenericOrifice', s)


class Shape(unittest.TestCase):
    def test_the_pages_keep_the_length_limits(self):
        for name in PAGES:
            n = prose_chars(page(name))
            self.assertGreaterEqual(n, 2500, name)
            self.assertLessEqual(n, 4000, name)

    def test_the_glossary_entry_for_the_courant_number_has_no_c(self):
        text = (ROOT / 'book/glossary.md').read_text(encoding='utf-8')
        line = next(ln for ln in text.splitlines() if ln.startswith('- **Courant 数**'))
        self.assertIn('`Co = ṁ Δt N/(ρV)`', line)


if __name__ == '__main__':
    unittest.main()
