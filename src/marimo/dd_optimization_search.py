import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/search.py・gradient.py・globalopt.py）で、実行できる Modelica のモデルは無い。OpenModelica の最適化は L3-4 のページ（手元の記録）にある


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 探索法: 方法と初期点で、評価回数と行き先はどう変わるか

    ページ: [L1-4 最適化の方法の地図](../../book/deep-dive/optimization/l1-4-search-methods.md)、[L1-5 勾配を使う最適化](../../book/deep-dive/optimization/l1-5-gradient-methods.md)、[L1-6 大域的な方法](../../book/deep-dive/optimization/l1-6-global-methods.md)。

    - 動かすもの: 初期点（近い・遠い）、方法（黄金分割・Nelder–Mead・勾配法・Levenberg–Marquardt 法・ガウス・ニュートン法）、谷が複数ある問題の方法・種・予算・区間。
    - 見るもの: 方法ごとの評価回数と行き先、勾配の収束の様子、評価回数ごとの最良値の履歴、成功率。
    - 確かめること: 変数の尺度をそろえると Nelder–Mead は速くなる。勾配を使う方法は少ない反復で済むが、遠い初期点では手順の工夫（減衰）が要る。谷が複数あると、1 回の探索は局所解で止まりうる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = {r["key"]: r for r in dd.fit_methods(dd.idf.START)}
    mo.md(f"""
    ## スライド 1: 同じ問題を、方法を変えて解く

    33 章の部屋の (G, C) を、合成データ（種 33）に当てはめる。真の最小は G = {_rows["BFGS"]["g"]:.2f}、C = {_rows["BFGS"]["c"]:.0f}。始点は G = 60、C = 1.6e6。

    Nelder–Mead の評価回数は、変数のままで辺 1 なら {_rows["NM raw 1"]["count"]}、辺を 10 % にすれば {_rows["NM raw 10pct"]["count"]}、尺度をそろえれば {_rows["NM scaled"]["count"]}、対数なら {_rows["NM log"]["count"]}。G と C は 4 桁違うので、尺度で回数が変わる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = {r["key"]: r for r in dd.fit_methods(dd.idf.START)}
    mo.md(f"""
    ## スライド 2: 勾配を使うと

    対数の変数で、最急降下は {_rows["steepest"]["count"]} 反復（目的関数 {_rows["steepest"]["f_evals"]} 回、勾配 {_rows["steepest"]["g_evals"]} 回）、ニュートン法は {_rows["Newton"]["count"]} 反復、BFGS は {_rows["BFGS"]["count"]} 反復、Levenberg–Marquardt 法は {_rows["LM"]["count"]} 反復。

    **評価回数の数え方は方法ごとに違う**。目的関数だけを数えるか、勾配も数えるか、ヤコビ行列の組み立てを反復と数えるか。比べるときは同じ数え方のものだけを比べる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _far = {r["key"]: r for r in dd.fit_methods(dd.idf.FAR_START)}
    mo.md(f"""
    ## スライド 3: 遠い初期点

    始点を G = 50、C = 2e6 にすると、減衰なしのガウス・ニュートン法は {_far["GN"]["status"]}（{_far["GN"]["count"]} 反復で止まる）。BFGS は {_far["BFGS"]["count"]} 反復、Levenberg–Marquardt 法は {_far["LM"]["count"]} 反復で、同じ解 G = {_far["LM"]["g"]:.2f} に着く。

    良い初期点は、方法の選び方より効くことがある。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _a = dd.bimodal_run(-2.0, 2.0)
    _b = dd.bimodal_run(0.0, 2.0)
    mo.md(f"""
    ## スライド 4: 谷が 2 つあると

    f(x) = x⁴ − 3x² + x は、x ≈ −1.30（f = {_a[1]:.3f}）と x ≈ 1.13（f = {_b[1]:.3f}）に谷がある。黄金分割を [−2, 2] で行うと x = {_a[0]:.4f}、[0, 2] で行うと x = {_b[0]:.4f} に着く。区間の選び方で、行き先が決まる。

    黄金分割は 1 つの谷を仮定する。2 つの谷の外側の端を選ぶと、浅い谷に着きうる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    方法の手順・停止基準はページにある。ここでは繰り返さない。

    - ページ: [L1-4](../../book/deep-dive/optimization/l1-4-search-methods.md)、[L1-5](../../book/deep-dive/optimization/l1-5-gradient-methods.md)、[L1-6](../../book/deep-dive/optimization/l1-6-global-methods.md)
    - 計算: `src/Python/optimization/search.py`（`golden_section`、`nelder_mead`）、`gradient.py`（`minimize`、`levenberg_marquardt`）、`globalopt.py`（`multistart`、`differential_evolution`、`trials`）、`identify.py`（`gauss_newton`）
    - 数値の元: `data/optimization/search_evals.csv`、`gradient_methods.csv`、`global_study.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    start = mo.ui.dropdown(options=dd.STARTS, value="近い（G = 60, C = 1.6e6）", label="初期点")
    mo.vstack([
        mo.md("## 対話 1: 初期点を選ぶ\n\n全方法を同じ初期点から動かす（0.02 秒ほど）。近い初期点の行は、ページの `search_evals.csv`・`gradient_methods.csv` と同じ。"),
        start,
    ])
    return (start,)


@app.cell(hide_code=True)
def _(dd, mo, start):
    _rows = dd.fit_methods(start.value)
    _lines = "\n        ".join(
        f"| {r['name']} | {r['count']} | {r['f_evals']} | {r['g_evals'] or '-'} | {r['g']:.2f} | {r['c']:.0f} | {r['sse']:.4f} | {r['status']} |" for r in _rows)
    mo.vstack([
        mo.md(f"""
        | 方法 | 回数（棒グラフの値） | 目的関数の評価 | 勾配の評価 | G | C | SSE K² | 停止 |
        | --- | --- | --- | --- | --- | --- | --- | --- |
        {_lines}

        回数の列は、黄金分割と Nelder–Mead は目的関数の評価、勾配法・Levenberg–Marquardt 法・ガウス・ニュートン法は反復。`diverged` は解に着かなかった。
        """),
        mo.Html(dd.count_bar(_rows)),
        mo.Html(dd.trace_chart(_rows)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    method = mo.ui.dropdown(options={m: m for m in dd.GLOBAL_METHODS}, value="DE pop 20", label="Rastrigin（2 変数、谷が多数）の方法")
    budget = mo.ui.dropdown(options={str(b): b for b in (200, 500, 1000, 2000)}, value="1000", label="評価の予算（局所探索 1 回では無視）")
    seed = mo.ui.number(0, 9999, step=1, value=129, label="乱数の種（ページは 129 から）")
    reps = mo.ui.slider(20, 200, step=20, value=40, label="成功率を数える種の数", show_value=True)
    mo.vstack([
        mo.md("## 対話 2: 谷が多い問題で、探索の行き先を見る\n\nRastrigin 関数は、整数の座標の付近に局所解が並び、大域の最小は原点（0）。局所解の最小は約 0.995。最良値が 0.5 未満なら成功とする。"),
        mo.hstack([method, budget], justify="start"),
        mo.hstack([seed, reps], justify="start"),
    ])
    return budget, method, reps, seed


@app.cell(hide_code=True)
def _(budget, dd, method, mo, reps, seed):
    _s = int(seed.value)
    _runs = [(m, dd.rastrigin_trial(m, _s, budget.value)) for m in dd.GLOBAL_METHODS]
    _lines = "\n        ".join(f"| {m} | {r['best']:.4g} | {r['evals']} | {'成功' if r['ok'] else '局所解で止まった'} |" for m, r in _runs)
    _rate, _med = dd.success_rate(method.value, budget.value, reps.value, _s)
    _rates = "\n        ".join(f"| {_s + k * reps.value} | {dd.success_rate(method.value, budget.value, reps.value, _s + k * reps.value)[0]:.1f} |" for k in range(1, 4))
    mo.vstack([
        mo.md(f"""
        ### 種 {_s} の 1 回の探索（3 つの方法）

        | 方法 | 最良値 | 評価回数 | 結果 |
        | --- | --- | --- | --- |
        {_lines}

        ### 選んだ方法 {method.value}（予算 {budget.value}）の成功率

        種 {_s} から {reps.value} 個の種で、成功 {_rate:.1f} %、評価回数の中央値 {_med:.0f}。種の範囲を {reps.value} ずつずらした 3 通りの成功率:

        | 種の始め | 成功率 % |
        | --- | --- |
        {_rates}

        同じ方法でも、種の範囲で成功率が変わる。1 回の探索の成功・失敗から、方法の良し悪しは言えない。
        """),
        mo.Html(dd.history_chart([(m, r["history"]) for m, r in _runs])),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    lo = mo.ui.slider(-2.0, 0.5, step=0.25, value=-2.0, label="区間の左端", show_value=True)
    hi = mo.ui.slider(0.5, 2.0, step=0.25, value=2.0, label="区間の右端", show_value=True)
    mo.vstack([
        mo.md("## 対話 3: 区間で行き先が決まる（x⁴ − 3x² + x の黄金分割）\n\n既定の [−2, 2] と [0, 2] がページの 2 つの例。"),
        mo.hstack([lo, hi], justify="start"),
    ])
    return hi, lo


@app.cell(hide_code=True)
def _(dd, hi, lo, mo):
    _x, _f, _n = dd.bimodal_run(lo.value, hi.value)
    mo.md(f"""
    区間 [{lo.value:g}, {hi.value:g}]: x = {_x:.4f}、f = {_f:.4f}、評価 {_n} 回。{"左の谷（x ≈ −1.30、f ≈ −3.51）" if _x < 0 else "右の谷（x ≈ 1.13、f ≈ −1.07）"}に着いた。大域の最小は左の谷。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    run_all = mo.ui.run_button(label="200 個の種で局所探索 1 回・多スタート・差分進化を数え直す（2 秒ほど）")
    mo.vstack([mo.md("## 対話 4: ページの成功率の表を作り直す\n\nボタンを押すと、`global_study.csv` の 2 変数の行（200 個の種 129〜328）を計算し直す。"), run_all])
    return (run_all,)


@app.cell(hide_code=True)
def _(dd, mo, run_all):
    mo.stop(not run_all.value, mo.md("ボタンを押すと表示します。"))
    _csv = dd.csv_rows("optimization/global_study.csv")
    _lines = []
    for m, b in (("NM 1 start", None), ("multistart", 200), ("multistart", 1000), ("multistart", 2000), ("DE pop 20", 200), ("DE pop 20", 500), ("DE pop 20", 1000), ("DE pop 20", 2000)):
        c = dd.pick(_csv, method=m, dimension=2, budget="" if b is None else b)
        rate, med = dd.success_rate(m, b, 200)
        _lines.append(f"| {m} | {b or '-'} | {rate:.1f} | {c['success_percent']} | {med:.1f} | {c['median_evaluations']} |")
    mo.md("""
    | 方法 | 予算 | 成功率 %（この計算） | CSV | 評価回数の中央値（この計算） | CSV |
    | --- | --- | --- | --- | --- | --- |
    """ + "\n".join(_lines) + """

    局所探索 1 回と多スタートは `random()` だけを使うので、版によらず CSV と同じ。差分進化は `sample` と `randrange` を使うので、Python の版が違うと成功率が変わりうる（CSV は 3.14.7 で作成）。差が出たら CSV 側がページの数字。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合（近い初期点の既定値）
    _rows = {r["key"]: r for r in dd.fit_methods(dd.idf.START)}
    _se = {r["method"]: r for r in dd.csv_rows("optimization/search_evals.csv")}
    _pairs = [
        (str(_rows["golden"]["count"]), _se["golden section on C (G fixed at 100)"]["evaluations"]),
        (str(_rows["NM raw 1"]["count"]), _se["Nelder-Mead, raw 1"]["evaluations"]),
        (str(_rows["NM raw 10pct"]["count"]), _se["Nelder-Mead, raw 10"]["evaluations"]),
        (str(_rows["NM scaled"]["count"]), _se["Nelder-Mead, scaled"]["evaluations"]),
        (str(_rows["NM log"]["count"]), _se["Nelder-Mead, log"]["evaluations"]),
        (str(_rows["GN"]["count"]), _se["Gauss-Newton (iterations)"]["evaluations"]),
    ]
    _gm = {r["method"]: r for r in dd.csv_rows("optimization/gradient_methods.csv") if r["variables"] == "log" and r["start"] == "near"}
    _pairs += [(f"{_rows[k]['count']}/{_rows[k]['f_evals']}/{_rows[k]['g_evals']}", f"{_gm[m]['iterations']}/{_gm[m]['f_evals']}/{_gm[m]['grad_evals']}")
               for k, m in (("steepest", "steepest"), ("Newton", "newton"), ("BFGS", "bfgs"), ("LM", "levenberg-marquardt"))]
    _ok, _n = dd.csv_match(_pairs)
    _rate, _med = dd.success_rate("NM 1 start", None, 200)
    _g = dd.pick(dd.csv_rows("optimization/global_study.csv"), method="NM 1 start")
    mo.md(f"""
    ## ページの数字との照合

    - `search_evals.csv`・`gradient_methods.csv`（近い初期点、評価回数・反復）: {_n} 項目のうち {_ok} 項目が一致（{_n} なら全部）。
    - `global_study.csv` の局所探索 1 回（200 個の種、`random()` だけ）: 成功率 {_rate:.1f} %（CSV {_g["success_percent"]}）、評価回数の中央値 {_med:.1f}（CSV {_g["median_evaluations"]}）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。OpenModelica の動的最適化（Ipopt）は L3-4 のページの手元の記録にある。ここにはボタン（`.mo` の実行）も記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 多目的と重み: [L1-7](../../book/deep-dive/optimization/l1-7-pareto-front.md)（ノート `dd_optimization_pareto.py`）
    - 制約つき: [L2-2](../../book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md)（ノート `dd_optimization_constrained.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
