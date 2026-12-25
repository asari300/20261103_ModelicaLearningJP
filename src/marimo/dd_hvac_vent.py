import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/vent.py）で、ページに omc の実行は無く、ノートが動かすモデルは無い。OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 換気: CO2・換気の熱損失・煙突効果・2 室の時定数

    ページ: [L2-15 換気と CO2](../../book/deep-dive/hvac/l2-15-ventilation-co2.md)、[L2-16 複数室の換気と熱](../../book/deep-dive/hvac/l2-16-multizone.md)。

    - 動かすもの: 換気回数、在室人数、室の容積、室内外の温度差、漏れの高さの差と指数、2 室をつなぐ壁の熱コンダクタンス。
    - 見るもの: CO2 の濃度の時間変化・定常値・1000 ppm に着くまでの時間、換気の熱損失係数と外皮の割合、隙間の自然換気の回数、2 室の長い時定数と短い時定数。
    - 確かめること: 換気回数を増やすと CO2 の定常値の外気からの上乗せ分は反比例して下がるが、熱損失は比例して増える。人数を増やすと上乗せ分は人数に比例する。煙突効果の換気回数は 50 Pa の漏れ試験の値の何分の一かで、漏れの指数で変わる。2 室を壁で強くつなぐほど、長い時定数は 1 室にまとめた値に近づき、短い時定数は 0 に近づく。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.co2_row(1.0)
    mo.md(f"""
    ## スライド 1: 問い

    容積 {dd.VOLUME:g} m³ の部屋で 2 人が過ごす。**換気回数 1 回/h のとき、CO2 は何 ppm に落ち着くか。**

    | 量 | 値 |
    | --- | --- |
    | 外気を入れる量 | {_r["q_m3_h"]:.0f} m³/h |
    | 定常の濃度 | {_r["css"]:.0f} ppm |
    | 時定数 | {_r["tau"]:.2f} h |
    | 1 時間後・8 時間後 | {_r["c1"]:.0f} ppm・{_r["c8"]:.0f} ppm |

    1 人が出す CO2 と外気の濃度は、ページの仮定（標準の値ではない）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {a:g} | {r['css']:.0f} | {r['tau']:.2f} | {'着かない' if r['t1000'] is None else format(r['t1000'], '.2f')} |" for a in (0.3, 0.5, 1.0, 2.0) for r in [dd.co2_row(a)])
    mo.md(f"""
    ## スライド 2: 換気回数と定常値・1000 ppm

    | 換気回数 回/h | 定常 ppm | 時定数 h | 1000 ppm に着く時間 h |
    | --- | --- | --- | --- |
    {_rows}

    定常値の外気からの上乗せ分は換気量に反比例する。定常値が 1000 ppm 未満なら、1000 ppm には着かない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {a:g} | {r['q_m3_h']:.0f} | {r['gv']:.1f} | {r['share'] * 100:.1f} | {r['winter']:.0f} |" for a in (0.3, 0.5, 1.0, 2.0) for r in [dd.ventilation_load_row(a)])
    mo.md(f"""
    ## スライド 3: 換気のコスト

    換気の熱損失係数（0 ℃ の乾き空気）と、外皮の熱損失係数 {dd.ventilation_load_row(1.0)["g_env"]:.1f} W/K に対する割合、室内外の差 20 K のときの熱負荷。

    | 換気回数 回/h | 換気量 m³/h | 換気の G W/K | 全体の G のうちの割合 % | 負荷 W |
    | --- | --- | --- | --- | --- |
    {_rows}

    この 1 室のモデルで、人数を変えずに CO2 を下げる方法は換気を増やすことだけだが、熱損失は換気量に比例して増え、この表では外皮の熱損失係数の 13〜86 % になる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {n:g} | {r['c']:.5f} | {r['ach']:.3f} | {r['ratio']:.1f} |" for n in (0.5, 0.65, 1.0) for r in [dd.stack_row(5.0, n, 20.0, 3.0)])
    mo.md(f"""
    ## スライド 4: 隙間の自然換気

    50 Pa の漏れ試験で 5 回/h の部屋が、室内外の差 20 K、上下の漏れの高さの差 3 m のとき、風なしで何回/h 入れ替わるか。

    | 漏れの指数 | 漏れの係数 | 自然換気の回数 回/h | 50 Pa の回数 ÷ 自然換気の回数 |
    | --- | --- | --- | --- |
    {_rows}

    指数が違うと、同じ 50 Pa の値でも、低い圧力差での換気量は大きく変わる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L2-15](../../book/deep-dive/hvac/l2-15-ventilation-co2.md)、[L2-16](../../book/deep-dive/hvac/l2-16-multizone.md)
    - 計算: `src/Python/hvac/vent.py`（`flow_from_ach`・`co2_at`・`co2_steady`・`co2_time_to`・`leak_coefficient`・`one_zone_stack`・`two_room_matrix`・`eig2`）
    - 数値の元: `data/hvac-vent/l215_co2.csv`、`l215_loads.csv`、`l215_infiltration.csv`、`l216_eigen.csv`

    風による圧力は `vent.py` に関数が無い（ページの図の部品の中の 1 行の式）ので、ここでは扱わない。煙突効果は風なしの 1 室。手を動かす所は「対話」の 3 つ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    ach = mo.ui.slider(0.2, 5.0, step=0.2, value=1.0, label="換気回数 回/h", show_value=True, full_width=True)
    people = mo.ui.slider(1, 6, step=1, value=2, label="在室人数", show_value=True, full_width=True)
    volume = mo.ui.slider(40, 200, step=20, value=120, label="容積 m³", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: CO2（L2-15）\n\n人が入った時刻に、室内の CO2 は外気（420 ppm）と同じ。"),
        ach,
        people,
        volume,
    ])
    return ach, people, volume


@app.cell(hide_code=True)
def _(ach, dd, mo, people, volume):
    _r = dd.co2_row(ach.value, people.value, float(volume.value))
    _t = "着かない（定常値が 1000 ppm 未満）" if _r["t1000"] is None else f"{_r['t1000']:.2f} h"
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 換気量 | {_r['q_m3_h']:.0f} m³/h |",
            f"| 定常の濃度 | {_r['css']:.0f} ppm |",
            f"| 時定数 | {_r['tau']:.2f} h |",
            f"| 1000 ppm に着くまで | {_t} |",
            f"| 1 時間後・8 時間後 | {_r['c1']:.0f} ppm・{_r['c8']:.0f} ppm |",
        ])),
        mo.Html(dd.co2_chart(ach.value, people.value, float(volume.value))),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    n50 = mo.ui.slider(1.0, 10.0, step=1.0, value=5.0, label="50 Pa での換気回数 回/h（漏れ試験）", show_value=True, full_width=True)
    n_exp = mo.ui.dropdown(options={"0.5": 0.5, "0.65": 0.65, "1": 1.0}, value="0.65", label="漏れの指数")
    dt = mo.ui.slider(5.0, 30.0, step=5.0, value=20.0, label="室内外の温度差 K", show_value=True, full_width=True)
    height = mo.ui.slider(1.0, 6.0, step=1.0, value=3.0, label="上下の漏れの高さの差 m", show_value=True, full_width=True)
    low = mo.ui.dropdown(options={"同じ": 1.0, "下が 2 倍": 2.0, "上が 2 倍": 0.5}, value="同じ", label="下の漏れ ÷ 上の漏れ")
    mo.vstack([
        mo.md("## 対話 2: 煙突効果（L2-15）\n\n風なしの 1 室。上と下に漏れの隙間があり、温度差で内外の圧力差が高さで変わる。温度差が 0 だと風なしでは換気が起きないので、5 K から。"),
        n50,
        n_exp,
        dt,
        height,
        low,
    ])
    return dt, height, low, n50, n_exp


@app.cell(hide_code=True)
def _(dd, dt, height, low, mo, n50, n_exp):
    _r = dd.stack_row(n50.value, n_exp.value, dt.value, height.value, low.value)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 漏れの係数 | {_r['c']:.5f} m³/(s·Pa^n) |",
        f"| 自然換気の回数 | {_r['ach']:.3f} 回/h |",
        f"| 50 Pa の回数 ÷ 自然換気の回数 | {_r['ratio']:.1f} |",
        f"| 中性帯の高さ | {_r['zn']:.2f} m |",
        f"| 床の高さ（下の漏れ）の圧力差（内 - 外。負なら外気が入る） | {_r['dp0']:.2f} Pa |",
        f"| 煙突効果の圧力差（上下の漏れの合計） | {_r['dp_stack']:.2f} Pa |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    g12 = mo.ui.dropdown(options={f"{g:g} W/K": g for g in dd.G12_OPTIONS}, value="100 W/K", label="2 室の間の壁の熱コンダクタンス G12")
    mo.vstack([
        mo.md("## 対話 3: 2 室の時定数（L2-16）\n\nページの 2 室（C と G はページの値）を壁でつなぐ。G12 が 0 なら独立した 2 つの部屋で、大きいと 1 つの塊に近づく。"),
        g12,
    ])
    return (g12,)


@app.cell(hide_code=True)
def _(dd, g12, mo):
    _r = dd.two_room_row(g12.value)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 長い時定数 | {_r['tau_long']:.3f} h |",
        f"| 短い時定数 | {_r['tau_short']:.3f} h |",
        f"| 長い ÷ 短い | {_r['tau_long'] / _r['tau_short']:.3f} |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を相対 1e-9 で比べる
    _checks = {
        "l215_co2.csv・l215_loads.csv（L2-15。換気回数ごと）": dd.compare_co2_and_loads(),
        "l215_infiltration.csv・l216_eigen.csv（L2-15・L2-16。漏れの指数、G12）": dd.compare_stack_and_rooms(),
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

    - 日射: [L1-7](../../book/deep-dive/hvac/l1-7-solar-position.md)（ノート `dd_hvac_solar.py`）
    - 確かめる問い: [exercises/vent.md](../../book/deep-dive/hvac/exercises/vent.md)
    """)
    return


if __name__ == "__main__":
    app.run()
