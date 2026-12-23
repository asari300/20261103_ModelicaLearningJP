import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は catalog/libraries.json の周辺分野 9 件の分野の語と欄の埋まり具合の集計。9 件のうち MSL 以外の 8 件は、表の CI 欄では未実行（欄は S118 時点で未更新で、Chemical・PowerSystems・OMChemSim・VirtualFCS の例は ibpsa-aixlib ジョブが動かす）。この notebook から動かせるモデルは無い。新しい .mo は足していない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_catalog_matrix as fig

    # catalog/libraries.json を読むだけ。ここで外部には取りに行かない
    RECS = fig.records()
    _a, GROUP_B = fig.split(RECS)
    ROWS = fig.domain_rows(GROUP_B)
    VALUES = fig.domain_values(GROUP_B, _a)
    LABELS = {
        "license": "ライセンス",
        "msl_version": "MSL の版",
        "supported_tools": "対応ツール",
        "dependencies": "依存",
        "fmi_support_evidence": "FMI の根拠",
    }
    return GROUP_B, LABELS, ROWS, VALUES, common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 17 他分野のライブラリ：カタログの分野の語で地図を作り、空白を数える

    本文: [17 他分野のライブラリ：カタログの分野の語で地図を作り、空白を数える](../../book/chapters/17-other-domains.md)。演習: [演習 17](../../book/exercises/17-other-domains.md)。

    学習目標

    - 周辺分野の 9 件を分野の語ごとに数え、主軸（熱・流体・制御）の語と同じ件にある語を読み取れる。
    - 欄の空白を数え、空欄を「不支持」と読まずに、確かめる順を決められる。
    - 16 章の `N_runs × t_run` を別の分野に当てはめるとき、何の時間が分からないかを言える。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    電力・化学・水素・航空・車両・強化学習。建築設備の外のライブラリは、この教材の主軸（熱・流体・制御）から見て**どこで隣り合い、どこが空白か。**

    分野の語はカタログのラベルで、能力の一覧ではない。語が無いことは、扱わない証拠にならない。
    """)
    return


@app.cell(hide_code=True)
def _(VALUES, mo):
    mo.md(f"""
    ## スライド 2: 数える

    - 周辺分野 9 件に、延べ {VALUES['n_words']} の分野の語がある。
    - 9 件 × 5 欄の埋まり: {VALUES['b_filled']}（空白は {VALUES['b_blank']} 欄）。
    - 主軸の語をもつ {VALUES['axis_libs']}: {VALUES['axis_filled']}。もたない {VALUES['rest_libs']}: {VALUES['rest_filled']}。
    - 語ごと: 熱 {VALUES['word_fill']['熱']}、流体 {VALUES['word_fill']['流体']}、制御 {VALUES['word_fill']['制御']}。

    4 件と 5 件の比較で、傾向とは読まない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 3: つながるかはコネクタで決まる

    | 語 | potential | flow |
    | --- | --- | --- |
    | 熱 | T（K） | Q_flow（W） |
    | 電気 | v（V） | i（A） |
    | 機械（回転） | phi（rad） | tau（N·m） |
    | 流体 | p（Pa） | m_flow（kg/s） |
    | 制御 | 信号の値 | なし |

    MSL v4.0.0 のソースの全文（確認日 2026-12-02。v4.1.0 の同じファイルでも宣言は同じ、2026-12-03）。ほかのライブラリが同じ形かは【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(VALUES, mo):
    _ids = ", ".join(VALUES["zero_ids"])
    mo.md(f"""
    ## スライド 4: 5 欄すべて空の {VALUES['zero_libs']}

    {_ids}。

    16 章が 2026-12-02 に取り直した結果（要旨のみ）。OMChemSim は配布元に記述が無い。MSL と CEA HTSE は配布元に記述があり、カタログがまだ確かめていない。

    空白の数は、カタログが確かめた量の少なさである。
    """)
    return


@app.cell(hide_code=True)
def _(VALUES, mo):
    mo.md(f"""
    ## スライド 5: 周辺分野の t_run

    16 章の `t_run` の記録は 3 件（SimpleHouse の 12 s ほか）で、周辺分野のものはない。周辺分野は {VALUES['t_known_b']}。

    `50 × t_run` は、1 回測るまで計算できない。12 s は借りない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    - 件数と埋まり率: カタログの集計（手元で実行）。
    - MSL のコネクタ: ソースの全文を取得（確認日 2026-12-02）。
    - MSL 以外 8 件の動作: 表の CI 欄では**未実行**。欄は S118 時点で未更新で、Chemical・PowerSystems・OMChemSim・VirtualFCS の例は CI の `ibpsa-aixlib` ジョブが実行して成功した（run 48416949005）。
    - 9 件の t_run: 記録なし（この章の集計の範囲）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    語の数え方、コネクタの読み方、空白の読み方、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [17 他分野のライブラリ：カタログの分野の語で地図を作り、空白を数える](../../book/chapters/17-other-domains.md)
    - 図解（地図と空白）: [ch17-domain-map.html](../../book/figures/explainers/ch17-domain-map.html)
    - 数値の元: `src/Python/figures/fig_catalog_matrix.py`、`data/catalog-matrix/domain_map.csv`、`data/catalog-matrix/domain_neighbors.csv`

    手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n分野の語 20 語の行列（`data/catalog-matrix/domain_map.svg`）。セルは「埋まっている件数 / 件数」。塗りは全件、薄い塗りは一部、破線は 1 件も埋まっていない。右端の丸が主軸の語。"),
        mo.Html((common.ROOT / "data/catalog-matrix/domain_map.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch17-domain-map.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch17-domain-map-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch17-domain-map"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(ROWS, mo):
    word = mo.ui.dropdown(options={f"{_x['tag']}（{_x['en']}）": _x["tag"] for _x in ROWS}, value="熱（heat）", label="分野の語")
    mo.vstack([
        mo.md("## 対話: 分野の語を選ぶと、その語の件と空欄が見える\n\n選んだ語をもつライブラリと、5 欄の埋まり（○ は値あり、空は null＝確かめていない）が並ぶ。"),
        word,
    ])
    return (word,)


@app.cell(hide_code=True)
def _(GROUP_B, LABELS, fig, mo, word):
    _hit = [_r for _r in GROUP_B if word.value in fig.tags_of(_r)]
    _head = "| 名前 | 分野の語 | " + " | ".join(LABELS.values()) + " |"
    _sep = "| --- | --- | " + " | ".join("---" for _ in LABELS) + " |"
    _rows = "\n    ".join(
        f"| {_r['name']} | {_r['category']} | " + " | ".join("○" if _r[_k] is not None else "空" for _k in LABELS) + " |"
        for _r in _hit
    )
    _filled = sum(fig.filled_of(_r) for _r in _hit)
    mo.md(f"""
    {len(_hit)} 件。埋まっている欄は {_filled}/{len(_hit) * len(LABELS)}。

    {_head}
    {_sep}
    {_rows}

    結果の区分: カタログの集計（手元で実行）。「空」の理由（記述が無いか、未確認か）は、この表からは分からない。語が無い件を、その分野を扱わないと読まない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、カタログの語と欄の集計。周辺分野の 9 件のうち、表の CI 欄で実行済みなのは MSL を読む教材のモデルだけである（欄は S118 時点で未更新）。この notebook から実行できる Modelica のモデルは無い。

    したがって、ここにはボタンも記録済みの Modelica の値の再実行も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 17](../../book/exercises/17-other-domains.md): 語の数え方 / 空白の数 / `t_run` の扱い / コネクタの読み方 / 一次反応 / 発展（未登録の語が来たとき）。

    「語の数え方」「空白の数」は、上の対話で答えを確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
