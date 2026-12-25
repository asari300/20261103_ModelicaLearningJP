import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/network.py）。ページが引く omc の結果（枝の流量・ループの記録）は手元の omc の記録で、このノートは読まず、再計算もしない。ノートが動かすモデルは無く、OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 配管網と弁: 枝を絞ると、弁権限と、閉じた輪の反復

    ページ: [L2-4 配管網](../../book/deep-dive/hvac/l2-4-pipe-network.md)、[L2-5 制御弁](../../book/deep-dive/hvac/l2-5-control-valve.md)、[L3-3 配管網の圧力](../../book/deep-dive/hvac/l3-3-network-pressure.md)。

    - 動かすもの: 水の供給のしかた（圧力差を保つ境界・ポンプ曲線・共通の配管の先の圧力源）、弁の開度、弁の特性と弁権限、コイルの熱容量流量の比、閉じた輪の取り方、補正の倍率、弦の管の初期流量。
    - 見るもの: 3 つの並列の枝の流量と、弁が受け持つ圧力降下の割合、取り付けた弁の流量の割合とコイルの熱量の割合、反復の回数と補正の縮み方。
    - 確かめること: 枝 1 を絞ると、圧力差を保つ境界では他の枝の流量は変わらず、ポンプ曲線でも共通の配管の先の圧力源でも他の枝の流量が増え、その増え方はほぼ同じになる。弁権限が下がるほど、同じ開度（全開を除く）の流量の割合は上がり、使える流量の幅は縮む。コイルの熱量の直線からの偏りは、弁権限が 0.5 以下のどこでも等比率の特性のほうが直線の特性より小さく、弁権限を 0.1 より下げると増える。閉じた輪の反復は、補正の倍率が 1 以下なら小さな輪 2 つのほうが外周を使う輪より少なく、倍率 1 では同時の更新が逐次の 2 倍近くかかる。ニュートンは倍率によらず 5 回前後で終わる。倍率を上げると同時の更新から先に収束しなくなり、2 にすると逐次の更新も収束しない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {s} | {r['flows'][1]:.2f} | {r['flows'][2]:.2f} | {r['gain'][1] * 100:+.1f} ％ |"
        for s in dd.NW_SOURCES for r in [dd.branch_row(s, 0.25)])
    mo.md(f"""
    ## スライド 1: 問い

    3 つの並列の枝（長い枝ほど抵抗が大きい）のうち、枝 1 の弁を開度 0.25 まで絞る。**ほかの枝の流量は変わるか。**

    | 水の供給 | 枝 2 の流量 kg/s | 枝 3 の流量 kg/s | 枝 2 の流量の変化（全開に対する） |
    | --- | --- | --- | --- |
    {_rows}

    枝の端の圧力差を保つ境界では変わらない。ポンプが供給するとポンプ曲線に沿って圧力差が上がり、ほかの枝が増える。共通の配管の先の圧力源でも、ほぼ同じだけ増える。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {b:g} | {dd.installed_pair(b, 0.5, 'linear'):.3f} | {dd.installed_pair(b, 0.5):.3f} | {dd.nw.installed_rangeability(dd.NW_RANGEABILITY, b):.1f} |"
        for b in (1.0, 0.5, 0.3, 0.1))
    mo.md(f"""
    ## スライド 2: 弁権限

    弁権限 β（全開のときに弁が受け持つ圧力降下の割合）を下げると、同じ開度 0.5 の流量の割合と、使える流量の幅はどう変わるか。

    | β | 直線の弁の流量の割合 | 等比率の弁の流量の割合 | 等比率の弁の使える幅（元は {dd.NW_RANGEABILITY:g}） |
    | --- | --- | --- | --- |
    {_rows}

    β が小さいほど、弁は少し開けただけで大きな流量が流れ、幅が縮む。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {z:g} | {b:g} | {dd.nw.linearity_gap(b, dd.fnw.eq, z)[0]:.3f} | {dd.nw.linearity_gap(b, dd.nw.rc_linear, z)[0]:.3f} |"
        for z in (0.2, 0.8) for b in (1.0, 0.5, 0.3, 0.1))
    mo.md(f"""
    ## スライド 3: コイルの熱量を直線にする

    コイルの熱量は流量に対して凸に飽和する。弁の特性と β で、熱量と開度の直線からの最大の偏りはどうなるか。z はコイルの空気側と水側の熱容量流量の比。

    | z | β | 等比率の最大の偏り | 直線の最大の偏り |
    | --- | --- | --- | --- |
    {_rows}

    弁権限 β が 0.5 以下なら、等比率の弁はコイルの飽和を打ち消す向きに効き、偏りは直線の弁より小さい。表の z = 0.8・β = 1 の行は、等比率のほうがわずかに大きい。β を下げすぎると、偏りはまた増える。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {b} | {m} | {dd.hardy_row(b, m)['sweeps']} |" for b in dd.NW_BASES for m in dd.NW_METHODS)
    mo.md(f"""
    ## スライド 4: 閉じた輪の反復

    6 節点・7 本の管・2 つの輪の網（ページと同じ）で、補正が十分小さくなるまでの反復の回数。管 EF・BE の初期流量は 0。

    | 輪の取り方 | 方法 | 反復の回数 |
    | --- | --- | --- |
    {_rows}

    補正の倍率 1 の表で、同時の更新は逐次の 2 倍近くかかる。ニュートンは輪の取り方によらず少ない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L2-4](../../book/deep-dive/hvac/l2-4-pipe-network.md)、[L2-5](../../book/deep-dive/hvac/l2-5-control-valve.md)、[L3-3](../../book/deep-dive/hvac/l3-3-network-pressure.md)
    - 計算: `src/Python/hvac/network.py`（`solve_source`・`main_pipe_source`・`installed_fraction`・`coil_curve`・`linearity_gap`・`hardy_cross`・`newton_loops`）
    - 数値の元: `data/hvac-network/throttle.csv`、`branches_comparison.csv`（Python の列）、`r_constant.csv`、`installed.csv`、`coil_linearity.csv`、`hardy_cross_trace.csv`、`hardy_cross_seeds.csv`

    ページが手元の omc で動かした結果（枝の流量の omc の列、暖房系統、ループの基準圧力、弁の直列の比較、水の膨張）はここでは再計算せず、読まない。手を動かす所は「対話」の 3 つ。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    source = mo.ui.dropdown(options={"圧力差を保つ境界": "pressure", "ポンプ曲線": "pump", "共通の配管の先の圧力源": "main"}, value="ポンプ曲線", label="水の供給のしかた")
    x_open = mo.ui.slider(0.1, 1.0, step=0.05, value=0.4, label="枝 1 の弁の開度", show_value=True, full_width=True)
    mo.vstack([
        mo.md(f"## 対話 1: 枝を絞る（L2-4）\n\n枝の長さは {' ・ '.join(f'{v:g}' for v in dd.nw.LENGTHS)} m。弁は枝 1 にあり、全開で {dd.nw.VALVE['m_nom']:g} kg/s のとき {dd.nw.VALVE['dp_nom'] / 1000:g} kPa。"),
        source,
        x_open,
    ])
    return source, x_open


@app.cell(hide_code=True)
def _(dd, mo, source, x_open):
    _r = dd.branch_row(source.value, x_open.value)
    mo.vstack([
        mo.md("\n".join([
            "| 枝 | 流量 kg/s | 全開に対する変化 |",
            "| --- | --- | --- |",
            *[f"| {i + 1} | {_r['flows'][i]:.3f} | {_r['gain'][i] * 100:+.1f} ％ |" for i in range(3)],
            "",
            f"合計 {_r['total']:.3f} kg/s、枝の端の圧力差 {_r['dp'] / 1000:.2f} kPa、弁が受け持つ圧力降下の割合（弁権限）{_r['valve_share']:.2f}。",
        ])),
        mo.Html(dd.branch_chart(source.value, x_open.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    char = mo.ui.dropdown(options={"直線": "linear", "等比率": "equal percentage"}, value="等比率", label="弁の特性")
    beta = mo.ui.dropdown(options={"1": 1.0, "0.5": 0.5, "0.3": 0.3, "0.1": 0.1, "0.05": 0.05}, value="0.3", label="弁権限 β")
    z = mo.ui.dropdown(options={"0.2": 0.2, "0.5": 0.5, "0.8": 0.8}, value="0.5", label="コイルの熱容量流量の比 z")
    x_v = mo.ui.slider(0.05, 1.0, step=0.05, value=0.5, label="弁の開度", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 弁権限とコイル（L2-5）\n\n取り付けた弁の流量の割合と、そのコイルの熱量の割合（どちらも全開に対する）。"),
        char,
        beta,
        z,
        x_v,
    ])
    return beta, char, x_v, z


@app.cell(hide_code=True)
def _(beta, char, dd, mo, x_v, z):
    _q = dd.installed_pair(beta.value, x_v.value, char.value)
    _duty, _flow = dd.coil_duty(beta.value, x_v.value, z.value, char.value)
    _gap = dd.nw.linearity_gap(beta.value, dd.NW_CHARS[char.value], z.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 取り付けた弁の流量の割合 | {_q:.3f}（開度 {x_v.value:.2f} に対して） |",
            f"| コイルの熱量の割合 | {_duty:.3f} |",
            f"| 熱量の直線からの最大の偏り | {_gap[0]:.3f}（開度 {_gap[1]:.2f} のとき） |",
            f"| 使える流量の幅（元は {dd.NW_RANGEABILITY:g}） | {dd.nw.installed_rangeability(dd.NW_RANGEABILITY, beta.value):.1f} |",
        ])),
        mo.Html(dd.valve_chart(beta.value, z.value, char.value, x_v.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    basis = mo.ui.dropdown(options=list(dd.NW_BASES), value=dd.NW_BASES[0], label="輪の取り方")
    gain = mo.ui.dropdown(options={"0.5": 0.5, "1（ページ）": 1.0, "1.5": 1.5, "1.9": 1.9, "2": 2.0}, value="1（ページ）", label="Hardy Cross の補正の倍率")
    c1 = mo.ui.slider(-15, 15, step=5, value=0, label="管 EF の初期流量 L/s", show_value=True, full_width=True)
    c2 = mo.ui.slider(-15, 15, step=5, value=0, label="管 BE の初期流量 L/s", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 閉じた輪の反復（L3-3）\n\n節点で流量が釣り合う初期値から、補正が小さくなるまでの反復。補正の倍率は Hardy Cross にだけ効く（ニュートンには無い）。"),
        basis,
        gain,
        c1,
        c2,
    ])
    return basis, c1, c2, gain


@app.cell(hide_code=True)
def _(basis, c1, c2, dd, gain, mo):
    _chords = (float(c1.value), float(c2.value))
    _res = {m: dd.hardy_row(basis.value, m, gain.value, _chords) for m in dd.NW_METHODS}
    _lines = [
        "| 方法 | 反復の回数 | 最後の補正 L/s | 節点の流量の釣り合いの誤差 |",
        "| --- | --- | --- | --- |",
        *[f"| {m} | {'収束しない' if r['sweeps'] is None else r['sweeps']} | {r['record'][-1]:.2e} | {r['continuity']:.1e} |" for m, r in _res.items()],
    ]
    mo.vstack([
        mo.md("\n".join(_lines) + f"\n\n逐次の更新で 1 回ごとに補正が縮む比（収束の速さ）は、ヤコビアンから {_res['sequential']['gs']:.3f}。"),
        mo.Html(dd.hardy_chart({m: r['record'] for m, r in _res.items()})),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を比べる（桁はページの書式）
    _checks = {
        "throttle.csv・branches_comparison.csv の Python の列・r_constant.csv（L2-4。枝を絞る）": dd.compare_nw_throttle(),
        "installed.csv・coil_linearity.csv（L2-5。弁権限とコイル）": dd.compare_nw_valve(),
        "hardy_cross_trace.csv・hardy_cross_seeds.csv（L3-3。閉じた輪の反復）": dd.compare_nw_hardy(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。omc の記録の CSV（暖房系統・ループ・水の膨張・弁の直列の比較）は比べていない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の式で、このノートから omc は動かさない。ページにある omc の結果は、手元の omc で作った記録で、ここには置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 公称値と正則化: [L2-6](../../book/deep-dive/hvac/l2-6-nominal-values.md)（ノート `dd_hvac_nominal.py`）
    - 確かめる問い: [exercises/network.md](../../book/deep-dive/hvac/exercises/network.md)
    """)
    return


if __name__ == "__main__":
    app.run()
