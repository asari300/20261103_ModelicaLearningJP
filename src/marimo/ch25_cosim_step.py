import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、2 つの部分モデル（部屋と壁の熱容量）を通信刻みごとに交換する玩具の master と、代数ループの反復（Python の計算）で、実行できる Modelica のモデルは無い。実物の連成（preCICE、OpenFOAM）は CI の記録で、このノートでは動かさない。ソケットも開かない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_cosim_step as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 25 協調シミュレーションの master：通信刻みと誤差、代数ループ

    本文: [25 協調シミュレーションの master](../../book/chapters/25-cosimulation.md)。演習: [演習 25](../../book/exercises/25-cosimulation.md)。

    学習目標

    - Jacobi 型と Gauss-Seidel 型の master が、通信刻みごとに値を渡す手順を説明できる。
    - 通信刻みを半分にすると誤差が約半分になることと、順番で結果が変わることを、数値で示せる。
    - 代数ループは交換だけでは解けないことと、反復の収束条件を導ける。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_cosim_step.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    部屋と壁の 2 つの熱容量を、通信刻み H ごとにだけ温度を交換して進める。**H を半分にすると誤差はどうなるか。順番を替えると結果は変わるか。**

    数値は Python の計算で、FMU・preCICE・OpenFOAM は動かさない。実機にも接続しない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: 系と厳密解

    部屋 C1 = 1e6 J/K、壁 C2 = 4e6 J/K、結合 G = 100 W/K（10 章の損失の値）。初期値は 17 ℃ と 5 ℃（28 章の値）。

    - 足すと `C1 T1 + C2 T2` は一定で、差 T1 - T2 は `exp(-lam t)` で減る。`lam` = {base["lam"]} 1/s、時定数 {base["tau"]} s。
    - 平均は {base["mean"]} ℃。16000 s で T1 = {base["t1_end"]} ℃。
    - 刻みの中は各部分を厳密に解き、相手の値は保持する。誤差は交換だけから出る。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 3: 2 つの型

    - **Jacobi 型**: 両方が刻みの始めの値を使う。並列に進められる。
    - **Gauss-Seidel 型**: 片方が先に進み、もう片方がその新しい値を使う。順番で結果が変わる。
    - どちらも explicit（1 刻みに 1 回だけ実行）。FMI 2 では master が `fmi2GetXXX`・`fmi2SetXXX` で値を運び、`fmi2DoStep` で進める。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 通信刻みと誤差

    H = {base["h_shown"]} s での通信点の最大誤差は、Jacobi 型 {base["j_max"]} K、Gauss-Seidel 型 A 先 {base["ab_max"]} K、B 先 {base["ba_max"]} K。H = 500 s では {base["j_half"]} K、{base["ab_half"]} K、{base["ba_half"]} K で、ほぼ半分。

    Gauss-Seidel 型の最後の T1 の誤差は、A 先で {base["ab_final"]} K、B 先で {base["ba_final"]} K と符号が逆。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 5: 発散の限界

    Jacobi 型で部分が刻みごとに陽 Euler を 1 回だけ使うと、差は 1 刻みで `1 - lam H` 倍。`|1 - lam H| < 1` から H < 2/lam = {base["h_limit"]} s（05 章と同じ形）。H = {base["h_unstable"]} s では {base["f_unstable"]} 倍で、10 刻みで {base["amp10"]} 倍になる。

    部分が厳密なら、Jacobi 型の係数は -1 と 1 の間で、H が大きくても発散しない。誤差だけが増える。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 6: 代数ループと結果の区分

    出力が同時刻の相手の入力に直接依存するとき（`q = G (T1 - Ts)`、`Ts = T2 + Rs q`）、交換だけの反復は誤差が毎回 -G Rs 倍になる。G Rs = {base["rho1"]} は収束、{base["rho2"]} は発散。緩和 ω は `0 < ω < 2/(1 + G Rs)`。

    | 内容 | 区分 |
    | --- | --- |
    | 玩具の master、代数ループ | 実行した（手元、Python の計算） |
    | preCICE の連成、OpenFOAM の adapter | CI で実行（既存の記録。本文の表） |
    | 実機・HIL、implicit の連成 | 未実行 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [25 協調シミュレーションの master](../../book/chapters/25-cosimulation.md)
    - 図解（2 つの型の時間軸、誤差と代数ループの表）: [ch25-cosim-master.html](../../book/figures/explainers/ch25-cosim-master.html)
    - 図と数値の元: `src/Python/figures/fig_cosim_step.py`、`data/cosim-step/cosim_error.csv`、`cosim_factor.csv`、`algebraic_loop.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n通信刻み H に対する最大誤差（`data/cosim-step/cosim_error.svg`。本文と同じファイル）と、1 刻みの係数（`data/cosim-step/cosim_factor.svg`）。"),
        mo.Html((common.ROOT / "data/cosim-step/cosim_error.svg").read_text(encoding="utf-8")),
        mo.Html((common.ROOT / "data/cosim-step/cosim_factor.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch25-cosim-master.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch25-cosim-master-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch25-cosim-master"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    master = mo.ui.dropdown(
        options={"Jacobi 型": "jacobi", "Gauss-Seidel 型（A 先）": "gs_ab", "Gauss-Seidel 型（B 先）": "gs_ba"},
        value="Jacobi 型", label="master の型",
    )
    step = mo.ui.dropdown(
        options={"8000 s": 8000.0, "4000 s": 4000.0, "2000 s": 2000.0, "1000 s": 1000.0, "500 s": 500.0, "250 s": 250.0},
        value="1000 s", label="通信刻み H",
    )
    mo.vstack([
        mo.md("## 対話 1: master の型と通信刻みを選ぶ\n\n図のモジュールの `run` を呼ぶ。16000 s までの Python の計算で、通信はしない。"),
        mo.hstack([master, step], justify="start"),
    ])
    return master, step


@app.cell(hide_code=True)
def _(fig, master, mo, step):
    _h = step.value
    _worst, _final, _energy = fig.run(_h, master.value)
    _half = fig.run(_h / 2.0, master.value) if _h > 250.0 else None
    _ratio = f"{_half[0] / _worst:.2f}" if _half else "（これより細かい H は表に無い）"
    mo.md(f"""
    | H | 刻み数 | 最大誤差 K | 最後の T1 の誤差 K | `C1 T1 + C2 T2` のずれ kJ | H/2 の最大誤差との比 |
    | --- | --- | --- | --- | --- | --- |
    | {_h:.0f} s | {round(fig.T_END / _h)} | {_worst:.3f} | {_final:+.3f} | {_energy / 1000.0:.0f} | {_ratio} |

    H を半分にすると比は 0.5 に近い（1 次）。Gauss-Seidel 型は A 先と B 先で最後の T1 の誤差の符号が逆になる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    rho = mo.ui.slider(0.2, 3.0, step=0.1, value=0.5, label="G Rs（無次元）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 代数ループの反復\n\nT1 = 17 ℃、T2 = 5 ℃、G = 100 W/K。q = 0 から、交換だけで 6 回繰り返す。G Rs が 1 を超えると発散する。"),
        rho,
    ])
    return (rho,)


@app.cell(hide_code=True)
def _(fig, mo, rho):
    _rs = round(float(rho.value), 1) / fig.G
    _q_true = fig.loop_solution(_rs)[0]
    _seq = fig.loop_iterate(_rs, 1.0, 6)
    _omega = 1.0 / (1.0 + fig.G * _rs)
    _relaxed = fig.loop_iterate(_rs, _omega, 1)[1]
    _rows = "\n".join(f"    | {k} | {v:.1f} | {abs(v - _q_true) / _q_true:.3g} |" for k, v in enumerate(_seq))
    _verdict = "収束する" if fig.G * _rs < 1.0 else ("往復して収束しない" if abs(fig.G * _rs - 1.0) < 1e-9 else "発散する")
    mo.md(f"""
    真値は q = {_q_true:.1f} W。誤差は毎回 -{fig.G * _rs:.1f} 倍になるので、交換だけの反復は{_verdict}。

    | k | q W | 相対誤差 |
    | --- | --- | --- |
    {_rows.strip()}

    緩和 ω = 1/(1 + G Rs) = {_omega:.2f} なら、1 回で q = {_relaxed:.1f} W に着く（線形なので）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、2 つの熱容量を通信刻みごとに交換する玩具の master と代数ループの反復（Python の計算）で、実行できる Modelica のモデルは無い。部屋の定数の元になる Modelica のモデル（`RoomControl`）は 10 章のノートで、ボタンを押したときだけ `omc` が動く。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。preCICE と OpenFOAM の連成は CI の記録（本文の表）で、このノートでは動かさない。実機・HIL・implicit の連成は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 25](../../book/exercises/25-cosimulation.md): 1 刻みの係数 / 刻みと誤差 / 安定の限界 / 順番 / 代数ループ / 結果の区分 / 発展（エネルギー）。

    「刻みと誤差」「順番」は対話 1、「代数ループ」は対話 2（G Rs = 1 と 2）で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
