import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、AixLib の package.mo・README・ThermalZones/ReducedOrder/RC のファイルと OpenModelica の試験ページを読んだ結果（配布元のファイルは取得し、要約を経由して読んだ、要旨のみ。試験ページは表を直接読んだ）と、11 章・10 章と同じ配管・1R1C の Python の算術。AixLib の例 1 つは手元と CI の ibpsa-aixlib ジョブで実行した（SDF・Modelica_DeviceDrivers は入れていない）。この notebook から動かせるモデルは無い。新しい .mo は足していない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_pipe_heat_transport as fig

    # 10 章の一室（book/chapters/10-building-thermal.md）。ここで外部には取りに行かない
    C_ROOM = 1.0e6   # J/K
    G_ROOM = 100.0   # W/K
    return C_ROOM, G_ROOM, common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 13 AixLib：低次の建物モデルと HVAC の部品、追加の依存の読み方

    本文: [13 AixLib：低次の建物モデルと HVAC の部品、追加の依存の読み方](../../book/chapters/13-aixlib.md)。演習: [演習 13](../../book/exercises/13-aixlib.md)。

    学習目標

    - AixLib の開発元・中身・ライセンスを、配布元の記述を挙げて説明できる。
    - 低次（ReducedOrder）と高次（HighOrder）の建物モデルを、三つの基準で比べて選べる。
    - 追加の依存（SDF、Modelica_DeviceDrivers）と、OpenModelica で使えるかどうかを、「配布元の記述」「第三者の試験ページ」「自分で実行した結果」に分けて書ける。
    - 配管の流量が下がると遅れが長くなり熱が減ることを、11 章の式で計算できる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    AixLib は IBPSA の派生の 1 つで、建物の低次・高次のモデルと HVAC の部品を持つ。

    **では、低次と高次をどう選ぶか。`uses` の追加の依存は何か。OpenModelica で使えると、どこまで書けるか。**
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: AixLib とは

    | 項目 | 読み取った内容（2026-12-02、要旨のみ） |
    | --- | --- |
    | 開発元 | RWTH Aachen University の E.ON Energy Research Center |
    | 説明 | 建物の性能シミュレーションのための Modelica モデルライブラリ。HVAC 系と、高次・低次の建物モデル |
    | 版 | 3.0.1（main の package.mo、最新のリリース v3.0.1 は 2026-06-23） |
    | ライセンス | 3-clause BSD（README）。一部の C 関数は別の BSD 系ライセンス |
    | IBPSA | README に記述は見つからなかった。派生の関係は 12 章 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 3: 低次か高次か（三つの基準）

    1. 計算時間。要素と状態が増えると増える。
    2. 必要な時空間分解能。室内の分布や短い時間の応答が要るか。
    3. 同定に必要な測定値の量。R と C が増えるほど、同定する値が増える。

    配布元の記述ではなく、この教材の整理。
    """)
    return


@app.cell(hide_code=True)
def _(C_ROOM, G_ROOM, mo):
    _r = 1.0 / G_ROOM
    mo.md(f"""
    ## スライド 4: 次数と時定数

    10 章の 1R1C（C = {C_ROOM / 1e6:g}e6 J/K、G = {G_ROOM:.0f} W/K）は、R = 1/G = {_r:.2f} K/W、tau = R*C = {_r * C_ROOM:.0f} s。C が 1 つで状態も 1 つ。

    AixLib の `OneElement` は外壁の C を `nExt` 個、R を `nExt + 1` 個（`RExt[nExt]` と `RExtRem`）、窓の R を 1 個持つ。室内空気の容量が状態に入るかは、宣言から確かめていない【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: OpenModelica で使えるか

    | 区分 | 内容 |
    | --- | --- |
    | 配布元の記述 | package.mo と UsersGuide は「Dymola でしか試験していない」。README は OpenModelica のバッジだけ |
    | 第三者の試験ページ | OpenModelica 1.27.2 で AixLib 3.0.1 は全 1172 モデル、フロントエンド 1131、コンパイル 1122、シミュレーション 1025、検証 0。無効 13 |
    | この教材 | 例 1 つ（`SimpleRoomOneElement`）を手元で実行（OpenModelica 1.27.2、2026-12-03）。SDF・Modelica_DeviceDrivers は入れず通った。CI の `ibpsa-aixlib` ジョブが同じ検査を回す |

    段階を通ったことと、結果が正しいことは別。AixLib が「動く」とは書かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    - `uses`・版・ライセンス・パッケージ名・RC の宣言: 配布元のファイルを取得して要約を経由して読んだ（要旨のみ）。
    - 試験ページの数: 第三者（OpenModelica 側）の結果。再現していない。
    - 配管の熱・遅れ、1R1C の R と tau: 11 章・10 章と同じ Python の計算（手元で実行）。
    - `SimpleRoomOneElement` の 1 年: 手元で実行。部屋全体のエネルギー収支は流れた量の 0.1 % 以内（差は 0.006 %）で閉じ、空気の容量も効いていた（13 章の表）。
    - `OneElement` の応答が 1R1C とどれだけ違うか: 比較していないので書けない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    低次・高次の選び方、`uses` の読み方、OpenModelica の三つの区分、地区配管をどちらのモデルが持つか、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [13 AixLib：低次の建物モデルと HVAC の部品、追加の依存の読み方](../../book/chapters/13-aixlib.md)
    - 図解: [ch13-aixlib-order-and-uses.html](../../book/figures/explainers/ch13-aixlib-order-and-uses.html)
    - 数値の元: `src/Python/figures/fig_pipe_heat_transport.py`（11 章のモジュール。この章では変えていない）、`data/pipe-heat-transport/flows.csv`
    - 配布元の読み取りの出どころ: 本文の「制約と出典」の [110]〜[118]

    手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n配管の輸送遅れと質量流量（`data/pipe-heat-transport/delay_vs_flow.svg`。11 章と同じファイル。流量が小さいほど遅れが急に長くなる）。"),
        mo.Html((common.ROOT / "data/pipe-heat-transport/delay_vs_flow.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch13-aixlib-order-and-uses.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch13-aixlib-order-and-uses-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch13-aixlib-order-and-uses"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    flow = mo.ui.slider(0.1, 20.0, step=0.1, value=1.0, label="質量流量 (kg/s)")
    n_ext = mo.ui.slider(1, 5, step=1, value=3, label="外壁の RC の数 nExt")
    mo.vstack([
        mo.md("## 対話: 流量を動かし、nExt を動かす\n\n流量を動かすと、11 章の配管（L = 10 m、D = 0.05 m、dT = 10 K）の熱と遅れが変わる。nExt を動かすと、`OneElement` の宣言から読む C・R の数が変わる。"),
        mo.hstack([flow, n_ext]),
    ])
    return flow, n_ext


@app.cell(hide_code=True)
def _(fig, flow, mo):
    _m = flow.value
    _q = fig.heat_flow(_m, 10.0)
    _tau = fig.delay(_m)
    mo.md(f"""
    | 流量 | 熱（dT = 10 K、cp = {fig.CP:.0f}） | 輸送遅れ |
    | --- | --- | --- |
    | {_m:.1f} kg/s | {_q / 1000:.3f} kW | {_tau:.2f} s |

    結果の区分: Python の計算（実行した）。流量が 1/10 になると、熱は 1/10、遅れは 10 倍。遅れは配管の長さに比例し、地区の配管の長さには読み替えない。
    """)
    return


@app.cell(hide_code=True)
def _(C_ROOM, G_ROOM, mo, n_ext):
    _n = n_ext.value
    mo.md(f"""
    | モデル | C の数 | R の数 | 状態（壁の蓄熱） |
    | --- | --- | --- | --- |
    | 10 章の 1R1C（tau = {C_ROOM / G_ROOM:.0f} s） | 1 | 1 | 1 |
    | `OneElement`（nExt = {_n}） | {_n}（`CExt`） | {_n + 1}（`RExt` と `RExtRem`）。窓の `RWin` が別に 1 | {_n} |

    読み方: 壁の蓄熱で状態は {_n} 個、空気の容量を足すと {_n + 1} 個で、時定数は最大 {_n + 1} 個。室内空気の容量が状態に入るかは、宣言からは【未確認】だが、1 年の実行では空気の収支も成り立ち、容量は効いていた。AixLib のパラメータの値は決めておらず、1R1C との応答の比較はしていない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、AixLib の `package.mo`・README・RC の宣言と OpenModelica の試験ページを読んだ結果と、Python の算術。AixLib の例 `SimpleRoomOneElement` は手元で実行し（CI の `ibpsa-aixlib` ジョブが同じ検査を回す。`src/Modelica/external/README.md`）、SDF・Modelica_DeviceDrivers は入れていない。この notebook から実行できるモデルは無い。

    したがって、ここにはボタンも記録済みの Modelica の値の再実行も置かない。「AixLib が OpenModelica で動くか」は、1 例が通っただけで言えない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 13](../../book/exercises/13-aixlib.md): 比較基準 / 配布元の記述 / 部分負荷の配管 / 次数と時定数 / uses と試験ページ / 誤りの指摘 / 発展（地区配管をどのモデルに持たせるか）。

    「部分負荷の配管」「次数と時定数」は、上のスライダーで答えを確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
