import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/comfort.py）で、ページに omc の実行は無い。PMV・PPD は有料の規格を読んでいないので、ページもこのノートも扱わない。ノートが動かすモデルは無い


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 温熱快適: 窓際の作用温度、重みづけ、暖房の出し方

    ページ: [L2-18 熱的快適](../../book/deep-dive/hvac/l2-18-thermal-comfort.md)、[L3-12 国内の省エネ計算の規準の読み方](../../book/deep-dive/hvac/l3-12-domestic-codes.md)（読むだけのページで、動かす実験は無い）。

    - 動かすもの: 窓からの距離、窓の種類と幅、空気温度と外気温、体の対流熱伝達率と風速、換気回数と、暖房が面を温める割合。
    - 見るもの: 平均放射温度と作用温度（形態係数の重みと面積の重み）、空気の重み、同じ作用温度を作る暖房の出力。
    - 確かめること: 空気温度が同じでも、窓際ほど作用温度は低く、窓から離れると上がる。窓の近くでは形態係数の重みのほうが面積の重みより低く、遠くでは高くなり、入れ替わる距離は窓の幅で変わる。熱貫流率の小さい窓は、窓際の作用温度の低下が小さい。作用温度の空気の重みは、体の対流熱伝達率が大きいほど大きく、放射の熱伝達率と等しいとき 0.5（単純平均）になり、風速が上がると増える。同じ作用温度を、面を暖めて作る熱量は、換気が少ないと空気を暖めるより多く、換気が多いと少ない。PMV・PPD は扱わない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {d:g} | {dd.person_row(d)['t_window']:.1f} | {dd.person_row(d)['mrt_view']:.2f} | {dd.person_row(d)['top_view']:.2f} | {dd.person_row(d)['top_area']:.2f} |"
        for d in dd.CF_DISTANCES)
    mo.md(f"""
    ## スライド 1: 問い

    空気温度 22 ℃・外気 0 ℃の室で、単層ガラスの窓のある壁から離れた位置の人（小さな球）が受ける温度。**窓際はどれだけ冷たく感じるか。**

    | 窓からの距離 m | 窓の内表面 ℃ | 平均放射温度（形態係数）℃ | 作用温度（形態係数）℃ | 作用温度（面積の重み）℃ |
    | --- | --- | --- | --- | --- |
    {_rows}

    窓の内表面は外気に近く、窓に近いほど平均放射温度が下がる。空気温度は同じ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {wd:g} | {dd.person_row(1.0, 'single', wd)['top_view'] - dd.person_row(1.0, 'single', wd)['top_area']:+.2f} | {dd.person_row(4.0, 'single', wd)['top_view'] - dd.person_row(4.0, 'single', wd)['top_area']:+.2f} | {dd.person_row(1.0, 'single', wd)['cross']:.2f} |"
        for wd in (2.0, 4.0, 8.0))
    mo.md(f"""
    ## スライド 2: 重みづけで向きが変わる

    平均放射温度の重みを、形態係数にするか面積にするかで、作用温度は違う（形態係数 − 面積、K）。

    | 窓の幅 m | 距離 1 m | 距離 4 m | 窓の重みが入れ替わる距離 m |
    | --- | --- | --- | --- |
    {_rows}

    近くでは形態係数のほうが低く、遠くでは高い。面積の重みは、窓際の冷たさを小さく見積もる。作用温度の差の符号が変わる距離は、窓の脇の壁も冷たいため、この距離よりやや窓寄りになる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {hc:g} | {dd.weight_row(hc)['w']:.3f} | {dd.weight_row(hc)['top']:.2f} | {dd.weight_row(hc)['simple']:.2f} |"
        for hc in (1.5, 3.0, dd.weight_row(3.0)['h_r'], 10.0))
    mo.md(f"""
    ## スライド 3: 作用温度の重み

    空気温度 22 ℃・平均放射温度 18 ℃で、体の対流熱伝達率 h_c を動かす。空気の重みは h_c ÷（h_c + h_r）。

    | h_c W/(m² K) | 空気の重み | 作用温度 ℃ | 単純平均 ℃ |
    | --- | --- | --- | --- |
    {_rows}

    h_c が h_r に等しい行では、重みは 0.5 で、単純平均と一致する。それ以外では、単純平均はずれる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {n:g} | {dd.heat_row(n)['air']['q']:.0f} | {dd.heat_row(n)['surface']['q']:.0f} | {dd.heat_row(n)['q_change'] * 100:+.1f} ％ |"
        for n in (0.2, 0.5, 1.0, 2.0, 3.0))
    mo.md(f"""
    ## スライド 4: 空気を暖めるか、面を暖めるか

    作用温度 20 ℃、外気 0 ℃を作る暖房の出力（W）。面を暖める場合は、出力の全部が面に入ると置く。

    | 換気回数 回/h | 空気を暖める | 面を暖める | 面の増減 |
    | --- | --- | --- | --- |
    {_rows}

    換気が少ないと、面を暖めるほうが熱量は多く、換気が多いと少ない。逆になる回数がある。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L2-18](../../book/deep-dive/hvac/l2-18-thermal-comfort.md)、[L3-12](../../book/deep-dive/hvac/l3-12-domestic-codes.md)
    - 計算: `src/Python/hvac/comfort.py`（`person_case`・`crossing_distance`・`air_weight`・`operative`・`air_weight_velocity`・`two_node`・`breakeven_ach`）
    - 数値の元: `data/hvac-comfort/distance.csv`、`width.csv`、`weight.csv`、`speed.csv`、`heating.csv`

    室・窓・外気・体はページの仮定で、実在の建物の測定ではない。**PMV・PPD は扱わない。** 有料の規格（ISO 7730・ASHRAE 55）を読んでいないため、`comfort.py` にも式が無く、このノートにも置かない。風速の式は二次資料のもので、規格の式ではない。L3-12 は規準の読み方のページで、動かす実験は無い。手を動かす所は「対話」の 3 つ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    dist = mo.ui.slider(0.5, 4.5, step=0.5, value=1.0, label="窓のある壁からの距離 m", show_value=True, full_width=True)
    window = mo.ui.dropdown(options=dd.CF_WINDOWS, value="single glazing (6 mm)", label="窓")
    width = mo.ui.dropdown(options={"2 m": 2.0, "4 m（ページ）": 4.0, "8 m": 8.0}, value="4 m（ページ）", label="窓の幅")
    t_air = mo.ui.dropdown(options={"18 ℃": 18.0, "22 ℃（ページ）": 22.0, "26 ℃": 26.0}, value="22 ℃（ページ）", label="空気温度")
    t_out = mo.ui.slider(-10, 10, step=5, value=0, label="外気温 ℃", show_value=True, full_width=True)
    hc = mo.ui.dropdown(options={"1.5": 1.5, "3（ページ）": 3.0, "5": 5.0, "10": 10.0}, value="3（ページ）", label="体の対流熱伝達率 W/(m² K)")
    mo.vstack([
        mo.md("## 対話 1: 窓際の作用温度（L2-18）\n\n窓の面が外気に強く引かれ、窓の脇の壁は断熱壁なので室温より少し低く、ほかの面は室温。人は小さな球で、ページの置き方。"),
        dist,
        window,
        width,
        t_air,
        t_out,
        hc,
    ])
    return dist, hc, t_air, t_out, width, window


@app.cell(hide_code=True)
def _(dd, dist, hc, mo, t_air, t_out, width, window):
    _r = dd.person_row(dist.value, window.value, width.value, t_air.value, float(t_out.value), hc.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 窓の内表面の温度 | {_r['t_window']:.1f} ℃ |",
            f"| 形態係数（窓）・面積の割合（窓） | {_r['f_window']:.3f}・{_r['a_window']:.3f} |",
            f"| 平均放射温度（形態係数・面積の重み） | {_r['mrt_view']:.2f} ℃・{_r['mrt_area']:.2f} ℃ |",
            f"| 作用温度（形態係数・面積の重み、h_c = {hc.value:g}） | {_r['top_view_hc']:.2f} ℃・{_r['top_area_hc']:.2f} ℃ |",
            f"| 空気温度より低い量（形態係数、ページの h_c） | {_r['drop_view']:.2f} K |",
            f"| 作用温度 20 ℃にするのに要る空気温度 | {_r['air_for_20']:.2f} ℃ |",
            f"| 形態係数と面積の重みが入れ替わる距離 | {_r['cross']:.2f} m |",
        ])),
        mo.Html(dd.person_chart(window.value, width.value, t_air.value, float(t_out.value), dist.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    hc_w = mo.ui.slider(1.0, 15.0, step=0.5, value=3.0, label="体の対流熱伝達率 h_c W/(m² K)", show_value=True, full_width=True)
    speed = mo.ui.dropdown(options={"0.05 m/s": 0.05, "0.1 m/s": 0.1, "0.2 m/s": 0.2, "0.5 m/s": 0.5}, value="0.2 m/s", label="風速")
    mo.vstack([
        mo.md("## 対話 2: 作用温度の重み（L2-18）\n\n空気温度 22 ℃・平均放射温度 18 ℃。重みは h_c から出す式と、風速から出す二次資料の式の 2 通り。"),
        hc_w,
        speed,
    ])
    return hc_w, speed


@app.cell(hide_code=True)
def _(dd, hc_w, mo, speed):
    _w = dd.weight_row(hc_w.value)
    _s = dd.speed_row(speed.value)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 放射の熱伝達率 h_r | {_w['h_r']:.2f} W/(m² K) |",
        f"| 空気の重み h_c ÷（h_c + h_r） | {_w['w']:.3f} |",
        f"| 作用温度・単純平均 | {_w['top']:.2f} ℃・{_w['simple']:.2f} ℃ |",
        f"| 風速 {speed.value:g} m/s の式の重み・含意する h_c | {_s['w']:.3f}・{_s['hc']:.2f} W/(m² K) |",
        f"| その作用温度 | {_s['top']:.2f} ℃ |",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    n_ach = mo.ui.slider(0.2, 3.0, step=0.2, value=1.0, label="換気回数 回/h", show_value=True, full_width=True)
    f_rad = mo.ui.dropdown(options={"0.5（半分が面）": 0.5, "1（全部が面）": 1.0}, value="1（全部が面）", label="暖房のうち面を温める割合")
    t_op = mo.ui.slider(18, 24, step=1, value=20, label="作りたい作用温度 ℃", show_value=True, full_width=True)
    t_out_h = mo.ui.slider(-10, 10, step=5, value=0, label="外気温 ℃", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 暖房の出し方（L2-18）\n\n同じ作用温度を、空気を暖めて作る場合と、面を暖めて作る場合の暖房の出力。2 節点（空気と面）の定常。"),
        n_ach,
        f_rad,
        t_op,
        t_out_h,
    ])
    return f_rad, n_ach, t_op, t_out_h


@app.cell(hide_code=True)
def _(dd, f_rad, mo, n_ach, t_op, t_out_h):
    _h = dd.heat_row(n_ach.value, f_rad.value, float(t_op.value), float(t_out_h.value))
    _a, _b = _h["air"], _h["surface"]
    mo.md("\n".join([
        "| 量 | 空気を暖める | 面を暖める |",
        "| --- | --- | --- |",
        f"| 出力 W | {_a['q']:.0f} | {_b['q']:.0f} |",
        f"| 空気温度 ℃ | {_a['t_air']:.2f} | {_b['t_air']:.2f} |",
        f"| 面の温度 ℃ | {_a['t_surface']:.2f} | {_b['t_surface']:.2f} |",
        f"| 換気の損失 W | {_a['q_vent']:.0f} | {_b['q_vent']:.0f} |",
        f"| 外皮の損失 W | {_a['q_env']:.0f} | {_b['q_env']:.0f} |",
        "",
        f"換気の熱コンダクタンス {_h['g_vent']:.1f} W/K。面を暖めた出力は、空気を暖めた出力より {_h['q_change'] * 100:+.1f} ％。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を比べる（生の浮動小数は相対 1e-9）
    _checks = {
        "distance.csv・width.csv（L2-18。窓からの距離と窓の幅）": dd.compare_cf_person(),
        "weight.csv・speed.csv・heating.csv（L2-18。重みと暖房の出し方）": dd.compare_cf_weight_and_heat(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。PMV・PPD の値は、ページにも関数にも無いので比べていない。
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

    - 掘り下げ資料の入口: [熱流体・設備の物理の掘り下げ資料](../../book/deep-dive/hvac/index.md)
    - 確かめる問い: [exercises/comfort.md](../../book/deep-dive/hvac/exercises/comfort.md)
    """)
    return


if __name__ == "__main__":
    app.run()
