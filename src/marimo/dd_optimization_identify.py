import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/identify.py・lsq.py・bayes.py）で、実行できる Modelica のモデルは無い。OpenModelica のパラメータ推定（OMSysIdent）は L3-5 のページにある（動かしていない）


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 同定: 観測の窓と雑音で、推定値・条件数・信用区間はどう変わるか

    ページ: [L1-3 パラメータ推定（同定）の入口](../../book/deep-dive/optimization/l1-3-identification.md)、[L2-1 最小二乗の QR 分解と特異値分解](../../book/deep-dive/optimization/l2-1-least-squares-qr-svd.md)、[L2-5 ベイズ推定と事後分布](../../book/deep-dive/optimization/l2-5-bayes.md)。

    - 動かすもの: 観測の窓の長さ、雑音の大きさ（33 章の ±0.2 K の倍率）、雑音の種。
    - 見るもの: 推定した G・C、条件数、予測した相対標準偏差と 95 % 区間、種を変えたときの推定値の散らばり、正規方程式と QR の差。
    - 確かめること: 窓が短いと G と C は決まらない（条件数が大きく、区間が広い）。1 回の推定値は真の値からずれて、区間の内側にあっても外にもある。種を変えるとずれ方が変わる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _w = dd.window_table()
    mo.md(f"""
    ## スライド 1: 窓を短くすると

    1R1C の部屋（真の値 G = 100 W/K、C = 1e6 J/K）の階段応答を 600 s ごとに測る。窓 {_w[0]["window"]} s（{_w[0]["points"]} 点）の条件数は {_w[0]["cond"]:.1f}、予測した相対標準偏差は G で {_w[0]["sd_g"] * 100:.0f} %、C で {_w[0]["sd_c"] * 100:.1f} %。窓 {_w[-1]["window"]} s（{_w[-1]["points"]} 点）では条件数 {_w[-1]["cond"]:.2f}、G で {_w[-1]["sd_g"] * 100:.2f} %。

    G と C は強い負の相関（窓 {_w[0]["window"]} s で {_w[0]["rho"]:.2f}）を持つ。G を上げて C を下げても、短い窓の応答はほとんど変わらない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _f = dd.window_fit(3600)
    mo.md(f"""
    ## スライド 2: 1 回の推定値

    窓 3600 s、種 33（ページのデータ）の推定は G = {_f["g"]:.2f}、C = {_f["c"]:.0f}。真の値（100、1e6）から G で {(_f["g"] / 100 - 1) * 100:+.0f} %、C で {(_f["c"] / 1e6 - 1) * 100:+.1f} %。予測した相対標準偏差（G で {_f["sd_g"] * 100:.0f} %）の範囲に入っている。

    **これは 1 回の結果**。同じ窓でも種を変えると推定値は動く（下の対話）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.lsq_window_rows()
    mo.md(f"""
    ## スライド 3: 正規方程式と QR

    窓 {_r[0]["window"]} s のヤコビ行列は条件数 {_r[0]["cond"]:.1f}（特異値 {_r[0]["s1"]:.2f} と {_r[0]["s2"]:.3f}）。正規方程式は条件数を 2 乗するが、この大きさでは正規方程式の解と QR の解の差は {max(x["normal_vs_qr"] for x in _r):.0e} 以下で、見分けがつかない。

    差が出るのは、次数を上げて条件数が 3.7e6（次数 8）〜4.9e7（次数 9）に届く多項式の当てはめ（下の表）。次数 9 の格子では、正規方程式は約 3 桁、QR は約 9 桁。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _p = dd.posterior_row(3600)
    mo.md(f"""
    ## スライド 4: 区間は事前分布で変わる

    窓 3600 s の相対標準偏差は、平坦な事前分布で G が {_p["flat_sd_g"] * 100:.1f} %、広い正規事前分布（各パラメータで係数 e）で {_p["post_sd_g"] * 100:.1f} %。C は {_p["flat_sd_c"] * 100:.2f} % と {_p["post_sd_c"] * 100:.2f} %。

    最尤推定は G = {_p["mle_g"]:.1f}、事後分布の最頻値（MAP）は {_p["map_g"]:.1f}。事前分布は、データが少ない向き（G）だけを引き寄せる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    ガウス・ニュートン法・条件数・QR・ベイズ推定の式はページにある。ここでは繰り返さない。

    - ページ: [L1-3](../../book/deep-dive/optimization/l1-3-identification.md)、[L2-1](../../book/deep-dive/optimization/l2-1-least-squares-qr-svd.md)、[L2-5](../../book/deep-dive/optimization/l2-5-bayes.md)
    - 計算: `src/Python/optimization/identify.py`（`gauss_newton`、`window_table`）、`lsq.py`（`window_study`、`polynomial_study`）、`bayes.py`（`subset`、`linear_study`）
    - 数値の元: `data/optimization/window.csv`、`data/optimization-l2/lsq_window.csv`、`lsq_poly.csv`、`data/optimization-l2c/bayes_linear.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    window = mo.ui.dropdown(options={f"{w} s": w for w in dd.WINDOWS}, value="3600 s", label="観測の窓の長さ")
    scale = mo.ui.slider(0.25, 3.0, step=0.25, value=1.0, label="雑音の倍率（1 = 33 章の ±0.2 K）", show_value=True)
    seed = mo.ui.number(0, 999, step=1, value=dd.SEED33, label="雑音の種（ページは 33）")
    mo.vstack([
        mo.md("## 対話 1: 窓・雑音・種を選ぶ\n\n既定（3600 s・倍率 1・種 33）はページと同じデータ。減衰つきガウス・ニュートン法で (G, C) を当てはめる。"),
        mo.hstack([window, scale, seed], justify="start"),
    ])
    return scale, seed, window


@app.cell(hide_code=True)
def _(dd, mo, scale, seed, window):
    import math as _math

    _f = dd.window_fit(window.value, scale.value, int(seed.value))
    _s = int(seed.value)
    _fits = dd.seed_fits(window.value, scale.value, range(_s, _s + 8))
    _lines = "\n        ".join(f"| {s} | " + ("推定できない | - | -" if _math.isnan(g) else f"{g:.2f} | {c:.0f} | {'内' if abs(g / 100 - 1) <= dd.Z95 * _f['sd_g'] else '外'}") + " |" for s, g, c in _fits)
    _gs = [g for _, g, _ in _fits if not _math.isnan(g)]
    _note = "。点が少ない窓では、G が 0 に落ちて推定できない種がある（その種の行は「推定できない」）" if len(_gs) < len(_fits) or _f["failed"] else ""
    mo.vstack([
        mo.md(f"""
        窓 {window.value} s（{_f["n"]} 点）、雑音 {scale.value:g} 倍、種 {_s}。

        | 推定した G W/K | 推定した C J/K | 条件数 | G の相対標準偏差（予測） | C の相対標準偏差 | 相関 | 反復 |
        | --- | --- | --- | --- | --- | --- | --- |
        | {_f["g"]:.2f} | {_f["c"]:.0f} | {_f["cond"]:.2f} | {_f["sd_g"] * 100:.2f} % | {_f["sd_c"] * 100:.2f} % | {_f["rho"]:.2f} | {_f["iterations"]} |

        95 % 区間（真の値の周りの線形近似）: G は {_f["g_lo"]:.1f}〜{_f["g_hi"]:.1f}、C は {_f["c_lo"]:.0f}〜{_f["c_hi"]:.0f}。

        ### 種を 8 通り変える（{_s}〜{_s + 7}）

        | 種 | G | C | G は真の値 100 の 95 % 区間の内か |
        | --- | --- | --- | --- |
        {_lines}

        G の最小〜最大は {f"{min(_gs):.1f}〜{max(_gs):.1f}" if _gs else "-"}。1 つの種だけでは、この散らばりが見えない{_note}。
        """),
        mo.Html(dd.window_chart(dd.window_table(), window.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.lsq_window_rows()
    _lines = "\n".join(f"| {r['window']} | {r['points']} | {r['s1']:.2f} | {r['s2']:.4f} | {r['cond']:.1f} | ({r['weak_g']:.2f}, {r['weak_c']:+.2f}) | {r['normal_vs_qr']:.1e} |" for r in _r)
    _csv = [c for c in dd.csv_rows("optimization-l2/lsq_poly.csv") if c["design"] == "grid100"]
    _plines = "\n".join(f"| {c['degree']} | {float(c['cond_a']):.1e} | {float(c['cond_ata']):.1e} | {float(c['err_normal']):.1e} | {float(c['err_qr']):.1e} | {float(c['err_svd']):.1e} |" for c in _csv)
    mo.md(f"""
    ## 対話 2: 正規方程式と QR の差（窓の表は計算、多項式の表は CSV の値）

    ### 窓ごとのヤコビ行列（L2-1、計算）

    | 窓 s | 点 | 特異値 1 | 特異値 2 | 条件数 | 弱い向き (ln G, ln C) | 正規方程式と QR の解の差（相対） |
    | --- | --- | --- | --- | --- | --- | --- |
    {_lines}

    ### 10 × 10 の格子の多項式（L1-10 の室、CSV の値）

    | 次数 | cond(A) | cond(AᵀA) | 誤差 正規方程式 | 誤差 QR | 誤差 SVD |
    | --- | --- | --- | --- | --- | --- |
    {_plines}

    正規方程式の誤差は cond(A)² とともに悪くなる（ε κ² は上限の目安で、実測は 2 桁以上小さい）。QR・SVD はそれよりずっとゆるやかに悪くなる。誤差は 90 桁の基準解との相対比。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    run_poly = mo.ui.run_button(label="多項式の表を作り直す（3〜4 秒）")
    mo.vstack([mo.md("### 作り直す\n\n上の多項式の表を、その場で計算し直す（`lsq.polynomial_study`、90 桁の基準解つき）。"), run_poly])
    return (run_poly,)


@app.cell(hide_code=True)
def _(dd, mo, run_poly):
    mo.stop(not run_poly.value, mo.md("ボタンを押すと表示します。"))
    _rows = [r for r in dd.lsq_poly_live() if r["design"] == "grid100"]
    _csv = [c for c in dd.csv_rows("optimization-l2/lsq_poly.csv") if c["design"] == "grid100"]
    _same = sum(f"{r['normal']:.2e}" == c["err_normal"] and f"{r['qr']:.2e}" == c["err_qr"] for r, c in zip(_rows, _csv))
    _lines = "\n".join(f"| {r['degree']} | {r['cond']:.1e} | {r['normal']:.1e} | {r['qr']:.1e} | {r['svd']:.1e} |" for r in _rows)
    mo.md(f"""
    | 次数 | cond(A) | 誤差 正規方程式 | 誤差 QR | 誤差 SVD |
    | --- | --- | --- | --- | --- |
    {_lines}

    CSV の {len(_csv)} 行のうち、正規方程式と QR の誤差が 3 桁まで一致した行: {_same}。誤差は丸めの影響を受けるので、機種や版で末尾の桁が違いうる。桁数（オーダー）が同じなら結論は変わらない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合（既定の値）。乱数は random() だけで、版によらない
    _win = dd.csv_rows("optimization/window.csv")
    _bad_win = [c["window_s"] for c, r in zip(_win, dd.window_table())
                if (c["points"], c["condition_number"], c["predicted_sd_g_percent"], c["predicted_sd_c_percent"], c["correlation"])
                != (str(r["points"]), f"{r['cond']:.3f}", f"{r['sd_g'] * 100:.3f}", f"{r['sd_c'] * 100:.3f}", f"{r['rho']:.3f}")]
    _lw = dd.csv_rows("optimization-l2/lsq_window.csv")
    _bad_lw = [c["window_s"] for c, r in zip(_lw, dd.lsq_window_rows())
               if (c["sigma_1"], c["sigma_2"], c["cond"], c["weak_ln_g"], c["weak_ln_c"]) != (f"{r['s1']:.4f}", f"{r['s2']:.4f}", f"{r['cond']:.2f}", f"{r['weak_g']:.4f}", f"{r['weak_c']:.4f}")]
    _bl = dd.csv_rows("optimization-l2c/bayes_linear.csv")
    _bad_bl = []
    for c in _bl:
        p = dd.posterior_row(int(c["window_s"]))
        if (c["sd_G_flat_pct"], c["sd_C_flat_pct"], c["sd_G_prior_pct"], c["sd_C_prior_pct"], c["mle_G"], c["mle_C"], c["map_G"], c["map_C"]) != (
                f"{p['flat_sd_g'] * 100:.2f}", f"{p['flat_sd_c'] * 100:.2f}", f"{p['post_sd_g'] * 100:.2f}", f"{p['post_sd_c'] * 100:.2f}",
                f"{p['mle_g']:.2f}", f"{p['mle_c']:.0f}", f"{p['map_g']:.2f}", f"{p['map_c']:.0f}"):
            _bad_bl.append(c["window_s"])
    mo.md(f"""
    ## ページの数字との照合

    - `window.csv`（{len(_win)} 窓）: 一致しない行 {len(_bad_win)} 件（0 なら全行が一致）。
    - `lsq_window.csv`（{len(_lw)} 窓、特異値・条件数・弱い向き）: 一致しない行 {len(_bad_lw)} 件。
    - `bayes_linear.csv`（{len(_bl)} 窓、標準偏差・最尤・MAP。種 33 の `random()` だけで版によらない）: 一致しない行 {len(_bad_bl)} 件。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験（33 章の 1R1C と合成データ）で、実行できる Modelica のモデルは無い。ここにはボタン（`.mo` の実行）も記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 探索法と初期点: [L1-4](../../book/deep-dive/optimization/l1-4-search-methods.md)（ノート `dd_optimization_search.py`）
    - 制約つきの最適化: [L2-2](../../book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md)（ノート `dd_optimization_constrained.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
