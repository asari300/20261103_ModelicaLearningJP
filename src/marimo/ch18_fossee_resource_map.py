import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は FOSSEE の公開ページ（配布元のページを読んだだけ）で、実行できる Modelica のモデルは無い。FOSSEE の解答コードは取得も実行もしていない。OMChemSim の 1 例は手元と CI で実行した（S117）が、この notebook からは実行しない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_fossee_map as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 18 FOSSEE：OpenModelica の公開資料と、この教材との併用

    本文: [18 FOSSEE](../../book/chapters/18-fossee.md)。演習: [演習 18](../../book/exercises/18-fossee.md)。

    学習目標

    - FOSSEE の活動と、ライブラリの OMChemSim を、配布元の記述で区別できる。
    - 公開資料の数を、確認日つきの値として引き、数え方を言える。
    - 題の語から近い章を選び、「題が近い」と「内容が同じ」を書き分ける。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_fossee_map.py）の表から数える。ここでは通信せず、取得もしない
    values, files = common.rebuild(fig)
    return files, values


@app.cell(hide_code=True)
def _(fig, mo):
    mo.md(f"""
    ## スライド 1: 問い

    FOSSEE の OpenModelica の資料は、この教材のどの章の前提・補足になるか。そして、どこまでを「読んだ」と書けるか。

    頁は {fig.CHECKED}（JST）に読んだ。FOSSEE の解答コードは取得も実行もしていない。OMChemSim の `Heater` の例 1 つは、S117 で手元と CI（`ibpsa-aixlib` ジョブ）で実行した。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 活動とライブラリ

    Textbook Companion（解答コード）、Spoken Tutorial（動画）、Flowsheeting（フローシート）は活動。OMChemSim は配布物のライブラリで、README は FOSSEE の研究グループが開発・維持すると書く。条件の頁も別である。
    """)
    return


@app.cell(hide_code=True)
def _(mo, values):
    mo.md(f"""
    ## スライド 3: 公開されている数

    Completed Books は {values["n_books"]} 冊。完了の年は 2017 年 {values["y2017"]} 冊、2018 年 {values["y2018"]} 冊、2019 年 {values["y2019"]} 冊、2020 年 {values["y2020"]} 冊、2021 年 {values["y2021"]} 冊。2019 年は {values["pct_2019"]}%。年は完了の年で、出版年ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo, values):
    mo.md(f"""
    ## スライド 4: 題の語の数え方

    題に語を含む冊を数える。heat transfer {values["kw_heat"]}、fluid {values["kw_fluid"]}、thermodynamics {values["kw_thermo"]}、chemical {values["kw_chemical"]}、control {values["kw_control"]}。heat transfer と fluid の重なりは {values["heat_fluid"]} 冊で、3 語の和集合は {values["union3"]} 冊。内容は読んでいない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 表示は別々

    CC BY-SA 4.0 の表示、ロゴと図の通知、OMChemSim の docs の License 頁（BSD 3-Clause）は、別の対象についての文である。1 つから他の条件は言えない。法的な判断はしない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | 一覧の 68 冊、Resources の数、各頁の記述 | 読んだだけ（本文を取得） |
    | Spoken Tutorial の 14 本 | 読んだだけ（要旨のみ） |
    | 年ごとの数、題の語の数 | 実行した（手元、Python の計算） |
    | 解答コード、フローシート | 未実行 |
    | OMChemSim の `Heater` の例 1 つ | 実行した（手元と CI の `ibpsa-aixlib` ジョブ、S117） |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    数え方と注意は本文にある。ここでは繰り返さない。

    - 本文: [18 FOSSEE](../../book/chapters/18-fossee.md)
    - 図解（活動とライブラリ、数、題の語と章、結果の区分）: [ch18-fossee-resource-map.html](../../book/figures/explainers/ch18-fossee-resource-map.html)
    - 表と数の元: `src/Python/figures/fig_fossee_map.py`、`data/fossee-map/`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\nCompleted Books の完了年ごとの冊数（`data/fossee-map/completed_by_year.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/fossee-map/completed_by_year.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch18-fossee-resource-map.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch18-fossee-resource-map-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch18-fossee-resource-map"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(fig, mo):
    # 章の番号は、題の語の表（KEYWORDS）の「近い章」と、Spoken Tutorial の行から集める
    _chapters = sorted({c for _, ch, _ in fig.KEYWORDS for c in ch.split("・")} | {c for r in fig.RESOURCES for c in r[6].split("・") if c.isdigit()})
    chapter = mo.ui.dropdown(options=_chapters, value="09", label="この教材の章")
    mo.vstack([
        mo.md("## 対話: 章を選ぶ\n\nこの教材の章を選ぶと、その章に近い題の語と、Completed Books の題が出る。表は図のモジュールの中にあり、ここでは取りに行かない。題の語の一致は、内容の一致ではない。"),
        chapter,
    ])
    return (chapter,)


@app.cell(hide_code=True)
def _(chapter, fig, mo):
    _words = [k for k, ch, _ in fig.KEYWORDS if chapter.value in ch.split("・")]
    _titles = [(sl, y, t) for sl, _, t, y in fig.BOOKS if any(fig.hits(t, w) for w in _words)]
    _extra = [r[1] for r in fig.RESOURCES if chapter.value in r[6].split("・")]
    _rows = [f"| {sl} | {y} | {t} |" for sl, y, t in _titles]
    _words_text = "、".join(_words) if _words else "（題の語の表に無い）"
    _res = "、".join(_extra) if _extra else "（無し）"
    mo.md("\n".join([
        f"章 {chapter.value} に近い題の語: {_words_text}（{len(_titles)} 冊）。その他の資料: {_res}。",
        "",
        "| Sl No | 完了年 | 題 |",
        "| --- | --- | --- |",
        *_rows,
        "",
        "題の一致は、題だけを読んだ結果で、本文の例題や版は読んでいない。Spoken Tutorial の行の題は要旨のみ。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は FOSSEE の公開ページで、配布元のページを読んだだけである。FOSSEE の解答コードは取得していない。OMChemSim の 1 例は S117 で実行したが、この notebook からは動かさない。したがって、ここにはボタンも記録済みの Modelica の値も置かない。

    解答コードの取得と OpenModelica での実行は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 18](../../book/exercises/18-fossee.md): 活動と製品 / 数の読み方 / 題の語の数え方 / 混合器の収支 / 表示の読み方 / 誤りの指摘 / 発展（解答コードの追試の計画）。

    「題の語の数え方」は対話の表と `data/fossee-map/books.csv` で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
