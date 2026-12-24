import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の制御則（PID・サーモスタット・1 ステップ MPC）は Python で、実行できる Modelica のモデルは無い。室モデルの Modelica 版（RoomControl）は 10 章のノートで omc を動かすので、ここには置かない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_controls_step as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 28 PID・オンオフ・1 ステップ MPC：同一プラントでの比較

    本文: [28 PID・オンオフ・1 ステップ MPC：同一プラントでの比較](../../book/chapters/28-controls.md)。演習: [演習 28](../../book/exercises/28-controls.md)。

    学習目標

    - PID の離散形を書き、P 制御の定常偏差を閉形式で求めて、コードの出力と照合できる。
    - 出力に上限があるとき、積分を止める PID と止めない PID の行き過ぎの差を数値で示せる。
    - サーモスタットの幅と標本間隔が切替回数に、1 ステップ MPC の刻みが実効の幅に効くことを、同一のプラントで比べて説明できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_controls_step.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(fig, mo):
    mo.md(f"""
    ## スライド 1: 問い

    10 章と同じ一室（C = {fig.C:.0e} J/K、G = {fig.G:.0f} W/K、最大 {fig.QMAX:.0f} W）を、外気 {fig.TOUT:.0f} °C のもとで {fig.T0:.0f} °C から {fig.R:.0f} °C にする。

    **P、PI、サーモスタット、1 ステップ MPC は、何がどう違うか。**
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: P 制御の偏差

    ```text
    e = (r - Tout)/(1 + Kp*Qmax/G)
    ```

    Kp = 0.2 で偏差は **{base['offset']} K**、室温は {base['p_final']} °C で止まる。必要な u は {base['u_need']}、P の出力は {base['p_u']}。時定数は 10000 s の 1/7 で {base['tau_cl']} s。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: 積分

    PI（Ki = 2e-4）は偏差を 0 にし、最終の u は {base['pi_final_u']}。ピークは {base['pi_peak']} °C（行き過ぎ {base['pi_over']} K）、±0.1 K に収まるのは {base['pi_settle']} s。

    2 次系の近似では減衰比 {base['zeta']}、行き過ぎ約 {base['os2']}%。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 飽和と積分の溜まり

    5 °C の冷えた部屋からの立ち上がり。

    - 積分を止める（`extended.PID`）: 全開 {base['cold_gated_full']} s、ピーク {base['cold_gated_peak']} °C
    - 止めない（`PlainPID`）: 全開 {base['cold_plain_full']} s、ピーク **{base['cold_plain_peak']} °C**

    20 °C に着いた時点の積分項が {base['plain_i_term']}（上限 1 の 9 倍）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 5: 切替

    サーモスタット（半幅 0.5 K）は 24 時間で {base['bands']['0.50'][0]} 回（刻み 10 s）。刻み 1 s なら {base['dts']['1']} 回で、10 章の連続の解 {base['exact_switches']} 回と一致する。

    1 ステップ MPC は切替の罰則が無く、実効の半幅の上限 {base['mpc_half']} K（外気 5 °C の実測は半分）。**{base['mpc_dts']['10'][1]} 回**切り替える。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    cm = base['cm']
    mo.md(f"""
    ## スライド 6: 同一プラントの比較（24 時間）

    | 方式 | 偏差の積分 K h | 熱量 kWh | 切替 |
    | --- | --- | --- | --- |
    | P | {cm['P']['iae']} | {cm['P']['heat']} | {cm['P']['sw']} |
    | PI | {cm['PI']['iae']} | {cm['PI']['heat']} | {cm['PI']['sw']} |
    | サーモスタット | {cm['thermostat']['iae']} | {cm['thermostat']['heat']} | {cm['thermostat']['sw']} |
    | 1 ステップ MPC | {cm['MPC']['iae']} | {cm['MPC']['heat']} | {cm['MPC']['sw']} |

    数値はすべて Python の計算（手元で実行）。熱量の差は小さく、違いは偏差と切替に出る。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [28 PID・オンオフ・1 ステップ MPC：同一プラントでの比較](../../book/chapters/28-controls.md)
    - 図解（P の偏差、積分の溜まり、切替回数）: [ch28-controls-step.html](../../book/figures/explainers/ch28-controls-step.html)
    - 図と数値の元: `src/Python/figures/fig_controls_step.py`、`data/controls-step/comparison.csv`、`data/controls-step/thermostat_band.csv`
    - 制御則そのもの: `src/Python/controls/extended.py`（`PID`・`Thermostat`・`mpc`。このノートは書き換えない）

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n4 方式のステップ応答（`data/controls-step/step_response.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/controls-step/step_response.svg").read_text(encoding="utf-8")),
        mo.md("積分を止める PID と止めない PID（`data/controls-step/windup.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/controls-step/windup.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch28-controls-step.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch28-controls-step-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch28-controls-step"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    kp = mo.ui.slider(0.1, 1.0, step=0.1, value=0.2, label="Kp (1/K)")
    band = mo.ui.slider(0.25, 2.0, step=0.25, value=0.5, label="サーモスタットの半幅 (K)")
    mo.vstack([mo.md("## 対話: Kp と半幅を変える\n\n`fig_controls_step.build` の再計算で見る（既定は Kp = 0.2、半幅 0.5 K で、本文の値）。"), mo.hstack([kp, band])])
    return band, kp


@app.cell(hide_code=True)
def _(band, base, common, fig, kp, mo):
    # build() は呼ばない。build は既定の Kp 用の自己検査（Kp = 1.0 で出力が飽和して AssertionError）と、PI が目標に届かない Kp（0.5 以上）での書式（None）で止まる。
    # 表の 4 値は、build と同じ関数（p_offset・simulate・metrics）で直接出す
    with common.patched(fig, KP=float(kp.value), BAND=float(band.value)):
        _offset = fig.p_offset(fig.KP)
        _pi = fig.metrics(fig.simulate(fig.pid_control(fig.KP, fig.KI), fig.T0, fig.STEP_STOP), stop=fig.STEP_STOP)
        _sw = fig.metrics(fig.simulate(fig.thermostat_control(), fig.T0, fig.STOP), stop=fig.STOP)["switches"]
    mo.md(f"""
    | | 本文の条件 | いまの設定 |
    | --- | --- | --- |
    | P の偏差 K | {base['offset']} | {_offset:.3f} |
    | P の止まる点 °C | {base['p_final']} | {fig.R - _offset:.2f} |
    | PI のピーク °C | {base['pi_peak']} | {_pi['peak']:.2f} |
    | サーモスタットの 24 h の切替 | {base['cm']['thermostat']['sw']} | {_sw} |

    結果の区分: Python の計算（実行した）。模擬は陽 Euler、刻み 10 s で、実機の測定ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の制御則は `src/Python/controls/extended.py` の Python で、模擬する一室は 10 章と同じ式の Python 版。`src/Modelica/ModelicaLearningJP/package.mo` の `RoomControl`（サーモスタットで 127 回切り替える）は 10 章のノートで、ボタンを押したときだけ `omc` が動く。同じモデルと同じ値の照合をここで二重にしない。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。本文の数値は、図のモジュールの計算（上の対話と同じ式）だけ。切替 127 回は 10 章の記録の転記。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 28](../../book/exercises/28-controls.md): P 制御の偏差 / 離散 PID の 1 刻み / 標本間隔と切替 / 誤りの指摘 / 飽和の読解 / 発展（MPC の刻み）。

    「P 制御の偏差」の Kp = 0.5 は、上のスライダーで確かめられる（偏差 0.938 K）。
    """)
    return


if __name__ == "__main__":
    app.run()
