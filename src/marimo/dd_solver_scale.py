import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の実験（src/Python/solvers/sparse_krylov.py と parallel_cost.py）で、実行できる Modelica のモデルは無い。並列の実測（multiprocessing の 1 回の記録）と GPU は、ここでは動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver_extra as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 大きな系: 並べ替えと前処理、並列の上限

    ページ: [L2-10 疎行列と Krylov 法](../../book/deep-dive/solvers/l2-10-sparse-krylov.md)・[L3-11 並列・GPU・大規模系](../../book/deep-dive/solvers/l3-11-parallel-gpu.md)（前提: [L2-5 陰解法の中身](../../book/deep-dive/solvers/l2-5-implicit-newton.md)）。

    - 動かすもの: 2 次元の熱の格子の大きさ m、並べ替えの方法、行列の尺度 s、前処理、1 歩の部品（右辺の評価と三重対角の解）、ワーカーの数 P、独立な計算の数 M。
    - 見るもの: 消去で増える非零の数と演算、GMRES の反復回数、1 歩の仕事量 W と最長の鎖 S から出る加速の上限、`M / ceil(M/P)`。
    - 確かめること: 並べ替えで非零が数分の 1 になる。前処理は反復を減らす。陽的 Euler の 1 歩は並列にしやすく、三重対角を解く陰的 Euler は `W/S` で頭打ち。M が P で割り切れないと周回の端数が無駄になる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.fill_row(20)
    mo.md(f"""
    ## スライド 1: 問い

    陰解法の線形方程式は、行列が疎なら、消去で増える非零（fill-in）が費用を決める。2 次元の熱の格子 m = 20（未知数 {_r["n"]}、A の非零 {_r["nnz_a"]}）で、`L + U` の非零は、自然な順で {_r["natural"][0]}、逆 Cuthill–McKee で {_r["rcm"][0]}、最小次数で {_r["mindeg"][0]}。**並べ替えだけで、費用はどこまで変わるか。**

    分解の掛け足しは {_r["natural"][1]}・{_r["rcm"][1]}・{_r["mindeg"][1]}。密な行列として分解すれば {_r["dense_ops"]}。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _a = dd.gmres_rows(20)
    _s10 = [r for r in _a if r[0] == 10.0][0]
    mo.md(f"""
    ## スライド 2: 前処理で反復が減る

    行列 `A = I + s·L`（m = 20）を GMRES で相対残差 1e-8 まで。s = 10 の反復回数: 前処理なし {_s10[1]}、Jacobi（対角の逆）{_s10[2]}、ILU(0)（パターンを増やさない不完全 LU）{_s10[3]}。s が大きいほど（陰解法の刻みが大きいほど）、前処理なしの反復は増える。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _e, _i = dd.par_rows(1000)
    mo.md(f"""
    ## スライド 3: 1 歩の中の並列

    1 歩を部品に分け、仕事量 W（演算の数）と、コアが無限にあっても逐次になる最長の鎖 S を数える。P 個のコアでの加速は `W / (S + (W - S)/P)`、上限は `W/S`。n = 1000 の鎖で、陽的 Euler の 1 歩（右辺の評価だけ）は W = {_e["work"]}、S = {_e["span"]}、上限 {_e["limit"]:.0f}。線形陰的 Euler の 1 歩（三重対角の分解と解を含む）は W = {_i["work"]}、S = {_i["span"]}、上限 {_i["limit"]:.1f}。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    mo.md(f"""
    ## スライド 4: 独立な計算の周回

    M 個の独立な計算を P 個に割ると `ceil(M/P)` 周回で終わる（長さがそろっていれば）。加速は `M / ceil(M/P)`。M = 10、P = 8 なら {dd.ensemble_speedup(10, 8):.2f}（理想の 8 でなく、2 周回目に端数の 2 個だけが残る）。M = 16 なら P = 8 でちょうど {dd.ensemble_speedup(16, 8):.2f}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    疎な消去のグラフの見方・GMRES の算法・仕事量と鎖の数え方はページにある。ここでは繰り返さない。演算の数は数えた値で、実行時間は測っていない（並列の実測の 1 回の記録はページにあり、ここでは使わない）。

    - ページ: [L2-10](../../book/deep-dive/solvers/l2-10-sparse-krylov.md)、[L3-11](../../book/deep-dive/solvers/l3-11-parallel-gpu.md)
    - 計算: `src/Python/solvers/sparse_krylov.py`（`fill_table`、`scale_table`、`gmres`、`ilu0`）、`src/Python/solvers/parallel_cost.py`（`table`、`speedup`）
    - 数値の元: `data/solver-extra-a/sparse_fill.csv`、`sparse_gmres.csv`、`data/solver-extra-b/parallel_counts.csv`

    手を動かす所は「対話」の 4 つ。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    grid = mo.ui.slider(steps=list(dd.SPARSE_GRIDS), value=20, label="格子の大きさ m（未知数は m²）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 並べ替えと fill-in\n\n既定は m = 20（ページの表の行）。m を大きくすると、自然な順と最小次数の差が開く。"),
        grid,
    ])
    return (grid,)


@app.cell(hide_code=True)
def _(dd, grid, mo):
    _r = dd.fill_row(grid.value)
    _names = (("natural", "自然な順"), ("rcm", "逆 Cuthill–McKee"), ("mindeg", "最小次数"))
    mo.vstack([
        mo.md(dd.tbl(["並べ替え", "L+U の非零", "A の非零との比", "分解の掛け足し", "自然な順との比"],
                     [(label, _r[k][0], f"{_r[k][0] / _r['nnz_a']:.2f}", _r[k][1], f"{_r[k][1] / _r['natural'][1]:.2f}") for k, label in _names])),
        mo.md(f"未知数 n = {_r['n']}、A の非零 {_r['nnz_a']}、密な行列として分解した場合の演算 {_r['dense_ops']}。"),
        mo.Html(dd.fill_chart(grid.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    gm = mo.ui.dropdown(options={f"{m}（未知数 {m * m}）": m for m in dd.GMRES_GRIDS}, value="20（未知数 400）", label="格子の大きさ m")
    scale = mo.ui.slider(steps=list(dd.GMRES_SCALES), value=10.0, label="行列の尺度 s（A = I + s·L）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: GMRES と前処理\n\n既定は m = 20、s = 10（ページの表の行）。s を大きくする（陰解法の刻みを大きくする）と、前処理なしの反復はどうなるか。m = 30 の初回の計算は 1 秒ほどかかる。"),
        gm,
        scale,
    ])
    return gm, scale


@app.cell(hide_code=True)
def _(dd, gm, mo, scale):
    _row = [r for r in dd.gmres_rows(gm.value) if r[0] == scale.value][0]
    mo.vstack([
        mo.md(dd.tbl(["m", "s", "前処理なし", "Jacobi", "ILU(0)", "なし / ILU(0)"], [(gm.value, f"{scale.value:g}", _row[1], _row[2], _row[3], f"{_row[1] / _row[3]:.2f}")])),
        mo.md("反復回数は、相対残差が 1e-8 を下回るまで（再開なし）。ILU(0) は 1 回の反復あたりの費用が増えるので、反復の回数だけで得とは言えない。"),
        mo.Html(dd.gmres_chart(gm.value, scale.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    par_n = mo.ui.dropdown(options={f"{n}": n for n in dd.PAR_N}, value="1000", label="鎖の長さ n")
    workers = mo.ui.slider(steps=list(dd.PAR_P), value=8, label="ワーカーの数 P", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 1 歩の中の並列の上限\n\n既定は n = 1000、P = 8。P を 1024 まで上げても、陰的 Euler の加速は `W/S` を超えない。n を変えても上限はほとんど変わらない。"),
        par_n,
        workers,
    ])
    return par_n, workers


@app.cell(hide_code=True)
def _(dd, mo, par_n, workers):
    _rows = dd.par_rows(par_n.value)
    _label = {"explicit": "陽的 Euler の 1 歩", "implicit": "線形陰的 Euler の 1 歩"}
    _table = [(_label[r["method"]], r["work"], r["span"], f"{r['serial_fraction']:.3f}", f"{r['limit']:.1f}", f"{dd.parallel_cost.speedup(r['work'], r['span'], workers.value):.2f}") for r in _rows]
    mo.vstack([
        mo.md(dd.tbl(["方法", "仕事量 W", "最長の鎖 S", "逐次の割合 S/W", "上限 W/S", f"P = {workers.value} の加速"], _table)),
        mo.md("この数え方は、三重対角の連鎖を並列にしない前提。循環簡約などで三重対角を並列にする方法には当てはまらない。通信とスレッドの起動の費用も数えていない。"),
        mo.Html(dd.par_chart(par_n.value, workers.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    runs = mo.ui.slider(steps=list(dd.PAR_M), value=10, label="独立な計算の数 M", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 4: 独立な計算を P 個に割る\n\nワーカーの数 P は対話 3 と同じ。M = 10、P = 8 では端数が出る。M = 16 なら P = 8 でちょうど割り切れる。"),
        runs,
    ])
    return (runs,)


@app.cell(hide_code=True)
def _(dd, mo, runs, workers):
    _rounds = -(-runs.value // workers.value)
    mo.vstack([
        mo.md(dd.tbl(["M", "P", "周回 ceil(M/P)", "加速 M/ceil(M/P)", "理想 min(M, P)"], [(runs.value, workers.value, _rounds, f"{dd.ensemble_speedup(runs.value, workers.value):.2f}", min(runs.value, workers.value))])),
        mo.Html(dd.ensemble_chart(runs.value, workers.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, gm, grid, mo, par_n, scale, workers):
    # ページの CSV（data/solver-extra-a/・data/solver-extra-b/）との照合
    _f = [r for r in dd.csv_rows("solver-extra-a/sparse_fill.csv") if r["m"] == str(grid.value)]
    _r = dd.fill_row(grid.value)
    _fill_csv = "（この m は CSV に無い）" if not _f else "、".join(f"{c['order']} {c['nnz_lu']}/{c['factor_ops']}" for c in _f)
    _fill_mine = "、".join(f"{k} {_r[k][0]}/{_r[k][1]}" for k in ("natural", "rcm", "mindeg"))
    _row = [r for r in dd.gmres_rows(gm.value) if r[0] == scale.value][0]
    _g = dd.pick(dd.csv_rows("solver-extra-a/sparse_gmres.csv"), case="scale", value=f"{scale.value:g}") if gm.value == 20 else None
    _g2 = dd.pick(dd.csv_rows("solver-extra-a/sparse_gmres.csv"), case="grid", value=gm.value) if scale.value == 10.0 else None
    _gc = _g or _g2
    _p = [dd.pick(dd.csv_rows("solver-extra-b/parallel_counts.csv"), method=r["method"], workers=workers.value) for r in dd.par_rows(par_n.value)]
    _pm = "、".join(f"{r['method']} {dd.parallel_cost.speedup(r['work'], r['span'], workers.value):.4f}" for r in dd.par_rows(par_n.value))
    _pc = "（この P か n は CSV に無い）" if (None in _p or par_n.value != 1000) else "、".join(f"{c['method']} {c['speedup']}" for c in _p)
    mo.md(f"""
    ## ページの数字との照合

    - `sparse_fill.csv`（各並べ替えの `L+U` の非零 / 掛け足し）: 計算 {_fill_mine}、CSV は {_fill_csv}。
    - `sparse_gmres.csv`（前処理なし / ILU(0)。m = 20 の尺度の行と、s = 10 の格子の行）: 計算 {_row[1]} / {_row[3]}、CSV は {"（この組は CSV に無い）" if _gc is None else f"{_gc['none']} / {_gc['ilu0']}"}。
    - `parallel_counts.csv`（n = 1000 のとき）: 計算 {_pm}、CSV は {_pc}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。SUNDIALS の線形ソルバー・OpenModelica の `-jacobianThreads` と `--parmodauto`・GPU は動かしていない（ページの本文のとおり）。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 陰解法の中身と Newton 法: [L2-5](../../book/deep-dive/solvers/l2-5-implicit-newton.md)
    - 線の方法で細かい格子が剛くなる理由: [L1-11](../../book/deep-dive/solvers/l1-11-beyond-ode.md)（ノート `dd_solver_beyond_ode.py`）
    - 多数の計算を回す側: [最適化の L1-1 掃引と実験計画](../../book/deep-dive/optimization/l1-1-sweep-and-doe.md)
    """)
    return


if __name__ == "__main__":
    app.run()
