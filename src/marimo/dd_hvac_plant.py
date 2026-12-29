import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python（src/Python/hvac/plant.py）で、チラー・冷却塔・氷蓄熱・プラントの 1 日の式の写し。ページの omc の記録（data/hvac-plant-omc/）は照合と 1 日の表で読むだけで、再計算もしない。ノートが動かすモデルは無く、OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 熱源プラントとチラー・冷却塔・氷蓄熱: 部分負荷、冷却水温、塔の式、1 日の電力

    ページ: [L3-8 熱源プラントの組立](../../book/deep-dive/hvac/l3-8-plant-assembly.md)、[L3-9 チラー・冷却塔・氷蓄熱](../../book/deep-dive/hvac/l3-9-chiller-cooling-tower.md)。

    - 動かすもの: チラーの負荷・冷却水の入口温度・冷水の出口温度、冷却塔の湿球温度・入口水温・ファンの信号・水流量の比、氷槽の SOC・入口温度・温度差・流量、塔の出口温度の設定・冷水流量を変えるか、台数制御の負荷・冷却水温・ポンプの扱い。
    - 見るもの: COP の曲線、冷却水温を変えたときの COP、塔の出口温度の 3 つの式、氷槽の熱流量、1 日の電力量と COP、1 台と 2 台の電力。
    - 確かめること: ElectricEIR の COP が最大になる負荷は冷却水温と冷水の出口温度で動き（出口 8.89 ℃・冷却水 13〜26 ℃ で 0.78〜0.94、ページの冷却水 26.67 ℃ では 0.76 付近）、部分負荷率 0.10 以下では COP が一定になる。カルノー形は負荷が下がるほど COP が上がる。冷水の出口温度を 8.89 ℃ から 1 K 上げると、カルノー形の COP は選べるどの条件でも数 % から 2 割を超えるまで上がる（冷却水が低く負荷が小さいほど大きい）。ElectricEIR の COP は、冷却水 13〜17 ℃ ではどの負荷でも上がるが、冷却水 24〜26 ℃ の負荷 0.2〜0.7 では下がる。「冷却水が低いほど COP が上がる」は、カルノー形ではいつも成り立つが、ElectricEIR は冷水の出口 8.89 ℃ の負荷 0.15〜0.65 で成り立たない。入口水 33.52 ℃（設計）では、York の式は設計点（湿球 22 ℃）で固定アプローチと一致し、それより低い湿球では固定アプローチが低く、高い湿球では高い。York と Merkel の積分は設計の入口水温で 0.5 K 以内で合う。ファン信号 0.5 の動力は、信号の 3 乗の動力より小さい。氷槽の充電の熱流量は、上限に当たる間を除いて SOC が増えると減り（入口 −5 ℃ の条件では 0.95 で 0 になる場合がある）、融解は SOC が増えると増えて流量の上限で頭打ちになる。プラントの 1 日の全電力は、塔の出口温度の設定を 18 ℃ から 30 ℃ へ上げるほど減り（Python も omc の記録も）、32 ℃ で再び増える。ファンの電力量は設定が高いほど減り、プラントの COP はチラー単体の COP より低い。冷水流量を可変にすると冷水ポンプと全電力が減る。2 台の電力が 1 台より低い負荷は、冷却水 13〜26 ℃ のどの組み合わせでも無く、1 台が運べる最大の負荷は冷却水温で変わる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = []
    for _f in (0.1, 0.25, 0.5, 0.75, 1.0):
        _r = dd.pl_chiller_row(_f, 24.0)
        _rows.append(f"| {_f:g} | {_r['eir']['plr1']:.3f} | {_r['eir']['COP']:.3f} | {_r['carnot']['COP']:.3f} |")
    _table = "\n".join(_rows)
    mo.md(f"""
    ## スライド 1: COP は負荷だけでは決まらない

    冷水の流量を公称の何倍かにして（温度差は 10.89 K 一定）、冷水出口 8.89 ℃・冷却水入口 24 ℃ で COP を比べる。ElectricEIR は記録（McQuay の 471.2 kW）の曲線、Carnot_TEva は部分負荷の多項式を持たない形。

    | 負荷（流量 ÷ 公称） | 部分負荷率 | COP（ElectricEIR） | COP（カルノー形） |
    | --- | --- | --- | --- |
    {_table}

    EIR は、部分負荷で COP が上がりきった後、低負荷では下がる。カルノー形は部分負荷の補正が無く、負荷が下がるほど上がり続ける。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = []
    for _wb in (5.0, 10.0, 15.0, 22.0, 26.0):
        _r = dd.pl_tower_row(_wb)
        _rows.append(f"| {_wb:g} | {_r['york']:.2f} | {_r['fixed']:.2f} | {_r['merkel']:.2f} | {_r['q_york']:.0f} | {_r['q_fixed']:.0f} | {_r['q_merkel']:.0f} |")
    _table = "\n".join(_rows)
    mo.md(f"""
    ## スライド 2: 塔の出口温度は湿球温度に近づく

    入口水 33.52 ℃、冷却水 19.24 kg/s、ファン全速、設計流量。湿球温度ごとの出口水温（℃）と放熱（kW）。

    | 湿球 ℃ | York ℃ | 固定アプローチ ℃ | Merkel（Python）℃ | 放熱 York kW | 放熱 固定 kW | 放熱 Merkel kW |
    | --- | --- | --- | --- | --- | --- | --- |
    {_table}

    固定アプローチは設計点（湿球 22 ℃）の 4.67 K を湿球温度にそのまま足すので、低い湿球では出口水温が湿球に近づきすぎる。York と Merkel は、湿球が低くても出口水温がそこまで下がらない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = []
    for _s in (0.05, 0.3, 0.5, 0.8, 0.95):
        _c, _m = dd.pl_ice_row('charge', _s, -5.0, 2.0), dd.pl_ice_row('melt', _s, 10.0, 2.0)
        _rows.append(f"| {_s:g} | {_c['q'] / 1000.0:.1f} | {_m['q'] / 1000.0:.1f} |")
    _table = "\n".join(_rows)
    mo.md(f"""
    ## スライド 3: 氷槽は満ちるほど充電が遅く、減るほど融解が遅い

    氷 1000 kg の槽（記録の曲線）の熱流量 kW（正は充電）。流量 1 kg/s。充電は入口 −5 ℃・温度差 2 K、融解は入口 10 ℃・温度差 2 K。

    | SOC | 充電 kW | 融解 kW |
    | --- | --- | --- |
    {_table}

    充電は水の流量で決まる上限（流量 × 比熱 × 氷点との差）にまず当たり、SOC が増えると曲線で下がる（入口 −5 ℃ の条件では 0.95 で 0 になる場合がある）。融解は氷が減ると小さくなる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = []
    for _s in (18, 22, 26, 30, 32):
        _p, _o = dd.pl_day(_s, False), dd.pl_omc_day(dd.PL_TAGS[_s])
        _rows.append(f"| {_s} | {_p['total']:.1f} | {_o['total']:.1f} | {_p['P_fan']:.1f} | {_o['EFan_kWh']:.1f} | {_p['cop_plant']:.2f} | {_o['cop_plant']:.2f} | {_p['cop_chiller']:.2f} | {_o['cop_chiller']:.2f} |")
    _table = "\n".join(_rows)
    _caps = " ・ ".join(f"{t:g} ℃: {dd.pl_staging_cap(t)} kW" for t in (13.0, 18.0, 24.0, 26.0))
    mo.md(f"""
    ## スライド 4: 塔の設定を上げると、ファンの電力は減る

    冷水出口 8.89 ℃、冷水流量は一定の 1 日（kWh/日）。Python は準定常（1 時間を 2 刻み）、omc はページの記録。COP の分子はプラントでは負荷、チラー単体では蒸発器の冷却量。

    | 塔の出口設定 ℃ | 全電力 Python | 全電力 omc | ファン Python | ファン omc | プラントの COP Python | プラントの COP omc | チラーの COP Python | チラーの COP omc |
    | --- | --- | --- | --- | --- | --- | --- | --- | --- |
    {_table}

    27 ℃ 以上の設定は、冷却水が記録の範囲（26.67 ℃ まで）を超える外挿。1 台のチラーが運べる最大の負荷（20 kW 刻み）は、冷却水温で変わる: {_caps}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L3-8](../../book/deep-dive/hvac/l3-8-plant-assembly.md)、[L3-9](../../book/deep-dive/hvac/l3-9-chiller-cooling-tower.md)
    - 計算: `src/Python/hvac/plant.py`（`eir_point`・`carnot_point`・`york_leaving`・`merkel_number`・`merkel_two`・`ice_q`・`lmtd_star`・`plant_day`・`staging`）
    - 数値の元: `data/hvac-plant/` の CSV。omc の記録は `data/hvac-plant-omc/`（読むだけ）

    チラーの記録（McQuay、471.2 kW）、塔の設計点、負荷と外気は、ライブラリの記録かページの仮定で、実機の値ではない。「冷却水が低いほど COP が上がる」は、ElectricEIR の曲線が記録の範囲の内側でも成り立たない所がある（冷水の出口温度を変えると、成り立たない負荷の範囲も変わる）。1 日の Python は準定常で、冷水ポンプの熱を負荷に足さない（塔の出口温度の設定が 25 ℃ までは、omc はそのぶんチラーの電力が 0.8 % ほど高い。26 ℃ 以上では、この差はその大きさにならない）。Python のポンプは水の密度を 1000 kg/m³ とし、omc は 995.586 kg/m³。塔の出口温度の設定は、ファン信号（0.3〜1）で出口水温をその値に保つ制御で、設定が高いと信号が 0.3 に張り付く。Python は信号 0.3 未満の領域を再現せず、そのときのファンの電力は、実際より大きい側の値（上限）になる。台数制御は、同じ 2 台で負荷を等分する単純な規則。手を動かす所は「対話」の 5 つ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    load = mo.ui.slider(0.1, 1.0, step=0.05, value=0.5, label="負荷（冷水流量 ÷ 公称）", show_value=True, full_width=True)
    t_con = mo.ui.slider(13, 26, step=1, value=24, label="冷却水の入口温度 ℃", show_value=True, full_width=True)
    t_set = mo.ui.dropdown(options={"7.22 ℃": 7.22, "8.89 ℃（ページ）": 8.89, "10.0 ℃": 10.0, "12.78 ℃": 12.78}, value="8.89 ℃（ページ）", label="冷水の出口温度")
    mo.vstack([
        mo.md("## 対話 1: チラーの COP（L3-9）\n\n冷水の流量を公称の何倍かにして（温度差 10.89 K 一定）、ElectricEIR とカルノー形の定常を比べる。冷却水の入口は記録の範囲（12.78〜26.67 ℃）。冷水の出口 12.78 ℃ で冷却水が低く負荷が大きいと、チラーがその流量を運べず、値は nan と出る。"),
        load,
        t_con,
        t_set,
    ])
    return load, t_con, t_set


@app.cell(hide_code=True)
def _(dd, load, mo, t_con, t_set):
    _r = dd.pl_chiller_row(load.value, float(t_con.value), t_set.value)
    _s = dd.pl_eva_sens(load.value, float(t_con.value))
    _e, _c = _r['eir'], _r['carnot']
    mo.vstack([
        mo.md("\n".join([
            "| 量 | ElectricEIR | カルノー形 |",
            "| --- | --- | --- |",
            f"| COP | {_e['COP']:.3f} | {_c['COP']:.3f} |",
            f"| 電力 | {_e['P'] / 1000.0:.2f} kW | {_c['P'] / 1000.0:.2f} kW |",
            f"| 蒸発器の冷却量 | {-_e['Q_eva'] / 1000.0:.1f} kW | {-_c['Q_eva'] / 1000.0:.1f} kW |",
            f"| 部分負荷率 | {_e['plr1']:.3f} | カルノー形の補正 {_c['yPL']:.3f} |",
            f"| 冷水の出口を 8.89 ℃ から 1 K 上げたときの COP の変化 | {_s['eir']:+.2f} % | {_s['carnot']:+.2f} % |",
            f"| 同じとき、能力・部分負荷率の変化 | 能力 {_s['cap_up_pct']:+.2f} %・部分負荷率 {_s['plr_change_pct']:+.2f} % | |",
        ])),
        mo.Html(dd.pl_plr_chart(float(t_con.value), t_set.value, load.value)),
        mo.Html(dd.pl_tcon_chart(load.value, t_set.value, float(t_con.value))),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    wb = mo.ui.slider(5, 26, step=1, value=15, label="湿球温度 ℃", show_value=True, full_width=True)
    t_in_w = mo.ui.slider(30, 38, step=1, value=34, label="入口水温 ℃", show_value=True, full_width=True)
    y_fan = mo.ui.slider(0.3, 1.0, step=0.1, value=0.7, label="ファンの信号 y（York）", show_value=True, full_width=True)
    fw = mo.ui.slider(0.5, 1.0, step=0.25, value=0.75, label="水流量の比（York）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 冷却塔の 3 つの式（L3-9）\n\nYork は信号と水流量の比を取り、固定アプローチは湿球温度に 4.67 K を足し、Merkel の積分は全速・設計流量だけ。"),
        wb,
        t_in_w,
        y_fan,
        fw,
    ])
    return fw, t_in_w, wb, y_fan


@app.cell(hide_code=True)
def _(dd, fw, mo, t_in_w, wb, y_fan):
    _r = dd.pl_tower_row(float(wb.value), float(t_in_w.value), y_fan.value, fw.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 出口水温 York（選んだ信号・流量） | {_r['york']:.2f} ℃（レンジ {_r['range_york']:.2f} K、アプローチ {_r['app_york']:.2f} K） |",
            f"| 出口水温 固定アプローチ・Merkel（全速・設計流量） | {_r['fixed']:.2f} ℃・{_r['merkel']:.2f} ℃ |",
            f"| 放熱 York・固定・Merkel | {_r['q_york']:.0f} kW・{_r['q_fixed']:.0f} kW・{_r['q_merkel']:.0f} kW（冷却水 19.24 kg/s の出入口の差から） |",
            f"| ファンの動力（記録の曲線） | {_r['p_fan']:.0f} W |",
            f"| 信号の 3 乗の動力（公称 8 kW × y³） | {_r['p_fan_cube']:.0f} W |",
        ])),
        mo.Html(dd.pl_tower_chart(float(t_in_w.value))),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mode = mo.ui.dropdown(options={"充電（氷をつくる）": "charge", "融解（氷でとる）": "melt"}, value="充電（氷をつくる）", label="モード")
    soc = mo.ui.slider(0.05, 0.95, step=0.05, value=0.5, label="SOC", show_value=True, full_width=True)
    t_ice = mo.ui.slider(5, 15, step=1, value=5, label="入口温度の氷点との差 K（充電は氷点より下、融解は上）", show_value=True, full_width=True)
    d_ice = mo.ui.slider(1, 4, step=1, value=2, label="入口と出口の温度差 K", show_value=True, full_width=True)
    m_ice = mo.ui.slider(0.2, 2.0, step=0.2, value=1.0, label="流量 kg/s", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 氷槽（L3-9）\n\n氷 1000 kg の槽（記録の曲線）。熱流量は曲線の値と、水の流量で決まる上限（流量 × 3900 J/(kg K) × 氷点との差）の小さいほう。"),
        mode,
        soc,
        t_ice,
        d_ice,
        m_ice,
    ])
    return d_ice, m_ice, mode, soc, t_ice


@app.cell(hide_code=True)
def _(d_ice, dd, m_ice, mo, mode, soc, t_ice):
    _t_in = -float(t_ice.value) if mode.value == "charge" else float(t_ice.value)
    _r = dd.pl_ice_row(mode.value, soc.value, _t_in, float(d_ice.value), m_ice.value)
    _hit = "上限に当たっている" if abs(_r['q']) >= _r['cap'] - 1e-6 else "曲線のほうが小さい（上限に当たらない）"
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 入口・出口温度 | {_t_in:g} ℃・{_r['t_out']:g} ℃ |",
            f"| 熱流量（正は充電） | {_r['q'] / 1000.0:.2f} kW |",
            f"| 流量で決まる上限 | {_r['cap'] / 1000.0:.2f} kW（{_hit}） |",
            f"| 対数平均温度差の指標 | {_r['lmtd']:.3g} |",
        ])),
        mo.Html(dd.pl_ice_chart(mode.value, _t_in, float(d_ice.value), soc.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    set_p = mo.ui.dropdown(options={f"{s} ℃": s for s in dd.PL_SETPOINTS}, value="22 ℃", label="塔の出口温度の設定")
    var_chw = mo.ui.dropdown(options={"一定": False, "可変（負荷に比例、下限あり）": True}, value="一定", label="冷水流量")
    mo.vstack([
        mo.md("## 対話 4: プラントの 1 日（L3-8）\n\nPython の準定常の 1 日（1 つは数秒ほど。図の 11 点は初めの切り替えで十数秒）と、ページの omc の記録（冷水流量は一定のものだけ）。"),
        set_p,
        var_chw,
    ])
    return set_p, var_chw


@app.cell(hide_code=True)
def _(dd, mo, set_p, var_chw):
    _p = dd.pl_day(set_p.value, var_chw.value)
    _o = dd.pl_omc_day(dd.PL_TAGS[set_p.value])
    _same = not var_chw.value
    _om = lambda v: f"{v:.2f}" if _same else "（記録は冷水流量が一定のみ）"      # noqa: E731
    mo.vstack([
        mo.md("\n".join([
            "| 量（kWh/日） | Python | omc の記録（冷水一定） |",
            "| --- | --- | --- |",
            f"| チラー | {_p['P_chi']:.1f} | {_om(_o['EChi_kWh'])} |",
            f"| 塔のファン | {_p['P_fan']:.1f} | {_om(_o['EFan_kWh'])} |",
            f"| 冷水ポンプ | {_p['P_chw']:.1f} | {_om(_o['EChw_kWh'])} |",
            f"| 冷却水ポンプ | {_p['P_cw']:.1f} | {_om(_o['ECw_kWh'])} |",
            f"| 全電力 | {_p['total']:.1f} | {_om(_o['total'])} |",
            f"| プラントの COP（負荷 {_p['Q_load']:.0f} kWh ÷ 全電力） | {_p['cop_plant']:.2f} | {_om(_o['cop_plant'])} |",
            f"| チラーの COP（蒸発器の冷却量 ÷ チラーの電力） | {_p['cop_chiller']:.2f} | {_om(_o['cop_chiller'])} |",
        ])),
        mo.Html(dd.pl_day_chart(var_chw.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    load_kw = mo.ui.slider(20, 680, step=20, value=300, label="冷房負荷 kW", show_value=True, full_width=True)
    t_con_st = mo.ui.slider(13, 26, step=1, value=24, label="冷却水の入口温度 ℃", show_value=True, full_width=True)
    pumps = mo.ui.dropdown(options={"ポンプの電力を含める": True, "チラーだけ": False}, value="ポンプの電力を含める", label="電力の数え方")
    mo.vstack([
        mo.md("## 対話 5: 1 台か 2 台か（L3-8）\n\n同じ 2 台で負荷を等分する。1 台が運べない負荷は、1 台の電力が「1 台では運べない」と出て、2 台 ÷ 1 台は「—」になる。"),
        load_kw,
        t_con_st,
        pumps,
    ])
    return load_kw, pumps, t_con_st


@app.cell(hide_code=True)
def _(dd, load_kw, mo, pumps, t_con_st):
    _r = dd.pl_staging_row(float(load_kw.value), float(t_con_st.value), pumps.value)
    _cap = dd.pl_staging_cap(float(t_con_st.value))
    _kw = lambda v: "1 台では運べない" if v is None else f"{v / 1000.0:.1f} kW"      # noqa: E731
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 1 台の電力 | {_kw(_r['one'])} |",
            f"| 2 台（等分）の電力 | {_kw(_r['two'])} |",
            f"| 2 台 ÷ 1 台 | {'—' if _r['ratio'] is None else format(_r['ratio'], '.3f')} |",
            f"| この冷却水温で、1 台が運べる最大の負荷（20 kW 刻み） | {_cap} kW |",
        ])),
        mo.Html(dd.pl_staging_chart(float(t_con_st.value), pumps.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの条件で計算し直し、CSV の全部の値を比べる
    _checks = {
        "eir_check.csv・carnot_check.csv（L3-9。omc の掃引と Python の最大差）": dd.compare_pl_check(),
        "plr_cop.csv・tcon_cop.csv（L3-9。負荷と冷却水温の COP）": dd.compare_pl_chiller(),
        "york_wb.csv・merkel_wb.csv・merkel_tin.csv（L3-9。冷却塔の出口温度）": dd.compare_pl_tower(),
        "tcon_sweep.csv・tchw_sweep.csv（L3-8。1 日の電力と COP）": dd.compare_pl_day(),
        "staging.csv（L3-8。1 台と 2 台）": dd.compare_pl_staging(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。omc の列は記録を読んだ値で、1 日の表は記録の足し算と割り算をやり直したもの。omc の掃引との最大差の行（`eir_check.csv`・`carnot_check.csv`）は、記録を読んで Python と比べた値で、独立の検証ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python で、このノートから omc は動かさない。ページのチラー・塔・氷槽・プラントの実験は、手元の omc の記録で、ここには置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 地中熱・集熱器・放熱器・PV: [L3-10](../../book/deep-dive/hvac/l3-10-ground-solar-thermal.md)（ノート `dd_hvac_renewables.py`）
    - 確かめる問い: [exercises/plant.md](../../book/deep-dive/hvac/exercises/plant.md)
    """)
    return


if __name__ == "__main__":
    app.run()
