import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、FMU を Python から動かす手順と、記録した入力・出力の読み方で、実行できる Modelica のモデルは無い。FMU の実行（FMPy）は CI の記録で、このノートでは動かさない。依存に FMPy は無く、ソケットも開かない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_fmu_io as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 22 PythonによるFMU実行：modelDescriptionを読み、入力を書いて doStep を呼ぶ

    本文: [22 PythonによるFMU実行](../../book/chapters/22-python-fmu.md)。演習: [演習 22](../../book/exercises/22-python-fmu.md)。

    学習目標

    - `modelDescription.xml` から、変数の役割（入力・出力・パラメータ）と `start` を読み取れる。
    - 生成から終了までの呼び出し順と、`fmi2DoStep` を刻みごとに呼ぶ流れを説明できる。
    - 入力の書き忘れと、出力が 1 刻み遅れる現象を、記録の数値で説明できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_fmu_io.py）の計算。XML と記録の CSV を読むだけで、FMU は動かさない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    FMU を Python から動かすとき、**誰が時間を進め、誰が入力を書くのか。書き忘れた入力はどうなるのか。**

    このノートは記録を読む。FMU も FMPy も動かさず、実設備にも接続しない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 5 段

    1. `modelDescription.xml` を読む。
    2. `instantiate` で作り、C・G・初期値を `setReal` する。
    3. `setupExperiment`、`enterInitializationMode`、`exitInitializationMode` で初期化する。
    4. 刻みごとに、入力を `setReal`、`doStep(t, h)`、出力を `getReal`。ここだけが時間を進める。
    5. `terminate`、`freeInstance`。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: XML の役割と start

    C 製の熱 FMU の `modelDescription.xml`（標準ライブラリで読んだ）。

    | 変数 | 役割 | 単位 | `start` |
    | --- | --- | --- | --- |
    | TEnv | input | K | {base["start_tenv"]} |
    | Q | input | W | {base["start_q"]} |
    | T | output | K | {base["start_tenv"]} |
    | C | parameter（fixed） | J/K | {base["start_c"]} |
    | G | parameter（fixed） | W/K | {base["start_g"]} |

    `input` に書かなければ、FMU は `start` を使う。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 出力は 1 刻み遅れる

    公式の Feedthrough FMU は入力をそのまま返す。入力 u(t) = t を FMPy が刻み {base["h"]} s で {base["steps"]} 回 `doStep` し、{base["rows"]} 行を記録した。

    FMPy は時刻 t の入力を設定して次の通信点に進み、そこで出力を記録するので、y(t + h) = u(t)。t = 0.008 s の出力は {base["y_0008"]}、終点 t = {base["t_last"]} s は {base["y_last"]}。入力との最大の差は {base["lag"]}（1 刻み分）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 5: 書き忘れ

    定常の室温 `(G TEnv + K Tset)/(G + K)`（G = 10 W/K、K = 50 W/K、Tset = 298.15 K）は、TEnv = 293.15 K で {base["right"]} K、0 K で {base["wrong"]} K。差は {base["gap"]} K。

    記録（preCICE、S018）の、TEnv を書かなかった run は 248.458 K で終わった。Q の書き忘れは、start の 0 W で {base["t_unwritten"]} K（100 W なら {base["t_written"]} K）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | 図、XML の読み、呼び出し順の確認 | 実行した（手元、Python の標準ライブラリ。FMU は動かさない） |
    | Feedthrough と C 製の熱 FMU、Modelica 由来の FMU | CI で実行（既存の記録。`fmi` と `openmodelica` ジョブ、run 46887221268） |
    | 手元での FMU の実行、実機 | 未実行 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出ではなく手順の章なので、数値例と誤りは本文にある。ここでは繰り返さない。

    - 本文: [22 PythonによるFMU実行](../../book/chapters/22-python-fmu.md)
    - 図解（5 段、役割の表、遅れと書き忘れ）: [ch22-fmu-call-flow.html](../../book/figures/explainers/ch22-fmu-call-flow.html)
    - 図と数値の元: `src/Python/figures/fig_fmu_io.py`、`data/fmu-io/fmu_io_delay.csv`、記録の `data/fmi/feedthrough_result.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\nFeedthrough FMU の入力と出力（`data/fmu-io/fmu_io_delay.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/fmu-io/fmu_io_delay.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch22-fmu-call-flow.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch22-fmu-call-flow-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch22-fmu-call-flow"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    shown = mo.ui.slider(3, 11, step=1, value=6, label="見る行数（記録の先頭から。刻みは 0.004 s）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 記録の先頭を読む\n\n`data/fmu-io/fmu_io_delay.csv`（`data/fmi/` の記録の先頭 11 行）を読む。出力 y は、1 行前の入力と同じ。"),
        shown,
    ])
    return (shown,)


@app.cell(hide_code=True)
def _(common, mo, shown):
    import csv as _csv

    with (common.ROOT / "data/fmu-io/fmu_io_delay.csv").open(newline="") as _f:
        _rows = list(_csv.DictReader(_f))[: int(shown.value)]
    _lines = "\n".join(
        f"    | {r['time_s']} | {r['input_u']} | {r['output_y']} | {r['input_at_previous_point']} |" for r in _rows
    )
    mo.md(f"""
    | 時刻 s | 入力 u(t) | 出力 y | 1 行前の入力 |
    | --- | --- | --- | --- |
    {_lines.strip()}

    出力の列は、最初の行を除いて「1 行前の入力」の列と同じ。FMPy が入力を刻みの始めの値で保持するため。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    q_written = mo.ui.slider(0, 200, step=10, value=100, label="意図した Q（W）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: Q を書き忘れる\n\nC 製の熱 FMU（C = 1000 J/K、G = 10 W/K）。TEnv は 293.15 K を書き、Q を書き忘れると start の 0 W が使われる。十分に時間が経った室温は `TEnv + Q/G`。"),
        q_written,
    ])
    return (q_written,)


@app.cell(hide_code=True)
def _(base, mo, q_written):
    _t_env = float(base["start_tenv"])
    _g = float(base["start_g"])
    _intended = _t_env + float(q_written.value) / _g
    _forgot = _t_env + float(base["start_q"]) / _g
    mo.md(f"""
    意図した Q = {q_written.value} W なら {_intended:.2f} K。書き忘れると {_forgot:.2f} K で、**{_intended - _forgot:.0f} K 低い**。

    Q = 100 W のとき 10 K。FMPy は、信号表に無い入力に `missing input` の警告を出すが止めない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、FMU を Python から動かす手順と、記録した入力・出力の読み方（標準ライブラリで XML と CSV を読む計算）で、実行できる Modelica のモデルは無い。FMU の元の `ThermalPlant` は 21 章。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。FMU の実行は CI の `fmi` と `openmodelica` ジョブの記録で、このノートでは動かさない。手元での FMPy の実行、信頼できない FMU、実機は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 22](../../book/exercises/22-python-fmu.md): 1 刻みの遅れ / start を読む / TEnv の書き忘れ / 呼び出しの順序 / 入力時刻の検査 / 高水準と低水準 / 結果の区分 / 発展（単位）。

    「1 刻みの遅れ」は対話 1、「start を読む」の (b) は対話 2 で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
