import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の実験（src/Python/solvers/beyond_ode.py）で、実行できる Modelica のモデルは無い。Modelica の `delay` と `Blocks.Noise` は、ページの本文で仕様と標準ライブラリを読んだだけで、実行していない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver_extra as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # ODE の外: 線の方法の格子、Euler–Maruyama の種、遅延

    ページ: [L1-11 ODE の外の方程式](../../book/deep-dive/solvers/l1-11-beyond-ode.md)（前提: [L1-4 次数と精度](../../book/deep-dive/solvers/l1-4-order-accuracy.md)、[L1-5 剛性とは](../../book/deep-dive/solvers/l1-5-stiffness.md)）。

    - 動かすもの: 熱方程式の格子の点の数 m・陽的 Euler の刻みの倍率・初期値の粗さ、SDE の経路の数と乱数の種、DDE の 1 区間の歩数。
    - 見るもの: 最大の固有値と安定の限界、陽的と後退 Euler の演算の数、強収束と弱収束の誤差と傾き、遅延を無視した解との違い。
    - 確かめること: 格子を 2 倍にすると陽的 Euler の演算は約 8 倍。強収束の傾きは種を変えても約 0.5、弱収束は 1。遅延は無視できない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = dd.heat_table()
    mo.md(f"""
    ## スライド 1: 線の方法は、細かくするほど剛くなる

    熱方程式 `u_t = u_xx` を空間の m 点に刻むと m 本の ODE。最大の固有値の大きさは m = {_rows[0]["m"]} で {abs(_rows[0]["lam"]):.1f}、m = {_rows[-1]["m"]} で {abs(_rows[-1]["lam"]):.0f}（約 {abs(_rows[-1]["lam"] / _rows[0]["lam"]):.0f} 倍）。陽的 Euler の限界は `2/|λ|` なので、格子を 2 倍に細かくすると限界の刻みは約 4 分の 1。

    陽的 Euler の演算は m = {_rows[0]["m"]} で {_rows[0]["ops"]}、m = {_rows[-1]["m"]} で {_rows[-1]["ops"]}。後退 Euler（10 歩）は {_rows[0]["be_ops"]} と {_rows[-1]["be_ops"]}。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = dd.sde_rows(dd.beyond_ode.PATHS, dd.beyond_ode.SEED)
    mo.md(f"""
    ## スライド 2: 確率の入る方程式の次数

    `dX = μX dt + σX dW`（μ = σ = 0.5）を Euler–Maruyama 法で解く。経路ごとの誤差の平均（強収束）の傾きは約 {_rows[-1][2]:.2f}、平均値の誤差（弱収束）は約 {_rows[-1][4]:.2f}（N = 128 から 256）。ODE の Euler 法（1 次）と同じ式でも、雑音が X に比例するこの例では強収束は 0.5 次（雑音が一定なら 1 次）で、誤差を 1 桁減らすには刻みを 100 分の 1 にする。

    強収束の数字は、経路の数と種を決めた 1 回の値。種を変えると数字は変わり、傾きは変わらない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _ign, _exact = dd.beyond_ode.dde_ignored()
    mo.md(f"""
    ## スライド 3: 遅延は無視できない

    `y'(t) = -2·y(t - 1)`、`t ≤ 0` で `y = 1`。区間ごとに解くと厳密解が多項式になる。`t = 6` の値は、遅延を無視した `y' = -2y` で {dd.fmt(_ign, 3)}、遅延ありの厳密解で {_exact:.3f}。符号まで違う。

    Euler 法の誤差の傾きは 1（ODE の Euler 法と同じ）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    線の方法の固有値の式・Euler–Maruyama の強収束と弱収束の定義・区間ごとの解法の導出はページにある。ここでは繰り返さない。

    - ページ: [L1-11](../../book/deep-dive/solvers/l1-11-beyond-ode.md)
    - 計算: `src/Python/solvers/beyond_ode.py`（`explicit_euler_heat`、`backward_euler_heat`、`strong_errors`、`weak_errors`、`dde_euler`、`dde_pieces`）
    - 数値の元: `data/solver-extra-b/heat_mol.csv`、`sde_errors.csv`、`dde.csv`

    乱数は Python の `random.Random(種)` の `random()` だけ（正規乱数は Box–Muller）。手を動かす所は「対話」の 3 つ。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    grid = mo.ui.dropdown(options={f"{m} 点": m for m in dd.beyond_ode.GRIDS}, value="20 点", label="格子の点の数 m")
    factor = mo.ui.slider(steps=list(dd.HEAT_FACTORS), value=0.9, label="陽的 Euler の刻み（限界 2/|λ| の何倍か）", show_value=True, full_width=True)
    rough = mo.ui.checkbox(value=False, label="初期値に格子の粗さ（交互に ±1e-3）を足す")
    be_steps = mo.ui.dropdown(options={f"{n} 歩": n for n in dd.HEAT_BE_STEPS}, value="10 歩", label="後退 Euler の歩数")
    mo.vstack([
        mo.md("## 対話 1: 格子を細かくして、刻みの倍率を上げる\n\n既定は m = 20、限界の 0.9 倍（ページの表の行）。倍率を 1 より大きくして、チェックの有無で発散が変わるかを見る。"),
        mo.hstack([grid, be_steps], justify="start"),
        factor,
        rough,
    ])
    return be_steps, factor, grid, rough


@app.cell(hide_code=True)
def _(be_steps, dd, factor, grid, mo, rough):
    _r = dd.heat_row(grid.value, factor.value, rough.value, be_steps.value)
    _result = "発散（最大値が 10 を超えた）" if _r["blows_up"] else f"最大誤差 {dd.fmt(_r['error'], 3)}"
    _note = ""
    if factor.value > 1.0 and not _r["blows_up"]:
        _note = "限界を超えているのに発散して見えない。不安定な成分は、滑らかな初期値には丸め誤差の大きさでしか入っておらず、歩数が少ないと育ちきらない。歩数がまだ足りないだけで、不安定なことは変わらない。チェックを入れるか、倍率を上げるか、格子を細かくする（歩数が増える）と、発散して見える。"
    mo.vstack([
        mo.md(dd.tbl(["m", "最大の固有値の大きさ", "陽的の限界の刻み", "陽的の刻み", "陽的の歩数", "陽的の演算", "初期値", "陽的の結果", "後退 Euler の誤差", "後退 Euler の演算"],
                     [(_r["m"], f"{abs(_r['lam']):.1f}", f"{_r['limit']:.3g} s", f"{factor.value * _r['limit']:.3g} s", _r["steps"], _r["ops"], "粗さ ±1e-3 を足した" if rough.value else "滑らか", _result, dd.fmt(_r["be_error"], 3), _r["be_ops"])])),
        mo.md(_note if _note else "後退 Euler の誤差がほぼ変わらないのは、時間の刻みを歩数で固定したためと考えられる（ページと同じ見立て）。"),
        mo.Html(dd.heat_chart(grid.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    paths = mo.ui.slider(steps=list(dd.SDE_PATHS), value=2000, label="経路の数", show_value=True, full_width=True)
    seed = mo.ui.dropdown(options={("20261217（ページの種）" if s == dd.beyond_ode.SEED else str(s)): s for s in dd.SDE_SEEDS}, value="20261217（ページの種）", label="乱数の種")
    mo.vstack([
        mo.md("## 対話 2: 種と経路の数を変える\n\n既定は 2000 経路、種 20261217（ページの表）。種を変えると強収束の数字は変わるが、傾きは 0.5 の近くに残る。弱収束は標本を使わない式なので、変わらない。"),
        seed,
        paths,
    ])
    return paths, seed


@app.cell(hide_code=True)
def _(dd, mo, paths, seed):
    _rows = dd.sde_rows(paths.value, seed.value)
    _fmt = lambda s: "-" if s is None else f"{s:.2f}"
    _default = dd.sde_strong(dd.beyond_ode.PATHS, dd.beyond_ode.SEED)[dd.beyond_ode.LEVELS[-1]]
    mo.vstack([
        mo.md(dd.tbl(["N", "強収束の誤差", "傾き", "弱収束の誤差", "傾き"], [(n, dd.fmt(s, 3), _fmt(a), dd.fmt(w, 3), _fmt(b)) for n, s, a, w, b in _rows])),
        mo.md(f"N = 256 の強収束の誤差は {dd.fmt(_rows[-1][1], 3)}（ページの種・2000 経路では {dd.fmt(_default, 3)}）。破線の黒は、ページの種・2000 経路の強収束。"),
        mo.Html(dd.sde_chart(paths.value, seed.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    delay_n = mo.ui.slider(steps=list(dd.beyond_ode.DDE_STEPS), value=40, label="遅延の 1 区間の歩数 n", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 遅延の 1 区間を刻む\n\n`h = 1/n` の Euler 法の `t = 6` の誤差。n を 2 倍にすると誤差は約半分（1 次）。"),
        delay_n,
    ])
    return (delay_n,)


@app.cell(hide_code=True)
def _(dd, delay_n, mo):
    _r = dd.dde_row(delay_n.value)
    mo.vstack([
        mo.md(dd.tbl(["n", "h", "t = 6 の誤差", "n の半分からの傾き"], [(_r["n"], f"{1 / _r['n']:.4g}", dd.fmt(_r["error"], 3), "-" if _r["slope"] is None else f"{_r['slope']:.2f}")])),
        mo.Html(dd.dde_chart()),
    ])
    return


@app.cell(hide_code=True)
def _(dd, delay_n, grid, mo, paths, seed):
    # ページの CSV（data/solver-extra-b/）との照合
    _h = dd.pick(dd.csv_rows("solver-extra-b/heat_mol.csv"), m=grid.value)
    _hr = dd.heat_row(grid.value, 0.9, False, 10)
    _rows = dd.sde_rows(paths.value, seed.value)
    _s = dd.pick(dd.csv_rows("solver-extra-b/sde_errors.csv"), N=256)
    _d = dd.pick(dd.csv_rows("solver-extra-b/dde.csv"), steps_per_delay=delay_n.value)
    _same = paths.value == dd.beyond_ode.PATHS and seed.value == dd.beyond_ode.SEED
    mo.md(f"""
    ## ページの数字との照合

    - `heat_mol.csv`（限界の 0.9 倍・後退 Euler 10 歩の行）: 計算 陽的 {_hr["steps"]} 歩・{_hr["ops"]} 演算・後退の誤差 {dd.g6(_hr["be_error"])}、CSV は {_h["explicit_steps"]} 歩・{_h["explicit_ops"]} 演算・{_h["be_error"]}。
    - `sde_errors.csv`（N = 256。経路 2000・ページの種のときだけ強収束を比べる）: 計算 強 {"（種か経路が既定でない）" if not _same else f"{dd.g6(_rows[-1][1])}"}・弱 {dd.g6(_rows[-1][3])}、CSV は 強 {_s["strong_error"]}・弱 {_s["weak_error"]}。
    - `dde.csv`: 計算 {dd.g6(dd.dde_row(delay_n.value)["error"])}、CSV は {_d["error_at_t6"]}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。`delay` 演算子と `Blocks.Noise` は、ページの本文で仕様と標準ライブラリの記述を読んだだけで、実行していない。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 剛い系の方法（陰的 Euler の先）: [L2-11 Radau IIA・Rosenbrock・IMEX](../../book/deep-dive/solvers/l2-11-radau-ros-imex.md)（ノート `dd_solver_stiff_methods.py`）
    - 大きな系の線形ソルバーと並列: [L2-10](../../book/deep-dive/solvers/l2-10-sparse-krylov.md)・[L3-11](../../book/deep-dive/solvers/l3-11-parallel-gpu.md)（ノート `dd_solver_scale.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
