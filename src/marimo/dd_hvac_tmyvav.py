import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python（src/Python/hvac/tmyvav.py）で、Buildings の式の写しと合成の 1 年。ページの omc の記録（data/hvac-tmyvav-omc/）は、掃引の照合と Denver の空の温度の表で読むだけで、再計算もしない。ノートが動かすモデルは無く、OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 気象ファイルの読み込みと空調機・VAV: 太陽時、30 分のずらし、空の温度、ファンとダンパー

    ページ: [L3-6 気象ファイルの読み込み](../../book/deep-dive/hvac/l3-6-weather-reader.md)、[L3-7 空調機と VAV の組立](../../book/deep-dive/hvac/l3-7-ahu-vav-assembly.md)。

    - 動かすもの: 日・緯度・経度、日射を読む時刻のずらし、乾球温度・露点・雲量、ファンの回転数、ダンパーの開度と差圧、枝 2 のダンパーの開度、圧力を保つ制御の目標。
    - 見るもの: 均時差と太陽時、Buildings の式と L1-7 の基準の高度の差、読んだ日射と元の式の差、空の温度、ファンの曲線、枝ごとの流量と節点の圧力、水力の動力の比。
    - 確かめること: 経度が 1° 東へ進むと太陽時は 4 分進み、標準時の子午線（東経 135°）では標準時に均時差を足した値になる。Buildings の式の高度は L1-7 の基準の位置と 1° 以内で合う。選べる緯度と経度のどれでも、年間の最大の差は約 0.93° で、日ごとの最大の差は緯度・経度で 0.06° 以内しか変わらない。合成の 1 年の日射を線形補間で読むと、読む時刻を 30 分先へずらしたときが 1 日の誤差（二乗平均平方根）の最小で、ずらさない読みの 1 日の誤差は、どの日もずらした読みの数倍で、そのピークは元の式より早くならない（遅れるか同じ）。空の温度は雲量が増えるほど、露点が高いほど上がり、雲量 0 では乾球温度より 8 K 以上低い。雲量 0.5 以下では乾球温度を超えないが、乾球 35 ℃ 以上で露点が乾球に近い空気の雲量 1 では超える。ファンの曲線は公称点で `dp_nominal` を通り、回転数 r の公称点は `dp_nominal` の r² 倍になる。ダンパーの流量は開度が大きいほど増える。ファンの速度を一定にして枝 2 のダンパーを閉じると、枝 1 の流量は約 37 % 増え、節点の圧力は上がる。節点の圧力を 100 Pa に保つと枝 1 は 0.30 kg/s のまま（保つ圧力を変えれば、その圧力で決まる別の一定の流量）で、保てた範囲では水力の動力の比が速度の 3 乗に 2 % 以内で等しい。保つ圧力が高いと速度が探索の上限（1.5）に張り付き、そのときは圧力を保てていない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {lab} | {s['eot_min']:.1f} | {s['dec']:.1f} | {s['solar_noon_clock_h']:.3f} | {s['peak']:.1f} | {s['min_diff']:.2f}〜{s['max_diff']:.2f} |"
        for lab, d in dd.TV_DAYS.items() for s in [dd.tv_sun_day(d)])
    mo.md(f"""
    ## スライド 1: 太陽の位置は時刻の約束から決まる

    東京（北緯 35.68°、東経 139.77°、標準時 +9 時間）の 3 日。Buildings の式は赤緯と均時差を近似式で出し、太陽時は標準時に経度の補正と均時差を足して決める。

    | 日 | 均時差 分 | 赤緯 ° | 太陽が南中する時計の時刻 h | 高度の最大 ° | L1-7 の基準との高度の差 °（最小〜最大、10 分刻み） |
    | --- | --- | --- | --- | --- | --- |
    {_rows}

    東京は標準時の子午線（東経 135°）より東にあるので、太陽は時計の 12 時より前に南中する。基準との差は日によって違い、表の 1 行目は負だけ、2 行目と 3 行目は負と正の両方になる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(f"| {r['reading']} | {r['rms_W_m2']} | {r['max_W_m2']} |" for r in dd.csv_rows('hvac-tmyvav/reader_errors.csv'))
    _a, _b = dd.tv_read_day(171, 0.0), dd.tv_read_day(171, 1800.0)
    mo.md(f"""
    ## スライド 2: 日射は 30 分先を読む

    表の日射は刻印の時刻で終わる 1 時間の平均。時計の時刻でそのまま読むと平均の中心（30 分前）の値が出るので、`ReaderTMY3` は日射だけ 1800 秒先を読む。ページの合成の 1 年（52,555 点）で、元の式の瞬間値との差:

    | 読み方 | 二乗平均平方根 W/m² | 最大誤差 W/m² |
    | --- | --- | --- |
    {_rows}

    このノートが動かすのは線形補間（下の 2 行）。6 月 21 日（雲の係数 {_a['cloud']:.2f}）の 1 日では、元の式のピークが {_a['peak_truth']:.2f} 時、30 分ずらした読みが {_b['peak_read']:.2f} 時、ずらさない読みが {_a['peak_read']:.2f} 時。1 日の二乗平均平方根は、ずらさない読みが {_a['rms']:.1f} W/m²、ずらした読みが {_b['rms']:.1f} W/m²。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _sky = {r['option']: r for r in dd.ftv.read_csv('den_sky.csv')}
    _rows = "\n".join(
        f"| {dry:g} | {dew:g} | " + " | ".join(f"{dd.tv_sky_row(dry, dew, c)['delta']:.1f}" for c in (0.0, 0.5, 1.0)) + " |"
        for dry, dew in ((30.0, 25.0), (30.0, 15.0), (5.0, 0.0), (40.0, 30.0)))
    _a, _b = _sky['TemperaturesAndSkyCover'], _sky['HorizontalRadiation']
    mo.md(f"""
    ## スライド 3: 空の温度は雲量と露点から決まる

    放射の計算に使う見かけの温度。既定の選び方は乾球温度・露点・雲量から出す黒体の式。空の温度から乾球温度を引いた値 K:

    | 乾球 ℃ | 露点 ℃ | 雲量 0 | 雲量 0.5 | 雲量 1 |
    | --- | --- | --- | --- | --- |
    {_rows}

    もう 1 つの選び方は、地平面の赤外放射 `HHorIR` から `(H/σ)^¼` で出す。ページが手元の omc で Denver の 1 年を走らせた記録（`den_sky.csv`）では、年平均は前者が {float(_a['mean_degC']):.2f} ℃、後者が {float(_b['mean_degC']):.2f} ℃。赤外放射を日射と同じ 30 分のずらしで読む Python と比べると、最大 {float(_b['python_ir_shift_1800_max_diff_K']):.1f} K ずれる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = []
    for _y in (1.0, 0.5, 0.1):
        _r = dd.tv_vav_row(_y)
        _rows.append(f"| {_y:g} | {_r['fixed']['m1']:.4f} | {_r['fixed']['m2']:.4f} | {_r['fixed']['p_node']:.1f} | {_r['held']['m1']:.4f} | {_r['held']['speed']:.4f} | {_r['power_ratio']:.4f} | {_r['speed_cubed']:.4f} |")
    _table = "\n".join(_rows)
    mo.md(f"""
    ## スライド 4: ダンパーを絞ると、もう片方の枝が増える

    ファン → コイル → 主ダクト → 節点 → 2 つの枝（ダンパーとダクト）。枝 1 は全開、枝 2 のダンパーの開度 y を変える（公称は枝 1 本 0.3 kg/s）。ファンの速度を一定にした場合と、節点の圧力を 100 Pa に保つ理想の制御の場合。

    | 枝 2 の開度 | 速度一定: 枝 1 kg/s | 枝 2 kg/s | 節点 Pa | 圧力を保つ: 枝 1 kg/s | ファンの速度 | 水力の動力の比（保つ / 一定） | 速度の 3 乗 |
    | --- | --- | --- | --- | --- | --- | --- | --- |
    {_table}

    速度一定では閉じるほど主ダクトの損失が減って節点の圧力が上がり、枝 1 が増える。圧力を保てば枝 1 は変わらず、ファンの速度が下がる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L3-6](../../book/deep-dive/hvac/l3-6-weather-reader.md)、[L3-7](../../book/deep-dive/hvac/l3-7-ahu-vav-assembly.md)
    - 計算: `src/Python/hvac/tmyvav.py`（`bld_solar_time`・`bld_altitude`・`ref_altitude`・`bld_sky_temperature`・`sky_from_ir`・`read_at`・`interp_linear`・`fan_dp`・`damper_ksqrt`・`Vav`）
    - 数値の元: `data/hvac-tmyvav/altitude_diff.csv`、`reader_errors.csv`、`sweep_check.csv`。omc の記録は `data/hvac-tmyvav-omc/`（読むだけ）

    ここの年は合成で、日ごとの雲の係数をかけた晴天の式から作った（第三者の気象ファイルは使わない）。読み方は線形補間だけで、`ReaderTMY3` が使う `ContinuousDerivative`（Akima 補間）は動かさない。ファンの動力は水力（流量 × 圧力）で、電動機の効率の曲線は入れていない（ページの電力の値と違う）。ダンパーの流量は差圧から出す式で、開度の両端では損失係数の対数を 2 次式で延ばす部分を使う。ページが手元の omc で動かした結果は、「ページの数字との照合」の記録としてだけ読む。手を動かす所は「対話」の 5 つ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    day_sun = mo.ui.slider(1, 365, step=1, value=172, label="日（通算）", show_value=True, full_width=True)
    lat_sun = mo.ui.dropdown(options=dd.TV_LATS, value="35.68°N（ページ）", label="緯度")
    lon_sun = mo.ui.dropdown(options=dd.TV_LONS, value="139.77°E（ページ）", label="経度")
    mo.vstack([
        mo.md("## 対話 1: 経度と太陽時、高度の差（L3-6）\n\n時計の 10 分刻みの高度を、Buildings の式と L1-7 の基準の位置で比べる。標準時は +9 時間（東経 135°）。"),
        day_sun,
        lat_sun,
        lon_sun,
    ])
    return day_sun, lat_sun, lon_sun


@app.cell(hide_code=True)
def _(day_sun, dd, lat_sun, lon_sun, mo):
    _s = dd.tv_sun_day(day_sun.value - 1, lat_sun.value, lon_sun.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 均時差・赤緯（正午） | {_s['eot_min']:.2f} 分・{_s['dec']:.2f}° |",
            f"| 時計の正午の太陽時 | {_s['solar_h']:.3f} h |",
            f"| 太陽が南中する時計の時刻 | {_s['solar_noon_clock_h']:.3f} h |",
            f"| 高度の最大（Buildings の式） | {_s['peak']:.2f}°（{_s['peak_hour']:.2f} 時） |",
            f"| 基準の位置との高度の差（最小・最大） | {_s['min_diff']:.3f}°・{_s['max_diff']:.3f}° |",
        ])),
        mo.Html(dd.tv_sun_chart(_s)),
        mo.Html(dd.tv_sun_diff_chart(_s)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    day_read = mo.ui.slider(1, 365, step=1, value=172, label="日（通算。雲の係数は日ごとに違う）", show_value=True, full_width=True)
    shift = mo.ui.slider(0, 3600, step=600, value=1800, label="日射を読む時刻のずらし s", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 日射を何秒先で読むか（L3-6）\n\n合成の 1 年の表（1 時間の平均）を線形補間で読み、元の式の瞬間値と 10 分刻みで比べる。"),
        day_read,
        shift,
    ])
    return day_read, shift


@app.cell(hide_code=True)
def _(day_read, dd, mo, shift):
    _d = day_read.value - 1
    _r, _r0 = dd.tv_read_day(_d, float(shift.value)), dd.tv_read_day(_d, 0.0)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 雲の係数・元の式の最大 | {_r['cloud']:.2f}・{_r['peak_value']:.0f} W/m² |",
            f"| ピークの時刻: 元の式・選んだ読み・ずらさない読み | {_r['peak_truth']:.2f} 時・{_r['peak_read']:.2f} 時・{_r0['peak_read']:.2f} 時 |",
            f"| 二乗平均平方根: 選んだ読み・ずらさない読み | {_r['rms']:.2f} W/m²・{_r0['rms']:.2f} W/m² |",
            f"| 最大誤差: 選んだ読み・ずらさない読み | {_r['max']:.2f} W/m²・{_r0['max']:.2f} W/m² |",
        ])),
        mo.Html(dd.tv_read_chart(_d, float(shift.value))),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    t_dry = mo.ui.slider(-10, 40, step=5, value=25, label="乾球温度 ℃", show_value=True, full_width=True)
    gap = mo.ui.slider(0, 30, step=5, value=10, label="乾球 − 露点 K", show_value=True, full_width=True)
    cover = mo.ui.slider(0.0, 1.0, step=0.1, value=0.5, label="雲量（不透明な空の割合）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 空の温度（L3-6）\n\n`BlackBody` の既定の式（乾球温度・露点・雲量）。地平面の赤外放射は、その空の温度の黒体放射として戻す。"),
        t_dry,
        gap,
        cover,
    ])
    return cover, gap, t_dry


@app.cell(hide_code=True)
def _(cover, dd, gap, mo, t_dry):
    _dew = float(t_dry.value - gap.value)
    _r = dd.tv_sky_row(float(t_dry.value), _dew, float(cover.value))
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 露点 | {_dew:g} ℃ |",
            f"| 空の温度 | {_r['t_sky']:.2f} ℃（乾球との差 {_r['delta']:.2f} K） |",
            f"| 地平面の赤外放射（黒体の `σT⁴`） | {_r['h_ir']:.1f} W/m² |",
            f"| 赤外放射から `(H/σ)^¼` で戻した温度 | {_r['back']:.2f} ℃ |",
        ])),
        mo.Html(dd.tv_sky_chart(float(t_dry.value), _dew)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    speed = mo.ui.slider(0.4, 1.2, step=0.1, value=0.8, label="ファンの回転数比 r", show_value=True, full_width=True)
    opening = mo.ui.slider(0.0, 1.0, step=0.05, value=0.5, label="ダンパーの開度 y", show_value=True, full_width=True)
    dp_dam = mo.ui.slider(20, 200, step=20, value=100, label="ダンパーにかかる差圧 Pa", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 4: ファンの曲線とダンパーの特性（L3-7）\n\nファンは公称 0.6 kg/s・230 Pa の組から作る曲線（流量 0・公称・公称の 2 倍の 3 点を単調な 3 次補間）。ダンパーは公称 0.3 kg/s・40 Pa の指数形。"),
        speed,
        opening,
        dp_dam,
    ])
    return dp_dam, opening, speed


@app.cell(hide_code=True)
def _(dd, dp_dam, mo, opening, speed):
    _f = dd.tv_fan_row(speed.value)
    _d = dd.tv_damper_row(opening.value, float(dp_dam.value))
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| ファンの遮断圧（流量 0） | {_f['shutoff']:.1f} Pa |",
            f"| 公称点（体積流量 {_f['v_nom'] * speed.value:.3f} m³/s） | {_f['at_nom']:.1f} Pa |",
            f"| 公称の 2 倍の体積流量 | {_f['at_2nom']:.1f} Pa |",
            f"| ダンパーの `k = m/√Δp` | {_d['k']:.5f} kg/s/√Pa |",
            f"| 差圧 {dp_dam.value} Pa の質量流量 | {_d['m']:.4f} kg/s（全開の {_d['ratio']:.3f} 倍） |",
        ])),
        mo.Html(dd.tv_fan_chart(speed.value)),
        mo.Html(dd.tv_damper_chart(opening.value, float(dp_dam.value))),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    y2 = mo.ui.dropdown(options={f"{y:.3f}": y for y in dd.TV_Y2}, value="0.100", label="枝 2 のダンパーの開度（枝 1 は全開）")
    p_set = mo.ui.slider(60, 300, step=20, value=100, label="保つ節点の圧力 Pa", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 5: 枝 2 を閉じる（L3-7）\n\n速度一定（1 つの計算は短く、図の 21 点は初めだけ少し待つ）と、節点の圧力を保つ理想の制御。"),
        y2,
        p_set,
    ])
    return p_set, y2


@app.cell(hide_code=True)
def _(dd, mo, p_set, y2):
    _r = dd.tv_vav_row(y2.value, float(p_set.value))
    _f, _h = _r['fixed'], _r['held']
    _cap = "（探索の上限 1.5 に張り付いた。この組み合わせでは圧力を保てていない）" if _r['clipped'] else "（公称の回転数 1 を超える）" if _h['speed'] > 1.0 else ""
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 速度一定 | 圧力を保つ |",
            "| --- | --- | --- |",
            f"| 枝 1・枝 2 の流量 | {_f['m1']:.4f}・{_f['m2']:.4f} kg/s | {_h['m1']:.4f}・{_h['m2']:.4f} kg/s |",
            f"| ファンの全流量 | {_f['m_fan']:.4f} kg/s | {_h['m_fan']:.4f} kg/s |",
            f"| 節点の圧力 | {_f['p_node']:.1f} Pa | {_h['p_node']:.1f} Pa |",
            f"| ファンの圧力 | {_f['dp_fan']:.1f} Pa | {_h['dp_fan']:.1f} Pa |",
            f"| ファンの速度 | 1 | {_h['speed']:.4f}{_cap} |",
            f"| 水力の動力（流量 ÷ 密度 × 圧力） | {_r['hyd_fixed']:.1f} W | {_r['hyd_held']:.1f} W（比 {_r['power_ratio']:.4f}、速度の 3 乗 {_r['speed_cubed']:.4f}） |",
            f"| 枝 1 の流量の増え（公称 0.3 kg/s に対して、速度一定） | {_r['m1_rise_pct']:.1f} % | 0 |",
        ])),
        mo.Html(dd.tv_vav_chart(float(p_set.value))),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を比べる
    _checks = {
        "altitude_diff.csv（L3-6。3 日の高度の差の最大・最小）": dd.compare_tv_altitude(),
        "sweep_check.csv（L3-7。omc の記録と Python の最大差。掃引 21 点・ダンパー 21 点）": dd.compare_tv_sweep(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。`reader_errors.csv` は 1 年（52,555 点）の再計算に 25 秒ほどかかるのでノートでは比べず、試験が線形補間の 2 行を比べる。ContinuousDerivative（Akima 補間）の 2 行は、ここでは動かさない。`sweep_check.csv` の照合は omc の記録を読むので、式を写した実装どうしの一致で、独立の検証ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python で、このノートから omc は動かさない。ページの `ReaderTMY3` と VAV の実験は、手元の omc の記録で、ここには置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 熱源プラント: [L3-8](../../book/deep-dive/hvac/l3-8-plant-assembly.md)（ノート `dd_hvac_plant.py`）
    - 確かめる問い: [exercises/tmyvav.md](../../book/deep-dive/hvac/exercises/tmyvav.md)
    """)
    return


if __name__ == "__main__":
    app.run()
