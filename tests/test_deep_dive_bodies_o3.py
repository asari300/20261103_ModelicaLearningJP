"""最適化の掘り下げ資料 L3（12 ページ）の本文の説明を、書き手と別に確かめた監査（S206、記号 o3）が再現した誤りの直し。

標準ライブラリだけ、通信しない、omc・SciPy を呼ばない。どの項目も、先に既存の記録（data/optimization-om など）か、この監査の記録
（data/deep-dive-bodies-2026-12-o3/）で事実を決め、ページの文がそれに合うことを見る（直す前はここが落ちた）。記録は
src/Python/optimization/bodies_o3.py が作る（sens128 だけ omc 1.28.0-dev.beta.2 の記録。ページが教える 1.27.2 の記録ではない）。

- L3-1: 従属するパラメータでも、束縛が変えられるパラメータを含まなければ変えられる（`g = 2e`）。「従属は変えられない」は条件つき
- L3-2: 方向微分が未実装なのは、Jacobian を書き出しても同じ。原因を「ヤコビアンが無く」にしない
- L3-3: 差分の誤差の床は許容誤差が決める。h を許容誤差より小さくしても雑音で悪化しない（丸めで悪化する）。omc 1.28 では g の感度の値が 0
- L3-5: 旧い手引きの URL は、このページの出典には使わないが、L3-3 は比べるために引く
- L3-6: 「同じ設定の成功率は自作に近い」は、200 回の予算では約 2.2 標準誤差の差
- L3-7: perturbParameters が差分かは、読んだ文書にない
- L3-9: 世代ごとの置き換えが悪いのは 1000 通りの種でも向きは同じで、約 1 割（50 通りの 3 割は大きく出た）。評価 60 回の入れ替わりは種の少なさ。
  個体数 12 が 4 で割り切れるのは 2.6 倍止まりの原因ではない。最初の池だけが遅い。Nelder–Mead 法の最初の単体は同時に出せる
- L3-15: 既定の許容誤差で止めた Nelder–Mead 法の例外は far の開始にもある。SciPy は使い捨ての venv に入れた
- 字数: 12 ページとも 4000 字以内（prose_chars）。4000 字だった L3-1・3999 字だった L3-15 は増やさない
"""
import csv
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/optimization', 'tests'):
    sys.path.insert(0, str(ROOT / sub))

from test_deep_dive_shape import prose_chars  # noqa: E402

DATA = ROOT / 'data/deep-dive-bodies-2026-12-o3'
BOOK = ROOT / 'book/deep-dive/optimization'

# 直す前の prose_chars（main 30d8695）。参考（報告の前→後の比較用）
BEFORE = {'l3-1-omc-override-sweep': 4000, 'l3-2-fmi-flags': 3858, 'l3-3-omc-forward-sensitivity': 3918, 'l3-4-omc-optimize': 3996,
          'l3-5-om-tools': 3074, 'l3-6-py-libs': 3758, 'l3-7-commercial': 2869, 'l3-8-boptest-genopt': 2729, 'l3-9-parallel': 3618,
          'l3-10-commercial-more': 3015, 'l3-11-ad-fmi3': 3941, 'l3-15-libs-run': 3999}


def text(path):
    return Path(path).read_text(encoding='utf-8')


def page(name):
    return text(BOOK / f'{name}.md')


def rows(rel, base=DATA):
    with (Path(base) / rel).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def data_rows(rel):
    return rows(rel, ROOT / 'data')


def line_with(body, needle):
    found = [ln for ln in body.splitlines() if needle in ln]
    assert found, f'行が無い: {needle}'
    return found[0]


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:70]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:70]}')


class L3_1(T):
    def test_a_dependent_parameter_can_be_overridden_when_its_binding_has_nothing_changeable(self):
        probe = {x['case']: x for x in data_rows('optimization-om/override_probe.csv')}
        self.assertEqual((probe['g']['y_g'], probe['g']['warnings']), ('1', ''))     # g = 2e is dependent, and -override=g=1 took effect (1.27.2)
        omap = {x['name']: x for x in data_rows('open-causes-2026-12b/override_map.csv')}    # omc 1.28.0-dev.beta.2
        self.assertEqual([omap[k]['changed'] for k in ('p1', 'p2', 'p3', 'p9', 'p10', 'p11')], ['yes'] * 6)
        self.assertEqual([omap[k]['changed'] for k in ('p4', 'p5', 'p8', 'p12')], ['no'] * 4)
        body = page('l3-1-omc-override-sweep')
        self.assertNotIn('従属するパラメータを直接指定する: 変えられない', body)
        self.assertIn('束縛に変えられるパラメータ（`b = 3a` の `a`）を含むと変えられない', line_with(body, '従属するパラメータを直接指定する'))


class L3_2(T):
    def test_the_stub_is_there_with_or_without_the_dynamic_jacobian(self):
        r = rows('open-causes-2026-12b/fmu_directional.csv', ROOT / 'data')
        self.assertEqual(len(r), 8)
        self.assertEqual({x['options'] for x in r}, {'(default)', '--generateDynamicJacobian=symbolic'})
        self.assertTrue(all((x['provides_directional_derivative'], x['stub_text_in_binary']) == ('false', 'yes') for x in r))
        body = page('l3-2-fmi-flags')
        para = line_with(body, '--generateDynamicJacobian=symbolic')
        self.assertNotIn('書き出した FMU にヤコビアンが無く', para)
        self.assertIn('方向微分の関数は未実装で', para)
        self.assertIn('この指定の有無によらず', para)


class L3_3(T):
    def test_the_error_floor_is_the_tolerance_and_not_noise_growing_as_h_shrinks(self):
        r = {(x['tolerance'], x['parameter'], x['h']): float(x['rel_error_page']) for x in rows('fd_floor.csv')}
        for p in ('G', 'C'):
            # tolerance 1e-6: h = 1e-8 is far below the tolerance, yet the error is the same as at h = 1e-3 (a floor, not a 1/h noise)
            self.assertLess(abs(r[('1e-6', p, '1e-08')] / r[('1e-6', p, '0.001')] - 1.0), 0.1)
        est = {(x['tolerance'], x['parameter'], x['h']): float(x['roundoff_estimate']) for x in rows('fd_floor.csv')}
        # tolerance 1e-10, h = 1e-8: the rise is of the order of the round-off estimate eps |T| / (h |S|)
        for p in ('G', 'C'):
            self.assertLess(abs(math.log10(r[('1e-10', p, '1e-08')] / est[('1e-10', p, '1e-08')])), 0.3)
        # while at tolerance 1e-6 the same estimate is 100 times too small to be the floor
        self.assertGreater(r[('1e-6', 'G', '1e-08')] / est[('1e-6', 'G', '1e-08')], 100)
        body = page('l3-3-omc-forward-sensitivity')
        self.assertNotIn('積分の許容誤差より小さな', body)
        self.assertIn('下げ止まりの床は積分の許容誤差で決まる', line_with(body, '実務の指針'))
        self.assertIn('見積もり 8e-8', line_with(body, '実務の指針'))
        self.assertIn('差分の誤差も下がり続けると考える', body)

    def test_in_omc_128_the_sensitivities_of_g_are_all_zero(self):
        r = rows('sens_overrideprobe_omc128.csv')
        self.assertTrue(all(x['omc'].startswith('v1.28.0-dev') for x in r))
        by = {(x['parameter'], x['output']): float(x['last_value']) for x in r}
        self.assertAlmostEqual(by[('a', 'y_a')], 1.0, places=6)
        self.assertAlmostEqual(by[('a', 'y_b')], 3.0, places=6)
        self.assertEqual([by[k] for k in by if k[0] == 'g'], [0.0] * 9)
        para = line_with(page('l3-3-omc-forward-sensitivity'), '感度が付くパラメータは')
        self.assertIn('omc 1.28.0-dev.beta.2', para)
        self.assertIn('`g` の感度の値はすべて 0', para)
        self.assertIn('【未確認】', para)


class L3_5(T):
    def test_the_old_guide_is_not_a_source_of_this_page_but_l3_3_cites_it(self):
        self.assertIn('[331]', page('l3-3-omc-forward-sensitivity'))
        para = line_with(page('l3-5-om-tools'), '旧い手引きの URL')
        self.assertNotIn('このため、旧い手引きの URL（OpenModelica-doc の元）は出典に使いませんでした', para)
        self.assertIn('このページの出典には', para)
        self.assertIn('L3-3', para)


class L3_6(T):
    def test_the_matched_de_is_close_only_at_the_larger_budgets(self):
        r = {int(x['solver'].rsplit(' ', 1)[1]): x for x in data_rows('optimization-libs-run/global_2d.csv') if x['solver'].startswith('differential_evolution rand1bin')}
        n = 200.0
        z = {}
        for b, x in r.items():
            sp, own = float(x['success_percent']) / 100, float(x['own_success_percent']) / 100
            se = math.sqrt(sp * (1 - sp) / n + own * (1 - own) / n)
            z[b] = (sp - own) / se
        self.assertGreater(z[200], 2.0)                                              # 11.5 % against 5.5 %: about 2.2 standard errors
        self.assertLess(abs(z[500]), 1.5)
        self.assertLess(abs(z[1000]), 1.7)
        cell = line_with(page('l3-6-py-libs'), '`globalopt.py` の `differential_evolution`')
        self.assertNotIn('同じ設定の成功率は自作に近い（', cell)
        self.assertIn('差は約 2.2 標準誤差', cell)


class L3_7(T):
    def test_perturb_parameters_is_not_called_a_difference(self):
        row = line_with(page('l3-7-commercial'), '`perturbParameters`、`SystemModelSimulateSensitivity`')
        self.assertNotIn('摂動は差分', row)
        self.assertIn('差分かは読んだ文書にない', row)


class L3_9(T):
    def test_deferred_is_worse_at_every_budget_with_1000_paired_seeds(self):
        r = rows('de_deferred_1000seeds.csv')
        self.assertEqual([x['evals'] for x in r], ['60', '108', '156', '252', '492'])
        for x in r:
            self.assertGreater(int(x['deferred_losses']), int(x['deferred_wins']))
            self.assertLess(float(x['sign_test_p']), 0.05)
            self.assertGreater(float(x['median_deferred']), float(x['median_immediate']))
        by = {x['evals']: x for x in r}
        ratio = float(by['252']['median_deferred']) / float(by['252']['median_immediate'])
        self.assertTrue(1.05 < ratio < 1.2, ratio)                                  # about 1.1, not the 50 seeds' 1.36
        self.assertEqual((by['60']['median_deferred'], by['60']['median_immediate']), ('5.7510', '5.2046'))
        body = page('l3-9-parallel')
        para = line_with(body, 'Rastrigin では、評価の回数を同じにすると')
        self.assertIn('この 50 通りでは世代ごとの置き換えが 3 割ほど悪く', para)
        self.assertIn('種を 1000 通りにすると', para)
        self.assertIn('5.75 対 5.20', para)
        self.assertIn('約 1 割', para)

    def test_the_waiting_count_and_the_shortfall_of_the_pool(self):
        waits = math.ceil(12 / 4) * 11
        self.assertEqual((waits, 132 / waits), (33, 4.0))                           # pop 12 over P = 4 has no fraction: ideal 4 times
        body = page('l3-9-parallel')
        self.assertNotIn('世代内の個体数 12 が 4 で割り切れて 3 回待つ（理想は 4 倍）ことと', body)
        self.assertIn('端数は原因ではありません', line_with(body, '2.6 倍止まり'))
        self.assertIn('（10 世代なら、初期集団を含めて 11 回）', body)
        self.assertIn('`P` が個体数 12 を割り切らないとき', line_with(body, '4 並列で 4 倍にならない'))

    def test_only_the_first_pool_of_a_process_is_slow(self):
        r = rows('pool_first_start.csv')
        first, later = float(r[0]['pool_start_ms']), [float(x['pool_start_ms']) for x in r[1:]]
        self.assertGreater(first, 5 * max(later))                                   # one record on a loaded machine; the page quotes no times of it
        self.assertTrue(all(x['same_result'] == 'True' for x in r))
        para = line_with(page('l3-9-parallel'), '池を作る時間')
        self.assertIn('その行の 2 並列は、この最初の池を含むため遅く出ます', para)

    def test_nelder_mead_can_evaluate_its_first_simplex_together(self):
        row = line_with(page('l3-9-parallel'), '| Nelder–Mead 法 |')
        self.assertIn('最初の単体', row)

    def test_the_fmu_sentence_matches_what_l3_2_shows(self):
        l32 = page('l3-2-fmi-flags')
        self.assertIn('| 3 つの別プロセス |', l32)
        self.assertIn('| 同じプロセスの 2 インスタンスを交互に（G = 10・40） |', l32)
        body = page('l3-9-parallel')
        self.assertNotIn('この教材で動かした FMU は 1 プロセスで 1 回の実行です', body)
        para = line_with(body, '複数のプロセスで並列に動かした時間')
        self.assertIn('2 インスタンス', para)
        self.assertIn('別プロセス', para)


class L3_15(T):
    def test_the_runs_that_did_not_reach_the_common_solution(self):
        off = [(x['call'], x['coordinates'], x['start']) for x in data_rows('optimization-libs-run/ident_runs.csv')
               if abs(float(x['G_w_per_k']) - 100.9607) > 1e-4]
        self.assertEqual(sorted(off), [('BFGS (jac=None)', 'raw', 'near'), ('Nelder-Mead (defaults)', 'log', 'far'), ('Nelder-Mead (defaults)', 'log', 'near')])
        body = page('l3-15-libs-run')
        para = line_with(body, '収束した行は、どれも')
        for v in ('100.9632', '986839.7', '100.9579', '986895.6'):
            self.assertIn(v, para)

    def test_scipy_was_installed_in_the_throwaway_venv(self):
        self.assertIn('scipy', [x['package'] for x in data_rows('optimization-libs-run/install.csv')])
        self.assertNotIn('SciPy は入れていない', page('l3-15-libs-run'))


class Chars(T):
    def test_prose_chars_do_not_grow_past_the_limits(self):
        for name, before in BEFORE.items():
            n = prose_chars(page(name))
            self.assertLessEqual(n, 4000, f'{name}: {n}')
            if before >= 3999:
                self.assertLessEqual(n, before, f'{name}: {n} > {before}')


class Records(T):
    def test_the_records_are_tracked_files_of_the_directory(self):
        names = {p.name for p in DATA.iterdir()}
        for n in ('de_deferred_1000seeds.csv', 'fd_floor.csv', 'pool_first_start.csv', 'sens_overrideprobe_omc128.csv', 'provenance.json'):
            self.assertIn(n, names)
        self.assertTrue(all(not n.endswith('.log') for n in names))


if __name__ == '__main__':
    unittest.main()
