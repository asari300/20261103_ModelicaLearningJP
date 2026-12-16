import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/sensitivity.py と adjoint.py）で、実行できる Modelica のモデルは無い。OpenModelica の前進感度は L3-3 のページ（手元の記録）にある


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 感度: 差分の刻みの谷と、パラメータ数に対する費用

    ページ: [L1-2 感度解析の入口](../../book/deep-dive/optimization/l1-2-sensitivity.md)、[L2-3 前進感度と随伴法](../../book/deep-dive/optimization/l2-3-adjoint.md)。

    - 動かすもの: 差分の刻み h（10 の何乗か）、Morris の軌跡の本数と乱数の種、パラメータの数 N、前進感度の RK4 の刻み数。
    - 見るもの: 前進差分・中心差分の相対誤差（谷）、Morris の mu\\*・sigma の並び、1 回の勾配に必要なモデルを通す回数。
    - 確かめること: 刻みは小さいほど良いわけではない（打ち切り誤差と丸め誤差の谷がある）。差分と前進感度の費用は N に比例して増え、随伴は N によらない。Morris の順位は種で入れ替わりうる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = dd.fd_scan()
    _f = min(_rows, key=lambda r: r[2])
    _c = min(_rows, key=lambda r: r[3])
    mo.md(f"""
    ## スライド 1: 刻みは小さいほど良いか

    1R1C の部屋の無次元感度 S_G を、刻み h の差分で求めて閉形式と比べる。誤差が最小なのは、前進差分で h = {_f[1]:.1e}（誤差 {_f[2]:.1e}）、中心差分で h = {_c[1]:.1e}（誤差 {_c[3]:.1e}）。

    h が大きいと打ち切り誤差、小さいと丸め誤差が効く。谷の底は、前進が機械イプシロンの平方根、中心が 3 乗根の付近。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows, _runs = dd.morris_rows(12, dd.sens.SEED)
    _top = max(_rows, key=lambda r: r["mu_e"])
    mo.md(f"""
    ## スライド 2: 5 つのうち、何を動かすか

    36 章の MPC の部屋の 5 つのパラメータを、Morris 法（12 本の軌跡、{_runs} 回の計算）で選別する。電力量への mu\\* が最大なのは {_top["name"]}（{_top["mu_e"]:.2f} kWh）。

    mu\\* は効きの大きさ、sigma は他のパラメータとの相互作用や非線形の目安。**軌跡は乱数で選ぶので、種を変えると値と順位が動く**（下の対話）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.count_row(96)
    mo.md(f"""
    ## スライド 3: パラメータが 96 個あるとき

    L3-4 の部屋（96 区間）の勾配 1 回に、モデルを通す回数: 中心差分 {_r["fd_central"]}、前進感度 {_r["forward"]}、随伴 {_r["adjoint"]}。

    随伴は、後ろ向きの 1 回を足すだけで、全パラメータの勾配が出る。N = 1 では、前進差分・前進感度・随伴のどれも 192 回で同じ。N が増えると差が開く。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.rk4_row(20)
    mo.md(f"""
    ## スライド 4: 前進感度は微分方程式を解く

    感度 S = dT/dp は、状態と一緒に積分できる。RK4 の 20 刻みで t = tau の S_G の閉形式との相対誤差は {_r["err_g"]:.1e}。刻みを倍にすると、4 次なので誤差は約 1/16。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    誤差の式・Morris の定義・随伴の導出はページにある。ここでは繰り返さない。

    - ページ: [L1-2](../../book/deep-dive/optimization/l1-2-sensitivity.md)、[L2-3](../../book/deep-dive/optimization/l2-3-adjoint.md)
    - 計算: `src/Python/optimization/sensitivity.py`（`fd_errors`、`morris`、`room_morris`）、`src/Python/optimization/adjoint.py`（`step_study`、`count_study`）
    - 数値の元: `data/optimization/fd_step_scan.csv`、`morris.csv`、`data/optimization-l2b/adj_counts.csv`、`adj_rk4_steps.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    expo = mo.ui.slider(1.0, 14.0, step=0.5, value=7.0, label="刻み h = 10^(-指数)", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 差分の刻みを動かす\n\n指数 1 は h = 0.1、14 は h = 1e-14。谷の底へ動かして、両側で誤差が増えることを見る。"),
        expo,
    ])
    return (expo,)


@app.cell(hide_code=True)
def _(dd, expo, mo):
    _row = dd.sens.fd_errors([expo.value])[0]
    _scan = dd.fd_scan()
    mo.vstack([
        mo.md(f"""
        h = {_row[1]:.2e} のとき、前進差分の相対誤差 {_row[2]:.2e}、中心差分 {_row[3]:.2e}。
        全体の最小は、前進 {min(r[2] for r in _scan):.2e}、中心 {min(r[3] for r in _scan):.2e}。
        """),
        mo.Html(dd.fd_chart(expo.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    r_paths = mo.ui.slider(4, 24, step=2, value=12, label="Morris の軌跡の本数 r", show_value=True)
    seed = mo.ui.number(0, 9999, step=1, value=127, label="乱数の種（ページは 127）")
    mo.vstack([
        mo.md("## 対話 2: Morris の軌跡を選び直す\n\n計算の回数は r × (k + 1)（k = 5）。既定（r = 12、種 127）はページの表。"),
        mo.hstack([r_paths, seed], justify="start"),
    ])
    return r_paths, seed


@app.cell(hide_code=True)
def _(dd, mo, r_paths, seed):
    _rows, _runs = dd.morris_rows(r_paths.value, int(seed.value))
    _lines = "\n".join(
        f"| {r['name']} {r['range'][0]:g}〜{r['range'][1]:g} {r['unit']} | {r['mu_e']:.2f} | {r['sd_e']:.2f} | {r['mu_d']:.2f} | {r['sd_d']:.2f} |" for r in _rows)
    _seeds = [int(seed.value) + k for k in range(5)]
    _ranks = "\n".join(f"| {s} | " + " > ".join(dd.morris_rank(r_paths.value, s)) + " |" for s in _seeds)
    mo.md(f"""
    計算 {_runs} 回。

    | パラメータ | mu\\*（電力量 kWh） | sigma（電力量） | mu\\*（逸脱 K h） | sigma（逸脱） |
    | --- | --- | --- | --- | --- |
    {_lines}

    ### 種を 5 通り変えたときの、電力量への mu\\* の順位

    | 種 | 順位（大きい順） |
    | --- | --- |
    {_ranks}

    順位が入れ替わるなら、その差は軌跡の選び方の揺れ。結論には r を増やして確かめる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    npar = mo.ui.dropdown(options={str(n): n for n in dd.ADJOINT_GROUPS}, value="8", label="パラメータの数 N（96 区間の熱量を N 個の区間定数にする）")
    rk = mo.ui.dropdown(options={str(n): n for n in (5, 10, 20, 40, 80)}, value="20", label="前進感度の RK4 の刻み数")
    mo.vstack([
        mo.md("## 対話 3: 勾配 1 回の費用と、前進感度の刻み\n\nN = 1・2・4・8・16・32・96 の各行がページの表（`adj_counts.csv`）。"),
        mo.hstack([npar, rk], justify="start"),
    ])
    return npar, rk


@app.cell(hide_code=True)
def _(dd, mo, npar, rk):
    _r = dd.count_row(npar.value)
    _k = dd.rk4_row(rk.value)
    mo.vstack([
        mo.md(f"""
        N = {npar.value}: 前進差分 {_r["fd_forward"]}、中心差分 {_r["fd_central"]}、前進感度 {_r["forward"]}、随伴 {_r["adjoint"]}（モデルを通す回数）。随伴との勾配の差（相対）: 前進感度 {_r["gap_forward"]:.1e}、中心差分 {_r["gap_central"]:.1e}。

        前進感度（RK4 {rk.value} 刻み、t = tau）: S_G の相対誤差 {_k["err_g"]:.2e}、S_C {_k["err_c"]:.2e}。
        """),
        mo.Html(dd.count_chart(dd.adjoint.count_study(), npar.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。差分・随伴・前進感度は random() も shuffle も使わない。Morris は choice と shuffle を使うので、一致の数だけ表示する
    _scan = dd.csv_rows("optimization/fd_step_scan.csv")
    _bad_fd = [c["exponent_of_h"] for c, r in zip(_scan, dd.fd_scan())
               if (c["relative_step"], c["forward_rel_error"], c["central_rel_error"]) != (f"{r[1]:.3e}", f"{r[2]:.3e}", f"{r[3]:.3e}")]
    _cnt = dd.csv_rows("optimization-l2b/adj_counts.csv")
    _bad_cnt = [c["parameters"] for c, r in zip(_cnt, dd.adjoint.count_study())
                if (c["fd_forward"], c["fd_central"], c["forward_sensitivity"], c["adjoint"]) != (str(r["fd_forward"]), str(r["fd_central"]), str(r["forward"]), str(r["adjoint"]))]
    _steps = dd.csv_rows("optimization-l2b/adj_rk4_steps.csv")
    _bad_rk = [c["steps"] for c in _steps if f"{dd.rk4_row(int(c['steps']))['sg']:.8f}" != c["S_G"]]
    _m = dd.csv_rows("optimization/morris.csv")
    _live, _ = dd.morris_rows(12, 127)
    _match = dd.csv_match(
        (f"{x:.3f}", c[k]) for r, c in zip(_live, _m) for x, k in ((r["mu_e"], "mu_star_energy_kwh"), (r["sd_e"], "sigma_energy_kwh"), (r["mu_d"], "mu_star_deviation_kh"), (r["sd_d"], "sigma_deviation_kh")))
    mo.md(f"""
    ## ページの数字との照合

    - `fd_step_scan.csv`（{len(_scan)} 行）: 一致しない行 {len(_bad_fd)} 件（0 なら全行が一致）。
    - `adj_counts.csv`（{len(_cnt)} 行）: 一致しない行 {len(_bad_cnt)} 件。
    - `adj_rk4_steps.csv`（{len(_steps)} 行の S_G）: 一致しない行 {len(_bad_rk)} 件。
    - `morris.csv`（5 パラメータ × 4 列、`choice` と `shuffle` を使う。版で列が変わりうる）: {_match[1]} 個のうち {_match[0]} 個が一致（全部でなければ、この版の乱数の列は CSV を作った 3.14.7 と違う。ページの数字は CSV 側が正）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。OpenModelica の前進感度（`--calculateSensitivities`）は L3-3 のページの手元の記録にある。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - パラメータ推定: [L1-3](../../book/deep-dive/optimization/l1-3-identification.md)（ノート `dd_optimization_identify.py`）
    - 掃引と実験計画: [L1-1](../../book/deep-dive/optimization/l1-1-sweep-and-doe.md)（ノート `dd_optimization_sweep.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
