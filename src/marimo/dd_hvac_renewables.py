import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python（src/Python/hvac/renewables.py）で、地中熱の無限線熱源・集熱器の式・放熱器・PV と電池の式の写し。ページの omc の記録（data/hvac-renewables-omc/）は照合で読むだけで、再計算もしない。ノートが動かすモデルは無く、OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 地中熱・太陽熱集熱器・放熱器・PV と電池: 時間とともに増える温度、止まった水、細かい要素、傾き

    ページ: [L3-10 地中熱と太陽熱集熱器](../../book/deep-dive/hvac/l3-10-ground-solar-thermal.md)、[L3-11 放熱器・PV・電池](../../book/deep-dive/hvac/l3-11-terminals-pv-battery.md)。

    - 動かすもの: 地中の熱伝導率・ボーリングの本数と間隔・時間、集熱器に当たる太陽の位置・入口温度・流量・区間の数・止まった水が受ける日射、放熱器の供給温度・流量・要素の数、PV の傾き・方位・日・緯度、電池の電力・時間・容量。
    - 見るもの: 壁温の上昇と omc の記録の差、集熱器の効率と出口温度、止まった水の温度、放熱量と必要な大きさ、傾きごとの日射量、電池の SOC と 1 日の収支。
    - 確かめること: 無限線熱源の壁温の上昇は時間とともに増える。熱伝導率を 2 倍にすると、1 時間以上では上昇は半分より大きく（半分にはならない）、5 分では逆に増える。2 本のボーリングの上昇は、間隔 6 m では 30 日から、間隔 3 m では 5 日から 1 本より大きくなり（それより短い時間は、表示の桁では 1 本と同じ）、間隔が近いほど大きい。omc の記録と 1 % 以内で合うのは、選べる 10 点のうち 2 日・5 日・30 日の 3 点だけで、短いと omc が大きく、長いと小さい。集熱器の効率は、入射角が大きいほど（そのとき入射角の補正も傾斜面の日射も小さい）、入口温度が高いほど下がり、集熱している（有効な熱が正の）条件では、流量を減らすと出口温度は上がって有効な熱は減る（集熱できない条件では逆に、出口温度が下がり、熱の損失は減る）。区間を 10 に細かくすると、80 ℃・0.01 kg/s で集熱している（有効な熱が正の）条件では、3 区間より有効な熱が大きい。止まった水の釣り合いの温度が 128 ℃ を超える大きな取得では、ライブラリの取得の絞りに入り、絞りを含める omc では止まった水の温度が Python の値より低くなる（記録にあるのは取得の大きい 1 条件だけ）。放熱器は、流量を半分にしても放熱は半分にならず、流量が公称の 0.7 以下では要素が多いほど放熱が大きく（公称に近い流量の低温では逆）、供給温度が低いほど同じ 1000 W に必要な大きさが増える。PV は、南向きでは冬至の最適な傾きが夏至より大きく、東向きと西向きは千分の 1 以内で同じ日射量になり、南向きの壁は 3 つの緯度のどれでも冬至には水平面より多く夏至には少ない。電池の往復の効率は電力・時間によらず 0.81 で、モデルは SOC を 0〜1 に打ち切らない。自家消費の制御は SOC を 0〜1 に収め、電池を大きくすると買電が減る（0 になれば 0 のまま）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _om = dd.rn_ground_omc()
    _rows = "\n".join(
        f"| {lab} | {t / dd.RN_DAY:.4g} | {dd.rn_ground_row(t)['rise']:.2f} | {om:.2f} | {100.0 * (om - dd.rn_ground_row(t)['rise']) / dd.rn_ground_row(t)['rise']:+.1f} |"
        for lab, t, om in _om)
    mo.md(f"""
    ## スライド 1: 地中の温度は、長い時間では時間の対数で増える

    深さ 100 m のボーリングが 1 m あたり {dd.RN_Q} W を出し続けたときの壁温の上昇 K（熱伝導率 2.5 W/(m K)、1 本、1 年 = 360 日）。無限線熱源と、ページの omc の記録。

    | 時間 | 日 | 無限線熱源 K | omc の記録 K | omc − 無限線熱源 % |
    | --- | --- | --- | --- | --- |
    {_rows}

    短い時間は、孔に半径がある（円筒熱源）ことで omc が大きい。長い時間は、孔の長さが有限である（有限線熱源）ことの効果で omc が小さい。ページの説明では、1 % 以内で合うのは 2 日から 70 日の間だけ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {lab} | {r['inc']:.1f} | {r['iam']:.3f} | {r['g_tot']:.0f} | {r['gain']:.0f} | {r['use']:.0f} | {r['eta']:.3f} | {r['stag']:.1f} |"
        for lab, sun in dd.RN_COL_SUN.items() for r in [dd.rn_col_row(sun, 40.0, 0.1)])
    _st = dd.rn_stag_records()
    mo.md(f"""
    ## スライド 2: 集熱器の効率は入射角と温度で決まる

    EN12975 の記録の集熱器（面積 4.302 m²）に、夏至の 6 つの時刻の太陽が当たる（直達と拡散の日射の強さは時刻によらず一定に置く）。入口 40 ℃・流量 0.1 kg/s・外気 20 ℃、3 区間。

    | 時刻 | 入射角 ° | 入射角の補正 | 傾斜面の日射 W/m² | 吸収 W | 有効な熱 W | 効率 | 止まった水の温度 ℃ |
    | --- | --- | --- | --- | --- | --- | --- | --- |
    {_rows}

    止まった水の温度は、吸収した熱と損失が釣り合う点（ライブラリの取得の絞りを含まない）。ページの記録の 2 条件では、取得 {_st['stag_300']['gain']:.1f} W/m² で Python {_st['stag_300']['py']:.1f} ℃・omc {_st['stag_300']['omc']:.1f} ℃、取得 {_st['stag_900']['gain']:.1f} W/m² で Python {_st['stag_900']['py']:.1f} ℃・omc {_st['stag_900']['omc']:.1f} ℃。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {t} | {r['q']:.1f} | {r['size']:.2f} | {r3['q']:.1f} | {100.0 * (r3['q'] / r['q'] - 1.0):.1f} |"
        for t in (75, 55, 45, 35) for r in [dd.rn_rad_row(float(t), 1.0)] for r3 in [dd.rn_rad_row(float(t), 3.0)])
    mo.md(f"""
    ## スライド 3: 放熱器は低温ほど大きく要る

    公称は供給 75 ℃・戻り 65 ℃・室温 20 ℃で 1000 W（5 要素）。同じ放熱器を、供給温度を下げて公称流量で使ったときの放熱量と、同じ 1000 W に必要な大きさ（公称の倍数）。

    | 供給温度 ℃ | 放熱 W（公称流量） | 同じ 1000 W に必要な大きさ（倍） | 放熱 W（3 倍の流量） | 3 倍の流量での増え % |
    | --- | --- | --- | --- | --- |
    {_rows}

    流量を増やしても、放熱は供給温度に引き上げられた平均温度の分しか増えない。低温の供給では、大きさを増やすほうが効く。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {lab} | {dd.rn_best_tilt(12, 21, 0.0, lat)[0]}° | {dd.rn_best_tilt(6, 21, 0.0, lat)[0]}° | {dd.rn_pv_row(90.0, 0.0, 12, 21, lat)['e'] / dd.rn_pv_row(0.0, 0.0, 12, 21, lat)['e']:.2f} | {dd.rn_pv_row(90.0, 0.0, 6, 21, lat)['e'] / dd.rn_pv_row(0.0, 0.0, 6, 21, lat)['e']:.2f} |"
        for lab, lat in dd.RN_LATS.items())
    _b = dd.rn_bat_row(2000.0, 3)
    mo.md(f"""
    ## スライド 4: 冬は最適な傾きまで傾けるほど効き、電池は 2 割弱を失う

    南向きの面の、晴天の日の日射量が最大になる傾き（5° 刻み）と、南向きの壁（90°）の日射量が水平面の何倍か。

    | 緯度 | 冬至の最適な傾き | 夏至の最適な傾き | 壁 ÷ 水平（冬至） | 壁 ÷ 水平（夏至） |
    | --- | --- | --- | --- | --- |
    {_rows}

    電池は充電と放電にそれぞれ効率 0.9 がかかる。2000 W で 3 時間入れる（{_b['e_in_kwh']:.1f} kWh）と、同じ電力で SOC が元に戻るまで出せるのは {_b['e_out_kwh']:.2f} kWh で、比は {_b['ratio']:.2f}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L3-10](../../book/deep-dive/hvac/l3-10-ground-solar-thermal.md)、[L3-11](../../book/deep-dive/hvac/l3-11-terminals-pv-battery.md)
    - 計算: `src/Python/hvac/renewables.py`（`rise_constant`・`g_ils`・`col_absorbed`・`col_outlet`・`col_use`・`col_stagnation`・`rad_chain`・`rad_continuous`・`rad_size_for`・`day_energy`・`battery_soc_step`・`round_trip`・`control`）
    - 数値の元: `data/hvac-renewables/` の CSV。omc の記録は `data/hvac-renewables-omc/`（読むだけ）

    地中の計算は、熱の流れが 1 本の線から広がる解（無限線熱源）で、1 年を 360 日としたページの約束に合わせる。ページの omc の記録との差は 2〜70 日の間でだけ 1 % 以内で、その外では上の表のとおり 1 % を超えて外れる。止まった水の温度は、ライブラリが 128 ℃ から絞って 130 ℃ で 0 にする取得の絞りを含めない式で、絞りの内側の条件では、絞りを含めた omc より高く出る（記録にあるのは 1 条件）。PV の日射量は L1-7 の晴天の合成（実測ではない）で、配列は 20 m² の仮定。電池のモデルは、SOC を 0〜1 に打ち切らない（範囲の外では警告だけ）。「自家消費の制御」は Python 側で SOC を 0〜1 に収めている。ここの日の負荷は、ページの熱ポンプの合成の日で、実測ではない。手を動かす所は「対話」の 5 つ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    k_soil = mo.ui.dropdown(options={f"{k:g} W/(m K)": k for k in dd.RN_KS}, value="2.5 W/(m K)", label="地中の熱伝導率")
    bores = mo.ui.dropdown(options=dd.RN_BORES, value="1 本", label="ボーリングの本数と間隔")
    t_ground = mo.ui.dropdown(options={lab: t for lab, t in dd.RN_TIMES}, value="1y", label="時間（1y = 360 日）")
    mo.vstack([
        mo.md("## 対話 1: 地中の壁温の上昇（L3-10）\n\n30 W/m を出し続けたときの無限線熱源。2 本のときは同じ負荷の 2 本が間隔をあけて並ぶ。"),
        k_soil,
        bores,
        t_ground,
    ])
    return bores, k_soil, t_ground


@app.cell(hide_code=True)
def _(bores, dd, k_soil, mo, t_ground):
    _n, _sp = bores.value
    _r = dd.rn_ground_row(t_ground.value, k_soil.value, _n, _sp)
    _lab = next(lab for lab, t in dd.RN_TIMES if t == t_ground.value)
    _om = {lab: v for lab, _, v in dd.rn_ground_omc()}[_lab]
    _cmp = f"{_om:.2f} K（無限線熱源の 1 本と比べて {100.0 * (_om - _r['single']) / _r['single']:+.1f} %）" if k_soil.value == 2.5 else "記録は熱伝導率 2.5 のみ"
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 壁温の上昇（選んだ本数と間隔） | {_r['rise']:.3f} K |",
            f"| 1 本のとき | {_r['single']:.3f} K |",
            f"| 時間 ÷ 孔の特性時間 | {_r['t_over_ts']:.4f}（特性時間 {_r['ts_years']:.1f} 年） |",
            f"| 熱拡散率 | {_r['alpha']:.3e} m²/s |",
            f"| omc の記録（熱伝導率 2.5・1 本） | {_cmp} |",
        ])),
        mo.Html(dd.rn_ground_chart(k_soil.value, _n, _sp)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    sun = mo.ui.dropdown(options=dd.RN_COL_SUN, value="10 時", label="太陽の位置（夏至）")
    t_in = mo.ui.slider(20, 90, step=10, value=50, label="入口温度 ℃", show_value=True, full_width=True)
    flow_col = mo.ui.slider(0.01, 0.2, step=0.01, value=0.03, label="流量 kg/s", show_value=True, full_width=True)
    n_seg = mo.ui.dropdown(options={f"{n} 区間": n for n in dd.RN_SEG}, value="3 区間", label="集熱器の区間の数")
    gain_st = mo.ui.slider(100, 700, step=50, value=300, label="止まった水が受ける日射の取得 W/m²", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 集熱器と止まった水（L3-10）\n\n外気 20 ℃。取得は吸収した日射（面積あたり）。"),
        sun,
        t_in,
        flow_col,
        n_seg,
        gain_st,
    ])
    return flow_col, gain_st, n_seg, sun, t_in


@app.cell(hide_code=True)
def _(dd, flow_col, gain_st, mo, n_seg, sun, t_in):
    _r = dd.rn_col_row(sun.value, float(t_in.value), flow_col.value, n_seg.value)
    _s = dd.rn_stag_row(float(gain_st.value))
    _recs = dd.rn_stag_records()
    _note = "ライブラリの取得の絞り（128 ℃ から）の内側。絞りを含める omc では、この値より低く止まる" if _s['over_taper'] else "絞りの外側。記録の stag_300 で Python と omc が一致する範囲"
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 入射角・入射角の補正 | {_r['inc']:.1f}°・{_r['iam']:.3f} |",
            f"| 傾斜面の日射・吸収 | {_r['g_tot']:.0f} W/m²・{_r['gain']:.0f} W |",
            f"| 出口温度 | {_r['t_out']:.2f} ℃ |",
            f"| 有効な熱・損失 | {_r['use']:.1f} W・{_r['loss']:.1f} W |",
            f"| 効率 | {_r['eta']:.4f} |",
            f"| 取得 {gain_st.value} W/m² で止まった水の釣り合う温度 | {_s['t']:.1f} ℃（{_note}） |",
            f"| 記録の 2 条件（Python・omc） | 取得 {_recs['stag_300']['gain']:.1f}: {_recs['stag_300']['py']:.1f}・{_recs['stag_300']['omc']:.1f} ℃、取得 {_recs['stag_900']['gain']:.1f}: {_recs['stag_900']['py']:.1f}・{_recs['stag_900']['omc']:.1f} ℃ |",
        ])),
        mo.Html(dd.rn_col_chart(sun.value, float(t_in.value), flow_col.value, n_seg.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    t_rad = mo.ui.slider(35, 75, step=10, value=55, label="供給温度 ℃", show_value=True, full_width=True)
    flow_rad = mo.ui.slider(0.1, 1.0, step=0.1, value=0.5, label="流量 ÷ 公称流量", show_value=True, full_width=True)
    n_ele = mo.ui.dropdown(options={"5 要素": 5, "10 要素": 10, "20 要素": 20}, value="5 要素", label="要素の数")
    mo.vstack([
        mo.md("## 対話 3: 放熱器（L3-11）\n\n公称（75 ℃・65 ℃・20 ℃）で 1000 W になるよう UA を決めた放熱器。要素の数を変えると、1 要素あたりの UA が変わる。"),
        t_rad,
        flow_rad,
        n_ele,
    ])
    return flow_rad, n_ele, t_rad


@app.cell(hide_code=True)
def _(dd, flow_rad, mo, n_ele, t_rad):
    _r = dd.rn_rad_row(float(t_rad.value), flow_rad.value, n_ele.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 戻り温度 | {_r['t_out']:.2f} ℃ |",
            f"| 放熱量 | {_r['q']:.1f} W（公称の {100.0 * _r['share']:.1f} %） |",
            f"| 要素が無限に多い式 | {_r['q_cont']:.1f} W |",
            f"| 同じ 1000 W に必要な大きさ（公称の倍数、公称流量） | {_r['size']:.2f} |",
        ])),
        mo.Html(dd.rn_rad_chart(float(t_rad.value))),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    tilt = mo.ui.slider(0, 90, step=5, value=30, label="傾き °（水平 0・壁 90）", show_value=True, full_width=True)
    az = mo.ui.dropdown(options=dd.RN_AZ, value="南", label="方位")
    day_pv = mo.ui.dropdown(options=dd.RN_DAYS, value="冬至（12/21）", label="日")
    lat_pv = mo.ui.dropdown(options=dd.RN_LATS, value="35.68°N（ページ）", label="緯度")
    mo.vstack([
        mo.md("## 対話 4: PV の傾きと方位（L3-11）\n\nL1-7 の晴天の合成で、1 日の日射量 kWh/m² と、20 m² の配列（ページの仮定。面積 × 有効率 × 効率で 3.24 m² 相当）の発電量。"),
        tilt,
        az,
        day_pv,
        lat_pv,
    ])
    return az, day_pv, lat_pv, tilt


@app.cell(hide_code=True)
def _(az, day_pv, dd, lat_pv, mo, tilt):
    _m, _d = day_pv.value
    _r = dd.rn_pv_row(float(tilt.value), az.value, _m, _d, lat_pv.value)
    _bt, _be = dd.rn_best_tilt(_m, _d, az.value, lat_pv.value)
    _flat = dd.rn_pv_row(0.0, 0.0, _m, _d, lat_pv.value)['e']
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 選んだ面の日射量 | {_r['e']:.2f} kWh/m² |",
            f"| 配列の発電量 | {_r['array']:.2f} kWh |",
            f"| この方位で最大の傾き（5° 刻み） | {_bt}°（{_be:.2f} kWh/m²） |",
            f"| 水平面（南）との比 | {_r['e'] / _flat:.2f} |",
        ])),
        mo.Html(dd.rn_pv_chart(az.value, _m, _d, lat_pv.value, float(tilt.value))),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    p_bat = mo.ui.slider(500, 3000, step=500, value=2000, label="充放電の電力 W", show_value=True, full_width=True)
    ch_h = mo.ui.slider(1, 10, step=1, value=3, label="充電の時間 h", show_value=True, full_width=True)
    dis_h = mo.ui.slider(0, 12, step=1, value=5, label="放電の時間 h", show_value=True, full_width=True)
    e_max = mo.ui.slider(0, 20, step=1, value=5, label="1 日の収支の電池の容量 kWh（0 は電池なし）", show_value=True, full_width=True)
    tilt_day = mo.ui.slider(0, 90, step=15, value=30, label="1 日の収支の PV の傾き °（南向き）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 5: 電池の SOC と 1 日の収支（L3-11）\n\n上 3 つは、モデルが SOC を打ち切らないことを見る（初めの SOC 0.1）。下 2 つは、冬至の 1 日の自家消費（SOC は制御側が 0〜1 に収める。電力の上限 3000 W）。"),
        p_bat,
        ch_h,
        dis_h,
        e_max,
        tilt_day,
    ])
    return ch_h, dis_h, e_max, p_bat, tilt_day


@app.cell(hide_code=True)
def _(ch_h, dd, dis_h, e_max, mo, p_bat, tilt_day):
    _b = dd.rn_bat_row(float(p_bat.value), float(ch_h.value))
    _run = dd.rn_soc_run(float(p_bat.value), float(ch_h.value), float(dis_h.value))
    _warn = "（SOC が 0〜1 の外に出た。モデルは打ち切らず、ライブラリは警告だけ出す）" if _run['out_of_range'] else "（0〜1 の内側）"
    _d = dd.rn_day(float(tilt_day.value), 0.0, max(float(e_max.value), 0.001), e_max.value > 0)
    _bal = _d['bal']
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 入れた・出せる電力量 | {_b['e_in_kwh']:.2f} kWh・{_b['e_out_kwh']:.2f} kWh（比 {_b['ratio']:.2f}） |",
            f"| 充電後の SOC（折り返し） | {_b['soc_turn']:.3f} |",
            f"| 選んだ時間の SOC の最大・最小・最後 | {_run['max']:.3f}・{_run['min']:.3f}・{_run['end']:.3f} {_warn} |",
            f"| 1 日: PV・負荷 | {_bal['pv']:.2f} kWh・{_bal['load']:.2f} kWh |",
            f"| 1 日: 買電・売電 | {_bal['import']:.2f} kWh・{_bal['export']:.2f} kWh |",
            f"| 1 日: 自家消費の割合・自給率 | {100.0 * _bal['self_use_share']:.1f} %・{100.0 * _bal['self_sufficiency']:.1f} % |",
            f"| 1 日: 電池の SOC の範囲 | {min(_d['soc']):.3f}〜{max(_d['soc']):.3f}（制御は 0〜1 に収める。丸めの誤差で負の 0 と出ることがある） |",
        ])),
        mo.Html(dd.rn_soc_chart(_run)),
        mo.Html(dd.rn_day_chart(_d)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの条件で計算し直し、CSV の全部の値を比べる
    _checks = {
        "ground_vs_ils.csv（L3-10。10 点の時間・omc・無限線熱源・差）": dd.compare_rn_ground(),
        "collector_check.csv・iam_compare.csv（L3-10。集熱器 6 条件と入射角の補正）": dd.compare_rn_collector(),
        "radiator_check.csv（L3-11。放熱器の条件）": dd.compare_rn_radiator(),
        "pv_tilt.csv（L3-11。7 つの面の冬至と夏至）": dd.compare_rn_pv(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。omc の列は記録を読んだ値で、式を写した実装どうしの一致は独立の検証ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python で、このノートから omc は動かさない。ページの地中・集熱器・放熱器の実験は、手元の omc の記録で、ここには置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 気象と空調機: [L3-6](../../book/deep-dive/hvac/l3-6-weather-reader.md)（ノート `dd_hvac_tmyvav.py`）
    - 確かめる問い: [exercises/renewables.md](../../book/deep-dive/hvac/exercises/renewables.md)
    """)
    return


if __name__ == "__main__":
    app.run()
