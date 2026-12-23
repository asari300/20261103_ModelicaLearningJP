import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は Python の合成データの推定・感度・保存則の残差で、実行できる Modelica のモデルは無い。室モデルの Modelica 版（RoomControl）は 10 章のノートで omc を動かすので、ここには置かない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_identification as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 33 検証・推定・感度・不確かさ：一室の利得と 1R1C の同定

    本文: [33 検証・推定・感度・不確かさ：一室の利得と 1R1C の同定](../../book/chapters/33-validation.md)。演習: [演習 33](../../book/exercises/33-validation.md)。

    学習目標

    - 利得 g = ΔT/(P·Δt) の誤差を、最悪の和と二乗和で伝播させ、`estimate_gain` の出力と照合できる。
    - 一室のステップ試験（合成データ）から G と C を最小二乗で同定し、真値との差と、雑音を変えたときのばらつきを区別して言える。
    - 感度（有限差分と閉形式）と保存則の残差を、どの誤りを見つけられ、どの誤りを見つけられないかとして説明できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_identification.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(base, fig, mo):
    mo.md(f"""
    ## スライド 1: 問い

    10・28 章と同じ一室（C = {fig.C:.0e} J/K、G = {fig.G:.0f} W/K）に {base['q_w']} W を加えた {base['samples']} 点の**合成**データ（厳密な応答 ± 一様 {fig.HALF} K の雑音）から、G と C を求める。

    **1 回の結果が真値とずれたとき、それは不確かさか。**
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: 利得の誤差の伝播

    20 → 22 °C、2 s、1 W で g = 1 K/(W s)。温度差 ±0.2 K で **{base['g_lo']}〜{base['g_hi']}**、電力 ±2 % も加えた最悪の和は {base['lin_lo']}〜{base['lin_hi']}。

    一様分布の二乗和は標準不確かさ **{base['u_g']}**（1000 回の標準偏差 {base['mc_std']}）。最悪の和と二乗和は別の量。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    w = base['window']
    mo.md(f"""
    ## スライド 3: 損失を無視した推定は窓で偏る

    | 窓 s | 偏り % | 雑音 % | 合計 % |
    | --- | --- | --- | --- |
    | 600 | {w['600']['bias']} | {w['600']['noise']} | {w['600']['rmse']} |
    | 1800 | {w['1800']['bias']} | {w['1800']['noise']} | {w['1800']['rmse']} |
    | 3600 | {w['3600']['bias']} | {w['3600']['noise']} | {w['3600']['rmse']} |

    合計が最小なのは {base['best_window']} s の {base['best_rmse']} %。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 1R1C の同定

    1 回: G = **{base['fit_g']}** W/K（真値 100、差 {base['fit_g_err']} %）、C = {base['fit_c']} J/K（差 {base['fit_c_err']} %）。

    種を変えた 1000 回の標準偏差は、G が {base['mc_g'][2]} %、C が {base['mc_c'][2]} %。**不確かさを表すのは 1000 回の方。**
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    s = base['sens']
    mo.md(f"""
    ## スライド 5: 感度

    10000 s で S_G = {s['10000'][1]} K、S_C = {s['10000'][2]} K。C の影響は時定数で最大、定常では 0 に向かい、G の影響は定常で {base['sens_ss']} K。

    **立ち上がりのデータは C を、定常に近いデータは G を決める。**
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 6: 保存則の残差

    発熱 {base['gen_mj']} MJ のうち {base['stored_mj']} MJ が蓄熱、{base['loss_mj']} MJ（{base['loss_pct']} %）が損失。

    雑音だけの残差の標準偏差は {base['sigma_r_kj']} kJ。G が 10 % ずれると、残差の動きは雑音の {base['bal_g110_sigma']} 倍で**見つかり**、1 % ずれると {base['bal_g101_sigma']} 倍で**見分けにくい**。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [33 検証・推定・感度・不確かさ：一室の利得と 1R1C の同定](../../book/chapters/33-validation.md)
    - 図解（同定の差とばらつき、窓と全点、感度）: [ch33-identification.html](../../book/figures/explainers/ch33-identification.html)
    - 図と数値の元: `src/Python/figures/fig_identification.py`、`data/identification/fit_monte_carlo.csv`、`data/identification/gain_window.csv`、`data/identification/balance.csv`
    - 利得の推定そのもの: `src/Python/controls/learning.py`（`estimate_gain`。このノートは書き換えない）

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n合成データと当てはめ（`data/identification/fit.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/identification/fit.svg").read_text(encoding="utf-8")),
        mo.md("残差（`data/identification/residual.svg`）。"),
        mo.Html((common.ROOT / "data/identification/residual.svg").read_text(encoding="utf-8")),
        mo.md("窓の長さと偏り・雑音（`data/identification/window.svg`）。"),
        mo.Html((common.ROOT / "data/identification/window.svg").read_text(encoding="utf-8")),
        mo.md("感度（`data/identification/sensitivity.svg`）。"),
        mo.Html((common.ROOT / "data/identification/sensitivity.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch33-identification.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch33-identification-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch33-identification"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    half = mo.ui.slider(0.05, 0.5, step=0.05, value=0.2, label="雑音の半幅 (K)")
    seed = mo.ui.slider(1, 99, step=1, value=33, label="データの乱数の種")
    mo.vstack([mo.md("## 対話: 雑音と種を変える\n\n`fig_identification.build` の再計算で見る（既定は半幅 0.2 K、種 33 で、本文の値。再計算に数秒かかる）。"), mo.hstack([half, seed])])
    return half, seed


@app.cell(hide_code=True)
def _(base, common, fig, half, mo, seed):
    _out, _files = common.rebuild(fig, HALF=float(half.value), SEED=int(seed.value))
    mo.md(f"""
    | | 本文の条件 | いまの設定 |
    | --- | --- | --- |
    | 1 回の同定の G W/K | {base['fit_g']} | {_out['fit_g']} |
    | 1 回の G の真値との差 % | {base['fit_g_err']} | {_out['fit_g_err']} |
    | 1000 回の G の標準偏差 % | {base['mc_g'][2]} | {_out['mc_g'][2]} |
    | 1000 回の C の標準偏差 % | {base['mc_c'][2]} | {_out['mc_c'][2]} |
    | 利得の合計誤差が最小の窓 s | {base['best_window']} | {_out['best_window']} |

    種を変えると「1 回の差」は動くが、1000 回の標準偏差は雑音の半幅でほぼ決まる。結果の区分: Python の計算（実行した）。合成データで、実測ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、合成データからの推定・感度・保存則の残差で、すべて Python の計算。一室の Modelica 版（`src/Modelica/ModelicaLearningJP/package.mo` の `RoomControl`）は 10 章のノートで、ボタンを押したときだけ `omc` が動く。同定の相手にする Modelica の結果は、この章では使っていない。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。本文の数値は、図のモジュールの計算（上の対話と同じ式）だけ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 33](../../book/exercises/33-validation.md): 誤差の伝播 / 同定の読解 / 感度 / 保存則の残差 / 誤りの指摘 / 発展（窓と全点の当てはめ）。

    「同定の読解」の 1 回と 1000 回の違いは、上のスライダーで種を変えて確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
