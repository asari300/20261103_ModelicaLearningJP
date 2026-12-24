import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章に実行できる Modelica のモデルは無い（VCLib は CI に入っておらず、固定 COP=3 は Python の総合例だけにある）。omc のセルを置かない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_heat_pump_cop as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 15 VCLib と VCLibPy：ヒートポンプの COP

    本文: [15 VCLib と VCLibPy：ヒートポンプの COP](../../book/chapters/15-vclib.md)。演習: [演習 15](../../book/exercises/15-vclib.md)。

    学習目標

    - COP を熱と仕事の比として定義し、暖房 COP と冷房 COP の関係と、補機を含める場合の違いを数値で示せる。
    - カルノー COP を温度から計算し、総合例の固定 COP=3 がその何 % かを言える。
    - VCLib（動的、Modelica）と VCLibPy（定常、Python）を、配布元で確かめた事実の範囲で区別できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_heat_pump_cop.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(fig, mo):
    mo.md(f"""
    ## スライド 1: 問い

    ヒートポンプが高温側へ {fig.Q_HOT:.0f} kW の熱を渡し、圧縮機が {fig.W_COMP:.0f} kW の電力を使う。室内は {fig.T_ROOM_C:.0f} °C、外気は {fig.T_OUT_C:.0f} °C。

    **COP はいくつか。総合例の固定 COP=3 は、温度から決まる上限のどれだけか。**
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 定義と関係

    ```text
    Q_hot = Q_cold + W_comp       定常の収支
    COP_h = Q_hot/W_comp
    COP_c = Q_cold/W_comp
    COP_h = COP_c + 1
    ```

    補機まで含めるなら分母を `W_comp + W_aux` にする。分母の範囲を書く。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: 数値

    低温側から {base['q_cold']} kW を取り、`COP_h = {base['cop_h']}`、`COP_c = {base['cop_c']}`。

    補機 {base['w_aux']} kW を含めたシステム COP は **{base['sys_cop']}**（全体の電力 {base['w_total']} kW）で、{base['aux_drop_pct']}% 下がる。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: カルノー COP

    ```text
    COP_h,max = T_h/(T_h - T_c)
    ```

    温度は K。室内 {base['t_room_k']} K、外気 {base['t_out_k']} K、リフト {base['lift']} K で **{base['carnot']}**。固定 COP=3 はその **{base['share']}%**。

    温度を °C のまま入れると {base['wrong_celsius']} になって誤る。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 5: 固定 COP=3 の位置づけ

    総合例は電力を `熱/COP` で出す。COP は定数で、外気温・供給温度・部分負荷・霜の効果は入らない。

    6 kW の暖房なら {base['elec_fixed']} kW。COP が 2.0 に下がる日は {base['elec_low']} kW で、{base['elec_up_pct']}% 多い。方式の間の大小は変わらないので、制御方式の比較には使えるが、絶対の電力の根拠にはならない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 何を実行したか

    - 数値はすべて Python の計算（手元で実行）。温度と電力は与えた値
    - VCLibPy は未実行、VCLib は OpenModelica での読み込みに失敗した（15 章）。配布元の記述を読んだだけ
    - 冷媒の物性は使っていない（ライブラリを入れない方針）

    このノートで動かすのは、下の「対話」だけ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、単位の確認、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [15 VCLib と VCLibPy：ヒートポンプの COP](../../book/chapters/15-vclib.md)
    - 図解（COP の定義、補機、カルノー COP）: [ch15-heat-pump-cop.html](../../book/figures/explainers/ch15-heat-pump-cop.html)
    - 図と数値の元: `src/Python/figures/fig_heat_pump_cop.py`、`data/heat-pump-cop/cop_vs_lift.csv`、`data/heat-pump-cop/cop_cases.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\nCOP と温度リフト（`data/heat-pump-cop/cop_vs_lift.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/heat-pump-cop/cop_vs_lift.svg").read_text(encoding="utf-8")),
        mo.md("熱と電力の収支（`data/heat-pump-cop/heat_balance.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/heat-pump-cop/heat_balance.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch15-heat-pump-cop.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch15-heat-pump-cop-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch15-heat-pump-cop"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    t_out = mo.ui.slider(-10, 10, step=1, value=5, label="外気 (°C)")
    approach = mo.ui.slider(0, 10, step=5, value=0, label="熱交換器の温度差 (K、両側)")
    mo.vstack([mo.md("## 対話: 外気と熱交換器の温度差を変える\n\n`fig_heat_pump_cop.build` の再計算で見る（既定は 5 °C と 0 K で、本文の値）。"), mo.hstack([t_out, approach])])
    return approach, t_out


@app.cell(hide_code=True)
def _(approach, base, common, fig, mo, t_out):
    _out, _files = common.rebuild(fig, T_OUT_C=float(t_out.value), APPROACH_K=float(approach.value))
    mo.md(f"""
    | | リフト K | カルノー COP | 固定 COP=3 が占める割合 % |
    | --- | --- | --- | --- |
    | 本文の条件 | {base['lift']} | {base['carnot']} | {base['share']} |
    | いまの設定 | {_out['lift']} | {_out['carnot']} | {_out['share']} |

    結果の区分: Python の計算（実行した）。温度は与えた値。Modelica・VCLib・VCLibPy の結果ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    VCLib は、この教材の CI（OpenModelica 1.27.2）に入っていない。`catalog/libraries.json` の VCLib は「動作未検証」のまま（カタログは直していない）。ただし S111 で VCLib（版 1.0.4）を OpenModelica 1.27.2 に読み込ませ、`Components` に `package.mo` が無く失敗した記録がある。固定 COP=3 は `src/Python/examples/hvac_capstone.py`（Python）だけにあり、`src/Modelica/ModelicaLearningJP/package.mo` に COP を使うモデルは無い。VCLib を動かせた記録も、VCLibPy を実行した記録も、手元にも CI にも無い。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。本文の数値は、図のモジュールの計算（上の対話と同じ式）だけ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 15](../../book/exercises/15-vclib.md): 定義と換算 / 補機を含める / カルノー COP / 単位と式の誤り / VCLib と VCLibPy の読み分け / 発展（リフトと固定 COP）。

    「カルノー COP」の外気 -5 °C は、上のスライダーで確かめられる（外気を -5、温度差を 0 にする）。
    """)
    return


if __name__ == "__main__":
    app.run()
