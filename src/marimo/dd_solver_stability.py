import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/solvers/stability.py と rk.py）で、実行できる Modelica のモデルは無い。OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 安定領域: 自分のモデルの λ·dt は、領域の中か外か

    ページ: [L2-3 安定領域と A 安定・L 安定](../../book/deep-dive/solvers/l2-3-stability-regions.md)（前提: [L1-5 剛性とは](../../book/deep-dive/solvers/l1-5-stiffness.md)）。

    - 動かすもの: 方法（Euler・Heun・RK4・Dormand–Prince 5(4)・後退 Euler・台形則）、λ、z の実部（`λ·dt`）、虚部（振動の速さ）。
    - 見るもの: 安定領域の境界の図に重ねた自分の点 z、1 歩の倍率 `|R(z)|`、200 歩後の大きさ。
    - 確かめること: 点が領域の外に出ると、200 歩後に `|R|^200` で膨らむ。後退 Euler と台形則は、左半平面のどこでも領域の中。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = []
    for _n in ("Euler", "Heun", "RK4", "Dormand-Prince 5(4)"):
        _real, _imag = dd.real_axis_limits(_n)
        _rows.append(f"| {_n} | {_real:.4f} | {_imag:.4f} |")
    _table = "\n".join(_rows)
    mo.md(f"""
    ## スライド 1: 問い

    `der(x) = λ·x` の 1 歩は、`z = λ·dt` だけで決まる倍率 `R(z)` を掛ける。**`|R(z)| ≤ 1` になる `z` の範囲（安定領域）は、方法でどう違うか。**

    | 方法 | 負の実軸の限界 | 虚軸の限界 |
    | --- | --- | --- |
    {_table}

    λ = -1000 の系で陽 Euler の刻みの限界 0.002 s は、`z > -2` のこと。Dormand–Prince なら `z > -3.3066`。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _e, _f = dd.stepper_growth("Euler", -1000.0, 0.0019), dd.stepper_growth("Euler", -1000.0, 0.0021)
    mo.md(f"""
    ## スライド 2: 限界の前後

    λ = -1000 の陽 Euler を 200 歩進めた |x|（x(0) = 1）。

    - dt = 0.0019 s（z = -1.9）: {dd.fmt(_e[0])}。縮む。
    - dt = 0.0021 s（z = -2.1）: {dd.fmt(_f[0])}。膨らむ。

    この値は `|R(z)|^200` と一致する（{dd.fmt(_e[1])}、{dd.fmt(_f[1])}）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _be = dd.stability_point(dd.STABILITY_TABLES["Backward Euler"], complex(-1000.0, 0.0))
    _tr = dd.stability_point(dd.STABILITY_TABLES["Trapezoid"], complex(-1000.0, 0.0))
    mo.md(f"""
    ## スライド 3: 陰的な方法は左半平面のどこでも安定

    `z = -1000` での `|R|`: 後退 Euler {dd.fmt(_be[0])}、台形則 {dd.fmt(_tr[0])}。どちらも 1 以下で、刻みでは縛られない（A 安定）。

    ただし台形則は 1 に近く、速い成分がほとんど消えない（L 安定ではない）。後退 Euler は 0 に近づく（L 安定）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 4: 安定は精度ではない

    領域の中でも、倍率が厳密な `exp(z)` から離れていれば、誤差は大きい。刻みの上限は安定性が、刻みの目安は精度が決める。この 2 つを混ぜない（L1-3、L1-4）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    安定関数の導出・A 安定と L 安定の定義・証明はページにある。ここでは繰り返さない。

    - ページ: [L2-3](../../book/deep-dive/solvers/l2-3-stability-regions.md)
    - 計算: `src/Python/solvers/stability.py`（`amplification`、`real_limit`、`imaginary_limit`、`boundary`、`fixed_step_growth`）
    - 数値の元: `data/solvers/stability_limits.csv`、`stability_stepper.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    method = mo.ui.dropdown(options=list(dd.STABILITY_TABLES), value="RK4", label="方法")
    lam = mo.ui.dropdown(options={f"{x:g} 1/s": x for x in (10.0, 100.0, 1000.0)}, value="1000 1/s", label="減衰の速さ λ（z の実部は -λ·dt）")
    re_z = mo.ui.slider(steps=[round(0.1 * k, 1) for k in range(0, 61)], value=2.9, label="λ·dt（z の実部の大きさ）", show_value=True, full_width=True)
    im_z = mo.ui.slider(steps=[round(0.1 * k, 1) for k in range(0, 41)], value=0.0, label="振動の速さ ω·dt（z の虚部）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話: 自分の z を置く\n\n既定は RK4、λ = 1000、λ·dt = 2.9（dt = 0.0029 s）。ページの `stability_stepper.csv` の行。"),
        mo.hstack([method, lam], justify="start"),
        re_z,
        im_z,
    ])
    return im_z, lam, method, re_z


@app.cell(hide_code=True)
def _(dd, im_z, lam, method, mo, re_z):
    _table = dd.STABILITY_TABLES[method.value]
    _dt = float(f"{re_z.value / lam.value:.10g}")
    _z = complex(-re_z.value, im_z.value)
    _r, _ok = dd.stability_point(_table, _z)
    _real, _imag = dd.real_axis_limits(method.value)
    _real_text = "限界なし（10 まで）" if _real is None else f"{_real:.4f}"
    _imag_text = "限界なし（10 まで）" if _imag is None else f"{_imag:.4f}"
    _parts = [mo.md(f"""
    | dt | z = λ·dt | \\|R(z)\\| | 判定 | 200 歩後の \\|R\\|^200 | 実軸の限界 | 虚軸の限界 |
    | --- | --- | --- | --- | --- | --- | --- |
    | {dd.fmt(_dt)} s | {_z.real:.1f}{_z.imag:+.1f}i | {dd.fmt(_r)} | {"領域の中（減る・保つ）" if _ok else "領域の外（膨らむ）"} | {dd.fmt(_r ** dd.STEPPER_STEPS)} | {_real_text} | {_imag_text} |
    """)]
    if method.value in {t.name for t in dd.rk.TABLES} and _z.imag == 0.0:
        _g, _p = dd.stepper_growth(method.value, -lam.value, _dt)
        _parts.append(mo.md(f"実際に `rk.step` で 200 歩進めた |x| = **{dd.fmt(_g)}**（`|R|^200` = {dd.fmt(_p)} と一致する）。"))
    _svg = dd.region_chart(method.value, _z)
    if _svg is None:
        _parts.append(mo.md("後退 Euler と台形則は、左半平面全体が領域の中なので、境界の図は描かない（`stability.boundary` は原点から半直線で届く陽的な方法の境界用）。"))
    else:
        _parts.append(mo.Html(_svg))
    mo.vstack(_parts)
    return


@app.cell(hide_code=True)
def _(dd, im_z, lam, method, mo, re_z):
    # ページの CSV（data/solvers/）との照合。stability_stepper.csv は λ = -1000 の実数 z だけ
    _dt = float(f"{re_z.value / lam.value:.10g}")
    _hit = None
    if lam.value == 1000.0 and im_z.value == 0.0 and method.value in {t.name for t in dd.rk.TABLES}:
        _hit = dd.pick(dd.csv_rows("solvers/stability_stepper.csv"), method=method.value, dt_s=f"{_dt:g}")
    _lim = dd.pick(dd.csv_rows("solvers/stability_limits.csv"), method=method.value)
    _real, _imag = dd.real_axis_limits(method.value)
    _got = f"{dd.stepper_growth(method.value, -lam.value, _dt)[0]:.4g}" if method.value in {t.name for t in dd.rk.TABLES} else "（陰的な方法）"
    mo.md(f"""
    ## ページの数字との照合

    - `stability_stepper.csv`（λ = 1000 の実数 z、`rk.TABLES` の方法）: 計算 {_got}、CSV は {_hit["abs_x_after_200_steps"] if _hit else "（この組は CSV に無い）"}。
    - `stability_limits.csv`: {method.value} の実軸の限界 計算 {"" if _real is None else f"{_real:.4f}"}、CSV は {_lim["real_axis_limit"] or "（空）"}。虚軸の限界 計算 {"" if _imag is None else f"{_imag:.4f}"}、CSV は {_lim["imag_axis_limit"] or "（空）"}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 多段法の安定領域: [L2-4 多段法](../../book/deep-dive/solvers/l2-4-multistep.md)
    - 刻み制御が安定限界に張りつく様子: [L1-6](../../book/deep-dive/solvers/l1-6-step-control.md)（ノート `dd_solver_step_control.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
