import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/solvers/adaptive.py と control.py）で、実行できる Modelica のモデルは無い。OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 刻み制御と許容誤差: Dormand–Prince 5(4) の採用と棄却

    ページ: [L1-6 刻み制御と許容誤差](../../book/deep-dive/solvers/l1-6-step-control.md)、[L2-2 Dormand–Prince 5(4) と埋め込み対](../../book/deep-dive/solvers/l2-2-dormand-prince.md)。

    - 動かすもの: 相対許容誤差 rtol、問題の剛さ λ。
    - 見るもの: 採用した歩数・棄却した歩数・右辺の評価回数・最大誤差、刻みの列と棄却した試み、固定刻みとの費用の比。
    - 確かめること: rtol を小さくすると歩数が増える。最大誤差はおおよそ rtol に比例して下がる。`rtol = 1e-3` で λ が大きい（100 以上）と、刻みが安定限界（λ·h ≈ 3.3）に近づく（λ = 5 では 1.6 で、精度が刻みを決める）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _runs = {r: dd.adaptive_run(r) for r in (1e-3, 1e-6, 1e-9)}
    _rows = "\n".join(
        f"| {r:g} | {s['accepted']} + {s['rejected']} | {s['evaluations']} | {dd.fmt(s['max_error'])} |" for r, s in _runs.items())
    mo.md(f"""
    ## スライド 1: 問い

    `y' = -5(y - cos t) - sin t`（5 s）を、1 歩ごとに誤差を見積もって刻みを決める方法で解く。**許容誤差を小さくすると、何が増えるか。**

    | rtol | 採用 + 棄却 | f 評価 | 最大誤差 |
    | --- | --- | --- | --- |
    {_rows}
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 1 歩の中で起きること

    - 5 次の答え `y5` と 4 次の答え `y4` の差を、許容誤差 `atol + rtol·|y|` で割った値（誤差ノルム）を作る。
    - ノルムが 1 未満なら採用。1 以上なら棄却して、刻みを縮めてやり直す。
    - 次の刻みは `h · 0.9 · ノルム^(-1/5)`（伸びは最大 10 倍、縮みは最小 0.2 倍）。

    最初の刻みは大きすぎることが多く、1 回目は棄却される（下の表）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _late = {lam: dd.ad.late_step(lam) for lam in dd.STIFF_LAMBDAS}
    _limit = dd.st.real_limit(dd.rk.DOPRI5)
    _rows = "\n".join(f"| {lam:g} | {h:.4g} | {lam * h:.3f} |" for lam, (h, n) in _late.items())
    mo.md(f"""
    ## スライド 3: `rtol = 1e-3` で剛くなると、刻みは安定限界に近づく

    λ が大きい問題では、誤差の見積もりが小さくても、刻みが大きくなると不安定になる。採用された刻み（`rtol = 1e-3`、1 s 以降の中央値）に λ を掛けると、Dormand–Prince 5(4) の実軸の限界 {_limit:.4f} に、λ が大きいほど近づく。`rtol = 1e-6` では λ = 500 でも約 2.7 で、限界に届かない（手元の実行）。

    | λ | 中央値の刻み s | λ·h |
    | --- | --- | --- |
    {_rows}

    許容誤差は精度の物差しで、安定性の物差しではない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _c = dd.fixed_vs_adaptive(50.0, 1e-6)
    mo.md(f"""
    ## スライド 4: 固定刻みとの費用

    λ = 50、rtol = 1e-6 で、可変刻みは右辺を {_c["evaluations"]} 回、同じ精度の固定刻みは {_c["fixed_evaluations"]} 回（{_c["ratio"]:.2f} 倍）。速い変化が最初だけなら、可変刻みは後で刻みを伸ばせる。固定刻みには、歩数が事前に決まる利点がある。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    採用・棄却の規則と誤差の式はページにある。ここでは繰り返さない。

    - ページ: [L1-6](../../book/deep-dive/solvers/l1-6-step-control.md)、[L2-2](../../book/deep-dive/solvers/l2-2-dormand-prince.md)
    - 計算: `src/Python/solvers/adaptive.py`（`summary`、`late_step`）、`src/Python/solvers/control.py`（`compare`）
    - 数値の元: `data/solvers/adaptive_tolerance.csv`、`adaptive_trace.csv`、`adaptive_late_step.csv`、`fixed_vs_adaptive.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    rtol = mo.ui.dropdown(options={f"{x:g}": x for x in dd.RTOLS}, value="0.001", label="相対許容誤差 rtol（atol = 1e-3 × rtol）")
    lam = mo.ui.dropdown(options={f"{x:g} 1/s": x for x in dd.STIFF_LAMBDAS}, value="5 1/s", label="問題の剛さ λ")
    mo.vstack([
        mo.md("## 対話: 許容誤差と剛さを選ぶ\n\nrtol = 0.001、λ = 5 がページの最初の表。ページの 3 組は atol が 1e-6・1e-9・1e-12（rtol の 1000 分の 1）。"),
        mo.hstack([rtol, lam], justify="start"),
    ])
    return lam, rtol


@app.cell(hide_code=True)
def _(dd, lam, mo, rtol):
    _s = dd.adaptive_run(rtol.value, lam.value)
    _late = dd.ad.late_step(lam.value, rtol.value, dd.atol_for(rtol.value))
    mo.vstack([
        mo.md(f"""
        | 採用 | 棄却 | 右辺の評価 | 採用した点の最大誤差 V | 1 s 以降の刻みの中央値 s | λ·h |
        | --- | --- | --- | --- | --- | --- |
        | {_s["accepted"]} | {_s["rejected"]} | {_s["evaluations"]} | {dd.fmt(_s["max_error"])} | {_late[0]:.4g} | {lam.value * _late[0]:.3f} |

        rtol を 1000 倍小さくすると、歩数はおよそ 3〜4 倍。λ·h を Dormand–Prince 5(4) の実軸の限界 3.3066 と見比べる。
        """),
        mo.Html(dd.step_chart_svg(_s)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, lam, mo, rtol):
    _s = dd.adaptive_run(rtol.value, lam.value)
    _rows = "\n".join(
        f"| {i + 1} | {a['t']:.6g} | {a['h']:.6g} | {a['norm']:.4g} | {'採用' if a['accepted'] else '棄却'} |"
        for i, a in enumerate(_s["attempts"][:10]))
    mo.md(f"""
    ### 最初の 10 回の試み

    | 試み | t s | h s | 誤差ノルム | 採用 |
    | --- | --- | --- | --- | --- |
    {_rows}
    """)
    return


@app.cell(hide_code=True)
def _(dd, lam, mo, rtol):
    # ページの CSV（data/solvers/）との照合。rtol・λ が CSV にある組だけ比べる
    _s = dd.adaptive_run(rtol.value, lam.value)
    _tol = dd.pick(dd.csv_rows("solvers/adaptive_tolerance.csv"), rtol=f"{rtol.value:g}") if lam.value == 5.0 else None
    _late = dd.pick(dd.csv_rows("solvers/adaptive_late_step.csv"), lambda_per_s=f"{lam.value:g}") if rtol.value == 1e-3 else None
    _trace = dd.csv_rows("solvers/adaptive_trace.csv")[:10] if (rtol.value, lam.value) == (1e-3, 5.0) else None
    _trace_ok = None if _trace is None else all(
        f"{a['h']:.6g}" == c["h_s"] and f"{a['norm']:.4g}" == c["error_norm"] for a, c in zip(_s["attempts"], _trace))
    mo.md(f"""
    ## ページの数字との照合

    - `adaptive_tolerance.csv`（λ = 5 のとき）: 計算 {_s["accepted"]} 採用 / {_s["rejected"]} 棄却 / {_s["evaluations"]} 評価 / 誤差 {_s["max_error"]:.4g}、CSV は {"（この rtol は CSV に無い）" if _tol is None else f"{_tol['accepted_steps']} / {_tol['rejected_steps']} / {_tol['f_evaluations']} / {_tol['max_error_v']}"}。
    - `adaptive_late_step.csv`（rtol = 0.001 のとき）: CSV は {"（この λ・rtol は CSV に無い）" if _late is None else f"中央値 {_late['median_accepted_step_after_1_s']} s、λ·h = {_late['lambda_times_step']}"}。
    - `adaptive_trace.csv`（rtol = 0.001、λ = 5 のとき）: 最初の 10 回の刻みとノルムの一致: {"（この組は CSV に無い）" if _trace_ok is None else ("一致" if _trace_ok else "不一致")}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    run_cmp = mo.ui.run_button(label="固定刻みとの費用を計算する（0.1 秒ほど）")
    mo.vstack([
        mo.md("## 対話 2: 同じ精度の固定刻みとの費用\n\nボタンを押すと、同じ最大誤差以下になる最小の固定刻みを探して、右辺の評価回数を比べる（`control.compare`）。λ と rtol は上の選択を使う。"),
        run_cmp,
    ])
    return (run_cmp,)


@app.cell(hide_code=True)
def _(dd, lam, mo, rtol, run_cmp):
    mo.stop(not run_cmp.value, mo.md("ボタンを押すと表示します。"))
    try:
        _c = dd.fixed_vs_adaptive(lam.value, rtol.value)
        _out = mo.md(f"""
        | 可変: 採用 + 棄却 | 可変: f 評価 | 可変: 最大誤差 | 固定: 歩数 | 固定: f 評価 | 固定: 最大誤差 | 固定 / 可変 |
        | --- | --- | --- | --- | --- | --- | --- |
        | {_c["accepted"]} + {_c["rejected"]} | {_c["evaluations"]} | {_c["max_error"]:.4g} | {_c["fixed_steps"]} | {_c["fixed_evaluations"]} | {_c["fixed_error"]:.4g} | {_c["ratio"]:.3f} |
        """)
    except ValueError as e:
        _out = mo.md(f"この組では固定刻みの探索が目標に届かなかった（{e}）。")
    _out
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。OpenModelica の `tolerance` との対応は L1-6 の本文（10 章の記録）にある。ここにはボタン（`.mo` の実行）も記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 刻みが安定で縛られる理由: [L2-3 安定領域](../../book/deep-dive/solvers/l2-3-stability-regions.md)（ノート `dd_solver_stability.py`）
    - 不連続での刻み制御: [L1-7 DAE とイベントの入口](../../book/deep-dive/solvers/l1-7-dae-events.md)（ノート `dd_solver_events.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
