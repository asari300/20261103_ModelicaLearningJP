import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/solvers/experiments.py と rk.py）で、実行できる Modelica のモデルは無い。OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 次数と精度: 刻みを半分にすると誤差はどう減るか

    ページ: [L1-4 次数と精度](../../book/deep-dive/solvers/l1-4-order-accuracy.md)、[L2-1 ルンゲ＝クッタ法と Butcher 表](../../book/deep-dive/solvers/l2-1-runge-kutta-butcher.md)。

    - 動かすもの: 方法（Euler・Heun・RK4・Dormand–Prince 5(4)）と、刻みを何回半分にするか。
    - 見るもの: 刻みと最大誤差の両対数の図、行ごとの傾き（観測した次数）。
    - 確かめること: n 次の方法は、刻みを半分にすると誤差が約 2⁻ⁿ になる。刻みを小さくしすぎると丸め誤差の床で傾きが崩れる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = dd.order_rows([dd.ORDER_TABLES[n] for n in dd.ORDER_DEFAULT], dd.ex.HALVINGS)
    _r = _rows[3]
    mo.md(f"""
    ## スライド 1: 問い

    RC の階段応答（`der(v) = 1 - v`、5 s）を、刻み dt の固定刻みで解く。**刻みを半分にすると、誤差はどれだけ減るか。**

    例: dt = {_r["dt"]:g} s（{_r["steps"]} 歩）の最大誤差は、Euler {dd.fmt(_r["err"]["Euler"])}、Heun {dd.fmt(_r["err"]["Heun"])}、RK4 {dd.fmt(_r["err"]["RK4"])} V。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = dd.order_rows([dd.ORDER_TABLES[n] for n in dd.ORDER_DEFAULT], dd.ex.HALVINGS)
    _r = _rows[5]
    mo.md(f"""
    ## スライド 2: 傾きが次数

    刻みを半分にした 1 行上との比の `log2` が、観測した次数。dt = {_r["dt"]:g} s では Euler {_r["order"]["Euler"]:.3f}、Heun {_r["order"]["Heun"]:.3f}、RK4 {_r["order"]["RK4"]:.3f}。

    次数は、方法が満たす次数条件（Butcher 表から作る式）で決まる。この 3 方法は段数と次数が同じ（1・2・4）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = dd.order_rows([dd.ORDER_TABLES[n] for n in dd.ORDER_DEFAULT], dd.ex.HALVINGS)
    _last = _rows[-1]
    mo.md(f"""
    ## スライド 3: 小さくしすぎると床にぶつかる

    dt = {_last["dt"]:g} s まで下げると、RK4 の誤差は {dd.fmt(_last["err"]["RK4"])} V で、浮動小数点の丸めの床（約 1e-15）に着く。傾きは {_last["order"]["RK4"]:.3f} に崩れる。Euler と Heun はまだ床の上で、傾きは 1 と 2 のまま。

    精度は、刻みを小さくすれば無限に上がるわけではない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _work = {m.name: dd.ex.evaluations_for(m) for m in dd.ex.METHODS}
    mo.md(f"""
    ## スライド 4: 同じ精度の費用

    誤差 {dd.ex.TARGET:g} V 以下に必要な右辺の評価回数（全体）は、Euler {_work["Euler"][1]}、Heun {_work["Heun"][1]}、RK4 {_work["RK4"][1]} 回。目標がこれだけ厳しいと、1 歩が重くても次数が高い方法のほうが総費用は小さい（目標を 0.1 V まで緩め、刻みの上限が 0.5 s だと、RK4 は 40 回、Euler は 20 回で逆になる。目標が厳しいほど高次が得）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    次数条件・Butcher 表・誤差の式はページにある。ここでは繰り返さない。

    - ページ: [L1-4](../../book/deep-dive/solvers/l1-4-order-accuracy.md)、[L2-1](../../book/deep-dive/solvers/l2-1-runge-kutta-butcher.md)
    - 計算: `src/Python/solvers/experiments.py`（`max_error`、`order_table`）、`src/Python/solvers/rk.py`（`Table`、`integrate`）
    - 数値の元: `data/solvers/order_slopes.csv`、`work_for_error.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    methods = mo.ui.multiselect(options=list(dd.ORDER_TABLES), value=list(dd.ORDER_DEFAULT), label="方法")
    rows = mo.ui.slider(2, len(dd.ex.HALVINGS), step=1, value=len(dd.ex.HALVINGS), label="刻みを半分にする回数 + 1（行数）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話: 方法と刻みの範囲を選ぶ\n\n最初の行は dt = 0.5 s。1 行進むごとに刻みが半分になる。既定の 3 方法 × 11 行は、ページの `order_slopes.csv` と同じ。"),
        methods,
        rows,
    ])
    return methods, rows


@app.cell(hide_code=True)
def _(dd, methods, mo, rows):
    mo.stop(not methods.value, mo.md("方法を 1 つ以上選んでください。"))
    _tables = [dd.ORDER_TABLES[n] for n in methods.value]
    _rows = dd.order_rows(_tables, dd.ex.HALVINGS[: rows.value])
    _head = "| dt s | 歩数 | " + " | ".join(f"{t.name} 誤差 V | 傾き" for t in _tables) + " |"
    _sep = "| --- | --- | " + " | ".join("--- | ---" for _ in _tables) + " |"
    _lines = "\n".join(
        f"| {r['dt']:.10g} | {r['steps']} | " + " | ".join(
            f"{r['err'][t.name]:.6g} | {'' if r['order'][t.name] is None else format(r['order'][t.name], '.3f')}" for t in _tables) + " |"
        for r in _rows)
    mo.vstack([
        mo.md("\n".join([_head, _sep, _lines]) + "\n\n傾き = 1 行上の誤差 ÷ この行の誤差の `log2`。次数 p の方法なら p に近づく。"),
        mo.Html(dd.order_chart(_rows, _tables)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV（data/solvers/order_slopes.csv）との照合。既定（3 方法・11 行）の全セルを比べる
    _csv = dd.csv_rows("solvers/order_slopes.csv")
    _rows = dd.order_rows([dd.ORDER_TABLES[n] for n in dd.ORDER_DEFAULT], dd.ex.HALVINGS)
    _bad = [
        r["dt"] for r, c in zip(_rows, _csv)
        if any(f"{r['err'][n]:.6g}" != c[f"max_error_{n.lower()}_v"] for n in dd.ORDER_DEFAULT)
    ]
    mo.md(f"""
    ## ページの数字との照合

    既定の 3 方法 × {len(_csv)} 行の最大誤差を `order_slopes.csv` と比べた結果: 一致しない行 {len(_bad)} 件（0 なら全行が一致）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。05 章の RC の実行は `ch05_euler_stability.py` にある。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 刻みを自動で決める: [L1-6 刻み制御と許容誤差](../../book/deep-dive/solvers/l1-6-step-control.md)（ノート `dd_solver_step_control.py`）
    - 安定領域: [L2-3](../../book/deep-dive/solvers/l2-3-stability-regions.md)（ノート `dd_solver_stability.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
