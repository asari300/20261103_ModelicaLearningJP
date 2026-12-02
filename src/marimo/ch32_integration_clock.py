import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、記録した C 製熱 FMU の閉ループの CSV の再読みと、PID・待ち関数（Python）の計算で、このノートで実行できる Modelica のモデルは無い。OpenModelica 生成の FMU（ThermalPlant）の閉ループは CI の記録（S016、run 42460560782）を本文で引くだけで、ノートでは FMU も omc も動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_integration_clock as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 32 FMU・制御・通信の分離：シミュレーション時刻と壁時計、信号の鮮度

    本文: [32 FMU・制御・通信の分離：シミュレーション時刻と壁時計、信号の鮮度](../../book/chapters/32-integration.md)。演習: [演習 32](../../book/exercises/32-integration.md)。

    学習目標

    - 閉ループを熱 FMU・変換・PID に分け、境界ごとの受け渡し（K、℃、0〜1、W）を書ける。
    - 記録した閉ループから、シミュレーション時刻が `doStep` でだけ進むことと、壁時計との違いを数字で示せる。
    - 測定の年齢が 10 s を超えると PID が 0 W を返す条件を説明し、結果の区分を書き分けられる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_integration_clock.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 1: 問い

    熱 FMU と PID の閉ループを、記録では {base['rows']} 回、{base['dt']} s ずつ進めた（{base['span']} s）。

    **時刻は誰が進め、実行が遅れると何が起きるか。** 時刻は `doStep` を呼ぶ側が進める。壁時計に合わせて実行して遅れると、その遅れが測定の年齢になる。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: 1 刻みの変換と指令

    記録の最初の行。{base['t_start']} K を ℃ に直すと 18.0 ℃、目標 22.0 ℃、誤差 4.0 K。

    P 項 0.8、I 項 0.02、u = 0.82 で、熱入力は **{base['p_first']} W**。2 行目は {base['p_second']} W。PID を記録の温度だけで再実行すると、{base['rows']} 行の電力の最大の差は {base['replay']} W。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: シミュレーション時刻は doStep で進む

    {base['rows']} 行、{base['dt']} s 刻み、全体で {base['span']} s。最後の刻みは {base['last_start']} s に始まる。

    どの行の終わりの温度も、次の行の始めの温度と同じ。時刻は計算にかかった時間とは無関係で、`doStep` を 1 回呼ぶごとに {base['dt']} s 進む。同じ時刻をもう一度呼ぶと `ValueError`。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 壁時計に合わせると

    待ちを入れずに走らせた記録は、時間が計算機の速さで決まる（所要時間は測っていない）。壁時計に合わせると、最後の刻みは {base['paced_last']} s に始まり、全体で {base['span']} s（1 時間）かかる。

    仮定の条件: 200 s の刻みが {base['stall_cost']} s かかると、次の刻みからの遅れは {', '.join(base['stall_lags'])} s。年齢の上限は {base['age_limit']} s なので、{base['stall_lags'][0]} s の 1 刻みだけ PID は 0 W を返す。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 5: 遅い計算は取り戻せない

    仮定の条件: {base['dt']} s の刻みに {base['slow_cost']} s かかる計算。遅れは 1 刻みごとに 2 s ずつ増え、{base['slow_first_late_s']} s の刻みで {base['slow_first_late_lag']} s になって上限を超える。{base['slow_end']} s では {base['slow_end_lag']} s 遅れる。

    360 刻み全体では {base['slow_cost']}×360 秒で {base['slow_total_h']} 時間。実際の OS の遅れの測定ではない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 6: 結果の区分

    - 記録の再読み（2026-11-06）: 終点 {base['t_end']} K。今回は FMU を実行していない。
    - Python の計算（実行した）: 82.0 W の指令、PID の再実行、遅れの例（仮定の条件）。
    - CI で実行: OpenModelica 生成 FMU と C 製の差 0.0239 K・0.0127 K（S016、run 42460560782）。
    - 未実行: 実機、HIL、実際の壁時計での実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [32 FMU・制御・通信の分離：シミュレーション時刻と壁時計、信号の鮮度](../../book/chapters/32-integration.md)
    - 図解（年齢の軸、遅れの例）: [ch32-integration-clock.html](../../book/figures/explainers/ch32-integration-clock.html)
    - 図と数値の元: `src/Python/figures/fig_integration_clock.py`、`data/integration-clock/clock_lag.csv`、`data/thermal-native/thermal_closed_loop.csv`（2026-11-06 の記録。読むだけ）
    - PID と待ち関数: `src/Python/controls/extended.py`、`src/Python/controls/learning.py`（このノートは書き換えない）

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n熱 FMU と PID の 3600 s の室温（`data/thermal-native/thermal_closed_loop.svg`。本文と同じファイル。読むだけ）。"),
        mo.Html((common.ROOT / "data/thermal-native/thermal_closed_loop.svg").read_text(encoding="utf-8")),
        mo.md("壁時計に合わせた実行の遅れ（`data/integration-clock/clock_lag.svg`。仮定の条件）。"),
        mo.Html((common.ROOT / "data/integration-clock/clock_lag.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch32-integration-clock.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch32-integration-clock-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch32-integration-clock"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    age = mo.ui.slider(0, 20, step=1, value=10, label="測定の年齢 (s)")
    stall = mo.ui.slider(0, 60, step=5, value=25, label="200 s の刻みの停止 (s)")
    mo.vstack([
        mo.md("## 対話: 年齢と停止を変える\n\n左は、記録の最初の行（291.15 K、目標 295.15 K）で、`extended.PID` に渡す年齢を変えたときの熱入力。右は、停止の時間を変えたときの次の 3 刻みの遅れ（`learning.wait_until` に偽の時計を与える。既定は本文の 25 s）。"),
        mo.hstack([age, stall]),
    ])
    return age, stall


@app.cell(hide_code=True)
def _(age, common, fig, mo, stall):
    power = 100 * fig.PID(fig.KP, fig.KI).step(fig.TARGET_K - 273.15, 291.15 - 273.15, fig.DT, age=int(age.value))
    values, _files = common.rebuild(fig, STALL_COST=float(stall.value))
    mo.md(f"""
    年齢 {age.value} s のとき、PID の熱入力は **{power:.1f} W**（年齢 {fig.AGE_LIMIT:.0f} s までは受け付ける）。

    停止 {stall.value} s のあと、次の 3 刻みの遅れは {', '.join(values['stall_lags'])} s。遅れ = 停止 - 刻み（{fig.DT:.0f} s）で、年齢の上限を超える刻みは 0 W になる。結果の区分: Python の計算（実行した）。仮定の条件で、OS の遅れの測定ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、記録した C 製熱 FMU の閉ループの CSV の再読みと、PID・待ち関数の Python の計算。このノートで実行できる Modelica のモデルは無い。OpenModelica で生成した FMU（`src/Modelica/ThermalPlant/ThermalPlant.mo`）の閉ループは、CI の記録（S016、run 42460560782。C 製との差 0.0239 K と 0.0127 K）を本文で引くだけで、ここでは FMU も `omc` も動かさない。

    したがって、ここにはボタンも記録済みの Modelica の値の表も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 32](../../book/exercises/32-integration.md): 単位の変換 / 1 刻みの指令 / 時刻と壁時計 / 遅れと年齢 / 区分の読み分け / 誤りの指摘 / 発展（境界の設計）。

    「遅れと年齢」は、上のスライダーで停止と年齢を動かして確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
