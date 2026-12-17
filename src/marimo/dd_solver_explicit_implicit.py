import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/solvers/experiments.py）で、実行できる Modelica のモデルは無い。OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 陽解法と陰解法: 刻みを大きくすると何が起きるか

    ページ: [L1-3 陽解法と陰解法](../../book/deep-dive/solvers/l1-3-explicit-implicit.md)、[L1-5 剛性とは](../../book/deep-dive/solvers/l1-5-stiffness.md)。

    - 動かすもの: 刻み dt（`2/λ` の何倍か）、剛さ λ（1 秒あたり）、2 つの貯めの系の刻み。
    - 見るもの: 1 歩の倍率（陽 Euler `1-λ·dt`、陰 Euler `1/(1+λ·dt)`）と、陽 Euler が発散する境目 `λ·dt = 2`。
    - 確かめること: 陰 Euler は刻みをどれだけ大きくしても発散しない。ただし正確とは限らない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _row = dd.limit_row(1000.0, 0.0021)
    mo.md(f"""
    ## スライド 1: 問い

    `der(x) = -1000*x` を陽 Euler で解く。**刻みをどこまで大きくできるか。**

    倍率は `1 - λ·dt`。大きさが 1 を超えると、値は符号を変えながら増える。境目は `dt = 2/λ` = {_row["limit"]} s。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _below, _above = dd.limit_row(1000.0, 0.0019), dd.limit_row(1000.0, 0.0021)
    mo.md(f"""
    ## スライド 2: 境目の前後

    λ = 1000 で 100 歩進めたあとの |x|（x(0) = 1）。

    | dt | 倍率 `1-λ·dt` | 100 歩後の \\|x\\| |
    | --- | --- | --- |
    | 0.0019 s | {_below["explicit"]:.2f} | {dd.fmt(_below["magnitude"])} |
    | 0.0021 s | {_above["explicit"]:.2f} | {dd.fmt(_above["magnitude"])} |

    境目をわずかに越えただけで、縮む系が 1e4 倍に膨らむ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _t = dd.two_mode_row(0.0025)
    _u = dd.two_mode_row(0.0016)
    mo.md(f"""
    ## スライド 3: 剛さ（固有値 -1 と -1000）

    速く減る成分があるせいで、ゆっくり減る成分を見たいだけなのに刻みが縛られる。

    - dt = 0.0025 s: 陽 Euler は {_t["diverged_at"]} 歩目で発散。陰 Euler の誤差は {dd.fmt(_t["implicit_error"])} V。
    - dt = 0.0016 s: 陽 Euler の誤差 {dd.fmt(_u["explicit_error"])} V、陰 Euler {dd.fmt(_u["implicit_error"])} V。刻みが境目の内側なら、2 つの誤差は同じ程度。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 4: 安定は正確ではない

    陰 Euler は倍率が 1 未満のまま減るが、`z = λ·dt` が小さい（刻みが大きい）と、厳密な `exp(z)` よりずっと大きい倍率を使う。速く消えるはずの成分が、ゆっくり消える成分として扱われる。

    陰解法でも、刻みは精度から決める。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出と数値例はページにある。ここでは繰り返さない。

    - ページ: [L1-3](../../book/deep-dive/solvers/l1-3-explicit-implicit.md)、[L1-5](../../book/deep-dive/solvers/l1-5-stiffness.md)
    - 計算: `src/Python/solvers/experiments.py`（`scan_limit`、`explicit_gain`、`implicit_gain`、`two_mode_run`）
    - 数値の元: `data/solvers/limit_scan.csv`、`two_mode.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    lam = mo.ui.dropdown(options={f"{x:g} 1/s": x for x in dd.LAMBDAS}, value="1000 1/s", label="剛さ λ（速い成分）")
    factor = mo.ui.slider(steps=list(dd.LIMIT_FACTORS), value=1.05, label="dt ÷ (2/λ)", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 刻みと剛さを選ぶ\n\n`dt ÷ (2/λ)` が 1 を越えると陽 Euler の倍率の大きさが 1 を超える。λ = 1000 のとき 1.05 は dt = 0.0021 s で、ページの表の行。"),
        lam,
        factor,
    ])
    return factor, lam


@app.cell(hide_code=True)
def _(dd, factor, lam, mo):
    _lam = lam.value
    _dt = dd.snapped_dt(_lam, factor.value)
    _r = dd.limit_row(_lam, _dt)
    _verdict = "発散する（大きさ 1 超）" if abs(_r["explicit"]) > 1.0 + 1e-12 else ("ちょうど境目（大きさ 1）" if abs(abs(_r["explicit"]) - 1.0) <= 1e-12 else "減る")
    mo.vstack([
        mo.md(f"""
        | dt | z = -λ·dt | 陽 Euler の倍率 | 陰 Euler の倍率 | 陽 Euler の 100 歩後の \\|x\\| | 判定 |
        | --- | --- | --- | --- | --- | --- |
        | {dd.fmt(_dt)} s | {_r["z"]:.4g} | {_r["explicit"]:.4g} | {_r["implicit"]:.4g} | {dd.fmt(_r["magnitude"])} | 陽 Euler は{_verdict} |

        陰 Euler の倍率は、刻みをどれだけ大きくしても 0 と 1 の間。
        """),
        mo.Html(dd.gain_chart(_lam, _dt)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    two = mo.ui.slider(steps=list(dd.fig_solvers.TWO_MODE_DTS[::-1]), value=0.0025, label="刻み dt（s）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 固有値 -1 と -1000 の 2 つの貯め\n\n5 s まで解く。誤差は t ≥ 0.1 s の x1 の最大誤差（陽 Euler が途中で発散したら空）。"),
        two,
    ])
    return (two,)


@app.cell(hide_code=True)
def _(dd, mo, two):
    _r = dd.two_mode_row(two.value)
    _ex = f"{_r['diverged_at']} 歩目で発散" if _r["diverged_at"] else dd.fmt(_r["explicit_error"]) + " V"
    mo.md(f"""
    | dt | 5 s までの歩数 | 陽 Euler | 陰 Euler の誤差 |
    | --- | --- | --- | --- |
    | {two.value:g} s | {_r["steps"]} | {_ex} | {dd.fmt(_r["implicit_error"])} V |

    刻みが `2/1000 = 0.002 s` を下回ると、陽 Euler も計算できる。その代わり歩数が増える。
    """)
    return


@app.cell(hide_code=True)
def _(dd, factor, lam, mo, two):
    # ページの CSV（data/solvers/）との照合。lam = 1000 の格子の点だけが CSV にある
    _rows = dd.csv_rows("solvers/limit_scan.csv")
    _dt = dd.snapped_dt(lam.value, factor.value)
    _hit = dd.pick(_rows, dt_s=f"{_dt:.10g}") if lam.value == 1000.0 else None
    _r = dd.limit_row(lam.value, _dt)
    _two = dd.pick(dd.csv_rows("solvers/two_mode.csv"), dt_s=f"{two.value:.10g}")
    mo.md(f"""
    ## ページの数字との照合

    - 対話 1（λ = 1000 のとき）: 計算 {_r["magnitude"]:.4g}、`limit_scan.csv` は {_hit["abs_x_after_steps"] if _hit else "（この dt は CSV に無い）"}。
    - 対話 2: 計算の陰 Euler の誤差 {dd.two_mode_row(two.value)["implicit_error"]:.4g}、`two_mode.csv` は {_two["implicit_error_after_0.1_s_v"] if _two else "（行なし）"}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。OpenModelica での確かめ（05 章・L3-1）は別の資料にある。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 次数の測り方: [L1-4 次数と精度](../../book/deep-dive/solvers/l1-4-order-accuracy.md)（ノート `dd_solver_order.py`）
    - 安定領域の厳密な言い方: [L2-3](../../book/deep-dive/solvers/l2-3-stability-regions.md)（ノート `dd_solver_stability.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
