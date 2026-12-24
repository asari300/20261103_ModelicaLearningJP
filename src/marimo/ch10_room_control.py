import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_room_control as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 10 建物の熱と室温制御

    本文: [10 建物の熱と室温制御](../../book/chapters/10-building-thermal.md)。演習: [演習 10](../../book/exercises/10.md)。

    学習目標

    - 一室の熱収支 `C*dT/dt = G*(Tout-T)+Q` を立て、各項が W になることを確かめられる。
    - 時定数 `C/G` と定常点 `Tout+Q/G` を手計算し、オンオフ制御の周期を説明できる。
    - 図の室温・設定帯・加熱の状態を読み、モデルの仮定と限界を述べられる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_room_control.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(fig, mo):
    mo.md(f"""
    ## スライド 1: 問い

    熱容量 {fig.C:.0e} J/K、外皮の熱コンダクタンス {fig.G:.0f} W/K の一室を、外気 {fig.TOUT} K のもとで {fig.QMAX:.0f} W の暖房がオンオフして {fig.SETPOINT} K に保つ。

    **室温はどう動き、暖房は 1 日に何回切り替わるか。**
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: 熱収支と時定数

    ```text
    C*dT/dt = G*(Tout - T) + Q
    tau = C/G        Tss = Tout + Q/G
    ```

    時定数 {base['time_constant_s']} s。暖房オンの定常点 {base['steady_on_k']} K、オフの定常点 {base['steady_off_k']} K。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: ヒステリシス

    室温が {base['band_low']} K を下回ったらオン、{base['band_high']} K を上回ったらオフ。

    帯があるので、境界の上で細かく切り替わらない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 数値

    - 最初の停止まで {base['first_off_s']} s
    - その後は {base['half_period_s']} s ごとに上下（この条件では、暖房と停止の定常点が帯の中心から等距離なので、オンもオフも同じ長さ）
    - 1 日の切替 {base['switches']} 回、暖房の電力量 {base['energy_kwh']} kWh
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 3 つの数の読み分け

    - Python: イベントの間を解析解で進めた計算
    - 手元の OpenModelica: 実行した記録（本文に記載）
    - CI: STATUS.md の記録と run 48304977822 のログ（切替 127 回と帯。同じ 86400 s・10000 s 以降の窓）

    Python の成功を OpenModelica の成功と書かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: このノートで動かすもの

    1. スライダーで外気温と暖房の出力を変えて、周期と電力量を再計算する
    2. ボタンで `omc` を動かし、切替回数と帯を照合する（omc が無ければ未実行と表示する）
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、単位の確認、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [10 建物の熱と室温制御](../../book/chapters/10-building-thermal.md)
    - 図解（ヒステリシス制御のイベントと室温の帯）: [ch10-room-control.html](../../book/figures/explainers/ch10-room-control.html)
    - 図と数値の元: `src/Python/figures/fig_room_control.py`、`data/room-control/room_control.csv`

    手を動かす所は、下の「対話」と「`.mo` の実行」の 2 つ。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n最初の 4 時間の室温と設定帯（`data/room-control/room_control.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/room-control/room_control.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch10-room-control.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch10-room-control-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch10-room-control"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    tout = mo.ui.slider(steps=[round(273.15 + _k, 2) for _k in range(11)], value=278.15, label="外気温 (K)")  # steps で渡す: step=1 だと動かした後に 278.15 へ戻れない
    qmax = mo.ui.slider(2500, 4000, step=250, value=3000, label="暖房の出力 (W)")
    mo.vstack([mo.md("## 対話: 外気温と暖房の出力を変える\n\n`fig_room_control.build` を再計算する（既定は 278.15 K と 3000 W で、本文の値）。"), mo.hstack([tout, qmax])])
    return qmax, tout


@app.cell(hide_code=True)
def _(base, common, fig, mo, qmax, tout):
    try:
        _out, _files = common.rebuild(fig, TOUT=tout.value, QMAX=float(qmax.value))
    except (ValueError, ZeroDivisionError) as _err:
        mo.stop(True, mo.md(f"この条件では暖房が帯に届かない（{_err}）。外気温を上げるか、出力を上げる。"))
    mo.vstack([
        mo.md(f"""
        | | 停止の長さ s（対称なら半周期） | 切替 回/日 | 電力量 kWh | オンの定常点 K |
        | --- | --- | --- | --- | --- |
        | 本文の条件 | {base['half_period_s']} | {base['switches']} | {base['energy_kwh']} | {base['steady_on_k']} |
        | いまの設定 | {_out['half_period_s']} | {_out['switches']} | {_out['energy_kwh']} | {_out['steady_on_k']} |

        結果の区分: Python の計算（実行した）。OpenModelica の結果ではない。
        """),
        mo.Html(_files["room_control.svg"]),
    ])
    return


@app.cell(hide_code=True)
def _(base, fig, mo):
    mo.md(f"""
    ## `.mo` の実行: RoomControl

    `src/Modelica/ModelicaLearningJP/package.mo` の `RoomControl` を、`omc` で 86400 秒実行して切替回数と帯を比べる。

    記録済みの値（出どころつき。omc を動かさなくても読める）:

    | 値 | 切替 回 | 室温の範囲（10000 s 以降） K | 出どころ |
    | --- | --- | --- | --- |
    | Python | {base['switches']} | {base['min_after_10000']}〜{base['max_after_10000']} | `fig_room_control.build()`（いま計算） |
    | 手元の OpenModelica 1.27.2 | 127 | {base['band_low']}〜{base['band_high']} | 本文 10 章の「実行」の節（S050、手元で実行） |
    | CI | {fig.RECORDED[0][0]} | {fig.RECORDED[1][0]}〜{fig.RECORDED[2][0]} | `{fig.RECORDED[0][1]}`・run 48304977822 のログ（同じ窓） |
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    run_omc = mo.ui.run_button(label="omc で RoomControl を実行する")
    mo.hstack([run_omc, mo.md("omc あり" if common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(base, common, mo, run_omc):
    mo.stop(not (run_omc.value or common.STRICT))
    assert common.omc_path() or not common.STRICT, "STRICT なのに omc が無い"
    mo.stop(common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録済みの値を読む。"))
    _res = common.run_modelica("RoomControl", 86400)
    _heater = _res["heater"]
    _switches = sum(1 for _a, _b in zip(_heater, _heater[1:]) if _a != _b)
    _late = [_t for _time, _t in zip(_res["time"], _res["T"]) if _time >= 10000]
    # 帯の判定は CI の src/Modelica/verify_results.py と同じ（292.6〜293.7 K、切替 2 回以上）。切替回数は Python の値と一致を求める
    _ok = _switches == int(base["switches"]) and 292.6 <= min(_late) and max(_late) <= 293.7
    assert _ok or not common.STRICT, f"omc: 切替 {_switches} 回、{min(_late):.3f}〜{max(_late):.3f} K"
    mo.md(f"""
    **実行した（この機械の omc）**: 切替 {_switches} 回（Python は {base['switches']} 回）、10000 s 以降の室温 {min(_late):.3f}〜{max(_late):.3f} K。
    {'一致した。' if _ok else '一致しなかった。版・初期化・出力の刻みを疑う。'}

    教材の数値の根拠にはしない。根拠は上の記録済みの値と CI。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 10](../../book/exercises/10.md): 時定数 / 定常点 / 最初の停止 / 周期と電力量 / 単位の誤り。

    「周期と電力量」は、上のスライダーで出力を変えて、半周期と電力量がどう動くかを確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
