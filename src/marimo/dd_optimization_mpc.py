import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/horizon.py と shooting.py）で、実行できる Modelica のモデルは無い。OpenModelica の動的最適化は L3-4 のページ（手元の記録）にある


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # MPC と射撃法: 予測区間の長さと、不安定な系での単一射撃

    ページ: [L1-9 多ステップの MPC](../../book/deep-dive/optimization/l1-9-multistep-mpc.md)、[L2-7 単一射撃・多重射撃・直接選点法](../../book/deep-dive/optimization/l2-7-shooting.md)。

    - 動かすもの: 予測区間 N（0.25 時間の何刻みか）、熱抵抗 R、不安定な系の成長率 λ と刻み数。
    - 見るもの: 24 時間の電力量・逸脱・評価回数、全探索 2^N との比、単一射撃・多重射撃の解の精度と感度。
    - 確かめること: 予測区間を伸ばしても、あるところで結果が頭打ちになる。全探索の費用は 2^N で爆発し、勾配法は緩やかに増える。不安定な系では単一射撃が桁を失い、多重射撃は失わない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _a, _b = dd.gradient_run(1, 3.0), dd.gradient_run(4, 3.0)
    mo.md(f"""
    ## スライド 1: 先を見る

    36 章の MPC は 1 刻み先だけを見る（N = 1）。R = 3 K/kW で、N = 1 の 24 時間の電力量は {_a["energy"]:.2f} kWh、逸脱は {_a["dev"]:.2f} K h。N = 4 では {_b["energy"]:.2f} kWh、{_b["dev"]:.2f} K h。

    熱容量が大きい部屋は、今の暖房の効きが数刻みあとに出る。N が短いと、その遅れを見ない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = [dd.gradient_run(n, 2.0) for n in (1, 4, 8, 16)]
    mo.md(f"""
    ## スライド 2: ある長さで頭打ち

    R = 2 K/kW で、N = 1・4・8・16 の逸脱は {_r[0]["dev"]:.2f}・{_r[1]["dev"]:.2f}・{_r[2]["dev"]:.2f}・{_r[3]["dev"]:.2f} K h。N = 4 から先は、小数 2 桁では変わらない。

    この部屋の時定数（R = 2 K/kW）は {2.0 * dd.hz.hv.CAPACITY / dd.hz.hv.DT:.0f} 刻み。N = 4 より先まで見ても、決める熱量は変わらなかった（この部屋と、この範囲の値の結果）。

    R = 3 K/kW で N を 16 に上げると、逸脱は N = 8 より少し増える（対話 1 で確かめられる）。ページの説明では、先読みが 1 日の終わりを越え、予報を 24 時間の周期で繰り返すので、夜の終わりに次の朝のぶんまで暖めるため。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _g = [dd.gradient_run(n, 3.0) for n in dd.HORIZONS]
    mo.md(f"""
    ## スライド 3: 費用の増え方

    1 回の最適化あたりの勾配の評価は、N = 1・2・4・8・16 で {"・".join(f"{r['per_solve']:.1f}" for r in _g)} 回。全部のオン・オフの並びを試す全探索は 2^N = {"・".join(str(2 ** n) for n in dd.HORIZONS)} 回。

    全探索は N = 16 で 65536 回に爆発する。勾配法は、前の解から始めて、緩やかに増える。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _u = [dd.unstable_row(n) for n in (10, 20, 40)]
    mo.md(f"""
    ## スライド 4: 不安定な系

    x' = x + u（成長率 λ = 1）を、1 刻み 0.5 の n 刻みで解く。λT = 5・10・20 のとき、1 つ目の入力が最後の状態に及ぼす感度は {_u[0]["sens"]:.3g}・{_u[1]["sens"]:.3g}・{_u[2]["sens"]:.3g}（e^(λT) = {_u[0]["exp_lam_t"]:.3g}・{_u[1]["exp_lam_t"]:.3g}・{_u[2]["exp_lam_t"]:.3g} と同じ桁で増える）。

    単一射撃は、この感度で桁を失う。直接選点法の解との相対差は {_u[0]["err_single"]:.0e}・{_u[1]["err_single"]:.0e}・{_u[2]["err_single"]:.0e}。8 区間の多重射撃は {_u[2]["err_multiple"]:.0e} 以下に収まる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    予測区間・単一射撃・多重射撃・選点法の定式化はページにある。ここでは繰り返さない。

    - ページ: [L1-9](../../book/deep-dive/optimization/l1-9-multistep-mpc.md)、[L2-7](../../book/deep-dive/optimization/l2-7-shooting.md)
    - 計算: `src/Python/optimization/horizon.py`（`run_gradient`、`run_binary`）、`shooting.py`（`unstable_study`、`room_study`）
    - 数値の元: `data/optimization/horizon_closed_loop.csv`、`data/optimization-l2b/shoot_unstable.csv`、`shoot_sizes.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    horizon = mo.ui.dropdown(options={str(n): n for n in (1, 2, 3, 4, 6, 8, 12, 16)}, value="4", label="予測区間 N（0.25 時間の刻み）")
    res = mo.ui.dropdown(options={f"{r:g} K/kW": r for r in dd.RESISTANCES}, value="3 K/kW", label="熱抵抗 R")
    mo.vstack([
        mo.md("## 対話 1: 予測区間を選ぶ\n\n勾配法（単一射撃の射影勾配法、前の解から始める）を 96 刻み（24 時間）の閉ループで動かす。N ≤ 8 のときは、全探索の閉ループも動かして比べる。"),
        mo.hstack([horizon, res], justify="start"),
    ])
    return horizon, res


@app.cell(hide_code=True)
def _(dd, horizon, mo, res):
    _g = dd.gradient_run(horizon.value, res.value)
    _b = dd.binary_run(horizon.value, res.value) if horizon.value <= 8 else None
    _bin = (f"| 全探索（2^N = {2 ** horizon.value} 通り） | {_b['energy']:.2f} | {_b['dev']:.2f} | {_b['sq']:.2f} | {_b['evals']} | {_b['per_solve']:.0f} |"
            if _b else f"| 全探索（2^N = {2 ** horizon.value} 通り） | 未実行（N > 8） | - | - | {96 * 2 ** horizon.value} | {2 ** horizon.value} |")
    mo.vstack([
        mo.md(f"""
        | 方法 | 電力量 kWh | 逸脱 K h | 二乗逸脱 K²h | 評価（24 時間の合計） | 1 回の最適化あたり |
        | --- | --- | --- | --- | --- | --- |
        | 勾配法（N = {horizon.value}） | {_g["energy"]:.2f} | {_g["dev"]:.2f} | {_g["sq"]:.2f} | {_g["evals"]} | {_g["per_solve"]:.1f} |
        {_bin}

        評価は、勾配法では勾配の評価（前向き・後ろ向き 1 回ずつ）、全探索では目的関数の評価。数え方が違うので、桁の違いを見る。N = 1 は 36 章の MPC と同じ値。
        """),
        mo.Html(dd.evals_chart(horizon.value, res.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    lam = mo.ui.slider(0.2, 1.5, step=0.1, value=1.0, label="成長率 λ（1/時間）", show_value=True)
    nsteps = mo.ui.dropdown(options={str(n): n for n in (10, 20, 40)}, value="20", label="刻み数（1 刻み 0.5 時間）")
    mo.vstack([
        mo.md("## 対話 2: 不安定な系の λT\n\nλT = λ × 刻み数 × 0.5。λ = 1・刻み数 10・20・40 がページの表の 3 行（80 刻みは 1.5 秒かかるので置かない）。"),
        mo.hstack([lam, nsteps], justify="start"),
    ])
    return lam, nsteps


@app.cell(hide_code=True)
def _(dd, lam, mo, nsteps):
    _r = dd.unstable_row(nsteps.value, lam.value)
    mo.vstack([
        mo.md(f"""
        λT = {_r["lam_t"]:.3g}。1 つ目の入力が最後の状態に及ぼす感度 {_r["sens"]:.3g}（e^(λT) = {_r["exp_lam_t"]:.3g}）、単一射撃のヘッセ行列の条件数 {_r["cond"]:.2g}、1 区間（8 区間のうち）の感度 {_r["seg_sens"]:.3g}。

        直接選点法の解との相対差: 単一射撃 {_r["err_single"]:.1e}、多重射撃（8 区間） {_r["err_multiple"]:.1e}。
        """),
        mo.Html(dd.unstable_chart(lam.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows, _info = dd.room_shooting()
    _lines = "\n".join(f"| {r['method']} | {r['variables']} | {r['constraints']} | {r['kkt_size']} | {r['hessian_fraction'] * 100:.1f} % | {r['flops']} | {r['max_dq_omc']:.1e} |" for r in _rows)
    mo.md(f"""
    ### L3-4 の部屋を 3 つの方法で解く（0.1 秒）

    | 方法 | 変数 | 等式 | KKT の大きさ | ヘッセ行列の非零 | 掛け算足し算 | omc の解との最大差 kW |
    | --- | --- | --- | --- | --- | --- | --- |
    {_lines}

    上限 6 kW で張り付く {_info["active"]} 区間を等式として固定し、残り {_info["free"]} 区間の解を 3 つの方法で求める。解は同じで、行列の大きさと手間が違う。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合（既定の値。horizon.py・shooting.py は random を使わない）
    _hz = dd.csv_rows("optimization/horizon_closed_loop.csv")
    _bad = []
    for c in _hz:
        n, r = int(c["steps"]), float(c["resistance_k_per_kw"])
        x = dd.gradient_run(n, r) if c["method"] == "gradient" else dd.binary_run(n, r)
        if (f"{x['energy']:.3f}", f"{x['dev']:.3f}", f"{x['sq']:.3f}", str(x["evals"]), f"{x['per_solve']:.1f}") != (c["energy_kwh"], c["deviation_kh"], c["sq_deviation_k2h"], c["evaluations"], c["evaluations_per_solve"]):
            _bad.append((c["method"], c["steps"], c["resistance_k_per_kw"]))
    _su = dd.csv_rows("optimization-l2b/shoot_unstable.csv")
    _bad_su = [c["steps"] for c in _su if f"{dd.unstable_row(int(c['steps']))['sens']:.3e}" != c["dx_dU1"]]
    _ss = dd.csv_rows("optimization-l2b/shoot_sizes.csv")
    _rows, _ = dd.room_shooting()
    _bad_ss = [c["method"] for c, r in zip(_ss, _rows) if (c["variables"], c["equality_constraints"], c["multiply_adds"]) != (str(r["variables"]), str(r["constraints"]), str(r["flops"]))]
    mo.md(f"""
    ## ページの数字との照合

    - `horizon_closed_loop.csv`（{len(_hz)} 行、勾配法と全探索）: 一致しない行 {len(_bad)} 件（0 なら全行が一致）。
    - `shoot_unstable.csv`（{len(_su)} 行の感度。80 刻みは 1.5 秒かかるのでここでは 10・20・40 だけ）: 一致しない行 {len([s for s in _bad_su if s != "80"])} 件。
    - `shoot_sizes.csv`（{len(_ss)} 方法の変数・等式・掛け算足し算）: 一致しない行 {len(_bad_ss)} 件。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験（36 章の部屋と、L3-4 の部屋の離散化）で、実行できる Modelica のモデルは無い。OpenModelica の `optimize` との一致（omc の解との最大差）は、`data/optimization-om/` の記録を読んだ値。ここにはボタンも記録済みの値の表も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 制約を罰則・障壁で扱う: [L2-2](../../book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md)（ノート `dd_optimization_constrained.py`）
    - 多目的: [L1-7](../../book/deep-dive/optimization/l1-7-pareto-front.md)（ノート `dd_optimization_pareto.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
