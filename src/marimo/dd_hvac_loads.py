import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/loads.py）で、ページに omc の実行は無い。室・外気・内部発熱・熱容量はページの仮定か合成の値で、実在の建物・規格の値ではない。ノートが動かすモデルは無い


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 熱負荷: 熱取得と冷房負荷、設計負荷、同時使用、予熱

    ページ: [L1-9 熱負荷計算の入口](../../book/deep-dive/hvac/l1-9-heat-load.md)、[L2-17 最大負荷と容量](../../book/deep-dive/hvac/l2-17-peak-load-sizing.md)。

    - 動かすもの: 窓の方位、外気の最高温度、人数、照明と機器、換気回数、室の熱容量と熱コンダクタンス、日射のうち放射の割合、暖房の設計外気温、予熱の時間、2 室の組み合わせ。
    - 見るもの: 時刻ごとの熱取得と冷房負荷（顕熱・全負荷）、最大とその時刻、暖房の設計負荷、使用率（合計の最大 ÷ 各室の最大の合計）、予熱の出力、間欠運転の熱量の節約。
    - 確かめること: 窓だけの熱取得の最大は、熱容量を通した冷房負荷の最大より大きく、その時刻は同じか遅れる（熱容量 0 では一致する）。外気の最高温度・人数・照明と機器を増やすと夏の最大負荷は増え、設定温度を上げると減る。換気回数を増やすと全負荷の最大は増えるが、顕熱の最大は、最大の時刻の外気が設定温度より低いと、換気を増やすと減る。曇らせると、東・西・南向きの窓の最大負荷は減り、北向きの窓では減らない。暖房の設計負荷は設計外気温が低いほど大きく、その日の最低外気温で置くと、時刻ごとに計算した暖房の最大より大きい。2 室の使用率は、最大の時刻がずれていれば 1 より小さく、同じ向きなら 1。予熱の出力は、予熱の時間が短いほど、熱容量が大きいほど大きく、間欠運転は連続運転より熱量が少ない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.room_day(dd.LD_AZ["西"])
    mo.md(f"""
    ## スライド 1: 問い

    床 {dd.ld.FLOOR:g} m² の室（合成の外気と内部発熱、ページの仮定）の夏の設計日。**冷房負荷の最大はいつ、どれだけか。**

    | 量 | 値 |
    | --- | --- |
    | 日射による窓の熱取得の最大 | {_r['peak_solar'][0]:.0f} W（{_r['peak_solar'][1]} 時台） |
    | 顕熱の熱取得の最大 | {_r['peak_gain'][0]:.0f} W（{_r['peak_gain'][1]} 時台） |
    | 顕熱の冷房負荷の最大 | {_r['peak_s'][0]:.0f} W（{_r['peak_s'][1]} 時台） |
    | 全負荷（潜熱込み）の最大 | {_r['peak'][0]:.0f} W（{_r['peak'][1]} 時台）、床 1 m² あたり {_r['peak'][0] / dd.ld.FLOOR:.0f} W |

    窓は西向き。熱取得が最大でも、負荷はそのとき最大とは限らない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {a} | {w['peak_gain'][0]:.0f}（{w['peak_gain'][1]} 時） | {w['peak_load'][0]:.0f}（{w['peak_load'][1]} 時） | {w['ratio']:.2f} |"
        for a in dd.LD_AZ_ORDER for w in [dd.window_pair(a, dd.ld.C_MASS, dd.ld.UA_MASS)])
    mo.md(f"""
    ## スライド 2: 熱取得と冷房負荷

    窓だけの熱取得と、放射を熱容量で受けたあとの冷房負荷（W と、最大の時刻）。

    | 方位 | 熱取得の最大 | 冷房負荷の最大 | 負荷 ÷ 熱取得 |
    | --- | --- | --- | --- |
    {_rows}

    放射の成分は壁や床に吸われて遅れ、最大が下がって遅れる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _w = dd.winter_day()
    _d = dd.heating_row(_w["t_min"])
    mo.md(f"""
    ## スライド 3: 暖房の設計負荷

    日射と内部発熱を入れない定常の設計負荷と、冬の日を時刻ごとに計算した暖房負荷の最大。

    | 量 | 値 |
    | --- | --- |
    | その日の最低外気温 | {_w['t_min']:.1f} ℃ |
    | 定常の設計負荷（その外気温で） | {_d['load']:.0f} W（外皮 {_d['g_env']:.0f} W/K と換気 {_d['g_vent']:.0f} W/K） |
    | 時刻ごとに計算した暖房の最大 | {_w['peak_w']:.0f} W（{_w['peak_hour']} 時台） |

    最大は夜明け前に出て、その時刻の日射と内部発熱は 0。設計負荷が時刻ごとの最大より大きいのは、差の大半が換気の置き方による（夜は隙間風だけ、設計は在室時の換気回数で置く）ため。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {k} | {dd.sim_row(*v)['sum_of_peaks']:.0f} | {dd.sim_row(*v)['peak_of_sum']:.0f} | {dd.sim_row(*v)['ratio']:.3f} |"
        for k, v in dd.LD_SIM.items())
    _rows2 = "\n".join(
        f"| {h} | {dd.warm_row(h)['q']:.0f} | {dd.warm_row(h)['ratio']:.2f} | {dd.warm_row(h)['saving'] * 100:.1f} ％ |"
        for h in (1, 2, 4, 8))
    mo.md(f"""
    ## スライド 4: 同時使用と予熱

    2 室の全負荷（W）。使用率 = 合計の最大 ÷ 各室の最大の合計。

    | 組み合わせ | 各室の最大の合計 | 合計の最大 | 使用率 |
    | --- | --- | --- | --- |
    {_rows}

    夜に暖房を止めた建物を、予熱の時間で室温に戻す一定の出力（外気は 0 ℃、熱容量はページの値）。

    | 予熱の時間 h | 出力 W | 定常の出力に対する倍率 | 連続運転に対する熱量の節約 |
    | --- | --- | --- | --- |
    {_rows2}

    ピークの時刻がずれる 2 室は、使用率が 1 より小さい。予熱は短いほど出力が大きく、節約も増える（長いほど減る）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L1-9](../../book/deep-dive/hvac/l1-9-heat-load.md)、[L2-17](../../book/deep-dive/hvac/l2-17-peak-load-sizing.md)
    - 計算: `src/Python/hvac/loads.py`（`room_day`・`window_lag`・`heating_design`・`warmup_power`・`intermittent_energy`・`simultaneity`）
    - 数値の元: `data/hvac-loads/l19_summer.csv`、`l19_winter.csv`、`l19_lag.csv`、`l19_orient.csv`、`l217_simultaneity.csv`、`l217_warmup.csv`

    室・外気・内部発熱・熱容量はページの仮定か合成の値で、実在の建物や規格の値ではない。窓の面積は動かさない（貫流が連動しないため）。合成の 1 年や 1 暖房期を回す CSV（設計外気温の超過、短時間の不足、余裕、過大な容量）は、時間がかかるので比べていない。手を動かす所は「対話」の 3 つ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    az = mo.ui.dropdown(options=list(dd.LD_AZ_ORDER), value="西", label="窓の方位")
    tmax = mo.ui.slider(28, 37, step=1, value=33, label="外気の最高温度 ℃（平均はそれより 4 K 低い）", show_value=True, full_width=True)
    people = mo.ui.slider(0, 8, step=1, value=4, label="人数", show_value=True, full_width=True)
    equip = mo.ui.dropdown(options={"0.5 倍": 0.5, "1 倍（ページ）": 1.0, "2 倍": 2.0, "3 倍": 3.0}, value="1 倍（ページ）", label="照明と機器")
    vent = mo.ui.dropdown(options={"0.5": 0.5, "1（ページ）": 1.0, "2": 2.0, "3": 3.0}, value="1（ページ）", label="在室中の換気回数 回/h")
    cloud = mo.ui.dropdown(options={"0.2": 0.2, "0.6": 0.6, "1（快晴）": 1.0}, value="1（快晴）", label="天気（1 は快晴、小さいほど曇り）")
    set_c = mo.ui.dropdown(options={"24 ℃": 24.0, "26 ℃（ページ）": 26.0, "28 ℃": 28.0}, value="26 ℃（ページ）", label="室の設定温度")
    mo.vstack([
        mo.md("## 対話 1: 夏の設計日の負荷（L1-9）\n\n熱容量と熱コンダクタンスはページの値。在室時間は日中、不在の換気は少ない。"),
        az,
        tmax,
        people,
        equip,
        vent,
        cloud,
        set_c,
    ])
    return az, cloud, equip, people, set_c, tmax, vent


@app.cell(hide_code=True)
def _(az, cloud, dd, equip, mo, people, set_c, tmax, vent):
    _r = dd.room_day(dd.LD_AZ[az.value], tmax=float(tmax.value), people=people.value, light_equip=equip.value, cloud=cloud.value, set_c=set_c.value, vent_n=vent.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 窓の日射の熱取得の最大 | {_r['peak_solar'][0]:.0f} W（{_r['peak_solar'][1]} 時台） |",
            f"| 顕熱の熱取得の最大 | {_r['peak_gain'][0]:.0f} W（{_r['peak_gain'][1]} 時台） |",
            f"| 顕熱の冷房負荷の最大 | {_r['peak_s'][0]:.0f} W（{_r['peak_s'][1]} 時台） |",
            f"| 全負荷の最大 | {_r['peak'][0]:.0f} W（{_r['peak'][1]} 時台）、床 1 m² あたり {_r['peak'][0] / dd.ld.FLOOR:.0f} W |",
        ])),
        mo.Html(dd.room_chart(_r)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    az_w = mo.ui.dropdown(options=list(dd.LD_AZ_ORDER), value="西", label="窓の方位")
    c_mass = mo.ui.dropdown(options={"0（熱容量なし）": 0.0, "3 MJ/K": 3.0e6, "6 MJ/K（ページ）": 6.0e6, "12 MJ/K": 12.0e6, "24 MJ/K": 24.0e6}, value="6 MJ/K（ページ）", label="室の熱容量")
    ua_mass = mo.ui.dropdown(options={"240 W/K": 240.0, "480 W/K（ページ）": 480.0, "960 W/K": 960.0}, value="480 W/K（ページ）", label="熱容量の節点の熱コンダクタンス")
    f_sol = mo.ui.dropdown(options={"0.3": 0.3, "0.7（ページ）": 0.7, "1": 1.0}, value="0.7（ページ）", label="日射のうち放射の割合")
    mo.vstack([
        mo.md("## 対話 2: 窓の熱取得と冷房負荷（L1-9）\n\n窓だけを取り出す。放射の割合が熱容量の節点を通って遅れ、残りは対流で室に入る。"),
        az_w,
        c_mass,
        ua_mass,
        f_sol,
    ])
    return az_w, c_mass, f_sol, ua_mass


@app.cell(hide_code=True)
def _(az_w, c_mass, dd, f_sol, mo, ua_mass):
    _w = dd.window_pair(az_w.value, c_mass.value, ua_mass.value, f_sol.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 熱取得の最大 | {_w['peak_gain'][0]:.0f} W（{_w['peak_gain'][1]} 時台） |",
            f"| 冷房負荷の最大 | {_w['peak_load'][0]:.0f} W（{_w['peak_load'][1]} 時台） |",
            f"| 負荷 ÷ 熱取得 | {_w['ratio']:.3f} |",
            f"| 熱容量の時定数 | {(c_mass.value / ua_mass.value / 3600.0):.2f} 時間 |",
        ])),
        mo.Html(dd.window_chart(_w)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    t_design = mo.ui.slider(-10, 5, step=1, value=-3, label="暖房の設計外気温 ℃", show_value=True, full_width=True)
    hours = mo.ui.dropdown(options={"1 時間": 1, "2 時間": 2, "4 時間": 4, "8 時間": 8}, value="2 時間", label="予熱の時間")
    c_warm = mo.ui.dropdown(options={"6 MJ/K": 6.0e6, "12 MJ/K（ページ）": 12.0e6, "24 MJ/K": 24.0e6}, value="12 MJ/K（ページ）", label="建物の熱容量（予熱）")
    t_out = mo.ui.dropdown(options={"-5 ℃": -5.0, "0 ℃（ページ）": 0.0, "5 ℃": 5.0}, value="0 ℃（ページ）", label="予熱のときの外気温")
    pair = mo.ui.dropdown(options=list(dd.LD_SIM), value="東と西（熱容量あり）", label="2 室の組み合わせ")
    mo.vstack([
        mo.md("## 対話 3: 設計負荷・予熱・同時使用（L2-17）\n\n暖房の設計負荷は日射と内部発熱を入れない定常の値。予熱は夜に止めた建物を一定の出力で戻す。"),
        t_design,
        hours,
        c_warm,
        t_out,
        pair,
    ])
    return c_warm, hours, pair, t_design, t_out


@app.cell(hide_code=True)
def _(c_warm, dd, hours, mo, pair, t_design, t_out):
    _h = dd.heating_row(float(t_design.value))
    _w = dd.winter_day()
    _p = dd.warm_row(hours.value, c_warm.value, t_out.value)
    _s = dd.sim_row(*dd.LD_SIM[pair.value])
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 暖房の設計負荷（外気 {t_design.value} ℃） | {_h['load']:.0f} W（外皮 {_h['g_env']:.0f} W/K、換気 {_h['g_vent']:.0f} W/K） |",
        f"| 時刻ごとに計算した暖房の最大（その日の最低外気温 {_w['t_min']:.1f} ℃） | {_w['peak_w']:.0f} W（{_w['peak_hour']} 時台） |",
        f"| 設計負荷 ÷ 時刻ごとの最大 | {_h['load'] / _w['peak_w']:.2f} |",
        f"| 予熱の出力 | {_p['q']:.0f} W（定常の出力 {_p['steady']:.0f} W の {_p['ratio']:.2f} 倍、{_p['t_start']:.1f} 時から） |",
        f"| 間欠運転の熱量の節約（連続に対して） | {_p['saving'] * 100:.1f} ％ |",
        f"| 2 室の各室の最大の合計・合計の最大 | {_s['sum_of_peaks']:.0f} W・{_s['peak_of_sum']:.0f} W |",
        f"| 使用率 | {_s['ratio']:.3f} |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を比べる（生の浮動小数は相対 1e-9）
    _checks = {
        "l19_summer.csv・l19_winter.csv・l19_lag.csv・l19_orient.csv（L1-9。1 日の負荷）": dd.compare_ld_day(),
        "l217_simultaneity.csv・l217_warmup.csv（L2-17。同時使用と予熱）": dd.compare_ld_sizing(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。`l217_temps.csv`・`l217_short.csv`・`l217_margin.csv`・`l217_oversize.csv`（合成の 1 年・暖房期を回すもの）は比べていない。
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

    - 温熱快適: [L2-18](../../book/deep-dive/hvac/l2-18-thermal-comfort.md)（ノート `dd_hvac_comfort.py`）
    - 確かめる問い: [exercises/loads.md](../../book/deep-dive/hvac/exercises/loads.md)
    """)
    return


if __name__ == "__main__":
    app.run()
