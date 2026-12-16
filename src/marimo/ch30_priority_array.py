import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、BACnet の優先度配列（`adapters.MockAnalogOutput`、メモリ上の 16 段のモック）と、その出力を 28 章の一室の定常の式に入れる計算で、実行できる Modelica のモデルは無い。温度を扱う Modelica のモデルは 10 章（RoomControl）。このノートはソケットを開かず、通信もしない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_register_encoding as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 30 BACnet の優先度配列：書込み・解除の順と Present_Value

    本文: [30 BACnet の優先度配列](../../book/chapters/30-bacnet.md)。演習: [演習 30](../../book/exercises/30-bacnet.md)。

    学習目標

    - BACnet の点をオブジェクトとプロパティで指し、Modbus のレジスタの番地との違いを説明できる。
    - 16 段の優先度配列に書込みと解除（NULL）を順に行い、Present_Value を表で追える。
    - 28 章の PID の出力を BACnet の点に書いたとき、優先度が低いと上書きされて効かない理由を、数値で説明できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_register_encoding.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    出力の点に、手動の上書き・PID・スケジュールが同時に書く。**どの値が Present_Value になり、書き手はそれをどう知るか。**

    BACnet は番地ではなく、種類と番号を持つオブジェクト（`analog-output,3`）とプロパティ（`present-value`）で点を指す。出力には 16 段の優先度配列があり、番号が小さい段が優先される。このノートは実機とも通信せず、ソケットも開かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 3 つの規則

    1. 値を持つ段のうち、番号が最も小さい段の値が Present_Value になる。
    2. NULL を同じ段に書くと、その段の指令が解除される。
    3. 16 段が全部空なら、Relinquish_Default が Present_Value になる（このノートのモックは 0.0 を返す）。

    値 0 を書くのは指令で、解除ではない。名前がある段は 1（Manual-Life Safety）、2（Automatic-Life Safety）、5（Critical Equipment Control）、6（Minimum On/Off）、8（Manual Operator）で、ほかは Available。制御ループがどの段を使うかは一次情報で確かめていない【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _rows = "\n".join(
        f"    | {r[0]} | `{r[1]}` | `{r[2]}` | {r[3]} | {r[4]:.1f} |" for r in base["pa"][1:]
    )
    mo.md(f"""
    ## スライド 3: 書込みと解除の順

    | 手順 | 操作 | 埋まっている段 | 効く段 | Present_Value |
    | --- | --- | --- | --- | --- |
    {_rows.strip()}

    手順 3 の 12 は隠れる。手順 4 の 0.0 は指令で、段 4 は埋まったまま。手順 5 の解除で 0.4 に戻る。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _rows = "\n".join(
        f"    | {r[0]} | `{r[1]}` | `{r[2]}` | {r[4]} | {r[5]} |" for r in base["pid"]
    )
    mo.md(f"""
    ## スライド 4: PID の出力を書く（28 章の一室）

    20 ℃ を保つ u は 0.5。定常の室温は `T = Tout + Qmax*u/G`（Tout = 5 ℃、Qmax = 3000 W、G = 100 W/K）。

    | 場合 | 書込み | 埋まっている段 | Present_Value | 室温 ℃ |
    | --- | --- | --- | --- | --- |
    {_rows.strip()}

    B では運転員の 8（0.2）が PID の 12（0.5）に勝つ。PID から見た偏差は 9.0 K。PID が使う段は、この教材の仮の選び（12）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _rows = "\n".join(f"    | {label} | {msg} |" for label, msg in base["rejected"])
    mo.md(f"""
    ## スライド 5: モックが拒否する書込み

    | 入力 | モックのメッセージ |
    | --- | --- |
    {_rows.strip()}

    これはモックの内部の検査で、実機の BACnet が返すエラーの種類や文言とは別（実機は未実行）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | 優先度配列の表、PID の例、拒否される書込み | 実行した（手元、Python のメモリ上のモック） |
    | `analog-input,1` の ReadProperty（21.5 ℃） | loopback（127.0.0.1 の UDP、BACpypes3）。CI の `protocols` ジョブ。手元では未実行 |
    | WriteProperty の優先度、Relinquish_Default の読取り | 未実行 |
    | 実機・他社の BACnet 機器 | 未実行 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [30 BACnet の優先度配列](../../book/chapters/30-bacnet.md)
    - 図解（優先度配列、書込みと解除の表、PID の例）: [ch30-priority-array.html](../../book/figures/explainers/ch30-priority-array.html)
    - 図と数値の元: `src/Python/figures/fig_register_encoding.py`、`data/register-encoding/priority_steps.csv`、`pid_override.csv`、`rejected_writes.csv`
    - 呼んでいる既存のコード: `src/Python/controls/adapters.py`（`MockAnalogOutput`。読むだけ）

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n書込みの手順ごとの Present_Value と段 4・8・12 の値（`data/register-encoding/priority_steps.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/register-encoding/priority_steps.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch30-priority-array.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch30-priority-array-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch30-priority-array"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    ops = ["書込み", "解除"]
    prios = [str(p) for p in range(1, 17)]
    row_ops = mo.ui.array([mo.ui.dropdown(ops, value="書込み", label=f"{i + 1} 手目") for i in range(4)])
    row_prios = mo.ui.array([mo.ui.dropdown(prios, value=v, label="優先度") for v in ("8", "4", "12", "4")])
    row_values = mo.ui.array([mo.ui.slider(0.0, 1.0, step=0.1, value=v, label="値") for v in (0.4, 0.8, 0.5, 0.0)])
    mo.vstack([
        mo.md("## 対話: 優先度と値を選んで書き込み・解除する\n\n4 手までの書込み（または解除）を順に `MockAnalogOutput` に行う。解除のときは値を使わない。メモリ上の計算で、ソケットは開かず、通信しない。既定は 8 に 0.4、4 に 0.8、12 に 0.5、4 に 0.0。"),
        mo.hstack([row_ops.vstack(), row_prios.vstack(), row_values.vstack()], justify="start"),
    ])
    return row_ops, row_prios, row_values


@app.cell(hide_code=True)
def _(fig, mo, row_ops, row_prios, row_values):
    writes = [
        (int(p), None if op == "解除" else round(float(v), 1))
        for op, p, v in zip(row_ops.value, row_prios.value, row_values.value)
    ]
    result = fig.priority_run(writes)
    table = "\n".join(f"    | {r[0]} | `{r[1]}` | `{r[2]}` | {r[3]} | {r[4]:.1f} |" for r in result).strip()
    final = result[-1][4]
    temp = fig.steady_temperature(final)
    mo.md(f"""
    | 手順 | 操作 | 埋まっている段 | 効く段 | Present_Value |
    | --- | --- | --- | --- | --- |
    {table}

    最後の Present_Value は {final:.1f}。これを 28 章の一室の操作量 u に使うと、定常の室温は {temp:.1f} ℃（目標 20 ℃ に必要な u は 0.5）。全部空のとき 0.0 になるのは、このモックの決めで、実機の Relinquish_Default の値は機器の設定による【未確認】。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、BACnet の優先度配列（メモリ上の 16 段のモック）と、その出力を 28 章の一室の定常の式に入れる計算。実行できる Modelica のモデルは無い。温度を扱う Modelica のモデル（`RoomControl`）は 10 章のノートで、ボタンを押したときだけ `omc` が動く。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。WriteProperty の優先度、実機、他社の BACnet 機器との通信は未実行。`analog-input,1` の ReadProperty の loopback は `tests/test_protocol_loopback.py`（CI の `protocols` ジョブ）が確かめる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 30](../../book/exercises/30-bacnet.md): 優先度配列 / 実行 / PID の上書き / 室温の逆算 / 結果の区分 / 誤りの指摘 / 発展（拒否される入力）。

    「優先度配列」と「PID の上書き」は、上の対話で優先度と値を変えて確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
