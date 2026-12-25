"""空調・熱の掘り下げ資料の marimo ノートブック 6 本（第 2 バッチ: ヒートポンプ・配管網・公称値・蓄熱槽・熱負荷・温熱快適）の、地の文の主張の試験（S250）。marimo を import しない（core で回る）。

S244 の書き手の試験（tests/test_marimo_dd_hvac.py）は、書き手が選んだ主張を、書き手が選んだ点で確かめている。ここでは地の文を全部読み直し、
手で書いた言葉の主張（比例・反比例・大小・単調・極限・原因・「どこでも」）を、ノートが呼ぶ関数を、部品で選べる範囲の端・中・既定でない選択肢で呼んで確かめる。
各試験は、(1) 主張が関数の値で成り立つこと（または成り立つ範囲）と、(2) 直した文がノートに在り、誤っていた文が無いことを守る。
data/marimo-hvac-claims-2026-12/claims_b2.csv が、拾った主張の一覧（成り立つ・条件つき・誤り）。
数値は標準ライブラリだけの Python（src/Python/hvac/）の計算で、omc・FMPy・ネットワークは使わない。属性 nominal の記録は data/hvac-nominal-omc/ を読むだけ。
格子は core で回る大きさにしてある。一覧に書いた全組み合わせの確認（季節 280 通りなど）は手元で実行した記録で、ここは代表の部分集合。
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_hvac as dd  # noqa: E402

nw, nm, st, ld, cf, hp = dd.nw, dd.nm, dd.st, dd.ld, dd.cf, dd.hp
T0 = 273.15


def note(name):
    return (ROOT / 'src/marimo' / name).read_text(encoding='utf-8')


def falling(v):
    return all(a > b for a, b in zip(v, v[1:]))


def rising(v):
    return all(a < b for a, b in zip(v, v[1:]))


class Base(unittest.TestCase):
    """ノートの本文（self.text）に、直した文が在り、誤っていた文が無いことを確かめる。失敗の表示にノート全文を出さない。"""
    text = ''

    def has(self, s):
        self.assertTrue(s in self.text, 'ノートに無い文: ' + s)

    def lacks(self, s):
        self.assertFalse(s in self.text, 'ノートに残っている誤った文: ' + s)


class HeatpumpClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_heatpump.py')

    def test_cop_and_capacity_fall_with_outdoor_air_and_the_capacity_falls_more_below_7(self):
        for tw in (30.0, 35.0, 55.0):
            for eta in (0.35, 0.7, 0.9):
                for dte in (5.0, 10.0):
                    rows = {t: dd.hp_row(float(t), tw, eta, dte) for t in range(-10, 16)}
                    self.assertTrue(rising([rows[t]['cop_ratio'] for t in range(-10, 16)]), (tw, eta, dte))
                    self.assertTrue(rising([rows[t]['cap_ratio'] for t in range(-10, 16)]), (tw, eta, dte))
                    for t in range(-10, 7):
                        self.assertLess(rows[t]['cap_ratio'], rows[t]['cop_ratio'], (tw, eta, dte, t))
                        self.assertLess(rows[t]['cop_ratio'], 1.0)
        # 「能力のほうが大きく落ちる」は 7 ℃より低い側の話。送水 30 ℃・温度差 5 K では、15 ℃の側で COP の比のほうが大きくなる（文は落ちる側だけを言う）
        self.assertGreater(dd.hp_row(15.0, 30.0)['cop_ratio'], dd.hp_row(15.0, 30.0)['cap_ratio'])
        self.has('7 ℃より低い側では能力のほうが比で大きく落ちる')
        self.lacks('COP も能力も下がり、能力のほうが比で大きく落ちる')

    def test_inverter_cop_rises_as_the_speed_falls_without_auxiliary_power_and_falls_below_full_speed_with_it(self):
        rs = [round(0.1 * k, 1) for k in range(1, 11)]
        rows = [dd.part_row(r, 0.0) for r in rs]
        self.assertTrue(falling([x['cop'] for x in rows]))
        self.assertTrue(all(a['te_c'] > b['te_c'] for a, b in zip(rows, rows[1:])))
        self.assertTrue(all(a['tc_c'] < b['tc_c'] for a, b in zip(rows, rows[1:])))
        for aux in (0.05, 0.1, 0.2):
            # 補機を含む COP は、いちばん低い回転数で、同じ補機を含む全速より低い
            self.assertLess(dd.part_row(0.1, aux)['cop'], dd.part_row(1.0, aux)['cop'], aux)
        # 下がるのは負荷の低い側だけ（補機 0.05 では中ほどの回転数は全速より高い）
        self.assertGreater(dd.part_row(0.5, 0.05)['cop'], dd.part_row(1.0, 0.05)['cop'])

    def test_onoff_cop_falls_with_lower_load_shorter_cycle_and_slower_start(self):
        rs = [round(0.1 * k, 1) for k in range(1, 11)]
        for t_cyc in (10.0, 20.0, 30.0):
            for tau in (0.5, 1.0, 2.0):
                self.assertTrue(rising([dd.part_row(r, 0.05, t_cyc, tau)['onoff_ratio'] for r in rs]), (t_cyc, tau))
        for r in (0.1, 0.5, 1.0):
            for tau in (0.5, 1.0, 2.0):
                self.assertTrue(rising([dd.part_row(r, 0.05, tc, tau)['onoff_ratio'] for tc in (10.0, 20.0, 30.0)]))
            for tc in (10.0, 20.0, 30.0):
                self.assertTrue(falling([dd.part_row(r, 0.05, tc, tau)['onoff_ratio'] for tau in (0.5, 1.0, 2.0)]))

    def test_seasonal_cop_is_below_the_cop_at_mean_air_and_the_time_mean_is_above_for_every_choice(self):
        for cl in dd.HP_CLIMATES:
            for cap in (3.0, 100.0):
                for cd, df, d in ((0.0, 'none', 0.1), (0.4, 'const', 0.15), (0.4, 'ep', 0.1)):
                    s = dd.season_row(cl, cd, df, d, cap)
                    self.assertTrue(s['scop'] < s['cop_at_mean'] < s['mean_cop'], (cl, cap, cd, df))
        for cl in dd.HP_CLIMATES:
            self.assertEqual(dd.season_row(cl, 0.0, 'none', 0.1, 100.0)['bal_hours'], 0)

    def test_part_load_loss_and_defrost_loss_lower_the_seasonal_cop_and_both_capacity_extremes_lose(self):
        for cl in dd.HP_CLIMATES:
            v = [dd.season_row(cl, cd, 'none', 0.1, None)['scop'] for cd in (0.0, 0.1, 0.25, 0.4)]
            self.assertTrue(falling(v), cl)
            v = [dd.season_row(cl, 0.25, 'const', d, None)['scop'] for d in (0.0, 0.05, 0.1, 0.15, 0.2)]
            self.assertTrue(falling(v), cl)
            # Cd があるとき、容量は小さすぎても大きすぎても季節の COP が下がる（最大は内側）
            v = [dd.season_row(cl, 0.25, 'none', 0.1, cap)['scop'] for cap in (3.0, None, 10.0, 20.0, 100.0)]
            top = v.index(max(v))
            self.assertTrue(0 < top < 4, (cl, v))
            # Cd = 0 なら大きすぎても下がらない
            v0 = [dd.season_row(cl, 0.0, 'none', 0.1, cap)['scop'] for cap in (10.0, 20.0, 100.0)]
            self.assertTrue(all(a <= b + 1e-12 for a, b in zip(v0, v0[1:])), (cl, v0))

    def test_frost_hours_are_not_counted_when_the_loss_is_zero_and_do_not_depend_on_the_size_of_the_loss(self):
        for cl in dd.HP_CLIMATES:
            self.assertEqual(dd.season_row(cl, 0.25, 'const', 0.0)['frost_hours'], 0)
            hours = {dd.season_row(cl, 0.25, 'const', d)['frost_hours'] for d in (0.05, 0.1, 0.15)}
            self.assertEqual(len(hours), 1)
            self.assertGreater(hours.pop(), 0)
        self.has('損失 0 の行は損失を数えないので着霜の時間も 0 と出る')
        self.has('着霜そのものは損失の大きさによらず同じ時間に起きる')


class NetworkClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_network.py')

    def test_a_pressure_source_leaves_the_other_branches_alone_and_pump_and_main_pipe_sources_add_about_the_same(self):
        for x in (0.1, 0.25, 0.5, 0.8):
            self.assertEqual(dd.branch_row('pressure', x)['gain'][1], 0.0)
            self.assertEqual(dd.branch_row('pressure', x)['gain'][2], 0.0)
            p, m = dd.branch_row('pump', x), dd.branch_row('main', x)
            for i in (1, 2):
                self.assertGreater(p['gain'][i], 0.0)
                self.assertGreater(m['gain'][i], 0.0)
                self.assertAlmostEqual(p['gain'][i] / m['gain'][i], 1.0, delta=0.005)
            self.assertGreater(p['dp'], dd.branch_row('pump', 1.0)['dp'])
            self.assertGreater(m['dp'], dd.branch_row('main', 1.0)['dp'])

    def test_lower_authority_raises_the_flow_fraction_except_at_full_opening_and_shrinks_the_usable_range(self):
        betas = (1.0, 0.5, 0.3, 0.1, 0.05)
        for char in ('linear', 'equal percentage'):
            for x in (0.05, 0.1, 0.25, 0.5, 0.75, 0.95):
                self.assertTrue(rising([dd.installed_pair(b, x, char) for b in betas]), (char, x))
            # 全開では、弁権限によらず 1 で、上がらない
            for b in betas:
                self.assertAlmostEqual(dd.installed_pair(b, 1.0, char), 1.0, places=12)
        self.assertTrue(falling([nw.installed_rangeability(dd.NW_RANGEABILITY, b) for b in betas]))
        self.has('同じ開度（全開を除く）の流量の割合は上がり')
        self.lacks('弁権限が下がるほど、同じ開度の流量の割合は上がり')

    def test_equal_percentage_is_closer_to_a_straight_line_only_up_to_authority_half_and_gets_worse_below(self):
        for z in (0.2, 0.5, 0.8):
            for b in (0.5, 0.3, 0.2, 0.1, 0.05, 0.03):
                self.assertLess(nw.linearity_gap(b, dd.fnw.eq, z)[0], nw.linearity_gap(b, nw.rc_linear, z)[0], (z, b))
            self.assertGreater(nw.linearity_gap(0.05, dd.fnw.eq, z)[0], nw.linearity_gap(0.1, dd.fnw.eq, z)[0], z)
        # 唯一の例外: z = 0.8・弁権限 1 では等比率のほうがわずかに大きい（表の行）
        self.assertGreater(nw.linearity_gap(1.0, dd.fnw.eq, 0.8)[0], nw.linearity_gap(1.0, nw.rc_linear, 0.8)[0])
        for z in (0.2, 0.5):
            self.assertLess(nw.linearity_gap(1.0, dd.fnw.eq, z)[0], nw.linearity_gap(1.0, nw.rc_linear, z)[0])
        self.has('弁権限 β が 0.5 以下なら、等比率の弁は')
        self.has('表の z = 0.8・β = 1 の行は、等比率のほうがわずかに大きい')
        self.lacks('    等比率の弁は、コイルの飽和を打ち消す向きに効く。')

    def test_hardy_cross_counts_depend_on_the_correction_gain(self):
        chords = [(float(a), float(b)) for a in (-15, 0, 15) for b in (-15, 0, 15)]
        b0, b1 = dd.NW_BASES

        def sweeps(basis, method, gain, c):
            return dd.hardy_row(basis, method, gain, c)['sweeps']
        for c in chords:
            for method in ('sequential', 'simultaneous'):
                self.assertLess(sweeps(b0, method, 1.0, c), sweeps(b1, method, 1.0, c), (c, method))
                self.assertLess(sweeps(b0, method, 0.5, c), sweeps(b1, method, 0.5, c), (c, method))
            for basis in dd.NW_BASES:
                ratio = sweeps(basis, 'simultaneous', 1.0, c) / sweeps(basis, 'sequential', 1.0, c)
                self.assertTrue(1.6 <= ratio <= 2.4, (basis, c, ratio))
                self.assertLess(sweeps(basis, 'simultaneous', 0.5, c) / sweeps(basis, 'sequential', 0.5, c), 1.5)
                self.assertIsNone(sweeps(basis, 'simultaneous', 1.5, c))
                self.assertIsNotNone(sweeps(basis, 'sequential', 1.5, c))
                self.assertIsNone(sweeps(basis, 'sequential', 2.0, c))
                self.assertIsNone(sweeps(basis, 'simultaneous', 2.0, c))
                n = {sweeps(basis, 'newton', g, c) for g in (0.5, 1.0, 1.5, 2.0)}
                self.assertEqual(len(n), 1)
                self.assertTrue(4 <= n.pop() <= 7)
        # 倍率 1.5 では、小さな輪 2 つのほうが少ない、は成り立たない（同じか多い輪がある）
        self.assertTrue(any(not sweeps(b0, 'sequential', 1.5, c) < sweeps(b1, 'sequential', 1.5, c) for c in chords))
        self.has('補正の倍率が 1 以下なら小さな輪 2 つのほうが外周を使う輪より少なく')
        self.has('倍率を上げると同時の更新から先に収束しなくなり')
        self.has('2 にすると逐次の更新も収束しない')
        self.lacks('閉じた輪の反復は、小さな輪 2 つのほうが外周を使う輪より少なく、同時の更新は逐次の 2 倍近く')
        self.has('補正の倍率 1 の表で、同時の更新は逐次の 2 倍近くかかる')


class NominalClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_nominal.py')

    def test_a_larger_nominal_pressure_makes_the_low_pressure_ratio_smaller_for_the_same_k_and_the_nominal_flow_alone_does_not_change_it(self):
        for dm in (0.3, 0.1, 0.03):
            for k in (0.01, 0.1):
                for lg in (-1.0, 0.0, 1.0, 2.0, 3.0):
                    dp = 10.0 ** lg
                    r = [nm.flow_at(dp, k * dpn ** 0.5, dpn, dm) / nm.sqrt_law(dp, k * dpn ** 0.5, dpn) for dpn in (100.0, 1e4, 1e6)]
                    self.assertTrue(r[0] >= r[1] >= r[2], (dm, k, lg, r))
                    self.assertTrue(r[0] <= 1.0 + 1e-12)
        # ノートの 3 通り（k = 0.01）の差圧 10 Pa
        r = [nm.flow_at(10.0, m, d, dm) / nm.sqrt_law(10.0, m, d) for _, m, d, dm, _ in dd.NM_DESCRIPTIONS[:3]]
        self.assertTrue(r[2] > r[0] > r[1], r)
        for dpn in (100.0, 1e4, 1e6):
            for dm in (0.3, 0.1):
                ratios = [dd.nm_row(10.0, m, dpn, dm)['ratio'] for m in (0.1, 1.0, 10.0)]
                self.assertAlmostEqual(max(ratios), min(ratios), places=12)

    def test_the_largest_gap_is_proportional_to_deltam_and_its_location_to_deltam_squared_whatever_the_nominal_values(self):
        base = dd.nm_row(10.0, 1.0, 1e4, 0.3)
        for m in (0.1, 1.0, 10.0):
            for dpn in (100.0, 1e4, 1e6):
                for dm in (0.3, 0.1, 0.03, 0.01):
                    r = dd.nm_row(10.0, m, dpn, dm)
                    self.assertAlmostEqual(r['gap'] / dm, base['gap'] / 0.3, places=9)
                    self.assertAlmostEqual(r['gap_at'] / dm ** 2, base['gap_at'] / 0.09, places=9)

    def test_newton_converges_only_from_start_values_inside_the_regularized_region_and_never_without_regularization(self):
        counts = [dd.newton_count(w) for w in dd.NM_WIDTHS]
        self.assertTrue(falling(counts), counts)
        self.assertEqual(dd.newton_count(None), 0)
        for w in dd.NM_WIDTHS:
            dp_t = nm.bld_dp_turbulent(1.0, 1e4, w)
            for p0 in (0.5, 5.0, 50.0, 500.0, 5000.0):
                converged = dd.newton_case(p0, w)['iterations'] is not None
                self.assertEqual(converged, p0 <= dp_t, (w, p0, dp_t))
        # 正則化が無いと 1 歩で p が -p に跳び、往復する（傾きが 0 で無限大のためで、収束しない）
        path = dd.newton_case(50.0, None)['path']
        self.assertEqual([abs(x) for x in path[:6]], [50.0] * 6)

    def test_inside_the_region_the_flow_is_below_the_square_root_law(self):
        for dm in (0.3, 0.1, 0.01):
            dp_t = nm.bld_dp_turbulent(1.0, 1e4, dm)
            for i in range(1, 400):
                dp = dp_t * i / 400.0
                self.assertLessEqual(nm.flow_at(dp, 1.0, 1e4, dm), nm.sqrt_law(dp, 1.0, 1e4) + 1e-15)

    def test_a_smaller_attribute_gives_a_smaller_error_and_more_steps_in_every_recorded_setting(self):
        rows = dd.nm_attr_rows()
        for setting in ('default', 'dassl', 'default_tol1e-9'):
            seq = [rows[(n, setting)] for n in ('nominal=1e3', 'nominal=1', 'nominal=1e-3')]
            self.assertTrue(rising([int(r['steps']) for r in seq]), setting)
            self.assertTrue(falling([r['err'] for r in seq]), setting)


class StorageClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_storage.py')

    def test_with_infinite_layers_the_whole_tank_is_usable_not_three_quarters(self):
        # 層が非常に多い鎖の出口は、取り出した量が槽の体積に届くまで 60 ℃のまま、超えると 20 ℃になる（ピストン流れ）。打ち切る温度によらず、使える量は 1
        self.assertGreater(st.chain_outlet(100000, 0.99), 0.99)
        self.assertLess(st.chain_outlet(100000, 1.01), 0.01)
        for thr in (25, 50, 55):
            frac = (thr - 20.0) / 40.0
            self.assertAlmostEqual(st.usable_theta(20000, frac), 1.0, delta=0.012, msg=thr)
        self.assertAlmostEqual(dd.chain_row(10)['frac'], 0.75)
        self.has('層が無限（ピストン流れ）なら、槽の体積の全部（1）を 50 ℃以上で取り出せる')
        self.has('（層が無限なら 1）')
        self.lacks('槽の体積の 3/4 までを')
        self.lacks("層が無限なら {_r['frac']")

    def test_more_layers_raise_the_heat_ratio_and_a_high_threshold_the_usable_volume(self):
        ns = (1, 2, 5, 10, 20, 40, 80, 160)
        for thr in (25, 40, 50, 55):
            self.assertTrue(rising([dd.chain_row(n, float(thr))['heat_ratio'] for n in ns]), thr)
        for thr in (40, 45, 50, 55):
            self.assertTrue(rising([dd.chain_row(n, float(thr))['theta'] for n in dd.ST_NS]), thr)
        # 35 ℃以下では、層を増やすと取り出せる量は（槽の体積を超えた所から）減る
        self.assertFalse(rising([dd.chain_row(n, 35.0)['theta'] for n in dd.ST_NS]))
        self.assertGreater(dd.chain_row(5, 35.0)['theta'], dd.chain_row(1000, 35.0)['theta'])

    def test_the_shortfall_times_root_n_is_roughly_constant_at_the_page_threshold(self):
        v = [dd.chain_row(n)['shortfall'] * n ** 0.5 for n in (1, 5, 20, 100, 1000)]
        self.assertTrue(max(v) - min(v) < 0.06, v)

    def test_numerical_diffusion_falls_as_one_over_n_and_goes_below_the_water_value_for_very_many_layers(self):
        d10 = dd.diffusion_row(10)['d'] * 10
        for n in (5, 20, 100, 1000, 5000):
            self.assertAlmostEqual(dd.diffusion_row(n)['d'] * n / d10, 1.0, places=9)
        self.assertGreater(dd.diffusion_row(1000)['ratio'], 1.0)
        self.assertLess(dd.diffusion_row(1000, 0.1)['ratio'], 1.0)
        self.assertLess(dd.diffusion_row(5000)['ratio'], 1.0)
        self.assertEqual(round(dd.euler_row(10, 1.0)['crossover']), 1968)
        self.lacks('N を増やすと水の拡散率に近づくが、1000 でもまだ大きい')
        self.has('この流量では 1000 でもまだ 1 より大きい')
        self.has('流量 0.25 kg/s では N が 1000 でもまだ水の温度拡散率より大きい')

    def test_finer_layers_keep_the_top_layer_warmer_with_advection_only_but_the_order_can_reverse_with_conduction_and_loss(self):
        for mdot, t_s in ((0.1, 600.0), (0.1, 2400.0), (0.25, 1200.0), (0.25, 2400.0)):
            adv = [dd.tank_run(n, mdot, t_s, dd.ST_PHYSICS[0]) for n in (5, 10, 20, 40)]
            full = [dd.tank_run(n, mdot, t_s, dd.ST_PHYSICS[1]) for n in (5, 10, 20, 40)]
            self.assertLess(adv[0]['drawn'], 1.0)
            self.assertTrue(all(a['layers'][0] <= b['layers'][0] + 1e-9 for a, b in zip(adv, adv[1:])), (mdot, t_s))
            for a, f in zip(adv, full):
                self.assertLess(abs(a['layers'][0] - f['layers'][0]), 0.2)
        reversed_ = [dd.tank_run(n, 0.1, 600.0, dd.ST_PHYSICS[1])['layers'][0] for n in (5, 10, 20, 40)]
        self.assertFalse(rising(reversed_), reversed_)
        self.has('入れ替わった水が少ないと層の数による並びは逆になることがある')
        self.lacks('（伝導と損失をつけても、差は 0.2 K 未満）')

    def test_explicit_euler_stays_in_range_up_to_courant_one_and_leaves_it_beyond_and_more_so_for_more_layers(self):
        for n in (10, 50):
            self.assertEqual((dd.euler_row(n, 1.0)['lo'], dd.euler_row(n, 1.0)['hi']), (0.0, 0.0))
            self.assertLess(dd.euler_row(n, 1.1)['lo'], 0.0)
        lo = [-dd.euler_row(n, 1.1)['lo'] for n in (10, 50, 100)]
        self.assertTrue(rising(lo), lo)
        # 刻みの限界: 層が少ないうちは移流（Courant）が先、非常に多いと伝導（Fo）が先。入れ替わる層の数は流量に比例し、流量 0.1 kg/s では N = 1000 がもう越えている
        for mdot, n_cross in ((0.1, 787), (0.25, 1968), (0.5, 3936)):
            self.assertEqual(round(dd.euler_row(10, 1.0, mdot)['crossover']), n_cross)
            for n in (10, 50, 100):
                r = dd.euler_row(n, 1.0, mdot)
                self.assertLess(r['courant_limit'], r['conduction_limit'])
        r = dd.euler_row(1000, 1.0, 0.1)
        self.assertGreater(r['courant_limit'], r['conduction_limit'])
        r = dd.euler_row(1000, 1.0, 0.25)
        self.assertLess(r['courant_limit'], r['conduction_limit'])

    def test_the_buildings_conductance_is_proportional_to_the_difference_aixlib_grows_slower_and_keff_is_constant(self):
        ds = [0.1 * k for k in (1, 3, 10, 30, 100, 400)]
        rows = [dd.inversion_row(d) for d in ds]
        for d, r in zip(ds, rows):
            self.assertAlmostEqual(r['buildings'] / d, rows[0]['buildings'] / ds[0], places=6)
        self.assertTrue(rising([r['aixlib'] for r in rows]))
        for d, r in zip(ds[1:], rows[1:]):
            self.assertLess(r['aixlib'] / rows[0]['aixlib'], d / ds[0])
        self.assertEqual({round(r['keff'], 9) for r in rows}, {round(rows[0]['keff'], 9)})


class LoadsClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_loads.py')

    def test_the_window_load_peak_is_lower_and_not_earlier_than_the_gain_peak_and_equal_without_mass(self):
        for az in dd.LD_AZ_ORDER:
            for cm in (0.0, 3.0e6, 6.0e6, 24.0e6):
                for um in (240.0, 960.0):
                    for fs in (0.3, 1.0):
                        w = dd.window_pair(az, cm, um, fs)
                        (pg, hg), (pl, hl) = w['peak_gain'], w['peak_load']
                        if cm == 0.0:
                            self.assertAlmostEqual(pg, pl, places=9)
                            self.assertEqual(hg, hl)
                        else:
                            self.assertLess(pl, pg, (az, cm, um, fs))
                            self.assertGreaterEqual(hl, hg, (az, cm, um, fs))

    def test_the_summer_peak_rises_with_the_outdoor_maximum_people_and_lights_falls_with_the_setpoint_and_clouds(self):
        def pk(az, **kw):
            r = dd.room_day(dd.LD_AZ[az], **kw)
            return r['peak_s'][0], r['peak'][0]
        for az in dd.LD_AZ_ORDER:
            for var, vals in (('tmax', (28.0, 30.0, 33.0, 37.0)), ('people', (0, 2, 4, 8)), ('light_equip', (0.5, 1.0, 2.0, 3.0))):
                for other in ({'set_c': 26.0}, {'set_c': 24.0, 'cloud': 0.6}):
                    res = [pk(az, **{**other, var: v}) for v in vals]
                    for i in (0, 1):
                        self.assertTrue(rising([r[i] for r in res]), (az, var, other))
            res = [pk(az, set_c=s) for s in (24.0, 26.0, 28.0)]
            for i in (0, 1):
                self.assertTrue(falling([r[i] for r in res]), az)
            res = [pk(az, cloud=c) for c in (1.0, 0.6, 0.2)]
            for i in (0, 1):
                if az == '北':
                    self.assertTrue(rising([r[i] for r in res]) or res[0][i] <= res[2][i], az)
                else:
                    self.assertTrue(falling([r[i] for r in res]), az)

    def test_more_ventilation_raises_the_total_peak_but_lowers_the_sensible_peak_when_the_outdoor_air_is_cooler_than_the_setpoint_at_the_peak(self):
        n_down = 0
        for az in dd.LD_AZ_ORDER:
            for tmax in (28.0, 31.0, 33.0, 37.0):
                for set_c in (24.0, 26.0, 28.0):
                    for people, le in ((0, 0.5), (4, 1.0)):
                        rs = [dd.room_day(dd.LD_AZ[az], tmax=tmax, set_c=set_c, people=people, light_equip=le, vent_n=v) for v in (0.5, 1.0, 2.0, 3.0)]
                        self.assertTrue(rising([r['peak'][0] for r in rs]), (az, tmax, set_c))
                        sens = [r['peak_s'][0] for r in rs]
                        cooler = rs[0]['t'][rs[0]['peak_s'][1]] < set_c
                        self.assertEqual(rising(sens), not cooler, (az, tmax, set_c, people, sens))
                        n_down += not rising(sens)
        self.assertGreater(n_down, 0)
        self.has('換気回数を増やすと全負荷の最大は増えるが、顕熱の最大は')
        self.has('最大の時刻の外気が設定温度より低いと、換気を増やすと減る')
        self.lacks('照明と機器・換気回数を増やすと夏の最大負荷は増え')

    def test_the_heating_design_load_grows_as_the_design_temperature_falls_and_the_gap_to_the_hourly_peak_is_the_night_ventilation(self):
        w = dd.winter_day()
        loads = [dd.heating_row(float(t))['load'] for t in range(-10, 6)]
        self.assertTrue(falling(loads))
        design = dd.heating_row(w['t_min'])['load']
        self.assertGreater(design, w['peak_w'])
        r = ld.room_day(w['t_out'], ld.T_HEAT, month=1, day=15, x_out=None)
        self.assertEqual(r['solar'][w['peak_hour']], 0.0)
        self.assertEqual(r['internal'][w['peak_hour']], 0.0)
        night = ld.heating_design(w['t_min'], ld.N_INF)
        self.assertLess(abs(night - w['peak_w']) / w['peak_w'], 0.04)
        self.assertGreater((design - night) / (design - w['peak_w']), 0.85)
        self.assertTrue(w['peak_hour'] < 6)
        self.lacks('設計負荷は、日射・内部発熱を見込まないぶん、時刻ごとの最大より大きい')
        self.has('差の大半が換気の置き方による')

    def test_simultaneity_is_below_one_exactly_when_the_peak_hours_differ(self):
        t = ld.summer_outdoor()
        for pair in ((('東', '西')), ('南', '北'), ('西', '西'), ('東', '南'), ('北', '北')):
            for kw in ({}, {'c_mass': 0.0}, {'light_equip': 3.0}):
                rooms = [ld.room_day(t, ld.T_COOL, azimuth=dd.LD_AZ[a], **kw)['load'] for a in pair]
                hours = [ld.peak(x)[1] for x in rooms]
                _, _, ratio = ld.simultaneity(rooms)
                if hours[0] == hours[1]:
                    self.assertAlmostEqual(ratio, 1.0, places=12, msg=(pair, kw))
                else:
                    self.assertLess(ratio, 1.0, (pair, kw))
        self.assertEqual(ld.simultaneity([ld.room_day(t, ld.T_COOL, azimuth=90.0)['load']] * 2)[2], 1.0)

    def test_the_warm_up_power_rises_for_a_shorter_warm_up_and_a_heavier_building_and_the_saving_falls_as_the_warm_up_gets_longer(self):
        for t_out in (-5.0, 0.0, 5.0):
            for h in (1, 2, 4, 8):
                self.assertTrue(rising([dd.warm_row(h, c, t_out)['q'] for c in (6.0e6, 12.0e6, 24.0e6)]), (t_out, h))
            for c in (6.0e6, 12.0e6, 24.0e6):
                self.assertTrue(falling([dd.warm_row(h, c, t_out)['q'] for h in (1, 2, 4, 8)]), (t_out, c))
                saving = [dd.warm_row(h, c, t_out)['saving'] for h in (1, 2, 4, 8)]
                self.assertTrue(all(s > 0 for s in saving))
                self.assertTrue(falling(saving), (t_out, c, saving))
        self.has('予熱は短いほど出力が大きく、節約も増える（長いほど減る）')
        self.lacks('予熱は短いほど出力が大きく、節約は減る。')


class ComfortClaims(Base):
    def setUp(self):
        self.text = note('dd_hvac_comfort.py')

    def test_the_operative_temperature_rises_with_the_distance_from_the_window_and_stays_below_the_air(self):
        ds = [0.5 * k for k in range(1, 10)]
        for win in ('single', 'u2'):
            for wd in (2.0, 4.0, 8.0):
                for ta, to in ((18.0, -10.0), (22.0, 0.0), (26.0, 10.0)):
                    rows = [cf.person_case(d, win, wd, ta, to) for d in ds]
                    self.assertTrue(rising([r['top_view'] for r in rows]), (win, wd, ta, to))
                    self.assertTrue(rising([r['mrt_view'] for r in rows]))
                    self.assertTrue(all(r['top_view'] < ta for r in rows))

    def test_view_factor_weights_are_lower_near_the_window_and_higher_far_and_the_sign_changes_before_the_window_weights_cross(self):
        ds = [0.5 * k for k in range(1, 10)]
        for win in ('single', 'u2'):
            for wd in (2.0, 4.0, 8.0):
                diff = [cf.person_case(d, win, wd)['top_view'] - cf.person_case(d, win, wd)['top_area'] for d in ds]
                self.assertLess(diff[1], 0.0)
                self.assertGreater(diff[-1], 0.0)
                self.assertTrue(all(a < 0 for a in diff[:3]) and all(a > 0 for a in diff[-3:]))
                cross = cf.crossing_distance(wd)
                sign_change = self.sign_change(win, wd)
                self.assertLess(sign_change, cross, (win, wd))
        self.assertGreater(cf.crossing_distance(2.0), cf.crossing_distance(8.0))
        # 原因: 窓の脇の壁も冷たい。その壁を空気温度にすると、符号が変わる距離は窓の重みが入れ替わる距離と一致する
        orig = cf.surface_temps

        def patched(t_air_k, t_out_k, window='single', width=4.0):
            s = orig(t_air_k, t_out_k, window, width)
            s['wall_rest'] = t_air_k
            return s
        cf.surface_temps = patched
        try:
            for wd in (2.0, 4.0, 8.0):
                self.assertAlmostEqual(self.sign_change('single', wd), cf.crossing_distance(wd), places=4)
        finally:
            cf.surface_temps = orig
        self.has('窓の重みが入れ替わる距離 m')
        self.has('作用温度の差の符号が変わる距離は、窓の脇の壁も冷たいため')

    @staticmethod
    def sign_change(win, wd):
        lo, hi = 0.5, 4.5
        for _ in range(60):
            m = 0.5 * (lo + hi)
            r = cf.person_case(m, win, wd)
            if r['top_view'] - r['top_area'] < 0:
                lo = m
            else:
                hi = m
        return 0.5 * (lo + hi)

    def test_the_window_with_the_smaller_u_value_lowers_the_operative_temperature_less_and_the_wall_beside_it_is_a_little_cold(self):
        for wd in (2.0, 4.0, 8.0):
            for ta, to in ((18.0, -10.0), (22.0, 0.0), (26.0, 10.0)):
                for d in (0.5, 2.0, 4.5):
                    a = ta - cf.person_case(d, 'single', wd, ta, to)['top_view']
                    b = ta - cf.person_case(d, 'u2', wd, ta, to)['top_view']
                    self.assertTrue(a > b > 0, (wd, ta, to, d))
        s = cf.surface_temps(22.0 + T0, T0, 'single')
        self.assertTrue(0.5 < 22.0 + T0 - s['wall_rest'] < 3.0)
        self.assertGreater(22.0 + T0 - s['window'], 5.0 * (22.0 + T0 - s['wall_rest']))
        self.has('窓の脇の壁は断熱壁なので室温より少し低く、ほかの面は室温')
        self.lacks('部屋の他の面は室温に近く、窓の面だけが外気に引かれる')

    def test_the_air_weight_rises_with_hc_is_half_at_hr_and_rises_with_air_speed(self):
        hcs = [1.0 + 0.5 * k for k in range(29)]
        self.assertTrue(rising([dd.weight_row(h)['w'] for h in hcs]))
        r = dd.weight_row(cf.h_r())
        self.assertAlmostEqual(r['w'], 0.5, places=12)
        self.assertAlmostEqual(r['top'], r['simple'], places=9)
        self.assertNotAlmostEqual(dd.weight_row(3.0)['top'], dd.weight_row(3.0)['simple'], places=2)
        self.assertTrue(rising([dd.speed_row(0.01 * k)['w'] for k in range(1, 100)]))

    def test_heating_the_surfaces_costs_more_with_little_ventilation_and_less_with_much_for_either_radiant_share(self):
        for f in (0.5, 1.0):
            for top, to in ((18.0, -10.0), (20.0, 0.0), (24.0, 10.0)):
                q = [dd.heat_row(0.2 + 0.2 * k, f, top, to)['q_change'] for k in range(15)]
                self.assertGreater(q[0], 0.0)
                self.assertLess(q[-1], 0.0)
                self.assertTrue(falling(q))
            be = cf.breakeven_ach(f)
            self.assertTrue(0.2 < be < 3.0, be)


if __name__ == '__main__':
    unittest.main()
