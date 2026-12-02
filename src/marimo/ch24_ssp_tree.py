import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、SSP の ZIP の構造と、`.ssd` が部品をつなぐ記述で、実行できる Modelica のモデルは無い。SSP を作る・検査するコードは Python で、このノートでは `.ssp` も FMU も作らず動かさず、リポジトリの XML を読むだけ


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import xml.etree.ElementTree as ET
    import _common as common
    import fig_ssp_tree as fig

    return ET, common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 24 SSPの構造とパラメータ：ZIP のツリーと、部品のつなぎ方

    本文: [24 SSPの構造とパラメータ](../../book/chapters/24-ssp.md)。演習: [演習 24](../../book/exercises/24-ssp.md)。

    学習目標

    - SSP の ZIP に入るファイルの役割（`.ssd`・`.ssv`・`.ssm`・`resources/`）を言える。
    - `.ssd` から、部品・コネクタ・接続の数を数えられる。
    - 検査が確かめることと、確かめないことを分けて言える。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数と行は図のモジュール（src/Python/figures/fig_ssp_tree.py）が XML とソースを読んだ値。.ssp は作らず、FMU は取得しない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    複数の FMU を、どうつなぎ、どのパラメータで動かすか。それを道具に依らない形で運ぶのが SSP で、中身は ZIP に入った XML と FMU である。**このリポジトリの例は、何を入れ、検査は何を確かめるのか。**

    このノートは XML を読む。SSP も FMU も作らず、動かさず、実設備にも接続しない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: ZIP のツリー

    エントリは {base["n_entries"]} つ（`build_ssp.py:{base["l_files"]}`）。ルートの `SystemStructure.ssd`（{base["b_ssd"]} B）が MUST で、`resources/` に FMU、`parameters.ssv`（{base["b_ssv"]} B）、`mapping.ssm`（{base["b_ssm"]} B）が入る。FMU だけリポジトリに無く、取得して SHA-256 を照合する。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: `.ssd` の要素

    System {base["n_system"]}、Component {base["n_component"]}、Connector {base["n_connector"]}、Connection {base["n_connection"]}、ParameterBinding {base["n_binding"]}。`first` の出力を `second` の入力につなぎ（`SystemStructure.ssd:{base["l_ssd_connection"]}`）、binding は `first` だけにある（`SystemStructure.ssd:{base["l_ssd_binding"]}`）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 検査が確かめること、確かめないこと

    `validate()` の確認は {base["n_checks"]} 個（`build_ssp.py:{base["l_entries"]}` から `build_ssp.py:{base["l_mapped"]}`）。ZIP と XML を読むだけで、FMU は呼ばない。部品は 2 つに固定（`build_ssp.py:{base["l_two"]}`）、単位は文字列の一致だけ（`build_ssp.py:{base["l_unit"]}`）、XSD は `--xsd` のときだけ（`build_ssp.py:{base["l_xsd"]}`）で、CI は付けない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | 要素と確認の数、図 | 実行した（手元、Python の標準ライブラリ） |
    | SSP の 5 件（構造の検査） | CI で実行（`fmi` ジョブ、run 46887221268） |
    | XSD つきの検査 | 実行した（手元）。CI は未実行 |
    | SSP を読む実行器、連成の実行 | 未実行 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    数値例と誤りは本文にある。ここでは繰り返さない。

    - 本文: [24 SSPの構造とパラメータ](../../book/chapters/24-ssp.md)
    - 図解（ZIP のツリー、`.ssd` のつなぎ方、検査の範囲）: [ch24-ssp-zip-structure.html](../../book/figures/explainers/ch24-ssp-zip-structure.html)
    - 図と数の元: `src/Python/figures/fig_ssp_tree.py`、`data/ssp-tree/ssd_elements.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\nZIP のツリーと `.ssd`（`data/ssp-tree/ssp_tree.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/ssp-tree/ssp_tree.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch24-ssp-zip-structure.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch24-ssp-zip-structure-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch24-ssp-zip-structure"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    part = mo.ui.dropdown(options=["first", "second"], value="first", label="部品（Component）")
    mo.vstack([
        mo.md("## 対話: 部品を選ぶと、そのコネクタと接続先が出る\n\n`SystemStructure.ssd` を XML として読み、選んだ部品の `source`、コネクタ、つながる先、パラメータの binding を並べる。実行はしない。"),
        part,
    ])
    return (part,)


@app.cell(hide_code=True)
def _(ET, common, mo, part):
    _ns = {
        "d": "http://ssp-standard.org/SSP1/SystemStructureDescription",
        "c": "http://ssp-standard.org/SSP1/SystemStructureCommon",
        "v": "http://ssp-standard.org/SSP1/SystemStructureParameterValues",
        "m": "http://ssp-standard.org/SSP1/SystemStructureParameterMapping",
    }
    _dir = common.ROOT / "src/Python/ssp"
    _ssd = ET.parse(_dir / "SystemStructure.ssd").getroot()
    _comp = next(c for c in _ssd.iter("{%s}Component" % _ns["d"]) if c.get("name") == part.value)
    _rows = ["| コネクタ | kind | 型 |", "| --- | --- | --- |"]
    for _k in _comp.iter("{%s}Connector" % _ns["d"]):
        _rows.append(f"| `{_k.get('name')}` | {_k.get('kind')} | {_k[0].tag.split('}')[1]} |")
    _links = []
    for _x in _ssd.iter("{%s}Connection" % _ns["d"]):
        if part.value == _x.get("startElement"):
            _links.append(f"- `{_x.get('startConnector')}` から `{_x.get('endElement')}` の `{_x.get('endConnector')}` へ")
        if part.value == _x.get("endElement"):
            _links.append(f"- `{_x.get('endConnector')}` へ `{_x.get('startElement')}` の `{_x.get('startConnector')}` から")
    _bind = _comp.find(".//d:ParameterBinding", _ns)
    if _bind is None:
        _binding = "この部品に ParameterBinding は無い。"
    else:
        _ssv = ET.parse(_dir / _bind.get("source")).getroot()
        _ssm = ET.parse(_dir / _bind.find("d:ParameterMapping", _ns).get("source")).getroot()
        _vals = {p.get("name"): p.find("v:Real", _ns).get("value") for p in _ssv.iter("{%s}Parameter" % _ns["v"])}
        _binding = "\n".join(
            f"- `{_e.get('source')}` = {_vals[_e.get('source')]}（`{_bind.get('source').split('/')[-1]}`）を `{_e.get('target')}` へ（`{_bind.find('d:ParameterMapping', _ns).get('source').split('/')[-1]}`）"
            for _e in _ssm.iter("{%s}MappingEntry" % _ns["m"])
        )
    mo.md(
        f"**{part.value}**: `source` = `{_comp.get('source')}`\n\n" + "\n".join(_rows)
        + "\n\n接続\n\n" + "\n".join(_links) + "\n\nパラメータ\n\n" + _binding
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、SSP の ZIP の構造と `.ssd` の記述で、実行できる Modelica のモデルは無い。FMU の元の `ThermalPlant` は 21 章。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。SSP の構造の検査は CI の `fmi` ジョブの記録で、このノートでは `.ssp` も FMU も作らない。SSP を読み込んで連成を動かす実行器は、このリポジトリで使っておらず未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 24](../../book/exercises/24-ssp.md): ツリー / 数える / パラメータ / 検査が拒否するか / 結果の区分 / 発展（向きを仕様どおりに）。

    「数える」と「パラメータ」は対話で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
