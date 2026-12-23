import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/startstop.py）で、実行できる Modelica のモデルは無い。OpenModelica の最適化は L3-4 のページ（手元の記録）にある


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization_extra as dx

    return dx, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 停止基準・単位・初期値: どこで止まり、どこへ着くか

    ページ: [L1-12 停止基準・目的関数の単位・初期値](../../book/deep-dive/optimization/l1-12-stop-scale-start.md)。

    - 動かすもの: 許容（1e-2〜1e-10）、目的関数の単位（SSE を s 倍）と勾配の許容、初期値 49 通りの方法と成功の判定。
    - 見るもの: 3 つの停止基準が「止まれ」と言う反復と、そのときの解からの相対誤差。単位ごとの反復回数。初期値ごとの成功と失敗の地図。
    - 確かめること: 同じ許容でも、目的関数の変化の基準は勾配の基準より解から遠くで止まる。絶対許容は単位を変えると止まらなくなる。初期値を 1 つだけ試した結果は、失敗する角を見落とす。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _r = {r["rule"]: r for r in dx.stop_rows(1e-6)}
    mo.md(f"""
    ## スライド 1: 3 つの基準は同じ実行で別の所を指す

    最急降下法を 400 反復まで走らせ、許容 1e-6 で見る。勾配の基準は {_r["gradient"]["iteration"]} 反復目、誤差 {dx.sci(_r["gradient"]["error"])}。刻みの基準は {_r["step"]["iteration"]} 反復目、誤差 {dx.sci(_r["step"]["error"])}。目的関数の変化の基準は {_r["f change"]["iteration"]} 反復目、誤差 {dx.sci(_r["f change"]["error"])}。

    1 反復の進みが小さい谷では、「進みが小さい」は「着いた」の証拠にならない。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _lines = []
    for _tol in (1e-2, 1e-4, 1e-6):
        _f = {r["rule"]: r for r in dx.stop_rows(_tol)}["f change"]
        _lines.append(f"許容 {_tol:g}: 誤差 {dx.sci(_f['error'])}、許容 / 誤差² = {_tol / _f['error'] ** 2:.0f}")
    _text = "\n".join(f"- {x}" for x in _lines)
    mo.md(f"""
    ## スライド 2: 変化の基準は誤差の平方根で効く

    {_text}

    解の近くで目的関数の変化は誤差の 2 乗に比例する。欲しい誤差 e なら、許容は e² の 100 倍ほど（この問題の経験則で、一般の式ではない）。「2 桁小さく」では、精度を上げるほど足りない。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _u = {r["scale"]: r for r in dx.unit_rows(1e-6)}
    mo.md(f"""
    ## スライド 3: 単位を変えると絶対許容の意味が変わる

    SSE（K²）を s 倍して BFGS を、勾配の最大成分 1e-6 の絶対許容で止める。s = 1e-4 は {_u[1e-4]["abs_iter"]} 反復で誤差 {dx.sci(_u[1e-4]["abs_err"])}（緩すぎて手前で止まる）。s = 1e4 は {_u[1e4]["abs_iter"]} 反復（上限 1000）まで走って止まらない。

    初期勾配に対する相対の許容にすると、どの s でも {min(r["rel_iter"] for r in _u.values())}〜{max(r["rel_iter"] for r in _u.values())} 反復でそろう。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _s = dx.start_summary(1e-3)
    _gn, _dm = _s["ガウス・ニュートン法（素）"], _s["ガウス・ニュートン法（半減）"]
    mo.md(f"""
    ## スライド 4: 初期値を 49 通り変える

    G の初期値 7 通り × C の初期値 7 通り。素のガウス・ニュートン法は {_gn["ok"]} 通りで成功、{_gn["fail"]} 通りで失敗。ステップを半減する版は {_dm["ok"]} 通りすべて成功。失敗は C が大きい側と、G が大きく C が小さい側の 2 つの角にある。

    初期値を 1 つだけ試して、その結果を解と呼ばない。成功率は、この問題・この範囲の値の結果。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    停止基準の定義、単位の扱い、初期値の手順はページにある。ここでは繰り返さない。

    - ページ: [L1-12](../../book/deep-dive/optimization/l1-12-stop-scale-start.md)
    - 計算: `src/Python/optimization/startstop.py`（`descent_history`、`stop_table`、`unit_study`、`start_study`）
    - 数値の元: `data/optimization-extra-a/stop_rules.csv`、`stop_units.csv`、`start_grid.csv`、`start_map_gn.csv`

    手を動かす所は「対話」。乱数は使わない（初期値は固定の格子）。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    tol = mo.ui.dropdown(options={f"{t:.0e}": t for t in dx.TOLERANCES}, value="1e-06", label="許容")
    mo.vstack([
        mo.md("## 対話 1: 許容を選ぶ\n\n許容を厳しくすると、3 つの基準が止まる反復と誤差がどう動くか。400 反復までに届かない基準は「届かない」と出る。"),
        tol,
    ])
    return (tol,)


@app.cell(hide_code=True)
def _(dx, mo, tol):
    _rows = dx.stop_rows(tol.value)
    _lines = "\n        ".join(
        f"| {dx.STOP_NAMES[r['rule']]} | " + (f"{r['iteration']} | {dx.sci(r['error'])} | {tol.value / r['error'] ** 2:.0f} |" if r["iteration"] is not None else "届かない（400 反復まで） | - | - |")
        for r in _rows)
    mo.vstack([
        mo.md(f"""
        許容 {tol.value:.0e}。

        | 基準 | 止まる反復 | 解からの相対誤差 | 許容 / 誤差² |
        | --- | --- | --- | --- |
        {_lines}

        許容 / 誤差² が 90〜160 に収まるのが目的関数の変化の基準（ページの表の範囲）。勾配の基準はこの比が大きく、誤差が小さい側で止まる。
        """),
        mo.Html(dx.stop_chart(tol.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dx, mo):
    gtol = mo.ui.dropdown(options={f"{t:.0e}": t for t in (1e-4, 1e-6, 1e-8, 1e-10)}, value="1e-06", label="勾配の絶対許容（相対の許容は、これに初期勾配と s を掛けたもの）")
    mo.vstack([
        mo.md("## 対話 2: 目的関数の単位を変える\n\nSSE を s 倍した目的関数を BFGS で解く。絶対許容のままだと、s によって止まる位置が変わる。"),
        gtol,
    ])
    return (gtol,)


@app.cell(hide_code=True)
def _(dx, gtol, mo):
    _rows = dx.unit_rows(gtol.value)
    _lines = "\n    ".join(f"| {r['scale']:g} | {r['abs_iter'] if r['abs_iter'] < 1000 else '1000（上限）'} | {dx.sci(r['abs_err']) if r['abs_err'] else '0'} | {r['rel_iter']} | {dx.sci(r['rel_err'])} |" for r in _rows)
    mo.md(f"""
    勾配の絶対許容 {gtol.value:.0e}。誤差は解からの相対誤差。

    | s | 絶対: 反復 | 絶対: 誤差 | 相対: 反復 | 相対: 誤差 |
    | --- | --- | --- | --- | --- |
    {_lines}

    上限（1000）まで走った行は、解には着いている。目的関数の丸めの揺れで直線探索が動けず、元の単位の勾配が 8.5e-9 までしか下がらないので、`s` が約 118 以上だと絶対許容 1e-6 に届かない（ページの再計算）。許容を変えて、どの s で絶対許容が緩すぎ・厳しすぎになるかを見る。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    method = mo.ui.dropdown(options=list(dx.START_METHODS), value="ガウス・ニュートン法（素）", label="方法")
    ok_tol = mo.ui.dropdown(options={f"{t:.0e}": t for t in (1e-2, 1e-3, 1e-4)}, value="1e-03", label="成功の判定（G・C の相対誤差が両方これ未満）")
    mo.vstack([
        mo.md("## 対話 3: 初期値の地図\n\n7 × 7 = 49 通りの初期値（真値 G = 100、C = 1e6 のまわり）から回し、成功（○）と失敗（×）を見る。成功の判定を厳しくすると、失敗が増える方法がある。"),
        mo.hstack([method, ok_tol], justify="start"),
    ])
    return method, ok_tol


@app.cell(hide_code=True)
def _(dx, method, mo, ok_tol):
    _map = dx.start_map(method.value, ok_tol.value)
    _cs = dx.ss.C_STARTS
    _head = "| G の初期値 | " + " | ".join(f"C = {c:g}" for c in _cs) + " |"
    _sep = "| --- | " + " | ".join("---" for _ in _cs) + " |"
    _body = "\n    ".join(f"| {g:g} | " + " | ".join(m) + " |" for g, m in _map)
    _sum = dx.start_summary(ok_tol.value)
    _srows = "\n    ".join(f"| {n} | {v['ok']} | {v['fail']} | {'-' if v['median'] is None else f'{v['median']:g}'} | {'-' if v['max'] is None else v['max']} |" for n, v in _sum.items())
    mo.md(f"""
    {method.value}（成功の判定 {ok_tol.value:.0e}）。

    {_head}
    {_sep}
    {_body}

    ### 4 つの方法の成功の数

    | 方法 | 成功 | 失敗 | 成功した実行の反復の中央値 | 同じ最大 |
    | --- | --- | --- | --- | --- |
    {_srows}

    Nelder–Mead 法の数は反復でなく目的関数の評価の回数。反復の上限に着いて誤差が小さくなった実行も成功に数える。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    # ページの CSV との照合（既定の値。乱数は使わない）
    _n1, _b1 = dx.check_stop()
    _n2, _b2 = dx.check_start()
    mo.md(f"""
    ## ページの数字との照合

    - `stop_rules.csv`（3 つの許容）と `stop_units.csv`（5 つの単位）の {_n1} 行: 一致しない行 {len(_b1)} 件（0 なら全行が一致）。
    - `start_grid.csv`（4 つの方法）と `start_map_gn.csv`（素のガウス・ニュートン法の 7 行）の {_n2} 行: 一致しない行 {len(_b2)} 件。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験（33 章の一室の当てはめ）で、実行できる Modelica のモデルは無い。ここにはボタンも記録済みの値の表も置かない。SciPy の Nelder–Mead 法・BFGS 法の既定の許容での止まり方は、L3-15 が同じ 33 章の当てはめで実行している（このページの 3 つの基準の比較ではない）。Ipopt など他の道具の許容の挙動は、ページも実行していない（未実行）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 勾配法と停止基準: [L1-5](../../book/deep-dive/optimization/l1-5-gradient-methods.md)（ノート `dd_optimization_search.py`）
    - 着いた解の妥当性: [L1-13](../../book/deep-dive/optimization/l1-13-validate-fit.md)（ノート `dd_optimization_validate.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
