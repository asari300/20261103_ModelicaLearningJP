import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、配布元の一覧とリリースの一覧から写した年表（読んだだけ）で、動かすモデルは無い。CI で動かした 5 行の記録は 02・07・20・24・27 章にある。omc は版の表示だけで、モデルは動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_timeline as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 19 Modelica とその周りの版の年表：自分の版はどこにあるか

    本文: [19 年表](../../book/chapters/19-ide-history.md)。演習: [演習 19](../../book/exercises/19-ide-history.md)。

    学習目標

    - この教材が使う版（OpenModelica 1.27.2、MSL 4.1.0、FMI 2.0、SSP 2.0）が、年表のどこにあるかを言える。
    - 2 つの行の年月から、間隔を月で数えられる。
    - 「配布元の一覧を読んだだけの版」と「CI で動かした版」を書き分けられる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 年表は図のモジュール（src/Python/figures/fig_timeline.py）の表。ここでは読むだけで、ネットワークには出ない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 1: 問い

    自分の環境の版は、Modelica とその周りの規格・処理系の歴史のどこにあるか。年表は {base["rows"]} 行で、年月は 2026-12-03 に配布元の一覧とリリースの一覧から写した。確かめられなかった日付は表に入れていない【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: 6 つの系列

    {", ".join(f"{k} {v} 行" for k, v in base["series"].items())}。言語仕様・MSL・FMI・SSP は Modelica Association の成果、OpenModelica は Open Source Modelica Consortium の処理系。別々の速さで版を重ねるので、「Modelica の版」を 1 つの番号では言えない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: 間隔の数え方

    `Δ = (Y2*12 + M2) - (Y1*12 + M1)`（月）。MSL の 4.0.0（2020-06）から 4.1.0（2025-05）は {base["msl_months"]} か月（{base["msl_years"]} 年 {base["msl_rest"]} か月）。年だけの行（仕様 3.4 以前）は月を数えず、範囲で書く。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 並行する 2 系列

    FMI の 2.0（2014-07）から 3.0（2022-05）は {base["fmi_months"]} か月。3.0 の後に 2.0 系は {base["fmi2_after_3"]} 件（{", ".join(base["fmi2_after_3_names"])}）出て、2.0.5 と 3.0.2 は同じ 2024-11。2 つの系列は並行して保守されている。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 5: 動かした印

    CI で動かした行は {base["ci_rows"]} 行（OpenModelica 1.27.2、MSL 4.1.0、FMI 2.0、SSP 2.0 の構造の検査、Rumoca v0.10.4）。残りは読んだだけ。一覧に載ったことは、この教材で動いたことを意味しない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | 37 行の年月 | 一次情報を読んだだけ（2026-12-03） |
    | 図と月数 | 実行した（手元、標準ライブラリ） |
    | 「CI で実行」の 5 行 | CI で実行（既存の記録） |
    | FMI 3 の FMU、SSP の実行器、新しい版での再実行 | 未実行 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    出典の一覧、【未確認】、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [19 年表](../../book/chapters/19-ide-history.md)
    - 図解（位置と間隔、結果の区分）: [ch19-timeline.html](../../book/figures/explainers/ch19-timeline.html)
    - 図と数値の元: `src/Python/figures/fig_timeline.py`、`data/timeline/timeline.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n年表（`data/timeline/timeline.svg`。本文と同じファイル）。四角は CI で実行、丸は読んだだけ。"),
        mo.Html((common.ROOT / "data/timeline/timeline.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch19-timeline.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch19-timeline-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch19-timeline"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    series = mo.ui.dropdown(
        options={"言語仕様": "Modelica", "MSL": "MSL", "FMI": "FMI", "SSP": "SSP", "OpenModelica": "OpenModelica", "道具": "Tool"},
        value="MSL", label="系列")
    mo.vstack([
        mo.md("## 対話: 系列と 2 つの版を選ぶ\n\n年表を系列で絞り、2 つの版の間の月数（年だけの行は年数と範囲）を出す。表を読むだけで、外には取りに行かない。"),
        series,
    ])
    return (series,)


@app.cell(hide_code=True)
def _(fig, mo, series):
    _rows = [r for r in fig.ROWS if r[0] == series.value]
    _labels = {f"{r[1]}（{r[2]}）": r[1] for r in _rows}
    _keys = list(_labels)
    ver_a = mo.ui.dropdown(options=_labels, value=_keys[0], label="起点の版")
    ver_b = mo.ui.dropdown(options=_labels, value=_keys[-1], label="終点の版")
    mo.hstack([ver_a, ver_b], justify="start")
    return ver_a, ver_b


@app.cell(hide_code=True)
def _(fig, mo, series, ver_a, ver_b):
    _a = fig.row(series.value, ver_a.value)
    _b = fig.row(series.value, ver_b.value)
    _table = "\n".join(["| 版 | 年月 | 出典 | 区分 |", "| --- | --- | --- | --- |"] + [fig.table_row(r) for r in fig.ROWS if r[0] == series.value])
    _first, _last = sorted((_a, _b), key=lambda r: fig.position(r[2]))
    try:
        _m = fig.months_between(_first[2], _last[2])
        _gap = f"{_first[1]}（{_first[2]}）から {_last[1]}（{_last[2]}）まで {_m} か月（{_m // 12} 年 {_m % 12} か月）。"
    except ValueError:
        _lo, _hi = fig.month_range(_first[2], _last[2])
        _gap = f"{_first[1]}（{_first[2]}）から {_last[1]}（{_last[2]}）まで、年の差は {fig.years_between(_first[2], _last[2])} 年。年だけの行があるので月は決まらず、{_lo} か月以上 {_hi} か月以下。"
    mo.md(f"""
    {_table}

    {_gap}

    区分の「CI で実行」は、この教材の CI が動かした行（全体で {len([r for r in fig.ROWS if r[4] == "ci"])} 行）。「読んだだけ」は、配布元の一覧に載っている事実を写した行で、動かしていない。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    import subprocess as _sp

    _omc = common.omc_path()
    if _omc is None:
        _msg = "`omc` は PATH に入っていない。Modelica は未実行として扱う。"
    else:
        _r = _sp.run([_omc, "--version"], capture_output=True, text=True, timeout=30)
        _msg = f"`omc --version` の表示: {(_r.stdout + _r.stderr).strip()}（版の表示だけ）。表の OpenModelica の行と照らす。この教材は 1.27.2。"
    mo.md(f"""
    ## 自分の環境の版

    {_msg}
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、配布元の一覧とリリースの一覧から写した年表で、実行できるモデルは無い。CI で動かした 5 行の記録は、OpenModelica（02・07 章）、FMI 2（20 章）、SSP（24 章）、Rumoca（27 章）にある。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。FMI 3 の FMU、SSP を動かす道具、新しい版での再実行は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 19](../../book/exercises/19-ide-history.md): 間隔 / 年だけの行 / 結果の区分 / 誤り探し / 確かめ方 / 発展（年表の更新）。

    「間隔」と「年だけの行」は対話で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
