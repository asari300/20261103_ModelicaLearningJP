import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/oed.py）で、実行できる Modelica のモデルは無い。OpenModelica の実験計画の機能は扱っていない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization_extra as dx

    return dx, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 最適実験計画: 入力の入れ方で、G と C の決まり方が変わる

    ページ: [L2-10 最適実験計画](../../book/deep-dive/optimization/l2-10-experiment-design.md)。

    - 動かすもの: 入力の設計、矩形波の周期、公称の C・G の倍率、パルスの電力と長さ、当てはめの組数と種。
    - 見るもの: 予測した G・C の標準偏差、J の条件数、G と C の相関、最良の周期・パルスの長さ、予測と当てはめ（雑音の組ごと）の標準偏差。
    - 確かめること: 同じ平均の電力でも、入力の形で標準偏差が 2.6 倍変わる。時定数より速い周期は情報が増えない。上限を超える設計は参考値でしかない。予測は当てはめで確かめられるが、当てはめの標準偏差は組数と種で動く。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _t = {r["design"]: r for r in dx.design_rows()}
    _a, _b = _t["constant 1500 W (L1-3)"], _t["one pulse, first 3 h at 3000 W"]
    mo.md(f"""
    ## スライド 1: 入力が情報を決める

    33 章は暖房を 1500 W で一定にした 6 時間のステップ応答。同じ熱量（9 kWh）を、最初の 3 時間だけ 3000 W にして切ると、G の標準偏差は {_a["sd_g"] * 100:.2f} % から {_b["sd_g"] * 100:.2f} %、条件数は {_a["cond"]:.2f} から {_b["cond"]:.2f}、G と C の相関は {_a["corr"]:.2f} から {_b["corr"]:.2f}。

    一定のまま出力を 2 倍（3000 W）にしても標準偏差は半分になるだけで、条件数と相関は変わらない。G と C を分けるのは、入力の形。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _rows, _best = dx.period_scan()
    _tau = dx.oed.ident.C / dx.oed.ident.G
    _p = {r["period"]: r for r in _rows}
    mo.md(f"""
    ## スライド 2: 時定数より速い切り替えは平均される

    矩形波（0 / 3000 W、平均 1500 W）の周期ごとの G の標準偏差は、周期 1200 s で {_p[1200]["sd_g"] * 100:.2f} %、7200 s で {_p[7200]["sd_g"] * 100:.2f} %、21600 s で {_p[21600]["sd_g"] * 100:.2f} %。部屋の時定数 C/G は {_tau:.0f} s で、それより速い周期は一定 1500 W（{dx.design_rows()[0]["sd_g"] * 100:.2f} %）とほとんど変わらない。

    探した範囲の最良は {_best} s。これは 6 時間の窓の長さに等しい、探した範囲の端でもある。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _e = dx.oed.energy_table()
    mo.md(f"""
    ## スライド 3: 上限が最良の入力を決める

    同じ 9 kWh を電力と長さを変えて与える。3000 W の 3 時間は標準偏差 {_e[1]["sd_g"] * 100:.2f} %、4500 W の 2 時間（上限 3000 W を超える）は {_e[2]["sd_g"] * 100:.2f} %、18000 W の 0.5 時間は {_e[4]["sd_g"] * 100:.2f} %。

    上限を外すと短いパルスほど良くなるが、実際の設備には上限と快適さの制約がある。上限を超える行は参考の値。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _c = dx.mc_study("constant", 200, 157000)
    _p = dx.mc_study("pulse3", 200, 157000)
    _t = dx.design_rows()
    mo.md(f"""
    ## スライド 4: 予測を当てはめで確かめる

    予測は σ²(JᵀJ)⁻¹ から。200 通りの雑音（種 157000 から）で実際に当てはめた G の標準偏差は、一定 1500 W で予測 {_t[0]["sd_g"] * 100:.2f} % に対し {_c["sd_g"] * 100:.2f} %、3 時間だけ 3000 W で予測 {_t[2]["sd_g"] * 100:.2f} % に対し {_p["sd_g"] * 100:.2f} %。

    200 通りの標準偏差の誤差は約 5 %。この差は誤差の範囲で、設計の違い（2.6 倍）は予測で見分けられる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    フィッシャー情報・D 最適・予測の式はページにある。ここでは繰り返さない。

    - ページ: [L2-10](../../book/deep-dive/optimization/l2-10-experiment-design.md)
    - 計算: `src/Python/optimization/oed.py`（`design_table`、`period_scan`、`criteria`、`pulse`、`energy_table`、`length_table`、`monte_carlo`）
    - 数値の元: `data/optimization-extra-a/oed_designs.csv`、`oed_periods.csv`、`oed_energy.csv`、`oed_length.csv`、`oed_montecarlo.csv`

    手を動かす所は「対話」。乱数は `random()` だけで、既定の種は 157000（200 通り）。種と組数を変えると、当てはめの標準偏差が動く。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    design = mo.ui.dropdown(options={dx.OED_LABELS[r["design"]]: r["design"] for r in dx.design_rows()}, value="一定 1500 W（基準）", label="入力の設計")
    mo.vstack([
        mo.md("## 対話 1: 入力の設計を選ぶ\n\n平均 1500 W にそろえた設計（と参考の一定 3000 W）の、予測した標準偏差・条件数・相関。"),
        design,
    ])
    return (design,)


@app.cell(hide_code=True)
def _(design, dx, mo):
    _rows = dx.design_rows()
    _r = next(r for r in _rows if r["design"] == design.value)
    _lines = "\n    ".join(f"| {dx.OED_LABELS[x['design']]}{' ◀' if x['design'] == design.value else ''} | {x['mean_w']:.0f} | {x['sd_g'] * 100:.2f} | {x['sd_c'] * 100:.2f} | {x['cond']:.2f} | {x['corr']:.2f} |" for x in _rows)
    mo.md(f"""
    選んだ設計: G の標準偏差 {_r["sd_g"] * 100:.2f} %、C の標準偏差 {_r["sd_c"] * 100:.2f} %、条件数 {_r["cond"]:.2f}、相関 {_r["corr"]:.2f}。

    | 設計 | 平均（W） | G の標準偏差（%） | C の標準偏差（%） | J の条件数 | G と C の相関 |
    | --- | --- | --- | --- | --- | --- |
    {_lines}
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    period = mo.ui.slider(steps=list(dx.oed.PERIODS), value=21600, label="矩形波の周期（s）", show_value=True)
    c_scale = mo.ui.dropdown(options={f"{s:g} 倍": s for s in (0.25, 0.5, 1.0, 2.0, 4.0)}, value="1 倍", label="公称の C を真の値の何倍と仮定するか")
    mo.vstack([
        mo.md("## 対話 2: 周期と、仮定した公称値\n\n矩形波（0 / 3000 W、平均 1500 W）の周期を選ぶ。公称値（計画を作るときに仮定した C）を真の値からずらしても、最良の周期が動くかを見る。"),
        mo.hstack([period, c_scale], justify="start"),
    ])
    return c_scale, period


@app.cell(hide_code=True)
def _(c_scale, dx, mo, period):
    _rows, _best = dx.period_scan(c_scale.value)
    _true_rows, _ = dx.period_scan()
    _r = next(r for r in _true_rows if r["period"] == period.value)
    _hours = dx.best_pulse_hours(c_scale.value)
    mo.vstack([
        mo.md(f"""
        周期 {period.value} s（{period.value / 3600:g} h）: G の標準偏差 {_r["sd_g"] * 100:.2f} %、C の標準偏差 {_r["sd_c"] * 100:.2f} %、条件数 {_r["cond"]:.2f}（真の値での評価）。

        公称の C を {c_scale.value:g} 倍と仮定して計画を探すと、矩形波の最良の周期は {_best} s、3000 W のパルスの最良の長さ（0.5 時間刻み）は {_hours:g} 時間。この 2 つの族では、公称値をずらしても最良は動かない（デューティ比とランダムな列の族でも、動くのは公称値が端のときだけ）。最良の周期は探した範囲の端（21600 s）なので、時定数との関係までは読み切れない。
        """),
        mo.Html(dx.period_chart(_true_rows, period.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    power = mo.ui.dropdown(options={f"{p:g} W": p for p in (1500.0, 3000.0, 4500.0, 9000.0, 18000.0)}, value="3000 W", label="パルスの電力")
    hours = mo.ui.slider(0.5, 6.0, step=0.5, value=3.0, label="パルスの長さ（時間。残りは切ったまま）", show_value=True)
    mo.vstack([
        mo.md("## 対話 3: パルスの電力と長さ\n\n最初の「長さ」時間だけ「電力」を入れて切る（6 時間の窓）。上限 3000 W を超える設計は、参考の値になる。"),
        mo.hstack([power, hours], justify="start"),
    ])
    return hours, power


@app.cell(hide_code=True)
def _(dx, hours, mo, power):
    _r = dx.pulse_row(power.value, hours.value)
    _ref = dx.pulse_row(3000.0, hours.value)
    mo.md(f"""
    {power.value:g} W を {hours.value:g} 時間（熱量 {_r["energy_kwh"]:g} kWh）: G の標準偏差 {_r["sd_g"] * 100:.2f} %、C の標準偏差 {_r["sd_c"] * 100:.2f} %、条件数 {_r["cond"]:.2f}。{"上限 3000 W の範囲内。" if _r["allowed"] else "**上限 3000 W を超える（参考の値）。**"}

    電力を 3000 W に固定した同じ長さでは、G の標準偏差 {_ref["sd_g"] * 100:.2f} %、熱量 {_ref["energy_kwh"]:g} kWh。最良は 4〜4.5 時間付近（ページの表は 1 時間刻みで 4 時間、0.5 時間刻みの探索で 4.5 時間）で、それより延ばすと標準偏差が悪くなる。`G` の情報量は延ばしても増えるが、`G` と `C` の相関が強まって分けにくくなるため（ページの再計算）。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    mc_design = mo.ui.dropdown(options=dx.MC_DESIGNS, value="一定 1500 W", label="入力の設計")
    mc_n = mo.ui.slider(10, 200, step=10, value=200, label="雑音の組数", show_value=True)
    mc_seed = mo.ui.number(0, 10_000_000, step=1000, value=157000, label="先頭の種（ページは 157000）")
    mo.vstack([
        mo.md("## 対話 4: 予測と当てはめ\n\n雑音の組ごとに G・C を当てはめて、標準偏差を測る。組数が少ない・種が違うと、当てはめの標準偏差は予測のまわりで動く。"),
        mo.hstack([mc_design, mc_n, mc_seed], justify="start"),
    ])
    return mc_design, mc_n, mc_seed


@app.cell(hide_code=True)
def _(dx, mc_design, mc_n, mc_seed, mo):
    _pred = dx.oed.criteria(dx.mc_input(mc_design.value))
    _seeds = [int(mc_seed.value) + 1000 * k for k in range(4)]
    _lines = "\n    ".join(f"| {s} | {dx.mc_study(mc_design.value, mc_n.value, s)['sd_g'] * 100:.3f} | {dx.mc_study(mc_design.value, mc_n.value, s)['sd_c'] * 100:.3f} |" for s in _seeds)
    mo.md(f"""
    予測: G {_pred["sd_g"] * 100:.3f} %、C {_pred["sd_c"] * 100:.3f} %。{mc_n.value} 組の当てはめの標準偏差（先頭の種を 1000 ずつずらした 4 つ）:

    | 先頭の種 | 当てはめ: G（%） | 当てはめ: C（%） |
    | --- | --- | --- |
    {_lines}

    標準偏差の標準誤差は約 1/√(2 × 組数)（200 組で約 5 %、10 組で約 22 %）。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    # ページの CSV との照合（既定の値。乱数は random() だけで、版によらない）
    _n, _bad = dx.check_oed()
    mo.md(f"""
    ## ページの数字との照合

    - `oed_designs.csv`・`oed_periods.csv`・`oed_energy.csv`・`oed_length.csv`・`oed_montecarlo.csv` の {_n} 行（200 通りの当てはめを含む）: 一致しない行 {len(_bad)} 件（0 なら全行が一致）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験（33 章の 1R1C と、区分的に一定の入力）で、実行できる Modelica のモデルは無い。公称値は局所の計画で、連続時間の最適入力や複数の実験の逐次の設計は扱っていない。ここにはボタンも記録済みの値の表も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 窓の長さと同定: [L1-3](../../book/deep-dive/optimization/l1-3-identification.md)（ノート `dd_optimization_identify.py`）
    - 同定の妥当性確認: [L1-13](../../book/deep-dive/optimization/l1-13-validate-fit.md)（ノート `dd_optimization_validate.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
