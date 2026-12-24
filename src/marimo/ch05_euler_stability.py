import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_numerics as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 05 ODE・DAEと数値計算

    本文: [05 ODE・DAEと数値計算](../../book/chapters/05-numerics.md)。演習: [演習 05](../../book/exercises/05.md)。

    学習目標

    - RC 回路の式から陽 Euler の更新式を立て、誤差が刻み dt に比例することを、導出と表で示せる。
    - `der(x)=-1000*x` に陽 Euler を使ったとき、安定になる刻みの範囲を式で求め、コードで確かめた表と照らせる。
    - ODE と DAE、初期化、index、剛性、許容誤差を、この章の例に結びつけて説明できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_numerics.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    RC 回路（R = C = V = 1）の応答 `v(t)=1-exp(-t)` を、`v_next = v + dt*(1-v)` の陽 Euler で計算する。

    **刻み dt をいくつにすれば誤差はいくつになり、どこから計算は壊れるか。**
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _e = base['euler']
    mo.md(f"""
    ## スライド 2: 誤差は dt に比例する

    1 ステップの局所誤差は約 dt²/2。5 s で 5/dt 回積み上がると単純に足せば約 5dt/2 だが、これは上限の見積もりで、この問題は減衰するので実際の最大誤差は約 **dt/(2e)**（t = 1 s。単純な和の約 1/14）。

    | dt s | 最大誤差 V | dt/(2e) V |
    | --- | --- | --- |
    | 0.02 | {_e['0.02']['err']} | {_e['0.02']['peak']} |
    | 0.01 | {_e['0.01']['err']} | {_e['0.01']['peak']} |
    | 0.005 | {_e['0.005']['err']} | {_e['0.005']['peak']} |

    dt を半分にすると誤差は約半分（0.02 → 0.01 で {base['ratio_002_001']} 倍）、行数は 2 倍。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _s = base['stiff']
    mo.md(f"""
    ## スライド 3: 陽 Euler の安定の限界

    `der(x)=-1000*x` では 1 ステップで x に `g = 1 - 1000*dt` が掛かる。`|g| < 1` が安定で、**0 < dt < {base['limit_dt']} s**。

    | dt s | g | t = 0.03 s の x の大きさ |
    | --- | --- | --- |
    | 0.0015 | {_s['0.0015']['g']} | {_s['0.0015']['mag']} |
    | 0.002 | {_s['0.002']['g']} | {_s['0.002']['mag']} |
    | 0.003 | {_s['0.003']['g']} | {_s['0.003']['mag']} |
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 剛性

    固有値が -1 と -1000 なら、遅い方だけなら dt = 0.02 s（{base['steps_slow']} ステップ）で足りる。速い方が dt < {base['limit_dt']} s を要求し、{base['steps_limit']} ステップより多くかかる。

    dt = 0.02 s の増幅率は陽 Euler で **{base['explicit_002']}**（発散）、陰 Euler で **{base['implicit_002']}**（減衰）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 初期化と index

    ```text
    der(x) = -x + z;   0 = x + z - 1;
    ```

    拘束から `z = 1 - x`。代入すると `der(x) = 1 - 2*x`（index 1）。`x = 0` なら `z = 1` が要り、z を 0 に固定すると矛盾する。
    """)
    return


@app.cell(hide_code=True)
def _(base, fig, mo):
    mo.md(f"""
    ## スライド 6: Modelica の結果との比較

    OpenModelica の `RC`（5 s）の解析解との最大差は、CI の記録で **{fig.RECORDED[0][0]} V**。Euler の dt = 0.02 s の {base['euler']['0.02']['err']} V の約 {base['omc_ratio']} 分の 1。

    誤差の大きさは方程式でなく、積分の方法と刻み・許容誤差で決まる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [05 ODE・DAEと数値計算](../../book/chapters/05-numerics.md)
    - 図解（誤差と安定）: [ch05-euler-stability.html](../../book/figures/explainers/ch05-euler-stability.html)
    - 図と数値の元: `src/Python/figures/fig_numerics.py`、`data/numerics/euler_error_vs_dt.csv`、`data/numerics/stiff_stability.csv`
    - RC の Euler の元: `src/Python/examples/basics.py`（このノートは書き換えない）

    手を動かす所は、下の「対話」と「`.mo` の実行」の 2 つ。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\nRC の応答（`data/basics/basics.svg`。青が Euler、赤が解析解）。"),
        mo.Html((common.ROOT / "data/basics/basics.svg").read_text(encoding="utf-8")),
        mo.md("最大誤差と刻み（`data/numerics/euler_error_vs_dt.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/numerics/euler_error_vs_dt.svg").read_text(encoding="utf-8")),
        mo.md("増幅率と刻み（`data/numerics/stiff_stability.svg`）。"),
        mo.Html((common.ROOT / "data/numerics/stiff_stability.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch05-euler-stability.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch05-euler-stability-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch05-euler-stability"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    dt_ms = mo.ui.slider(1, 100, step=1, value=20, label="RC の刻み dt (ms)")
    stiff_ms = mo.ui.slider(0.1, 4.0, step=0.1, value=1.5, label="x' = -1000 x の刻み dt (ms)")
    mo.vstack([mo.md("## 対話: 刻み dt を動かす\n\n`fig_numerics` の `euler_error`・`stiff_run` で再計算する（既定は 20 ms と 1.5 ms）。"), mo.hstack([dt_ms, stiff_ms])])
    return dt_ms, stiff_ms


@app.cell(hide_code=True)
def _(dt_ms, fig, mo, stiff_ms):
    _dt = dt_ms.value / 1000
    _err, _peak = fig.euler_error(_dt), fig.euler_peak(_dt)
    _sdt = stiff_ms.value / 1000
    _g = fig.gain(_sdt)
    _steps, _mag = fig.stiff_run(_sdt)
    mo.md(f"""
    | RC | いまの設定 |
    | --- | --- |
    | 刻み dt s | {_dt:g} |
    | 最大誤差 V | {_err:.3g} |
    | dt/(2e) V | {_peak:.3g} |

    | x' = -1000 x | いまの設定 |
    | --- | --- |
    | 刻み dt s | {_sdt:g} |
    | 増幅率 g（陽 Euler） | {_g:.3g} |
    | 陰 Euler の増幅率 | {fig.implicit_gain(_sdt):.3g} |
    | t = 0.03 s の x の大きさ（{_steps} ステップ） | {_mag:.3g} |
    | 判定 | {'安定（減衰）' if abs(_g) < 1 else '安定でない（限界か発散）'} |

    結果の区分: Python の計算（実行した）。OpenModelica の結果ではない。刻みを 2 ms の前後に動かすと、判定が切り替わる。
    """)
    return


@app.cell(hide_code=True)
def _(base, fig, mo):
    mo.md(f"""
    ## `.mo` の実行: RC

    `src/Modelica/ModelicaLearningJP/package.mo` の `RC`（R = C = V = 1、`v(start=0, fixed=true)`）を、`omc` で 5 秒実行して解析解 `1-exp(-t)` との最大差を比べる。

    記録済みの値（出どころつき。omc を動かさなくても読める）:

    | 値 | 最大差 V | 出どころ |
    | --- | --- | --- |
    | Python の陽 Euler（dt = 0.02 s） | {base['euler']['0.02']['err']} | `fig_numerics.euler_error`（いま計算） |
    | CI の OpenModelica 1.27.2 | {fig.RECORDED[0][0]} | `{fig.RECORDED[0][1]}`（run {fig.RECORDED[0][2]}） |

    CI のログの印字は dassl・許容誤差 1e-6（run 48304977822）。判定は CI の `src/Modelica/verify_results.py` と同じ 1e-4 V 以内。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    run_omc = mo.ui.run_button(label="omc で RC を実行する")
    mo.hstack([run_omc, mo.md("omc あり" if common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(common, fig, mo, run_omc):
    import math as _math

    mo.stop(not (run_omc.value or common.STRICT))
    assert common.omc_path() or not common.STRICT, "STRICT なのに omc が無い"
    mo.stop(common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録済みの値を読む。"))
    _res = common.run_modelica("RC", 5)
    _err = max(abs(_v - (1.0 - _math.exp(-_t))) for _t, _v in zip(_res["time"], _res["v"]))
    _ok = _err <= 1e-4
    assert _ok or not common.STRICT, f"omc の RC が解析解と {_err:.3g} V 違う（基準 1e-4 V）"
    mo.md(f"""
    **実行した（この機械の omc）**: 解析解との最大差 {_err:.3g} V（基準 1e-4 V）。Python の Euler（dt = 0.02 s）は {fig.euler_error(0.02):.3g} V。
    {'基準内だった。' if _ok else '基準を超えた。版・出力の刻み・許容誤差を疑う。'}

    教材の数値の根拠にはしない。根拠は上の記録済みの値と CI。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 05](../../book/exercises/05.md): 手計算の Euler / 刻みと誤差 / 誤差の導出 / 安定の限界 / 剛性と陰解法 / 誤りの指摘 / 発展（DAE の簡約）。

    「安定の限界」は、上の 2 つ目のスライダーで 1.5 ms と 3 ms にして答えを確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
