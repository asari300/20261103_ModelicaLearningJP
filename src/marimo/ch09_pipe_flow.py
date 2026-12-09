import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _():
    import math

    import marimo as mo
    import _common as common
    import fig_pipe_flow as fig

    return common, fig, math, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 09 配管の流れと圧力損失

    本文: [09 配管の流れと圧力損失](../../book/chapters/09-fluid-media.md)。演習: [演習 09](../../book/exercises/09.md)。

    学習目標

    - 圧力境界の差から流量を求める手順を、Darcy-Weisbach の式と単位で説明できる。
    - レイノルズ数から層流・乱流を判定し、摩擦係数の違いを数値で示せる。
    - Python、手元の OpenModelica、CI の 3 つの流量を、仮定の範囲で読み分けられる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_pipe_flow.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    mdot = fig.solve()
    return base, base_files, mdot


@app.cell(hide_code=True)
def _(fig, mo):
    mo.md(f"""
    ## スライド 1: 問い

    両端の圧力差が {fig.DP:.0f} Pa、長さ {fig.L:.0f} m、内径 {fig.D * 1000:.0f} mm の直管に水を流す。

    **流量はいくつになるか。**
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 流量は釣り合いで決まる

    ```text
    dp = f * (L/D) * (rho * v^2 / 2)
    v  = m_dot / (rho * A)
    ```

    圧力差と摩擦損失が等しくなる流量が答え。損失は流速の二乗にほぼ比例する。
    """)
    return


@app.cell(hide_code=True)
def _(fig, mo):
    mo.md(f"""
    ## スライド 3: 層流か乱流か

    ```text
    Re = rho * v * D / mu
    ```

    - Re が {fig.RE_LAMINAR:.0f} 未満: 層流、`f = 64/Re`
    - それ以上: 乱流、Colebrook の式を反復で解く（粗さ {fig.EPS:.1e} m）
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 運転点

    **{base['mdot_kg_s']} kg/s**（流速 {base['velocity_m_s']} m/s、Re {base['reynolds']}、f {base['friction']}）

    Re は 2300 を大きく超えるので乱流。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 3 つの数の読み分け

    - Python: 本文と同じ式を別に実装した計算
    - 手元の OpenModelica: 実行した記録（本文に記載）
    - CI: STATUS.md の丸めた記録

    Python の成功を OpenModelica の成功と書かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: このノートで動かすもの

    1. スライダーで内径と粗さを変えて、運転点を再計算する
    2. ボタンで `omc` を動かし、記録した値と照合する（omc が無ければ未実行と表示する）
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、単位の確認、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [09 配管の流れと圧力損失](../../book/chapters/09-fluid-media.md)
    - 図解（圧力損失が流量・直径でどう変わるか）: [ch09-pipe-flow.html](../../book/figures/explainers/ch09-pipe-flow.html)
    - 図と数値の元: `src/Python/figures/fig_pipe_flow.py`、`data/pipe-flow/pressure_flow.csv`

    手を動かす所は、下の「対話」と「`.mo` の実行」の 2 つ。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n流量と圧力損失の曲線（`data/pipe-flow/pressure_flow.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/pipe-flow/pressure_flow.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch09-pipe-flow.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch09-pipe-flow-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch09-pipe-flow"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    d_mm = mo.ui.slider(30, 80, step=5, value=50, label="内径 (mm)")
    eps_um = mo.ui.slider(0, 100, step=5, value=25, label="粗さ (um)")
    mo.vstack([mo.md("## 対話: 内径と粗さを変える\n\n同じ圧力差で流量がどう変わるかを、`fig_pipe_flow.build` の再計算で見る（既定は 50 mm と 25 um で、本文の値）。"), mo.hstack([d_mm, eps_um])])
    return d_mm, eps_um


@app.cell(hide_code=True)
def _(base, common, d_mm, eps_um, fig, math, mo):
    _d = d_mm.value / 1000
    _out, _files = common.rebuild(fig, D=_d, AREA=math.pi * _d * _d / 4.0, EPS=eps_um.value / 1e6)
    mo.vstack([
        mo.md(f"""
        | | 流量 kg/s | 流速 m/s | Re | f |
        | --- | --- | --- | --- | --- |
        | 本文の条件 | {base['mdot_kg_s']} | {base['velocity_m_s']} | {base['reynolds']} | {base['friction']} |
        | いまの設定 | {_out['mdot_kg_s']} | {_out['velocity_m_s']} | {_out['reynolds']} | {_out['friction']} |

        結果の区分: Python の計算（実行した）。OpenModelica の結果ではない。
        """),
        mo.Html(_files["pressure_flow.svg"]),
    ])
    return


@app.cell(hide_code=True)
def _(fig, mdot, mo):
    ci_path = fig.RECORDED[0][1]
    mo.md(f"""
    ## `.mo` の実行: FluidCircuit

    `src/Modelica/ModelicaLearningJP/package.mo` の `FluidCircuit`（`Modelica.Fluid` の境界 2 つと `StaticPipe`）を、`omc` で 10 秒実行して流量を比べる。

    記録済みの値（出どころつき。omc を動かさなくても読める）:

    | 値 | 流量 kg/s | 出どころ |
    | --- | --- | --- |
    | Python | {mdot:.4f} | `fig_pipe_flow.solve()`（いま計算） |
    | 手元の OpenModelica 1.27.2 + MSL 4.1.0 | 14.6235 | 本文 09 章の数値例（S051、手元で実行） |
    | CI | {fig.RECORDED[0][0]}（丸め） | `{ci_path}`（丸め前は run 48304977822 のログの 14.62） |
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    run_omc = mo.ui.run_button(label="omc で FluidCircuit を実行する")
    mo.hstack([run_omc, mo.md("omc あり" if common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(common, mdot, mo, run_omc):
    mo.stop(not (run_omc.value or common.STRICT))
    assert common.omc_path() or not common.STRICT, "STRICT なのに omc が無い"
    mo.stop(common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録済みの値を読む。"))
    _flow = common.run_modelica("FluidCircuit", 10)["pipe.port_a.m_flow"][-1]
    _rel = abs(_flow - mdot) / mdot
    assert _rel <= 1e-3 or not common.STRICT, f"omc {_flow} と Python {mdot} が 0.1% を超えて違う"
    mo.md(f"""
    **実行した（この機械の omc）**: 流量 {_flow:.4f} kg/s、Python との差 {_rel * 100:.3f}%（基準 0.1%）。
    {'一致した。' if _rel <= 1e-3 else '基準を超えた。仮定か版の違いを疑う。'}

    教材の数値の根拠にはしない。根拠は上の記録済みの値と CI。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 09](../../book/exercises/09.md): 圧力差と流向 / レイノルズ数 / 運転点 / 直径の感度 / 単位と基準の誤り。

    「直径の感度」は、上のスライダーで 40 mm にして答えを確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
