import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、IBPSA と 4 つの派生ライブラリの package.mo と PlugFlowPipe.mo を読んだ結果（配布元のファイルを取得し、要約を経由して読んだ、要旨のみ）と、11 章と同じ熱輸送・輸送遅れの Python の算術による検査の立て方。IBPSA の例 1 つは手元と CI の ibpsa-aixlib ジョブで実行した。Buildings（SimpleHouse 以外）・派生の PlugFlowPipe・IDEAS・BuildingSystems は手元にも CI にも無い。この notebook から動かせるモデルは無い。新しい .mo は足していない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_pipe_heat_transport as fig

    # 本文（book/chapters/12-ibpsa.md）の表と同じ。確認日 2026-12-02、要旨のみ。ここで外部には取りに行かない
    LIBS = {
        "IBPSA": {
            "within": "IBPSA.Fluid.FixedResistances",
            "extends": "IBPSA.Fluid.FixedResistances.BaseClasses.PlugFlowPipe",
            "version": "4.0.0（master）",
            "uses": "Modelica 4.1.0",
            "ibpsa_in_uses": "-（IBPSA 自身）",
            "mark": "ファイルの末尾に印は無い",
        },
        "Buildings": {
            "within": "Buildings.Fluid.FixedResistances",
            "extends": "Buildings.Fluid.FixedResistances.BaseClasses.PlugFlowPipe",
            "version": "12.1.0（v12.1.0）。master は 15.0.0 で uses は Modelica 4.1.0",
            "uses": "Modelica 4.0.0",
            "ibpsa_in_uses": "無い",
            "mark": "ファイルの末尾に印は無い",
        },
        "AixLib": {
            "within": "AixLib.Fluid.FixedResistances",
            "extends": "AixLib.Fluid.FixedResistances.BaseClasses.PlugFlowPipe",
            "version": "3.0.1（main）",
            "uses": "SDF 0.4.4、Modelica_DeviceDrivers 2.1.1、Modelica 4.0.0",
            "ibpsa_in_uses": "無い",
            "mark": '末尾に `__Dymola_LockedEditing="Model from IBPSA"`',
        },
        "IDEAS": {
            "within": "IDEAS.Fluid.FixedResistances",
            "extends": "IDEAS.Fluid.FixedResistances.BaseClasses.PlugFlowPipe",
            "version": "4.0.0（master）",
            "uses": "Modelica 4.0.0",
            "ibpsa_in_uses": "無い",
            "mark": "改訂履歴に IBPSA の issue への注記（末尾の印は見つからなかった）",
        },
        "BuildingSystems": {
            "within": "BuildingSystems.Fluid.FixedResistances",
            "extends": "BuildingSystems.Fluid.FixedResistances.BaseClasses.PlugFlowPipe",
            "version": "2.0.0-beta（master）",
            "uses": "NcDataReader2 2.5.1、Modelica 4.0.0",
            "ibpsa_in_uses": "無い",
            "mark": "改訂履歴に IBPSA の issue への注記（末尾の印は見つからなかった）",
        },
    }
    return LIBS, common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 12 IBPSA：共通の核と、派生ライブラリでの読み方

    本文: [12 IBPSA：共通の核と、派生ライブラリでの読み方](../../book/chapters/12-ibpsa.md)。演習: [演習 12](../../book/exercises/12-ibpsa.md)。

    学習目標

    - IBPSA が 4 つの派生ライブラリ（Buildings・AixLib・BuildingSystems・IDEAS）の共通の核であり、単体より派生を通して使うものだと、配布元の記述を挙げて説明できる。
    - 同じ部品が派生ごとに別のパッケージ名で現れることを、`within` と `extends` の行から読み取れる。
    - 11 章の `uses` の読み方を IBPSA と派生に当てはめ、版の対応の表を、確認日つきで作れる。
    - 「同じ部品は同じ結果を出すはずだ」という検査の許容差を、区別したい違いから決められる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    IBPSA は、Buildings・AixLib・BuildingSystems・IDEAS の 4 つが核として使う共通のライブラリで、README は「通常は利用者が直接使うものではない」と述べる。

    **では、同じ部品は派生ごとにどう見えるか。利用者は、どの `package.mo` の何を読めばよいか。同じ結果を出すはずだ、という検査はどう立てるか。**
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 核と派生

    | ライブラリ | 組織（README の記述） |
    | --- | --- |
    | AixLib | RWTH Aachen University |
    | Buildings | LBNL |
    | BuildingSystems | UdK Berlin |
    | IDEAS | KU Leuven |

    IBPSA の開発は IBPSA Modelica Working Group。2012〜2017 年は IEA EBC Annex 60、2017〜2022 年は IBPSA Project 1 の枠。ライセンスは 3-clause BSD。取り込みの手順は【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 3: 同じ PlugFlowPipe が 5 つある

    | ライブラリ | `within` の行 |
    | --- | --- |
    | IBPSA | `within IBPSA.Fluid.FixedResistances;` |
    | Buildings | `within Buildings.Fluid.FixedResistances;` |
    | AixLib | `within AixLib.Fluid.FixedResistances;` |
    | IDEAS | `within IDEAS.Fluid.FixedResistances;` |
    | BuildingSystems | `within BuildingSystems.Fluid.FixedResistances;` |

    先頭のパッケージ名だけが違う。取り込みの印の付け方は派生ごとに違い、AixLib は `Model from IBPSA`、Buildings v12.1.0 のこのファイルには無い。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 4: uses に IBPSA はあるか

    | 取得した版 | uses |
    | --- | --- |
    | IBPSA master（4.0.0） | Modelica 4.1.0 |
    | Buildings v12.1.0（12.1.0） | Modelica 4.0.0 |
    | AixLib main（3.0.1） | SDF 0.4.4、Modelica_DeviceDrivers 2.1.1、Modelica 4.0.0 |
    | IDEAS master（4.0.0） | Modelica 4.0.0 |
    | BuildingSystems master（2.0.0-beta） | NcDataReader2 2.5.1、Modelica 4.0.0 |

    確認した派生の `uses` に IBPSA は無い。版の番号はライブラリごとの別の体系。`uses` は宣言で、翻訳が通る保証ではない。確認日 2026-12-02、要旨のみ。
    """)
    return


@app.cell(hide_code=True)
def _(fig, mo):
    _m = fig.pipe.solve()
    _tau = fig.delay(_m)
    mo.md(f"""
    ## スライド 5: 同じ部品は同じ結果か（検査の立て方）

    11 章の配管（{_m:.2f} kg/s、遅れ tau = {fig.fmt(_tau)} s）を例に、区別したい違いより小さな許容差を選ぶ。

    | 違い | 大きさ |
    | --- | --- |
    | cp の 4200 と {fig.CP:.0f}（熱流） | {(1.0 - fig.CP / fig.CP_SIZING) * 100:.2f} % |
    | 完全混合 1 個と 5 個（t = tau の上昇） | {fig.mixed_step(_tau, _tau, 1):.3f} と {fig.mixed_step(_tau, _tau, 5):.3f} |

    許容差が大きいと違いを見逃し、小さすぎると丸めで落ちる。下限は、派生の結果を並べていないので決められない【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    - `within`・`extends`・`uses`・版: 配布元のファイルを取得して要約を経由して読んだ（要旨のみ）。
    - 熱流・割合の数値: 11 章と同じ Python の計算（手元で実行）。
    - IBPSA の `PlugFlowPipe` の例: 手元で実行（OpenModelica 1.27.2、2026-12-03）。無い管の出口の遅れは 100 + rho A L / m_flow = 360.64 s と 2 s 以内で一致。CI の `ibpsa-aixlib` ジョブが同じ検査を回す。
    - IBPSA と派生の部品が同じ結果を出したか: **未実行**。「一致した」とは書けない。
    - 取り込みの手順、版の対応: 【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    取り込みと名前の付け替え、`uses` の読み方、許容差の決め方、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [12 IBPSA：共通の核と、派生ライブラリでの読み方](../../book/chapters/12-ibpsa.md)
    - 図解（核と 4 つの派生）: [ch12-ibpsa-core-and-derivatives.html](../../book/figures/explainers/ch12-ibpsa-core-and-derivatives.html)
    - 数値の元: `src/Python/figures/fig_pipe_heat_transport.py`（11 章のモジュール。この章では変えていない）、`data/pipe-heat-transport/outlet_step.csv`
    - 版と `uses` の出どころ: 本文の「制約と出典」の [20]・[72]〜[77]

    手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n出口の水温（`data/pipe-heat-transport/outlet_step.svg`。11 章と同じファイル。波形の検査で、2 つのライブラリの出力がどの曲線に重なるかを見る）。"),
        mo.Html((common.ROOT / "data/pipe-heat-transport/outlet_step.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch12-ibpsa-core-and-derivatives.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch12-ibpsa-core-and-derivatives-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch12-ibpsa-core-and-derivatives"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(LIBS, mo):
    lib = mo.ui.dropdown(options=list(LIBS), value="Buildings", label="ライブラリ")
    eps_q = mo.ui.slider(0.01, 2.0, step=0.01, value=0.1, label="熱流の許容差 (%)")
    eps_t = mo.ui.slider(0.01, 0.2, step=0.01, value=0.05, label="波形の許容差（割合）")
    mo.vstack([
        mo.md("## 対話: ライブラリを選び、許容差を動かす\n\nライブラリを選ぶと、同じ `PlugFlowPipe` の `within`・`extends` と `uses` の読み方が変わる。許容差を動かすと、11 章の 2 つの違いを検出できるかが変わる。"),
        mo.hstack([lib, eps_q, eps_t]),
    ])
    return eps_q, eps_t, lib


@app.cell(hide_code=True)
def _(LIBS, lib, mo):
    _d = LIBS[lib.value]
    mo.md(f"""
    | {lib.value} | 読み取った内容（2026-12-02、要旨のみ） |
    | --- | --- |
    | `within` | `within {_d['within']};` |
    | `extends` | `extends {_d['extends']}(` |
    | 取り込みの印 | {_d['mark']} |
    | 取得した版 | {_d['version']} |
    | `uses` | {_d['uses']} |
    | IBPSA は `uses` に | {_d['ibpsa_in_uses']} |

    読み方: `uses` に IBPSA が無ければ、宣言の上では IBPSA を別にロードする必要は書かれていない。ただし宣言であり、翻訳が通る保証ではない（派生は未実行）。
    """)
    return


@app.cell(hide_code=True)
def _(eps_q, eps_t, fig, mo):
    _m = fig.pipe.solve()
    _tau = fig.delay(_m)
    _q_ref = fig.heat_flow(_m, 10.0)
    _q_alt = fig.heat_flow(_m, 10.0, fig.CP_SIZING)
    _dq = abs(_q_alt - _q_ref) / _q_ref * 100
    _dt = abs(fig.mixed_step(_tau, _tau, 1) - fig.mixed_step(_tau, _tau, 5))
    _hit = lambda d, e: "検出できる" if d > e else "見逃す"
    mo.md(f"""
    | 検査 | 違いの大きさ | 許容差 | 結果 |
    | --- | --- | --- | --- |
    | 熱流（cp 4184 と 4200、dT = 10 K） | {_dq:.2f} % | {eps_q.value:.2f} % | {_hit(_dq, eps_q.value)} |
    | 波形（t = tau、完全混合 1 個と 5 個） | {_dt:.3f} | {eps_t.value:.2f} | {_hit(_dt, eps_t.value)} |

    結果の区分: Python の計算（実行した）。2 つのライブラリの部品を動かした結果ではない。許容差の下限（丸め・積分の許容誤差）は【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、IBPSA と 4 つの派生の `package.mo`・`PlugFlowPipe.mo` を読んだ結果と、Python の算術による検査の立て方。IBPSA の例は手元で実行し（CI の `ibpsa-aixlib` ジョブが同じ検査を回す）、Buildings は `buildings` ジョブが SimpleHouse を動かす（`src/Modelica/external/README.md`）。派生の `PlugFlowPipe`、IDEAS、BuildingSystems は未実行で、この notebook から実行できるモデルは無い。

    したがって、ここにはボタンも記録済みの Modelica の値の再実行も置かない。「同じ部品が同じ結果を出したか」は未実行である。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 12](../../book/exercises/12-ibpsa.md): 共通の核 / 名前の付け替え / 熱流の検査 / 波形の検査 / uses の読み方 / 誤りの指摘 / 発展（取り込みの手順を調べる）。

    「熱流の検査」「波形の検査」は、上のスライダーで許容差を動かして答えを確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
