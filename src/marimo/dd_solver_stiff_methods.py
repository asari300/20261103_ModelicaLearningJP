import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の実験（src/Python/solvers/stiff_rri.py）で、実行できる Modelica のモデルは無い。ページの OpenModelica の `gbode` の表は、手元の omc 1.27.2 の実行の記録（data/solver-extra-b/omc_stiff.csv）で、ここには置かない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver_extra as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 剛い系の方法: 次数低下と、目標の誤差ごとの最安の方法

    ページ: [L2-11 Radau IIA・Rosenbrock・IMEX](../../book/deep-dive/solvers/l2-11-radau-ros-imex.md)（前提: [L2-3 安定領域](../../book/deep-dive/solvers/l2-3-stability-regions.md)、[L2-5 陰解法の中身](../../book/deep-dive/solvers/l2-5-implicit-newton.md)）。

    - 動かすもの: 剛さ λ と歩数の組、歩数の候補の細かさ、IMEX の歩数。
    - 見るもの: 4 つの方法の誤差と傾き（次数）、目標の誤差ごとの歩数と演算の数、陽的 Euler・IMEX・後退 Euler の安定と誤差。
    - 確かめること: λ が大きくなると Radau の傾きが下がる（次数低下）。最安の方法は目標で入れ替わる。**歩数の候補が粗いと、最安の方法が変わって見える。**
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = dd.stiff_rri.stability_values()
    _by = {dd.stiff_rri.name(m) if m != dd.stiff_rri.TRAPEZOID else "台形則": y for m, y in _rows}
    mo.md(f"""
    ## スライド 1: 問い

    陰的 Euler のほかに、1 歩に複数の段を使う Radau IIA、線形方程式を 1 回だけ解く Rosenbrock（ROS2）、剛い部分だけ陰的に扱う IMEX がある。**剛い問題で、何が得で、何が失われるか。**

    `z = h·λ = -1e6` で 1 歩進めた倍率 `R(z)`: 後退 Euler {_by["後退 Euler"]:.3g}、ROS2 {_by["ROS2"]:.3g}、Radau 2 段 {_by["Radau IIA 2 段"]:.3g}、Radau 3 段 {_by["Radau IIA 3 段"]:.3g}、台形則 {_by["台形則"]:.3g}。台形則だけ -1 で、速い成分が消えない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _soft = {n: s for n, _, s in dd.pr_rows(-1.0, dd.stiff_rri.NONSTIFF[1])}
    _hard = {n: s for n, _, s in dd.pr_rows(-1e6, dd.stiff_rri.STIFF[1])}
    mo.md(f"""
    ## スライド 2: 次数低下

    Prothero–Robinson 型の問題で、誤差の傾き（歩数を倍にしたときの比の log2）。λ = -1 では Radau 2 段 {_soft["Radau IIA 2 段"]:.2f}・3 段 {_soft["Radau IIA 3 段"]:.2f}（それぞれ 3 次・5 次）。λ = -1e6 では {_hard["Radau IIA 2 段"]:.2f} と {_hard["Radau IIA 3 段"]:.2f} に下がる。後退 Euler は {_hard["後退 Euler"]:.2f}、ROS2 は {_hard["ROS2"]:.2f}。

    次数は、問題が剛くなると、段次数に近い値まで下がる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _t = dd.cheapest_table("fine")
    _best = {tg: dd.cheapest_best(_t, tg) for tg in dd.stiff_rri.TARGETS}
    _name = lambda k: dd.stiff_rri.NAMES[k]
    mo.md(f"""
    ## スライド 3: 最安の方法は目標で入れ替わる

    非線形の鎖（10 点）を t = 0.5 s まで、演算の数（実行時間ではない）が最少の方法。目標の誤差 1e-4 で {_name(_best[1e-4])}、1e-6 で {_name(_best[1e-6])}、1e-8 で {_name(_best[1e-8])}、1e-10 で {_name(_best[1e-10])}。後退 Euler は 1e-10 に届かない（候補の歩数の上限 3000 まで）。

    ゆるい目標では 1 歩が安い ROS2、厳しい目標では次数の高い Radau が安い、という傾向。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _fine, _coarse = dd.cheapest_table("fine"), dd.cheapest_table("doubling")
    _name = lambda k: dd.stiff_rri.NAMES[k]
    mo.md(f"""
    ## スライド 4: 候補の粗さで、結論が変わる

    1e-8 の最安は、歩数の候補を 7 % ずつ増やした 91 通りでは {_name(dd.cheapest_best(_fine, 1e-8))}（{_fine[(dd.cheapest_best(_fine, 1e-8), 1e-8)][0]} 歩）、倍々の 11 通りでは {_name(dd.cheapest_best(_coarse, 1e-8))}（{_coarse[(dd.cheapest_best(_coarse, 1e-8), 1e-8)][0]} 歩）。候補が粗いと、目標をちょうど満たす歩数より大きい歩数が選ばれ、費用が多めに出る。

    順位の差が小さいとき、候補の粗さで順位が入れ替わる。この表は、方法の優劣の結論ではなく、この問題・この数え方での例。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    3 つの方法の式・Radau の段の連立・ROS2 の係数・ヤコビアンの費用の数え方はページにある。ここでは繰り返さない。演算の数は、乗加算と除算を 1 と数えた値で、実行時間は測っていない。

    - ページ: [L2-11](../../book/deep-dive/solvers/l2-11-radau-ros-imex.md)
    - 計算: `src/Python/solvers/stiff_rri.py`（`pr_error`、`integrate`、`cheapest`、`imex_run`、`stability_values`）
    - 数値の元: `data/solver-extra-b/rri_order.csv`、`rri_cheapest.csv`、`imex.csv`

    手を動かす所は「対話」の 3 つ。`.mo` の実行の節は、実行しない理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    lam = mo.ui.dropdown(options={f"{x:g}": x for x in dd.PR_LAMBDAS}, value="-1e+06", label="剛さ λ（1/s）")
    steps_kind = mo.ui.dropdown(options=dd.PR_STEPS, value="剛い側（5・10・20・40 歩）", label="歩数の組")
    mo.vstack([
        mo.md("## 対話 1: λ を動かして、次数低下を見る\n\n既定は λ = -1e6、5・10・20・40 歩（ページの剛い側）。λ を -1 に戻して、歩数の組を 8・16・32 歩にすると、剛くない側の傾き（Radau 2 段 3、3 段 5）になる。"),
        mo.hstack([lam, steps_kind], justify="start"),
    ])
    return lam, steps_kind


@app.cell(hide_code=True)
def _(dd, lam, mo, steps_kind):
    _rows = dd.pr_rows(lam.value, steps_kind.value)
    _table = [(n, *[dd.fmt(e, 3) for e in errs], "-" if s is None else f"{s:.2f}") for n, errs, s in _rows]
    mo.vstack([
        mo.md(dd.tbl(["方法", *[f"{n} 歩" for n in steps_kind.value], "傾き（最後の 2 点）"], _table)),
        mo.md("λ が中くらい（-10 から -1000）の傾きは、まだ漸近の値ではない（歩数が少ない）。大きな λ で一定になる所と、小さな λ の所の差が、次数低下。"),
        mo.Html(dd.pr_chart(lam.value, steps_kind.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    kind = mo.ui.dropdown(options=dd.CHEAPEST_KINDS, value="7 % 刻み（91 通り。ページの CSV を読む）", label="歩数の候補の細かさ")
    mo.vstack([
        mo.md("## 対話 2: 候補の細かさを選ぶ\n\n既定は 7 % 刻み（ページの表。S164 で倍々から直した）。倍々や約 1.41 倍刻みを選ぶと、その場で計算し直し、1e-8 の最安が入れ替わる。"),
        kind,
    ])
    return (kind,)


@app.cell(hide_code=True)
def _(dd, kind, mo):
    _t = dd.cheapest_table(kind.value)
    _fine = dd.cheapest_table("fine")
    _cell = lambda v, mark: "届かない" if v is None else (f"**{v[0]} 歩 / {v[1]}**" if mark else f"{v[0]} 歩 / {v[1]}")
    _rows, _diff = [], 0
    for tg in dd.stiff_rri.TARGETS:
        _b = dd.cheapest_best(_t, tg)
        _rows.append((f"{tg:g}", *[_cell(_t[(m, tg)], m == _b) for m in dd.CHEAPEST_NAMES], dd.stiff_rri.NAMES[_b]))
        _diff += dd.cheapest_best(_fine, tg) != _b
    mo.vstack([
        mo.md(dd.tbl(["目標の誤差", *[dd.stiff_rri.NAMES[m] for m in dd.CHEAPEST_NAMES], "最安"], _rows)),
        mo.md(f"各セルは「歩数 / 演算の数」。太字が最安。7 % 刻みの表と最安が違う目標の数: **{_diff}**。"),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    imex_steps = mo.ui.dropdown(options={f"{n} 歩": n for n in dd.IMEX_STEP_CHOICES}, value="80 歩", label="IMEX の問題の歩数")
    mo.vstack([
        mo.md("## 対話 3: 陽的 Euler・IMEX Euler・後退 Euler\n\n拡散（剛い）と 3 次の反応（剛くない）の鎖、40 点、t = 0.2 s まで。歩数を増やすと、陽的 Euler が安定になる境目がどこか。"),
        imex_steps,
    ])
    return (imex_steps,)


@app.cell(hide_code=True)
def _(dd, imex_steps, mo):
    _rows, _need = dd.imex_rows(imex_steps.value)
    _name = {"explicit": "陽的 Euler", "imex": "IMEX Euler", "be": "後退 Euler（Newton）"}
    mo.vstack([
        mo.md(dd.tbl(["方法", "結果", "最大誤差", "演算の数"], [(_name[m], "安定" if r["stable"] else "不安定", "-" if r["max_error"] is None else dd.fmt(r["max_error"], 3), r["ops"]) for m, r in _rows])),
        mo.md(f"陽的 Euler の線形安定の限界から、必要な歩数は約 {_need:.0f} 歩以上。IMEX は剛い部分（三重対角）の分解を 1 回だけで済ませる。演算の数は、IMEX では `g` も `f` 全体と同じに数える（過大に見積もる）。"),
    ])
    return


@app.cell(hide_code=True)
def _(dd, imex_steps, kind, lam, mo, steps_kind):
    # ページの CSV（data/solver-extra-b/）との照合
    _regime = {dd.stiff_rri.STIFF[1]: ("stiff", dd.stiff_rri.STIFF[0]), dd.stiff_rri.NONSTIFF[1]: ("nonstiff", dd.stiff_rri.NONSTIFF[0])}[steps_kind.value]
    _csv = [r for r in dd.csv_rows("solver-extra-b/rri_order.csv") if r["regime"] == _regime[0]]
    _rows = dd.pr_rows(lam.value, steps_kind.value)
    _hit = lam.value == _regime[1]
    _mine = ", ".join(f"{dd.g6(e)}" for e in _rows[-1][1]) if _hit else ""
    _theirs = ", ".join(c["max_error_at_t1"] for c in _csv if c["method"] == _rows[-1][0]) if _hit else ""
    _t = dd.cheapest_table(kind.value)
    _f = dd.cheapest_table("fine")
    _ok = sum(_t[k] == _f[k] for k in _t)
    _im = [r for r in dd.csv_rows("solver-extra-b/imex.csv") if r["steps"] == str(imex_steps.value)]
    _ir = dict(dd.imex_rows(imex_steps.value)[0])
    _fmt_err = lambda v: f"{dd.g6(v['max_error'])}" if v["stable"] else "不安定"
    _imc = "、".join(f"{r['method']} {r['max_error'] or '不安定'}" for r in _im)
    _imm = "、".join(f"{m} {_fmt_err(v)}" for m, v in _ir.items())
    mo.md(f"""
    ## ページの数字との照合

    - `rri_order.csv`（λ が既定の -1e6 か -1 の行。最後の方法 Radau 3 段の誤差）: 計算 {_mine or "（この λ は CSV に無い）"}、CSV は {_theirs or "（この λ は CSV に無い）"}。
    - `rri_cheapest.csv`: 選んだ候補の表の 16 セルのうち、CSV（7 % 刻み）と同じ数 {_ok}。
    - `imex.csv`: 計算 {_imm}、CSV は {_imc}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートでは動かさない

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。ページの OpenModelica の `gbode`・`dassl`・`cvode` の表は、手元の omc 1.27.2 の実行の記録（`data/solver-extra-b/omc_stiff.csv`）で、読むだけにする。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 剛さと陰解法の基本: [L1-5 剛性とは](../../book/deep-dive/solvers/l1-5-stiffness.md)（ノート `dd_solver_explicit_implicit.py`）
    - 安定領域: [L2-3](../../book/deep-dive/solvers/l2-3-stability-regions.md)（ノート `dd_solver_stability.py`）
    - 線形ソルバーの規模: [L2-10 疎行列と Krylov 法](../../book/deep-dive/solvers/l2-10-sparse-krylov.md)（ノート `dd_solver_scale.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
