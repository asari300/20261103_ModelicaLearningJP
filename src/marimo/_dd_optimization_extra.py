"""最適化の掘り下げ資料の新しいページ（L1-12・L1-13・L1-15・L2-9〜L2-13・L3-11）のノートブックが共有する部品（S167）。marimo を import しない。

- 計算は src/Python/optimization/ の関数を呼ぶだけ（startstop・validate・constraints・mixedint・oed・robust・estimate・eventnoise・autodiff）。
  ここにあるのは、呼び出しの束ね・表の行・SVG の組み立て・CSV の読み出し。算法は書き写さない。
- 既定の値で計算した結果が data/optimization-extra-a/・data/optimization-extra-b/ の CSV と一致することは、core の tests/test_marimo_dd_optimization_extra.py が確かめる。
- 乱数: これらの計算は random.Random(種).random() だけを使う（shuffle・choice・sample・randrange は使わない）ので、Python の版によらず CSV と同じ。
  試験は assert で照合する（S151 の `shuffle` を使う計算のような「性質だけ」の扱いは要らない）。
- S151 の部品 `_dd_optimization.py`（chart・bars・csv_rows・部屋のデータ）を使う。
"""
import functools
import math
import random
import statistics

import _dd_optimization as dd
from _dd_optimization import AMBER, BLUE, COLORS, DASHES, GREEN, GREY, RED, bars, chart, csv_rows, sci  # noqa: F401

import adjoint  # noqa: E402  (dd が src/Python/optimization を sys.path に入れる)
import autodiff  # noqa: E402
import constraints as cn  # noqa: E402
import estimate as est  # noqa: E402
import eventnoise as ev  # noqa: E402
import kkt  # noqa: E402
import mixedint as mi  # noqa: E402
import oed  # noqa: E402
import robust as rb  # noqa: E402
import startstop as ss  # noqa: E402
import validate as va  # noqa: E402

BLACK = '#000000'


def finite(xs, ys):
    """svgplot は有限の点だけを描く。"""
    pts = [(x, y) for x, y in zip(xs, ys) if math.isfinite(x) and math.isfinite(y)]
    return [p[0] for p in pts], [p[1] for p in pts]


# --- 1. 停止基準・単位・初期値（L1-12） -------------------------------------------------------------------------------

STOP_NAMES = {'gradient': '勾配の最大成分', 'step': '1 反復の変数の動き', 'f change': '1 反復の目的関数の減り'}
TOLERANCES = tuple(10.0 ** -k for k in range(2, 11))               # 1e-2 ... 1e-10
START_METHODS = {'ガウス・ニュートン法（素）': 'gn', 'ガウス・ニュートン法（半減）': 'gn-damped', 'BFGS（対数の変数）': 'bfgs', 'Nelder–Mead 法（対数の変数）': 'nelder-mead'}


@functools.lru_cache(maxsize=None)
def descent():
    """最急降下法（400 反復まで）の毎回の記録。1 回の実行から 3 つの停止基準を読む。"""
    ts, y = dd.room_data()
    return tuple(ss.descent_history(ts, y))


def stop_rows(tol):
    """許容 tol で、各基準が初めて「止まれ」と言う反復と、そのときの解からの相対誤差（届かなければ None）。"""
    return ss.stop_table(list(descent()), tol)


def stop_chart(tol):
    rows = descent()
    series = [{'name': 'error of the steepest descent', 'x': [r['k'] for r in rows], 'y': [math.log10(max(r['err'], 1e-16)) for r in rows], 'color': GREY}]
    for i, (name, r) in enumerate(zip(('gradient', 'step', 'f change'), stop_rows(tol))):
        if r['iteration'] is not None:
            series.append({'name': f'stop by {name} rule', 'x': [r['iteration']], 'y': [math.log10(max(r['error'], 1e-16))], 'kind': 'scatter', 'color': (RED, AMBER, BLUE)[i]})
    return chart(series, title='Distance to the minimum along the steepest descent and where each rule stops', desc='log10 of the largest relative error of G and C against the iteration; the marks are the first iterations at which the gradient, step and function change rules fire for the chosen tolerance.',
                 x_label='iteration (-)', y_label='log10 of relative error (-)')


@functools.lru_cache(maxsize=None)
def unit_rows(gtol):
    """BFGS を、SSE を s 倍した目的関数に。絶対許容 gtol の止め方と、初期勾配に対する相対の止め方。s = 1 が K^2。"""
    ts, y = dd.room_data()
    return tuple(ss.unit_study(ts, y, gtol=gtol))


@functools.lru_cache(maxsize=None)
def start_results(tol):
    """49 通りの初期値から 4 つの方法を回す（0.5 秒ほど）。tol は成功の判定（両方の相対誤差）。"""
    ts, y = dd.room_data()
    return ss.start_study(ts, y, tol)


def start_summary(tol):
    out = {}
    for name, key in START_METHODS.items():
        r = start_results(tol)[key]
        out[name] = {'ok': 49 - len(r['fail']), 'fail': len(r['fail']), 'median': statistics.median(r['iters']) if r['iters'] else None, 'max': max(r['iters']) if r['iters'] else None}
    return out


def start_map(method, tol):
    """7 × 7 の初期値ごとの ○（成功）と ×（失敗）。行は G の初期値、列は C の初期値。"""
    fails = set(start_results(tol)[START_METHODS[method]]['fail'])
    return [(g0, ['×' if (g0, c0) in fails else '○' for c0 in ss.C_STARTS]) for g0 in ss.G_STARTS]


# --- 2. 同定の妥当性確認（L1-13） ------------------------------------------------------------------------------------

LAGS = va.LAGS                                  # (0, 300, 600) s
SEED_VALID = va.SEED0                           # 157000
JB_CRITICAL = 5.991                             # 自由度 2 のカイ二乗分布の 95 % 点（ページの臨界値 5.99）


@functools.lru_cache(maxsize=None)
def validation(lag, n=va.N_SEEDS, seed0=SEED_VALID):
    """n 通りの雑音（種 seed0 から）での当てはめ。警告の率・区間の被覆・RMS など。"""
    return va.study(lag, n, seed0)


def jarque_bera(e):
    """ヤルク・ベラ統計量 n/6 (歪度² + 超過尖度²/4)。歪度と尖度は validate.diagnostics のもの。"""
    d = va.diagnostics(e)
    return len(e) / 6.0 * (d['skew'] ** 2 + d['kurt'] ** 2 / 4.0)


def jb_reject_fit(lag, n=va.N_SEEDS, seed0=SEED_VALID):
    """当てはめ後の残差（37 点）を、正規性の検定が棄却した割合。"""
    hit = 0
    for k in range(n):
        ts, y = va.measure(lag, seed0 + k)
        g, c, _ = va.fit(ts, y)
        hit += jarque_bera(va.residuals(ts, y, g, c)) > JB_CRITICAL
    return hit / n


def jb_reject_noise(points, reps=300):
    """一様な雑音そのもの（points 点）を、同じ検定が棄却した割合（種 0 から reps 通り）。"""
    hit = 0
    for k in range(reps):
        rng = random.Random(k)
        hit += jarque_bera([va.ident.noise(rng) for _ in range(points)]) > JB_CRITICAL
    return hit / reps


def one_run(lag, seed):
    """1 つの種のデータの当てはめ。残差・自己相関・ダービン・ワトソン・区間と、区間が真の値を含むか。"""
    ts, y = va.measure(lag, seed)
    g, c, sse = va.fit(ts, y)
    res = va.residuals(ts, y, g, c)
    diag = va.diagnostics(res)
    sg, sc = va.intervals(ts, g, c, sse)
    band = 2.0 / math.sqrt(len(ts))
    return {'ts': ts, 'res': res, 'g': g, 'c': c, **diag, 'sd_g': sg, 'sd_c': sc, 'band': band,
            'cover_g': abs(math.log(va.ident.G / g)) <= 1.96 * sg, 'cover_c': abs(math.log(va.ident.C / c)) <= 1.96 * sc,
            'flag_r1': abs(diag['r1']) > band, 'flag_dw': diag['dw'] < 1.5}


def residual_chart(run):
    return chart([{'name': 'residual (K)', 'x': [t / 3600.0 for t in run['ts']], 'y': run['res'], 'color': BLUE}],
                 title='Residuals of the fit of the 1R1C model', desc='Residual in K against time in hours. A smooth drift instead of scatter means the model structure is wrong.',
                 x_label='time (h)', y_label='residual (K)', hlines=((0.0, 'zero', '4 3', 0),))


@functools.lru_cache(maxsize=None)
def cv_rows(degree, seeds=20):
    """時間順のブロックと交互の 4 分割の予測誤差（K）。多項式 degree 次と 1R1C。"""
    return tuple(va.cv_table(models=(f'poly{degree}', '1R1C'), seeds=seeds))


@functools.lru_cache(maxsize=None)
def cv_default():
    return tuple(va.cv_table())


# --- 3. 制約の実務（L2-9）と混合整数（L2-12） ------------------------------------------------------------------------

MUS_FEAS = (10.0, 100.0, 1e3, 1e4, 1e5)
CX_VALUES = (0.6, 0.7, 0.8, 0.8152, 0.8153, 0.8162, 0.83, 0.9)
CAPS_ROOM = (3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0)
NAMES = {'circle': '円', 'xcap': 'x 上限', 'ylow': 'y 下限', 'line': '直線'}


def line_cons(k):
    """P の制約。直線は x + y >= k（k = 2 が L2-9 の問題。円の内側は x + y <= √2 まで）。ほかの制約は constraints.constraints() のまま。"""
    cons = cn.constraints()
    cons['line'] = (lambda x: k - x[0] - x[1], lambda x: [-1.0, -1.0], cons['line'][2])
    return cons


@functools.lru_cache(maxsize=None)
def feasible_violation(mu):
    """円だけ（実行可能）の罰則法の違反。"""
    return cn.penalty_solution(['circle'], mu)[1]['circle']


@functools.lru_cache(maxsize=None)
def line_violation(mu, k):
    """円 + 直線 x + y >= k の罰則法の最大の違反（k が √2 を超えると実行不能）。"""
    return max(cn.penalty_solution(['circle', 'line'], mu, cons=line_cons(k))[1].values())


def infeasible_rows(k):
    return [{'mu': mu, 'feas': feasible_violation(mu), 'line': line_violation(mu, k)} for mu in MUS_FEAS]


@functools.lru_cache(maxsize=None)
def room():
    return kkt.Room()


def min_cap(t_min):
    """昼（8〜18 時）に T_min 以上に保つのに必要な最小の上限（kW）。100 kW でも足りなければ None。"""
    return cn.minimum_cap(room(), t_min)


def p_rounds(cx):
    """P に円・x ≤ cx・y ≥ 0 を足して、推測・確認・修正を回した各回。"""
    cons = cn.constraints(cx)
    return cn.guess_check_fix({n: cons[n] for n in ('circle', 'xcap', 'ylow')})


def weak_row(cx):
    """x ≤ cx の余裕と乗数（最後の回）。"""
    rounds, ok = p_rounds(cx)
    last = rounds[-1]
    return {'x': last['x'][0], 'slack': cx - last['x'][0], 'lam': last['lam'].get('xcap', 0.0), 'ok': ok}


@functools.lru_cache(maxsize=None)
def room_rounds(cap):
    """L3-4 の部屋の 192 個の境界を、推測・確認・修正で回す。"""
    rounds, q, ok, up, low, nu = cn.room_active_set(room(), cap)
    return {'rounds': rounds, 'ok': ok, 'upper': len(up), 'lower': len(low), 'nu_sum': sum(nu.values()), 'cost': rounds[-1]['cost']}


def rounds_chart(res):
    rs = res['rounds']
    return chart([{'name': 'intervals at the upper limit', 'x': list(range(len(rs))), 'y': [r['upper'] for r in rs], 'color': BLUE},
                  {'name': 'worst violation (kW)', 'x': list(range(len(rs))), 'y': [r['violation'] for r in rs], 'color': RED, 'dash': '7 4'}],
                 title='Guess, check and fix on the 192 bounds of the room', desc='Number of intervals guessed to sit at the heater limit and the worst violation in kW, by round.',
                 x_label='round (-)', y_label='count or kW', y_min=0.0)


def scale_row(mu, s):
    """円の制約を s 倍にした罰則法の、元の単位の違反と、式 λ/(μ s²)。"""
    _, v, _ = cn.penalty_solution(['circle'], mu, scale=s)
    return {'violation': v['circle'], 'formula': kkt.reference()[1] / (mu * s * s)}


NB_OPTIONS = (4, 6, 8, 12, 16)
RESISTANCES_MIP = (2.0, 2.5, 3.0, 3.5, 4.0, 5.0)
RULES = ('first', 'most-fractional')
ORDERS = ('depth', 'best')


@functools.lru_cache(maxsize=None)
def design(nb, resistance=3.0):
    return mi.Design(nb, resistance=resistance)


@functools.lru_cache(maxsize=None)
def bnb(nb, resistance=3.0, rule='most-fractional', order='depth', incumbent=True):
    """分枝限定法。緩和を解いた回数（nodes）・緩和の下限・整数の最適・四捨五入の値・解の 0 / 1。"""
    r = mi.branch_and_bound(design(nb, resistance), rule, order, incumbent)
    z0, root = mi.relax(design(nb, resistance), {})
    return {**r, 'relaxed': z0, 'pattern': ''.join(str(int(v)) for v in r['z']), 'off': sum(1 for v in r['z'] if v < 0.5), 'leaves': 2 ** nb}


@functools.lru_cache(maxsize=None)
def brute(nb, resistance=3.0):
    """全探索（2^nb 通り）の最小。12 ブロックまでで 0.1 秒、16 では数秒かかるので 12 まで。"""
    return mi.brute_force(design(nb, resistance))[0]


def mip_chart(res):
    n = len(res['z'])
    xs = [2 * 96 / n / 4 * b for b in range(n)]       # ブロックの先頭の時刻（時）。96 区間 = 24 時間
    return chart([{'name': 'relaxed z', 'x': xs, 'y': res['relaxed'], 'color': BLUE, 'kind': 'step'},
                  {'name': 'integer optimum z', 'x': xs, 'y': res['z'], 'color': RED, 'kind': 'step'}],
                 title='Relaxed and integer on / off decisions of the heater', desc='Heater on (1) or off (0) per block over 24 hours: the relaxation takes fractional values, the branch and bound optimum takes 0 or 1.',
                 x_label='start of the block (h)', y_label='z (0 = off, 1 = 6 kW)', y_min=0.0, y_max=1.0)


# --- 4. 最適実験計画（L2-10） -----------------------------------------------------------------------------------------

OED_LABELS = {'constant 1500 W (L1-3)': '一定 1500 W（基準）', 'constant 3000 W': '一定 3000 W', 'one pulse, first 3 h at 3000 W': '最初の 3 時間だけ 3000 W',
              'square wave, period 3 h': '矩形波（周期 3 h、0 / 3000 W）', 'square wave, period 6 h': '矩形波（周期 6 h、0 / 3000 W）', 'random 0 / 3000 W (seed 157)': '乱数の 0 / 3000 W（種 157）'}


def design_rows():
    return oed.design_table()


@functools.lru_cache(maxsize=None)
def period_scan(c_scale=1.0, g_scale=1.0):
    """矩形波（デューティ 1/2、平均 1500 W）の周期ごとの基準と、最良の周期。公称の C・G の倍率を変えて、最良の周期が動くかを見る。"""
    return oed.period_scan(g=oed.ident.G * g_scale, c=oed.ident.C * c_scale)


def period_chart(rows, period):
    xs = [r['period'] / 3600.0 for r in rows]
    chosen = next(r for r in rows if r['period'] == period)
    return chart([{'name': 'sd of G (percent)', 'x': xs, 'y': [r['sd_g'] * 100 for r in rows], 'color': RED, 'dash': '7 4'},
                  {'name': 'sd of C (percent)', 'x': xs, 'y': [r['sd_c'] * 100 for r in rows], 'color': BLUE},
                  {'name': 'chosen period (G)', 'x': [period / 3600.0], 'y': [chosen['sd_g'] * 100], 'kind': 'scatter', 'color': BLACK}],
                 title='Predicted standard deviation of G and C against the period of the square wave', desc='Predicted relative standard deviation of G and C in percent for a 0 / 3000 W square wave of the given period in hours (mean power 1500 W).',
                 x_label='period of the square wave (h)', y_label='predicted sd (percent)', y_min=0.0)


def pulse_row(power, hours):
    """power W を最初の hours 時間だけ入れる（6 時間の窓）。上限 3000 W を超える計画は allowed = False。"""
    return {**oed.criteria(oed.pulse(power, hours)), 'allowed': power <= oed.QMAX, 'energy_kwh': power * hours / 1000.0}


def best_pulse_hours(c_scale=1.0, g_scale=1.0):
    """3000 W のパルスの長さを 0.5 時間刻みで探して、det F が最大になる長さ（時間）。"""
    return max((h / 2 for h in range(1, 13)), key=lambda h: oed.criteria(oed.pulse(oed.QMAX, h), g=oed.ident.G * g_scale, c=oed.ident.C * c_scale)['det_f'])


MC_DESIGNS = {'一定 1500 W': 'constant', '最初の 3 時間だけ 3000 W': 'pulse3', '矩形波（周期 6 h）': 'square6'}


def mc_input(key):
    return {'constant': oed.constant(1500.0), 'pulse3': oed.pulse(3000.0, 3.0), 'square6': oed.square(21600.0)}[key]


@functools.lru_cache(maxsize=None)
def mc_study(key, n, seed):
    """n 通りの雑音で当てはめた G・C の相対標準偏差（予測と比べる）。"""
    return oed.monte_carlo(mc_input(key), n, seed)


# --- 5. 不確かさのもとでの最適化（L2-11） ----------------------------------------------------------------------------

RULES_ROB = ('nominal', 'mean', 'worst', 'chance')
RULE_JP = {'nominal': '公称の R = 3 だけ', 'mean': '標本平均（SAA）', 'worst': '最悪の場合', 'chance': '確率制約（90 %）'}


@functools.lru_cache(maxsize=None)
def test_sample():
    return rb.scenarios(2000, rb.SEED + 1)


@functools.lru_cache(maxsize=None)
def rule_rows(n, seed):
    """設計用の標本（n 通りの R、種 seed）で 4 つの決め方の上限を選び、試験の標本 2000 通りで評価する。確率制約は、標本の 9 割が基準を守る上限が無いと None。"""
    sample = rb.scenarios(n, seed)
    rows = []
    for rule in RULES_ROB:
        cap = rb.choose(sample, rule)
        rows.append({'rule': rule, 'cap': None} if cap is None else {'rule': rule, **rb.evaluate(cap, test_sample())})
    return tuple(rows)


@functools.lru_cache(maxsize=None)
def best_for_r(r):
    """R が事前に分かっているときの最良の上限と費用。"""
    cap = min(rb.CAPS, key=lambda c: rb.day(c, r)[0])
    return cap, rb.day(cap, r)[0]


def redraw_study(n=20, reps=30):
    """設計用の標本を reps 組取り直して、3 つの決め方の「基準を守る率」を集める（約 3 秒。ボタンの後ろ）。種は SEED + 7000 + k。"""
    share = {rule: [] for rule in ('mean', 'worst', 'chance')}
    for k in range(reps):
        sample = rb.scenarios(n, rb.SEED + 7000 + k)
        for rule in share:
            cap = rb.choose(sample, rule)
            if cap is not None:
                share[rule].append(rb.evaluate(cap, test_sample())['within'])
    return share


# --- 6. 状態推定（L2-13） --------------------------------------------------------------------------------------------

SEED_EST = est.SEED0                            # 160000
SD_D_VALUES = (0.001, 3.0, 15.0, 75.0, 300.0)


@functools.lru_cache(maxsize=None)
def truth(seed):
    return est.truth(seed)


def kf_run(seed, sd_d):
    """1 つの種のカルマンフィルタ。温度と d の推定の二乗平均平方根の誤差と、測定そのものの誤差。"""
    ys, temps, ds = truth(seed)
    f, _ = est.kalman(ys, sd_d)
    return {'rt': est.rms([f[j][0][0] - temps[j] for j in range(est.N_SAMPLES)]), 'rd': est.rms([f[j][0][1] - ds[j] for j in range(est.N_SAMPLES)]),
            'raw': est.rms([y - t for y, t in zip(ys, temps)]), 'd_hat': [f[j][0][1] for j in range(est.N_SAMPLES)], 'd_true': ds}


@functools.lru_cache(maxsize=None)
def kf_spread(sd_d, reps=30, seed0=SEED_EST):
    """reps 通りの種での温度・d の誤差の中央値・最小・最大。"""
    runs = [kf_run(seed0 + k, sd_d) for k in range(reps)]
    return {'rt': est.spread([r['rt'] for r in runs]), 'rd': est.spread([r['rd'] for r in runs]), 'raw': est.spread([r['raw'] for r in runs])}


@functools.lru_cache(maxsize=None)
def open_loop_spread(reps=30, seed0=SEED_EST):
    """フィードバックなし（モデルだけ、初期値が 2 K 外れ、d を知らない）の温度の誤差の中央値・最小・最大。"""
    out = []
    for k in range(reps):
        ys, temps, _ = truth(seed0 + k)
        out.append(est.rms([a - t for a, t in zip(est.open_loop(ys), temps)]))
    return est.spread(out)


def kf_chart(run, sd_d):
    xs = list(range(est.N_SAMPLES))
    return chart([{'name': 'true d (W)', 'x': xs, 'y': run['d_true'], 'color': GREY},
                  {'name': f'filter estimate of d (sd_d = {sd_d:g} W)', 'x': xs, 'y': run['d_hat'], 'color': RED}],
                 title='Unmeasured heat gain d and the Kalman filter estimate', desc='True heat gain (0 W for 3 hours, then 400 W) and the filter estimate against the sample number (600 s each).',
                 x_label='sample (600 s each)', y_label='d (W)')


@functools.lru_cache(maxsize=None)
def mhe_study(n, arrival, sd_filter, sd_window, reps=30, seed0=SEED_EST):
    """窓 n 点の移動区間推定の d の誤差の絶対値（24 点目と 36 点目、reps 通り）の中央値と最悪、およびカルマンフィルタ（sd_filter）との最大差（d, W）。"""
    errs, diff = [], 0.0
    for k in range(reps):
        ys, _, ds = truth(seed0 + k)
        kf = est.kalman(ys, sd_filter)
        for j in (24, 36):
            _, d_hat = est.mhe(ys, j, n, kf, arrival, sd_window)
            errs.append(abs(d_hat - ds[j]))
            diff = max(diff, abs(d_hat - kf[0][j][0][1]))
    return {'median': statistics.median(errs), 'max': max(errs), 'diff_to_kf': diff}


@functools.lru_cache(maxsize=None)
def kf_d_error_at_marks(sd_d, reps=30, seed0=SEED_EST):
    """カルマンフィルタの d の誤差の絶対値（24 点目と 36 点目）の中央値（窓との比較用）。"""
    errs = []
    for k in range(reps):
        ys, _, ds = truth(seed0 + k)
        f = est.kalman(ys, sd_d)[0]
        errs += [abs(f[j][0][1] - ds[j]) for j in (24, 36)]
    return statistics.median(errs)


@functools.lru_cache(maxsize=None)
def ekf_study(g0, reps=30, seed0=SEED_EST):
    """G を状態に足した拡張カルマンフィルタと、バッチのガウス・ニュートン法の比較（30 通りの雑音）。"""
    sets = []
    for k in range(reps):
        rng = random.Random(seed0 + k)
        sets.append([est.ident.response(t) + est.ident.noise(rng) for t in est.ident.sample_times()])
    ge, gb, sds = [], [], []
    for ys in sets:
        g, sdg, _ = est.ekf_g(ys, g0)
        ge.append(g)
        gb.append(est.batch_g(ys, g0))
        sds.append(sdg)
    return {'ekf': statistics.median(ge), 'batch': statistics.median(gb), 'worst': max(abs(a - b) for a, b in zip(ge, gb)), 'reported': statistics.median(sds),
            'actual': statistics.stdev(math.log(v) for v in ge), 'batch_actual': statistics.stdev(math.log(v) for v in gb)}


# --- 7. イベントのある目的関数（L1-15）と自動微分（L3-11） ------------------------------------------------------------

DETECTS = {'刻みの終わりで判定': 'step end', '切り替えの時刻を求める': 'located'}
DTS = (0.25, 0.1, 0.05)
STARTS_EV = [19.5 + 0.1 * i for i in range(11)]


@functools.lru_cache(maxsize=None)
def sweep(dt, detect):
    """p を 19.5〜20.5 °C に 401 点並べた J(p)。"""
    return ev.sweep(dt=dt, detect=detect)


def j_of(dt, detect):
    return lambda p: ev.day(p, dt, detect)[0]


def big_jumps(js):
    return sum(abs(b - a) > 1.0 for a, b in zip(js, js[1:]))


@functools.lru_cache(maxsize=None)
def zero_share(dt, detect, h=1e-3):
    """41 点（p = 19.5, 19.52, ...）で幅 h の中心差分が 0 になった割合。"""
    f = j_of(dt, detect)
    ps = sweep(dt, detect)[0][::10]
    return sum(abs(ev.central_difference(f, p, h)) < 1e-9 for p in ps) / len(ps)


@functools.lru_cache(maxsize=None)
def descents(dt, detect):
    """11 通りの始点から固定の刻みの勾配降下法。(p, 反復, 最後の勾配) の並び。"""
    f = j_of(dt, detect)
    return tuple(ev.gradient_descent(f, s) for s in STARTS_EV)


def staircase_row(dt, detect):
    ps, js = sweep(dt, detect)
    ref = sweep(0.05, 'located')[1]
    return {'big': big_jumps(js), 'zero': zero_share(dt, detect), 'stopped': sum(k <= 2 for _, k, _ in descents(dt, detect)), 'n': len(STARTS_EV),
            'median_diff': statistics.median(abs(a - b) for a, b in zip(js, ref)), 'min_j': min(js), 'jumps': ev.jump_stats(js)}


def fd_at(p, dt, detect, h):
    return ev.central_difference(j_of(dt, detect), p, h)


def ad_at(p, dt, detect):
    """1 回の実行（p を Dual 数にする）での dJ/dp。"""
    return autodiff.thermostat_gradient(p, dt, detect)


def stair_chart(dt, detect, p=None):
    ps, js = sweep(dt, detect)
    series = [{'name': 'J(p)', 'x': ps, 'y': js, 'color': RED if detect == 'step end' else BLUE}]
    if p is not None:
        series.append({'name': 'chosen p', 'x': [p], 'y': [ev.day(p, dt, detect)[0]], 'kind': 'scatter', 'color': BLACK})
    return chart(series, title='Daily cost of the thermostat room against the lower threshold p', desc='24 hour cost J in yen against the lower switching threshold p in degrees C for the chosen detection of the switching.',
                 x_label='lower threshold p (degC)', y_label='J (yen)')


AD_HS = (1e-1, 1e-3, 1e-5, 1e-7, 1e-9, 1e-11, 1e-13)


@functools.lru_cache(maxsize=None)
def ad_gap(n):
    """N 個の入力の部屋の勾配を、随伴法を基準に、前向き自動微分の最大の相対差（N 回の実行）。"""
    p = adjoint.test_point(n)
    ref = adjoint.Room(96, n).gradient_adjoint(p)
    scale = max(abs(v) for v in ref)
    g = autodiff.room_gradient(p)
    return max(abs(a - b) for a, b in zip(g, ref)) / scale


@functools.lru_cache(maxsize=None)
def fd_gap(n, h):
    """同じ勾配を中心差分（幅 h）で。随伴法との最大の相対差。"""
    p = adjoint.test_point(n)
    ref = adjoint.Room(96, n).gradient_adjoint(p)
    g = adjoint.Room(96, n).gradient_fd(p, central=True, step=h)
    return max(abs(a - b) for a, b in zip(g, ref)) / max(abs(v) for v in ref)


def gap_chart(n, h):
    fd = [max(fd_gap(n, x), 1e-17) for x in AD_HS]
    series = [{'name': 'central difference', 'x': [-math.log10(x) for x in AD_HS], 'y': [math.log10(v) for v in fd], 'color': RED, 'dash': '7 4'},
              {'name': 'forward AD', 'x': [-math.log10(x) for x in AD_HS], 'y': [math.log10(max(ad_gap(n), 1e-17))] * len(AD_HS), 'color': BLUE},
              {'name': 'chosen h', 'x': [-math.log10(h)], 'y': [math.log10(max(fd_gap(n, h), 1e-17))], 'kind': 'scatter', 'color': BLACK}]
    return chart(series, title='Gap to the adjoint gradient: central difference against forward AD', desc='log10 of the maximum relative gap between the gradient of the room cost (N inputs) and the adjoint gradient, for the central difference at -log10 of the step h and for forward mode AD.',
                 x_label='-log10 of the step h (-)', y_label='log10 of relative gap (-)')


# --- ページの CSV との照合（既定の値）。返り値は (比べた数, 一致しなかった行の名前の並び)。ノートが表示し、試験が空であることを assert する ---------------

def _pct(x, d=2):
    return f'{100.0 * x:.{d}f}'


def _compare(rows):
    """rows: [(名前, 計算の文字列の並び, CSV の文字列の並び)]。"""
    bad = [name for name, got, want in rows if tuple(got) != tuple(want)]
    return len(rows), bad


def _cells(c, *cols):
    return [c[k] for k in cols]


def check_stop():
    rows = []
    for c in csv_rows('optimization-extra-a/stop_rules.csv'):
        t = {r['rule']: r for r in stop_rows(float(c['tolerance']))}
        got = [x for rule in ('gradient', 'step', 'f change') for x in (str(t[rule]['iteration']), f"{t[rule]['error']:.2e}")]
        rows.append((f"stop_rules {c['tolerance']}", got, _cells(c, 'gradient_iter', 'gradient_error', 'step_iter', 'step_error', 'fchange_iter', 'fchange_error')))
    for c, r in zip(csv_rows('optimization-extra-a/stop_units.csv'), unit_rows(1e-6)):
        rows.append((f"stop_units {c['scale']}", [f"{r['scale']:g}", str(r['abs_iter']), f"{r['abs_err']:.2e}", str(r['rel_iter']), f"{r['rel_err']:.2e}"],
                     _cells(c, 'scale', 'abs_iter', 'abs_error', 'rel_iter', 'rel_error')))
    return _compare(rows)


def check_start():
    rows = []
    for c in csv_rows('optimization-extra-a/start_grid.csv'):
        r = start_results(1e-3)[c['method']]
        rows.append((f"start_grid {c['method']}", [str(49 - len(r['fail'])), str(len(r['fail'])), f"{statistics.median(r['iters']):g}", str(max(r['iters']))],
                     _cells(c, 'succeeded', 'failed', 'median_iterations_of_successes', 'max_iterations_of_successes')))
    for c, (g0, marks) in zip(csv_rows('optimization-extra-a/start_map_gn.csv'), start_map('ガウス・ニュートン法（素）', 1e-3)):
        rows.append((f'start_map G0={g0:g}', [f'{g0:g}', *marks], list(c.values())))
    return _compare(rows)


def check_validate():
    rows = []
    for c in csv_rows('optimization-extra-a/valid_residuals.csv'):
        s = validation(float(c['lag_s']))
        rows.append((f"valid_residuals {c['lag_s']}", [f"{float(c['lag_s']):g}", f"{s['median_rms']:.4f}", f"{s['median_r1']:.3f}", f"{s['median_dw']:.3f}", f"{s['flag_r1']:.3f}", f"{s['flag_dw']:.3f}",
                                                         f"{s['median_g']:.2f}", f"{s['median_c']:.0f}", f"{s['cover_g']:.3f}", f"{s['cover_c']:.3f}", f"{s['mean_kurt']:.3f}"], list(c.values())))
    for c, r in zip(csv_rows('optimization-extra-a/valid_cv.csv'), cv_default()):
        rows.append((f"valid_cv {c['model']}", [r['model'], f"{r['blocked']:.4f}", f"{r['interleaved']:.4f}"], list(c.values())))
    return _compare(rows)


def check_constraints():
    rows = []
    for c in csv_rows('optimization-extra-a/cons_infeasible.csv'):
        mu = float(c['mu'])
        a, d = feasible_violation(mu), line_violation(mu, 2.0)
        rows.append((f"cons_infeasible {c['mu']}", [f'{mu:g}', f'{a:.3e}', f'{mu * a:.4f}', f'{d:.4f}', f'{mu * d:.1f}'], list(c.values())))
    for c in csv_rows('optimization-extra-a/cons_min_cap.csv'):
        rows.append((f"cons_min_cap {c['t_min']}", [c['t_min'], f"{min_cap(float(c['t_min'])):.3f}"], list(c.values())))
    rounds, _ = p_rounds(cn.CX)
    for i, (c, r) in enumerate(zip(csv_rows('optimization-extra-a/cons_rounds_p.csv'), rounds)):
        rows.append((f'cons_rounds_p {i}', [str(i), '+'.join(r['active']), f"{r['x'][0]:.4f}", f"{r['x'][1]:.4f}", ' '.join(f'{n}={v:.4f}' for n, v in r['lam'].items()), f"{r['violation']:.4f}"], list(c.values())))
    for c in csv_rows('optimization-extra-a/cons_weak.csv'):
        cx = float(c['cx'])
        w = weak_row(cx)
        rows.append((f"cons_weak {c['cx']}", [f'{cx:g}', f"{w['x']:.5f}", f"{w['slack']:.5f}", f"{w['lam']:.6f}", str(int(w['slack'] <= 1e-3)), str(int(w['lam'] > 1e-6))], list(c.values())))
    for c in csv_rows('optimization-extra-a/cons_scale.csv'):
        s = float(c['scale'])
        rows.append((f"cons_scale {c['scale']}", [f'{s:g}', f"{scale_row(100.0, s)['violation']:.4e}"], list(c.values())))
    for c in csv_rows('optimization-extra-a/cons_caps.csv'):
        r = room_rounds(float(c['cap_kw']))
        rows.append((f"cons_caps {c['cap_kw']}", [c['cap_kw'], str(len(r['rounds'])), str(r['upper']), str(r['lower']), f"{r['cost']:.4f}", f"{r['nu_sum']:.3f}"], list(c.values())))
    for i, (c, r) in enumerate(zip(csv_rows('optimization-extra-a/cons_rounds_room.csv'), room_rounds(6.0)['rounds'])):
        rows.append((f'cons_rounds_room {i}', [str(i), str(r['upper']), str(r['lower']), f"{r['violation']:.3f}", f"{r['min_multiplier']:.4f}", f"{r['cost']:.4f}"], list(c.values())))
    return _compare(rows)


def check_mixed():
    rows = []
    for c in csv_rows('optimization-extra-b/mi_scale.csv'):
        nb = int(c['blocks'])
        if nb > 16:
            continue                                  # 24 ブロックは 2.8 秒かかるのでノートの既定では見ない（ボタン）
        r = bnb(nb)
        gap = 100.0 * (r['cost'] - r['root_bound']) / r['cost']
        got = [str(nb), str(2 ** nb), str(r['nodes']), f"{r['root_bound']:.4f}", f"{r['cost']:.4f}", f"{r['heuristic_cost']:.4f}", f"{r['rounded_cost']:.2f}", f'{gap:.1f}']
        want = _cells(c, 'blocks', 'leaves', 'nodes', 'relaxation_bound', 'optimum', 'best_threshold_rounding', 'round_at_half', 'gap_percent')
        if nb <= 12:
            got.append('一致' if abs(brute(nb) - r['cost']) < 1e-9 else '不一致')
            want.append(c['brute_force'])
        rows.append((f'mi_scale {nb}', got, want))
    for c in csv_rows('optimization-extra-b/mi_rules.csv'):
        r = bnb(12, 3.0, c['branch_rule'], c['order'])
        rows.append((f"mi_rules {c['branch_rule']} {c['order']}", [str(r['nodes']), f"{r['cost']:.4f}"], _cells(c, 'nodes', 'optimum')))
    for c in csv_rows('optimization-extra-b/mi_resistance.csv'):
        r = bnb(12, float(c['R']))
        rows.append((f"mi_resistance {c['R']}", [str(r['nodes']), f"{r['root_bound']:.4f}", f"{r['cost']:.4f}", str(r['off'])], _cells(c, 'nodes', 'relaxation_bound', 'optimum', 'blocks_off')))
    r = bnb(12)
    for b, c in enumerate(csv_rows('optimization-extra-b/mi_pattern.csv')):
        rows.append((f'mi_pattern {b}', [f"{r['relaxed'][b]:.2f}", str(int(r['z'][b]))], _cells(c, 'relaxed_z', 'integer_z')))
    return _compare(rows)


def check_oed():
    rows = []
    for c, r in zip(csv_rows('optimization-extra-a/oed_designs.csv'), design_rows()):
        rows.append((f"oed_designs {c['design']}", [r['design'], f"{r['mean_w']:.0f}", f"{r['det_f']:.3e}", _pct(r['sd_g'], 3), _pct(r['sd_c'], 3), f"{r['cond']:.3f}", f"{r['corr']:.3f}"], list(c.values())))
    scan, _ = period_scan()
    for c, r in zip(csv_rows('optimization-extra-a/oed_periods.csv'), scan):
        rows.append((f"oed_periods {c['period_s']}", [str(r['period']), f"{r['det_f']:.3e}", _pct(r['sd_g'], 3), _pct(r['sd_c'], 3)], list(c.values())))
    for c in csv_rows('optimization-extra-a/oed_energy.csv'):
        r = oed.energy_table()
        r = next(x for x in r if f"{x['power_w']:.0f}" == c['power_w'])
        rows.append((f"oed_energy {c['power_w']}", [f"{r['power_w']:.0f}", f"{r['hours']:g}", str(int(r['allowed'])), _pct(r['sd_g'], 3), _pct(r['sd_c'], 3), f"{r['cond']:.3f}"], list(c.values())))
    for c, r in zip(csv_rows('optimization-extra-a/oed_length.csv'), oed.length_table()):
        rows.append((f"oed_length {c['hours']}", [str(r['hours']), f"{r['energy_kwh']:g}", _pct(r['sd_g'], 3), _pct(r['sd_c'], 3)], list(c.values())))
    table = design_rows()
    for c, (key, idx) in zip(csv_rows('optimization-extra-a/oed_montecarlo.csv'), (('constant', 0), ('pulse3', 2))):
        mc = mc_study(key, 200, 157000)
        rows.append((f"oed_montecarlo {key}", [_pct(table[idx]['sd_g'], 3), _pct(table[idx]['sd_c'], 3), _pct(mc['sd_g'], 3), _pct(mc['sd_c'], 3)], _cells(c, 'predicted_sd_G_pct', 'predicted_sd_C_pct', 'mc_sd_G_pct', 'mc_sd_C_pct')))
    return _compare(rows)


def check_robust():
    rows = []
    for c, r in zip(csv_rows('optimization-extra-a/rob_rules.csv'), rule_rows(20, rb.SEED)):
        rows.append((f"rob_rules {c['rule']}", [r['rule'], f"{r['cap']:g}", f"{r['mean']:.1f}", f"{r['p95']:.1f}", f"{r['worst']:.1f}", f"{r['within']:.4f}"], list(c.values())))
    for c in csv_rows('optimization-extra-a/rob_by_r.csv'):
        rows.append((f"rob_by_r {c['R']}", [c['R'], f"{best_for_r(float(c['R']))[0]:g}"], list(c.values())))
    return _compare(rows)


def check_estimation():
    rows = []
    for c in csv_rows('optimization-extra-b/est_kf.csv'):
        s = kf_spread(float(c['sd_d_w_per_sample']))
        rows.append((f"est_kf {c['sd_d_w_per_sample']}", [f'{float(c["sd_d_w_per_sample"]):g}', *[f'{v:.4f}' for v in (*s['rt'], *s['rd'])]], list(c.values())))
    for c in csv_rows('optimization-extra-b/est_mhe.csv'):
        r = mhe_study(int(c['window_samples']), bool(int(c['arrival_cost'])), est.SD_D, est.SD_D)
        rows.append((f"est_mhe {c['window_samples']} {c['arrival_cost']}", [f"{r['median']:.2f}", f"{r['max']:.2f}"], _cells(c, 'median_abs_error_d_w', 'max_abs_error_d_w')))
    for c in csv_rows('optimization-extra-b/est_ekf.csv'):
        r = ekf_study(float(c['start_G']))
        rows.append((f"est_ekf {c['start_G']}", [f"{r['ekf']:.3f}", f"{r['batch']:.3f}", f"{r['worst']:.3f}", f"{r['reported']:.5f}", f"{r['actual']:.5f}"],
                     _cells(c, 'ekf_median_G', 'batch_median_G', 'max_abs_diff_G', 'ekf_reported_sd_lnG', 'ekf_actual_sd_lnG')))
    return _compare(rows)


def check_events():
    rows = []
    for c in csv_rows('optimization-extra-b/ev_staircase.csv'):
        r = staircase_row(float(c['dt_h']), c['detect'])
        rows.append((f"ev_staircase {c['dt_h']} {c['detect']}", [str(r['big']), f"{r['zero']:.3f}", str(r['stopped']), f"{r['median_diff']:.1f}", f"{r['min_j']:.2f}"],
                     _cells(c, 'jumps_over_1_yen_of_400', 'zero_gradient_share', 'descents_stopped_in_2_iterations', 'median_diff_to_dt_0.05_located', 'min_j')))
    for c in csv_rows('optimization-extra-b/ev_fd.csv'):
        p, dt, d = float(c['p']), float(c['dt_h']), c['detect']
        rows.append((f"ev_fd {c['p']} {c['dt_h']} {d}", [f'{fd_at(p, dt, d, h):.2f}' for h in (1e-1, 1e-2, 1e-3, 1e-4)], _cells(c, 'h_0.1', 'h_0.01', 'h_0.001', 'h_0.0001')))
    for c in csv_rows('optimization-extra-b/ev_ad.csv'):
        p = float(c['p'])
        rows.append((f"ev_ad {c['p']}", [f"{ad_at(p, 0.25, 'located'):.4f}", f"{fd_at(p, 0.25, 'located', 1e-4):.4f}", f"{ad_at(p, 0.25, 'step end'):.1f}"],
                     _cells(c, 'ad_located', 'central_difference_h1e-4', 'ad_step_end')))
    for c in csv_rows('optimization-extra-b/ad_fd_error.csv'):
        rows.append((f"ad_fd_error {c['h']}", [f"{fd_gap(8, float(c['h'])):.3e}"], _cells(c, 'max_relative_gap_to_adjoint')))
    s = {c['quantity']: c['value'] for c in csv_rows('optimization-extra-b/ad_summary.csv')}
    rows.append(('ad_summary', [f'{ad_gap(8):.3e}', f'{ad_gap(96):.3e}'], [s['ad_gap_n8'], s['ad_gap_n96']]))
    return _compare(rows)
