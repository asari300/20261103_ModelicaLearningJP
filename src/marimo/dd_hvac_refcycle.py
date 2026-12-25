import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: R134a の物性は、MSL の Modelica.Media.R134a を手元の omc で動かして作った表（data/hvac-refcycle-omc/、ページが記録した読み取り専用の記録）から読む。このノートは omc を動かさず、記録の表も作り直さない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 冷凍サイクル: COP・損失の内訳・過熱と過冷却

    ページ: [L1-5 蒸気圧縮冷凍サイクル](../../book/deep-dive/hvac/l1-5-refrigeration-cycle.md)、[L2-8 サイクルの損失](../../book/deep-dive/hvac/l2-8-cycle-losses.md)、[L3-4 R134a の媒体](../../book/deep-dive/hvac/l3-4-r134a-media.md)。

    - 動かすもの: 蒸発温度・凝縮温度、圧縮機の等エントロピー効率、過熱度・過冷却度、MSL の `isentropicEnthalpy` を使うかどうか。
    - 見るもの: 冷房と暖房の COP とカルノー COP、熱量と圧縮仕事、損失の内訳（膨張弁・圧縮機）、過熱・過冷却の効果、MSL の関数の誤差。
    - 確かめること: 冷房の COP と暖房の COP は別の量で、暖房は冷房より 1 大きい。理想サイクルの COP とカルノー COP の差の大部分は膨張弁にある。冷房の COP は圧縮機の効率に比例し、暖房は比例しない。過熱は、どこで受けるかで COP の向きが決まる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.cycle_row(dd.rc.one(dd.CASES, 0))
    mo.md(f"""
    ## スライド 1: 問い

    R134a の理想サイクル（蒸発 0 ℃・凝縮 40 ℃、等エントロピー圧縮、飽和蒸気と飽和液、等エンタルピー膨張）。**冷房と暖房の COP は、カルノー COP のどれだけか。**

    | 状態 | 温度 ℃ | 圧力 kPa | 比エンタルピー kJ/kg |
    | --- | --- | --- | --- |
    | 1 蒸発器の出口 | {_r["t1"]:.1f} | {_r["pe"] / 1000:.1f} | {_r["h1"] / 1000:.2f} |
    | 2 圧縮機の出口 | {_r["t2"]:.1f} | {_r["pc"] / 1000:.1f} | {_r["h2"] / 1000:.2f} |
    | 3 凝縮器の出口 | {_r["t3"]:.1f} | {_r["pc"] / 1000:.1f} | {_r["h3"] / 1000:.2f} |
    | 4 膨張弁の出口（乾き度 {_r["x4"]:.3f}） | {_r["t1"]:.1f} | {_r["pe"] / 1000:.1f} | {_r["h4"] / 1000:.2f} |

    冷房 COP {_r["cop_c"]:.3f}（カルノー {_r["carnot_c"]:.3f}、比 {_r["ratio_c"]:.3f}）、暖房 COP {_r["cop_h"]:.3f}（カルノー {_r["carnot_h"]:.3f}、比 {_r["ratio_h"]:.3f}）。冷却の熱量 {_r["q_e"] / 1000:.2f}・圧縮仕事 {_r["w"] / 1000:.2f}・放熱 {_r["q_c"] / 1000:.2f} kJ/kg。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {te:g} | {r['cop_c']:.2f} | {r['carnot_c']:.2f} | {r['ratio_c']:.3f} |" for te in (-30.0, -20.0, -10.0, 0.0, 10.0) for r in [dd.cycle_row(dd.pick_case(1, Te=te))])
    mo.md(f"""
    ## スライド 2: 蒸発温度を下げると

    凝縮 40 ℃ で、蒸発温度を動かしたときの冷房 COP。

    | 蒸発温度 ℃ | 理想サイクル | カルノー | 比 |
    | --- | --- | --- | --- |
    {_rows}

    蒸発温度が下がると、COP は両方とも下がる。比（理想サイクル ÷ カルノー）も下がる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _w = dd.waterfall(1.0)
    mo.md(f"""
    ## スライド 3: 差の大部分は膨張弁

    蒸発 0 ℃・凝縮 40 ℃ の冷房 COP。膨張弁を、仕事を回収する等エントロピー膨張機に替えたサイクルの COP は {_w["expander"]:.3f} で、カルノー {_w["carnot"]:.3f} とのあいだの {(_w["expander"] - _w["ideal"]) / (_w["carnot"] - _w["ideal"]) * 100:.1f} % を埋める。

    理想サイクル（膨張弁）は {_w["ideal"]:.3f}。差の大部分は、膨張弁が等エンタルピーで圧力を落とすときに捨てる仕事にある（R134a のこの条件で）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {eta:g} | {r['cop_c']:.3f} | {r['cop_h']:.3f} | {r['cop_c'] / eta:.3f} | {r['t2']:.1f} |" for eta in (0.5, 0.7, 1.0) for r in [dd.cycle_row(dd.rc.one(dd.CASES, 3, eta=eta))])
    mo.md(f"""
    ## スライド 4: 圧縮機の効率

    等エントロピー効率 η を下げると、圧縮仕事が増え、吐出温度が上がる。

    | η | 冷房 COP | 暖房 COP | 冷房 COP ÷ η | 吐出温度 ℃ |
    | --- | --- | --- | --- | --- |
    {_rows}

    冷房 COP ÷ η は一定（冷房の COP は η に比例）。暖房 COP は圧縮機の損失が熱として凝縮器へ回るので、比例しない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・出典・記録の読み方はページにある。ここでは繰り返さない。

    - ページ: [L1-5](../../book/deep-dive/hvac/l1-5-refrigeration-cycle.md)、[L2-8](../../book/deep-dive/hvac/l2-8-cycle-losses.md)、[L3-4](../../book/deep-dive/hvac/l3-4-r134a-media.md)
    - 計算: `src/Python/hvac/refcycle.py`（`balance`・`carnot_cool`・`expander_cop`・`useless_superheat_cop`）。R134a の物性の式は無く、表の値は `data/hvac-refcycle-omc/cases.csv`（omc の記録）から読む。
    - 数値の元: `data/hvac-refcycle/cop_te.csv`、`cop_tc.csv`、`eta.csv`、`superheat.csv`、`subcool.csv`、`expander.csv`、`isentropic.csv`

    表にある条件（蒸発・凝縮の温度、η、過熱度、過冷却度）しか選べない。表に無い条件は、物性を求める式が無いので計算できない。手を動かす所は「対話」の 4 つ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    sweep = mo.ui.dropdown(options={"蒸発温度を動かす（凝縮 40 ℃）": "te", "凝縮温度を動かす（蒸発 0 ℃）": "tc"}, value="蒸発温度を動かす（凝縮 40 ℃）", label="動かす温度")
    mo.vstack([
        mo.md("## 対話 1: 蒸発温度と凝縮温度（L1-5）\n\n表（omc の記録）にある温度から選ぶ。"),
        sweep,
    ])
    return (sweep,)


@app.cell(hide_code=True)
def _(dd, mo, sweep):
    _vals = dd.TE_LIST if sweep.value == "te" else dd.TC_LIST
    _default = "0" if sweep.value == "te" else "40"
    temp = mo.ui.dropdown(options={f"{v:g} ℃": v for v in _vals}, value=f"{_default} ℃", label="温度")
    temp
    return (temp,)


@app.cell(hide_code=True)
def _(dd, mo, sweep, temp):
    _g, _key = (1, "Te") if sweep.value == "te" else (2, "Tc")
    _r = dd.cycle_row(dd.pick_case(_g, **{_key: temp.value}))
    _rows = [dd.cycle_row(dd.pick_case(_g, **{_key: v})) for v in (dd.TE_LIST if sweep.value == "te" else dd.TC_LIST)]
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 蒸発・凝縮の温度 | {_r['te']:.1f} ℃・{_r['tc']:.1f} ℃（圧力 {_r['pe'] / 1000:.1f} kPa・{_r['pc'] / 1000:.1f} kPa） |",
            f"| 冷房 COP | {_r['cop_c']:.3f}（カルノー {_r['carnot_c']:.3f}、比 {_r['ratio_c']:.3f}） |",
            f"| 暖房 COP | {_r['cop_h']:.3f}（カルノー {_r['carnot_h']:.3f}、比 {_r['ratio_h']:.3f}） |",
            f"| 冷却・仕事・放熱 | {_r['q_e'] / 1000:.2f}・{_r['w'] / 1000:.2f}・{_r['q_c'] / 1000:.2f} kJ/kg（収支の閉じ {_r['closure']:.1e}） |",
            f"| 吸込の比体積の逆（密度） | {_r['d1']:.2f} kg/m³ |",
        ])),
        mo.Html(dd.sweep_chart(_rows, "the temperature", "evaporating temperature (degC)" if sweep.value == "te" else "condensing temperature (degC)", "te" if sweep.value == "te" else "tc")),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    eta = mo.ui.dropdown(options={f"{e:g}": e for e in dd.ETA_LIST}, value="0.7", label="圧縮機の等エントロピー効率 η")
    mo.vstack([
        mo.md("## 対話 2: 圧縮機の効率と損失の内訳（L2-8）\n\n蒸発 0 ℃・凝縮 40 ℃。カルノー COP から実サイクルまでの段。"),
        eta,
    ])
    return (eta,)


@app.cell(hide_code=True)
def _(dd, eta, mo):
    _r = dd.cycle_row(dd.rc.one(dd.CASES, 3, eta=eta.value))
    _w = dd.waterfall(eta.value)
    mo.md("\n".join([
        "| 段 | 冷房 COP |",
        "| --- | --- |",
        f"| カルノー | {_w['carnot']:.3f} |",
        f"| 膨張弁を膨張機に替えた理想サイクル | {_w['expander']:.3f} |",
        f"| 理想サイクル（膨張弁、η = 1） | {_w['ideal']:.3f} |",
        f"| 実サイクル（η = {eta.value:g}） | {_w['real']:.3f} |",
        "",
        f"η = {eta.value:g} のとき、冷房 COP ÷ η = {_r['cop_c'] / eta.value:.3f}（理想サイクルと同じ）、暖房 COP = {_r['cop_h']:.3f}、吐出温度 {_r['t2']:.1f} ℃、圧縮仕事 {_r['w'] / 1000:.2f} kJ/kg。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    dsh = mo.ui.dropdown(options={f"{d:g} K": d for d in dd.DT_LIST}, value="5 K", label="過熱度・過冷却度")
    mo.vstack([
        mo.md("## 対話 3: 過熱と過冷却（L2-8）\n\n蒸発 0 ℃・凝縮 40 ℃・η = 1。過熱は、蒸発器の中で受けた場合と、吸込配管で受けて冷却に数えない場合。変化は 0 K との比較。"),
        dsh,
    ])
    return (dsh,)


@app.cell(hide_code=True)
def _(dd, dsh, mo):
    _s, _c = dd.superheat_row(dsh.value), dd.subcool_row(dsh.value)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 蒸発器の中の過熱: 冷房 COP | {_s['cop']:.3f}（{_s['cop_change'] * 100:+.2f} %） |",
        f"| 蒸発器の中の過熱: 冷却の熱量・吸込の体積能力 | {_s['q_e'] / 1000:.2f} kJ/kg・{_s['vol'] / 1000:.0f} kJ/m³（{_s['vol_change'] * 100:+.2f} %） |",
        f"| 蒸発器の中の過熱: 吐出温度 | {_s['t2']:.1f} ℃ |",
        f"| 吸込配管で受けた過熱（冷却に数えない）: 冷房 COP | {_s['useless']:.3f}（{_s['useless_change'] * 100:+.2f} %） |",
        f"| 過冷却: 冷房 COP | {_c['cop']:.3f}（{_c['cop_change'] * 100:+.2f} %）、暖房 COP {_c['cop_h']:.3f}（{_c['cop_h_change'] * 100:+.2f} %） |",
        f"| 過冷却: 膨張弁の出口の乾き度 | {_c['x4']:.3f} |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    te_i = mo.ui.dropdown(options={f"{v:g} ℃": v for v in dd.TE_LIST}, value="-10 ℃", label="蒸発温度（凝縮 40 ℃）")
    mo.vstack([
        mo.md("## 対話 4: MSL の `isentropicEnthalpy`（L3-4）\n\n圧縮の出口の比エンタルピーを、MSL の関数で求めた場合と、エントロピーの二分法で求めた場合の COP。MSL の関数は、ある蒸発温度でエントロピーがずれた状態を返した（手元の実行）。"),
        te_i,
    ])
    return (te_i,)


@app.cell(hide_code=True)
def _(dd, mo, te_i):
    _r = dd.isentropic_row(te_i.value)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| MSL の `isentropicEnthalpy` が返した状態のエントロピーのずれ | {_r['ds_msl']:.2f} J/(kg·K) |",
        f"| 吐出のエンタルピーの差（MSL - 二分法） | {_r['dh']:.2f} kJ/kg |",
        f"| 冷房 COP（MSL の関数／二分法） | {_r['cop_msl']:.3f}／{_r['cop_bis']:.3f}（{_r['over'] * 100:+.1f} %） |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を比べる（isentropic.csv はページの表と同じ書式の文字列、ほかは相対 1e-9）
    _checks = {
        "cop_te.csv・cop_tc.csv（L1-5。蒸発 6 点・凝縮 5 点 × 6 列）": dd.compare_cop_sweeps(),
        "eta.csv・superheat.csv・subcool.csv・expander.csv（L1-5・L2-8）": dd.compare_eta_and_losses(),
        "isentropic.csv（L3-4。蒸発 7 点）": dd.compare_isentropic(),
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
    ## `.mo` の実行: このノートは omc を動かさない

    ページの R134a の表は、`Modelica.Media.R134a.R134a_ph`（MSL 4.1.0）を手元の omc で動かして作った記録（`data/hvac-refcycle-omc/`）で、1.27.2 では動かしていない。ノートはボタンも omc も置かず、この記録の表を読んで COP の収支を計算するだけ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 換気: [L2-15](../../book/deep-dive/hvac/l2-15-ventilation-co2.md)（ノート `dd_hvac_vent.py`）
    - 確かめる問い: [exercises/refcycle.md](../../book/deep-dive/hvac/exercises/refcycle.md)
    """)
    return


if __name__ == "__main__":
    app.run()
