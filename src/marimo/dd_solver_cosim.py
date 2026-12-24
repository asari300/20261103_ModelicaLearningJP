import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は、2 つの部品の連成を通信刻みごとに進める玩具の master（src/Python/solvers/cosim.py。Python の計算）で、実行できる Modelica のモデルは無い。FMU・FMPy・preCICE・OMSimulator は動かさない（巻き戻しは 2 つの数の保存で代用している）


@app.cell(hide_code=True)
def _():
    import math
    import marimo as mo
    import _dd_solver as dd

    return dd, math, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 連成の master: 通信刻みとつなぎ方で、誤差と発散の境目はどう動くか

    ページ: [L3-7 マスターアルゴリズムと連成の安定](../../book/deep-dive/solvers/l3-7-master-algorithm.md)（前提: [25 協調シミュレーションの master](../../book/chapters/25-cosimulation.md)）。

    - 動かすもの: つなぎ方（Jacobi 型・Gauss–Seidel 型、入力の保持・外挿、反復）、通信刻み H、熱容量の比 C2/C1、`λ·H`。
    - 見るもの: 通信点の最大誤差と H の両対数の図、反復の回数、一歩の写像の spectral radius（1 を超えたら発散）。
    - 確かめること: 保持は 1 次、外挿と補間・反復は 2 次。部品が Euler の陽的連成は、Jacobi 型なら比によらず `λ·H` が 2 で発散し（Gauss–Seidel 型の限界は比で動く）、部品が厳密なら保持の方式は発散しない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows, _order = dd.cosim.explicit_table()
    _r = _rows[2]
    mo.md(f"""
    ## スライド 1: 問い

    部屋（C1 = 1e6 J/K）と壁（C2 = 4e6 J/K）を G = 100 W/K で結んだ系を、2 つの部品に分けて、通信刻み H ごとにだけ温度を交換して進める。**H をどこまで大きくできるか。つなぎ方で何が変わるか。**

    H = {_r[0]:g} s（{_r[1]} 刻み）の最大誤差: Jacobi 保持 {dd.fmt(_r[2]["jacobi-hold"])} K、Gauss–Seidel 保持 {dd.fmt(_r[2]["gs-hold"])} K、Jacobi 外挿 {dd.fmt(_r[2]["jacobi-linear"])} K、外挿と補間 {dd.fmt(_r[2]["gs-linear"])} K。
    """)
    return


@app.cell(hide_code=True)
def _(dd, math, mo):
    _rows, _order = dd.cosim.explicit_table()
    _imp = [dd.cosim_implicit("gs", h) for h in (500.0, 250.0)]
    mo.md(f"""
    ## スライド 2: 次数

    H = 500 s と 250 s の誤差の比から測った傾き: Jacobi 保持 {_order["jacobi-hold"]:.2f}、Gauss–Seidel 保持 {_order["gs-hold"]:.2f}（1 次）、Jacobi 外挿 {_order["jacobi-linear"]:.2f}、外挿と補間 {_order["gs-linear"]:.2f}（2 次）。反復の連成は {math.log2(_imp[0][0] / _imp[1][0]):.2f}（2 次）。

    H = {_rows[-1][0]:g} s の最大誤差は、Jacobi 保持 {dd.fmt(_rows[-1][2]["jacobi-hold"])} K に対して、Jacobi 外挿 {dd.fmt(_rows[-1][2]["jacobi-linear"])} K。入力を凍らせるより、直線で延ばすだけで、誤差が約 {_rows[-1][2]["jacobi-hold"] / _rows[-1][2]["jacobi-linear"]:.0f} 倍小さい。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lim = {s: dd.cosim.stability_limit(s, 4.0) for s in ("jacobi-euler", "gs-euler", "jacobi-linear", "jacobi-hold")}
    _show = lambda x: "20 まで限界なし" if x is None else f"{x:.2f}"
    mo.md(f"""
    ## スライド 3: 発散の境目

    C2/C1 = 4 のとき、一歩の写像が発散し始める `λ·H`（λ = G(1/C1 + 1/C2)）。

    | つなぎ方 | 限界 `λ·H` |
    | --- | --- |
    | Jacobi 型、部品は Euler 1 回 | {_show(_lim["jacobi-euler"])} |
    | Gauss–Seidel 型、部品は Euler 1 回 | {_show(_lim["gs-euler"])} |
    | Jacobi 型、部品は厳密、1 次外挿 | {_show(_lim["jacobi-linear"])} |
    | Jacobi 型、部品は厳密、保持 | {_show(_lim["jacobi-hold"])} |

    部品が Euler の Jacobi 型は、比によらず 05 章の陽 Euler の限界 `λ·H < 2` と同じ。Gauss–Seidel 型の限界は比で動く（この比 4 の値は上の表）。Jacobi 型の 1 次外挿は、保持より安定の余裕が減る（限界は C2/C1 が大きいほど広がる）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _n = [dd.cosim_implicit(m, 1000.0) for m in ("jacobi", "gs")]
    mo.md(f"""
    ## スライド 4: 反復と、巻き戻せない FMU

    1 刻みを、終わりの値が変わらなくなるまで、保存した状態から繰り返すと（陰的な連成）、誤差は 2 次で小さくなる。H = 1000 s の 1 刻みの反復回数は、Jacobi 型で平均 {_n[0][1]:.2f}（最大 {_n[0][2]}）、Gauss–Seidel 型で平均 {_n[1][1]:.2f}（最大 {_n[1][2]}）。

    巻き戻し（保存した状態に戻る）はここでは 2 つの数の保存。FMU で戻せるかは能力フラグ次第で、ここでは動かしていない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出・FMI の能力フラグ・可変の通信刻みはページにある。ここでは繰り返さない。

    - ページ: [L3-7](../../book/deep-dive/solvers/l3-7-master-algorithm.md)、[25 章](../../book/chapters/25-cosimulation.md)
    - 計算: `src/Python/solvers/cosim.py`（`run_explicit`、`run_implicit`、`step_matrix`、`spectral_radius`、`stability_limit`、`analytic_limit`）
    - 数値の元: `data/solver-cosim/explicit_error.csv`、`implicit_iterations.csv`、`stability_limits.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    scheme = mo.ui.dropdown(
        options={**{dd.COSIM_LABEL[s]: s for s in dd.cosim.SCHEMES}, "反復（Jacobi 型）": "implicit-jacobi", "反復（Gauss–Seidel 型）": "implicit-gs"},
        value="Jacobi 型・保持", label="つなぎ方")
    step = mo.ui.slider(steps=sorted(dd.cosim.H_LIST), value=1000.0, label="通信刻み H（s）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: つなぎ方と通信刻みを選ぶ\n\n部品は 1 刻みを厳密に進めるので、誤差は連成だけから出る。16000 s までの最大誤差。"),
        scheme,
        step,
    ])
    return scheme, step


@app.cell(hide_code=True)
def _(dd, math, mo, scheme, step):
    _h = step.value
    if scheme.value.startswith("implicit-"):
        _mode = scheme.value.split("-")[1]
        _err, _mean, _max = dd.cosim_implicit(_mode, _h)
        _tail = f"1 刻みの反復回数は平均 {_mean:.2f}、最大 {_max}。"
        _half = dd.cosim_implicit(_mode, _h / 2)[0] if _h > 250.0 else None
    else:
        _err = dd.cosim_error(scheme.value, _h)
        _tail = ""
        _half = dd.cosim_error(scheme.value, _h / 2) if _h > 250.0 else None
    _ratio = f"{_err / _half:.2f}（傾き {math.log2(_err / _half):.2f}）" if _half else "（これより細かい H は表に無い）"
    mo.vstack([
        mo.md(f"""
        | H | 刻み数 | 最大誤差 K | H/2 の最大誤差との比 |
        | --- | --- | --- | --- |
        | {_h:g} s | {round(dd.cosim.T_END / _h)} | {dd.fmt(_err)} | {_ratio} |

        {_tail}比が 2 に近ければ 1 次、4 に近ければ 2 次。
        """),
        mo.Html(dd.cosim_chart(_h)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    stab_scheme = mo.ui.dropdown(
        options={dd.COSIM_LABEL[s]: s for s in ("jacobi-euler", "gs-euler", "jacobi-linear", "jacobi-hold", "gs-hold", "gs-linear")},
        value="Gauss-Seidel 型・部品は Euler 1 回", label="つなぎ方（部品の積分も含む）")
    ratio = mo.ui.dropdown(options={f"{x:g}": x for x in dd.cosim.RATIOS}, value="4", label="熱容量の比 C2/C1")
    lamh = mo.ui.slider(steps=[round(0.25 * k, 2) for k in range(1, 81)], value=6.5, label="結合の強さ λ·H", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 発散の境目を探す\n\n`λ·H`（λ = G(1/C1 + 1/C2)）を動かし、一歩の写像の spectral radius が 1 を超えるところを探す。既定は Gauss–Seidel 型・部品は Euler、C2/C1 = 4（限界 6.25）の少し外。"),
        mo.hstack([stab_scheme, ratio], justify="start"),
        lamh,
    ])
    return lamh, ratio, stab_scheme


@app.cell(hide_code=True)
def _(dd, lamh, mo, ratio, stab_scheme):
    _c1 = dd.cosim.C1
    _unit = dd.cosim.lam(_c1, ratio.value * _c1)
    _h = lamh.value / _unit
    _rho, _x = dd.cosim_stability(stab_scheme.value, ratio.value, _h)
    _limit = dd.cosim.stability_limit(stab_scheme.value, ratio.value)
    _analytic = dd.cosim.analytic_limit(stab_scheme.value, ratio.value) if stab_scheme.value.endswith("-euler") else None
    mo.md(f"""
    | `λ·H` | 通信刻み H | spectral radius | 判定 | 数値で探した限界 `λ·H` | 式から出した限界 |
    | --- | --- | --- | --- | --- | --- |
    | {_x:.2f} | {_h:.4g} s | {_rho:.4f} | {"1 以下（発散しない）" if _rho < 1.0 - 1e-9 else "1 を超える（発散する）"} | {"20 まで限界なし" if _limit is None else f"{_limit:.4f}"} | {"（Euler の式なし）" if _analytic is None else f"{_analytic:.4f}"} |

    部品が厳密で入力を保持する方式は、`λ·H` を大きくしても spectral radius が 1 を超えない（誤差だけが増える）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, lamh, mo, ratio, scheme, stab_scheme, step):
    # ページの CSV（data/solver-cosim/）との照合
    _ex = dd.pick(dd.csv_rows("solver-cosim/explicit_error.csv"), H_s=f"{step.value:g}")
    _it = dd.pick(dd.csv_rows("solver-cosim/implicit_iterations.csv"), H_s=f"{step.value:g}")
    _lim = dd.pick(dd.csv_rows("solver-cosim/stability_limits.csv"), scheme=stab_scheme.value, C2_over_C1=f"{ratio.value:g}")
    _limit = dd.cosim.stability_limit(stab_scheme.value, ratio.value)
    _col = {"jacobi-hold": "jacobi_hold_max_K", "gs-hold": "gs_hold_max_K", "jacobi-linear": "jacobi_linear_max_K", "gs-linear": "gs_linear_max_K"}
    if scheme.value in _col:
        _mine, _csv = f"{dd.cosim_error(scheme.value, step.value):.6g}", _ex[_col[scheme.value]]
    else:
        _mode = scheme.value.split("-")[1]
        _mine, _csv = f"{dd.cosim_implicit(_mode, step.value)[0]:.6g}", _it["max_error_K"]
    mo.md(f"""
    ## ページの数字との照合

    - 対話 1（{step.value:g} s、選んだつなぎ方）: 計算 {_mine}、CSV は {_csv}。
    - 対話 2（限界 `λ·H`）: 計算 {"空（20 まで限界なし）" if _limit is None else f"{_limit:.4f}"}、`stability_limits.csv` は {(_lim["lam_H_max"] or "空（20 まで限界なし）") if _lim else "（この組は CSV に無い）"}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の玩具の master で、実行できる Modelica のモデルは無い。実際の連成（preCICE と OpenFOAM、FMU どうし）は CI の記録（25・26 章、L3-7 の本文）で、このノートでは動かさない。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 25 章のノート: `ch25_cosim_step.py`（通信刻みと代数ループ）
    - 状態を戻せない FMU でできないこと: [L3-7 の反復と巻き戻しの節](../../book/deep-dive/solvers/l3-7-master-algorithm.md)
    """)
    return


if __name__ == "__main__":
    app.run()
