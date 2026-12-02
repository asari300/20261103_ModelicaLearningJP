import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、OpenFOAM（Foundation 12）の solid-slab の格子と刻みの収束の CI の記録と、0D との受け渡しの約束で、実行できる Modelica のモデルは無い。OpenFOAM も preCICE もこのノートでは動かさない（手元に入れていない。ADR-0002・0004）


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_recorded_convergence as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 26 OpenFOAMと熱境界

    本文: [26 OpenFOAMと熱境界](../../book/chapters/26-openfoam.md)。演習: [演習 26](../../book/exercises/26-openfoam.md)。

    学習目標

    - solid-slab のケースの辞書が何を決めるか説明できる。
    - 格子と刻みを細かくした誤差の記録から、収束の次数を求められる。
    - 壁の熱流束を 0D に渡す符号と時刻の約束を、数値で示せる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_recorded_convergence.py）。CI の記録を読み、解析解と 1 次元モデルは check.py の関数。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    3 次元の CFD と 0 次元の部屋を、壁でつなぐ。**CFD の格子と刻みを細かくすると、誤差は決まった次数で減るか。0D には何をどの符号で渡すか。**

    OpenFOAM は手元に入れていない。実 CFD の値はすべて GitHub Actions の記録（run の ID つき）を読むだけで、このノートは OpenFOAM も preCICE も動かさない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: ケースと解析解

    長さ 1 m のアルミ相当の板（k = 200、ρ = 2700、c = 900）。hot 面 310 K、cold 面 300 K、初期 300 K。`0/`（初期値と境界）、`constant/`（物性とメッシュ）、`system/`（`controlDict`・`fvSchemes`・`fvSolution`）に分かれる。

    - 温度拡散率 α = {base["profile"]["alpha"]} m²/s。100 s の拡散の長さは {base["profile"]["length"]} m で、20 セルの幅 0.05 m の {base["profile"]["cells_in_length"]} 倍。
    - 定常は T = 310 - 10 x、熱流は {base["profile"]["q_steady"]} W。100 s は過渡。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _s, _t = base["space"], base["time"]
    mo.md(f"""
    ## スライド 3: 格子を細かくする（CI の記録）

    刻み 0.0125 s で 20・40・80 セル（幅 {_s["h"][0]}・{_s["h"][1]}・{_s["h"][2]} m）の最大誤差は {_s["err"][0]}・{_s["err"][1]}・{_s["err"][2]} K（run 42460522590）。比は {_s["ratio"][0]}・{_s["ratio"][1]}、次数は {_s["order"][0]}・{_s["order"][1]} で 2 次。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _t = base["time"]
    mo.md(f"""
    ## スライド 4: 刻みを細かくする（CI の記録）

    40 セルで刻み 1・0.5・0.25・0.125 s の隣り合う解の最大差は {_t["diff"][0]}・{_t["diff"][1]}・{_t["diff"][2]} K。比は {_t["ratio"][0]}・{_t["ratio"][1]}、次数は {_t["order"][0]} で 1 次（陰的 Euler）。

    解析解との差で見ないのは、空間の誤差が混ざるから。Python の 1 次元モデル（`check.py` の `fv_1d`）は記録と最大 {base["py_max_diff"]} K で一致した。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _e = base["exchange"]
    mo.md(f"""
    ## スライド 5: 0D との受け渡し

    cold 面の `T` に 0D の温度を書き、`foamRun` を進め、`wallHeatFlux` を読む。`wallHeatFlux` は CFD 内向きが正で、`Q = Σ q_f A_f` が CFD に入る熱。0D へは -Q。時刻は区間の終了時刻 `time_s = (step + 1) Δt`。

    合成 fixture の例: q = [10, 20] W/m²、A = [2, 3] m² で CFD に {_e["q_in"]} W、0D は {_e["power_0d"]} W、5 s・100 J/K で {_e["energy_0d"]} J、300 K が {_e["t_after"]} K（実 CFD の出力ではない）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _c = base["coupling"]
    mo.md(f"""
    ## スライド 6: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | 格子と刻みの収束、0D との連成（0D は 302.793333 K、0D の受熱 {_c["gained_j"]} J は入熱の {_c["share"]} %） | CI で実行（既存の記録、run 42460522590） |
    | ケースのまま 100 s で解析解との差 0.1124 K | CI で実行（既存の記録、run 42458286935） |
    | 80 W の交換の例 | 合成 fixture |
    | 図、1 次元モデルとの照合 | 実行した（手元、Python の計算） |
    | 複数面のパッチの面の並び順、実機 | 未実行 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [26 OpenFOAMと熱境界](../../book/chapters/26-openfoam.md)
    - 図解（ケースの構成、受け渡し、収束の表）: [ch26-openfoam-exchange.html](../../book/figures/explainers/ch26-openfoam-exchange.html)
    - 図と数値の元: `src/Python/figures/fig_recorded_convergence.py`、`data/recorded-convergence/` の CSV

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n解析解の温度分布、格子の収束、刻みの収束（`data/recorded-convergence/`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/recorded-convergence/profile.svg").read_text(encoding="utf-8")),
        mo.Html((common.ROOT / "data/recorded-convergence/convergence_space.svg").read_text(encoding="utf-8")),
        mo.Html((common.ROOT / "data/recorded-convergence/convergence_time.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch26-openfoam-exchange.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch26-openfoam-exchange-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch26-openfoam-exchange"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    cells = mo.ui.dropdown(options={"20 セル": 20, "40 セル": 40, "80 セル": 80}, value="80 セル", label="格子")
    step = mo.ui.dropdown(options={"1 s": 1.0, "0.5 s": 0.5, "0.25 s": 0.25}, value="0.5 s", label="刻み")
    mo.vstack([
        mo.md("## 対話 1: 格子と刻みを選ぶ\n\nCI の記録の誤差と、期待される次数の線（20 セルと刻み 1 s を起点にした 2 次・1 次）の値を比べる。記録を読むだけで、OpenFOAM は動かさない。"),
        mo.hstack([cells, step], justify="start"),
    ])
    return cells, step


@app.cell(hide_code=True)
def _(cells, fig, mo, step):
    _err = dict(fig.SPACE)[cells.value]
    _n0, _e0 = fig.SPACE[0]
    _expect = _e0 * (_n0 / cells.value) ** 2
    _dt0, _d0 = fig.TIME[0]
    _d = dict(fig.TIME)[step.value]
    _expect_t = _d0 * step.value / _dt0
    mo.md(f"""
    | 軸 | 選んだ値 | 記録の誤差 K | 次数の線 K | 記録 / 線 |
    | --- | --- | --- | --- | --- |
    | 格子（刻み 0.0125 s） | {cells.value} セル（幅 {fig.L / cells.value:g} m） | {_err:g} | {_expect:.4g}（2 次） | {_err / _expect:.3f} |
    | 刻み（40 セル。隣の解との差） | {step.value:g} s | {_d:g} | {_expect_t:.4g}（1 次） | {_d / _expect_t:.3f} |

    起点（20 セル、刻み 1 s）では比が 1.000 になる。記録が線からわずかにずれる原因は【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    time_s = mo.ui.dropdown(options={"100 s": 100.0, "1000 s": 1000.0, "20000 s": 20000.0}, value="100 s", label="時刻")
    mo.vstack([
        mo.md("## 対話 2: 解析解の温度分布\n\n`check.py` の解析解（級数）で、時刻を選ぶと板の中の温度が出る。100 s は hot 面の近くだけが温まり、20000 s は直線の定常。"),
        time_s,
    ])
    return (time_s,)


@app.cell(hide_code=True)
def _(fig, mo, time_s):
    _slab = fig._slab()
    _rows = "\n".join(
        f"    | {_x:g} | {_slab.exact(_x, time_s.value):.4f} | {_slab.T_HOT - 10 * _x:.4f} |" for _x in (0.0125, 0.05, 0.1, 0.25, 0.5, 0.9)
    )
    mo.md(f"""
    | x m | t = {time_s.value:g} s の温度 K | 定常 310 - 10 x の温度 K |
    | --- | --- | --- |
    {_rows.strip()}

    20 セルの 1 セル目の中心は x = 0.025 m、幅は 0.05 m。100 s の曲線は、最初の数セルだけで大きく変わる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、OpenFOAM の solid-slab の収束の CI の記録と、0D との受け渡しの約束で、実行できる Modelica のモデルは無い。熱の 0D の部屋の Modelica は 10 章のノートで、ボタンを押したときだけ `omc` が動く。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。OpenFOAM（Foundation 12）の実行は CI の `openfoam` ジョブだけで、手元では動かさない。複数面のパッチの面の並び順と実機は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 26](../../book/exercises/26-openfoam.md): 受け渡しの符号 / 収束の次数 / なぜ解どうしの差か / 結果の区分 / 記録との照合 / 発展（連成のエネルギー）。

    「収束の次数」は対話 1、「記録との照合」は図のモジュールの CSV で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
