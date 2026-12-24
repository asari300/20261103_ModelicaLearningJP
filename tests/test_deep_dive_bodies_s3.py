"""ソルバーの掘り下げ資料 L3（l3-1〜l3-12）の本文の説明を、書き手と別に確かめた監査（S205）が再現した誤りの直し。
標準ライブラリだけ、通信しない、omc・FMPy・Rumoca を呼ばない。どの項目も、先に再計算・記録・コードの挙動で事実を決め、ページの文がそれに合うことを見る
（直す前はここが落ちた）。対照の実験は src/Python/solvers/bodies_s3.py、記録は data/deep-dive-bodies-2026-12-s3/（`python3 src/Python/solvers/bodies_s3.py` で作り直す）。

- 1: L3-1 「100 分の 1 で歩数 1.7〜2 倍」は表の 3 組だけ。cvode と dassl の大小は許容誤差で入れ替わる。f の数え方が旗で違う。
     `-cvode*` は 1.28.0-dev.beta.2 では指定どおり。同じ誤差での評価回数は dassl が最少で、cvode も図にある
- 2: L3-2 固定刻みは 6 つでなく 8 つ。MapleSim の可変刻みの名前は共通の表にない
- 3: L3-3 RK23・ode3（Bogacki–Shampine）は未実装。最初の刻みは呼び出し側が与える
- 4: L3-4 片方だけの許容誤差は rtol だけでは下がらない。velimplicit の RoomControl は約 180 秒。【未確認】の古い項目
- 5: L3-5 巻き戻しのない可変刻みはありうる（canHandleVariableCommunicationStepSize は true）
- 6: L3-6 FMPy の再初期化は状態か公称値が変わるときだけ。CVode の許容誤差は 2 点だけ
- 7: L3-7 Gauss–Seidel 型の限界は順序で変わらず、比 5.8 で 8 になって 4 近くへ落ちる。Jacobi 型の 1 次外挿の限界は比で広がる
- 8: L3-10 安定の限界は線形部分の限界より低く、費用の比も限界の刻みでは違う。演算にヤコビアンの成分の計算は入らない
- 9: L3-11 起動の費用は別の仕事の測定で、表の仕事では差の 6〜60 %
- 10: L3-12 3 つの文書で固定刻みを勧めるとは言えない（Amesim の文書は勧めていない）。RK2 は減衰のない振動に使えない
- 字数: 直したページは 4000 字を超えず、直す前に 3990 字以上のページは直す前を超えない。行数は変えない（impact.csv が行番号を指す）
"""
import csv
import inspect
import math
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ('src/Python/solvers', 'tests'):
    sys.path.insert(0, str(ROOT / sub))
import adaptive as ad  # noqa: E402
import bodies_s3 as bd  # noqa: E402
import fixed_rt  # noqa: E402
import rk  # noqa: E402
from test_deep_dive_shape import prose_chars  # noqa: E402

DEEP = ROOT / 'book/deep-dive/solvers'
DATA = ROOT / 'data/deep-dive-bodies-2026-12-s3'
# 直す前の字数（prose_chars）と行数
# S209: l3-1 は 3991 だったが、誤差の範囲・「と読めます」の条件を足して 4000（上限の内側）。ここから先は増やさない
BEFORE = {'l3-1-openmodelica-solvers': 4000, 'l3-2-other-tools': 3619, 'l3-3-libraries': 3173, 'l3-4-rumoca-solvers': 4000,
          'l3-5-fmu-embedded-solvers': 4000, 'l3-6-other-fmu-types': 3998, 'l3-7-master-algorithm': 4000, 'l3-8-solver-in-other-cae': 2819,
          'l3-9-borrowing-solvers': 3982, 'l3-10-fixed-realtime': 3256, 'l3-11-parallel-gpu': 3558, 'l3-12-more-tools': 3117}
LINES = {'l3-1-openmodelica-solvers': 210, 'l3-2-other-tools': 168, 'l3-3-libraries': 160, 'l3-4-rumoca-solvers': 152, 'l3-5-fmu-embedded-solvers': 141,
         'l3-6-other-fmu-types': 153, 'l3-7-master-algorithm': 138, 'l3-10-fixed-realtime': 90, 'l3-11-parallel-gpu': 105, 'l3-12-more-tools': 97}


def page(name):
    return (DEEP / f'{name}.md').read_text(encoding='utf-8')


def rows(rel):
    with (ROOT / 'data' / rel).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def need(self, phrase, body):
        self.assertTrue(phrase in body, f'無い: {phrase[:80]}')

    def gone(self, phrase, body):
        self.assertTrue(phrase not in body, f'残っている: {phrase[:80]}')


class Records(T):
    def test_records_equal_the_recomputation(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            bd.write_all(tmp)
            names = sorted(p.name for p in tmp.iterdir())
            self.assertEqual(names, sorted(p.name for p in DATA.glob('*.csv')))
            for name in names:
                self.assertEqual((tmp / name).read_text(encoding='utf-8'), (DATA / name).read_text(encoding='utf-8'), name)
        finally:
            shutil.rmtree(tmp)

    def test_provenance_is_tracked_text(self):
        text = (DATA / 'README.md').read_text(encoding='utf-8')
        for name in sorted(p.name for p in DATA.glob('*.csv')):
            self.need(name, text)


class L31(T):
    BODY = 'l3-1-openmodelica-solvers'

    def test_the_hundredfold_pairs_of_the_table_only(self):
        pairs = bd.tolerance_pairs()
        table = [p for p in pairs if (p[1], p[2]) in (('1e-4', '1e-6'), ('1e-6', '1e-8'), ('1e-8', '1e-10'))]
        self.assertEqual((f'{min(p[3] for p in table):.1f}', f'{max(p[3] for p in table):.0f}'), ('1.7', '2'))
        self.assertEqual((f'{min(p[4] for p in table):.0f}', f'{max(p[4] for p in table):.2g}'), ('35', '1.3e+02'))
        self.assertGreater(max(p[3] for p in pairs), 2.6)            # 1e-7 から 1e-9 の RC は 2.67 倍
        body = page(self.BODY)
        self.need('表の許容誤差を 100 分の 1 ずつ下げると、歩数が 1.7〜2 倍、最大誤差が 35〜130 分の 1 になります', body)
        self.gone('許容誤差を 100 分の 1 にすると、歩数が 1.7〜2 倍', body)
        self.gone('RoomControl の 1e-4・1e-6・1e-8・1e-10 の最大誤差は', body)

    def test_cvode_against_dassl_changes_order_with_the_tolerance(self):
        t = {(r['model'], r['method'], r['tolerance']): float(r['max_error']) for r in rows('solver-om/tolerance.csv')}
        larger = {tol: t[('RoomControl', 'cvode', tol)] > t[('RoomControl', 'dassl', tol)] for tol in bd.TOLS}
        self.assertEqual([tol for tol in bd.TOLS if not larger[tol]], ['1e-8', '1e-10'])
        self.assertTrue(larger['1e-9'])                              # 間の 1e-9 では逆
        for tol in ('1e-4', '1e-6', '1e-8', '1e-10'):                # gbode は表の 4 行とも最小
            self.assertEqual(min(('dassl', 'ida', 'cvode', 'gbode'), key=lambda m: t[('RoomControl', m, tol)]), 'gbode')
        body = page(self.BODY)
        self.need('`cvode` は表の 1e-4・1e-6 で大きく、1e-8・1e-10 で `dassl` より小さくなります', body)
        self.gone('`cvode` は 1e-4 で大きく、1e-8 では', body)

    def test_f_calls_of_the_jacobian_flags_are_not_one_convention(self):
        f = {r['flags']: r for r in rows('solver-om/flags.csv') if r['model'] == 'Stiff2' and r['method'] == 'dassl' and r['build'] == 'default'}
        base = f['-jacobian=coloredNumerical']
        self.assertEqual((f['-jacobian=numerical']['f_calls'], base['f_calls'], f['-jacobian=internalNumerical']['f_calls']), ('202', '202', '258'))
        self.assertEqual(int(f['-jacobian=internalNumerical']['f_calls']) - int(base['f_calls']), int(base['jac_calls']) * 2)   # 28 回 × 2 状態
        body = page(self.BODY)
        # S209: 数え方の違いは推定（omc のソースは読んでいない）なので「と読めます」を足した
        self.need('数えた f の回数が同じで、`internalNumerical`（DASSL 内部の差分）は 258 回です（差の 56 は 28 回 × 2 状態、数え方の違いと読めます）', body)
        self.gone('f の評価回数が同じで、`internalNumerical`', body)

    def test_cvode_flags_in_1_28_follow_their_names_and_the_page_says_so(self):
        d = {r['flags']: r for r in rows('omc-version-drift-2026-12/solver-om/flags.csv') if r['model'] == 'Stiff2' and r['method'] == 'cvode'}
        self.assertEqual(d['-cvodeLinearMultistepMethod=CV_ADAMS']['note'], 'cvode_lmm=CV_ADAMS')
        self.assertEqual(d['-cvodeLinearMultistepMethod=CV_BDF']['note'], 'cvode_lmm=CV_BDF')
        self.assertEqual(d['-cvodeNonlinearSolverIteration=CV_ITER_NEWTON']['steps'], d['']['steps'])
        self.assertIn('not_recommended_combination', d['-cvodeNonlinearSolverIteration=CV_ITER_FIXED_POINT']['note'])
        old = {r['flags']: r for r in rows('solver-om/flags.csv') if r['model'] == 'Stiff2' and r['method'] == 'cvode'}
        self.assertIn('CV_BDF', old['-cvodeLinearMultistepMethod=CV_ADAMS']['note'])      # 1.27.2 は逆
        body = page(self.BODY)
        self.need('1.28.0-dev.beta.2 では旗が指定どおりでした', body)
        self.gone('最新版は未確認です', body)
        self.gone('（指定と逆の方法が選ばれる）が最新版で同じか', body)
        self.need('1.27.2 は指定と逆の方法が選ばれる', body)

    def test_equal_error_work_on_stiff2_dassl_least_and_cvode_is_in_the_figure(self):
        w = bd.work_at_error()
        for e, d, g, c in w:
            self.assertTrue(d < g and d < c, e)
        self.assertEqual((f'{min(g / d for e, d, g, c in w):.1f}', f'{max(g / d for e, d, g, c in w):.1f}'), ('1.1', '2.1'))
        self.assertEqual((f'{min(c / d for e, d, g, c in w):.1f}', f'{max(c / d for e, d, g, c in w):.1f}'), ('1.8', '3.4'))
        body = page(self.BODY)
        self.need('評価回数は `dassl` が最少、`gbode` が 1.1〜2.1 倍、`cvode` が 1.8〜3.4 倍です', body)
        self.gone('他は未調査です', body)
        self.assertIn("'cvode'", (ROOT / 'src/Python/figures/fig_solver_om.py').read_text(encoding='utf-8'))   # 図に cvode の線がある
        for text in ((ROOT / 'src/Python/figures/fig_solver_om.py').read_text(encoding='utf-8'),
                     (ROOT / 'data/solver-om/tolerance_work_precision.svg').read_text(encoding='utf-8')):
            self.gone('gbode reaches a given error with the fewest evaluations here', text)
            self.need('dassl needs the fewest evaluations', text)


class L32(T):
    def test_fixed_step_solvers_are_eight(self):
        body = page('l3-2-other-tools')
        fixed = [r for r in body.splitlines() if re.match(r'^\| (ode\S+) \| 固定', r)]
        names = [n for r in fixed for n in r.split('|')[1].strip().split('・')]
        self.assertEqual(names, ['ode1', 'ode2', 'ode3', 'ode4', 'ode5', 'ode8', 'ode14x', 'ode1be'])
        self.need('固定刻みのソルバーに誤差制御の仕組みはなく', body)
        self.gone('固定刻みの 6 つ', body)

    def test_mapleSim_has_no_shared_name_with_a_tolerance(self):
        body = page('l3-2-other-tools')
        shared = body.split('## 同じ名前がツールをまたぐ')[1].split('\n名前が同じでも')[0]
        for name in ('CK45', 'RKF45', 'Rosenbrock'):
            self.gone(name, shared)
        self.need('MapleSim が 1e-5 ですが、可変刻みの CK45・RKF45・Rosenbrock はこの表に出る名前ではありません', body)
        self.gone('Modelon が 1e-4、MapleSim が 1e-5 と違います', body)


class L33(T):
    def test_bogacki_shampine_is_not_implemented_and_h0_is_given(self):
        self.assertEqual([t.name for t in rk.TABLES], ['Euler', 'Heun', 'RK4', 'Dormand-Prince 5(4)'])
        self.assertNotIn('Bogacki', (ROOT / 'src/Python/solvers/rk.py').read_text(encoding='utf-8'))
        self.assertIs(inspect.signature(ad.integrate).parameters['h0'].default, inspect.Parameter.empty)   # 最初の刻みは呼び出し側が与える
        body = page('l3-3-libraries')
        self.need('`RK23` と ode3 の Bogacki–Shampine は未実装', body)
        self.need('最初の刻み `h0` は呼び出し側が与える', body)
        self.need('Bogacki–Shampine', page('l3-2-other-tools'))      # ode3 の説明


class L34(T):
    BODY = 'l3-4-rumoca-solvers'

    def test_one_sided_tolerance(self):
        by = {(r['model'], r['solver'], r['how'], r['tolerance']): float(r['max_error']) for r in rows('solver-rumoca/tolerance.csv')}
        default = by[('Stiff2', 'bdf', 'default', '(1e-6)')]
        self.assertGreater(by[('Stiff2', 'bdf', '--rtol only', '1e-8')], default)      # rtol だけでは下がらず、上がった
        self.assertAlmostEqual(default / by[('Stiff2', 'bdf', '--atol only', '1e-8')], 2.37, places=2)
        body = page(self.BODY)
        self.need('`--rtol` だけでは 1.283e-06 から 1.424e-06 と下がらず、`--atol` だけでは 5.409e-07 でした', body)
        self.gone('下がり方が小さくなりました', body)

    def test_velimplicit_costs_minutes_on_roomcontrol(self):
        r = {(x['model'], x['solver']): float(x['wall_s']) for x in rows('solver-rumoca/runs.csv')}
        self.assertGreater(r[('RoomControl', 'velimplicit')] / r[('RoomControl', 'bdf')], 1000)
        self.need('ただし velimplicit は約 180 秒、bdf は約 0.05 秒かかりました', page(self.BODY))

    def test_vdp_wall_is_what_the_record_says(self):
        v = {x['solver']: float(x['wall_s']) for x in rows('solver-rumoca/vdp.csv')}
        self.assertEqual(v['rk-like'], 7.1)
        body = page(self.BODY)
        self.need('rk-like は 7 秒ほどかかりました', body)
        self.gone('4〜7 秒', body)

    def test_stale_open_item_and_duplicates_removed_where_the_content_remains(self):
        body = page(self.BODY)
        self.need('Stiff2 の velimplicit の 0.1323 を、Rumoca 自体で内部の刻みから確かめること（後退 Euler の再計算とは一致）', body)
        self.gone('原因。CI の Decay が BDF だったこと', body)
        self.assertIn('0.1323', (ROOT / 'tests/test_open_causes_2026_12.py').read_text(encoding='utf-8'))      # 原因の再計算は既存の試験が守る
        # 消した文の内容が残る所
        self.need('| Stiff2・velimplicit | 0.000184 | 0.0009271 | 0.1323 | 0.0009271 |', body)
        self.gone('最大誤差が `--dt` 0.1・0.01・0.001 で 0.000184', body)
        self.need('とバイト単位で同じ出力でした', body)
        self.gone('この実行の 4 モデルでは、いつも bdf と同じでした。確認', body)
        self.need('`--dt` は出力の時刻だけを選ぶので', body)
        self.gone('最大誤差が変わるのは、出力点が変わるからです', body)


class L35(T):
    def test_variable_step_masters_need_rollback_only_for_some_methods(self):
        body = page('l3-5-fmu-embedded-solvers')
        self.need('| `canHandleVariableCommunicationStepSize` | true | true | true |', body)      # 可変の通信刻みは宣言している
        self.need('ほかに入力の外挿の次数の比較', page('l3-7-master-algorithm'))                   # 巻き戻しのない見積もりがある
        self.need('巻き戻す陰的な連成や可変刻みは使えません', body)
        self.gone('陰的な連成や可変刻みのマスターは使えません', body)


class L36(T):
    def test_reinitialization_only_when_state_or_nominal_changes(self):
        self.need('FMU が状態値か公称値の変化を返したときだけ', page('l3-9-borrowing-solvers'))
        body = page('l3-6-other-fmu-types')
        self.need('状態か公称値が変わるイベント後の再初期化を持ちます', body)
        self.gone('、イベントでの再初期化を持ちます', body)

    def test_cvode_tolerance_claim_rests_on_two_points(self):
        r = [x for x in rows('solver-fmu-types/me_events.csv') if x['solver'] == 'CVode' and x['output_interval_s'] == '0.1']
        self.assertEqual(len(r), 2)
        body = page('l3-6-other-fmu-types')
        self.need('CVode は根を探し、許容誤差を 1e-8 にすると誤差が下がりました（2 点だけ）', body)
        self.gone('CVode は根を探すので、許容誤差で誤差が下がります', body)
        self.gone('表は、手元の OpenModelica 1.27.2 と FMPy 0.3.26（2026-12-16）で、', body)       # 同じ版は 26 行目にある
        self.need('OpenModelica 1.27.2 が書き出した ME の FMU を、FMPy 0.3.26 で動かしました', body)


class L37(T):
    BODY = 'l3-7-master-algorithm'

    def test_gauss_seidel_euler_limit_does_not_depend_on_the_order(self):
        for r, a, b in bd.gs_euler_order():
            self.assertAlmostEqual(a, b, places=6, msg=r)
            self.assertAlmostEqual(a, bd.gs_euler_closed(r), places=4, msg=r)

    def test_gauss_seidel_euler_limit_rises_to_8_at_5_8_then_drops_toward_2(self):
        self.assertAlmostEqual(bd.gs_euler_closed(3 + 2 * math.sqrt(2) - 1e-9), 8.0, places=6)
        self.assertAlmostEqual(bd.gs_euler_closed(1.0), 4.0)
        self.assertAlmostEqual(bd.gs_euler_closed(4.0), 6.25)
        for r in (5.9, 6.0, 8.0, 16.0, 100.0):                        # 行列の写像の細かい走査と閉じた式が合う
            fine = bd.fine_limit('gs-euler', r, dx=0.005)
            self.assertAlmostEqual(fine, bd.gs_euler_closed(r), delta=0.01, msg=r)
        self.assertLess(bd.gs_euler_closed(5.9), 4.0)                 # 8 から 4 近くへ落ちる
        self.assertTrue(all(bd.gs_euler_closed(r) > 2.0 for r in (6, 16, 100, 1000)))     # Jacobi 型の 2 より広いまま 2 に近づく
        body = page(self.BODY)
        self.need('限界は比とともに上がって約 5.8 で 8 に達し、そのあと 4 近くへ落ちて 2 に近づきます。部品の順序を替えても同じです', body)
        self.gone('順序が効くのは熱容量が近いときで', body)

    def test_jacobi_linear_limit_widens_with_the_ratio(self):
        lim = {r: bd.fine_limit('jacobi-linear', r) for r in (1.0, 4.0, 16.0, 50.0, 100.0)}
        self.assertEqual([f'{lim[r]:.4g}' for r in (1.0, 4.0, 16.0, 50.0)], ['2', '2.67', '6.29', '17.38'])
        self.assertIsNone(lim[100.0])                                  # 表の「20 まで限界なし」
        body = page(self.BODY)
        self.need('1 次外挿の Jacobi 型には限界があり、比が大きいほど広がります（50 で 17.4）', body)
        self.gone('精度を上げた分だけ余裕が減ります', body)


class L310(T):
    BODY = 'l3-10-fixed-realtime'

    def test_real_stability_edges_are_below_the_linear_limits(self):
        ref = fixed_rt.reference()
        e = {(m, k): fixed_rt.run(m, k, ref) for m, ks in (('euler', (88, 90, 91, 160)), ('rk4', (64, 67, 80))) for k in ks}
        self.assertFalse(e[('euler', 88)]['stable'] or e[('euler', 90)]['stable'] or e[('rk4', 64)]['stable'])
        self.assertTrue(e[('euler', 91)]['stable'] and e[('rk4', 67)]['stable'])
        self.assertLess(1 / 88, 2 / 175.4)                              # 線形部分の限界（0.0114 s）より小さい刻みでも不安定
        self.assertLess(1 / 64, 2.785 / 175.4)
        edge = {}
        for r in bd.stable_edge():
            edge.setdefault(r[0], r)                                    # 最初の行が限界の点
        self.assertEqual((edge['euler'][1], edge['rk4'][1]), (91, 67))
        self.assertEqual((edge['euler'][5], edge['rk4'][5]), ('yes', 'yes'))
        be1 = fixed_rt.run('be1', 20, ref)['ops']
        self.assertEqual((be1, e[('euler', 91)]['ops'], e[('rk4', 67)]['ops']), (3120, 5460, 16080))
        self.assertEqual((f"{e[('euler', 91)]['ops'] / be1:.2f}", f"{e[('rk4', 67)]['ops'] / be1:.1f}", f"{e[('euler', 160)]['ops'] / be1:.1f}"), ('1.75', '5.2', '3.1'))
        self.assertEqual((f"{e[('euler', 91)]['max_error']:.3f}", f"{e[('rk4', 67)]['max_error']:.3f}"), ('0.437', '0.139'))
        body = page(self.BODY)
        # S209: ここの「安定」は 1e6 を超えない（発散しない）ことで、91〜94 歩の Euler は振動が残り、67 歩の RK4 は別の固定点に着く。
        # 落ち着く限界は 95 歩・68 歩（tests/test_deep_dive_l3_fix_audit.py）なので、ページの言い方を「発散しない最小の歩数」に直し、ここの検査の文も合わせた。
        self.need('発散しない最小の歩数は Euler が 91 歩（0.0110 s）、RK4 が 67 歩（0.0149 s）で、Euler の 88 歩と RK4 の 64 歩は発散しました', body)
        self.gone('上の限界と矛盾しません', body)
        self.need('発散しない最小の 91 歩と 67 歩は 5460 演算（1.75 倍）と 16080 演算（5.2 倍）', body)
        self.need('表の刻みで陽解法が安定にできる最大の刻み 0.0125 s（RK4）', body)
        self.gone('陽解法の中で安定にできる最大の刻み 0.0125 s', body)

    def test_ops_do_not_count_the_jacobian_entries(self):
        self.assertIn('Jacobian entries are not counted', inspect.getsource(fixed_rt))
        self.need('ヤコビアンの成分の計算は数えず', page(self.BODY))


class L311(T):
    def test_startup_is_not_small_for_the_workload_of_the_table(self):
        rec = rows('open-causes-2026-12b/parallel_record.csv')
        startup = [float(r['cold_s']) - float(r['warm_s']) for r in rec if r['workers'] == '4']
        self.assertEqual((f'{min(startup):.2f}', f'{max(startup):.2f}'), ('0.01', '0.10'))
        self.assertEqual((f"{min(float(r['warm_s']) for r in rec):.1f}", f"{max(float(r['warm_s']) for r in rec):.1f}"), ('1.6', '5.0'))
        self.assertEqual(f"{5.00894 / 16:.2f}", '0.31')                                      # 1 プロセスの全体 ÷ 16 本
        import json
        sec = json.loads((ROOT / 'data/solver-extra-b/parallel_measured.json').read_text(encoding='utf-8'))['seconds']
        gap = sec['4'] - sec['1'] / 4
        self.assertEqual((f"{sec['1'] / 16:.3f}", f'{gap:.2f}'), ('0.083', '0.17'))
        self.assertEqual((f'{min(startup) / gap * 100:.0f}', f'{max(startup) / gap * 100:.0f}'), ('6', '60'))
        body = page('l3-11-parallel-gpu')
        self.need('別の仕事（16 本、1 本が約 0.31 s、全体 1.6〜5.0 s）の測定では、プロセスの起動は 0.01〜0.10 s で小さく見えます', body)
        self.need('同じ起動は差の 6〜60 % にあたり、小さいとは言えません', body)
        self.gone('1.5〜2.5 s の中では小さく', body)


class L312(T):
    BODY = 'l3-12-more-tools'

    def test_the_three_documents_do_not_all_recommend_fixed_steps(self):
        body = page(self.BODY)
        amesim = body.split('## Amesim')[1].split('\n## ')[0]
        self.gone('実時間', amesim)                                    # Amesim の節に実時間の助言はない
        self.need('実時間には固定刻みを勧める点は、SimulationX の助言と Scilab のヘルプで一致します（Amesim の VC 文書は固定刻みだけを扱い、勧める記述は確かめていません）', body)
        self.gone('3 つの文書で一致します', body)

    def test_rk2_stability_excludes_the_imaginary_axis(self):
        for y in (0.1, 0.5, 1.885, 3.0):
            z = complex(0.0, y)
            self.assertGreater(abs(1 + z + z * z / 2), 1.0)           # 虚軸では |R| > 1（減衰のない振動は増える）
        self.need('ただし 2 次の Runge–Kutta の虚軸の限界は 0 なので（L2-3）、減衰のない振動には当てはまりません', page(self.BODY))


class Shape(T):
    def test_char_limits_and_line_numbers(self):
        for name, before in BEFORE.items():
            n = prose_chars(page(name))
            self.assertTrue(2500 <= n <= 4000, (name, n))
            if before >= 3990:
                self.assertLessEqual(n, before, name)                  # 上限のページは直す前を超えない
        for name, lines in LINES.items():
            self.assertEqual(page(name).count('\n'), lines, name)      # impact.csv が行番号を指す


if __name__ == '__main__':
    unittest.main()
