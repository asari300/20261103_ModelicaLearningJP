import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章が引く FluidCircuit は CI の openmodelica ジョブが package.mo から checkModel と simulate を実行している。この章の数（model の数、replaceable・redeclare の数、extends の段数）は字面を数えるだけで、omc の出力に新しい数は無い。このノートは package.mo と package.order を読むだけ


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import model_counts as mc

    return common, mc, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 06 再利用できるモデルの設計

    本文: [06 再利用できるモデルの設計](../../book/chapters/06-design.md)。演習: [演習 06](../../book/exercises/06.md)。

    学習目標

    - `package.mo` と `package.order` から、パッケージの構成を読める。
    - `extends` の共有と、`replaceable`・`redeclare` の差し替えを区別できる。
    - `block` と、`input`・`output` を付けた model を使い分けられる。
    """)
    return


@app.cell(hide_code=True)
def _(mc):
    # package.mo と package.order を読むだけで、書き換えない。数えるのは src/Modelica/model_counts.py と、字面の語の数
    import re as _re

    _bodies = mc.models(mc.PACKAGE.read_text(encoding="utf-8"))
    order = mc.PACKAGE.with_name("package.order").read_text(encoding="utf-8").split()
    rows = []
    for _name, _body in _bodies.items():
        _c = mc.count_model(_body)
        rows.append({
            "name": _name,
            "own": bool(_c["unknowns"] or _c["equations"]),
            "parameters": len(_c["parameters"]),
            "connects": len(_c["connection_sets"]),
            "replaceable": len(_re.findall(r"\breplaceable\b", _body)),
            "redeclare": len(_re.findall(r"\bredeclare\b", _body)),
        })
    return order, rows


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    1 つの部品に 1 つの物理の関係を持たせ、似た部品は共有し、違う部分だけ差し替えたい。

    **このリポジトリの `package.mo` は、共有と差し替えのどの道具を使っているか。**
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: パッケージの構成

    - `package.mo`: package の本体。8 つの model を持つ。
    - `package.order`: 中のクラスを 1 行 1 名で並べる。`package.mo` の並びと同じ。
    - `within ;`: 最上位のクラスを表す、名前の無い within 節。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 3: 継承 extends と partial

    `extends` は基底クラスの要素を取り込む。`partial` は、そのクラスだけでは使えない基底の印。

    MSL の `StaticPipe` は `PartialStraightPipe` を、それは `PartialTwoPort` を `extends` する（2 段、MSL のソースを読んだだけ）。`package.mo` は `extends` を使わない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 4: 置換 replaceable と redeclare

    `replaceable` を付けた宣言は、`redeclare` で替えられる。`FluidCircuit` は `replaceable package Medium` を 1 つ持ち、3 つの部品へ `redeclare package Medium=Medium` で渡す。

    替え先は拘束型の部分型でなければならない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 因果のあるブロック

    `block` は、公開のコネクタの変数すべてに `input` か `output` を付けた model。制御器に向く。

    このリポジトリの `ThermalPlant` は model に `input` 2 つと `output` 1 つを付けて、FMU の入出力にしている（21 章）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 値の修飾と型の置換

    `SmallSource h(power=150)` は値だけを替える。`redeclare model Heat = LargeSource` は型を替える。説明用のスニペットで、実行していない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    数え方、実例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [06 再利用できるモデルの設計](../../book/chapters/06-design.md)
    - 図解（パッケージの木、継承と置換）: [ch06-package-design.html](../../book/figures/explainers/ch06-package-design.html)
    - 数えたファイル: `src/Modelica/ModelicaLearningJP/package.mo` と `package.order`、`src/Modelica/ThermalPlant/ThermalPlant.mo`
    - 同じモデルの時間応答（Euler・解析解・CI の記録）: `src/Python/figures/fig_numerics.py`（05・08 章）

    手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n図解の HTML（`book/figures/explainers/ch06-package-design.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch06-package-design-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch06-package-design"), height="640px"),
        mo.Html((common.ROOT / "book/figures/explainers/ch06-package-design-diagram.svg").read_text(encoding="utf-8")),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    kind_pick = mo.ui.dropdown(
        options=["すべて", "自分の式を持つ", "connect だけ", "replaceable を宣言", "redeclare を使う"],
        value="すべて",
        label="種類で絞る",
    )
    mo.vstack([mo.md("## 対話: パッケージの中のクラスを種類で絞る\n\n`package.mo` の 8 つの model を、式の有無と、置換の道具の使い方で絞る。"), kind_pick])
    return (kind_pick,)


@app.cell(hide_code=True)
def _(kind_pick, mo, order, rows):
    _keep = {
        "すべて": lambda r: True,
        "自分の式を持つ": lambda r: r["own"],
        "connect だけ": lambda r: not r["own"],
        "replaceable を宣言": lambda r: r["replaceable"] > 0,
        "redeclare を使う": lambda r: r["redeclare"] > 0,
    }[kind_pick.value]
    _shown = [r for r in rows if _keep(r)]
    _lines = "\n".join(
        f"    | {order.index(r['name']) + 1} | {r['name']} | {'式を持つ' if r['own'] else 'connect だけ'} | {r['parameters']} | {r['replaceable']} | {r['redeclare']} |"
        for r in _shown
    )
    mo.md(f"""
    ### {kind_pick.value}: {len(_shown)} / {len(rows)} 件

    | `package.order` の行 | model | 種類 | parameter | replaceable | redeclare |
    | --- | --- | --- | --- | --- | --- |
{_lines}

    `package.order` は {len(order)} 行。`extends`・`partial`・`block` は `package.mo` に無い。数えたのは Python（手元で実行）で、OpenModelica の結果ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に固有の実行できるモデルは無い

    この章が引く `FluidCircuit` は、CI の `openmodelica` ジョブが `package.mo` から checkModel と simulate を実行している。この章が数えるのは、`replaceable`・`redeclare` の語と `extends` の段で、omc の出力に新しい数は無い。ボタンも omc のセルも置かない。

    手元で見るには、本文の「実行」の `grep` を使う。`Source`・`Consumer` のスニペットは手元の omc 1.27.2 で実行した（2026-12-23。`Consumer` は 100 W、`Variant` は 200 W）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 06](../../book/exercises/06.md): 時定数 / 数える / 修飾と置換 / block と input・output / 誤りの指摘 / 発展（値の修飾と型の置換）。

    「数える」は、上の対話で `redeclare` を使う model と `package.order` の行を見ながら考えられる。
    """)
    return


if __name__ == "__main__":
    app.run()
