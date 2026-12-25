import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/envelope.py）で、ページに omc の実行は無く、ノートが動かすモデルは無い。OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 壁体: 熱貫流率・断熱の位置・RC の分割・放射の線形化

    ページ: [L1-6 壁体の熱貫流](../../book/deep-dive/hvac/l1-6-wall-heat-transmission.md)、[L2-12 壁の 1 次元熱伝導と RC 近似](../../book/deep-dive/hvac/l2-12-wall-finite-difference.md)、[L2-13 対流・放射の熱伝達](../../book/deep-dive/hvac/l2-13-convection-radiation.md)。

    - 動かすもの: 断熱材の厚さと位置（室内側・屋外側）、変動の周期、各層のセル数、表面と室内の温度差、放射率、構造。
    - 見るもの: 層の熱抵抗・熱貫流率・単位面積の熱容量、層の境界の温度、熱流の減衰率と遅れ（解析解と RC 近似）、放射の熱伝達率の線形化の誤差、内表面の温度。
    - 確かめること: 断熱材を室内側に置いても屋外側に置いても U は同じで、境界の温度と周期的な応答は違う。セルを増やすと RC 近似は解析解に近づき、セルが 8 個以上なら、セルを 2 倍にすると減衰率の相対誤差は 1/3.3〜1/4 倍になる（2 次）。周期 1 h のようにセルが少ないと、誤差が大きく符号も変わり、2 次に届かない。放射の線形化の誤差は、ΔT が 30 K ほどまでは、平均温度を使うと温度差の 2 乗、室温を使うと 1 乗で増える。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _w = dd.wall_row("inside", 0.05)
    _names = {"concrete": "コンクリート", "insulation": "断熱材", "gypsum": "石膏ボード"}
    _rows = "\n".join(f"| {_names[x['name']]} | {x['d'] * 1000:g} | {x['k']:g} | {r:.4g} |" for x, r in zip(_w["layers"], _w["r"]))
    mo.md(f"""
    ## スライド 1: 問い

    コンクリート・断熱材・石膏ボードの壁（断熱材が室内側）の熱貫流率 U は。**層の熱抵抗を足して、逆数をとる。**

    | 層 | 厚さ mm | 熱伝導率 W/(m·K) | 熱抵抗 m²·K/W |
    | --- | --- | --- | --- |
    {_rows}

    表面の熱抵抗（屋外 0.04、室内 0.13）を足した合計は {_w["r_total"]:.4g} m²·K/W。U = {_w["u"]:.4f} W/(m²·K)、単位面積の熱容量は {_w["capacity"]:.3g} J/(m²·K)。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _i, _o = dd.wall_row("inside", 0.05), dd.wall_row("outside", 0.05)
    _rows = "\n".join(f"| {n} | {a - dd.T0:.2f} | {b - dd.T0:.2f} |" for n, a, b in zip(dd.WALL_POINTS, _i["profile"], _o["profile"]))
    mo.md(f"""
    ## スライド 2: 断熱の位置を替えても U は同じ

    U は {_i["u"]:.4f}（室内側）と {_o["u"]:.4f}（屋外側）W/(m²·K)。層の境界の温度（屋外 0 ℃、室内 20 ℃）は違う。

    | 位置 | 断熱が室内側 ℃ | 断熱が屋外側 ℃ |
    | --- | --- | --- |
    {_rows}

    室内の空気（相対湿度 50 %）の露点は {_i["dew"] - dd.T0:.2f} ℃。境界の温度が露点より低い側で、結露の目安になる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {p / 3600:g} | {i['dec_exact']:.4f} | {i['lag_exact']:.3f} | {o['dec_exact']:.4f} | {o['lag_exact']:.3f} |"
        for p in dd.PERIODS for i, o in [(dd.dynamic_row("inside", p, 1), dd.dynamic_row("outside", p, 1))])
    mo.md(f"""
    ## スライド 3: 周期的な応答は位置で変わる

    外気温が周期的に変わるときの、室内へ入る熱流の振幅（U の定常値に対する割合 = 減衰率）と遅れ（h）。厳密解（層ごとの 2×2 の伝達行列）。

    | 周期 h | 内断熱の減衰率 | 内断熱の遅れ h | 外断熱の減衰率 | 外断熱の遅れ h |
    | --- | --- | --- | --- | --- |
    {_rows}

    U が同じでも、熱容量が室内側にあるか屋外側にあるかで、日変動のならし方が違う。10 章の一室モデルの `C` と `G` の 1 組は、どの周期を見るのかを先に決める必要がある。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {d:g} | {r['exact']:.4f} | {r['lin_m']:.4f} | {r['err_m'] * 100:.4f} | {r['err_r'] * 100:.3f} |" for d in (1.0, 10.0, 50.0, 200.0) for r in [dd.radiation_row(d)])
    mo.md(f"""
    ## スライド 4: 放射の線形化の誤差

    放射を `4εσT³` に線形化した係数の、厳密値に対する誤差。放射率 {dd.fev.EPS_WALL:g}、室温 {dd.fev.T_REF - dd.T0:.2f} ℃、表面が温度差 ΔT だけ高い。

    | ΔT K | 厳密 W/(m²·K) | 平均温度で線形化 | 誤差 % | 室温で線形化の誤差 % |
    | --- | --- | --- | --- | --- |
    {_rows}

    ΔT が 30 K ほどまでは、平均温度を使うと誤差は ΔT の 2 乗で、室温を使うと 1 乗で増える（ΔT = 200 K では増え方が緩い）。温度差が数 K の建物の表面なら、平均温度のほうの誤差は 5 K で 0.01 % 未満（10 K でも 0.03 % 以下）で、室温のほうは 5 K で約 2.5 %、10 K で約 5 % ずれる（ページ L2-13）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L1-6](../../book/deep-dive/hvac/l1-6-wall-heat-transmission.md)、[L2-12](../../book/deep-dive/hvac/l2-12-wall-finite-difference.md)、[L2-13](../../book/deep-dive/hvac/l2-13-convection-radiation.md)
    - 計算: `src/Python/hvac/envelope.py`（`wall`・`u_value`・`profile`・`exact_response`・`rc_response`・`h_rad_exact`・`inner_surface`）
    - 数値の元: `data/hvac-envelope/l16_layers.csv`、`l16_thickness.csv`、`l16_profile.csv`、`l212_position.csv`、`l212_convergence_24h.csv`、`l213_radiation.csv`、`l213_surface.csv`

    手を動かす所は「対話」の 4 つ。`.mo` の実行の節は、このノートが omc を動かさない理由を書いている。時定数そのものを返す関数は `envelope.py` に無いので、ここでは単位面積の熱容量と、周期ごとの減衰率・遅れで見る。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    d_ins = mo.ui.slider(0.0, 0.2, step=0.025, value=0.05, label="断熱材の厚さ m", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 断熱の厚さ（L1-6）\n\n厚さを 0 にすると断熱の無い壁（コンクリートと石膏ボード）。断熱材を厚くしても、U は 1/厚さには下がらない（表面の抵抗と他の層が残る）。"),
        d_ins,
    ])
    return (d_ins,)


@app.cell(hide_code=True)
def _(d_ins, dd, mo):
    _i, _o = dd.wall_row("inside", d_ins.value), dd.wall_row("outside", d_ins.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 熱抵抗の合計（表面を含む） | {_i['r_total']:.4g} m²·K/W |",
            f"| 熱貫流率 U | {_i['u']:.4f} W/(m²·K)（屋外側に置いても {_o['u']:.4f}） |",
            f"| 単位面積の熱容量 | {_i['capacity']:.3g} J/(m²·K) |",
            f"| 内表面の温度（室内側／屋外側） | {_i['profile'][4] - dd.T0:.2f} ℃／{_o['profile'][4] - dd.T0:.2f} ℃ |",
        ])),
        mo.Html(dd.profile_chart(_i, _o)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    order = mo.ui.dropdown(options={"断熱が室内側": "inside", "断熱が屋外側": "outside"}, value="断熱が室内側", label="断熱の位置")
    period = mo.ui.dropdown(options={"1 h": 3600.0, "24 h": 86400.0, "168 h（1 週間）": 604800.0}, value="24 h", label="外気温の変動の周期")
    cells = mo.ui.dropdown(options={str(m): m for m in (1, 2, 4, 8, 16, 32)}, value="4", label="各層のセル数 m")
    mo.vstack([
        mo.md("## 対話 2: RC の分割（L2-12）\n\n壁を層ごとに m 個のセルに切った RC 近似の、減衰率と遅れの誤差。厳密解は伝達行列。断熱 50 mm の壁。"),
        order,
        period,
        cells,
    ])
    return cells, order, period


@app.cell(hide_code=True)
def _(cells, dd, mo, order, period):
    _r = dd.dynamic_row(order.value, period.value, cells.value)
    mo.md("\n".join([
        "| 量 | 厳密解 | RC 近似 |",
        "| --- | --- | --- |",
        f"| 減衰率 | {_r['dec_exact']:.5f} | {_r['dec']:.5f}（相対誤差 {_r['e_dec'] * 100:.3f} %） |",
        f"| 遅れ | {_r['lag_exact']:.4f} h | {_r['lag']:.4f} h（差 {_r['e_lag_min']:.3f} 分） |",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    dt = mo.ui.dropdown(options={f"{x:g} K": x for x in (1.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0)}, value="10 K", label="表面と室温の差 ΔT")
    eps = mo.ui.slider(0.05, 0.95, step=0.05, value=0.9, label="放射率", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 放射の線形化（L2-13）\n\n室温（20 ℃）の室内に対して、ΔT だけ高い表面。放射率が小さいほど放射の分が減る。"),
        dt,
        eps,
    ])
    return dt, eps


@app.cell(hide_code=True)
def _(dd, dt, eps, mo):
    _r = dd.radiation_row(dt.value, eps.value)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 厳密な放射の熱伝達率 | {_r['exact']:.4f} W/(m²·K) |",
        f"| 平均温度で線形化 | {_r['lin_m']:.4f}（誤差 {_r['err_m'] * 100:.4f} %） |",
        f"| 室温で線形化 | {_r['lin_r']:.4f}（誤差 {_r['err_r'] * 100:.3f} %） |",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    cons = mo.ui.dropdown(options={"壁（断熱 50 mm）": "wall", "断熱の無い壁": "bare", "単板ガラス": "window"}, value="壁（断熱 50 mm）", label="構造")
    eps_s = mo.ui.slider(0.05, 0.95, step=0.05, value=0.9, label="内表面の放射率（低放射の被膜は 0.1）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 4: 内表面の熱伝達（L2-13）\n\n屋外 0 ℃・室内 20 ℃。内表面の熱伝達を、標準の 1/0.13、対流を 3 W/(m²·K) に固定、自然対流の式の 3 通りで比べる。"),
        cons,
        eps_s,
    ])
    return cons, eps_s


@app.cell(hide_code=True)
def _(cons, dd, eps_s, mo):
    _r = dd.surface_row(cons.value, eps_s.value)
    _labels = {"standard": "標準（1/Rsi）", "fixed": "対流を固定", "natural": "自然対流の式"}
    _rows = "\n".join(f"| {_labels[m]} | {_r[m]['h']:.3f} | {_r[m]['u']:.4f} | {_r[m]['t_si']:.2f} |" for m in ("standard", "fixed", "natural"))
    mo.md(f"""
    | 置き方 | 内表面の熱伝達率 W/(m²·K) | U W/(m²·K) | 内表面の温度 ℃ |
    | --- | --- | --- | --- |
    {_rows}
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を相対 1e-9 で比べる
    _checks = {
        "l16_layers・l16_thickness・l16_profile・l16_envelope_g（L1-6）": dd.compare_wall_static(),
        "l212_position.csv（L2-12。断熱の位置と周期）": dd.compare_position(),
        "l212_convergence_24h.csv（L2-12。セルの数）": dd.compare_convergence(),
        "l213_radiation.csv（L2-13。温度差）": dd.compare_radiation(),
        "l213_surface.csv（L2-13。構造ごと）": dd.compare_surface(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の式で、ページに omc の実行は無い。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 冷凍サイクル: [L1-5](../../book/deep-dive/hvac/l1-5-refrigeration-cycle.md)（ノート `dd_hvac_refcycle.py`）
    - 確かめる問い: [exercises/envelope.md](../../book/deep-dive/hvac/exercises/envelope.md)
    """)
    return


if __name__ == "__main__":
    app.run()
