import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章が数えるモデル（RC・SpringMass・HeatCapacity・RoomControl・RCComponents）は、05 章と 08 章のノートが omc で実行し、CI の記録と照合している。ここで同じモデルを同じ値で二重に照合しない。このノートは package.mo を読んで宣言と方程式を数えるだけ。数えた値と OpenModelica の印字は CI の run 46891730483


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import model_counts as mc

    return common, mc, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 03 Modelicaの文法と方程式

    本文: [03 Modelicaの文法と方程式](../../book/chapters/03-language.md)。演習: [演習 03](../../book/exercises/03.md)。

    学習目標

    - クラスの種類と変数の接頭辞を、`package.mo` の宣言から読み分けられる。
    - `equation` と `algorithm`、`start` と `fixed` の違いを説明できる。
    - model の未知数と方程式を数え、同数であることを確かめられる。
    """)
    return


@app.cell(hide_code=True)
def _(mc):
    # 数えるのは src/Modelica/model_counts.py。package.mo を読むだけで、書き換えない
    counts = mc.count_package()
    # CI の checkModel の印字（run 46891730483、openmodelica ジョブのログ）。リポジトリ内の記録ではなく、ログからの転記
    ci_print = {"RC": (1, 1), "SpringMass": (2, 2), "HeatCapacity": (1, 1), "RoomControl": (2, 2), "RCComponents": (23, 23)}
    return ci_print, counts


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    宣言した変数のうち、`parameter` 以外は未知数。`equation` の式は方程式。

    **未知数と方程式の数は、同じでなければならない。1 本足りなければ、どう数えれば気づけるか。**
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: クラスの種類と接頭辞

    | 種類 | 役割 |
    | --- | --- |
    | model | 方程式でふるまいを書く（`RC`） |
    | block | 入力と出力の向きを決めた model |
    | connector | 接続の端子（`Pin`） |
    | package | 名前の入れ物（`ModelicaLearningJP`） |
    | function | `algorithm` で値を返す |
    | record | 値の束 |
    | type | 型の別名（`SI.Temperature`） |

    `parameter` は初期化で値が決まり、実行中は変わらない。接頭辞の無い `Real` は時間で変わる未知数。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 3: equation と algorithm

    - `equation`: 順序のない、同時に成り立つ関係。`C*der(v)=(V-v)/R;` は代入ではない。
    - `algorithm`: `:=` の代入を書いた順に実行する。
    - model の中の `y=twice(x);` は 1 本の方程式で、`twice` の中の代入は数えない（説明用で実行していない）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 4: 初期値

    `Real v(unit="V", start=0, fixed=true)` は、`fixed=true` で `start` が初期条件になる。

    `der` を付けた変数（状態）の数だけ初期条件が要る。`RC` は 1、`SpringMass` は 2。足りないと OpenModelica は警告を出して `start` の値を使い、多すぎて食い違うと初期化が失敗する。
    """)
    return


@app.cell(hide_code=True)
def _(counts, mo):
    _rows = "\n".join(
        f"    | {_n} | {', '.join(counts[_n]['unknowns'])} | {len(counts[_n]['unknowns'])} | {counts[_n]['equations']} | {counts[_n]['initial_conditions']} |"
        for _n in ("RC", "SpringMass", "HeatCapacity", "RoomControl")
    )
    mo.md(f"""
    ## スライド 5: 数える（4 つのモデル）

    | モデル | 未知数 | 数 | 方程式の数 | 初期条件の数 |
    | --- | --- | --- | --- | --- |
{_rows}

    4 つとも未知数と方程式が同数。`package.mo` から正規表現で数えた値（手元で実行、Python）。
    """)
    return


@app.cell(hide_code=True)
def _(counts, mo):
    _c = counts["RCComponents"]
    mo.md(f"""
    ## スライド 6: connect が足す式

    `RCComponents` は `connect` だけで、接続集合の大きさは {_c['connection_sets']}。大きさ k の集合は k 本の式を足すので、{' + '.join(str(_k) for _k in _c['connection_sets'])} = **{_c['connection_equations']} 本**（電位の等号と `flow` の和）。

    OpenModelica が全体で数えるのは 23 の式と 23 の変数（CI の印字）。残りの内訳（部品 16 本、接続 7 本）は 04 章。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    数え方の規則、単位の確認、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [03 Modelicaの文法と方程式](../../book/chapters/03-language.md)
    - 図解（宣言・equation・connect と数の対応）: [ch03-declaration-equation-count.html](../../book/figures/explainers/ch03-declaration-equation-count.html)
    - 数えたコード: `src/Modelica/model_counts.py`。数えたモデル: `src/Modelica/ModelicaLearningJP/package.mo`
    - 同じモデルの時間応答（Euler・解析解・CI の記録）: `src/Python/figures/fig_numerics.py`（05・08 章）

    手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n図解の HTML（`book/figures/explainers/ch03-declaration-equation-count.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch03-declaration-equation-count-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch03-declaration-equation-count"), height="640px"),
        mo.Html((common.ROOT / "book/figures/explainers/ch03-declaration-equation-count-diagram.svg").read_text(encoding="utf-8")),
    ])
    return


@app.cell(hide_code=True)
def _(counts, mo):
    model_pick = mo.ui.dropdown(options=list(counts), value="SpringMass", label="モデルを選ぶ")
    mo.vstack([mo.md("## 対話: モデルを選んで、宣言と方程式を数える\n\n`package.mo` の 8 つの model から選ぶ。自分の変数と式を持つ model は未知数と方程式の数が、部品をつなぐ model は接続の式の数が出る。"), model_pick])
    return (model_pick,)


@app.cell(hide_code=True)
def _(ci_print, counts, mo, model_pick):
    _name = model_pick.value
    _c = counts[_name]
    _own = bool(_c["unknowns"] or _c["equations"])
    _ci = ci_print.get(_name)
    _ci_line = f"{_ci[0]} の式と {_ci[1]} の変数（CI、run 46891730483）" if _ci else "この章では引いていない"
    # 字下げに頼らない（marimo はセルの字下げを変えて読み込むので、f-string の中の字下げは当てにならない。S101）
    _stmts = "\n".join(f"- `{_s}`" for _s in _c["statements"]) or "- （なし）"
    if _own:
        _verdict = "同数" if len(_c["unknowns"]) == _c["equations"] else "**数が合わない**"
        _head = "\n".join([
            "| | |",
            "| --- | --- |",
            f"| parameter（既知。数えない） | {', '.join(_c['parameters']) or '（なし）'} |",
            f"| 未知数 | {', '.join(_c['unknowns'])}（{len(_c['unknowns'])}） |",
            f"| 方程式 | {_c['equations']} |",
            f"| 判定 | {_verdict} |",
            f"| 状態（`der` を付けた変数） | {', '.join(_c['states']) or '（なし）'}、`fixed=true` は {_c['initial_conditions']} |",
        ])
    else:
        _head = f"自分の変数と式は無い（MSL の部品を `connect` でつなぐ model）。接続集合の大きさは {_c['connection_sets']}、足される式は {_c['connection_equations']} 本。"
    mo.md("\n".join([
        f"### {_name}",
        "",
        _head,
        "",
        f"OpenModelica の印字: {_ci_line}",
        "",
        "宣言と式の一覧（`connect` は端子のつなぎ方）:",
        "",
        _stmts,
        "",
        "結果の区分: 数えたのは Python の正規表現（手元で実行）で、OpenModelica の結果ではない。配列・`for`・`if` 方程式は数えられない。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に固有の実行できるモデルは無い

    この章が数える `RC`・`SpringMass`・`HeatCapacity`・`RoomControl`・`RCComponents` は、CI の `openmodelica` ジョブが `package.mo` から実行して値を記録している。05 章のノート（`src/marimo/ch05_euler_stability.py`）が `RC` を、08 章のノート（`src/marimo/ch08_spring_heat_balance.py`）が `SpringMass` と `HeatCapacity` を、ボタンを押したときに omc で実行して CI の記録と照合する。

    ここで同じモデルを同じ値でもう一度照合しても新しい確認にならないので、ボタンも omc のセルも置かない。この章で OpenModelica に頼る数は、checkModel が印字する式と変数の数（CI、run 46891730483）だけで、上の対話に並べた。手元で見るには、本文の「実行」の 3 本目（`omc` で、同じフォルダの check のスクリプトを動かす）を使う。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 03](../../book/exercises/03.md): 単位 / 数える / 接続の式 / 初期条件 / 誤りの指摘 / 発展（equation と algorithm）。

    「数える」「初期条件」は、上の対話で SpringMass の未知数と状態を見ながら考えられる。
    """)
    return


if __name__ == "__main__":
    app.run()
