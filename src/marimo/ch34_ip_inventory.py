import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、第三者の資産の扱い（許諾の原文の有無による同梱・取得だけ・同梱しないの分類）で、実行できる Modelica のモデルは無い。ノートはリポジトリのファイルを読むだけで、外部へは何も取りに行かない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_ip_inventory as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 34 国内外の知財と公開事例：このリポジトリが第三者の資産をどう扱うか

    本文: [34 国内外の知財と公開事例](../../book/chapters/34-ip-cases.md)。演習: [演習 34](../../book/exercises/34-ip-cases.md)。

    このノートは法的な助言ではない。条文・許諾・公報の原文を読み、必要なら専門家に相談する。

    学習目標

    - モデルと教材の公開・再利用に関わる権利（著作権とライセンス、規格と名前の条件、特許）を区別できる。
    - このリポジトリが第三者の資産を「同梱」「取得だけ」「同梱しない」に分ける根拠を、実物から言える。
    - 再利用の前に、許諾の原文・版・日付を記録できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数は図のモジュール（src/Python/figures/fig_ip_inventory.py）がリポジトリのファイルを読んで数えた値。外部へは取りに行かない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    第三者のコードや図を教材に入れたい。**入れてよいかを決める前に、何を読んで、何を記録するのか。**

    このノートは、このリポジトリの `THIRD_PARTY_NOTICES.md`・`LICENSE`・`catalog/libraries.json` を読むだけで、何も取得しない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 対象ごとに関わるもの

    | 対象 | 主に関わるもの |
    | --- | --- |
    | ソースコード・モデル | 著作権と、使い方を許すライセンス |
    | 文書・図 | 著作権 |
    | 規格・名前 | 規格の利用条件、商標 |
    | 発明 | 特許（公開と権利は別） |

    制度の細部は国や版で違う。ここでは踏み込まない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: このリポジトリの分類

    記録のある第三者の資産（主なもの）{base["n_assets"]} 件は、同梱 {base["n_bundled"]}、取得だけ {base["n_fetched"]}、同梱しない {base["n_not_bundled"]}。同梱するものは、許諾の全文か著作権表示がリポジトリにある。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: カタログのライセンスの欄

    カタログ {base["cat_total"]} 件のうち、ライセンスの欄が埋まっているのは {base["cat_filled"]} 件、空は {base["cat_null"]} 件（未確認）。埋まった {base["cat_filled"]} 件のうち、注記が無いのは {base["cat_plain"]} 件、ある {base["cat_noted"]} 件。空の欄は補わない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | 件数、図、許諾ファイルの存在 | 実行した（手元、標準ライブラリ） |
    | 公開事例の確かめ直し | 読んだ（配布元のページ、2026-12-03） |
    | 許諾の全文の中身、官庁の公報 | 未確認 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    数値例と事例は本文にある。ここでは繰り返さない。

    - 本文: [34 国内外の知財と公開事例](../../book/chapters/34-ip-cases.md)
    - 図解（分かれ道、対象ごとの権利）: [ch34-ip-handling.html](../../book/figures/explainers/ch34-ip-handling.html)
    - 図と数の元: `src/Python/figures/fig_ip_inventory.py`、`data/ip-inventory/inventory.csv`

    手を動かす所は「対話」。許諾の原文が見つからないものは、同梱せず【未確認】と書く。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n第三者の資産の分類と、カタログのライセンスの欄（`data/ip-inventory/ip_inventory.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/ip-inventory/ip_inventory.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch34-ip-handling.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch34-ip-handling-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch34-ip-handling"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(fig, mo):
    asset = mo.ui.dropdown(
        options={row[1]: row[0] for row in fig.INVENTORY},
        value=fig.INVENTORY[0][1],
        label="資産",
    )
    mo.vstack([
        mo.md("## 対話: 資産を選ぶと、区分と許諾の置き場所が出る\n\nリポジトリの記録（`THIRD_PARTY_NOTICES.md` と ADR-0005）を図のモジュールの表から読むだけで、外部へは取りに行かない。"),
        asset,
    ])
    return (asset,)


@app.cell(hide_code=True)
def _(asset, fig, mo):
    _row = next(r for r in fig.INVENTORY if r[0] == asset.value)
    _kept = f"`{_row[4]}`" if _row[4] else "（リポジトリに許諾の全文は置いていない）"
    _view = mo.md(
        f"- 区分: **{_row[2]}**\n- 記録されたライセンス: {_row[3]}\n- 許諾の全文・表示の置き場所: {_kept}\n"
        f"- 記録している文書: `{_row[5]}`\n\n"
        "記録は、そのファイルに書いてあることの写し。許諾が何を許すかの判断ではない。"
    )
    _view
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、第三者の資産の扱いと許諾の原文の読み方で、実行できる Modelica のモデルは無い。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。公開事例の確かめ直しは配布元のページを読んだ記録で、このノートでは何も取得しない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 34](../../book/exercises/34-ip-cases.md): 同梱するものとしないもの / カタログのライセンスの欄 / 許諾の範囲の読み取り / 誤りを探す / 結果の区分 / 発展（新しい資産を入れるとき）。

    「同梱するものとしないもの」は対話で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
