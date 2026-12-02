import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の最初の図は Python の Euler と解析解の比較で、実行できる Modelica のモデルは無い。Modelica の RC を omc で動かすボタンは 05 章のノートにあるので、ここには置かない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_numerics as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 01 Modelicaの全体像と学習経路

    本文: [01 Modelicaの全体像と学習経路](../../book/chapters/01-learning-path.md)。演習: [演習 01](../../book/exercises/01.md)。

    学習目標

    - Modelica の記述から結果までの流れ（物理の仮定、部品と方程式、翻訳、シミュレーション、検証）を順に説明できる。
    - `data/basics/basics.svg` の 2 本の線（青が陽 Euler、赤が解析解）と軸と単位を読み、何と何を比べた図かを説明できる。
    - 3 つのコースから自分の経路を選び、章の地図から次に開く章・図解・ノートを決められる。
    """)
    return


@app.cell(hide_code=True)
def _(fig):
    # 数値は basics.simulate（fig_numerics が import している）の計算。ここでは作り直さない
    rows = fig.simulate(dt=0.02)
    peak = max(rows, key=lambda r: abs(r[1] - r[2]))
    one = rows[50]
    return one, peak, rows


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: このノートの開き方

    - このノートは marimo で開く。`marimo run` はアプリとして、`marimo edit` はコードも見ながら編集する。
    - **スライダー**を動かすと、図のモジュールがその場で計算し直す。リポジトリのファイルは書き換わらない。
    - **ボタン**（`.mo` を実行するノートにだけある）は、押したときだけ `omc` が一時フォルダでモデルを動かす。開いただけでは動かない。`omc` が無い機械では「未実行」と記録済みの値だけが出る。
    - この 01 章のノートに実行できるモデルは無い。ボタンは 05 章のノートにある。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 記述から結果まで

    物理の仮定 → 部品と方程式 → 翻訳と初期化 → シミュレーション → **結果と検証**

    曲線が描けることと、物理的に正しいことは別。最初の図は、解析解のある最小のモデル（RC 回路）で、いちばん最後の段（検証）を先に体験する。
    """)
    return


@app.cell(hide_code=True)
def _(mo, one, peak, rows):
    mo.md(f"""
    ## スライド 3: 最初の図が比べているもの

    R = C = V = 1 の RC 回路の電圧 `v` を、陽 Euler（`v_next = v + dt*(1-v)`、dt = 0.02 s）と解析解 `1-exp(-t)` で 5 s 計算する。

    | 項目 | 値 |
    | --- | --- |
    | 行数（0〜5 s） | {len(rows)} |
    | t = {one[0]:g} s の Euler | {one[1]:.5f} V |
    | t = {one[0]:g} s の解析解 | {one[2]:.5f} V |
    | 最大の差（t = {peak[0]:g} s） | {abs(peak[1] - peak[2]):.5f} V |
    """)
    return


@app.cell(hide_code=True)
def _(mo, peak):
    mo.md(f"""
    ## スライド 4: 図の読み方

    横軸は時間（0〜5 s、1 s = 100 px）、縦軸は電圧（0〜1 V、1 V = 180 px）。目盛りの数字は図に無い。

    **青が陽 Euler、赤が解析解**。最大の差 {abs(peak[1] - peak[2]):.5f} V は縦の約 {abs(peak[1] - peak[2]) * 180:.1f} px で、線の太さより小さいので 2 本は重なって見える（赤が後から描かれ、重なる所は赤が上）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 3 つのコース

    - 初級: 01 → 02 → 03 → 04 → 05 → 07 → 08 → 10
    - 建築設備実務: 初級 → 06 → 09 → 11〜16 → 20〜22 → 28〜33
    - 連成・研究: 実務 → 23〜27 → 34〜36

    図解とノートがあるのは、組み直した 02〜17・20〜22・25・28〜33・36 章（27 章。01 章自身にもある）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    この章の数値は Python の計算（実行した）だけ。OpenModelica の結果ではない。OpenModelica の `RC` との比較は 05 章（数値例 3、CI の記録）。実機・実 FMU・実測は扱わない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [01 Modelicaの全体像と学習経路](../../book/chapters/01-learning-path.md)
    - 図解（図の読み方と経路の地図）: [ch01-learning-path.html](../../book/figures/explainers/ch01-learning-path.html)
    - 数値の元: `src/Python/examples/basics.py`、`data/basics/basics.csv`（このノートは書き換えない）。誤差と刻みの図は `src/Python/figures/fig_numerics.py`（05 章）
    - 誤差と刻みを詳しく見るノート: `src/marimo/ch05_euler_stability.py`

    手を動かす所は、下の「対話」の 1 つ。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n最初の図（`data/basics/basics.svg`。青が Euler、赤が解析解）。"),
        mo.Html((common.ROOT / "data/basics/basics.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch01-learning-path.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch01-learning-path-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch01-learning-path"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    dt_ms = mo.ui.slider(5, 100, step=5, value=20, label="刻み dt (ms)")
    mo.vstack([mo.md("## 対話: 刻み dt を動かす\n\n`basics.simulate` で再計算する（既定は 20 ms で、最初の図と同じ）。"), dt_ms])
    return (dt_ms,)


@app.cell(hide_code=True)
def _(dt_ms, fig, mo):
    _dt = dt_ms.value / 1000
    _rows = fig.simulate(dt=_dt)
    _i = min(round(1 / _dt), len(_rows) - 1)
    _err = max(abs(_a - _b) for _, _a, _b in _rows)
    mo.md(f"""
    | 項目 | いまの設定 |
    | --- | --- |
    | 刻み dt s | {_dt:g} |
    | 行数（0〜5 s） | {len(_rows)} |
    | t = {_rows[_i][0]:g} s の Euler と解析解の差 V | {abs(_rows[_i][1] - _rows[_i][2]):.3g} |
    | 最大の差 V | {_err:.3g} |
    | 最初の図（1 V = 180 px）での縦の長さ px | {_err * 180:.2g} |

    結果の区分: Python の計算（実行した）。OpenModelica の結果ではない。刻みを小さくすると差は dt にほぼ比例して小さくなる（理由は 05 章）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行

    この章のノートに実行できるモデルは無い。Modelica の `RC`（R = C = V = 1）を `omc` で 5 s 動かして解析解と比べるボタンは、[05 のノート](ch05_euler_stability.py)（`src/marimo/ch05_euler_stability.py`）にある。同じ RC を 01 章でも二重に照合しないため。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 01](../../book/exercises/01.md): 図の軸を読む / 手計算の Euler / 出力の比較 / 誤りの指摘 / 経路を選ぶ / 発展（予測、計算、比較）。

    「図の軸を読む」は、上のスライダーで 0.7 px の見積もりを確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
