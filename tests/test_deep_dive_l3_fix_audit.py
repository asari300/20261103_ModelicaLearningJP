"""掘り下げ資料 L3 の本文の直し 38 件（S205 solvers 23 件、S206 optimization 15 件）を、書き手と別の書き方で確かめ直した監査（S209）の試験。
標準ライブラリだけ、通信しない、omc・FMPy・Rumoca を呼ばない（omc の記録は CSV を読むだけ）。対照の実験は src/Python/solvers/audit_l3.py と
src/Python/optimization/audit_l3.py、記録は data/deep-dive-l3-fix-audit-2026-12/。

- L3-10: 「実際の限界は Euler が 91 歩、RK4 が 67 歩」の「安定」は 1e6 を超えない（発散しない）ことだった。30 s まで進めると、Euler の 91〜94 歩は振動が残り、
  RK4 の 67 歩は別の固定点に止まる。定常解に落ち着くのは 95 歩・68 歩で、定常解のまわりの最大の固有値から出る限界と合う（直す前はページがこれを書いていなかった）
- L3-1: 「同じ誤差での評価回数は dassl が最少」は線の補間で、誤差 1e-5〜1e-8 の範囲の話。「目標以下で最小の回数」で読むと 1e-4・1e-6 では gbode が並ぶ（範囲を足した）
- L3-4: 「上の表」は、直後の表を指すので「下の表」
- L3-9: 「約 1 割」は 60〜252 回。492 回は 4 割（別の種でも 3 割以上）
- 確かめて合っていたもの: L3-7 の Jacobi 型 1 次外挿の限界は比 1〜100 で単調に広がる（別の導出）、L3-3 の差分の床は許容誤差で決まる（別の積分器で 5 つの許容誤差）、
  L3-9 の世代ごと置き換えは 1000 通りの別の種でも悪い
"""
import csv
import json
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/solvers', 'tests'):                                                           # 最適化側の同名の audit_l3.py は、パスから読む
    sys.path.insert(0, str(ROOT / sub))
import audit_l3 as al3  # noqa: E402  (solvers)
from test_deep_dive_shape import prose_chars  # noqa: E402

DATA = ROOT / 'data/deep-dive-l3-fix-audit-2026-12'
SOLV = ROOT / 'book/deep-dive/solvers'
OPT = ROOT / 'book/deep-dive/optimization'


def rows(name):
    with (DATA / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def text(path):
    return path.read_text(encoding='utf-8')


class T(unittest.TestCase):
    def need(self, phrase, body):
        self.assertTrue(phrase in body, f'無い: {phrase[:80]}')

    def gone(self, phrase, body):
        self.assertTrue(phrase not in body, f'残っている: {phrase[:80]}')


class Fixed(T):
    def test_edge_of_the_chain_is_where_it_settles_not_where_it_stops_blowing_up(self):
        star = al3.steady()
        ref1 = al3.reference_at_1()
        rho = al3.steady_rho(star)
        self.assertAlmostEqual(rho, 189.29, places=1)
        self.assertEqual((int(rho / 2) + 1, int(rho / al3.RK4_REAL_LIMIT) + 1), (95, 68))            # 2/rho と 2.7853/rho から出る歩数
        self.assertGreater(rho, 175.4)                                                              # u = 0 の線形部分より大きい
        rec = {(r['method'], int(r['steps'])): r for r in rows('settle_edge.csv')}
        for method, steps in (('euler', 90), ('euler', 91), ('euler', 94), ('euler', 95), ('rk4', 66), ('rk4', 67), ('rk4', 68)):
            blown, u1, uend, last = al3.run_to(method, steps, 30.0)
            r = rec[(method, steps)]
            self.assertEqual('yes' if blown else 'no', r['blown_up'], (method, steps))
            if not blown:
                diff = max(abs(a - b) for a, b in zip(uend, star))
                self.assertEqual(f'{diff:.4g}', r['max_diff_to_steady_at_30s'], (method, steps))
                self.assertEqual('yes' if diff < 1e-3 else 'no', r['settled'], (method, steps))
        self.assertEqual({k: v['settled'] for k, v in rec.items() if v['blown_up'] == 'no' and k[1] in (91, 92, 93, 94, 67)}, {k: 'no' for k in rec if k[1] in (91, 92, 93, 94, 67) and rec[k]['blown_up'] == 'no'})
        for steps in (91, 92, 93, 94):
            self.assertGreater(float(rec[('euler', steps)]['last_step_change_at_30s']), 0.2 - 1e-9 if steps == 94 else 0.3)   # 1 歩ごとの振動が 0.2〜0.6 残る
        self.assertAlmostEqual(float(rec[('rk4', 67)]['max_diff_to_steady_at_30s']), 0.15, delta=0.01)                       # 別の固定点に止まる
        self.assertEqual(al3.first_settled('euler', star, 90), 95)
        self.assertEqual(al3.first_settled('rk4', star, 63), 68)
        # 費用の比（演算の数は歩数 × 1 歩の演算）と、落ち着く限界の最大誤差（t = 1）
        self.assertEqual((f"{95 * 60 / 3120:.2f}", f"{68 * 240 / 3120:.1f}", f"{91 * 60 / 3120:.2f}", f"{67 * 240 / 3120:.1f}"), ('1.83', '5.2', '1.75', '5.2'))
        self.assertEqual((rec[('euler', 95)]['max_error_at_1s'][:5], rec[('rk4', 68)]['max_error_at_1s'][:5]), ('0.003', '0.003'))

    def test_the_page_and_the_answer_say_so(self):
        body = text(SOLV / 'l3-10-fixed-realtime.md')
        for phrase in ('発散しない最小の歩数は Euler が 91 歩（0.0110 s）、RK4 が 67 歩（0.0149 s）', 'Euler の 91〜94 歩は 1 歩ごとに 0.2〜0.6 振動し続け',
                       'RK4 の 67 歩は定常解と 0.15 ずれた値に止まります', '定常解に落ち着くのは Euler が 95 歩（0.0105 s）、RK4 が 68 歩（0.0147 s）から',
                       '-189.3', '落ち着く限界の Euler の 95 歩は 5700 演算で 1.83 倍、RK4 の 68 歩は 16320 演算で 5.2 倍'):
            self.need(phrase, body)
        self.gone('実際の限界は', body)
        ans = text(SOLV / 'exercises/l3.md')
        self.need('発散しないのは Euler が 91 歩（0.0110 s）、RK4 が 67 歩（0.0149 s）から。ただし定常解に落ち着くのは Euler が 95 歩（0.0105 s）、RK4 が 68 歩（0.0147 s）から', ans)
        self.gone('実際に安定になるのは', ans)


class Cosim(T):
    def test_jacobi_linear_limit_widens_with_the_ratio_by_another_derivation(self):
        rec = [(float(r['C2_over_C1']), r['lam_H_limit_or_none_up_to_40']) for r in rows('jacobi_linear_limits.csv')]
        found = [(r, float(x)) for r, x in rec if x]
        self.assertEqual([x for _, x in found], sorted(x for _, x in found))                         # 比 1〜100 で単調に増える
        self.assertEqual(sum(1 for _, x in rec if not x), 3)                                          # 150 以上は 40 まで限界なし
        self.assertTrue(all(abs(x - 2.0) < 0.05 for r, x in found if r == 1.0))
        by = dict(found)
        self.assertAlmostEqual(by[50.0], 17.38, delta=0.03)                                           # ページの「50 で 17.4」
        for ratio in (4.0, 16.0, 50.0, 100.0):
            edge = by[ratio]
            self.assertLess(al3.jacobi_linear_rho(edge - 0.04, ratio), 1 + 1e-7, ratio)               # 限界の手前は安定
            self.assertGreaterEqual(al3.jacobi_linear_rho(edge, ratio), 1 + 1e-7, ratio)

    def test_the_cited_order_advice_is_not_what_this_system_shows(self):
        rec = rows('gs_order_accuracy.csv')
        self.assertEqual([tuple(r[k] for k in ('scheme', 'communication_steps', 'max_error_small_part_first', 'max_error_large_part_first', 'ratio_large_over_small'))
                          for r in rec], [tuple(str(v) for v in r) for r in al3.order_rows()])
        ratios = [float(r['ratio_large_over_small']) for r in rec]
        self.assertTrue(all(1.0 < x < 1.11 for x in ratios))                                          # 大きい部品を先にすると 1〜10% 大きい誤差（H が小さいほど差は消える）
        body = text(SOLV / 'l3-7-master-algorithm.md')
        self.need('質量の大きい部品を先。この系の誤差は小さい部品が先で 1〜10% 小さい', body)
        self.need('（標準ライブラリの Python）', body)

    def test_page_range_of_the_table_is_ratio_up_to_100_with_no_limit_below_20(self):
        by = {float(r['C2_over_C1']): r['lam_H_limit_or_none_up_to_40'] for r in rows('jacobi_linear_limits.csv')}
        self.assertGreater(float(by[100.0]), 20)                                                      # 表の「20 まで限界なし」と矛盾しない


class WorkAtError(T):
    def test_staircase_reading_ties_dassl_and_gbode_at_coarse_errors(self):
        rec = {r['max_error_target']: r for r in rows('work_staircase.csv')}
        for r in al3.staircase_rows():
            keys = ('max_error_target', 'f_dassl', 'f_gbode', 'f_cvode', 'gbode_over_dassl', 'cvode_over_dassl')
            self.assertEqual(tuple(str(v) for v in r[1:]), tuple(rec[r[1]][k] for k in keys))
        self.assertLess(float(rec['1e-06']['gbode_over_dassl']), 1.0)                                # 1e-6 では gbode が dassl より少ない
        self.assertLess(float(rec['0.0001']['gbode_over_dassl']), 1.0)
        self.assertGreater(float(rec['1e-08']['gbode_over_dassl']), 2.0)
        body = text(SOLV / 'l3-1-openmodelica-solvers.md')
        self.need('図で誤差 1e-5〜1e-8 を比べると評価回数は `dassl` が最少、`gbode` が 1.1〜2.1 倍、`cvode` が 1.8〜3.4 倍です', body)
        self.gone('図で同じ誤差を比べると', body)
        self.need('数え方の違いと読めます', body)
        self.need('`-jacobian` を渡したのは `dassl` だけです', body)
        self.gone('だけに効きます', body)
        self.need('差の主因が切替の位置と読めます', body)


class Rumoca(T):
    def test_dt_table_is_below_the_sentence(self):
        body = text(SOLV / 'l3-4-rumoca-solvers.md')
        i = body.index('後退 Euler の再計算は、下の表の記録に一致しました')
        self.assertIn('| 出力間隔 `--dt` |', body[i:])                                                # 指す表は文のあとにある
        self.gone('上の表の記録に一致', body)


class Floor(T):
    def test_the_floor_follows_the_tolerance_with_another_integrator(self):
        rec = {(r['tolerance'], r['h']): float(r['rel_error_G']) for r in rows('fd_floor_dopri.csv')}
        self.assertEqual({k: f'{v:.3g}' for k, v in rec.items()}, {(t, h): e for t, h, e in al3.fd_floor_rows()})
        floor = [rec[(t, '1e-05')] for t in ('0.0001', '1e-06', '1e-08')]                           # 1e-10 以下は丸めの床（h = 1e-5 で 5e-10）に当たる
        for a, b in zip(floor, floor[1:]):
            self.assertGreater(a / b, 5)                                                              # 許容誤差を 100 分の 1 にするたびに床が 5 倍以上下がる
        self.assertLess(floor[0], 1e-4)
        self.assertLess(floor[0] / rec[('0.0001', '0.001')], 1.1)                                     # 1e-4 の床は h を 3 桁変えても動かない
        # この積分器では、許容誤差 1e-8 の h = 1e-8 の悪化は丸めの見積もり（8e-8）より 85 倍大きい（刻み選びの不連続）。omc の 1e-10 の悪化は見積もりと同じ桁（S206）
        self.assertGreater(rec[("1e-08", "1e-08")], 50 * 8.1e-8)


class De(T):
    def test_deferred_is_worse_with_other_seeds_and_the_page_says_where(self):
        rec = {r['evals']: r for r in rows('de_independent_1000seeds.csv')}
        self.assertEqual(sorted(rec, key=int), ['60', '108', '156', '252', '492'])
        for r in rec.values():
            self.assertGreater(float(r['median_ratio']), 1.0)
            self.assertLess(float(r['sign_test_p']), 0.01)
        self.assertTrue(1.05 < float(rec['252']['median_ratio']) < 1.25)                              # 約 1 割
        self.assertGreater(float(rec['492']['median_ratio']), 1.25)                                   # 492 回は 3 割以上
        self.assertLess(float(rec['492']['mean_deferred']), float(rec['492']['mean_immediate']))      # 平均は逆（ページは中央値と限った）
        self.assertGreater(float(rec['60']['share_of_50seed_subsets_deferred_better']), 0.1)          # 50 通りなら順が入れ替わることは珍しくない
        self.assertLess(float(rec['252']['share_of_50seed_subsets_ratio_at_least_1.28']), 0.3)        # 3 割は 50 通りで大きく出た値
        spec = importlib.util.spec_from_file_location('opt_audit_l3', ROOT / 'src/Python/optimization/audit_l3.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for gens, evals in ((4, '60'), (20, '252')):
            md, mi = mod.prefix_medians(gens)
            self.assertEqual((f'{md:.4f}', f'{mi:.4f}'), (rec[evals]['median_deferred_first100'], rec[evals]['median_immediate_first100']))
        para = next(line for line in text(OPT / 'l3-9-parallel.md').splitlines() if line.startswith('Rastrigin では、評価の回数を同じにすると'))
        self.need('252 回は 1.21 対 1.07 で約 1 割、492 回は 0.066 対 0.047 で 4 割）。表の 3 割は 50 通りで大きく出た値', para)


class Sens(T):
    def test_omc_128_puts_sensitivities_of_later_parameters_under_other_names(self):
        r = rows('sens_variants_omc128.csv')
        self.assertTrue(all(x['omc'].startswith('v1.28.0-dev') for x in r))
        by = {(x['variant'], x['parameter'], x['output']): float(x['last_value']) for x in r}
        for v in ('with_g_p14', 'with_g_p15'):
            self.assertAlmostEqual(by[(v, 'a', 'y_a')], 1.0, places=6)
            self.assertAlmostEqual(by[(v, 'a', 'y_q')], 2.0, places=6)
            self.assertEqual([val for (vv, p, o), val in by.items() if vv == v and p == 'g'], [0.0] * 5)    # g の感度はすべて 0（S206 と同じ）
            self.assertAlmostEqual(by[(v, 'p', 'y_g')], 1.0, places=6)                                    # p の感度が y_p でなく y_g に出る
            self.assertEqual(by[(v, 'p', 'y_p')], 0.0)
        self.assertAlmostEqual(by[('no_g_p15', 'a', 'y_a')], 1.0, places=6)
        self.assertEqual(by[('no_g_p15', 'p', 'y_p')], 0.0)                                              # g を消しても p の感度は 0（y_p = p t なので本当は 1）


class Shape(T):
    def test_char_limits_line_counts_and_tracked_records(self):
        for page, lines in ((SOLV / 'l3-7-master-algorithm.md', 138), (SOLV / 'l3-1-openmodelica-solvers.md', 210), (SOLV / 'l3-4-rumoca-solvers.md', 152), (SOLV / 'l3-10-fixed-realtime.md', 90),
                            (OPT / 'l3-9-parallel.md', 117)):
            self.assertLessEqual(prose_chars(text(page)), 4000, page.name)
            self.assertEqual(text(page).count('\n'), lines, page.name)                                 # impact.csv が行番号を指す
        listed = subprocess.run(['git', 'ls-files', str(DATA)], capture_output=True, text=True, cwd=ROOT).stdout.split()
        names = {Path(p).name for p in listed}
        if listed:                                                                                     # git の外（配布物など）では確かめない
            for name in ('settle_edge.csv', 'steady_rho.csv', 'jacobi_linear_limits.csv', 'work_staircase.csv', 'fd_floor_dopri.csv',
                         'de_independent_1000seeds.csv', 'sens_variants_omc128.csv', 'provenance.json'):
                self.assertIn(name, names)
        self.assertEqual(json.loads(text(DATA / 'provenance.json'))['session'], 'S209')


if __name__ == '__main__':
    unittest.main()
