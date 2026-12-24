import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は catalog/libraries.json の 15 件の表と、N_runs × t_run の算術。Buildings は CI の buildings ジョブが SimpleHouse だけを動かす。ほかのライブラリの例は ibpsa-aixlib ジョブが動かすが、この notebook から動かせるモデルは無い。新しい .mo は足していない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_catalog_matrix as fig

    # catalog/libraries.json を読むだけ。ここで外部には取りに行かない
    RECS = fig.records()
    LABELS = {
        "license": "ライセンス",
        "msl_version": "MSL の版",
        "supported_tools": "対応ツール",
        "dependencies": "依存",
        "fmi_support_evidence": "FMI の根拠",
    }
    return LABELS, RECS, common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 16 ライブラリ比較：カタログの表を読み、計算の手間を見積もる

    本文: [16 ライブラリ比較：カタログの表を読み、計算の手間を見積もる](../../book/chapters/16-library-comparison.md)。演習: [演習 16](../../book/exercises/16-library-comparison.md)。

    学習目標

    - カタログの 15 件を、分野・ライセンス・MSL の版・対応ツール・CI での実行の軸で比べ、空欄を空欄のまま読める。
    - 空欄（null）が「配布元に記述が無い」のか「まだ確かめていない」のかを、配布元の README で切り分ける手順を説明できる。
    - 計算の手間を `N_runs × t_run` で見積もり、記録のある実測値だけを使って、予算から回せる回数を逆算できる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    建築設備・冷凍空調・プラントのライブラリが並ぶ。**どの軸で比べ、空欄をどう読み、計算にどれだけ時間がかかるかをどう見積もるか。**

    カタログ（`catalog/libraries.json`）は一次資料の調査地図で、網羅した一覧でも動作の保証でもない。
    """)
    return


@app.cell(hide_code=True)
def _(fig, mo):
    _c = fig.counts(fig.records())
    mo.md(f"""
    ## スライド 2: 埋まっている欄

    | 欄 | 埋まっている件数 |
    | --- | --- |
    | ライセンス | {_c['license']}/{_c['total']} |
    | MSL の版 | {_c['msl_version']}/{_c['total']} |
    | 対応ツール | {_c['supported_tools']}/{_c['total']} |
    | 依存 | {_c['dependencies']}/{_c['total']} |
    | FMI の根拠 | {_c['fmi_support_evidence']}/{_c['total']} |
    | CI での実行 | {_c['ci']}/{_c['total']} |

    空欄は null で、表では「未確認」と出る。不支持ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 3: 空欄の理由は 2 通り

    配布元を 2026-12-02 に取り直した結果（要旨のみ）。

    | ライブラリ | ライセンスの空欄 |
    | --- | --- |
    | OMChemSim | 配布元に記述が無い |
    | MSL | README は 3-Clause BSD と書く。カタログが未確認 |
    | CEA HTSE | ページは modified BSD 3-clause と書く。カタログが未確認 |
    | ModelicaGym | 記述が無い（ツールは README が Dymola と JModelica を挙げる） |

    JSON だけでは 2 通りを区別できない。カタログは変えていない。
    """)
    return


@app.cell(hide_code=True)
def _(fig, mo):
    _c = fig.counts(fig.records())
    _n_not = _c['total'] - _c['ci']
    mo.md(f"""
    ## スライド 4: 表の CI 欄で実行済みなのは 2 件

    - Buildings: v12.1.0 の `Buildings.Examples.SimpleHouse` を 1 日分（OpenModelica 1.27.2）。カタログの確認版 14.0.0 とは別の版。
    - Modelica Standard Library: 4.1.0 を読む教材のモデル（CI の `openmodelica` ジョブの `verify.mos`）。

    ほかの {_n_not} 件は欄では未実行。欄は S118 時点で未更新で、IBPSA・AixLib・Chemical・PowerSystems・OMChemSim・VirtualFCS の例は CI の `ibpsa-aixlib` ジョブが実行して成功した（run 48416949005）。ClaRa は手元だけで、CI では未実行。VCLib も CI に足しておらず、手元の読み込みは失敗した（S111）。「動く」とは書かず、配布元の記述として書く。
    """)
    return


@app.cell(hide_code=True)
def _(fig, mo):
    _v = fig.budget_values()
    mo.md(f"""
    ## スライド 5: N_runs × t_run

    計算に使う `t_run` は、SimpleHouse の 1 日分の {fig.T_RUN['buildings']:.0f} s（CI、run 42465933711 の real 12.12 s）。{_v['n_runs_read']}の real は {_v['spread']} で、12 s は下端に近い。記録は 3 件あるが条件が違う（16 章）。

    - 50 通りの掃引: `{_v['expr_total']}`（{_v['total_min']}）
    - 予算 1 時間: `{_v['expr_nmax']}` 回
    - 内訳（omc の欄）: コンパイル {fig.T_COMPILE} s と積分 {fig.T_INTEGRATE} s で {_v['itemized']} s、他 {_v['omc_other']} s、合計 {_v['omc_total']} s。real の残り {_v['outside']} s は【未確認】
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    - 比較表と件数: カタログの集計（手元で実行）。
    - 12 s・3.4 s・0.12 s: CI の記録（run 42465933711）の転記。
    - MSL・HTSE などの取り直し: 配布元を取得して要約を経由（要旨のみ）。
    - 13 件のライブラリの動作: 欄の上では**未実行**（6 件の例は CI で成功。スライド 4）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    軸の読み方、空欄の理由、見積もりの式と、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [16 ライブラリ比較：カタログの表を読み、計算の手間を見積もる](../../book/chapters/16-library-comparison.md)
    - 図解（選定の手順）: [ch16-library-selection-matrix.html](../../book/figures/explainers/ch16-library-selection-matrix.html)
    - 数値の元: `src/Python/figures/fig_catalog_matrix.py`、`data/catalog-matrix/catalog_matrix.csv`

    手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n15 件の行列（`data/catalog-matrix/matrix.svg`）。塗りの四角はカタログに値がある欄、破線の四角は null。右端の丸は CI での実行。"),
        mo.Html((common.ROOT / "data/catalog-matrix/matrix.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch16-library-selection-matrix.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch16-library-selection-matrix-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch16-library-selection-matrix"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(LABELS, mo):
    field = mo.ui.dropdown(options={_v: _k for _k, _v in LABELS.items()}, value="ライセンス", label="欄")
    state = mo.ui.radio(options=["埋まっている", "空欄（null）"], value="空欄（null）", label="絞り込み")
    n_runs = mo.ui.slider(1, 500, step=1, value=50, label="N_runs（回）")
    t_run = mo.ui.slider(1, 60, step=1, value=12, label="t_run（s）")
    budget = mo.ui.slider(600, 14400, step=600, value=3600, label="T_budget（s）")
    mo.vstack([
        mo.md("## 対話: 軸を選んで表を絞り、N_runs と t_run を動かす\n\n欄と状態を選ぶと、該当するライブラリが並ぶ。`t_run` の既定値 12 s は SimpleHouse の記録で、ほかの値は仮定である。"),
        mo.hstack([field, state]),
        mo.hstack([n_runs, t_run, budget]),
    ])
    return budget, field, n_runs, state, t_run


@app.cell(hide_code=True)
def _(RECS, field, mo, state):
    _want_filled = state.value == "埋まっている"
    _hit = [r for r in RECS if (r[field.value] is not None) == _want_filled]
    _rows = "\n    ".join(f"| {r['name']} | {r['category']} |" for r in _hit)
    mo.md(f"""
    {len(_hit)} 件 / {len(RECS)} 件

    | 名前 | 分野 |
    | --- | --- |
    {_rows}

    結果の区分: カタログの集計（手元で実行）。空欄の理由（記述が無いか、未確認か）は、この表からは分からない。
    """)
    return


@app.cell(hide_code=True)
def _(budget, fig, mo, n_runs, t_run):
    _t = fig.total_s(n_runs.value, t_run.value)
    _n = fig.n_max(budget.value, t_run.value)
    mo.md(f"""
    | 式 | 値 |
    | --- | --- |
    | `N_runs × t_run` | {n_runs.value} × {t_run.value} s = {_t:.0f} s（{_t / 60:.1f} 分） |
    | `floor(T_budget / t_run)` | floor({budget.value} / {t_run.value}) = {_n} 回 |

    結果の区分: Python の算術（実行した）。計算に使う `t_run` の記録は 12 s の 1 件で（ほかの 2 件は条件が違う）、それ以外の値は試算である。毎回全体をやり直す場合の目安で、精度の保証ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、カタログの表と `N_runs × t_run` の算術。Buildings は CI の `buildings` ジョブが SimpleHouse だけを動かし（`src/Modelica/external/README.md`）、ほかのライブラリの例は `ibpsa-aixlib` ジョブが動かす。この notebook から実行できる Modelica のモデルは無い。

    したがって、ここにはボタンも記録済みの Modelica の値の再実行も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 16](../../book/exercises/16-library-comparison.md): 表の読み取り / 空欄の理由 / 見積もり / 実行の区分 / 選定 / 誤りの指摘 / 発展（16 件目を足す手順）。

    「表の読み取り」「見積もり」は、上の対話で答えを確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
