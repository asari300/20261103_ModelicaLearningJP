import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の実験（src/Python/solvers/init_cons.py）で、このノートは OpenModelica を動かさない。ページの omc の表は手元の 1.27.2 の実行の記録（data/solver-extra-a/omc_init.csv）で、ここには置かない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver_extra as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 初期化: 開始値を変えると、素の Newton は収束し、減衰やホモトピーは何を変えるか

    ページ: [L1-9 初期化（整合初期値）](../../book/deep-dive/solvers/l1-9-initialization.md)（前提: [L2-5 陰解法の中身](../../book/deep-dive/solvers/l2-5-implicit-newton.md)）。

    - 動かすもの: 状態の数 n と出力の数 m、開始値 T0、ホモトピーの歩数、DAE の `z0` と刻み h。
    - 見るもの: 素の Newton・減衰つき Newton・ホモトピーの収束と反復回数、残差の曲線、DAE の最初の 1 歩の誤差。
    - 確かめること: 開始値が根から遠いと素の Newton は往復して収束せず、減衰つきは 13 個すべてで収束する。陽的 Euler の最初の 1 歩は `z0` のずれに比例した誤差が残り、刻みには 1 次でしか縮まず、後退 Euler は `z0` に依らない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = [(name, 2 * n + m, n + m, n) for name, n, m in dd.init_cons.EXAMPLES]
    mo.vstack([
        mo.md("""
        ## スライド 1: 問い

        初期化は、状態・導関数・出力を未知数にした代数方程式を解く問題。状態 n 個、出力 m 個の ODE の未知数は `2n + m`、動的な式は `n + m` なので、**初期条件として n 個の式が要る。**
        """),
        mo.md(dd.tbl(["モデル", "未知数 2n+m", "動的な式 n+m", "要る初期条件 n"], _rows)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _t = dd.init_cons.root()
    _plain = dd.init_cons.newton(0.0)
    mo.md(f"""
    ## スライド 2: 素の Newton が収束しない

    飽和する暖房のある部屋の定常状態 `0 = -K·(T - T_env) + Q·tanh(G·(T_set - T))`（K = 1、Q = 10、G = 50、T_set = 5）。根は 1 つ（T = {dd.fmt(_t, 6)}）。

    開始値 T0 = 0 の素の Newton は、{dd.init_cons.MAX_ITER} 回で{"収束した" if _plain[0] else "収束しなかった"}。`tanh` の平らな部分では傾きがほぼ -K なので、1 歩が残差の分だけ動き、10 と -10 の間を往復する。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _ok = dd.init_converged(10)
    _rows = dd.init_rows(0, 10)
    mo.md(f"""
    ## スライド 3: 減衰とホモトピー

    13 個の開始値（-30 から 30 まで 5 刻み）のうち収束した数: 素の Newton {_ok[0]}、減衰つき {_ok[1]}、ホモトピー 10 歩 {_ok[2]}。

    T0 = 0 の反復回数: 減衰つき {_rows[1][2]} 回、ホモトピー 10 歩 {_rows[2][2]} 回。ホモトピーは利得 G を 0.1 から 50 まで等比で上げ、前の解から次を解くので、反復が多い。減衰つきより得になる問題は、このページでは作っていない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _a, _b = dd.init_first_step(0.01, 1.0), dd.init_first_step(0.01, 0.0)
    mo.md(f"""
    ## スライド 4: 整合でない `z0` が最初の 1 歩に残す誤差

    `x' = -x + z`、`0 = x + z - 1`、`x(0) = 1`。整合な `z0` は 0。h = 0.01 s で `z0 = 1` を渡すと、陽的 Euler の誤差は {dd.fmt(_a["explicit_error"], 3)}（`z0 = 0` なら {dd.fmt(_b["explicit_error"], 3)}）。後退 Euler は新しい点の代数方程式を解き直すので、どちらも {dd.fmt(_a["implicit_error"], 3)}。

    これは 1 歩だけの話。導関数も予測に使う DASSL や IDA は、整合でない値にもっと敏感（[L2-6](../../book/deep-dive/solvers/l2-6-dae-math.md)）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の数の数え方・`start` と `fixed` の意味・OpenModelica の実行結果はページにある。ここでは繰り返さない。

    - ページ: [L1-9](../../book/deep-dive/solvers/l1-9-initialization.md)
    - 計算: `src/Python/solvers/init_cons.py`（`counts`、`newton`、`homotopy`、`first_step`、`exact_x`）
    - 数値の元: `data/solver-extra-a/init_basin.csv`、`init_first_step.csv`

    手を動かす所は「対話」の 3 つ。`.mo` の実行の節は、実行しない理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    n_states =mo.ui.slider(1, 6, step=1, value=2, label="状態の数 n", show_value=True)
    n_outputs = mo.ui.slider(0, 6, step=1, value=1, label="出力の数 m", show_value=True)
    mo.vstack([
        mo.md("## 対話 1: 式の数を数える\n\n既定は n = 2、m = 1（仕様 8.6.1 の例）。"),
        mo.hstack([n_states, n_outputs], justify="start"),
    ])
    return n_outputs, n_states


@app.cell(hide_code=True)
def _(dd, mo, n_outputs, n_states):
    _u, _d, _need = dd.init_counts(n_states.value, n_outputs.value)
    mo.md(f"""
    未知数 `2n + m` = **{_u}**、動的な式 `n + m` = **{_d}**、足りない式 = {_u - _d}。要る初期条件は **{_need}** 個（= n）。出力 m を増やしても、要る初期条件の数は変わらない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    start = mo.ui.slider(steps=list(dd.INIT_STARTS), value=0, label="開始値 T0（K）", show_value=True, full_width=True)
    steps = mo.ui.slider(steps=list(dd.HOMOTOPY_STEPS), value=10, label="ホモトピーの歩数", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 開始値と歩数を動かす\n\n根は T = 4.989。T0 = 0 と 10 歩が、ページの表の行。歩数を 1 や 2 にすると、ホモトピーも落ちるか。"),
        start,
        steps,
    ])
    return start, steps


@app.cell(hide_code=True)
def _(dd, mo, start, steps):
    _rows = dd.init_rows(start.value, steps.value)
    _ok = dd.init_converged(steps.value)
    _table = [(name, "収束した" if ok else "収束しない", it, dd.fmt(t, 6) if abs(t) < 1e6 else "発散") for name, ok, it, t in _rows]
    mo.vstack([
        mo.md(dd.tbl(["方法", "結果", "反復回数", "最後の T"], _table)),
        mo.md(f"13 個の開始値のうち収束した数: 素の Newton {_ok[0]}、減衰つき {_ok[1]}、ホモトピー {steps.value} 歩 {_ok[2]}。"),
        mo.Html(dd.init_chart(start.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    z0 = mo.ui.slider(steps=list(dd.INIT_Z0), value=1.0, label="整合でない z0（整合な値は 0）", show_value=True, full_width=True)
    h = mo.ui.dropdown(options={f"{x:g} s": x for x in dd.INIT_H}, value="0.01 s", label="刻み h")
    mo.vstack([
        mo.md("## 対話 3: 整合でない `z0` で 1 歩進める\n\n`x(0) = 1`。陽的 Euler は `z0` をそのまま使い、後退 Euler は代数方程式を解き直す。"),
        z0,
        h,
    ])
    return h, z0


@app.cell(hide_code=True)
def _(dd, h, mo, z0):
    _r = dd.init_first_step(h.value, z0.value)
    _z, _dx = dd.init_cons.consistent(1.0)
    mo.vstack([
        mo.md(dd.tbl(["刻み h", "z0", "陽的 Euler の x", "後退 Euler の x", "厳密な x", "陽的の誤差", "後退の誤差"],
                     [(f"{h.value:g} s", f"{z0.value:g}", f"{dd.g6(_r['explicit'])}", f"{dd.g6(_r['implicit'])}", f"{dd.g6(_r['exact'])}", dd.fmt(_r["explicit_error"], 3), dd.fmt(_r["implicit_error"], 3))])),
        mo.md(f"整合な値は `z = {_z:g}`、`x' = {_dx:g}`。陽的の誤差は、整合な場合との差 `h·(z0 - z)` = {h.value * z0.value:.4g} の分だけ増える。`z0` のずれに比例し、刻みには 1 次でしか縮まない（整合な場合は 2 次）。"),
    ])
    return


@app.cell(hide_code=True)
def _(dd, h, mo, start, steps, z0):
    # ページの CSV（data/solver-extra-a/）との照合
    _b = dd.pick(dd.csv_rows("solver-extra-a/init_basin.csv"), start=start.value)
    _rows = dd.init_rows(start.value, steps.value)
    _hom = {10: ("hom10_ok", "hom10_iter"), 30: ("hom30_ok", "hom30_iter")}.get(steps.value)
    _mine = f"素 {int(_rows[0][1])}/{_rows[0][2]}、減衰 {int(_rows[1][1])}/{_rows[1][2]}" + (f"、ホモトピー {int(_rows[2][1])}/{_rows[2][2]}" if _hom else "")
    _csv = f"素 {_b['plain_ok']}/{_b['plain_iter']}、減衰 {_b['damped_ok']}/{_b['damped_iter']}" + (f"、ホモトピー {_b[_hom[0]]}/{_b[_hom[1]]}" if _hom else "")
    _f = dd.pick(dd.csv_rows("solver-extra-a/init_first_step.csv"), h_s=f"{h.value:g}", z0=f"{z0.value:g}")
    _r = dd.init_first_step(h.value, z0.value)
    mo.md(f"""
    ## ページの数字との照合

    - `init_basin.csv`（収束したか / 反復回数。ホモトピーは 10 歩・30 歩だけ CSV にある）: 計算 {_mine}、CSV は {_csv}。
    - `init_first_step.csv`: 計算 陽的 {_r["explicit"]:.8g}・後退 {_r["implicit"]:.8g}、CSV は {"（この組は CSV に無い）" if _f is None else f"陽的 {_f['explicit_euler_x']}・後退 {_f['backward_euler_x']}"}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートでは動かさない

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。ページの OpenModelica の表（`Steady`・`NoInit`・`Over`・`Under`・`Dae`・`Heater`）は、手元の omc 1.27.2 の実行の記録で、読むだけにする（`data/solver-extra-a/omc_init.csv`）。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 整合な初期値と index: [L2-6 DAE の数学](../../book/deep-dive/solvers/l2-6-dae-math.md)
    - 周期で動く制御器と刻み: [L1-10 クロック](../../book/deep-dive/solvers/l1-10-clocks.md)（ノート `dd_solver_clock.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
