import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章に実行できる Modelica のモデルは無い（ClaRa は CI に入っていない）。omc のセルを置かない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_rankine_balance as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 14 蒸気サイクルの収支と ClaRa

    本文: [14 蒸気サイクルの収支と ClaRa](../../book/chapters/14-clara.md)。演習: [演習 14](../../book/exercises/14-clara.md)。

    学習目標

    - ポンプ・ボイラ・タービン・復水器の熱と仕事を、比エンタルピーの差から計算できる。
    - 与えた比エンタルピーでサイクルの収支を閉じ、熱効率を求められる。
    - タービンの軸仕事と、建物へ渡せる熱（抽気と熱交換器）を区別し、数値で説明できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_rankine_balance.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(fig, mo):
    mo.md(f"""
    ## スライド 1: 問い

    流量 {fig.M:.0f} kg/s の水と蒸気が、ポンプ・ボイラ・タービン・復水器を回る。4 つの状態の比エンタルピーは
    {fig.H1:.0f}、{fig.H1 + fig.W_PUMP:.0f}、{fig.H3:.0f}、{fig.H4:.0f} kJ/kg（演習用に与えた値で、物性表の値ではない）。

    **各機器の熱と仕事はいくつか。建物へ渡る熱は、どれか。**
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 引き算で出る

    ```text
    P_t = m_dot*(h3 - h4)    タービンの出力
    P_p = m_dot*(h2 - h1)    ポンプの入力
    Q_b = m_dot*(h3 - h2)    ボイラの熱
    Q_c = m_dot*(h4 - h1)    復水器が捨てる熱
    ```

    単位は `kg/s * kJ/kg = kW`。J/kg で与えるなら W。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: 収支は閉じる

    ボイラの熱 **{base['boiler_kw']} kW** + ポンプ {base['pump_kw']} kW = タービン {base['turbine_kw']} kW + 復水器の熱 {base['condenser_kw']} kW。

    正味の出力は {base['net_kw']} kW。残差は {base['residual_kw']} kW。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 熱効率

    ```text
    eta = ((h3-h4) - (h2-h1)) / (h3-h2) = {base['w_net']}/{base['q_in']}
    ```

    **{base['eta_pct']}%**。ポンプ仕事を無視した `w_t/q_in` は {base['eta_no_pump_pct']}%。この効率は与えた h の結果で、実在のプラントの値ではない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 5: タービンの仕事と建物の熱は別の量

    抽気 0.5 kg/s で、タービン出力は {base['turbine_kw']} kW から {base['ext_turbine_kw']} kW へ **{base['ext_drop_kw']} kW 減り**、建物へ **{base['ext_building_kw']} kW** の熱が渡る。

    「理想タービン 200 kW を暖房 200 kW と見なす」ことはできない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 何を実行したか

    - 数値はすべて Python の計算（手元で実行）。比エンタルピーは与えた値
    - この章では ClaRa のモデルを実行していない。手元で 1 例を実行した（S117）。CI に ClaRa は入っていない
    - 実在の蒸気の物性は使っていない（ライブラリを入れない方針）

    このノートで動かすのは、下の「対話」だけ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、単位の確認、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [14 蒸気サイクルの収支と ClaRa](../../book/chapters/14-clara.md)
    - 図解（収支と抽気の熱）: [ch14-rankine-balance.html](../../book/figures/explainers/ch14-rankine-balance.html)
    - 図と数値の元: `src/Python/figures/fig_rankine_balance.py`、`data/rankine-balance/energy_balance.csv`、`data/rankine-balance/extraction.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\nサイクルの収支（`data/rankine-balance/energy_balance.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/rankine-balance/energy_balance.svg").read_text(encoding="utf-8")),
        mo.md("抽気の流量とタービン出力・建物へ渡す熱（`data/rankine-balance/extraction.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/rankine-balance/extraction.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch14-rankine-balance.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch14-rankine-balance-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch14-rankine-balance"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    h4 = mo.ui.slider(2100, 2500, step=50, value=2300, label="タービン出口の h4 (kJ/kg)")
    m_ext = mo.ui.slider(0.0, 2.0, step=0.1, value=0.5, label="抽気の流量 (kg/s)")
    mo.vstack([mo.md("## 対話: 出口の h と抽気を変える\n\n`fig_rankine_balance.build` の再計算で見る（既定は 2300 kJ/kg と 0.5 kg/s で、本文の値）。"), mo.hstack([h4, m_ext])])
    return h4, m_ext


@app.cell(hide_code=True)
def _(base, common, fig, h4, m_ext, mo):
    try:
        _out, _files = common.rebuild(fig, H4=float(h4.value), M_EXT=float(m_ext.value))
    except ZeroDivisionError:
        mo.stop(True, mo.md("抽気が 0 kg/s のときは、建物へ渡す熱も出力の減りも 0 で、図のモジュールが出す比（建物の熱 ÷ 出力の減り）が 0 ÷ 0 になる。0.1 kg/s 以上を選ぶ。"))
    mo.vstack([
        mo.md(f"""
        | | 熱効率 % | タービン kW | ボイラ kW | 復水器 kW | 抽気で建物へ kW | 抽気で出力が減る kW |
        | --- | --- | --- | --- | --- | --- | --- |
        | 本文の条件 | {base['eta_pct']} | {base['turbine_kw']} | {base['boiler_kw']} | {base['condenser_kw']} | {base['ext_building_kw']} | {base['ext_drop_kw']} |
        | いまの設定 | {_out['eta_pct']} | {_out['turbine_kw']} | {_out['boiler_kw']} | {_out['condenser_kw']} | {_out['ext_building_kw']} | {_out['ext_drop_kw']} |

        結果の区分: Python の計算（実行した）。比エンタルピーは与えた値。Modelica・ClaRa の結果ではない。
        """),
        mo.Html(_files["extraction.svg"]),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    ClaRa は、この教材の CI（OpenModelica 1.27.2）に入っていない。`catalog/libraries.json` の ClaRa は「動作未検証」で、版・ライセンス・対応ツールも未確認の項目が残る（カタログは S118 時点で未更新）。ClaRa のモデルは、手元で 1 例（`StaticCycles.Check.TestStacy1`、TILMedia ClaRa 1.9.0 を足して OpenModelica 1.27.2 で実行、S117）だけ実行した。CI では未実行で、この notebook からは実行できない。

    `src/Modelica/ModelicaLearningJP/package.mo` にあるモデル（`FluidCircuit` など）は、この章の蒸気サイクルとは別の問題を扱う。章の式をそのまま書いた小さな `.mo` も、CI の `openmodelica` ジョブで値を照合できる形では足していない。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。本文の数値は、図のモジュールの計算（上の対話と同じ式）だけ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 14](../../book/exercises/14-clara.md): 理想タービン出力 / サイクルの収支と効率 / 流量を変える / 抽気と建物の熱 / 単位と式の誤り / 発展（等エントロピー効率）。

    「サイクルの収支と効率」の h4=2400 kJ/kg と、「抽気と建物の熱」の抽気 1.0 kg/s は、上のスライダーで確かめられる（h4 は 2400 を選ぶ。抽気は 1.0 を選ぶ）。
    """)
    return


if __name__ == "__main__":
    app.run()
