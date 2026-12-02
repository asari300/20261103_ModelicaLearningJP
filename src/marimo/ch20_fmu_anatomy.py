import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、C 製の熱 FMU の xml と ZIP の構成を読むことと、Model Exchange・Co-Simulation の呼び出しの違いで、実行できる Modelica のモデルは無い。FMU は作らず、動かさない（FMPy はこのノートの依存に無い）。FMU の実行は CI の記録で、このノートでは動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_fmu_anatomy as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 20 FMIとFMUの中身：modelDescription.xml の読み方と、Model Exchange・Co-Simulation の違い

    本文: [20 FMIとFMUの中身](../../book/chapters/20-fmi.md)。演習: [演習 20](../../book/exercises/20-fmi.md)。

    学習目標

    - FMU の ZIP と `modelDescription.xml` から、変数の役割・単位・能力を読み取れる。
    - Model Exchange と Co-Simulation で、積分する側と 1 刻みの呼び出しが違うことを説明できる。
    - FMI 2 と FMI 3 の違いのうち、読み方に効くものを挙げられる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_fmu_anatomy.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    _root, _cs, _units, variables, _outputs, zip_files = fig.parse()
    return base, base_files, variables, zip_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    FMU は 1 つの ZIP。中の `modelDescription.xml` を読むと、何が入力で、何が出力で、何ができる FMU かが分かる。**では、時間を進めるのは誰か。**

    読むのは C 製の熱 FMU のソース（xml と `build.py`）だけで、FMU は作らず、動かさない。実機にも接続しない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo, zip_files):
    _files = "\n".join(f"    - `{f}`" for f in zip_files)
    mo.md(f"""
    ## スライド 2: ZIP の中身

    仕様（FMI 2.0.5）の最上位は {base["zip_total"]} 項目で、必須は `modelDescription.xml` の {base["zip_required"]} つ。この FMU が置くのは {base["zip_present"]} 項目、{base["zip_files"]} ファイル。

    {_files.strip()}

    `linux64` は FMI 2.0 の名前で、FMI 3.0 では `x86_64-linux`。別の OS・CPU では使えない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: 変数と単位

    変数は {base["n_variables"]} 個。入力 {base["n_input"]}、出力 {base["n_output"]}、パラメータ {base["n_parameter"]}。単位は {base["n_units"]} つで、`BaseUnit` の指数で式の各項が W であることを確かめられる。

    `C/G` は J/K を W/K で割って s。start の値（{base["c_start"]} と {base["g_start"]}）で {base["tau_s"]} s。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 能力の宣言

    `CoSimulation` 要素の任意の属性 {base["flags_total"]} 個のうち、宣言は {base["flags_declared"]} つ（`canHandleVariableCommunicationStepSize`）、既定のままは {base["flags_default"]} 個。その中に `canGetAndSetFMUstate` があり、状態の保存と復元はできない。

    出力 `T` の `dependencies` は空で、同じ通信点の入力には直接依存しない。25 章の代数ループが起きない形。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 5: ME と CS

    - **Model Exchange**: FMU が導関数を差し出し、積分は使う側のソルバ。疑似コードの 1 刻みは {base["me_calls"]} 回の呼び出し。
    - **Co-Simulation**: FMU がソルバを持ち、使う側は `fmi2DoStep` で進める。1 つの FMU に {base["cs_calls"]} 回。
    - {base["me_calls"]} は前進 Euler・イベント無しの例の値で、ソルバが変われば変わる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | xml の変数・単位・能力、ZIP の 3 ファイル、呼び出し数 | 実行した（手元、ソースの読み取り）。FMU は作っていない |
    | 公式 Feedthrough FMU の Rust からの実行、熱 FMU の試験、OpenModelica の FMU | CI で実行（既存の記録。本文の表） |
    | FMI 3.0 の FMU、ME の FMU | 未実行 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出（単位の確認）、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [20 FMIとFMUの中身](../../book/chapters/20-fmi.md)
    - 図解（ME と CS のソルバの場所、ZIP の中身、変数の表）: [ch20-fmu-anatomy.html](../../book/figures/explainers/ch20-fmu-anatomy.html)
    - 図と数値の元: `src/Python/figures/fig_fmu_anatomy.py`、`data/fmu-anatomy/variables.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\nZIP の中身（`data/fmu-anatomy/fmu_zip_tree.svg`。本文と同じファイル）と、1 刻みの呼び出し（`data/fmu-anatomy/call_order.svg`）。"),
        mo.Html((common.ROOT / "data/fmu-anatomy/fmu_zip_tree.svg").read_text(encoding="utf-8")),
        mo.Html((common.ROOT / "data/fmu-anatomy/call_order.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch20-fmu-anatomy.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch20-fmu-anatomy-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch20-fmu-anatomy"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    causality = mo.ui.dropdown(
        options={"すべて": "", "input": "input", "output": "output", "parameter": "parameter"},
        value="すべて", label="causality（役割）",
    )
    mo.vstack([
        mo.md("## 対話 1: 変数の表を役割で絞る\n\n`modelDescription.xml` の `ScalarVariable` を、`causality` で絞る。`initial` は入力には書けない。"),
        causality,
    ])
    return (causality,)


@app.cell(hide_code=True)
def _(causality, mo, variables):
    _rows = [v for v in variables if not causality.value or v["causality"] == causality.value]
    _body = "\n".join(
        f"    | {v['name']} | {v['vr']} | {v['causality']} | {v['variability']} | {v['initial'] or '（無し）'} | {v['unit']} | {v['start']:g} |"
        for v in _rows
    )
    mo.md(f"""
    | 名前 | valueReference | causality | variability | initial | 単位 | start |
    | --- | --- | --- | --- | --- | --- | --- |
    {_body.strip()}

    {len(_rows)} 個。全体は {len(variables)} 個で、`valueReference` は 0 から {len(variables) - 1}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    kind = mo.ui.radio(
        options={"Model Exchange": "me", "Co-Simulation": "cs"}, value="Model Exchange", label="インターフェース",
    )
    mo.vstack([
        mo.md("## 対話 2: ME と CS を切り替える\n\nFMI 2.0.5 の疑似コード（前進 Euler、イベント無し）の 1 刻みの呼び出しを、順に並べる。"),
        kind,
    ])
    return (kind,)


@app.cell(hide_code=True)
def _(fig, kind, mo):
    _calls = fig.ME_STEP if kind.value == "me" else fig.CS_STEP
    _who = "使う側のソルバが x = x + h*der を計算する（呼び出しではない）" if kind.value == "me" else "FMU の中のソルバが通信刻みの間を積分する（fmi2DoStep の中）"
    _list = "\n".join(f"    {i}. `{c}`" for i, c in enumerate(_calls, 1))
    mo.md(f"""
    {_list.strip()}

    1 刻みで {len(_calls)} 回。{_who}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、C 製の熱 FMU の `modelDescription.xml` と ZIP の構成、ME・CS の呼び出しの違いで、実行できる Modelica のモデルは無い。熱 FMU の元の式（`C*der(T) = G*(TEnv - T) + Q`）を持つ Modelica のモデルは `ThermalPlant` で、CI の `openmodelica` ジョブが FMU に書き出す。このノートでは動かさない。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。FMU の実行（公式 Feedthrough FMU、熱 FMU、OpenModelica の FMU）は CI の記録（本文の表）で、手元では動かしていない。FMI 3.0 の FMU は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 20](../../book/exercises/20-fmi.md): 変数の内訳 / 単位と時定数 / 能力の宣言 / 1 刻みの呼び出し / 結果の区分 / 誤り探し / 発展（直接の依存）。

    「変数の内訳」は対話 1、「1 刻みの呼び出し」は対話 2 で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
