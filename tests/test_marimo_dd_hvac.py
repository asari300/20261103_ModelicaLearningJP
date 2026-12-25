"""空調・熱の掘り下げ資料の marimo ノートブック src/marimo/dd_hvac_*.py の試験（S241）。marimo を import しない（core で回る）。

- 静的: 構文、`marimo.App(` と `app.run()`、`# no-mo:` の行、外部 URL なし、`/home/` なし、参照するパスの実在、対応するページへのリンク、
  ノートの中に算法を書かない（セル以外の関数がない）、README・索引に載っている、ページが名前を挙げるノートが実在する
- 数値: 部品 src/marimo/_dd_hvac.py の compare_* が、ページの既定の値で計算し直して data/hvac-*/ の CSV の全部の値と一致する（件数も固定する。
  減ると、比べなくなったことに気づける）。数値は標準ライブラリだけの Python（src/Python/hvac/）の計算で、omc・FMPy・ネットワークは使わない。
  冷凍サイクルの R134a の物性は data/hvac-refcycle-omc/cases.csv（omc の記録、読むだけ）から読む。
実際の marimo の実行は CI の marimo ジョブ（scripts/marimo_check.sh）。
"""
import ast
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_hvac as dd  # noqa: E402

NOTEBOOKS = sorted((ROOT / 'src/marimo').glob('dd_hvac_*.py'))
PAGES = ROOT / 'book/deep-dive/hvac'
PATH_REF = re.compile(r'(?:\.\./\.\./)?((?:book|data|src|doc)/[A-Za-z0-9_./-]+\.(?:md|svg|csv|py|json))')
EXTERNAL = re.compile(r'(?:<(?:script|link|iframe|img)\b[^>]*\b(?:src|href)\s*=\s*["\']?(?:https?:)?//|@import|fonts\.(?:googleapis|gstatic)\.com|https?://)', re.I)
# ノート → 対応するページ（冒頭の 3 行に書くページ）
PAGE_OF = {
    'dd_hvac_psychro.py': ('l1-1-psychrometrics.md', 'l1-2-air-processes.md', 'l2-1-moist-air-formulas.md', 'l3-1-moistair-media.md'),
    'dd_hvac_hx.py': ('l1-3-heat-exchanger.md', 'l2-2-effectiveness-ntu.md'),
    'dd_hvac_pumpfan.py': ('l1-4-pump-fan-curve.md', 'l2-3-affinity-power.md', 'l3-2-fluid-movers.md'),
    'dd_hvac_envelope.py': ('l1-6-wall-heat-transmission.md', 'l2-12-wall-finite-difference.md', 'l2-13-convection-radiation.md'),
    'dd_hvac_refcycle.py': ('l1-5-refrigeration-cycle.md', 'l2-8-cycle-losses.md', 'l3-4-r134a-media.md'),
    'dd_hvac_vent.py': ('l2-15-ventilation-co2.md', 'l2-16-multizone.md'),
    'dd_hvac_solar.py': ('l1-7-solar-position.md', 'l1-8-weather-data.md', 'l2-14-window-solar-gain.md'),
    'dd_hvac_heatpump.py': ('l2-9-heat-pump-part-load.md', 'l2-10-seasonal-performance.md'),
    'dd_hvac_network.py': ('l2-4-pipe-network.md', 'l2-5-control-valve.md', 'l3-3-network-pressure.md'),
    'dd_hvac_nominal.py': ('l2-6-nominal-values.md', 'l2-7-flow-regularization.md'),
    'dd_hvac_storage.py': ('l2-11-stratified-storage.md', 'l3-5-storage-components.md'),
    'dd_hvac_loads.py': ('l1-9-heat-load.md', 'l2-17-peak-load-sizing.md'),
    'dd_hvac_comfort.py': ('l2-18-thermal-comfort.md', 'l3-12-domestic-codes.md'),
    'dd_hvac_tmyvav.py': ('l3-6-weather-reader.md', 'l3-7-ahu-vav-assembly.md'),
    'dd_hvac_renewables.py': ('l3-10-ground-solar-thermal.md', 'l3-11-terminals-pv-battery.md'),
    'dd_hvac_plant.py': ('l3-8-plant-assembly.md', 'l3-9-chiller-cooling-tower.md'),
}
# 比べる関数 → 比べる値の数（対応する CSV は _dd_hvac.py の各 compare_* にある）。CSV の行数や列を変えたら、ここも変える
CHECKED = {
    'compare_states': 42, 'compare_coil': 30, 'compare_approx': 68, 'compare_altitude': 25, 'compare_wetbulb': 3,
    'compare_main': 16, 'compare_ua_sweep': 35, 'compare_eps_ntu': 35, 'compare_part_load': 76, 'compare_cells': 27,
    'compare_operating_point': 54, 'compare_affinity': 20, 'compare_part_load_pump': 40, 'compare_fan': 4,
    'compare_wall_static': 37, 'compare_position': 12, 'compare_convergence': 21, 'compare_radiation': 28, 'compare_surface': 24,
    'compare_cop_sweeps': 66, 'compare_eta_and_losses': 102, 'compare_isentropic': 7,
    'compare_co2_and_loads': 40, 'compare_stack_and_rooms': 21,
    'compare_surfaces': 72, 'compare_latitude': 144, 'compare_pane': 42,
    'compare_hp_cycle': 109, 'compare_hp_day_and_part': 76, 'compare_hp_season': 84,
    'compare_nw_throttle': 102, 'compare_nw_valve': 100, 'compare_nw_hardy': 337,
    'compare_nm_scale': 32, 'compare_nm_newton_and_record': 94,
    'compare_st_chain': 52, 'compare_st_euler': 42,
    'compare_ld_day': 159, 'compare_ld_sizing': 43,
    'compare_cf_person': 75, 'compare_cf_weight_and_heat': 72,
    'compare_tv_altitude': 6, 'compare_tv_sweep': 3,
    'compare_rn_ground': 40, 'compare_rn_collector': 103, 'compare_rn_radiator': 42, 'compare_rn_pv': 35,
    'compare_pl_check': 16, 'compare_pl_chiller': 133, 'compare_pl_tower': 181, 'compare_pl_day': 84, 'compare_pl_staging': 44,
}


def read(path):
    return Path(path).read_text(encoding='utf-8')


class NotebookFiles(unittest.TestCase):
    def test_the_notebooks_exist(self):
        self.assertEqual({p.name for p in NOTEBOOKS}, set(PAGE_OF))

    def test_each_is_a_marimo_script_without_algorithms(self):
        for path in NOTEBOOKS:
            text = read(path)
            with self.subTest(path.name):
                tree = ast.parse(text)
                self.assertRegex(text, r'(?m)^app = marimo\.App\(')
                self.assertRegex(text, r'if __name__ == "__main__":\n    app\.run\(\)\n$')
                self.assertRegex(text, r'(?m)^# no-mo: ')
                # セル（`def _(...)`）だけ。計算をノートに書き写さない
                self.assertEqual({n.name for n in tree.body if isinstance(n, ast.FunctionDef)}, {'_'})
                self.assertNotIn('run_modelica(', text)

    def test_no_external_url_and_no_absolute_home_path(self):
        for path in NOTEBOOKS + [ROOT / 'src/marimo/_dd_hvac.py']:
            text = read(path)
            with self.subTest(path.name):
                self.assertIsNone(EXTERNAL.search(text))
                self.assertNotIn('/home/', text)

    def test_referenced_paths_exist_and_the_page_is_linked_near_the_top(self):
        for path in NOTEBOOKS:
            text = read(path)
            with self.subTest(path.name):
                for ref in sorted(set(PATH_REF.findall(text))):
                    self.assertTrue((ROOT / ref).is_file(), ref)
                head = text[:text.index('## スライド 1')]
                for page in PAGE_OF[path.name]:
                    self.assertIn(f'book/deep-dive/hvac/{page}', head, '冒頭の 3 行に対応ページのリンクが必要')
                self.assertIn('動かすもの', head)
                self.assertIn('見るもの', head)
                self.assertIn('確かめること', head)

    def test_listed_in_the_readme_and_the_index(self):
        readme, index = read(ROOT / 'src/marimo/README.md'), read(PAGES / 'index.md')
        for name in PAGE_OF:
            with self.subTest(name):
                self.assertIn(f'[{name}]({name})', readme)
                self.assertIn(f'src/marimo/{name}', index)

    def test_the_notebook_a_page_names_exists(self):
        for page in PAGES.glob('*.md'):
            for name in re.findall(r'src/marimo/(dd_hvac_\w+\.py)', read(page)):
                with self.subTest(f'{page.name}: {name}'):
                    self.assertIn(name, PAGE_OF)
                    self.assertTrue((ROOT / 'src/marimo' / name).is_file())

    def test_every_compare_function_is_called_by_a_notebook(self):
        text = ''.join(read(p) for p in NOTEBOOKS)
        for name in CHECKED:
            with self.subTest(name):
                self.assertIn(f'dd.{name}()', text)


class PageNumbers(unittest.TestCase):
    """ページの CSV と、部品の計算（ノートが呼ぶ関数）の一致。一致しない名前の並びが空であることと、比べた値の数。"""

    def test_the_set_of_compare_functions_is_the_set_checked_here(self):
        self.assertEqual({n for n in dir(dd) if n.startswith('compare_')}, set(CHECKED))

    def test_every_page_csv_matches(self):
        for name, count in CHECKED.items():
            n, bad = getattr(dd, name)()
            with self.subTest(name):
                self.assertEqual(bad, [])
                self.assertEqual(n, count)

    def test_near_does_not_hide_a_difference(self):
        # 照合が通っただけで、誤差が大きい値を見逃さないこと
        self.assertTrue(dd.near(1.0, 1.0 + 1e-12))
        self.assertFalse(dd.near(1.0, 1.0 + 1e-6))


class NotebookInputs(unittest.TestCase):
    """ノートの対話が選ぶ範囲で、部品が例外を出さず、向きが正しい。"""

    def test_the_slide_questions(self):
        # 向流は並流より熱量が大きい。静揚程があると運転点の流量は小さい。冬至の南壁は夏至より多い
        self.assertGreater(dd.exchanger_row('counter', dd.fhx.UA, dd.fhx.C_H, dd.fhx.C_C)['q'], dd.exchanger_row('parallel', dd.fhx.UA, dd.fhx.C_H, dd.fhx.C_C)['q'])
        self.assertGreater(dd.pump_point(0.0)['v_l_s'], dd.pump_point(5.0)['v_l_s'])
        summer, winter = dd.wall_by_latitude(dd.LAT)
        self.assertGreater(winter, summer)

    def test_the_stack_needs_a_temperature_difference(self):
        # 対話の温度差の下限が 5 K なのは、0 K で割り算になるため（ノートのスライダー）
        with self.assertRaises(ZeroDivisionError):
            dd.stack_row(5.0, 0.65, 0.0, 3.0)
        self.assertGreater(dd.stack_row(5.0, 0.65, 5.0, 3.0)['ach'], 0.0)

    def test_every_table_choice_of_the_cycle_notebook_can_be_computed(self):
        for te in dd.TE_LIST:
            self.assertGreater(dd.cycle_row(dd.pick_case(1, Te=te))['cop_c'], 0.0)
            dd.isentropic_row(te)
        for tc in dd.TC_LIST:
            self.assertGreater(dd.cycle_row(dd.pick_case(2, Tc=tc))['cop_c'], 0.0)
        for eta in dd.ETA_LIST:
            self.assertLess(dd.waterfall(eta)['real'], dd.waterfall(eta)['carnot'])
        for k in dd.DT_LIST:
            dd.superheat_row(k)
            dd.subcool_row(k)

    def test_the_coil_notebook_inputs(self):
        for t in (0.0, 20.0, 40.0):
            for phi in (10.0, 50.0, 100.0):
                dd.state_row(t, phi)


def rising(xs):
    return all(a < b for a, b in zip(xs, xs[1:]))


def falling(xs):
    return all(a > b for a, b in zip(xs, xs[1:]))


class ClaimsHeatpumpNetwork(unittest.TestCase):
    """S244 の主張の試験（1）。ノートの冒頭「確かめること」と各節の結論の 1 文ずつを、選べる範囲の両端と中ほどの関数の値で確かめる。"""

    TOA = range(-10, 16)

    def test_heatpump_cop_and_capacity_fall_with_outdoor_air_and_capacity_falls_faster(self):
        for eta in (0.35, 0.5, 0.7, 0.9):
            for dte in (5.0, 10.0):
                for tw in (30.0, 35.0, 45.0, 55.0):
                    rows = [dd.hp_row(float(t), tw, eta, dte) for t in self.TOA]
                    with self.subTest(eta=eta, dte=dte, tw=tw):
                        self.assertTrue(rising([r['cop_h'] for r in rows]))
                        self.assertTrue(rising([r['cap_ratio'] for r in rows]))
                        for t, r in zip(self.TOA, rows):
                            if t < 7:
                                self.assertLess(r['cap_ratio'], r['cop_ratio'])
                            if t == 7:
                                self.assertAlmostEqual(r['cap_ratio'], 1.0, places=9)
                                self.assertAlmostEqual(r['cop_ratio'], 1.0, places=9)

    def test_heatpump_inverter_gains_without_auxiliary_power_and_loses_with_it_at_low_load(self):
        for r in (0.1, 0.2, 0.5, 0.8, 0.9):
            self.assertGreater(dd.part_row(r, 0.0)['inv_ratio'], 1.0, r)
        self.assertAlmostEqual(dd.part_row(1.0, 0.0)['inv_ratio'], 1.0, places=9)
        for aux in (0.05, 0.1, 0.2):
            low, full = dd.part_row(0.1, aux), dd.part_row(1.0, aux)
            self.assertLess(low['cop'], full['cop'], aux)

    def test_heatpump_onoff_cop_is_lower_at_low_load_short_cycle_and_slow_start(self):
        for t_cyc in (10.0, 20.0, 30.0):
            for tau in (0.5, 1.0, 2.0):
                ratios = [dd.part_row(r / 10.0, 0.0, t_cyc, tau)['onoff_ratio'] for r in range(1, 11)]
                with self.subTest(t_cyc=t_cyc, tau=tau):
                    self.assertTrue(rising(ratios))
                    self.assertTrue(all(x < 1.0 for x in ratios))
        for tau in (0.5, 1.0, 2.0):
            self.assertTrue(rising([dd.part_row(0.5, 0.0, c, tau)['onoff_ratio'] for c in (10.0, 20.0, 30.0)]))
        for c in (10.0, 20.0, 30.0):
            self.assertTrue(falling([dd.part_row(0.5, 0.0, c, tau)['onoff_ratio'] for tau in (0.5, 1.0, 2.0)]))

    def test_heatpump_seasonal_cop_is_below_the_cop_at_mean_air_and_the_time_mean_is_above(self):
        for name in dd.HP_CLIMATES:
            for cap in (None, 100.0):
                for cd in (0.0, 0.25, 0.4):
                    for defrost, d in (('none', 0.0), ('const', 0.2), ('ep', 0.0)):
                        s = dd.season_row(name, cd, defrost, d, cap)
                        with self.subTest(name=name, cap=cap, cd=cd, defrost=defrost):
                            self.assertTrue(s['order_ok'])
                            self.assertLess(s['scop'], s['cop_at_mean'])
                            self.assertLess(s['cop_at_mean'], s['mean_cop'])

    def test_heatpump_capacity_too_small_or_too_large_lowers_the_seasonal_cop(self):
        for name in dd.HP_CLIMATES:
            small, page, big = (dd.season_row(name, 0.0, 'none', 0.0, c) for c in (3.0, None, 100.0))
            self.assertGreater(small['backup_share'], page['backup_share'])
            self.assertGreater(page['backup_share'], 0.0)
            self.assertEqual(big['backup_share'], 0.0)
            self.assertLess(small['scop'], page['scop'])
            self.assertLess(page['scop'], big['scop'], name)
            with_cd = {c: dd.season_row(name, 0.25, 'none', 0.0, c)['scop'] for c in (3.0, None, 10.0, 20.0, 100.0)}
            self.assertLess(with_cd[3.0], with_cd[None])
            self.assertLess(with_cd[100.0], max(with_cd.values()))

    def test_heatpump_part_load_loss_and_defrost_loss_lower_the_seasonal_cop(self):
        for name in dd.HP_CLIMATES:
            self.assertTrue(falling([dd.season_row(name, cd)['scop'] for cd in (0.0, 0.1, 0.25, 0.4)]), name)
            self.assertTrue(falling([dd.season_row(name, 0.25, 'const', d)['scop'] for d in (0.0, 0.05, 0.1, 0.15, 0.2)]), name)
            self.assertGreater(dd.season_row(name, 0.25, 'none')['scop'], dd.season_row(name, 0.25, 'ep')['scop'])

    def test_network_a_pressure_source_leaves_other_branches_alone_the_pump_does_not(self):
        xs = [0.1 + 0.05 * k for k in range(19)]
        press = [dd.branch_row('pressure', x)['flows'] for x in xs]
        pump = [dd.branch_row('pump', x)['flows'] for x in xs]
        main = [dd.branch_row('main', x)['flows'] for x in xs]
        for i in (1, 2):
            self.assertAlmostEqual(max(f[i] for f in press), min(f[i] for f in press), places=6)
            self.assertTrue(falling([f[i] for f in pump]))
            self.assertTrue(falling([f[i] for f in main]))
        # ほかの枝の増え方（全開に対する）は、ポンプ曲線と共通の配管の先の圧力源でほぼ同じ（差 0.002 未満）。「その中間」とは書けない
        for x in (0.1, 0.25, 0.5, 0.9):
            gain = {s: dd.branch_row(s, x)['gain'][1] for s in dd.NW_SOURCES}
            self.assertAlmostEqual(gain['pressure'], 0.0, places=6)
            self.assertGreater(gain['pump'], 0.0)
            self.assertLess(abs(gain['pump'] - gain['main']), 0.002)
        # 弁が受け持つ圧力降下の割合（弁権限）は、絞るほど 1 に近づく
        for s in dd.NW_SOURCES:
            self.assertTrue(falling([dd.branch_row(s, x)['valve_share'] for x in (0.1, 0.5, 1.0)]), s)

    def test_network_lower_authority_raises_the_flow_fraction_and_shrinks_the_usable_range(self):
        betas = (1.0, 0.5, 0.3, 0.1, 0.05)
        for char in ('linear', 'equal percentage'):
            for x in (0.1, 0.5, 0.9):
                self.assertTrue(rising([dd.installed_pair(b, x, char) for b in betas]), (char, x))
        self.assertTrue(falling([dd.nw.installed_rangeability(dd.NW_RANGEABILITY, b) for b in betas]))
        self.assertAlmostEqual(dd.nw.installed_rangeability(dd.NW_RANGEABILITY, 1.0), dd.NW_RANGEABILITY, places=9)

    def test_network_equal_percentage_bends_the_coil_duty_straighter_unless_authority_is_too_low(self):
        for z in (0.2, 0.5, 0.8):
            for b in (0.5, 0.3, 0.1, 0.05):
                self.assertLess(dd.nw.linearity_gap(b, dd.fnw.eq, z)[0], dd.nw.linearity_gap(b, dd.nw.rc_linear, z)[0], (z, b))
            self.assertGreater(dd.nw.linearity_gap(0.05, dd.fnw.eq, z)[0], dd.nw.linearity_gap(0.1, dd.fnw.eq, z)[0], z)

    def test_network_hardy_cross_sweeps_by_loops_and_update_and_gain(self):
        corners = [(a, b) for a in (-15.0, 0.0, 15.0) for b in (-15.0, 0.0, 15.0)]
        for ch in corners:
            n = {(b, m): dd.hardy_row(b, m, 1.0, ch)['sweeps'] for b in dd.NW_BASES for m in dd.NW_METHODS}
            for m in ('sequential', 'simultaneous'):
                self.assertLess(n[(dd.NW_BASES[0], m)], n[(dd.NW_BASES[1], m)], ch)
            for b in dd.NW_BASES:
                seq, sim, newton = (n[(b, m)] for m in ('sequential', 'simultaneous', 'newton'))
                self.assertGreater(sim, 1.5 * seq)
                self.assertLessEqual(sim, 2.0 * seq)
                self.assertLess(newton, seq)
                self.assertLessEqual(newton, 7)
        for b in dd.NW_BASES:
            self.assertLess(dd.hardy_row(dd.NW_BASES[0], 'sequential')['gs'], dd.hardy_row(dd.NW_BASES[1], 'sequential')['gs'])
            for ch in corners:
                for g in (0.5, 1.0, 1.5, 1.9):
                    self.assertIsNotNone(dd.hardy_row(b, 'sequential', g, ch)['sweeps'], (b, ch, g))
                self.assertIsNone(dd.hardy_row(b, 'sequential', 2.0, ch)['sweeps'], (b, ch))
                self.assertIsNone(dd.hardy_row(b, 'simultaneous', 2.0, ch)['sweeps'], (b, ch))
                self.assertIsNotNone(dd.hardy_row(b, 'newton', 2.0, ch)['sweeps'])


class ClaimsNominalStorage(unittest.TestCase):
    """S244 の主張の試験（2）: 公称値と正則化、成層蓄熱槽。"""

    LG = [-1.0 + 0.5 * k for k in range(15)]

    def test_nominal_a_larger_nominal_pressure_makes_the_low_pressure_ratio_smaller_for_the_same_k(self):
        for lg in (-1.0, 0.0, 1.0, 2.0):
            ratios = [dd.nm_row(10.0 ** lg, m, d, 0.3)['ratio'] for m, d in ((0.1, 100.0), (1.0, 1e4), (10.0, 1e6))]
            with self.subTest(lg=lg):
                self.assertTrue(falling(ratios))
        self.assertAlmostEqual(dd.nm_row(10.0, 1.0, 1e4, 0.3)['ratio'], 0.1482, places=3)

    def test_nominal_the_nominal_flow_alone_does_not_change_the_ratio(self):
        for d in (100.0, 1e4, 1e6):
            for dm in (0.3, 0.1, 0.03, 0.01):
                for lg in self.LG:
                    base = dd.nm_row(10.0 ** lg, 1.0, d, dm)['ratio']
                    for m in (0.1, 10.0):
                        self.assertAlmostEqual(dd.nm_row(10.0 ** lg, m, d, dm)['ratio'], base, places=9)

    def test_nominal_the_gap_is_proportional_to_deltam_and_its_location_to_deltam_squared(self):
        rows = {dm: dd.nm_row(10.0, 1.0, 1e4, dm) for dm in (0.3, 0.1, 0.03, 0.01)}
        for dm, r in rows.items():
            self.assertAlmostEqual(r['gap'] / dm, rows[0.3]['gap'] / 0.3, places=3)
            self.assertAlmostEqual(r['gap_at'] / dm ** 2, rows[0.3]['gap_at'] / 0.09, places=3)
        self.assertAlmostEqual(rows[0.3]['gap'] * 100, 5.369, places=2)

    def test_nominal_newton_converging_starts_fall_as_the_width_narrows_and_none_without_regularization(self):
        counts = [dd.newton_count(w) for w in dd.NM_WIDTHS]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertGreater(counts[0], counts[-1])
        self.assertEqual(dd.newton_count(None), 0)
        for p0 in dd.NM_P0:
            self.assertIsNone(dd.newton_case(p0, None)['iterations'])

    def test_nominal_a_smaller_attribute_gives_a_smaller_error_and_more_steps(self):
        rows = dd.nm_attr_rows()
        for setting in ('default', 'dassl', 'default_tol1e-9'):
            big, one, small = (rows[(n, setting)] for n in ('nominal=1e3', 'nominal=1', 'nominal=1e-3'))
            with self.subTest(setting):
                self.assertGreater(big['err'], one['err'])
                self.assertGreater(one['err'], small['err'])
                self.assertLess(int(big['steps']), int(one['steps']))
                self.assertLess(int(one['steps']), int(small['steps']))

    def test_storage_more_layers_raise_the_heat_ratio_and_a_high_threshold_the_usable_volume(self):
        for thr in (25.0, 30.0, 40.0, 50.0, 55.0):
            self.assertTrue(rising([dd.chain_row(n, thr)['heat_ratio'] for n in dd.ST_NS]), thr)
        for thr in (40.0, 45.0, 50.0, 55.0):
            self.assertTrue(rising([dd.chain_row(n, thr)['theta'] for n in dd.ST_NS]), thr)
        # 打ち切る温度が低いと、混ざった尾を含むので槽の体積を超え、層を増やすと減る
        self.assertTrue(falling([dd.chain_row(n, 30.0)['theta'] for n in dd.ST_NS]))
        self.assertGreater(dd.chain_row(1, 30.0)['theta'], 1.0)

    def test_storage_the_shortfall_shrinks_like_one_over_root_n_at_the_page_threshold(self):
        scaled = [dd.chain_row(n)['shortfall'] * n ** 0.5 for n in dd.ST_NS]
        self.assertGreater(min(scaled), 0.6)
        self.assertLess(max(scaled), 0.8)
        for a, b in zip(dd.ST_NS, dd.ST_NS[1:]):
            if a >= 10:
                order = dd.math.log(dd.chain_row(a)['shortfall'] / dd.chain_row(b)['shortfall']) / dd.math.log(b / a)
                self.assertGreater(order, 0.4)
                self.assertLess(order, 0.6)

    def test_storage_numerical_diffusion_is_inversely_proportional_to_n_and_stays_above_water(self):
        base = dd.diffusion_row(10)["d"] * 10
        for n in dd.ST_NS:
            row = dd.diffusion_row(n)
            self.assertAlmostEqual(row['d'] * n / base, 1.0, places=9)
            self.assertGreater(row['ratio'], 1.0, n)
        self.assertGreater(dd.euler_row(10, 1.0)['crossover'], max(dd.ST_NS))

    def test_storage_finer_layers_keep_the_top_layer_warmer_while_less_than_a_tank_has_been_drawn(self):
        # 移流だけの槽。伝導・損失・浮力をつけると、入れた水が少ないとき最上の層は損失で下がり、細かい層ほどわずかに低くなる（最初の版の文は誤り。差は 0.2 K 未満）
        for mdot in (0.1, 0.25, 0.5):
            for t_s in (600.0, 1200.0, 1800.0, 2400.0):
                runs = [dd.tank_run(n, mdot, t_s, dd.ST_PHYSICS[0]) for n in (5, 10, 20, 40)]
                if runs[0]['drawn'] >= 1.0:
                    continue
                tops = [r['layers'][0] for r in runs]
                with self.subTest(mdot=mdot, t_s=t_s):
                    self.assertTrue(all(a <= b + 1e-9 for a, b in zip(tops, tops[1:])))
                    for n, adv in zip((5, 10, 20, 40), tops):
                        self.assertLess(abs(dd.tank_run(n, mdot, t_s, dd.ST_PHYSICS[1])['layers'][0] - adv), 0.2)
        slow = [dd.tank_run(n, 0.25, 2400.0)['layers'][0] for n in (5, 10, 20, 40)]
        self.assertTrue(rising(slow))

    def test_storage_explicit_euler_stays_in_range_up_to_courant_one_and_leaves_it_beyond(self):
        for n in (10, 50, 100, 1000):
            for mdot in (0.1, 0.25, 0.5):
                for f in (0.5, 1.0):
                    r = dd.euler_row(n, f, mdot)
                    self.assertEqual((r['lo'], r['hi']), (0.0, 0.0), (n, mdot, f))
                for f in (1.1, 1.5):
                    self.assertLess(dd.euler_row(n, f, mdot)['lo'], 0.0, (n, mdot, f))

    def test_storage_the_courant_limit_comes_first_for_few_layers_and_the_conduction_limit_for_many(self):
        for mdot in (0.1, 0.25, 0.5):
            cross = dd.st.crossover_n(mdot)
            for n in (cross / 4.0, cross / 2.0):
                self.assertLess(dd.st.advection_limit(n, mdot), dd.st.conduction_limit(n))
            for n in (cross * 2.0, cross * 4.0):
                self.assertGreater(dd.st.advection_limit(n, mdot), dd.st.conduction_limit(n))

    def test_storage_the_buildings_conductance_is_proportional_to_the_difference_the_others_are_not(self):
        steps = (0.1, 1.0, 10.0, 40.0)
        rows = [dd.inversion_row(d) for d in steps]
        for d, r in zip(steps, rows):
            self.assertAlmostEqual(r['buildings'] / d, rows[0]['buildings'] / 0.1, places=6)
            self.assertAlmostEqual(r['keff'], rows[0]['keff'], places=9)
        self.assertTrue(rising([r['aixlib'] for r in rows]))
        self.assertLess(rows[3]['aixlib'] / rows[0]['aixlib'], 40.0 / 0.1)
        self.assertLess(rows[3]['aixlib'] / rows[0]['aixlib'], rows[3]['buildings'] / rows[0]['buildings'])


class ClaimsLoadsComfort(unittest.TestCase):
    """S244 の主張の試験（3）: 熱負荷、温熱快適。"""

    def test_loads_the_window_load_peak_is_lower_and_not_earlier_than_the_gain_peak(self):
        for az in dd.LD_AZ_ORDER:
            for c in (3.0e6, 6.0e6, 12.0e6, 24.0e6):
                for ua in (240.0, 480.0, 960.0):
                    for fs in (0.3, 0.7, 1.0):
                        w = dd.window_pair(az, c, ua, fs)
                        with self.subTest(az=az, c=c, ua=ua, fs=fs):
                            self.assertLess(w['peak_load'][0], w['peak_gain'][0])
                            self.assertGreaterEqual(w['peak_load'][1], w['peak_gain'][1])
        for az in dd.LD_AZ_ORDER:
            w = dd.window_pair(az, 0.0, 480.0)
            self.assertEqual(w['peak_load'], w['peak_gain'])
            self.assertAlmostEqual(w['ratio'], 1.0, places=9)

    def test_loads_the_summer_peak_rises_with_heat_sources_and_falls_with_a_higher_setpoint_or_a_cloudier_sky(self):
        for az in dd.LD_AZ_ORDER:
            a = dd.LD_AZ[az]
            peak = lambda **kw: dd.room_day(a, **kw)['peak'][0]  # noqa: E731
            self.assertTrue(rising([peak(tmax=float(t)) for t in (28, 31, 33, 35, 37)]), az)
            self.assertTrue(rising([peak(people=p) for p in (0, 2, 4, 8)]), az)
            self.assertTrue(rising([peak(light_equip=e) for e in (0.5, 1.0, 2.0, 3.0)]), az)
            self.assertTrue(rising([peak(vent_n=n) for n in (0.5, 1.0, 2.0, 3.0)]), az)
            self.assertTrue(falling([peak(set_c=s) for s in (24.0, 26.0, 28.0)]), az)
            # 曇り（0.2・0.6）→ 快晴（1）。北向きでは曇りのほうが大きい（最初の版の「日射を弱めると減る」は北向きで誤り）
            clouds = [peak(cloud=c) for c in (0.2, 0.6, 1.0)]
            if az == '北':
                self.assertGreater(clouds[0], clouds[2])
            else:
                self.assertTrue(rising(clouds), az)

    def test_loads_the_heating_design_load_grows_as_the_design_temperature_falls_and_exceeds_the_hourly_peak(self):
        loads = [dd.heating_row(float(t))['load'] for t in range(5, -11, -1)]
        self.assertTrue(rising(loads))
        w = dd.winter_day()
        self.assertGreater(dd.heating_row(w['t_min'])['load'], w['peak_w'])
        self.assertLess(w['peak_hour'], 6)

    def test_loads_simultaneity_is_below_one_for_staggered_rooms_and_one_for_the_same_orientation(self):
        for name, (pair, mode) in dd.LD_SIM.items():
            r = dd.sim_row(pair, mode)
            with self.subTest(name):
                if pair[0] == pair[1]:
                    self.assertAlmostEqual(r['ratio'], 1.0, places=9)
                else:
                    self.assertLess(r['ratio'], 1.0)
                self.assertLessEqual(r['peak_of_sum'], r['sum_of_peaks'] + 1e-9)

    def test_loads_warm_up_power_rises_for_a_shorter_warm_up_and_a_heavier_building_and_intermittent_saves(self):
        for t_out in (-5.0, 0.0, 5.0):
            for c in (6.0e6, 12.0e6, 24.0e6):
                rows = [dd.warm_row(h, c, t_out) for h in (1, 2, 4, 8)]
                with self.subTest(t_out=t_out, c=c):
                    self.assertTrue(falling([r['q'] for r in rows]))
                    self.assertTrue(falling([r['ratio'] for r in rows]))
                    self.assertTrue(all(r['saving'] > 0.0 and r['e_int'] < r['e_cont'] for r in rows))
            for h in (1, 2, 4, 8):
                self.assertTrue(rising([dd.warm_row(h, c, t_out)['q'] for c in (6.0e6, 12.0e6, 24.0e6)]), (t_out, h))

    def test_comfort_the_operative_temperature_is_lower_near_the_window_and_rises_with_distance(self):
        for window in dd.CF_WINDOWS.values():
            for width in (2.0, 4.0, 8.0):
                for t_air, t_out in ((18.0, 10.0), (22.0, 0.0), (26.0, -10.0), (26.0, 10.0)):
                    rows = [dd.person_row(d, window, width, t_air, t_out) for d in dd.CF_DISTANCES + (4.5,)]
                    with self.subTest(window=window, width=width, t_air=t_air, t_out=t_out):
                        self.assertTrue(rising([r['top_view'] for r in rows]))
                        self.assertTrue(all(r['drop_view'] > 0.0 for r in rows))

    def test_comfort_view_factor_weighting_is_lower_near_the_window_higher_far_and_crosses_in_between(self):
        for window in dd.CF_WINDOWS.values():
            for width in (2.0, 4.0, 8.0):
                for t_air, t_out in ((18.0, 10.0), (22.0, 0.0), (26.0, -10.0)):
                    def diff(d):
                        r = dd.person_row(d, window, width, t_air, t_out)
                        return r['top_view'] - r['top_area']
                    with self.subTest(window=window, width=width, t_air=t_air, t_out=t_out):
                        self.assertLess(diff(0.5), 0.0)
                        self.assertLess(diff(1.0), 0.0)
                        self.assertGreater(diff(4.0), 0.0)
                        self.assertGreater(diff(4.5), 0.0)
                        cross = dd.person_row(1.0, window, width)['cross']
                        self.assertGreater(cross, 1.0)
                        self.assertLess(cross, 4.0)
        # 入れ替わる距離は窓の幅で変わる
        self.assertNotAlmostEqual(dd.person_row(1.0, 'single', 2.0)['cross'], dd.person_row(1.0, 'single', 8.0)['cross'], places=2)

    def test_comfort_a_better_window_lowers_the_drop_near_the_window(self):
        for width in (2.0, 4.0, 8.0):
            for d in dd.CF_DISTANCES:
                self.assertLess(dd.person_row(d, 'u2', width)['drop_view'], dd.person_row(d, 'single', width)['drop_view'], (width, d))

    def test_comfort_the_air_weight_rises_with_hc_equals_half_at_hr_and_rises_with_air_speed(self):
        hcs = [1.0 + 0.5 * k for k in range(29)]
        self.assertTrue(rising([dd.weight_row(h)['w'] for h in hcs]))
        h_r = dd.weight_row(3.0)['h_r']
        at = dd.weight_row(h_r)
        self.assertAlmostEqual(at['w'], 0.5, places=9)
        self.assertAlmostEqual(at['top'], at['simple'], places=9)
        self.assertNotAlmostEqual(dd.weight_row(3.0)['top'], dd.weight_row(3.0)['simple'], places=2)
        self.assertTrue(rising([dd.speed_row(v)['w'] for v in (0.05, 0.1, 0.2, 0.5)]))
        self.assertAlmostEqual(dd.speed_row(0.1)['w'], 0.5, places=9)

    def test_comfort_heating_the_surfaces_costs_more_with_little_ventilation_and_less_with_much(self):
        for f_rad in (0.5, 1.0):
            for t_op in (18.0, 20.0, 24.0):
                for t_out in (-10.0, 0.0, 10.0):
                    ch = [dd.heat_row(n / 10.0, f_rad, t_op, t_out)['q_change'] for n in range(2, 31, 2)]
                    with self.subTest(f_rad=f_rad, t_op=t_op, t_out=t_out):
                        self.assertGreater(ch[0], 0.0)
                        self.assertLess(ch[-1], 0.0)
                        self.assertTrue(falling(ch))
        self.assertGreater(dd.cf.breakeven_ach(1.0), 0.2)
        self.assertLess(dd.cf.breakeven_ach(1.0), 3.0)

    def test_comfort_has_no_pmv_or_ppd(self):
        # 有料の規格（ISO 7730・ASHRAE 55）を読んでいない。部品にも式を置かない
        self.assertFalse([n for n in dir(dd) if 'pmv' in n.lower() or 'ppd' in n.lower()])
        self.assertFalse([n for n in dir(dd.cf) if 'pmv' in n.lower() or 'ppd' in n.lower()])


class ClaimsTmyvav(unittest.TestCase):
    """S247 の主張の試験（1）: 気象ファイルの読み込みと空調機・VAV。ノートの冒頭「確かめること」と各節の結論の 1 文ずつを、選べる範囲の端と中ほどで確かめる。"""

    DAYS = range(0, 365, 30)

    def test_tmyvav_solar_time_moves_four_minutes_per_degree_and_the_standard_meridian_adds_only_the_equation_of_time(self):
        for d in self.DAYS:
            for lat in dd.TV_LATS.values():
                a, b = dd.tv_sun_day(d, lat, 139.0), dd.tv_sun_day(d, lat, 140.0)
                self.assertAlmostEqual((b['solar_h'] - a['solar_h']) * 60.0, 4.0, places=9)
                std = dd.tv_sun_day(d, lat, 135.0)
                self.assertAlmostEqual(std['solar_h'], 12.0 + std['eot_min'] / 60.0, places=9)
        east, west = dd.tv_sun_day(171, 35.68, 141.35), dd.tv_sun_day(171, 35.68, 130.0)
        self.assertLess(east['solar_noon_clock_h'], west['solar_noon_clock_h'])

    def test_tmyvav_altitude_agrees_with_the_reference_position_within_one_degree_everywhere(self):
        per_site, per_day = {}, 0.0
        for d in range(365):
            v = []
            for lat in dd.TV_LATS.values():
                for lon in dd.TV_LONS.values():
                    s = dd.tv_sun_day(d, lat, lon)
                    v.append(max(abs(s['max_diff']), abs(s['min_diff'])))
                    per_site[(lat, lon)] = max(per_site.get((lat, lon), 0.0), v[-1])
            per_day = max(per_day, max(v) - min(v))
        self.assertEqual(len(per_site), 12)
        for site, top in per_site.items():
            self.assertGreater(top, 0.92, site)
            self.assertLess(top, 0.93, site)
        self.assertLess(per_day, 0.06)

    def test_tmyvav_reading_half_an_hour_ahead_gives_the_smallest_daily_error_and_unshifted_is_five_times_worse_and_late(self):
        for d in range(365):
            rms = {s: dd.tv_read_day(d, s)['rms'] for s in dd.TV_SHIFTS}
            with self.subTest(day=d):
                self.assertEqual(min(rms, key=rms.get), 1800.0)
                self.assertGreater(rms[0.0], 5.0 * rms[1800.0])
                self.assertGreaterEqual(dd.tv_read_day(d, 0.0)['peak_read'], dd.tv_read_day(d, 0.0)['peak_truth'])
        for d in dd.TV_DAYS.values():
            r0, r1 = dd.tv_read_day(d, 0.0), dd.tv_read_day(d, 1800.0)
            self.assertGreater(r0['peak_read'], r0['peak_truth'])
            self.assertLessEqual(abs(r1['peak_read'] - r1['peak_truth']), 0.5)

    def test_tmyvav_the_year_errors_of_the_page_csv_for_the_two_linear_readings(self):
        rows = {r['reading']: r for r in dd.csv_rows('hvac-tmyvav/reader_errors.csv')}
        got = dd.tv_year_errors()
        for name, shift in (('linear, shifted', 1800.0), ('linear, no shift', 0.0)):
            rms, mx, n = got[shift]
            self.assertEqual(n, 52555)
            self.assertEqual((f'{rms:.1f}', f'{mx:.1f}'), (rows[name]['rms_W_m2'], rows[name]['max_W_m2']))
        self.assertGreater(got[0.0][0], 7.0 * got[1800.0][0])

    def test_tmyvav_sky_temperature_rises_with_cover_and_dew_point_and_clear_sky_is_far_below_the_dry_bulb(self):
        for dry in range(-10, 41, 5):
            for gap in range(0, 31, 5):
                row = [dd.tv_sky_row(float(dry), float(dry - gap), 0.1 * k) for k in range(11)]
                with self.subTest(dry=dry, gap=gap):
                    self.assertTrue(rising([r['t_sky'] for r in row]))
                    self.assertLess(row[0]['delta'], -8.0)
                    self.assertAlmostEqual(row[3]['back'], row[3]['t_sky'], places=9)
            for c in (0.0, 0.5, 1.0):
                self.assertTrue(falling([dd.tv_sky_row(float(dry), float(dry - gap), c)['t_sky'] for gap in range(0, 31, 5)]), (dry, c))
        # 暑くて湿った空気の雲量 1 では乾球温度を超える（式の外挿）。雲量 0.5 以下では超えない
        for dry in (35.0, 40.0):
            self.assertGreater(dd.tv_sky_row(dry, dry, 1.0)['delta'], 0.0)
        self.assertLess(max(dd.tv_sky_row(float(dry), float(dry - gap), 0.5)['delta'] for dry in range(-10, 41, 5) for gap in range(0, 31, 5)), 0.0)

    def test_tmyvav_the_fan_curve_passes_the_nominal_point_and_scales_with_the_square_of_the_speed(self):
        for r in (0.4, 0.8, 1.0, 1.2):
            f = dd.tv_fan_row(r)
            self.assertAlmostEqual(f['shutoff'], 1.12 * dd.TV_DP_NOM * r ** 2, places=9)
            self.assertAlmostEqual(f['at_nom'], dd.TV_DP_NOM * r ** 2, places=9)
            self.assertAlmostEqual(f['at_2nom'], 0.0, places=9)

    def test_tmyvav_the_damper_flow_rises_with_the_opening_and_half_open_is_about_an_eighth_of_open(self):
        for dp in (20.0, 100.0, 200.0):
            ms = [dd.tv_damper_row(0.05 * k, dp)['m'] for k in range(21)]
            self.assertTrue(rising(ms), dp)
        self.assertAlmostEqual(dd.tv_damper_row(1.0)['m'], 0.3 * (100.0 / 40.0) ** 0.5, places=3)
        self.assertAlmostEqual(dd.tv_damper_row(0.5)['ratio'], 0.121, places=3)

    def test_tmyvav_closing_damper_2_at_fixed_speed_raises_branch_1_and_the_node_pressure_and_lowers_the_total(self):
        fx = [dd.tv_fixed(y) for y in dd.TV_Y2]
        self.assertTrue(rising([f['m1'] for f in fx]) and rising([f['p_node'] for f in fx]))
        self.assertTrue(falling([f['m2'] for f in fx]) and falling([f['m_fan'] for f in fx]))
        self.assertAlmostEqual(fx[0]['m1'], 0.3, places=9)
        self.assertGreater(dd.tv_vav_row(dd.TV_Y2[-1])['m1_rise_pct'], 36.0)
        self.assertLess(dd.tv_vav_row(dd.TV_Y2[-1])['m1_rise_pct'], 38.0)

    def test_tmyvav_holding_the_node_pressure_keeps_branch_1_and_the_power_ratio_follows_the_cube_of_the_speed(self):
        clipped = 0
        for p in range(60, 301, 20):
            held = [dd.tv_held(y, float(p)) for y in dd.TV_Y2]
            with self.subTest(p=p):
                self.assertAlmostEqual(max(h['m1'] for h in held), min(h['m1'] for h in held), places=9)
                # 速度の探索の上限（1.5）に張り付いた点は、圧力を保てていない。保てた点だけを見る
                ok = [dd.tv_vav_row(y, float(p)) for y in dd.TV_Y2]
                clipped += sum(r['clipped'] for r in ok)
                good = [r for r in ok if not r['clipped']]
                self.assertTrue(good)
                self.assertTrue(falling([r['held']['speed'] for r in good]))
                for r in good:
                    self.assertLess(abs(r['power_ratio'] / r['speed_cubed'] - 1.0), 0.02)
        self.assertGreater(clipped, 0)
        self.assertFalse(dd.tv_vav_row(dd.TV_Y2[-1], 300.0)['clipped'])
        self.assertTrue(dd.tv_vav_row(dd.TV_Y2[0], 300.0)['clipped'])
        self.assertAlmostEqual(dd.tv_held(dd.TV_Y2[-1], 100.0)['m1'], 0.3, places=9)
        self.assertLess(dd.tv_held(dd.TV_Y2[-1], 100.0)['speed'], 1.0)
        self.assertGreater(dd.tv_held(dd.TV_Y2[-1], 200.0)['speed'], 1.0)


class ClaimsRenewables(unittest.TestCase):
    """S247 の主張の試験（2）: 地中熱・集熱器・放熱器・PV と電池。ノートの冒頭「確かめること」と各節の結論の 1 文ずつを、選べる範囲の端と中ほどで確かめる。"""

    def test_renewables_ground_rise_grows_with_time_and_doubling_the_conductivity_is_more_than_half_from_one_hour(self):
        times = [t for _, t in dd.RN_TIMES]
        for k in dd.RN_KS:
            self.assertTrue(rising([dd.rn_ground_row(t, k)['rise'] for t in times]), k)
        for lab, t in dd.RN_TIMES:
            a, b = dd.rn_ground_row(t, 2.5)['rise'], dd.rn_ground_row(t, 5.0)['rise']
            with self.subTest(time=lab):
                if t >= 3600.0:
                    self.assertGreater(b / a, 0.5)
                    self.assertLess(b / a, 1.0)
                else:
                    self.assertGreater(b, a)
        # 厳密には rise(5, t) = rise(2.5, 2t) / 2 で、上昇は時間とともに増えるので、半分より大きい
        for t in (3600.0, 86400.0, 30 * 86400.0):
            self.assertAlmostEqual(dd.rn_ground_row(t, 5.0)['rise'], 0.5 * dd.rn_ground_row(2 * t, 2.5)['rise'], places=9)

    def test_renewables_two_boreholes_equal_one_when_short_and_exceed_it_from_30_days_at_6_m_and_5_days_at_3_m(self):
        for lab, t in dd.RN_TIMES:
            one = dd.rn_ground_row(t)['rise']
            far = dd.rn_ground_row(t, 2.5, 2, 6.0)['rise']
            near = dd.rn_ground_row(t, 2.5, 2, 3.0)['rise']
            with self.subTest(time=lab):
                self.assertGreaterEqual(far, one)
                self.assertGreaterEqual(near, far)
                if t <= 5 * dd.RN_DAY:
                    self.assertAlmostEqual(far, one, places=5)
                else:
                    self.assertGreater(far, one + 0.005)
                if t <= 2 * dd.RN_DAY:
                    self.assertAlmostEqual(near, one, places=5)
                else:
                    self.assertGreater(near, one + 0.0005)
                if t >= 30 * dd.RN_DAY:
                    self.assertGreater(near, far + 0.05)

    def test_renewables_the_omc_record_is_within_one_percent_of_the_line_source_only_at_2_5_and_30_days(self):
        inside, sign = [], {}
        for lab, t, om in dd.rn_ground_omc():
            ils = dd.rn_ground_row(t)['rise']
            pct = 100.0 * (om - ils) / ils
            sign[lab] = pct
            if abs(pct) <= 1.0 + 1e-9:
                inside.append(lab)
        self.assertEqual(inside, ['2d', '5d', '30d'], sign)
        for lab in ('5min', '1h', '6h', '1d'):
            self.assertGreater(sign[lab], 0.0, lab)
        for lab in ('1y', '3y', '10y'):
            self.assertLess(sign[lab], 0.0, lab)

    def test_renewables_collector_efficiency_falls_with_incidence_and_inlet_temperature(self):
        suns = list(dd.RN_COL_SUN.values())
        for t_in in (20.0, 40.0, 60.0, 80.0):
            rows = [dd.rn_col_row(s, t_in, 0.1) for s in suns]
            with self.subTest(t_in=t_in):
                self.assertTrue(rising([r['inc'] for r in rows]))
                self.assertTrue(falling([r['iam'] for r in rows]))
                self.assertTrue(falling([r['eta'] for r in rows]))
        for s in suns:
            for n in dd.RN_SEG:
                for m in (0.01, 0.03, 0.1, 0.2):
                    eta = [dd.rn_col_row(s, float(t), m, n)['eta'] for t in range(20, 91, 10)]
                    with self.subTest(sun=s, seg=n, flow=m):
                        self.assertTrue(falling(eta))

    def test_renewables_less_flow_raises_the_outlet_temperature_and_lowers_the_useful_heat_while_collecting(self):
        collecting, not_collecting = 0, 0
        for s in dd.RN_COL_SUN.values():
            for n in dd.RN_SEG:
                for t_in in (20.0, 50.0, 90.0):
                    rows = [dd.rn_col_row(s, t_in, 0.01 * k, n) for k in range(1, 21)]
                    with self.subTest(sun=s, seg=n, t_in=t_in):
                        if all(r['use'] > 0.0 for r in rows):
                            collecting += 1
                            self.assertTrue(falling([r['t_out'] for r in rows]))
                            self.assertTrue(rising([r['use'] for r in rows]))
                        elif all(r['use'] < 0.0 for r in rows):
                            # 集熱できない条件（損失が吸収より大きい）では逆になる
                            not_collecting += 1
                            self.assertTrue(rising([r['t_out'] for r in rows]))
                            self.assertTrue(falling([r['use'] for r in rows]))
        self.assertGreater(collecting, 0)
        self.assertGreater(not_collecting, 0)

    def test_renewables_ten_segments_give_more_useful_heat_than_three_at_80_degc_and_a_small_flow(self):
        a, b = dd.rn_col_row('hsol_12', 80.0, 0.01, 3)['use'], dd.rn_col_row('hsol_12', 80.0, 0.01, 10)['use']
        self.assertGreater(b, a)
        self.assertAlmostEqual(a, 1109.0, delta=1.0)
        self.assertAlmostEqual(b, 1142.0, delta=1.0)

    def test_renewables_stagnation_enters_the_taper_above_about_320_w_m2_and_python_exceeds_omc_there(self):
        lo = dd.rn_stag_row(319.0)
        hi = dd.rn_stag_row(320.5)
        self.assertFalse(lo['over_taper'])
        self.assertTrue(hi['over_taper'])
        self.assertTrue(rising([dd.rn_stag_row(float(g))['t'] for g in range(100, 701, 50)]))
        rec = dd.rn_stag_records()
        self.assertAlmostEqual(rec['stag_300']['py'], rec['stag_300']['omc'], delta=0.05)
        self.assertGreater(rec['stag_900']['py'], rec['stag_900']['omc'] + 90.0)
        self.assertTrue(dd.rn_stag_row(rec['stag_900']['gain'])['over_taper'])

    def test_renewables_half_the_flow_gives_more_than_half_the_heat_and_more_elements_give_more_heat_at_low_flow(self):
        for t in (35.0, 45.0, 55.0, 65.0, 75.0):
            for n in (5, 10, 20):
                full = dd.rn_rad_row(t, 1.0, n)['q']
                for f in (0.1, 0.3, 0.5, 0.7, 0.9):
                    with self.subTest(t=t, n=n, f=f):
                        self.assertGreater(dd.rn_rad_row(t, f, n)['q'], f * full)
            for f in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7):
                q = [dd.rn_rad_row(t, f, n)['q'] for n in (5, 10, 20)] + [dd.rn_rad_row(t, f, 5)['q_cont']]
                with self.subTest(t=t, f=f):
                    self.assertTrue(rising(q), q)
        # 公称に近い流量の低温では逆（要素が多いほど放熱が小さい）
        for t in (35.0, 45.0, 55.0, 65.0):
            q = [dd.rn_rad_row(t, 1.0, n)['q'] for n in (5, 10, 20)]
            self.assertTrue(falling(q), (t, q))
        self.assertAlmostEqual(dd.rn_rad_row(75.0, 0.5, 5)['share'], 0.876, places=3)

    def test_renewables_a_lower_supply_temperature_needs_a_larger_radiator_for_the_same_1000_w(self):
        sizes = [dd.rn_rad_row(float(t), 1.0)['size'] for t in (75, 65, 55, 45, 35)]
        self.assertTrue(rising(sizes))
        for t, want in ((75, 1.00), (55, 1.93), (45, 3.32), (35, 9.35)):
            self.assertAlmostEqual(dd.rn_rad_row(float(t), 1.0)['size'], want, places=2)
        for t in (35.0, 55.0, 75.0):
            self.assertLess(dd.rn_rad_row(t, 3.0)['q'] / dd.rn_rad_row(t, 1.0)['q'], 1.11)

    def test_renewables_south_pv_winter_best_tilt_is_larger_than_summer_and_east_equals_west_within_a_thousandth(self):
        for lat in dd.RN_LATS.values():
            w, s = dd.rn_best_tilt(12, 21, 0.0, lat), dd.rn_best_tilt(6, 21, 0.0, lat)
            with self.subTest(lat=lat):
                self.assertGreater(w[0], s[0])
                self.assertGreater(w[0], 45)
                self.assertLessEqual(s[0], 10)
            for tilt in range(0, 91, 15):
                for md in dd.RN_DAYS.values():
                    a, b = dd.rn_pv_row(float(tilt), -90.0, *md, lat)['e'], dd.rn_pv_row(float(tilt), 90.0, *md, lat)['e']
                    if a + b > 0.0:
                        self.assertLess(abs(a - b) / ((a + b) / 2), 1e-3, (lat, tilt, md))
        self.assertEqual(dd.rn_best_tilt(12, 21, 0.0, 35.68)[0], 65)

    def test_renewables_south_wall_beats_the_horizontal_in_winter_and_loses_in_summer_at_all_three_latitudes(self):
        for lat in dd.RN_LATS.values():
            wall_w, flat_w = dd.rn_pv_row(90.0, 0.0, 12, 21, lat)['e'], dd.rn_pv_row(0.0, 0.0, 12, 21, lat)['e']
            wall_s, flat_s = dd.rn_pv_row(90.0, 0.0, 6, 21, lat)['e'], dd.rn_pv_row(0.0, 0.0, 6, 21, lat)['e']
            with self.subTest(lat=lat):
                self.assertGreater(wall_w, flat_w)
                self.assertLess(wall_s, flat_s)
        ratios = [dd.rn_pv_row(90.0, 0.0, 12, 21, lat)['e'] / dd.rn_pv_row(0.0, 0.0, 12, 21, lat)['e'] for lat in dd.RN_LATS.values()]
        self.assertTrue(rising(ratios))

    def test_renewables_battery_round_trip_is_0_81_for_every_power_and_time_and_the_soc_is_not_clamped(self):
        for p in range(500, 3001, 500):
            for h in range(1, 11):
                with self.subTest(p=p, h=h):
                    self.assertAlmostEqual(dd.rn_bat_row(float(p), float(h))['ratio'], 0.81, places=9)
        self.assertGreater(dd.rn_soc_run(3000.0, 10.0, 0.0)['max'], 1.0)
        self.assertLess(dd.rn_soc_run(500.0, 1.0, 12.0)['min'], 0.0)
        self.assertFalse(dd.rn_soc_run(500.0, 1.0, 0.0)['out_of_range'])
        self.assertTrue(dd.rn_soc_run(3000.0, 10.0, 0.0)['out_of_range'])

    def test_renewables_the_day_control_keeps_soc_in_0_1_and_a_bigger_battery_cuts_the_import(self):
        imports = []
        for e in range(0, 21):
            d = dd.rn_day(30.0, 0.0, max(float(e), 0.001), e > 0)
            with self.subTest(e=e):
                self.assertGreaterEqual(min(d['soc']), -1e-9)
                self.assertLessEqual(max(d['soc']), 1.0 + 1e-9)
            imports.append(d['bal']['import'])
        self.assertTrue(falling(imports), imports)
        self.assertGreater(imports[0], imports[-1])
        for tilt in (0.0, 30.0, 60.0, 90.0):
            self.assertLess(dd.rn_day(tilt, 0.0, 10.0)['bal']['import'], dd.rn_day(tilt, 0.0, 0.001, False)['bal']['import'])


class ClaimsPlant(unittest.TestCase):
    """S247 の主張の試験（3）: 熱源プラント・チラー・冷却塔・氷蓄熱。ノートの冒頭「確かめること」と各節の結論の 1 文ずつを、選べる範囲の端と中ほどで確かめる。"""

    SETS = (7.22, 8.89, 10.0, 12.78)
    CONS = tuple(range(13, 27))
    LOADS = tuple(0.05 * k for k in range(2, 21))

    def test_plant_eir_cop_peak_load_moves_with_the_condenser_temperature_and_cop_is_constant_up_to_010(self):
        fine = [0.01 * k for k in range(5, 101)]
        for t_con in self.CONS:
            cop = {f: dd.pl_chiller_row(f, float(t_con), 8.89)['eir']['COP'] for f in fine}
            with self.subTest(t_con=t_con):
                best = max(cop, key=cop.get)
                self.assertGreaterEqual(best, 0.77)
                self.assertLessEqual(best, 0.95)
                self.assertAlmostEqual(cop[0.05], cop[0.1], places=9)
                self.assertAlmostEqual(cop[0.08], cop[0.1], places=9)
        page = {f: dd.pl_chiller_row(f, dd.PL_T_CON_MAX, 8.89)['eir']['COP'] for f in fine}
        self.assertGreaterEqual(max(page, key=page.get), 0.74)
        self.assertLessEqual(max(page, key=page.get), 0.77)
        for t_set in self.SETS:
            cop = {f: dd.pl_chiller_row(f, 24.0, t_set)['eir']['COP'] for f in fine}
            self.assertAlmostEqual(cop[0.05], cop[0.1], places=9, msg=t_set)

    def test_plant_carnot_cop_rises_as_the_load_falls_at_every_condenser_and_chilled_setting(self):
        for t_set in self.SETS:
            for t_con in self.CONS:
                cop = [dd.pl_chiller_row(f, float(t_con), t_set)['carnot']['COP'] for f in self.LOADS]
                with self.subTest(t_set=t_set, t_con=t_con):
                    self.assertTrue(falling(cop))

    def test_plant_one_kelvin_warmer_chilled_water_raises_carnot_everywhere_more_when_cold_and_light_and_eir_only_at_high_load(self):
        prev = None
        for t_con in self.CONS:
            sens = {round(f, 2): dd.pl_eva_sens(f, float(t_con)) for f in self.LOADS}
            with self.subTest(t_con=t_con):
                car = [sens[round(f, 2)]['carnot'] for f in self.LOADS]
                self.assertTrue(falling(car))
                self.assertGreater(min(car), 4.0)
                self.assertLess(max(car), 26.0)
                if t_con <= 17:
                    self.assertTrue(all(r['eir'] > 0.0 for r in sens.values()))
                if t_con >= 24:
                    for f in (0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7):
                        self.assertLess(sens[round(f, 2)]['eir'], 0.0, f)
                    self.assertGreater(sens[1.0]['eir'], 0.0)
            if prev is not None:
                self.assertTrue(all(a > b for a, b in zip(prev, car)))
            prev = car

    def test_plant_colder_condenser_water_always_helps_the_carnot_form_but_not_eir_at_loads_015_to_060_at_889(self):
        grid = [dd.PL_T_CON_MIN + (32.0 - dd.PL_T_CON_MIN) * i / 24 for i in range(25)]
        grid = [t for t in grid if t <= dd.PL_T_CON_MAX]
        for t_set in self.SETS:
            for f in self.LOADS:
                car = [dd.pl_chiller_row(f, t, t_set)['carnot']['COP'] for t in grid]
                with self.subTest(t_set=t_set, load=f):
                    self.assertTrue(falling(car))
        non_monotone, monotone = [], []
        for f in self.LOADS:
            eir = [dd.pl_chiller_row(f, t, 8.89)['eir']['COP'] for t in grid]
            (monotone if falling(eir) else non_monotone).append(round(f, 2))
        self.assertEqual(non_monotone, [round(0.05 * k, 2) for k in range(3, 13)], (non_monotone, monotone))

    def test_plant_york_and_the_fixed_approach_cross_at_the_design_wet_bulb_and_york_and_merkel_agree_within_half_a_kelvin(self):
        for wb in range(5, 27):
            r = dd.pl_tower_row(float(wb), 33.52)
            with self.subTest(wb=wb):
                if wb < 22:
                    self.assertLess(r['fixed'], r['york'])
                elif wb > 22:
                    self.assertGreater(r['fixed'], r['york'])
                else:
                    self.assertAlmostEqual(r['fixed'], r['york'], delta=0.01)
                    self.assertAlmostEqual(r['merkel'], r['york'], delta=0.01)
                self.assertLess(abs(r['york'] - r['merkel']), 0.5)

    def test_plant_the_fan_signal_05_uses_less_power_than_the_cube_law(self):
        r = dd.pl_tower_row(15.0, 33.52, 0.5)
        self.assertLess(r['p_fan'], r['p_fan_cube'])
        self.assertAlmostEqual(dd.pl_tower_row(15.0, 33.52, 1.0)['p_fan'], dd.PL_FAN_NOM_W, delta=1.0)

    def test_plant_ice_charge_falls_with_soc_and_is_zero_at_095_for_the_minus_5_degc_case_and_melt_rises_to_the_flow_limit(self):
        for t in range(5, 16):
            for d in range(1, 5):
                for m in (0.2, 0.6, 1.0, 2.0):
                    ch = [dd.pl_ice_row('charge', 0.05 * k, -float(t), float(d), m) for k in range(1, 20)]
                    me = [dd.pl_ice_row('melt', 0.05 * k, float(t), float(d), m) for k in range(1, 20)]
                    with self.subTest(t=t, d=d, m=m):
                        q = [r['q'] for r in ch]
                        self.assertTrue(all(a >= b - 1e-9 for a, b in zip(q, q[1:])))
                        self.assertLess(q[-1], q[0])
                        self.assertTrue(all(0.0 <= r['q'] <= r['cap'] + 1e-6 for r in ch))
                        mq = [-r['q'] for r in me]
                        self.assertTrue(all(a <= b + 1e-9 for a, b in zip(mq, mq[1:])))
                        self.assertTrue(all(0.0 <= x <= r['cap'] + 1e-6 for x, r in zip(mq, me)))
        for d in (1, 2):
            self.assertAlmostEqual(dd.pl_ice_row('charge', 0.95, -5.0, float(d), 1.0)['q'], 0.0, places=6)
        self.assertGreater(dd.pl_ice_row('charge', 0.95, -6.0, 1.0, 0.2)['q'], 0.0)
        capped = dd.pl_ice_row('charge', 0.1, -5.0, 2.0, 1.0)
        self.assertAlmostEqual(capped['q'], capped['cap'], places=6)
        self.assertLess(dd.pl_ice_row('charge', 0.5, -5.0, 2.0, 1.0)['q'], 19500.0)

    def test_plant_the_daily_total_falls_from_18_to_30_and_rises_at_32_in_python_and_in_the_omc_record(self):
        sets = (18, 20, 22, 23, 24, 25, 26, 27, 28, 30, 32)
        py = [dd.pl_day(s, False)['total'] for s in sets]
        om = [dd.pl_omc_day(dd.PL_TAGS[s])['total'] for s in sets]
        for name, v in (('python', py), ('omc', om)):
            with self.subTest(name):
                self.assertTrue(falling(v[:sets.index(30) + 1]), v)
                self.assertGreater(v[-1], v[-2])
                self.assertEqual(min(range(len(v)), key=v.__getitem__), sets.index(30))

    def test_plant_the_fan_energy_falls_with_the_set_point_and_plant_cop_is_below_chiller_cop(self):
        sets = (18, 20, 22, 23, 24, 25, 26, 27, 28, 30, 32)
        for name, rows in (('python', [dd.pl_day(s, False) for s in sets]), ('omc', [dd.pl_omc_day(dd.PL_TAGS[s]) for s in sets])):
            fan = [r['P_fan'] if name == 'python' else r['EFan_kWh'] for r in rows]
            with self.subTest(name):
                self.assertTrue(falling(fan), fan)
                for r in rows:
                    self.assertLess(r['cop_plant'], r['cop_chiller'])

    def test_plant_python_total_is_within_2_percent_of_omc_and_variable_chilled_flow_lowers_pump_and_total(self):
        for s in (18, 20, 22, 23, 24, 25, 26, 27, 28, 30, 32):
            p, o = dd.pl_day(s, False), dd.pl_omc_day(dd.PL_TAGS[s])
            with self.subTest(s=s):
                self.assertLess(abs(p['total'] / o['total'] - 1.0), 0.02)
                v = dd.pl_day(s, True)
                self.assertLess(v['P_chw'], p['P_chw'])
                self.assertLess(v['total'], p['total'])

    def test_plant_two_chillers_never_beat_one_and_the_one_chiller_capacity_depends_on_the_condenser_temperature(self):
        wins = 0
        for t_con in self.CONS:
            for pumps in (True, False):
                for kw in range(20, 700, 20):
                    r = dd.pl_staging_row(float(kw), float(t_con), pumps)
                    if r['one'] is not None and r['two'] is not None and r['two'] < r['one'] - 1e-9:
                        wins += 1
        self.assertEqual(wins, 0)
        caps = {t: dd.pl_staging_cap(t) for t in (13.0, 18.0, 24.0, 26.0, dd.PL_T_CON_MAX)}
        self.assertEqual(caps, {13.0: 500, 18.0: 580, 24.0: 520, 26.0: 480, dd.PL_T_CON_MAX: 460})


if __name__ == '__main__':
    unittest.main()
