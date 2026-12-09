import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章が数える RCComponents・HeatCapacityComponents・SpringMassComponents は、CI の openmodelica ジョブが checkModel と simulate を動かしている（式と変数の数は run 46891730483 の印字）。ここで同じモデルを同じ値で二重に照合しない。このノートは package.mo を読んで接続の式を数え、本文の内訳の表（MSL のソースを読んだ値）と足すだけ。


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import model_counts as mc

    return common, mc, mo


@app.cell(hide_code=True)
def _(mc):
    # 数えるのは src/Modelica/model_counts.py。package.mo を読むだけで、書き換えない
    counts = mc.count_package()
    # 部品の式の内訳: 本文の表（MSL v4.0.0 の部品のソースを読んだ値）。部品名: (変数, 式)
    parts = {
        "RCComponents": {"source": (6, 4), "resistor": (9, 7), "capacitor": (6, 4), "ground": (2, 1)},
        "HeatCapacityComponents": {"ambient": (2, 1), "conductor": (6, 4), "capacity": (4, 3)},
    }
    # CI の checkModel の印字（run 46891730483、openmodelica ジョブのログからの転記）
    ci_print = {"RCComponents": 23, "HeatCapacityComponents": 12, "SpringMassComponents": 23}
    return ci_print, counts, parts


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 04 非因果モデリングと接続

    本文: [04 非因果モデリングと接続](../../book/chapters/04-acausal.md)。演習: [演習 04](../../book/exercises/04.md)。

    学習目標

    - potential 変数と `flow` 変数の違いを、`Pin` と `HeatPort` の宣言から説明できる。
    - `connect` が接続集合の大きさ k ごとに足す k 本の式と、`flow` の符号を説明できる。
    - `RCComponents` の 23 本を、部品の式 16 本と接続の式 7 本に分けて数えられる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    式を「代入」でなく「関係」として書くと、どの変数を解くかは道具が決める。部品どうしをつなぐと、何の式が足されるのか。

    **`connect` を 4 本書いただけの model が、なぜ 23 本の式を持つのか。**
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: potential と flow

    | コネクタ | potential | flow |
    | --- | --- | --- |
    | `Pin`（電気） | `v`（V） | `i`（A） |
    | `HeatPort`（熱） | `T`（K） | `Q_flow`（W） |
    | `FluidPort`（流体） | `p`（Pa） | `m_flow`（kg/s） |

    つなぐと potential は等しくなり、`flow` は和が 0 になる。符号は、部品に入る向きが正。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 3: connect が足す式

    `connect` でつながった端子を接続集合にまとめる。大きさ k の集合は、

    - potential の等号 k-1 本
    - `flow` の和 1 本

    の合計 k 本を足す。`connect` の本数ではなく、集合の大きさで数える。
    """)
    return


@app.cell(hide_code=True)
def _(counts, mo):
    _c = counts["RCComponents"]
    mo.md(f"""
    ## スライド 4: RCComponents の接続

    `connect` は 4 本だが、`source.n` が 2 本に出るので集合は 3 つ。大きさは {_c['connection_sets']} で、式は {' + '.join(str(_k) for _k in _c['connection_sets'])} = **{_c['connection_equations']} 本**。

    大きさ 3 の集合は、電位の等号 2 本と `capacitor.n.i + source.n.i + ground.p.i = 0`。
    """)
    return


@app.cell(hide_code=True)
def _(counts, mo, parts):
    _rc = parts["RCComponents"]
    _inside = sum(_e for _, _e in _rc.values())
    _rows = "\n".join(f"    | {_n} | {_v} | {_e} |" for _n, (_v, _e) in _rc.items())
    mo.md(f"""
    ## スライド 5: 23 本の内訳

    | 部品 | 変数 | 式 |
    | --- | --- | --- |
{_rows}
    | connect | 0 | {counts['RCComponents']['connection_equations']} |
    | 全体 | {sum(_v for _v, _ in _rc.values())} | {_inside + counts['RCComponents']['connection_equations']} |

    部品の式は MSL のソースを読んで数え、omc の flatten（`instantiateModel`）の式と 1 本ずつ対応した（手元で実行、2026-12-10）。全体は CI の印字（23 と 23）と合う。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 熱でも同じ形

    `HeatCapacityComponents` は ambient・conductor・capacity を 2 本の `connect` でつなぐ。集合は大きさ 2 が 2 つで 4 本、部品が 8 本で、全体は 12 本（CI の印字は 12 と 12）。

    熱の `Q_flow` も部品に入る向きが正で、初期は 10 K の差、G = 10 W/K から 100 W。式をたどると 03 章の `HeatCapacity` の 1 本 `C*der(T)=G*(TOut-T)` に戻る。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    符号の決まり、単位の確認、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [04 非因果モデリングと接続](../../book/chapters/04-acausal.md)
    - 図解（接続集合、符号、内訳）: [ch04-connection-equations.html](../../book/figures/explainers/ch04-connection-equations.html)
    - 数えたコード: `src/Modelica/model_counts.py`。数えたモデル: `src/Modelica/ModelicaLearningJP/package.mo`
    - 数え方の土台（未知数と方程式）: [03 Modelicaの文法と方程式](../../book/chapters/03-language.md)
    - 同じ系の時間応答（Euler・解析解・CI の記録）: `src/Python/figures/fig_numerics.py`（05・08 章）

    手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n図解の HTML（`book/figures/explainers/ch04-connection-equations.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch04-connection-equations-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch04-connection-equations"), height="640px"),
        mo.Html((common.ROOT / "book/figures/explainers/ch04-connection-equations-diagram.svg").read_text(encoding="utf-8")),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    k_slider = mo.ui.slider(1, 8, value=3, label="接続集合の大きさ k")
    mo.vstack([mo.md("## 対話 1: 接続集合の大きさを変える\n\n端子をつなぐと、足される式はいくつか。k = 1 は、どこにもつながらない端子（`flow` は 0 と置かれる）。"), k_slider])
    return (k_slider,)


@app.cell(hide_code=True)
def _(k_slider, mo):
    _k = k_slider.value
    _names = ", ".join(chr(ord("a") + _i) for _i in range(_k))
    _pot = " = ".join(f"{chr(ord('a') + _i)}.v" for _i in range(_k)) if _k > 1 else "（なし）"
    _flow = " + ".join(f"{chr(ord('a') + _i)}.i" for _i in range(_k)) + " = 0"
    mo.md(f"""
    端子 {{{_names}}}（`Pin`）

    | 式 | 数 | 中身 |
    | --- | --- | --- |
    | potential の等号 | {_k - 1} | {_pot} |
    | `flow` の和 | 1 | {_flow} |
    | 合計 | {_k} | k 本 |

    結果の区分: 数え方の説明（説明用で、OpenModelica では実行していない）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    model_pick = mo.ui.dropdown(options=["RCComponents", "HeatCapacityComponents", "SpringMassComponents"], value="RCComponents", label="部品をつないだモデルを選ぶ")
    mo.vstack([mo.md("## 対話 2: `package.mo` の接続を数える\n\n`package.mo` を `model_counts.py` で読む。接続集合の大きさと接続の式が出る。"), model_pick])
    return (model_pick,)


@app.cell(hide_code=True)
def _(ci_print, counts, mo, model_pick, parts):
    _name = model_pick.value
    _c = counts[_name]
    _conn = _c["connection_equations"]
    _stmts = "\n".join(f"- `{_s}`" for _s in _c["statements"])  # 字下げに頼らない（S101）
    _p = parts.get(_name)
    if _p:
        _inside = sum(_e for _, _e in _p.values())
        _detail = f"部品の式 {_inside} 本（MSL のソースを読んだ値）+ 接続 {_conn} 本 = {_inside + _conn} 本"
    else:
        _detail = f"部品の式は、CI の {ci_print[_name]} から接続 {_conn} を引いた {ci_print[_name] - _conn} 本（内訳は読んでいない）"
    mo.md("\n".join([
        f"### {_name}",
        "",
        f"接続集合の大きさ: {_c['connection_sets']}。足される式: {' + '.join(str(_k) for _k in _c['connection_sets'])} = **{_conn} 本**。",
        "",
        f"{_detail}。OpenModelica の印字: {ci_print[_name]} の式と {ci_print[_name]} の変数（CI、run 46891730483）。",
        "",
        "`connect` の一覧:",
        "",
        _stmts,
        "",
        "結果の区分: 接続の数は Python の正規表現（手元で実行）。部品の式は読んだだけで、OpenModelica の結果ではない。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に固有の実行できるモデルは無い

    この章が数える `RCComponents`・`HeatCapacityComponents`・`SpringMassComponents` は、CI の `openmodelica` ジョブが `package.mo` から checkModel と simulate を動かしている。時間応答は 05 章・08 章のノートが、RC・ばね質点・熱容量の手書き版について omc で実行し、CI の記録と照合している。

    部品版の同じ値をここで照合しても新しい確認にならないので、ボタンも omc のセルも置かない。この章で OpenModelica に頼る数は、checkModel が印字する式と変数の数（CI、run 46891730483）だけで、上の対話に並べた。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 04](../../book/exercises/04.md): 接続集合 / 符号と数 / 基準電位 / 誤りの指摘 / 発展（SpringMassComponents）。

    「接続集合」「発展」は、上の対話 1・2 で大きさと式の数を見ながら考えられる。
    """)
    return


if __name__ == "__main__":
    app.run()
