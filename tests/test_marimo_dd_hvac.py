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


if __name__ == '__main__':
    unittest.main()
