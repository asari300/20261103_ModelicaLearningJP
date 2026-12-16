import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章のモデル（ThermalPlant）は simulate ではなく FMU に書き出して動かす（CI の openmodelica ジョブ。`buildModelFMU` と FMPy）。FMU の書き出しは C コンパイラを使い、動かすには FMPy が要る。ノートの依存（requirements-marimo.txt）に FMPy は無く、CI の最後の step（STRICT）に時間のかかる書き出しを入れない。実行の根拠は CI の記録（run 42459071712）


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_thermal_plant_euler as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 21 ModelicaからFMUを書き出す：ThermalPlantの陽Eulerと刻みの誤差

    本文: [21 ModelicaからFMUを書き出す](../../book/chapters/21-fmu-export.md)。演習: [演習 21](../../book/exercises/21-fmu-export.md)。

    学習目標

    - Modelica のモデルから書き出した FMU の中身（`modelDescription.xml` と共有ライブラリ）と、ソルバが FMU の中にあるか外にあるかを説明できる。
    - ThermalPlant の解析解と陽 Euler の差を手計算し、刻みを 10 分の 1 にすると誤差もほぼ 10 分の 1 になることを数値で言える。
    - CI が記録した FMU の値と Python の値を、区分を分けて比べられる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_thermal_plant_euler.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    Modelica のモデル `C*der(T)=G*(TEnv-T)+Q`（ThermalPlant）を FMU に書き出すと、積分はどこで行われるか。

    **FMU の値が解析解と 0.96 K 違うとき、FMU は壊れているのか。**
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: FMU の中身とソルバの置き場所

    - FMU は zip。ルートに `modelDescription.xml`、`binaries/linux64/ThermalPlant.so`。xml が変数名・単位・`input`/`output`/`parameter` を宣言する。
    - Model Exchange は微分方程式を渡し、積分は使う側。Co-Simulation は FMU が自分のソルバを持ち、使う側は `doStep(t, h)` で進める。
    - OpenModelica 1.27.2 の既定は、通信刻み h の陽 Euler 1 刻み（CI の記録）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: 手計算の最初の 1 刻み

    C = {base['c']} J/K、G = {base['g']} W/K、TEnv = {base['t_env']} K、Q = {base['q']} W、T0 = {base['t_env']} K。`T_eq` = {base['t_eq']} K、`tau` = {base['tau']} s。

    刻み 10 s の最初の 1 刻み: Euler **{base['step1_euler']} K**、解析解 **{base['step1_exact']} K**。差 {base['step1_diff']} K で、Euler が先に進む。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 最大差は t = {base['at10']} s にある

    600 s まで続けた最大差は、刻み 10 s で **{base['err10']} K**、刻み 1 s で **{base['err1']} K**（どちらも t = {base['at10']} s = 時定数）。

    刻みを 10 分の 1 にすると最大差は {base['ratio_10_1']} 分の 1。見積もり `|T_eq - T0| dt / (2 e tau)` は刻み 10 s で {base['est10']} K。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 5: CI の値と Python の値

    | 値 | 刻み 10 s | 刻み 1 s | 区分 |
    | --- | --- | --- | --- |
    | FMU と解析解の最大差 | 0.96 K | 0.0924 K | CI で実行（run 42459071712） |
    | Python の Euler と解析解の最大差 | {base['err10']} K | {base['err1']} K | 手元で実行（Python） |
    | FMU と漸化式の最大差 | 5.68e-14 K | 5.68e-14 K | CI で実行（同じ run） |

    CI の表示は 3 桁なので、{base['err10']} は 0.96 と出る。印字されない桁を含めた差は、FMU と漸化式の最大差 5.68e-14 K が上限。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 6: CVODE と版による既定

    `--fmiFlags=s:cvode` の FMU は刻み 10 s で解析解と 5.79e-4 K（CI、run 42459651986）。手引きは v1.26.0 と 1.27 系（v1.27.2 の本文を 2026-12-16 に取得）で Forward Euler、開発版で CVODE を既定と書く。CI の 1.27.2 も Euler。許容誤差は書き出し時の 1e-6 で決まり、`relative_tolerance` で変わらなかった（手元、2026-12-16、掘り下げ L3-5）。

    誤差を 0.1 K 以内にする陽 Euler の最大の刻みは約 {base['step_tol']} s。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [21 ModelicaからFMUを書き出す](../../book/chapters/21-fmu-export.md)
    - 図解（FMU の中身と刻みの誤差）: [ch21-fmu-export-solver.html](../../book/figures/explainers/ch21-fmu-export-solver.html)
    - 図と数値の元: `src/Python/figures/fig_thermal_plant_euler.py`、`data/thermal-plant-euler/euler_error_vs_dt.csv`、`trajectory.csv`
    - 呼んでいる既存のコード: `src/Python/examples/basics.py`（`simulate`。05 章の Euler を時間と温度で拡大縮小する）、`src/Modelica/verify_results.py`（`FMU_CASE`。読むだけ）

    手を動かす所は「対話」。`.mo` の実行の節は、ここで動かさない理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\nEuler − 解析解の時間変化（`data/thermal-plant-euler/error_vs_time.svg`。本文と同じファイル。破線は CI の記録）。"),
        mo.Html((common.ROOT / "data/thermal-plant-euler/error_vs_time.svg").read_text(encoding="utf-8")),
        mo.md("最大差と刻み（`data/thermal-plant-euler/error_vs_dt.svg`）。"),
        mo.Html((common.ROOT / "data/thermal-plant-euler/error_vs_dt.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch21-fmu-export-solver.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch21-fmu-export-solver-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch21-fmu-export-solver"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    dt = mo.ui.slider(0.5, 10.0, step=0.5, value=10.0, label="通信刻み dt (s)", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話: 刻みを動かして、陽 Euler の最大差を見る\n\n`fig_thermal_plant_euler` の `euler_error`・`first_order` で再計算する（既定は 10 s）。FMU は動かさない。"),
        dt,
    ])
    return (dt,)


@app.cell(hide_code=True)
def _(dt, fig, mo):
    _dt = float(dt.value)
    _err, _at = fig.euler_error(_dt)
    _ref, _ = fig.euler_error(10.0)
    _est = fig.first_order(_dt)
    mo.md(f"""
    | 刻み dt s | 最大差 K | 時刻 s | 1 次の見積もり K | 刻み 10 s の最大差との比 |
    | --- | --- | --- | --- | --- |
    | {_dt:g} | {_err:.6f} | {_at:g} | {_est:.6f} | {_ref / _err:.2f} |

    判定: 0.1 K 以内{'に収まる' if _err <= fig.TOLERANCE else 'を超える'}。結果の区分: Python の計算（実行した）。FMU の値ではない。刻み 10 s と 1 s の行は、CI の記録 0.96 K と 0.0924 K に表示の桁で一致する。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: ノートからは実行できるモデルは無い

    ThermalPlant（`src/Modelica/ThermalPlant/ThermalPlant.mo`）は、この章では `simulate` ではなく FMU として動かす。CI の `openmodelica` ジョブが `buildModelFMU` で書き出し、FMPy で動かして解析解と比べた値が、本文の 0.96 K・0.0924 K・5.68e-14 K・5.79e-4 K である。

    ノートに置かない理由は 3 つ。書き出しは C コンパイラを使い、動かすには FMPy が要ること。ノートの依存に FMPy が無いこと。CI の最後の step（STRICT）に時間のかかる書き出しを入れたくないこと。したがって、ボタンも記録済みの Modelica の値の照合も置かない。手元で再現するには、本文の「実行」の 2 本目で書き出し、`src/Modelica/verify_results.py` の `check_fmu` を FMPy で動かす。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 21](../../book/exercises/21-fmu-export.md): 定常点と時定数 / 最初の 1 刻み / 刻みと誤差 / CI の値と Python の値 / 結果の区分 / C 製の熱 FMU との取り違え / 発展（許容誤差から刻みを決める）。

    「刻みと誤差」と発展問題は、上のスライダーで dt を 2 s・1 s・0.5 s に合わせて確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
