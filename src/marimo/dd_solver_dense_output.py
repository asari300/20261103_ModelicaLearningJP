import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の実験（src/Python/solvers/dense_out.py）で、実行できる Modelica のモデルは無い。OpenModelica の `-lv` やイベントの検出は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver_extra as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 密出力: 出力点の数と評価回数、イベント時刻の誤差

    ページ: [L2-9 連続拡張と密出力](../../book/deep-dive/solvers/l2-9-dense-output.md)（前提: [L2-2 Dormand–Prince 5(4)](../../book/deep-dive/solvers/l2-2-dormand-prince.md)）。

    - 動かすもの: 固定刻み h（歩の内側の補間誤差）、出力点の数と許容誤差 rtol、イベント時刻の rtol。
    - 見るもの: 線形・3 次 Hermite・4 次の連続拡張の最大誤差、出力点で刻みを切る場合と密出力の f 評価の数、割線法と連続拡張での二分法の時刻の誤差。
    - 確かめること: 連続拡張の誤差は線形補間より桁違いに小さい。密出力の評価回数は出力点の数によらない。イベント時刻は連続拡張で数桁よく求まり、追加の f 評価は要らない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _e = dd.interp_errors(0.1)
    mo.md(f"""
    ## スライド 1: 問い

    可変刻みの積分器は、解析の都合で刻みを決める。**出力が 0.02 s ごとに欲しいとき、刻みをそれに合わせて切るのか、歩の内側を補間するのか。**

    刻み h = 0.1 s（λ = 5）の歩の内側の最大誤差: 線形補間 {dd.fmt(_e["linear"], 3)}、3 次 Hermite {dd.fmt(_e["hermite"], 3)}、Dormand–Prince の 4 次の連続拡張 {dd.fmt(_e["dense"], 3)}。節点の誤差は {dd.fmt(_e["node"], 3)}。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _a, _b = dd.outputs_row(10, 1e-6), dd.outputs_row(1000, 1e-6)
    mo.md(f"""
    ## スライド 2: 出力点の数と評価回数

    t = 20 s まで、rtol = 1e-6・atol = 1e-9。出力点が 10 個 → 1000 個で、出力点で刻みを切ると f 評価は {_a["stop"]["evaluations"]} → {_b["stop"]["evaluations"]}。密出力は {_a["dense"]["evaluations"]} → {_b["dense"]["evaluations"]}（同じ）。

    刻みを切ると、出力点が解析に必要な刻みより密になった所で、歩数が出力点の数になる。密出力なら、積分は解析の都合だけで進む。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _e = dd.event_row(1e-6)
    mo.md(f"""
    ## スライド 3: イベントの時刻

    y が 0.5 を下に横切る時刻を、それを含む歩の中で探す。rtol = 1e-6 で、節点の値を結ぶ割線法の時刻の誤差は {dd.fmt(_e["secant"][0], 3)} s、連続拡張の上での二分法は {dd.fmt(_e["dense"][0], 3)} s。どちらも同じ {_e["secant"][1]} 回の f 評価で（探索の間に f は呼ばない）、誤差は約 {_e["secant"][0] / _e["dense"][0]:.0f} 倍違う。

    イベントの検出は、連続拡張があると、刻みを切らずに歩の内側で時刻を絞れる（[L1-7](../../book/deep-dive/solvers/l1-7-dae-events.md)）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    連続拡張の係数の行列・節点を結ぶ条件・FSAL との関係はページにある。ここでは繰り返さない。

    - ページ: [L2-9](../../book/deep-dive/solvers/l2-9-dense-output.md)
    - 計算: `src/Python/solvers/dense_out.py`（`fixed_errors`、`integrate_outputs`、`level_event`、`dense`、`hermite`）
    - 数値の元: `data/solver-extra-a/dense_interp.csv`、`dense_outputs.csv`、`dense_events.csv`

    手を動かす所は「対話」の 3 つ。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    h = mo.ui.slider(steps=sorted(dd.DENSE_STEPS), value=0.1, label="固定刻み h（s）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 歩の内側の補間の誤差\n\n`y' = -5(y - cos t) - sin t`、t = 2 s まで。h を半分にして、誤差がどれだけ減るかを見る（線形補間は約 4 分の 1、連続拡張はそれよりずっと大きく減る）。"),
        h,
    ])
    return (h,)


@app.cell(hide_code=True)
def _(dd, h, mo):
    _e = dd.interp_errors(h.value)
    _rows = [(name, dd.fmt(_e[k], 3)) for name, k in (("線形補間", "linear"), ("3 次 Hermite", "hermite"), ("4 次の連続拡張", "dense"), ("節点（歩の端）", "node"))]
    mo.vstack([
        mo.md(dd.tbl(["補間", f"h = {h.value:g} s の最大誤差"], _rows)),
        mo.md(f"連続拡張の誤差は、線形補間の {_e['linear'] / _e['dense']:.0f} 分の 1、3 次 Hermite の {_e['hermite'] / _e['dense']:.1f} 分の 1。"),
        mo.Html(dd.interp_chart(h.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    count = mo.ui.slider(steps=list(dd.DENSE_COUNTS), value=100, label="出力点の数（t = 20 s まで等間隔）", show_value=True, full_width=True)
    rtol = mo.ui.dropdown(options={dd.rl(x): x for x in dd.DENSE_RTOLS}, value="1e-6", label="相対許容誤差 rtol（atol = 1e-3 × rtol）")
    mo.vstack([
        mo.md("## 対話 2: 出力点の数と評価回数\n\n既定は 100 点、rtol = 1e-6。出力点で刻みを切る方法と、密出力で補間する方法の f 評価を比べる。"),
        count,
        rtol,
    ])
    return count, rtol


@app.cell(hide_code=True)
def _(count, dd, mo, rtol):
    _r = dd.outputs_row(count.value, rtol.value)
    _s, _d = _r["stop"], _r["dense"]
    mo.vstack([
        mo.md(dd.tbl(["方法", "試行", "f 評価", "出力点での最大誤差"],
                     [("出力点で刻みを切る", _s["attempts"], _s["evaluations"], dd.fmt(_s["max_error"], 3)), ("密出力（刻みは自由）", _d["attempts"], _d["evaluations"], dd.fmt(_d["max_error"], 3))])),
        mo.md(f"切る方法の f 評価は密出力の {_s['evaluations'] / _d['evaluations']:.2f} 倍。密出力の出力点での誤差は、刻みを切る方法より大きいことがある（補間の誤差が加わる）。"),
        mo.Html(dd.outputs_chart(count.value, rtol.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    ev_rtol = mo.ui.dropdown(options={dd.rl(x): x for x in dd.DENSE_RTOLS}, value="1e-6", label="相対許容誤差 rtol（atol = 1e-3 × rtol）")
    mo.vstack([
        mo.md("## 対話 3: イベント時刻の誤差\n\ny(0) = 2 から下がって 0.5 を横切る時刻（約 π/3 s）を、探索の歩の中で求める。"),
        ev_rtol,
    ])
    return (ev_rtol,)


@app.cell(hide_code=True)
def _(dd, ev_rtol, mo):
    _e = dd.event_row(ev_rtol.value)
    mo.md(dd.tbl(["方法", "時刻の誤差 s", "f 評価（歩の終わりまで）", "歩 s"],
                 [("割線法（節点の値）", dd.fmt(_e["secant"][0], 3), _e["secant"][1], f"{_e['secant'][2]:.4g}"), ("二分法（連続拡張）", dd.fmt(_e["dense"][0], 3), _e["dense"][1], f"{_e['dense'][2]:.4g}")]))
    return


@app.cell(hide_code=True)
def _(count, dd, ev_rtol, h, mo, rtol):
    # ページの CSV（data/solver-extra-a/）との照合
    _i = dd.pick(dd.csv_rows("solver-extra-a/dense_interp.csv"), h_s=f"{h.value:g}")
    _e = dd.interp_errors(h.value)
    _o = dd.pick(dd.csv_rows("solver-extra-a/dense_outputs.csv"), outputs=count.value) if rtol.value == 1e-6 else None
    _r = dd.outputs_row(count.value, rtol.value)
    _v = dd.pick(dd.csv_rows("solver-extra-a/dense_events.csv"), rtol=dd.rl(ev_rtol.value))
    _ev = dd.event_row(ev_rtol.value)
    mo.md(f"""
    ## ページの数字との照合

    - `dense_interp.csv`: 計算 線形 {dd.g6(_e["linear"])}・Hermite {dd.g6(_e["hermite"])}・連続拡張 {dd.g6(_e["dense"])}、CSV は {"（この h は CSV に無い）" if _i is None else f"{_i['linear_max']}・{_i['hermite_max']}・{_i['dense_max']}"}。
    - `dense_outputs.csv`（rtol = 1e-6 のとき）: 計算 切る {_r["stop"]["evaluations"]}・密 {_r["dense"]["evaluations"]}、CSV は {"（この点数か rtol は CSV に無い）" if _o is None else f"切る {_o['stop_f_evals']}・密 {_o['dense_f_evals']}"}。
    - `dense_events.csv`: 計算 割線 {dd.g6(_ev["secant"][0])}・密 {dd.g6(_ev["dense"][0])}・f 評価 {_ev["secant"][1]}、CSV は {_v["secant_error_s"]}・{_v["dense_error_s"]}・{_v["f_evals"]}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。OpenModelica のソルバーの出力の間隔とイベントの検出は、ここでは動かさない。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 刻み制御の基本: [L1-6](../../book/deep-dive/solvers/l1-6-step-control.md)（ノート `dd_solver_step_control.py`）
    - 切替の見つけ方と遅れ: [L1-7](../../book/deep-dive/solvers/l1-7-dae-events.md)（ノート `dd_solver_events.py`）
    - 次のページ: [L2-10 疎行列と Krylov 法](../../book/deep-dive/solvers/l2-10-sparse-krylov.md)（ノート `dd_solver_scale.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
