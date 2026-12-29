import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/heatpump.py）で、ページに omc の実行は無い。冷媒の状態は、ページが手元の omc で作った R134a の表（data/hvac-refcycle-omc/、読むだけ）を補間する。ノートが動かすモデルは無く、OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # ヒートポンプ: 外気温と能力・部分負荷・季節の COP と霜取り

    ページ: [L2-9 外気温と部分負荷](../../book/deep-dive/hvac/l2-9-heat-pump-part-load.md)、[L2-10 季節の COP と霜取り](../../book/deep-dive/hvac/l2-10-seasonal-performance.md)。

    - 動かすもの: 外気温、送水温度、圧縮機の効率 η、蒸発器の温度差、インバータの回転数比、補機の電力、発停の周期と立ち上がりの時定数、合成の気候、容量、部分負荷の損失 Cd、霜取りの損失。
    - 見るもの: 暖房の COP と能力（同じ送水温度で外気が 7 ℃のときに対する比）、部分負荷の COP（インバータと発停）、季節の COP（熱量の合計 ÷ 電力量の合計）・COP の時間平均・平均外気温での COP、補助熱源の割合、着霜の時間。
    - 確かめること: 外気が下がると COP も能力も下がり、7 ℃より低い側では能力のほうが比で大きく落ちる。補機の電力が無ければインバータの COP は負荷が下がるほど上がるが、補機があると負荷が低い所では全速より下がる。発停の COP は、負荷率が低いほど・周期が短いほど・立ち上がりが遅いほど下がる。合成の 2 つの気候では、季節の COP は平均外気温での COP より低く、COP の時間平均はそれより高い。部分負荷の損失 Cd を増やすと季節の COP は下がる。容量が小さすぎると補助熱源が働いて、大きすぎると（Cd があるとき）部分負荷の損失で、季節の COP は下がる。霜取りの損失を増やすと季節の COP は下がり続ける。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {t:g} | {r['cop_h']:.2f} | {r['cop_ratio']:.3f} | {r['cap_ratio']:.3f} |" for t in (-10.0, 0.0, 7.0) for r in [dd.hp_row(t)])
    mo.md(f"""
    ## スライド 1: 問い

    送水 35 ℃の暖房で、**外気が下がると COP と能力はどれだけ落ちるか。** 圧縮機は 7 ℃で 6 kW を出す大きさ（ページの仮定）。

    | 外気 ℃ | COP | COP の比 | 能力の比 |
    | --- | --- | --- | --- |
    {_rows}

    比は外気 7 ℃に対する値。冷媒は R134a の表で、実機の冷媒の結果ではない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {r_:g} | {x['plr']:.3f} | {x['inv_ratio']:.3f} | {x['onoff_ratio']:.3f} |" for r_ in (1.0, 0.5, 0.2) for x in [dd.part_row(r_, 0.0)])
    mo.md(f"""
    ## スライド 2: 部分負荷

    外気 7 ℃・送水 35 ℃で、回転数を下げたインバータ（補機なし）と、同じ負荷率の発停（周期と時定数はページの値）の COP を、全速の COP で割った値。

    | 回転数比 | 負荷率 | インバータ | 発停 |
    | --- | --- | --- | --- |
    {_rows}

    熱交換器の面積は一定なので、回転数を下げると蒸発温度が上がり凝縮温度が下がって、インバータの COP が上がる。発停は立ち上がりの損失で下がる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {dd.fhp.CLIMATE_LABEL[n]} | {s['scop']:.2f} | {s['cop_at_mean']:.2f} | {s['q_weighted_cop']:.2f} | {s['mean_cop']:.2f} |" for n in dd.HP_CLIMATES for s in [dd.season_row(n, 0.0, 'none', cap=100.0)])
    mo.md(f"""
    ## スライド 3: 季節の COP と、似た 3 つの数

    合成の気候（正弦波。実在の地域ではない）で、容量に余裕があるときの 4 つの数。

    | 気候 | 季節の COP | 平均外気温での COP | 熱量で重みづけた COP | COP の時間平均 |
    | --- | --- | --- | --- | --- |
    {_rows}

    季節の COP は熱量の合計 ÷ 電力量の合計で、時間平均とも、平均外気温での値とも違う。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {dd.fhp.CLIMATE_LABEL[n]} | {d * 100:g} | {dd.season_row(n, 0.25, 'const', d)['scop']:.2f} | {dd.season_row(n, 0.25, 'const', d)['frost_hours']} |" for n in dd.HP_CLIMATES for d in dd.HP_DEFROST)
    mo.md(f"""
    ## スライド 4: 霜取りの損失

    着霜する時間に、熱の d を失うと置いたときの季節の COP（容量はページの 6 kW 相当、補助熱源あり、部分負荷の損失 Cd は 0.25）。

    | 気候 | 損失 d ％ | 季節の COP | 着霜の時間 |
    | --- | --- | --- | --- |
    {_rows}

    損失 0 の行は損失を数えないので着霜の時間も 0 と出るが、着霜そのものは損失の大きさによらず同じ時間に起きる。損失の大きさはページの仮定で、実機の測定ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L2-9](../../book/deep-dive/hvac/l2-9-heat-pump-part-load.md)、[L2-10](../../book/deep-dive/hvac/l2-10-seasonal-performance.md)
    - 計算: `src/Python/hvac/heatpump.py`（`heating_point`・`cooling_point`・`duty`・`inverter`・`plf_onoff`・`fixed_vs_variable`・`season`・`frost`・`defrost_ep`）
    - 数値の元: `data/hvac-heatpump/toa.csv`、`cap.csv`、`cool.csv`、`fixed.csv`、`cold.csv`、`dte.csv`、`part.csv`、`climate.csv`、`three.csv`、`fall.csv`、`defrost.csv`、`frost.csv`

    気候・圧縮機・熱交換器の温度差・部分負荷・霜取りは、すべてページの仮定で、実機の測定ではない。1 暖房期の計算（8760 時間）は 1 回に 0.4 秒ほどかかる。手を動かす所は「対話」の 3 つ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    toa = mo.ui.slider(-10, 15, step=1, value=0, label="外気温 ℃", show_value=True, full_width=True)
    tw = mo.ui.dropdown(options={"30 ℃": 30.0, "35 ℃（ページ）": 35.0, "45 ℃": 45.0, "55 ℃": 55.0}, value="35 ℃（ページ）", label="送水温度")
    eta = mo.ui.dropdown(options={"0.35": 0.35, "0.5": 0.5, "0.7（ページ）": 0.7, "0.9": 0.9}, value="0.7（ページ）", label="圧縮機の効率 η（電動機を含む）")
    dte = mo.ui.dropdown(options={"5 K（ページ）": 5.0, "10 K": 10.0}, value="5 K（ページ）", label="蒸発器の温度差（外気 − 蒸発温度）")
    mo.vstack([
        mo.md("## 対話 1: 外気温と能力（L2-9）\n\n蒸発温度は外気より蒸発器の温度差だけ低く、凝縮温度は送水温度より 5 K 高い。圧縮機はページのもの（押しのけ量は固定）。"),
        toa,
        tw,
        eta,
        dte,
    ])
    return dte, eta, toa, tw


@app.cell(hide_code=True)
def _(dd, dte, eta, mo, toa, tw):
    _r = dd.hp_row(float(toa.value), tw.value, eta.value, dte.value)
    _f = dd.fixed_row(eta.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 蒸発温度・凝縮温度 | {_r['te']:.1f} ℃・{_r['tc']:.1f} ℃ |",
            f"| 暖房の COP | {_r['cop_h']:.2f}（カルノー COP の {_r['ratio_carnot']:.3f} 倍） |",
            f"| 体積効率 | {_r['lam']:.3f} |",
            f"| 暖房の出力・電力 | {_r['q_kw']:.2f} kW・{_r['p_kw']:.2f} kW |",
            f"| 外気 7 ℃に対する COP・能力の比 | {_r['cop_ratio']:.3f}・{_r['cap_ratio']:.3f} |",
            f"| 隙間容積の効果を除いた能力の比 | {_r['no_lam']:.3f} |",
        ])),
        mo.md("\n".join([
            "36 章の 1 日（外気は正弦波、同じ熱を毎時間出す）の電力量。",
            "",
            "| 見積り | 電力量 kWh |",
            "| --- | --- |",
            f"| 固定の COP（ページの仮定の値） | {_f['fixed']:.2f} |",
            f"| 定格点（7 ℃）の COP で固定（{_f['rated_cop']:.2f}） | {_f['e_rated']:.2f} |",
            f"| 各時刻のサイクルの COP | {_f['variable']:.2f}（定格点の固定に対して {_f['variable_vs_rated'] * 100:+.1f} ％） |",
        ])),
        mo.Html(dd.hp_chart(tw.value, eta.value, dte.value, float(toa.value))),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    r_inv = mo.ui.slider(0.1, 1.0, step=0.1, value=0.5, label="インバータの回転数比", show_value=True, full_width=True)
    aux = mo.ui.dropdown(options={"0（補機なし）": 0.0, "0.05": 0.05, "0.1": 0.1, "0.2": 0.2}, value="0.05", label="補機の電力（全速の圧縮機動力に対する割合）")
    t_cyc = mo.ui.dropdown(options={"10 分": 10.0, "20 分（ページ）": 20.0, "30 分": 30.0}, value="20 分（ページ）", label="発停の周期")
    tau = mo.ui.dropdown(options={"0.5 分": 0.5, "1 分（ページ）": 1.0, "2 分": 2.0}, value="1 分（ページ）", label="立ち上がりの時定数")
    mo.vstack([
        mo.md("## 対話 2: 部分負荷（L2-9）\n\n外気 7 ℃・送水 35 ℃。インバータは熱交換器の面積を一定に保ち、補機の電力は回転数によらず一定。発停は同じ負荷率での COP。"),
        r_inv,
        aux,
        t_cyc,
        tau,
    ])
    return aux, r_inv, t_cyc, tau


@app.cell(hide_code=True)
def _(aux, dd, mo, r_inv, t_cyc, tau):
    _p = dd.part_row(r_inv.value, aux.value, t_cyc.value, tau.value)
    _full = dd.part_row(1.0, aux.value, t_cyc.value, tau.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 負荷率（全速の熱量に対する） | {_p['plr']:.3f} |",
            f"| インバータの COP（補機を含む） | {_p['cop']:.2f}（圧縮機だけ {_p['cop_comp']:.2f}） |",
            f"| 全速の COP（同じ補機を含む） | {_full['cop']:.2f} |",
            f"| 発停の COP | {_p['cop_onoff']:.2f} |",
            f"| 全速の圧縮機だけの COP に対する比（インバータ・発停） | {_p['inv_ratio']:.3f}・{_p['onoff_ratio']:.3f} |",
            f"| 蒸発温度・凝縮温度 | {_p['te_c']:.1f} ℃・{_p['tc_c']:.1f} ℃ |",
        ])),
        mo.Html(dd.part_chart(aux.value, t_cyc.value, tau.value, r_inv.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    clim = mo.ui.dropdown(options={"寒く乾いた": "cold-dry", "温和で湿った": "mild-humid"}, value="寒く乾いた", label="合成の気候")
    cap = mo.ui.dropdown(options={"3 kW": 3.0, "6 kW（ページ）": None, "10 kW": 10.0, "20 kW": 20.0, "100 kW（余裕あり）": 100.0}, value="6 kW（ページ）", label="定格容量（7 ℃・送水 35 ℃）")
    cd = mo.ui.dropdown(options={"0": 0.0, "0.1": 0.1, "0.25（ページ）": 0.25, "0.4": 0.4}, value="0.25（ページ）", label="部分負荷の損失 Cd")
    defrost = mo.ui.dropdown(options={"なし": "none", "一定の割合": "const", "EnergyPlus の式": "ep"}, value="一定の割合", label="霜取りの損失")
    d_const = mo.ui.slider(0.0, 0.2, step=0.05, value=0.1, label="一定の割合の損失 d（着霜の時間に失う熱の割合）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 季節の COP（L2-10）\n\n暖房の負荷は外気が 15 ℃より低い時間の 0.3 kW/K 倍。送水温度は暖房曲線。外気が低くて容量が足りない時間は補助熱源（COP 1）。"),
        clim,
        cap,
        cd,
        defrost,
        d_const,
    ])
    return cap, cd, clim, d_const, defrost


@app.cell(hide_code=True)
def _(cap, cd, clim, d_const, dd, defrost, mo):
    _s = dd.season_row(clim.value, cd.value, defrost.value, d_const.value, cap.value)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 季節の COP（ヒートポンプ + 補助熱源） | {_s['scop']:.2f} |",
        f"| 平均外気温（暖房の時間）での COP | {_s['cop_at_mean']:.2f}（平均 {_s['mean_toa'] - dd.T0:.1f} ℃） |",
        f"| COP の時間平均 | {_s['mean_cop']:.2f} |",
        f"| 熱量で重みづけた COP | {_s['q_weighted_cop']:.2f} |",
        f"| 季節の COP < 平均外気温での COP < 時間平均 | {'成り立つ' if _s['order_ok'] else '成り立たない'} |",
        f"| 補助熱源の熱量の割合 | {_s['backup_share'] * 100:.1f} ％ |",
        f"| 容量が足りない時間 | {_s['bal_hours']} 時間（暖房の {_s['hours']} 時間のうち） |",
        f"| 着霜とみなす時間 | {_s['frost_hours']} 時間 |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を比べる（生の浮動小数は相対 1e-9、着霜は有無）
    _checks = {
        "toa.csv・cap.csv・cool.csv・dte.csv（L2-9。外気温と能力）": dd.compare_hp_cycle(),
        "fixed.csv・cold.csv・part.csv（L2-9。固定 COP と部分負荷）": dd.compare_hp_day_and_part(),
        "climate.csv・three.csv・fall.csv・defrost.csv・frost.csv（L2-10。季節と霜取り）": dd.compare_hp_season(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。ページの冒頭にある、補間の誤差の表と暖房期の細かい図は、ここでは再計算しない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の式で、ページに omc の実行は無い。ここにはボタンも記録済みの値も置かない。冷媒の表（omc の記録）は読むだけ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 配管網と弁: [L2-4](../../book/deep-dive/hvac/l2-4-pipe-network.md)（ノート `dd_hvac_network.py`）
    - 確かめる問い: [exercises/heatpump.md](../../book/deep-dive/hvac/exercises/heatpump.md)
    """)
    return


if __name__ == "__main__":
    app.run()
