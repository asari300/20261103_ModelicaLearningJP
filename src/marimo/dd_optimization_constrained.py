import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/kkt.py）で、実行できる Modelica のモデルは無い。OpenModelica の動的最適化（Ipopt）の結果は L3-4 のページと data/optimization-om/ の記録にある。ここでは読まない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 制約つき最適化: 罰則・障壁で境界へ寄る経路と、乗数・感度

    ページ: [L2-2 KKT 条件と逐次二次計画法・内点法](../../book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md)。

    - 動かすもの: 罰則の重み μ（大きくする）、障壁のパラメータ μ（小さくする）、拡大ラグランジュ法の μ と反復、制約をゆるめる量 ε。
    - 見るもの: 解の経路（円の外から・内から）、制約の違反と費用の差、ヘッセ行列の条件数、乗数の推定値、ニュートン法の回数、乗数と感度の一致。
    - 確かめること: 罰則法は外から、障壁法は内から解へ寄る。μ を締めるほど条件数が悪くなる（罰則）。乗数の推定値は KKT の乗数に寄り、乗数は制約をゆるめたときの費用の変化率に等しい。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _x, _lam, _f = dd.constrained_reference()
    mo.md(f"""
    ## スライド 1: 問題と解

    f(x, y) = (x − 2)² + 2(y − 1)² を、x² + y² ≤ 1 のもとで最小にする。無制約の最小 (2, 1) は円の外なので、解は円周上にある。解は x = {_x[0]:.4f}、y = {_x[1]:.4f}、f = {_f:.4f}、乗数 λ = {_lam:.4f}。

    KKT 条件の 4 つ（停留・実行可能・乗数が非負・相補性）が、この点で成り立つ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _p = dd.penalty_rows(4)
    mo.md(f"""
    ## スライド 2: 罰則法は外から

    罰則 μ/2 · max(0, g)² を足して μ を 1 から 1e4 まで上げる。違反 g は {" → ".join(dd.sci(r["violation"], 2) for r in _p)}。解は円の外から寄る。乗数の推定値 μ·g は {" → ".join(f"{r['lam_est']:.3f}" for r in _p)}。

    ヘッセ行列の条件数は {" → ".join(f"{r['cond']:.0f}" for r in _p)} と、μ にほぼ比例して悪くなる。解くのが難しくなる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _b = dd.barrier_rows(6)
    mo.md(f"""
    ## スライド 3: 障壁法は内から

    対数障壁 −μ log(−g) を足して μ を 1 から 1e-6 まで下げる。費用の差 f − f* は {" → ".join(dd.sci(r["gap"], 2) for r in _b[::2])}（μ = 1・1e-2・1e-4・1e-6）。解は円の内側から寄り、μ/(−g) が乗数 {dd.constrained_reference()[1]:.3f} に寄る。

    μ に比べて差は 1 倍程度（μ = 1e-6 で差 / μ = {_b[-1]["gap"] / _b[-1]["mu"]:.2f}）。内点法は、この μ を下げる道をたどる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _s = dd.sensitivity_rows()
    mo.md(f"""
    ## スライド 4: 乗数は感度

    制約を g ≤ ε にゆるめたときの最適値の変化 df*/dε を、差分で求める。ε = 0.1・0.01・0.001・0.0001 で {" ・ ".join(f"{d:.4f}" for _, d, _ in _s)}。−λ = {_s[0][2]:.4f} に寄る。

    乗数は「制約をわずかにゆるめると、費用がどれだけの割合で下がるか」。L3-4 の部屋では、上限 6 kW に張り付く 32 区間の乗数の和が、上限を少し上げたときの費用の下がる割合に等しい（1 kW 上げた実際の下がりはそれより小さい。下の対話）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    KKT 条件・罰則法・拡大ラグランジュ法・SQP・対数障壁の式はページにある。ここでは繰り返さない。

    - ページ: [L2-2](../../book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md)
    - 計算: `src/Python/optimization/kkt.py`（`reference`、`sensitivity`、`penalty_path`、`barrier_path`、`augmented_lagrangian`、`sqp`、`Room`、`room_barrier`、`room_kkt`）
    - 数値の元: `data/optimization-l2/kkt_reference.csv`、`kkt_penalty.csv`、`kkt_barrier.csv`、`kkt_auglag.csv`、`kkt_sqp.csv`、`kkt_room_*.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    top = mo.ui.slider(1, 7, step=1, value=4, label="罰則の重み μ を 10^0 から 10^n まで上げる（n）", show_value=True)
    bottom = mo.ui.slider(1, 8, step=1, value=6, label="障壁のパラメータ μ を 10^0 から 10^(-m) まで下げる（m）", show_value=True)
    mo.vstack([
        mo.md("## 対話 1: μ を締める\n\n既定（n = 4、m = 6）はページの `kkt_penalty.csv`（5 行）と `kkt_barrier.csv`（7 行）。大きくすると、罰則法の条件数が桁で悪くなる。"),
        top,
        bottom,
    ])
    return bottom, top


@app.cell(hide_code=True)
def _(bottom, dd, mo, top):
    _p = dd.penalty_rows(top.value)
    _b = dd.barrier_rows(bottom.value)
    _pl = "\n        ".join(f"| {r['mu']:g} | {r['x'][0]:.4f} | {r['x'][1]:.4f} | {dd.sci(r['violation'], 2)} | {r['f']:.4f} | {r['lam_est']:.4f} | {r['cond']:.0f} | {r['steps']} |" for r in _p)
    _bl = "\n        ".join(f"| {r['mu']:g} | {r['x'][0]:.4f} | {r['x'][1]:.4f} | {dd.sci(r['g'], 2)} | {dd.sci(r['gap'], 2)} | {r['lam_est']:.4f} | {r['steps']} |" for r in _b)
    mo.vstack([
        mo.md(f"""
        ### 罰則法（外から）

        | μ | x | y | 違反 g | f | 乗数の推定 μg | 条件数 | ニュートン |
        | --- | --- | --- | --- | --- | --- | --- | --- |
        {_pl}

        ### 障壁法（内から）

        | μ | x | y | g | f − f* | 乗数の推定 μ/(−g) | ニュートン |
        | --- | --- | --- | --- | --- | --- | --- |
        {_bl}
        """),
        mo.Html(dd.path_chart(_p, _b)),
        mo.Html(dd.multiplier_chart(_p, _b)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    al_mu = mo.ui.dropdown(options={f"{m:g}": m for m in (1.0, 10.0, 100.0)}, value="10", label="拡大ラグランジュ法の μ")
    al_it = mo.ui.slider(2, 8, step=1, value=6, label="外側の反復", show_value=True)
    sq_start = mo.ui.dropdown(options={"(1, 1)": (1.0, 1.0), "(0.5, 0.5)": (0.5, 0.5), "(2, 1)": (2.0, 1.0), "(3, 3)": (3.0, 3.0)}, value="(1, 1)", label="SQP の始点")
    mo.vstack([
        mo.md("## 対話 2: μ を大きくせずに済ませる方法\n\n拡大ラグランジュ法は μ を固定して乗数を更新する。SQP は KKT の連立方程式にニュートン法を当てる。既定はページの `kkt_auglag.csv`・`kkt_sqp.csv`。"),
        mo.hstack([al_mu, al_it, sq_start], justify="start"),
    ])
    return al_it, al_mu, sq_start


@app.cell(hide_code=True)
def _(al_it, al_mu, dd, mo, sq_start):
    _a = dd.kkt.augmented_lagrangian(al_mu.value, al_it.value)
    _s = dd.kkt.sqp(sq_start.value, 1.0, 7)
    _al = "\n".join(f"| {r['k']} | {dd.sci(r['violation'], 2)} | {r['lam']:.5f} | {r['steps']} |" for r in _a)
    _sl = "\n".join(f"| {r['k']} | {r['x'][0]:.6f} | {r['x'][1]:.6f} | {r['lam']:.6f} | {dd.sci(r['kkt'], 2)} |" for r in _s)
    mo.md(f"""
    ### 拡大ラグランジュ法（μ = {al_mu.value:g}）

    | 外側 | 違反 g | 乗数 | ニュートン |
    | --- | --- | --- | --- |
    {_al}

    μ を 10 のまま、乗数の更新だけで違反が約 8〜9 分の 1 ずつ減る（罰則法は μ を 10 倍にして初めて 1 桁減る）。

    ### SQP（始点 {sq_start.value}）

    | k | x | y | λ | KKT の残差 |
    | --- | --- | --- | --- | --- |
    {_sl}

    残差は、解の近くで 2 乗に近い速さで減る（局所的な 2 次収束）。始点が遠い（3, 3）と、残差が小さくなり始めるまでの反復が増える。始点 (0, 0) は、制約の勾配が 0 になって解けない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    delta = mo.ui.dropdown(options={f"{d:g} kW": d for d in (0.1, 0.01, 0.001)}, value="0.01 kW", label="上限 6 kW を動かす量 ±Δ")
    mo.vstack([
        mo.md("## 対話 3: 乗数と感度の一致（L3-4 の部屋）\n\n上限 6 kW に張り付いた区間（乗数が正の区間）を固定した KKT の解を、上限 6 ± Δ で作り直し、費用の差から −dJ/d(上限) を求める。乗数の和と一致するはず。"),
        delta,
    ])
    return (delta,)


@app.cell(hide_code=True)
def _(dd, delta, mo):
    _sum, _dj, _min, _n = dd.room_multiplier_check(delta.value)
    mo.md(f"""
    張り付いた区間 {_n}、乗数の最小 {_min:.4f}（正）、乗数の和 {_sum:.4f}、−dJ/d(上限) = {_dj:.4f}、差 {abs(_sum - _dj):.1e}。

    費用 J は 24 時間の合計で、乗数の単位は「1 kW あたりの費用」。Δ を小さくすると差が縮み、丸めの床まで行く。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    run_room = mo.ui.run_button(label="部屋（96 区間）の対数障壁法を動かす（2 秒ほど）")
    mo.vstack([mo.md("## 対話 4: 部屋の障壁法\n\nボタンを押すと、`kkt_room_barrier.csv`（μ = 1 から 1e-7 の 8 行）を計算し直す（`kkt.room_barrier`）。"), run_room])
    return (run_room,)


@app.cell(hide_code=True)
def _(dd, mo, run_room):
    mo.stop(not run_room.value, mo.md("ボタンを押すと表示します。"))
    _rows = dd.room_barrier_live()
    _csv = dd.csv_rows("optimization-l2/kkt_room_barrier.csv")
    _lines = "\n".join(f"| {r['mu']:g} | {r['steps']} | {r['cost']:.6f} | {c['cost']} | {r['lam_max']:.4f} |" for r, c in zip(_rows, _csv))
    mo.md(f"""
    | μ | ニュートン | 費用（この計算） | CSV | 最大の乗数推定 |
    | --- | --- | --- | --- | --- |
    {_lines}

    μ が小さいほど、費用は最小 14.3191 に寄り、ニュートン法の回数は増えない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合（既定の値。kkt.py は random を使わない）
    _pen = dd.csv_rows("optimization-l2/kkt_penalty.csv")
    _bad_pen = [c["mu"] for c, r in zip(_pen, dd.kkt.penalty_path(dd.MUS_PENALTY))
                if (c["x"], c["y"], c["violation"], c["lambda_estimate"], c["cond_hessian"], c["newton_steps"])
                != (f"{r['x'][0]:.6f}", f"{r['x'][1]:.6f}", f"{r['violation']:.3e}", f"{r['lam_est']:.6f}", f"{r['cond']:.1f}", str(r["steps"]))]
    _bar = dd.csv_rows("optimization-l2/kkt_barrier.csv")
    _bad_bar = [c["mu"] for c, r in zip(_bar, dd.kkt.barrier_path(dd.MUS_BARRIER))
                if (c["x"], c["y"], c["g"], c["gap"], c["lambda_estimate"], c["newton_steps"])
                != (f"{r['x'][0]:.6f}", f"{r['x'][1]:.6f}", f"{r['g']:.3e}", f"{r['gap']:.3e}", f"{r['lam_est']:.6f}", str(r["steps"]))]
    _al = dd.csv_rows("optimization-l2/kkt_auglag.csv")
    _bad_al = [c["k"] for c, r in zip(_al, dd.kkt.augmented_lagrangian()) if (c["violation"], c["lambda"], c["newton_steps"]) != (f"{r['violation']:.3e}", f"{r['lam']:.6f}", str(r["steps"]))]
    _sq = dd.csv_rows("optimization-l2/kkt_sqp.csv")
    _bad_sq = [c["k"] for c, r in zip(_sq, dd.kkt.sqp()) if (c["x"], c["y"], c["lambda"], c["kkt_residual"]) != (f"{r['x'][0]:.8f}", f"{r['x'][1]:.8f}", f"{r['lam']:.8f}", f"{r['kkt']:.2e}")]
    _sum, _dj, _, _n = dd.room_multiplier_check(0.01)
    _room = {r["item"]: r["value"] for r in dd.csv_rows("optimization-l2/kkt_room_summary.csv")}
    mo.md(f"""
    ## ページの数字との照合

    - `kkt_penalty.csv`（{len(_pen)} 行）: 一致しない行 {len(_bad_pen)} 件（0 なら全行が一致）。`kkt_barrier.csv`（{len(_bar)} 行）: {len(_bad_bar)} 件。
    - `kkt_auglag.csv`（{len(_al)} 行）: {len(_bad_al)} 件。`kkt_sqp.csv`（{len(_sq)} 行）: {len(_bad_sq)} 件。
    - `kkt_room_summary.csv`: 張り付いた区間 {_n}（CSV {_room["active_upper"]}）、乗数の和 {_sum:.6f}（CSV {_room["nu_sum"]}）、−dJ/d(上限) {_dj:.6f}（CSV {_room["dJ_dcap_central"].lstrip("-")}）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。OpenModelica の `optimize`（Ipopt）の実行は L3-4 のページと `data/optimization-om/` の記録にある。ここにはボタン（`.mo` の実行）も記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 射撃法と選点法: [L2-7](../../book/deep-dive/optimization/l2-7-shooting.md)（ノート `dd_optimization_mpc.py`）
    - 前進感度と随伴: [L2-3](../../book/deep-dive/optimization/l2-3-adjoint.md)（ノート `dd_optimization_sensitivity.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
