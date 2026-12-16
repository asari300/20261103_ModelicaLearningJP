import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、Rumoca v0.10.4 が Decay.mo を解いた CI の記録で、omc で動かして照合する記録は無い（Decay は OpenModelica の CI の 8 モデルに無い）。Rumoca はこのノートでは動かさない（手元の実行は掘り下げ L3-4 にある）


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_recorded_convergence as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 27 Rumoca：Rust 製のコンパイラで Decay を解く

    本文: [27 Rumoca](../../book/chapters/27-rumoca.md)。演習: [演習 27](../../book/exercises/27-rumoca.md)。

    学習目標

    - Rumoca が `.mo` から何を出すか（solve IR とシミュレーション結果）を、段ごとに言える。
    - CI の記録の x(10) を解析解 exp(-1) と比べ、差を数で示せる。
    - 「コンパイルが通った」と「数値が合った」を別の確認として書き分けられる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_recorded_convergence.py）。Rumoca の値は CI のログの行で、ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    `der(x) = -k*x`、k = 0.1 1/s、x(0) = 1 の Decay.mo を Rumoca に渡すと、何が出て、何と比べて合っていると言えるか。

    Rumoca の手元の実行は掘り下げ L3-4 にある。このノートの値はすべて GitHub Actions の `rumoca` ジョブの記録（run 42466555449）を読むだけで、このノートは Rumoca を動かさない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _r = base["rumoca"]
    mo.md(f"""
    ## スライド 2: 解析解

    解は `x = exp(-k t)`（k = {_r["k"]} 1/s、時定数 10 s）。t = 10 s は exp(-1) = {_r["exact10"]}。未知数は x の 1 つ、方程式も 1 本（03 章の数え方）で、solve IR の状態 1・パラメータ 1 と合う。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _r = base["rumoca"]
    mo.md(f"""
    ## スライド 3: Rumoca の記録

    `--t-end 10 --dt 0.1`、許容差は既定で {_r["points"]} 点。t = 10 s の x は {_r["x10"]}、差は {_r["diff10"]}。全点の最大差は 1.94e-7（基準は 1e-4）。ログの 4 行の差は 0.1 s で {_r["diff01"]}、9.9 s で {_r["diff99"]}。最大の時刻は記録に無い【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _r = base["rumoca"]
    mo.md(f"""
    ## スライド 4: 陽 Euler を物差しにする

    刻み 0.1 s の陽 Euler は g = {_r["gain"]}、10 s に {_r["euler10"]}、誤差 {_r["euler_err"]}。Rumoca の最大差の約 {_r["euler_ratio"]} 倍で、CI の結果は刻み 0.1 s の陽 Euler ではない。既定は `auto`（BDF か rk-like）で許容誤差の既定は 1e-6（公式 docs とソース）。CI の Decay は BDF と推定する。手元の v0.10.4（CI と同じ実行体、2026-12-16、掘り下げ L3-4）では、`auto` が 4 モデルすべてで `bdf` と同じ出力で、最大差 1.94e-7 は `auto`・`bdf` と一致し、rk-like の 5.015e-07 と違った。CI の実行が使った方法の表示は見ていない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: OpenModelica との違い

    | | OpenModelica 1.27.2 | Rumoca v0.10.4 |
    | --- | --- | --- |
    | 入力 | 教材の 8 モデル | Decay.mo の 1 モデル |
    | 出力 | checkModel、simulate、FMU | solve IR、CSV |
    | 比べた相手 | 解析解、方程式版、FMU | 解析解 |

    同じ Decay を OpenModelica では動かしていない。MSL、構文の範囲、FMU の書き出しは未確認。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | x(10)、最大差 1.94e-7、状態 1・パラメータ 1 | CI で実行（既存の記録、run 42466555449） |
    | 図、陽 Euler の線 | 実行した（手元、Python の計算） |
    | README の開発状態とライセンス | 読んだだけ |
    | MSL、FMU の書き出し、v0.11.1、OpenModelica との比較 | 未実行 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [27 Rumoca](../../book/chapters/27-rumoca.md)
    - 図解（コマンドと確認、比べた値、結果の区分）: [ch27-rumoca-decay.html](../../book/figures/explainers/ch27-rumoca-decay.html)
    - 図と数値の元: `src/Python/figures/fig_recorded_convergence.py`、`data/recorded-convergence/rumoca_decay.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n解析解との差の常用対数（`data/recorded-convergence/rumoca_decay.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/recorded-convergence/rumoca_decay.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch27-rumoca-decay.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch27-rumoca-decay-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch27-rumoca-decay"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(fig, mo):
    time_s = mo.ui.dropdown(options={f"{t:g} s": t for t, _ in fig.RUMOCA_LOG_ROWS if t > 0}, value="10 s", label="ログの行の時刻")
    tol = mo.ui.dropdown(options={"1e-4（verify_decay.py の基準）": 1e-4, "1e-6": 1e-6, "1e-7": 1e-7, "1e-8": 1e-8}, value="1e-4（verify_decay.py の基準）", label="許容差")
    mo.vstack([
        mo.md("## 対話: 時刻と許容差を選ぶ\n\nCI のログに残った 4 行の x を解析解 `exp(-k t)` と比べ、選んだ許容差を満たすかを見る。陽 Euler（刻み 0.1 s、Python）の列は物差し。記録を読むだけで、Rumoca は動かさない。"),
        mo.hstack([time_s, tol], justify="start"),
    ])
    return time_s, tol


@app.cell(hide_code=True)
def _(fig, mo, time_s, tol):
    import math as _math

    _k = fig._verify_decay().k_from_model()
    _x = dict(fig.RUMOCA_LOG_ROWS)[time_s.value]
    _exact = _math.exp(-_k * time_s.value)
    _err = abs(_x - _exact)
    _n = round(time_s.value / fig.RUMOCA_DT)
    _eu = (1.0 - _k * fig.RUMOCA_DT) ** _n
    _eu_err = abs(_eu - _exact)
    _ok = lambda e: "満たす" if e < tol.value else "満たさない"
    mo.md(f"""
    | | x | 解析解との差 | 許容差 {tol.value:g} |
    | --- | --- | --- | --- |
    | Rumoca（CI のログの行） | {_x:.10g} | {_err:.3e} | {_ok(_err)} |
    | 陽 Euler（刻み 0.1 s、Python） | {_eu:.10g} | {_eu_err:.3e} | {_ok(_eu_err)} |

    解析解は {_exact:.10g}。全点の最大差は {fig.RUMOCA_MAX_ERROR:.3e}（記録）で、選んだ許容差は {_ok(fig.RUMOCA_MAX_ERROR)}。許容差 1e-6 までは 4 行とも満たし、1e-7 では 9.9 s と 10 s の行が落ちる（差が 1.9e-7 付近）。陽 Euler は 1e-4 で 0.1 s と 0.2 s の行だけ満たし、9.9 s と 10 s は 1.8e-3 で満たさない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、Rumoca v0.10.4 が Decay.mo を解いた CI の記録で、omc で動かして照合する記録は無い。Decay は OpenModelica の CI の 8 モデルに入っていない。Rumoca の実行は CI の `rumoca` ジョブで、このノートでは動かさない（手元の実行は掘り下げ L3-4）。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。同じ Decay の OpenModelica との比較、MSL などの大きなライブラリ、FMU の書き出し、v0.11.1 は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 27](../../book/exercises/27-rumoca.md): 解析解 / 記録との差 / 陽 Euler との比 / 結果の区分 / 確認の順序 / 発展（最大差の時刻）。

    「記録との差」と「陽 Euler との比」は対話、全体は図のモジュールの CSV で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
