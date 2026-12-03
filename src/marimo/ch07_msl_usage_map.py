import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章が引く MSL のクラスを使う 4 つの model のうち、RCComponents・SpringMassComponents・HeatCapacityComponents は CI の src/Modelica/verify_results.py が式版と比べ、FluidCircuit は 09 章のノートが omc で実行して CI の記録と照合する。ここで同じモデルを同じ値で二重に照合しない。このノートは package.mo を読んで、引いている MSL のクラスを数えるだけ。数えた値と OpenModelica の印字は CI の run 46892562086。MSL の Examples 3 つ（S108）は、ModelicaLearningJP の model ではないので run_modelica では動かせず、CI の openmodelica ジョブの step（src/Modelica/verify_msl_examples.py）と手元の omc で実行する


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import msl_usage as mu

    return common, mo, mu


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 07 Modelica Standard Libraryの地図

    本文: [07 Modelica Standard Libraryの地図](../../book/chapters/07-msl.md)。演習: [演習 07](../../book/exercises/07.md)。

    学習目標

    - 4 つの手順で、MSL の部品を領域から探せる。
    - `package.mo` が引く MSL のクラスを数え、どのコネクタでつながるかを読める。
    - `uses` で要求した版と、処理系が読み込んだ版を区別して書ける。
    """)
    return


@app.cell(hide_code=True)
def _(mu):
    # 数えるのは src/Modelica/msl_usage.py。package.mo を読むだけで、書き換えない
    summary = mu.summary()
    # 配布元（v4.1.0）の Modelica/package.order と各パッケージの 1 行説明の要約（確認日 2026-12-02）。本文の表と同じ
    about = {
        "UsersGuide": "利用者向けの文書", "Blocks": "入出力の向きが決まった制御ブロック", "ComplexBlocks": "複素信号のブロック",
        "Clocked": "同期的なふるまいのクロックつきブロック", "StateGraph": "階層的な状態機械", "Electrical": "電気（アナログ、ディジタル、機械、多相）",
        "Magnetic": "磁気", "Mechanics": "1 次元と 3 次元の機械", "Fluid": "1 次元の熱流体（媒体は Media）", "Media": "媒体の物性",
        "Thermal": "伝熱と簡単な配管流れ", "Math": "数学関数、ベクトルと行列", "ComplexMath": "複素数の関数",
        "Utilities": "ファイル・文字列などスクリプト用の関数", "Constants": "数学定数と物理定数", "Icons": "アイコン", "Units": "型と単位の定義",
    }
    return about, summary


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    MSL には 17 のパッケージがある。この教材の `package.mo` は、そのうちどれを、いくつ引いているか。

    **探す前に、領域を決める。領域が決まれば、コネクタの型で部品が絞れる。**
    """)
    return


@app.cell(hide_code=True)
def _(mo, mu):
    mo.md(f"""
    ## スライド 2: 最上位のパッケージ

    `Modelica` の下に {len(mu.TOP_LEVEL)} のパッケージが並ぶ（v4.0.0 と v4.1.0 で同じ）。

    {" / ".join(mu.TOP_LEVEL)}

    主軸（建築設備・熱流体・制御）は Thermal・Fluid・Media・Blocks。電気と機械は、解を予測しやすい小さな系で部品の仕組みを学ぶ入口。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 3: 部品の探し方

    1. パッケージの木をたどる（`Components`・`Sources`・`Sensors`・`Interfaces`・`Examples`）
    2. `Examples` を見る
    3. コネクタの型で絞る（`HeatPort`・`Pin`・`Flange`・`FluidPort`。変数は 17 章の表）
    4. `extends` をたどる（端子は継承元に書いてある）
    """)
    return


@app.cell(hide_code=True)
def _(mo, summary):
    _top = ", ".join(f"{_k} {_v}" for _k, _v in summary["by_top"].most_common())
    mo.md(f"""
    ## スライド 4: この教材が引くクラス

    異なるクラス **{len(summary['classes'])}**、使用 **{summary['uses']}**（`Boundary_pT` を `source` と `sink` で 2 回）。

    最上位ごと: {_top}。

    `RC`・`SpringMass`・`HeatCapacity`・`RoomControl` は式で書き、MSL を引かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 要求した版と、読み込まれた版

    `package.mo` は `uses(Modelica(version="4.1.0"))`、`check.mos` と `verify.mos` も 4.1.0 を要求する（2026-12-03 までは 4.0.0）。

    CI のログ（run 46892562086、4.0.0 を要求していたとき）: `Modelica 4.1.0 is used instead`。Buildings v12.1.0 は今も 4.0.0 を要求し、4.1.0 が使われる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 区分

    - 引くクラスの数: 手元で実行（Python、正規表現）
    - 読み込まれた版: CI のログの通知文（手元の omc でも同じ）
    - 端子の型: 配布元のソースを手で読んだ
    - 説明用のスニペット: 本文にあるのは実在の `package.mo` の抜粋だけ
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    数え方の規則、端子の型の表、版の事実は本文にある。ここでは繰り返さない。

    - 本文: [07 Modelica Standard Libraryの地図](../../book/chapters/07-msl.md)
    - 図解（最上位の地図と、この教材が使う場所）: [ch07-msl-usage-map.html](../../book/figures/explainers/ch07-msl-usage-map.html)
    - 数えたコード: `src/Modelica/msl_usage.py`。数えたモデル: `src/Modelica/ModelicaLearningJP/package.mo`
    - 部品版と式版の時間応答: `src/Python/figures/fig_numerics.py`（05・08 章）

    手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n図解の HTML（`book/figures/explainers/ch07-msl-usage-map.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch07-msl-usage-map-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch07-msl-usage-map"), height="640px"),
        mo.Html((common.ROOT / "book/figures/explainers/ch07-msl-usage-map-diagram.svg").read_text(encoding="utf-8")),
    ])
    return


@app.cell(hide_code=True)
def _(about, mo):
    package_pick = mo.ui.dropdown(options=list(about), value="Thermal", label="MSL のパッケージを選ぶ")
    mo.vstack([mo.md("## 対話: パッケージを選んで、教材の使い方を見る\n\n最上位の 17 のパッケージから選ぶ。この教材の `package.mo` のどの model が、どのクラスを引くかが出る。"), package_pick])
    return (package_pick,)


@app.cell(hide_code=True)
def _(about, mo, package_pick, summary):
    _name = package_pick.value
    _hit = [_c for _c in summary["classes"] if _c.split(".")[1] == _name]
    if _hit:
        _rows = "\n".join(f"    | `{_c.removeprefix('Modelica.')}` | {', '.join(summary['models'][_c])} |" for _c in _hit)
        _body = f"""
    | クラス（`Modelica.` を略） | 使う model |
    | --- | --- |
{_rows}

    異なるクラスは {len(_hit)} 個。
    """
    else:
        _body = "\n    この教材の `package.mo` は、このパッケージのクラスを引いていない（0 個）。MSL の能力ではなく、この教材の model の範囲の話。\n    "
    mo.md(f"""
    ### {_name}（{about[_name]}）
{_body}
    結果の区分: 数えたのは Python の正規表現（手元で実行）。端子の型は本文の表（配布元のソースを手で読んだ）。`extends` の先と `import` は数えない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に固有の実行できるモデルは無い

    この章が数える MSL を引く 4 つの model は、CI の `openmodelica` ジョブが `package.mo` から実行している。部品版 3 つが式版と許容差内で一致するかは `src/Modelica/verify_results.py` が比べ、`FluidCircuit` は 09 章のノート（`src/marimo/ch09_pipe_flow.py`）が omc で実行して CI の記録と照合する。

    ここで同じモデルを同じ値でもう一度照合しても新しい確認にならないので、ボタンも omc のセルも置かない。

    本文の数値例 3 の `Examples` 3 つ（`TwoMasses`・`Oscillator`・`Resistor`）は、教材の `package.mo` の外の MSL のクラスなので、このノートの omc の関数では動かせない。手元の omc（`src/Modelica/` の下の `msl-examples.mos`）と CI の `openmodelica` ジョブの step が実行し、`src/Modelica/verify_msl_examples.py` が物理で照合する。読み込まれる MSL の版は、本文の「実行」の 3 本目（`omc` で、版を印字する小さなスクリプトを動かす）で手元でも確かめられる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 07](../../book/exercises/07.md): 数える / 領域を選ぶ / 端子を読む / 版を書き分ける / 誤りの指摘 / 動かして比べる / 発展（ヒステリシスを MSL で探す）。

    「数える」は、上の対話で Thermal を選ぶと答えが見える。
    """)
    return


if __name__ == "__main__":
    app.run()
