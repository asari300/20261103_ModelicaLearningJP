"""hvac 掘り下げ資料の第 4 バッチ 5 ページ（ヒートポンプ 2、配管網 3）と確かめる問い 15 問の本文の独立の監査（S229、記号 h4）。

標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。
監査で再現した誤りを再計算で固定し、直したページの文が再計算の値と合うことを見る。
足した記録は data/hvac-bodies-audit-2026-12-h4/（手元の omc 1.28.0-dev.beta.2 で作った CSV と、記録を作る build_h4_records.py。この試験は読むだけ）。
環境変数 H4_BEFORE_DIR に「<ファイル名>.before」を置いたフォルダを渡すと、直す前の本文で試験を回せる（直す前に落ちることの確認用。通常は未設定）。
"""
import csv
import math
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'data/hvac-bodies-audit-2026-12-h4'))
import heatpump as H            # noqa: E402
import network as N             # noqa: E402
import build_h4_records as B    # noqa: E402
import refcycle as RC           # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
REC = ROOT / 'data/hvac-bodies-audit-2026-12-h4'
BEFORE = os.environ.get('H4_BEFORE_DIR')


def read(path):
    path = Path(path)
    if BEFORE and (Path(BEFORE) / (path.name + '.before')).is_file():
        return (Path(BEFORE) / (path.name + '.before')).read_text(encoding='utf-8')
    return path.read_text(encoding='utf-8')


def page(name):
    return read(DEEP / name)


def prose_chars(text):
    body = text.split('\n## 出典')[0]
    body = re.sub(r'^```.*?^```\n?', '', body, flags=re.M | re.S)
    lines = [ln for ln in body.splitlines() if ln.strip() and not ln.startswith(('#', '|'))]
    return sum(len(re.sub(r'\s', '', ln)) for ln in lines)


def csv_rows(name):
    with (REC / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def csv_net(name):
    with (ROOT / 'data/hvac-network-omc' / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


PAGES = ('l2-9-heat-pump-part-load.md', 'l2-10-seasonal-performance.md', 'l2-4-pipe-network.md', 'l2-5-control-valve.md', 'l3-3-network-pressure.md')


class HeatPumpPartLoad(unittest.TestCase):
    def test_break_even_aux_is_against_a_full_load_that_also_carries_the_aux(self):
        # 15 / 9.3 / 3.3 % は全負荷にも同じ補機を足した COP との比較。補機なしの 5.12 との比較は 6.6 / 6.1 / 2.9 %
        rows = B.aux_breakeven_rows()
        same = [r['aux_same_at_full'] * 100 for r in rows]
        free = [r['aux_vs_full_without_aux'] * 100 for r in rows]
        self.assertEqual([round(x, 1) for x in same], [14.7, 9.3, 3.3])
        self.assertEqual([round(x, 1) for x in free], [6.6, 6.1, 2.9])
        self.assertAlmostEqual(rows[0]['cop_full_without_aux'], 5.117, places=3)
        text = page('l2-9-heat-pump-part-load.md')
        self.assertIn('全負荷にも同じ補機を足した COP', text)
        self.assertIn('6.6・6.1・2.9 %', text)
        self.assertIn('補機なしの全負荷の 5.12', text)

    def test_the_best_point_is_not_a_grid_artefact(self):
        # 表の格子（負荷率 0.45）の最大 5.31 は格子の最大で、最大は 0.43 付近（5.3116）
        best = B.best_aux5()
        self.assertAlmostEqual(best['cop'], 5.3116, places=3)
        self.assertAlmostEqual(best['plr'], 0.43, delta=0.01)
        text = page('l2-9-heat-pump-part-load.md')
        self.assertIn('負荷率 0.43 付近の 5.31', text)
        self.assertNotIn('負荷率 0.45 の 5.31', text)

    def test_conditions_are_stated(self):
        text = page('l2-9-heat-pump-part-load.md')
        self.assertIn('損失の熱は全部冷媒に入ります', text)          # 暖房 COP = 冷房 COP + 1 の前提
        self.assertIn('蒸発・凝縮の温度の間', text)                  # Carnot COP の温度
        self.assertIn('暖房運転では外気が上がると COP が上がり、冷房運転では下がります', text)
        self.assertIn('isentropicEnthalpy', text)
        self.assertIn('8.7 %', text)

    def test_msl_isentropic_enthalpy_misses_the_work_by_up_to_8_7_percent_on_the_grid(self):
        # 本文の等エントロピー仕事の格子（5 x 5、η = 1、過熱・過冷却 0）で、MSL の isentropicEnthalpy による仕事の相対ずれの最大
        worst = max(abs(r['h2s_msl'] - r['h2s']) / (r['h2s'] - r['h1']) for r in RC.cases() if r['g'] == 4 and r['eta'] == 1.0 and r['dTsh'] == 0.0 and r['dTsc'] == 0.0)
        self.assertEqual(round(worst * 100, 1), 8.7)

    def test_cooling_cop_also_rises_with_outdoor_air_in_the_first_table(self):
        # 旧い文「暖房の COP は上がるが冷房の COP は下がる」は外気で並べた最初の表の冷房 COP 列と食い違う
        cop = [H.heating_point(H.c2k(t), B._tw(H.c2k(t)))['cop_c'] for t in (-15.0, -10.0, -5.0, 0.0, 5.0, 7.0, 10.0)]
        self.assertTrue(all(b > a for a, b in zip(cop, cop[1:])), cop)
        self.assertNotIn('暖房の COP は上がりますが、冷房の COP は下がります', page('l2-9-heat-pump-part-load.md'))


class SeasonalPerformance(unittest.TestCase):
    def test_sixteen_percent(self):
        self.assertEqual(round((3.88 / 3.34 - 1) * 100), 16)
        text = page('l2-10-seasonal-performance.md')
        self.assertIn('3.88 と 3.34 で、16 % 違いました', text)
        self.assertNotIn('26 % 違いました', text)

    def test_convexity_does_not_order_season_cop_and_cop_at_mean_temperature(self):
        rows = {(r['climate'], r['weights']): r for r in B.ordering_rows()}
        cd = lambda w: rows[('cold-dry', w)]  # noqa: E731
        # 凸性だけなら「平均外気温の COP ≦ COP の平均」。季節の COP との大小は重みで決まる
        self.assertLess(cd('uniform')['cop_at_mean_temperature'], cd('uniform')['mean_cop'])
        self.assertLess(cd('load')['season_cop'], cd('load')['cop_at_mean_temperature'])
        self.assertLess(cd('uniform')['season_cop'], cd('uniform')['cop_at_mean_temperature'])
        self.assertGreater(cd('warm')['season_cop'], cd('warm')['cop_at_mean_temperature'])
        self.assertAlmostEqual(cd('uniform')['cop_at_mean_temperature'] - cd('uniform')['season_cop'], 0.0226, delta=0.002)
        text = page('l2-10-seasonal-performance.md')
        self.assertIn('Jensen の不等式', text)
        self.assertIn('3.86', text)
        self.assertIn('4.32', text)
        self.assertIn('平均外気温の COP が季節の COP より大きいことは、凸性からは言えません', text)
        self.assertNotIn('なので、時間平均より小さく、季節の COP より大きくなりました', text)

    def test_part_load_factor_divides_the_electric_power(self):
        clim = H.climate('mild-humid')
        plain = H.season(clim)
        with_cd = H.season(clim, cd=0.25)
        self.assertLess(with_cd['scop'], plain['scop'])      # 電力が増える向き = 割る
        text = page('l2-10-seasonal-performance.md')
        self.assertIn('電力を `1 − Cd(1 − 負荷率)`、`Cd = 0.25` で割ります', text)
        self.assertIn('電力を部分負荷係数で割って足し', text)
        self.assertNotIn('部分負荷係数を電力に掛けて', text)
        self.assertNotIn('を電力に掛けます', text)
        self.assertIn('左から順に重ねます', text)

    def test_frost_critical_humidity_directions(self):
        rows = B.frost_rows()
        by = {r['outdoor_degC']: r for r in rows}
        own = [r['critical_rh_own'] for r in rows]
        ep = [r['critical_rh_energyplus'] for r in rows]
        self.assertTrue(all(b > a for a, b in zip(own, own[1:])), '自分の式は外気が低いほど下がる')
        cold = [r['critical_rh_energyplus'] for r in rows if r['outdoor_degC'] <= 0.5]
        self.assertTrue(all(b < a for a, b in zip(cold, cold[1:])), 'EnergyPlus の式は 0.5 ℃以下では外気が低いほど上がる')
        # 0.5 ℃より上は 0.481 でほぼ平ら（0.001 以内）
        self.assertLess(max(r['critical_rh_energyplus'] for r in rows if r['outdoor_degC'] >= 0.5) - min(r['critical_rh_energyplus'] for r in rows if r['outdoor_degC'] >= 0.5), 1e-3)
        self.assertEqual((round(by[4.5]['critical_rh_own'], 2), round(by[-15.0]['critical_rh_own'], 2)), (0.70, 0.62))
        self.assertEqual((round(by[0.5]['critical_rh_energyplus'], 2), round(by[-15.0]['critical_rh_energyplus'], 2)), (0.48, 0.57))
        self.assertTrue(B.rh40_never_frosts())
        text = page('l2-10-seasonal-performance.md')
        self.assertNotIn('外気が低いほど霜がつくわけではありません', text)
        for s in ('0.05 K 刻み', '4.5 ℃で 0.70、-15 ℃で 0.62', '0.5 ℃で 0.48、-15 ℃で 0.57'):
            self.assertIn(s, text)


class PipeNetwork(unittest.TestCase):
    def test_python_against_omc_with_the_textbook_roughness(self):
        # 本文の 0.0066 % は圧力差を保つ源だけ。ポンプ曲線では 0.0038 %
        worst = {'BranchesPressure': 0.0, 'BranchesPump': 0.0}
        for r in csv_net('branches.csv'):
            x = float(r['x'])
            om = [float(r[f'm_flow_{i}']) for i in (1, 2, 3)]
            if r['model'] == 'BranchesPressure':
                f, _ = N.solve_source('pressure', x, dp_set=42400.0, rough_coeff=N.ROUGH_37)
            else:
                f, _ = N.solve_source('pump', x, rough_coeff=N.ROUGH_37)
            worst[r['model']] = max(worst[r['model']], max(abs(f[i] / om[i] - 1) for i in range(3)))
        self.assertEqual(round(worst['BranchesPressure'] * 100, 4), 0.0066)
        self.assertEqual(round(worst['BranchesPump'] * 100, 4), 0.0038)
        text = page('l2-4-pipe-network.md')
        self.assertIn('圧力差を保つ源で 0.0066 %、ポンプ曲線で 0.0038 %', text)
        self.assertIn('実装の照合で、式の独立の検証ではありません', text)

    def test_the_same_increase_for_both_sources_is_a_coincidence(self):
        rows = {(r['source'], r['dp_set_kPa'], r['main_length_m']): r for r in B.main_length_rows()}
        pump = rows[('pump curve', '', '')]
        main = rows[('main pipe', 140.0, 10.0)]
        self.assertAlmostEqual(pump['branch2_pct'], 22.25, delta=0.02)
        self.assertAlmostEqual(main['branch2_pct'], 22.25, delta=0.02)
        self.assertAlmostEqual(rows[('main pipe', 140.0, 5.0)]['branch2_pct'], 17.0, delta=0.05)
        self.assertAlmostEqual(rows[('main pipe', 140.0, 40.0)]['branch2_pct'], 29.3, delta=0.05)
        text = page('l2-4-pipe-network.md')
        self.assertIn('共通の配管を 5 m・40 m にすると枝 2 は +17.0・+29.3 %', text)

    def test_simultaneous_hardy_cross_alternates(self):
        rows = {(r['loops'], r['mode']): r for r in B.hardy_rows()}
        for loops in ('two small loops', 'small loop and outer loop'):
            seq = [float(x) for x in rows[(loops, 'sequential')]['ratios'].split()]
            sim = [float(x) for x in rows[(loops, 'simultaneous')]['ratios'].split()]
            self.assertLess(max(seq) - min(seq), 1e-3, seq)
            self.assertGreater(max(sim) - min(sim), 0.05, sim)                 # 同時は 1 回ごとの比が交互に変わる
            self.assertAlmostEqual(math.sqrt(sim[0] * sim[1]), math.sqrt(float(rows[(loops, 'sequential')]['jacobian_factor'])), delta=2e-3)
        text = page('l2-4-pipe-network.md')
        self.assertIn('Hardy Cross（逐次）は毎回一定の比で縮みます', text)
        self.assertIn('1 回ごとの比が交互に変わり', text)
        self.assertNotIn('Hardy Cross は毎回一定の比で縮みます', text)
        self.assertIn('BE 6.63 L/s です。', text)


class ControlValve(unittest.TestCase):
    def test_largest_difference_from_the_formula_in_the_omc_series(self):
        rc50 = lambda x: N.rc_equal(x, 50.0)  # noqa: E731
        worst = 0.0
        series = csv_series()
        dp_full = {r['len']: float(r['valve_dp']) for r in csv_net('valve_series.csv') if float(r['x']) == 1.0}
        for length, rows in series.items():
            m1 = rows[1.0]
            beta = dp_full[length] / 100000.0                      # omc の全開の弁の圧力差から出す
            for x, m in rows.items():
                worst = max(worst, abs(m / m1 - N.installed_fraction(rc50(x), beta)))
        self.assertGreater(worst, 0.005)                           # 旧い「0.005 以内」は偽
        self.assertEqual(round(worst, 4), 0.0051)
        text = page('l2-5-control-valve.md')
        self.assertIn('式との差は最大 0.0051（40 m の開度 0.7）', text)
        self.assertNotIn('0.005 以内でした', text)

    def test_the_cause_is_the_friction_factor_of_the_pipe(self):
        for r in B.series_rows():
            self.assertGreater(r['max_diff_colebrook_pipe'], 2e-3)
            self.assertLess(r['max_diff_constant_r_pipe'], 1e-14)
        self.assertIn('4e-15 以下', page('l2-5-control-valve.md'))


def csv_series():
    out = {}
    for r in csv_net('valve_series.csv'):
        out.setdefault(r['len'], {})[float(r['x'])] = float(r['m_flow'])
    return out


class NetworkPressure(unittest.TestCase):
    def test_two_references_at_one_bar_the_pipe_does_not_flow(self):
        rec = {(r['case'], r['quantity']): r for r in csv_rows('omc_loops.csv')}
        self.assertLess(abs(float(rec[('two_references_1bar_1bar', 'pipe_m_flow')]['value'])), 1e-12)
        self.assertAlmostEqual(float(rec[('two_references_1bar_1bar', 'pump_V_flow')]['value']), 0.02, places=9)
        self.assertAlmostEqual(abs(float(rec[('two_references_1bar_1bar', 'ref1_m_flow')]['value'])), 19.91172, places=5)
        text = page('l3-3-network-pressure.md')
        self.assertIn('配管の流量は 0 で', text)
        self.assertIn('配管には流れず', text)
        self.assertIn('ポンプの流量が 14.010 から 20 L/s', text)
        self.assertIn('配管には流れない', read(DEEP / 'exercises/network.md'))

    def test_adiabatic_loop_without_the_wall(self):
        rec = {(r['case'], r['quantity']): r for r in csv_rows('omc_loops.csv')}
        self.assertEqual(rec[('adiabatic_default_initial', 'initialization')]['value'], 'finished successfully')
        t0 = float(rec[('adiabatic_default_initial', 'pipe_T_t0')]['value'])
        t1 = float(rec[('adiabatic_default_initial', 'pipe_T_tend')]['value'])
        self.assertAlmostEqual((t1 - t0) / 20.0, 0.0199, delta=0.001)
        self.assertAlmostEqual(float(rec[('adiabatic_steady_initial', 'T_at_initialization')]['value']), 3.81978e6, delta=10.0)
        text = page('l3-3-network-pressure.md')
        self.assertIn('定常の初期状態を求めると初期化が 3.8e6 K に発散し', text)
        self.assertIn('約 0.02 K/s で上がり続けました', text)
        self.assertNotIn('温度が定まらず初期化が 3.8e6 K に発散したためです', text)

    def test_omc_message_is_quoted_not_glossed_wrongly(self):
        messages = (ROOT / 'data/hvac-network-omc/messages.txt').read_text(encoding='utf-8')
        self.assertIn('Found empty set of continuous equations', messages)
        text = page('l3-3-network-pressure.md')
        self.assertIn('Found empty set of continuous equations', text)
        self.assertNotIn('（連続の式の集合が空）', text)
        self.assertIn('圧力が決まらないとは書いていません', text)

    def test_npsh_without_and_with_the_velocity_head(self):
        rows = B.npsh_rows()
        self.assertEqual([round(r['npsha_without_velocity_m'], 1) for r in rows], [5.5, -4.1])
        self.assertEqual([round(r['npsha_with_velocity_m'], 1) for r in rows], [8.1, -1.5])
        self.assertAlmostEqual(rows[0]['velocity_m_s'] ** 2 / 2 / 9.80665, 2.6, delta=0.05)
        text = page('l3-3-network-pressure.md')
        for s in ('速度ヘッドと吸込側の損失を 0 と置いた値', '1 bar・80 ℃は 8.1 m、8.7 kPa は -1.5 m'):
            self.assertIn(s, text)

    def test_natural_circulation_height_and_implementation_check(self):
        text = page('l3-3-network-pressure.md')
        self.assertIn('熱源と放熱器の高さの差 `H`', text)
        self.assertIn('実装の照合です', text)


class StaleLinesAndSources(unittest.TestCase):
    def test_the_two_preparing_lines_are_links(self):
        for name, targets in (('l1-4-pump-fan-curve.md', ('l2-4-pipe-network.md', 'l2-5-control-valve.md')), ('l3-2-fluid-movers.md', ('l2-4-pipe-network.md', 'l3-3-network-pressure.md'))):
            text = page(name)
            self.assertNotRegex(text, r'L2-4[^\n]*準備中')
            self.assertNotRegex(text, r'L3-3[^\n]*準備中')
            for t in targets:
                self.assertIn(f']({t})', text)
                self.assertTrue((DEEP / t).is_file())

    def test_energyplus_source_is_pinned_to_a_tag(self):
        tag = 'https://raw.githubusercontent.com/NREL/EnergyPlus/v26.2.0/doc/engineering-reference/src/simulation-models-encyclopedic-reference-001/coils.tex'
        self.assertIn(f'[1027] {tag}', read(ROOT / 'book/references.md'))
        sources = read(ROOT / 'doc/research/sources-book.json')
        self.assertIn(f'"id": 1027,\n      "title": "EnergyPlus Engineering Reference `coils.tex`（掘り下げ hvac）",\n      "url": "{tag}"', sources)
        for name in ('l2-9-heat-pump-part-load.md', 'l2-10-seasonal-performance.md'):
            text = page(name)
            self.assertIn(f'[1027] [EnergyPlus Engineering Reference（`coils.tex`、タグ v26.2.0）]({tag})', text)
            self.assertNotIn('raw.githubusercontent.com/NREL/EnergyPlus/develop/', text)

    def test_no_hvac_page_cites_the_moving_branch_for_coils_tex(self):
        # [1027] を引く別のページ（L2-17 ほか）も、references.md と同じタグの URL でなければ test_deep_dive_shape が落ちる
        for path in sorted(DEEP.glob('l*.md')):
            self.assertNotIn('NREL/EnergyPlus/develop/doc/engineering-reference/src/simulation-models-encyclopedic-reference-001/coils.tex', read(path), path.name)

    def test_exercise_wording(self):
        text = read(DEEP / 'exercises/heatpump.md')
        self.assertIn('全負荷にも同じ補機を足した COP と同じになる補機', text)
        self.assertIn('同じ補機を足した全負荷と同じになる補機', text)

    def test_page_character_limit(self):
        for name in PAGES:
            self.assertLessEqual(prose_chars(page(name)), 4000, name)


if __name__ == '__main__':
    unittest.main()
