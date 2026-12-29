import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/storage.py）で、層の熱収支は自前の積分。ページの omc の記録（Buildings との比較）はこのノートでは読まず、再計算もしない。ノートが動かすモデルは無く、OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 成層蓄熱槽: 層の数と数値拡散、時間刻み、逆転のモデル

    ページ: [L2-11 蓄熱槽の成層](../../book/deep-dive/hvac/l2-11-stratified-storage.md)、[L3-5 蓄熱槽のライブラリ部品](../../book/deep-dive/hvac/l3-5-storage-components.md)。

    - 動かすもの: 層の数 N、取り出しを打ち切る温度、流量と時間、物理（移流だけ・伝導と損失と浮力つき）、陽 Euler の刻みと Courant 数、温度の逆転の大きさ。
    - 見るもの: 取り出せる湯の量と熱量の割合、数値拡散と水の温度拡散率の比、各層の温度、はみ出し量、逆転で 2 層の間に置く熱コンダクタンス。
    - 確かめること: 層を増やすと、熱量の割合は増え続け、打ち切る温度が高い（40 ℃以上）ときは取り出せる湯の量も増える。ページの打ち切る温度では、不足は N の -1/2 乗にほぼ比例して縮む。数値拡散は N に反比例し、流量 0.25 kg/s では N が 1000 でもまだ水の温度拡散率より大きい（さらに増やすと下回る）。移流だけの槽では、入れた水が槽の体積より少ないうちは、層が細かいほど上の層の温度が高く保たれる（伝導と損失をつけても、移流だけの値からのずれは 0.2 K 未満だが、入れ替わった水が少ないと層の数による並びは逆になることがある）。陽 Euler は Courant 数が 1 以下ならはみ出さず、1 を超えると入口の温度より下へはみ出す。刻みの限界は層が少ないうちは移流で決まり、層が非常に多いと伝導で決まる。逆転の熱コンダクタンスは、Buildings の式では温度差に比例し、AixLib の式ではそれより緩く増え、有効熱伝導率の置き方では温度差によらず一定になる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {n} | {r['theta']:.3f} | {r['heat_ratio']:.3f} | {r['shortfall'] * n ** 0.5:.3f} |"
        for n in (1, 5, 20, 100, 1000) for r in [dd.chain_row(n)])
    mo.md(f"""
    ## スライド 1: 問い

    60 ℃の槽を 20 ℃の水で押し出し、出口が 50 ℃に下がるまでに取り出せる量を、層の数 N で比べる（層は完全混合）。

    | N | 取り出せる湯の量（槽の体積に対する割合） | 熱量の割合（層が無限のとき 1） | 不足 × √N |
    | --- | --- | --- | --- |
    {_rows}

    層が無限（ピストン流れ）なら、槽の体積の全部（1）を 50 ℃以上で取り出せる。層が少ないと混ざって、取り出せる量が減る。不足 × √N がほぼ一定なので、不足は N の -1/2 乗に近い。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {n} | {r['dx_cm']:.2f} | {r['d']:.2e} | {r['ratio']:.1f} | {r['d'] * n:.4g} |"
        for n in (5, 20, 100, 1000) for r in [dd.diffusion_row(n)])
    mo.md(f"""
    ## スライド 2: 数値拡散

    一次風上差分は、層の厚さに比例する拡散を足す（流量は 0.25 kg/s）。水の温度拡散率との比と、D × N。

    | N | 層の厚さ cm | 数値拡散 m²/s | 水の拡散率との比 | D × N |
    | --- | --- | --- | --- | --- |
    {_rows}

    D × N は一定なので、数値拡散は N に反比例する。N を増やすと比は下がり、この流量では 1000 でもまだ 1 より大きい（さらに増やすと 1 を下回る）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {n} | {dd.euler_row(n, f)['dt']:.1f} | {dd.euler_row(n, f)['lo']:.2e} | {dd.euler_row(n, f)['hi']:.2e} |"
        for n in (10, 50) for f in (0.5, 1.0, 1.1))
    mo.md(f"""
    ## スライド 3: 陽 Euler の刻み

    移流だけの槽を、層の水が入れ替わる時間（Courant 数 1）の倍率で刻んで解く。範囲（入口の温度〜初期温度）からはみ出した量。

    | N | 刻み s | 下へのはみ出し K | 上へのはみ出し K |
    | --- | --- | --- | --- |
    {_rows}

    1 以下ではみ出しは 0。1 を少し超えると範囲の外（入口の温度より下）へはみ出し、N が大きいほど激しい。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {d:g} | {g['buildings']:.0f} | {g['aixlib']:.0f} | {g['keff']:.0f} |"
        for d in (0.1, 1.0, 10.0, 40.0) for g in [dd.inversion_row(d)])
    mo.md(f"""
    ## スライド 4: 逆転の熱コンダクタンス

    下の層が上の層より暖かい（逆転した）とき、3 つのモデルが 2 層の間に置く熱コンダクタンス（W/K、層の数 20）。

    | 逆転の差 K | Buildings の式 | AixLib の式 | 有効熱伝導率 |
    | --- | --- | --- | --- |
    {_rows}

    Buildings の式は温度差に比例して大きくなり、AixLib の式は緩く増え、有効熱伝導率は一定。逆転の解消の速さの違いは、ここから出る。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L2-11](../../book/deep-dive/hvac/l2-11-stratified-storage.md)、[L3-5](../../book/deep-dive/hvac/l3-5-storage-components.md)
    - 計算: `src/Python/hvac/storage.py`（`usable_theta`・`usable_heat_ratio`・`chain_outlet`・`numerical_diffusivity`・`simulate`・`euler_overshoot`・`equivalent_conductance`）
    - 数値の元: `data/hvac-storage/chain_convergence.csv`（Python の列）、`diffusion.csv`、`euler_courant.csv`、`euler_conduction.csv`（式の列）、`inversion_conductance.csv`

    ページが手元の omc で動かした比較（Buildings の槽との差、待機損失、成層と完全混合の比較、逆転の解消の長い積分）は、ここでは再計算しない。時間のかかる RK4 の列は、ページの CSV との照合から外してある。手を動かす所は「対話」の 3 つ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    n_chain = mo.ui.dropdown(options={str(n): n for n in dd.ST_NS}, value="10", label="層の数 N")
    thr = mo.ui.slider(25, 55, step=5, value=50, label="取り出しを打ち切る温度 ℃", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 層の数と取り出せる量（L2-11）\n\n60 ℃で満たした槽を 20 ℃の水で押し出し、出口が打ち切る温度に下がるまでに取り出せる量。層は完全混合の直列。"),
        n_chain,
        thr,
    ])
    return n_chain, thr


@app.cell(hide_code=True)
def _(dd, mo, n_chain, thr):
    _n = n_chain.value
    _r = dd.chain_row(_n, float(thr.value))
    _d = dd.diffusion_row(_n)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 取り出せる湯の量（槽の体積に対する割合） | {_r['theta']:.4f}（層が無限なら 1） |",
            f"| 不足（1 − 取り出せる量。負なら槽の体積を超える） | {_r['shortfall']:.4f}（× √N で {_r['shortfall'] * _n ** 0.5:.3f}） |",
            f"| 打ち切る温度より上の熱量 | 層が無限のときの {_r['heat_ratio']:.3f} 倍 |",
            f"| 層の厚さ | {_d['dx_cm']:.2f} cm |",
            f"| 数値拡散 | {_d['d']:.3e} m²/s（水の温度拡散率の {_d['ratio']:.1f} 倍） |",
        ])),
        mo.Html(dd.outlet_chart(_n, float(thr.value))),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    n_run = mo.ui.dropdown(options={str(n): n for n in (5, 10, 20, 40)}, value="10", label="層の数 N")
    mdot = mo.ui.dropdown(options={"0.1 kg/s": 0.1, "0.25 kg/s（ページ）": 0.25, "0.5 kg/s": 0.5}, value="0.25 kg/s（ページ）", label="流量")
    t_s = mo.ui.slider(600, 2400, step=600, value=1800, label="取り出す時間 s", show_value=True, full_width=True)
    physics = mo.ui.dropdown(options={"移流だけ": dd.ST_PHYSICS[0], "伝導・損失・浮力つき": dd.ST_PHYSICS[1]}, value="移流だけ", label="物理")
    mo.vstack([
        mo.md("## 対話 2: 槽の中の温度（L2-11）\n\n60 ℃の槽に下から 20 ℃の水を入れる。層ごとの熱収支を積分する。"),
        n_run,
        mdot,
        t_s,
        physics,
    ])
    return mdot, n_run, physics, t_s


@app.cell(hide_code=True)
def _(dd, mdot, mo, n_run, physics, t_s):
    _run = dd.tank_run(n_run.value, mdot.value, float(t_s.value), physics.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 入れた水の量（槽の体積に対する割合） | {_run['drawn']:.3f} |",
            f"| 最上の層・最下の層の温度 | {_run['layers'][0]:.1f} ℃・{_run['layers'][-1]:.1f} ℃ |",
            f"| 出口（最上の層）の温度の下がり | {60.0 - _run['outlet'][-1]:.1f} K |",
            f"| 層の温度の平均 | {_run['mean']:.2f} ℃ |",
            f"| 上の層より下の層が高い量（逆転） | {_run['inversion']:.2g} K |",
        ])),
        mo.Html(dd.tank_chart(_run, n_run.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    n_eu = mo.ui.dropdown(options={str(n): n for n in (10, 50, 100, 1000)}, value="50", label="層の数 N")
    factor = mo.ui.dropdown(options={"0.5": 0.5, "1": 1.0, "1.1": 1.1, "1.5": 1.5}, value="1.1", label="刻み ÷ 層の水が入れ替わる時間（Courant 数）")
    mdot_eu = mo.ui.dropdown(options={"0.1 kg/s": 0.1, "0.25 kg/s（ページ）": 0.25, "0.5 kg/s": 0.5}, value="0.25 kg/s（ページ）", label="流量")
    d_inv = mo.ui.slider(0.1, 40.0, step=0.1, value=10.0, label="逆転の差 K", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 刻みの限界と逆転（L2-11・L3-5）\n\n移流だけの槽を陽 Euler で解く。逆転の熱コンダクタンスは層の数 20 の槽。"),
        n_eu,
        factor,
        mdot_eu,
        d_inv,
    ])
    return d_inv, factor, mdot_eu, n_eu


@app.cell(hide_code=True)
def _(d_inv, dd, factor, mdot_eu, mo, n_eu):
    _e = dd.euler_row(n_eu.value, factor.value, mdot_eu.value)
    _g = dd.inversion_row(d_inv.value)
    _first = "移流（Courant）" if _e["courant_limit"] < _e["conduction_limit"] else "伝導（Fo）"
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 刻み | {_e['dt']:.2f} s |",
        f"| 移流の限界（Courant 数 1）・伝導の限界（Fo 1/2） | {_e['courant_limit']:.2f} s・{_e['conduction_limit']:.2f} s（先に来るのは {_first}） |",
        f"| 下へのはみ出し・上へのはみ出し | {_e['lo']:.2e} K・{_e['hi']:.2e} K |",
        f"| 2 つの限界が等しくなる層の数 | {_e['crossover']:.0f} |",
        f"| 逆転 {d_inv.value:g} K の熱コンダクタンス（Buildings・AixLib・有効熱伝導率） | {_g['buildings']:.0f}・{_g['aixlib']:.0f}・{_g['keff']:.0f} W/K |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を比べる（桁はページの書式）
    _checks = {
        "chain_convergence.csv の閉じた形の列・diffusion.csv（L2-11。層の数と数値拡散）": dd.compare_st_chain(),
        "euler_courant.csv・euler_conduction.csv の式の列・inversion_conductance.csv（L2-11・L3-5。刻みと逆転）": dd.compare_st_euler(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。RK4 の列、実測の列、成層と完全混合の比較・逆転の解消・待機損失・omc との比較の CSV は、長い積分や omc の記録なので比べていない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の式で、このノートから omc は動かさない。ページの Buildings の槽との比較は、手元の omc の記録で、ここには置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 熱負荷: [L1-9](../../book/deep-dive/hvac/l1-9-heat-load.md)（ノート `dd_hvac_loads.py`）
    - 確かめる問い: [exercises/storage.md](../../book/deep-dive/hvac/exercises/storage.md)
    """)
    return


if __name__ == "__main__":
    app.run()
