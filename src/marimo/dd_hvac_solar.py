import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/solar.py）で、ページに omc の実行は無く、ノートが動かすモデルは無い。OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 日射: 太陽の位置・面の日射・窓ガラスと庇

    ページ: [L1-7 太陽の位置と面の日射](../../book/deep-dive/hvac/l1-7-solar-position.md)、[L1-8 気象データ](../../book/deep-dive/hvac/l1-8-weather-data.md)、[L2-14 窓の日射取得](../../book/deep-dive/hvac/l2-14-window-solar-gain.md)。

    - 動かすもの: 緯度、日付（春分・夏至・秋分・冬至）、面の傾きと方位、ガラスへの入射角、庇の出と窓の高さ、時刻。
    - 見るもの: 赤緯・均時差・日長・南中高度、面に日が当たる時間と 1 日の直達、鉛直の南壁の夏至と冬至の日射、ガラスの透過率・反射率・日射熱取得率、庇が窓に日を当てる割合。
    - 確かめること: 東京の緯度では、夏至の南壁の日射は冬至より小さい（選べる緯度のうち 65 度では逆になる）。緯度が低いほど、夏至の南壁は日が当たらない。入射角が 60 度を超えると、ガラスの透過率は急に下がる。既定の庇（出 0.5 m）は、夏至の昼の高い太陽をさえぎり（割合 0）、冬至の昼の低い太陽の大半を通す（割合 0.94）。出を 1.5 m にすると、冬至の昼もほぼ半分をさえぎる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {n} | {r['dec']:.2f} | {r['eot']:.2f} | {r['length']:.2f} | {r['alt_noon']:.2f} |" for n, m, d in dd.DATES for r in [dd.sun_day(dd.LAT, dd.LON, m, d)])
    mo.md(f"""
    ## スライド 1: 問い

    緯度 {dd.LAT:g} 度・経度 {dd.LON:g} 度（東京の座標）で、太陽はどの高さを通るか。

    | 日 | 赤緯 度 | 均時差 分 | 日長 h | 南中高度 度 |
    | --- | --- | --- | --- | --- |
    {_rows}

    赤緯は夏至で最大、冬至で最小。南中高度は 90 度から緯度を引き、赤緯を足したもの。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _dates = {n: (m, d) for n, m, d in dd.DATES}
    _rows = "\n".join(
        f"| {s} | " + " | ".join(f"{r['hours']:.2f} h・{r['wh']:.0f}" for n in ('summer', 'winter') for r in [dd.surface_day(dd.LAT, dd.LON, *_dates[n], t, a)]) + " |" for s, t, a in dd.SURFACES)
    mo.md(f"""
    ## スライド 2: 面ごとの日の当たり方

    日の当たる時間と、1 日の直達（法線面の日射 1000 W/m² 一定とした幾何だけの値、Wh/m²）。

    | 面 | 夏至 | 冬至 |
    | --- | --- | --- |
    {_rows}

    鉛直の南壁は夏至より冬至に多く受ける。水平面は逆。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {lat:g} | {s:.0f} | {w:.0f} |" for lat in (0.0, 20.0, 36.0, 50.0, 60.0) for s, w in [dd.wall_by_latitude(lat)])
    mo.md(f"""
    ## スライド 3: 緯度で変わる南壁

    鉛直の南壁の 1 日の直達（幾何だけ、Wh/m²）。

    | 緯度 度 | 夏至 | 冬至 |
    | --- | --- | --- |
    {_rows}

    赤道や低緯度の夏至は、太陽が壁の裏側（北寄りの空）を通るので 0（夏至の赤緯 23.4 度より低い緯度）。夏至の値は、0 でなくなってから緯度が高いほど大きくなる。冬至との差は 25 度付近で最大（約 6600 Wh/m²）になり、そこから高緯度ほど縮んで、62.7 度で夏至が冬至を上回る。ページには、晴天の減衰をつけた合成の値もある。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {t:g} | {r['tau']:.4f} | {r['rho']:.4f} | {r['alpha']:.4f} | {r['shgc']:.4f} |" for t in (0, 30, 60, 75, 85) for r in [dd.pane_row(t)])
    mo.md(f"""
    ## スライド 4: ガラスは斜めだと通さない

    6 mm の単板ガラスの、入射角ごとの透過率・反射率・吸収率と日射熱取得率（SHGC）。

    | 入射角 度 | 透過 | 反射 | 吸収 | SHGC |
    | --- | --- | --- | --- | --- |
    {_rows}

    入射角が 60 度を超えると、反射が急に増え、透過が落ちる。吸収は 68 度付近で最大になり、それより斜めでは減る。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L1-7](../../book/deep-dive/hvac/l1-7-solar-position.md)、[L1-8](../../book/deep-dive/hvac/l1-8-weather-data.md)、[L2-14](../../book/deep-dive/hvac/l2-14-window-solar-gain.md)
    - 計算: `src/Python/hvac/solar.py`（`day_dec_eot`・`sun_vector`・`cos_incidence`・`sunlit_hours`・`daily_integral`・`pane`・`shgc_angle`・`profile_angle`・`sunlit_fraction`）
    - 数値の元: `data/hvac-solar/l17_surfaces.csv`、`l17_latitude.csv`、`l214_pane.csv`

    方位は南が 0 度、西が +90 度、東が -90 度、北が 180 度。気象データの節（L1-8）の合成の年は、このノートでは動かさない。`l17_usno_check.csv`・`l214_winter.csv` は、このノートの照合の対象にしていない。手を動かす所は「対話」の 3 つ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    lat = mo.ui.dropdown(options={"東京の緯度": dd.LAT, "0 度": 0.0, "20 度": 20.0, "50 度": 50.0, "65 度": 65.0, "-35 度（南半球）": -35.0}, value="東京の緯度", label="緯度")
    date = mo.ui.dropdown(options={n: (m, d) for n, m, d in dd.DATES}, value="summer", label="日（春分・夏至・秋分・冬至）")
    tilt = mo.ui.slider(0, 90, step=5, value=90, label="面の傾き 度（0 水平・90 鉛直）", show_value=True, full_width=True)
    az = mo.ui.slider(-180, 180, step=15, value=0, label="面の方位 度（南 0・西 +90・東 -90・北 180）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 太陽と面（L1-7）\n\n図は、標準時 5 時から 19 時までの太陽高度。極夜などで日が昇らない日は、線が出ない。"),
        lat,
        date,
        tilt,
        az,
    ])
    return az, date, lat, tilt


@app.cell(hide_code=True)
def _(az, date, dd, lat, mo, tilt):
    _m, _d = date.value
    _s = dd.sun_day(lat.value, dd.LON, _m, _d)
    _f = dd.surface_day(lat.value, dd.LON, _m, _d, float(tilt.value), float(az.value))
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 赤緯・均時差 | {_s['dec']:.2f} 度・{_s['eot']:.2f} 分 |",
            f"| 日長・南中高度 | {_s['length']:.2f} h・{_s['alt_noon']:.2f} 度 |",
            f"| 南中の入射角の余弦 | {_f['cos_noon']:.4f} |",
            f"| 面に日が当たる時間 | {_f['hours']:.2f} h |",
            f"| 1 日の直達（幾何だけ） | {_f['wh']:.0f} Wh/m² |",
        ])),
        mo.Html(dd.sun_chart(lat.value, dd.LON, _m, _d)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    theta = mo.ui.slider(0, 88, step=2, value=60, label="入射角 度", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: ガラスと入射角（L2-14）\n\n図の黒い点が、選んだ角度の日射熱取得率。ASHRAE の 1 パラメータの式（b = 0.05）も並べる。"),
        theta,
    ])
    return (theta,)


@app.cell(hide_code=True)
def _(dd, mo, theta):
    _r = dd.pane_row(theta.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 透過率・反射率・吸収率 | {_r['tau']:.4f}・{_r['rho']:.4f}・{_r['alpha']:.4f} |",
            f"| 日射熱取得率 SHGC | {_r['shgc']:.4f} |",
            f"| 垂直入射に対する透過の比 | {_r['iam']:.4f}（ASHRAE の式 {_r['ashrae']:.4f}） |",
        ])),
        mo.Html(dd.pane_chart(theta.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    month = mo.ui.dropdown(options={"春分": (3, 20), "夏至": (6, 21), "冬至": (12, 21)}, value="春分", label="日")
    hour = mo.ui.slider(7, 17, step=1, value=12, label="標準時 時", show_value=True, full_width=True)
    depth = mo.ui.slider(0.0, 1.5, step=0.25, value=0.5, label="庇の出 m", show_value=True, full_width=True)
    gap = mo.ui.slider(0.0, 0.5, step=0.1, value=0.2, label="窓の上端から庇までの高さ m", show_value=True, full_width=True)
    height = mo.ui.slider(0.5, 2.0, step=0.25, value=1.5, label="窓の高さ m", show_value=True, full_width=True)
    mo.vstack([
        mo.md(f"## 対話 3: 庇（L2-14）\n\n緯度 {dd.LAT:g} 度、南向きの鉛直の窓。庇は窓と同じ幅で、壁から水平に出る。窓に日が当たる割合は、プロファイル角（太陽の高さを壁に垂直な面に映した角）から決まる。既定の出（0.5 m）では、庇までの高さが 0.3 m 以下なら、窓の高さを動かしても夏至の昼は庇が窓全体に影を落とす（割合 0）。既定の庇の高さ・窓の高さで出を 0.25 m 以下にすると、日が当たる。既定は春分。"),
        month,
        hour,
        depth,
        gap,
        height,
    ])
    return depth, gap, height, hour, month


@app.cell(hide_code=True)
def _(dd, depth, gap, height, hour, mo, month):
    _m, _d = month.value
    _r = dd.overhang_row(dd.LAT, dd.LON, _m, _d, float(hour.value), 0.0, depth.value, gap.value, height.value)
    mo.md("日の出前か日没後で、太陽が地平線の下にある。" if _r is None else "\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 太陽の高度・方位 | {_r['alt']:.2f} 度・{_r['az']:.2f} 度 |",
        f"| プロファイル角 | {_r['profile']:.2f} 度 |",
        f"| 窓に日が当たる割合 | {_r['sunlit']:.3f} |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を相対 1e-9 で比べる
    _checks = {
        "l17_surfaces.csv（L1-7。面と日）": dd.compare_surfaces(),
        "l17_latitude.csv（L1-7。緯度ごとの南壁、合成と幾何）": dd.compare_latitude(),
        "l214_pane.csv（L2-14。入射角ごとのガラス）": dd.compare_pane(),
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

    - 入口: [空調・熱の掘り下げ資料の目次](../../book/deep-dive/hvac/index.md)
    - 確かめる問い: [exercises/solar.md](../../book/deep-dive/hvac/exercises/solar.md)
    """)
    return


if __name__ == "__main__":
    app.run()
