import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/doe.py）で、実行できる Modelica のモデルは無い。OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 掃引と実験計画: 点の数と配り方で、何が見えて何が見えないか

    ページ: [L1-1 パラメータスイープと実験計画](../../book/deep-dive/optimization/l1-1-sweep-and-doe.md)。

    - 動かすもの: 格子の点（R と暖房の上限）、点の配り方（格子・無作為・ラテン超方格）、点の数、乱数の種、変数の数と 1 回の時間。
    - 見るもの: 36 章の MPC の部屋の電力量の応答、失敗した点（R = 0）の行、点の置き場所、平均の見積もりの誤差、座標のハッシュ。
    - 確かめること: 格子は変数が増えると回数が掛け算で増える。2 変数では格子がいちばん良いが、無作為は 1 つの種の結果だけでは良し悪しを言えない。種を変えると配置も誤差も変わる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = dd.sweep_rows()
    _ok = sum(r["status"] == "ok" for r in _rows)
    mo.md(f"""
    ## スライド 1: 格子の掃引

    R を {len(dd.doe.GRID_R)} 点、暖房の上限を {len(dd.doe.GRID_CAP)} 点とった格子は {len(_rows)} 通り。成功 {_ok}、失敗 {len(_rows) - _ok}。

    R = 0 は部屋のモデルが拒む値で、わざと入れてある。失敗は捨てずに、`status` の列に残す。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _t = dd.doe.run_count_table()
    mo.md(f"""
    ## スライド 2: 回数は掛け算で増える

    1 変数 10 値なら 10 回、k 変数なら 10^k 回。1 回 12 s なら、{_t[2][0]} 変数で {_t[2][1]} 回（{_t[2][2] / 3600:.1f} 時間）、{_t[5][0]} 変数で {_t[5][1]} 回（{_t[5][2] / 86400:.1f} 日）。

    回数を減らす手は、水準を減らす・効かない変数を固定する・点の置き方を工夫する・並列で壁時計を割る。並列は CPU 時間を減らさない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _e = {r["design"]: r for r in dd.csv_rows("optimization/design_error.csv")}
    mo.md(f"""
    ## スライド 3: 点の置き方

    16 点で電力量の平均を見積もった誤差（200 個の種の二乗平均平方根、ページの表）。

    - 格子（中点）: {_e["midpoint grid"]["error_or_rmse_kwh"]} kWh（1 通りだけ。各軸 16 区間のうち点のある区間は {_e["midpoint grid"]["strata_hit_of_16"]}）
    - 無作為: {_e["random"]["error_or_rmse_kwh"]} kWh（点のある区間は平均 {_e["random"]["strata_hit_of_16"]}）
    - ラテン超方格: {_e["latin hypercube"]["error_or_rmse_kwh"]} kWh（{_e["latin hypercube"]["strata_hit_of_16"]}）

    2 変数の滑らかな関数では格子が勝つ。**1 回の配置の結果は、この表の平均とは別物**。下の対話で種を変えて確かめる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lhs = dd.design_row("lhs", 16, dd.DEFAULT_SEED)
    mo.md(f"""
    ## スライド 4: 種と再現

    ラテン超方格 16 点（種 {dd.DEFAULT_SEED}）の座標を小数 6 桁で書いた SHA-256 の先頭 12 桁は `{_lhs["hash"]}`。同じ種で作り直しても同じ。種が違えば違う。

    乱数を使った実験の記録には、種・点数・範囲・Python の版を残す。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    格子の点の数の式・ラテン超方格の定義・原論文はページにある。ここでは繰り返さない。

    - ページ: [L1-1](../../book/deep-dive/optimization/l1-1-sweep-and-doe.md)
    - 計算: `src/Python/optimization/doe.py`（`grid_sweep`、`run_count_table`、`random_design`、`latin_hypercube`、`midpoint_grid`、`mean_estimates`、`design_hash`）
    - 数値の元: `data/optimization/grid_sweep.csv`、`run_count.csv`、`designs.csv`、`design_error.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    with_zero = mo.ui.checkbox(value=True, label="R = 0（モデルが拒む値）を格子に含める")
    mo.vstack([
        mo.md("## 対話 1: 格子と失敗した点\n\n上限ごとに、R と 24 時間の電力量の線を引く。失敗した点は線に出ない。含める・含めないで、集計がどう変わるかを見る。"),
        with_zero,
    ])
    return (with_zero,)


@app.cell(hide_code=True)
def _(dd, mo, with_zero):
    _rs = dd.doe.GRID_R if with_zero.value else dd.doe.GRID_R[1:]
    _rows = dd.sweep_rows(_rs)
    _by = {(r["r"], r["cap"]): r for r in _rows}
    _head = "| R K/kW | " + " | ".join(f"{c:g} kW" for c in dd.doe.GRID_CAP) + " |"
    _sep = "| --- | " + " | ".join("---" for _ in dd.doe.GRID_CAP) + " |"
    _lines = "\n".join(
        f"| {r:.1f} | " + " | ".join("誤り" if _by[(r, c)]["status"] == "error" else f"{_by[(r, c)]['energy']:.2f}" for c in dd.doe.GRID_CAP) + " |"
        for r in _rs)
    _col = dd.energy_column(_rows)
    _valid = [v for v in _col if v == v]
    _note = (f"電力量の列を `nan` つきで並べて `min` を取ると、{min(_col)!r}。`nan` を除くと {min(_valid):.2f} kWh。"
             "`min` は比較が False になる `nan` が先頭にあると、それを返し続ける。失敗の行を残すときは、集計の前に `status` で選ぶ。"
             if len(_valid) < len(_col) else f"失敗の行が無いので、`min` は {min(_valid):.2f} kWh。")
    mo.vstack([
        mo.md("\n".join([_head, _sep, _lines]) + f"\n\n成功 {len(_valid)}、失敗 {len(_col) - len(_valid)}（全 {len(_rows)}）。{_note}"),
        mo.Html(dd.sweep_chart(_rows)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    kind = mo.ui.dropdown(options=dd.DESIGN_KINDS, value="ラテン超方格", label="配り方")
    npts = mo.ui.slider(4, 64, step=4, value=16, label="点の数（格子は最も近い平方数に切り下げ）", show_value=True)
    seed = mo.ui.number(0, 9999, step=1, value=dd.DEFAULT_SEED, label="乱数の種（ページは 127）")
    mo.vstack([
        mo.md("## 対話 2: 点の配り方を選ぶ\n\n既定（ラテン超方格・16 点・種 127）はページの図と同じ。格子は種を使わない。"),
        mo.hstack([kind, npts, seed], justify="start"),
    ])
    return kind, npts, seed


@app.cell(hide_code=True)
def _(dd, kind, mo, npts, seed):
    _r = dd.design_row(kind.value, npts.value, int(seed.value))
    _seeds = range(int(seed.value), int(seed.value) + 5)
    _scan = [dd.design_row(kind.value, npts.value, s) for s in _seeds] if kind.value != "grid" else []
    _lines = "\n".join(f"| {s} | {x['hit']:.1f} | {x['error']:+.2f} | `{x['hash']}` |" for s, x in zip(_seeds, _scan))
    _text = f"点 {_r['n']}、各軸の区間のうち点のある区間 {_r['hit']:.1f}（平均）、基準の平均 {dd.reference_mean():.2f} kWh との差 {_r['error']:+.3f} kWh、ハッシュ `{_r['hash']}`。"
    if _scan:
        _text += "\n\n### 種を 5 通り変える\n\n| 種 | 各軸の区間のうち点のある区間（平均） | 平均の誤差 kWh（符号つき） | ハッシュ |\n| --- | --- | --- | --- |\n" + _lines
        _text += "\n\n1 つの種の誤差は、符号も大きさも動く。ページの「平均の誤差」は 200 個の種の二乗平均平方根で、1 回の結果とは別の量。"
    else:
        _text += "\n\n格子は種を使わないので、同じ点・同じ誤差。"
    mo.vstack([
        mo.md(_text),
        mo.Html(dd.design_chart(_r["points"], _r["n"])),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    run_err = mo.ui.run_button(label="200 個の種の二乗平均平方根を計算する（1.4 秒ほど）")
    mo.vstack([
        mo.md("## 対話 3: 平均の誤差（200 個の種）\n\nボタンを押すと、16 点で、格子 1 通りと、無作為・ラテン超方格の 200 個の種（127〜326）を計算する（`doe.mean_estimates`）。"),
        run_err,
    ])
    return (run_err,)


@app.cell(hide_code=True)
def _(dd, mo, run_err):
    mo.stop(not run_err.value, mo.md("ボタンを押すと表示します。"))
    _e = dd.error_study()
    _c = {r["design"]: r for r in dd.csv_rows("optimization/design_error.csv")}
    mo.md(f"""
    | 配置 | 各軸の区間のうち点のある区間 | 平均の誤差 kWh（この計算） | CSV |
    | --- | --- | --- | --- |
    | 格子（中点） | 4.0 | {abs(_e["grid_err"]):.3f} | {_c["midpoint grid"]["error_or_rmse_kwh"]} |
    | 無作為 | {_e["random"]["hit"]:.2f} | {_e["random"]["rmse"]:.3f} | {_c["random"]["error_or_rmse_kwh"]} |
    | ラテン超方格 | {_e["lhs"]["hit"]:.2f} | {_e["lhs"]["rmse"]:.3f} | {_c["latin hypercube"]["error_or_rmse_kwh"]} |

    ラテン超方格の行は `shuffle` を使うので、Python の版が違うと CSV と末尾の桁が違いうる（CSV は 3.14.7 で作成）。無作為は `random()` だけなので版が違っても同じ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    levels = mo.ui.slider(2, 20, step=1, value=10, label="1 変数あたりの値の数", show_value=True)
    t_run = mo.ui.dropdown(options={"12 s（SimpleHouse の記録、16 章）": 12.0, "1 s": 1.0, "0.001 s": 0.001}, value="12 s（SimpleHouse の記録、16 章）", label="1 回の時間")
    mo.vstack([
        mo.md("## 対話 4: 変数の数と総時間\n\n既定（10 値・12 s）はページの `run_count.csv`。"),
        mo.hstack([levels, t_run], justify="start"),
    ])
    return levels, t_run


@app.cell(hide_code=True)
def _(dd, levels, mo, t_run):
    def _span(s):
        return f"{s / 60:.0f} 分" if s < 3600 else (f"{s / 3600:.1f} 時間" if s < 172800 else f"{s / 86400:.1f} 日")

    _t = dd.doe.run_count_table(levels.value, t_run.value)
    _lines = "\n".join(f"| {k} | {n} | {t:.4g} s（{_span(t)}） |" for k, n, t in _t)
    mo.md(f"""
    | 変数の数 k | 回数 N = {levels.value}^k | 総時間 |
    | --- | --- | --- |
    {_lines}
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合（既定の値）。乱数に shuffle を使う行は一致の数を数えるだけ（版で列が変わりうる）
    _grid = dd.csv_rows("optimization/grid_sweep.csv")
    _live = dd.sweep_rows()
    _grid_bad = [
        (c["resistance_k_per_kw"], c["heater_limit_kw"]) for c, r in zip(_grid, _live)
        if (c["status"], c["energy_kwh"], c["deviation_kh"]) != (r["status"], "" if r["energy"] is None else f"{r['energy']:.3f}", "" if r["dev"] is None else f"{r['dev']:.2f}")
    ]
    _counts = dd.csv_rows("optimization/run_count.csv")
    _count_bad = [c["variables"] for c, (k, n, t) in zip(_counts, dd.doe.run_count_table()) if (c["runs"], c["total_seconds_at_12_s"]) != (str(n), f"{t:.0f}")]
    _rand = dd.csv_match(zip((f"{v:.6f}" for p in dd.design_points("random", 16, dd.DEFAULT_SEED) for v in p), (f"{v:.6f}" for p in dd.csv_design_points("random") for v in p)))
    _lhs = dd.csv_match(zip((f"{v:.6f}" for p in dd.design_points("lhs", 16, dd.DEFAULT_SEED) for v in p), (f"{v:.6f}" for p in dd.csv_design_points("lhs") for v in p)))
    mo.md(f"""
    ## ページの数字との照合

    - `grid_sweep.csv`（42 行）: 一致しない行 {len(_grid_bad)} 件（0 なら全行が一致）。
    - `run_count.csv`（6 行）: 一致しない行 {len(_count_bad)} 件。
    - `designs.csv` の無作為 16 点（`random()` だけ。版によらない）: 座標 32 個のうち {_rand[0]} 個が一致。
    - `designs.csv` のラテン超方格 16 点（`shuffle` を使う。版で列が変わりうる）: 座標 32 個のうち {_lhs[0]} 個が一致（32 でなければ、この版の `shuffle` は CSV を作った 3.14.7 と列が違う。ページの数字は CSV 側が正）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。OpenModelica の `-override` による同じ格子の掃引は L3-1 のページ（手元の記録）にある。ここにはボタン（`.mo` の実行）も記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 微分の刻みと感度: [L1-2 感度解析の入口](../../book/deep-dive/optimization/l1-2-sensitivity.md)（ノート `dd_optimization_sensitivity.py`）
    - 計算コストと再現性: [L1-11](../../book/deep-dive/optimization/l1-11-cost-reproducibility.md)
    """)
    return


if __name__ == "__main__":
    app.run()
