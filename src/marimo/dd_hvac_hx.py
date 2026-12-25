import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/hx.py）で、ノートが動かすモデルは無い。Buildings の ε-NTU コイルを omc で動かした記録（data/hvac-hx-omc/）は L2-2 が読むだけで、このノートは omc を動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 熱交換器: UA・LMTD・有効度と NTU、部分負荷

    ページ: [L1-3 熱交換器の設計式](../../book/deep-dive/hvac/l1-3-heat-exchanger.md)、[L2-2 有効度-NTU 法](../../book/deep-dive/hvac/l2-2-effectiveness-ntu.md)。

    - 動かすもの: 流れの形（向流・並流）、UA、両側の流量、NTU と熱容量比 Cr、水側の流量の比、空気側の流量、水側の抵抗の割合、セルの数。
    - 見るもの: 熱量・出口温度・有効度、両端の温度差と対数平均、有効度と NTU の図、部分負荷の熱量の割合、セルの数と誤差。
    - 確かめること: 同じ UA と入口でも、向流のほうが並流より熱量が大きい。Cr が 0 では流れの形に依らない。有効度は NTU とともに増えるが、頭打ちになる。流量を絞ると、UA が流量に従うとき熱量はさらに落ちる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _c, _p = dd.exchanger_row("counter", dd.fhx.UA, dd.fhx.C_H, dd.fhx.C_C), dd.exchanger_row("parallel", dd.fhx.UA, dd.fhx.C_H, dd.fhx.C_C)
    mo.md(f"""
    ## スライド 1: 問い

    高温の水 80 ℃（0.50 kg/s）と低温の水 20 ℃（0.40 kg/s）。UA を同じにして、**向流と並流で熱量はどれだけ違うか。**

    | 流れ | 有効度 | 熱量 kW | 高温側の出口 K | 低温側の出口 K | 対数平均温度差 K |
    | --- | --- | --- | --- | --- | --- |
    | 向流 | {_c["eps"]:.4f} | {_c["q"] / 1000:.2f} | {_c["t_hot_out"]:.2f} | {_c["t_cold_out"]:.2f} | {_c["lmtd"]:.2f} |
    | 並流 | {_p["eps"]:.4f} | {_p["q"] / 1000:.2f} | {_p["t_hot_out"]:.2f} | {_p["t_cold_out"]:.2f} | {_p["lmtd"]:.2f} |

    熱量は熱収支（流量 × 温度差）でも、UA × 対数平均温度差でも出る。後者は出口の温度が先に要る。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {n:g} | " + " | ".join(f"{dd.hx.eps(f, n, cr):.4f}" for f, cr in (("counter", 0.0), ("counter", 0.5), ("counter", 1.0), ("parallel", 0.5), ("parallel", 1.0))) + " |"
        for n in (0.5, 1.0, 2.0, 5.0))
    mo.md(f"""
    ## スライド 2: 有効度は NTU と Cr で決まる

    NTU = UA ÷ 小さい側の熱容量流量、Cr = 小さい側 ÷ 大きい側。出口が分からなくても、ε から熱量と出口が出る（反復が要らない）。

    | NTU | 向流 Cr 0 | 向流 Cr 0.5 | 向流 Cr 1 | 並流 Cr 0.5 | 並流 Cr 1 |
    | --- | --- | --- | --- | --- | --- |
    {_rows}

    Cr が 0 のとき向流と並流は同じ。並流の ε は NTU を大きくしても 1/(1 + Cr) 以上にならない（Cr 0.5 で {dd.eps_limit("parallel", 0.5):.4f}）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _a, _b = dd.coil_part_load("a", 0.5), dd.coil_part_load("b", 0.5)
    mo.md(f"""
    ## スライド 3: 流量を絞ると、熱量は流量ほどには減らない

    水と空気のコイル（定格の有効度 {dd.fhx.EPS_NOM:g}）の水側の流量を定格の半分にした熱量の割合。UA を一定にした場合と、UA が両側の流量に従う場合。

    | 空気の流量 kg/s | UA 一定 | UA が流量に従う |
    | --- | --- | --- |
    | {dd.fhx.AIR["a"]:g} | {_a["frac_const"]:.4f} | {_a["frac_var"]:.4f} |
    | {dd.fhx.AIR["b"]:g} | {_b["frac_const"]:.4f} | {_b["frac_var"]:.4f} |

    水側を半分にしても熱量は半分より大きく、UA が流量に従うと、そのぶん小さくなる（水側の対流熱伝達率が下がる）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {n} | {dd.cells_row(n)['counter']['err']:.4f} | {dd.cells_row(n)['parallel']['err']:.4f} |" for n in (1, 4, 16, 64))
    mo.md(f"""
    ## スライド 4: セルに切ると、解析解に近づく

    熱交換器を N 個のよく混ざったセルに切った数値解の、解析解（ε-NTU）に対する相対誤差（割合）。N が 1 のとき、向流と並流の熱量は同じになる。

    | N | 向流の誤差 | 並流の誤差 |
    | --- | --- | --- |
    {_rows}

    誤差はすべて負（熱量を小さく見積もる）で、N を 2 倍にすると誤差は 0.5〜0.6 倍で、N が大きいほど 0.5 倍に近づく（1 次に近づく）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L1-3](../../book/deep-dive/hvac/l1-3-heat-exchanger.md)、[L2-2](../../book/deep-dive/hvac/l2-2-effectiveness-ntu.md)
    - 計算: `src/Python/hvac/hx.py`（`exchanger`・`end_differences`・`lmtd`・`eps`・`coil_nominal`・`coil_duty`・`discretized_q`）
    - 数値の元: `data/hvac-hx/l13_main.csv`、`l13_ua_sweep.csv`、`l22_eps_ntu.csv`、`l22_part_load.csv`、`l22_water_share.csv`、`l22_cells.csv`

    手を動かす所は「対話」の 4 つ。`.mo` の実行の節は、このノートが omc を動かさない理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    flow = mo.ui.dropdown(options={"向流": "counter", "並流": "parallel"}, value="向流", label="流れの形")
    ua = mo.ui.dropdown(options={f"{u:g} W/K": u for u in sorted({*dd.UA_OPTIONS, dd.fhx.UA})}, value=f"{dd.fhx.UA:g} W/K", label="UA")
    m_hot = mo.ui.slider(0.1, 1.0, step=0.1, value=0.5, label="高温側の流量 kg/s", show_value=True, full_width=True)
    m_cold = mo.ui.slider(0.1, 1.0, step=0.1, value=0.4, label="低温側の流量 kg/s", show_value=True, full_width=True)
    fixed = mo.ui.checkbox(value=False, label="高温側を一定の温度にする（Cr = 0）")
    mo.vstack([
        mo.md("## 対話 1: 設計式（L1-3）\n\n入口は高温側 80 ℃・低温側 20 ℃。UA を大きくすると、対数平均を作る両端の温度差が 0 以下になる（丸めで）。そのとき対数平均は出ない。出る場合も、UA が 10000 W/K 以上だと端の差が小さく、UA × 対数平均が丸めで Q から最大で 0.04 %（10000 W/K）〜1.6 %（40000 W/K）ずれる。"),
        flow,
        ua,
        m_hot,
        m_cold,
        fixed,
    ])
    return fixed, flow, m_cold, m_hot, ua


@app.cell(hide_code=True)
def _(dd, fixed, flow, m_cold, m_hot, mo, ua):
    _r = dd.exchanger_flows(flow.value, ua.value, m_hot.value, m_cold.value, fixed.value)
    _lm = "出ない（両端の差が 0 以下）" if _r["lmtd"] is None else f"{_r['lmtd']:.2f} K"
    _via = "出ない" if _r["q_lmtd"] is None else f"{_r['q_lmtd'] / 1000:.2f} kW"
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| NTU・Cr | {_r['ntu']:.3f}・{_r['cr']:.3f} |",
        f"| 有効度 ε | {_r['eps']:.4f} |",
        f"| 熱量 Q | {_r['q'] / 1000:.2f} kW |",
        f"| 高温側の出口 | {_r['t_hot_out']:.2f} K |",
        f"| 低温側の出口 | {_r['t_cold_out']:.2f} K |",
        f"| 両端の温度差 | {_r['d1']:.2f} K・{_r['d2']:.2f} K |",
        f"| 対数平均温度差 | {_lm} |",
        f"| 算術平均温度差 | {_r['amtd']:.2f} K |",
        f"| UA × 対数平均（Q と一致するはず。UA が大きいと丸めでずれる） | {_via} |",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    flow_e = mo.ui.dropdown(options={"向流": "counter", "並流": "parallel"}, value="向流", label="流れの形")
    ntu = mo.ui.slider(0.1, 6.0, step=0.1, value=1.0, label="NTU", show_value=True, full_width=True)
    cr = mo.ui.slider(0.0, 1.0, step=0.1, value=0.5, label="熱容量比 Cr", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: ε と NTU（L2-2）\n\n図は、Cr が 0・0.5・1 の曲線と、選んだ点。"),
        flow_e,
        ntu,
        cr,
    ])
    return cr, flow_e, ntu


@app.cell(hide_code=True)
def _(cr, dd, flow_e, mo, ntu):
    mo.vstack([
        mo.md(f"ε = {dd.hx.eps(flow_e.value, ntu.value, cr.value):.4f}。NTU = 1000 のときの有効度は {dd.eps_limit(flow_e.value, cr.value):.4f}（Cr = 1 の向流だけは、NTU を大きくしても 1 に近づくのが遅く、1000 でも 1 に届かない）。Cr が 0 のとき（相変化など）は 1 - exp(-NTU) = {dd.hx.eps_single_stream(ntu.value):.4f}。"),
        mo.Html(dd.eps_chart(flow_e.value, (0.0, 0.5, 1.0), ntu.value, cr.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    air = mo.ui.dropdown(options={f"{dd.fhx.AIR[k]:g} kg/s": k for k in dd.fhx.AIR}, value="0.8 kg/s", label="空気の流量（定格）")
    frac = mo.ui.slider(0.1, 1.0, step=0.05, value=0.5, label="水側の流量 ÷ 定格", show_value=True, full_width=True)
    r_nom = mo.ui.dropdown(options={f"{r:.3g}": r for r in dd.R_OPTIONS}, value="0.667", label="空気側 ÷ 水側の熱伝達（hA）の比 R（定格）")
    mo.vstack([
        mo.md("## 対話 3: 部分負荷（L2-2）\n\n定格は水 353.15 K、空気 283.15 K、水 0.25 kg/s、有効度 0.6。R が大きいほど、水側の抵抗が全体の中で占める割合が大きい。"),
        air,
        frac,
        r_nom,
    ])
    return air, frac, r_nom


@app.cell(hide_code=True)
def _(air, dd, frac, mo, r_nom):
    _x = dd.coil_part_load(air.value, frac.value, r_nom.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | UA 一定 | UA が流量に従う |",
            "| --- | --- | --- |",
            f"| 熱量 | {_x['q_const'] / 1000:.2f} kW | {_x['q_var'] / 1000:.2f} kW |",
            f"| 定格に対する割合 | {_x['frac_const']:.4f} | {_x['frac_var']:.4f} |",
            f"| 有効度 | {_x['eps_const']:.4f} | {_x['eps_var']:.4f} |",
            f"| UA | 一定 | {_x['ua_var']:.1f} W/K |",
        ])),
        mo.Html(dd.part_load_chart(air.value, r_nom.value, frac.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    cells = mo.ui.dropdown(options={str(n): n for n in dd.CELL_OPTIONS}, value="8", label="セルの数 N")
    mo.vstack([
        mo.md("## 対話 4: セルの数（L2-2）\n\nL1-3 の主ケース（UA 2500 W/K）。N が 1 の熱量は、向流・並流とも同じ。"),
        cells,
    ])
    return (cells,)


@app.cell(hide_code=True)
def _(cells, dd, mo):
    _r = dd.cells_row(cells.value)
    _ref = {f: dd.exchanger_row(f, dd.fhx.UA, dd.fhx.C_H, dd.fhx.C_C)["q"] for f in ("counter", "parallel")}
    mo.md("\n".join([
        "| 流れ | セルに切った熱量 | 解析解（ε-NTU） | 相対誤差 |",
        "| --- | --- | --- | --- |",
        f"| 向流 | {_r['counter']['q'] / 1000:.3f} kW | {_ref['counter'] / 1000:.3f} kW | {_r['counter']['err'] * 100:.3f} % |",
        f"| 並流 | {_r['parallel']['q'] / 1000:.3f} kW | {_ref['parallel'] / 1000:.3f} kW | {_r['parallel']['err'] * 100:.3f} % |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を相対 1e-9 で比べる
    _checks = {
        "l13_main.csv（L1-3。向流・並流）": dd.compare_main(),
        "l13_ua_sweep.csv（L1-3。UA）": dd.compare_ua_sweep(),
        "l22_eps_ntu.csv（L2-2。NTU と熱容量比）": dd.compare_eps_ntu(),
        "l22_part_load.csv・l22_water_share.csv（L2-2。部分負荷）": dd.compare_part_load(),
        "l22_cells.csv（L2-2。セルの数）": dd.compare_cells(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートは omc を動かさない

    ページ L2-2 は Buildings 12.1.2 の `DryCoilEffectivenessNTU` を omc で動かした記録（`data/hvac-hx-omc/`、手元の実行）と Python の値を突き合わせている。ノートはボタンも omc も置かず、記録を読み直さない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - ポンプとファン: [L1-4](../../book/deep-dive/hvac/l1-4-pump-fan-curve.md)（ノート `dd_hvac_pumpfan.py`）
    - 確かめる問い: [exercises/hx.md](../../book/deep-dive/hvac/exercises/hx.md)
    """)
    return


if __name__ == "__main__":
    app.run()
