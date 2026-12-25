import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/pumpfan.py）で、ノートが動かすモデルは無い。MSL のポンプと Buildings の Movers を omc で動かした記録（data/hvac-pumpfan-omc/）は L3-2 が読むだけで、このノートは omc を動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # ポンプとファン: 運転点・相似則・部分負荷

    ページ: [L1-4 ポンプ・ファンの特性曲線と運転点](../../book/deep-dive/hvac/l1-4-pump-fan-curve.md)、[L2-3 相似則と動力](../../book/deep-dive/hvac/l2-3-affinity-power.md)、[L3-2 流体機械の部品](../../book/deep-dive/hvac/l3-2-fluid-movers.md)。

    - 動かすもの: 静揚程・回転数比・台数と並べ方、系統の静揚程の割合、流量の割合と効率の置き方、ファンの空気の密度と固定の圧力。
    - 見るもの: 運転点の流量・揚程・軸動力、全速に対する流量比と動力比、回転数制御と絞りの動力、ファンの流量と静圧。
    - 確かめること: 全速で、同じポンプ 2 台でも、この配管では流量は 2 倍にならない（静揚程 0〜10 m で 1.5 倍に届かない）。静揚程があると、回転数を下げても流量は回転数に比例して下がらない（相似則のずれ）。静揚程があると、同じ流量で比べた動力は流量の 3 乗より大きい（静揚程 0 では 3 乗に一致する）。絞りは回転数制御より動力が大きい。空気の密度が下がるとファンの静圧が下がる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _o = dd.pump_point(0.0)
    _o5 = dd.pump_point(5.0)
    mo.md(f"""
    ## スライド 1: 問い

    09 章の配管（長さ 10 m、内径 50 mm）に、3 点で決めた 2 次式のポンプ曲線をつなぐ。**流量はどこで決まるか。**

    | 静揚程 m | 運転点の流量 L/s | 揚程 m | 軸動力 W（効率 一定） |
    | --- | --- | --- | --- |
    | 0 | {_o["v_l_s"]:.2f} | {_o["head"]:.2f} | {_o["P"]:.0f} |
    | 5 | {_o5["v_l_s"]:.2f} | {_o5["head"]:.2f} | {_o5["P"]:.0f} |

    ポンプ曲線と抵抗曲線の交点が運転点。静揚程（固定の揚程）があると、抵抗曲線が持ち上がり、交点が左へ動く。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {hs:g} | " + " | ".join(f"{dd.pump_point(hs, 1.0, c)['v_l_s']:.2f}（{dd.pump_point(hs, 1.0, c)['ratio']:.3f}）" for c in dd.CONFIGS) + " |" for hs in (0.0, 5.0, 10.0))
    mo.md(f"""
    ## スライド 2: 2 台にしても 2 倍にはならない

    同じポンプ 2 台の並列と直列の流量 L/s（括弧は 1 台のときとの比）。

    | 静揚程 m | 1 台 | 2 台並列 | 2 台直列 |
    | --- | --- | --- | --- |
    {_rows}

    配管の抵抗は流量の 2 乗で効くので、並列でも直列でも流量は 2 倍に届かない。静揚程が 10 m になると、直列が並列を上回る（0 m では逆）。この曲線とこの配管の 3 点での値で、一般の法則ではない（ページ）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {s:g} | {a['v_ratio']:.4f} | {a['p_ratio']:.4f} | {a['cube']:.4f} | {a['cutoff']:.3f} |" for s in (0.0, 0.3, 0.6) for a in [dd.affinity_row(s, 0.8)])
    mo.md(f"""
    ## スライド 3: 回転数を 0.8 にしたとき

    系統の揚程のうち静揚程の割合が s のとき、回転数比 0.8 での流量比と動力比（全速に対して）。

    | 静揚程の割合 s | 流量比 | 動力比 | 回転数比の 3 乗 | 流れ始める回転数比 |
    | --- | --- | --- | --- | --- |
    {_rows}

    s が 0 のとき（抵抗が流量の 2 乗だけ）は、流量比が回転数比と同じで、動力比が 3 乗になる。静揚程があると、流量比は回転数比より小さくなる（相似則のずれ）。回転数がある値より下だと、まったく流れない。同じ流量で比べた動力は、次のスライド。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {s:g} | {r['speed']:.4f} | {r['throttle']:.4f} | {r['cube']:.4f} |" for s in (0.0, 0.3, 0.6) for r in [dd.part_load_row("const", s, 0.6)])
    mo.md(f"""
    ## スライド 4: 同じ流量を送る動力

    設計流量の 60 % を送るときの軸動力（設計点に対する比。効率は一定）。回転数制御と、バルブで絞る方法。

    | 静揚程の割合 s | 回転数制御 | 絞り | 流量の 3 乗 |
    | --- | --- | --- | --- |
    {_rows}

    絞りは回転数制御よりずっと大きい。回転数制御も、静揚程があると流量の 3 乗より大きい。効率が流量で変わる仮定でも、ページが探した範囲では、回転数制御が絞りを上回る例は見つからなかった。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L1-4](../../book/deep-dive/hvac/l1-4-pump-fan-curve.md)、[L2-3](../../book/deep-dive/hvac/l2-3-affinity-power.md)、[L3-2](../../book/deep-dive/hvac/l3-2-fluid-movers.md)
    - 計算: `src/Python/hvac/pumpfan.py`（`op_point`・`sys_pipe`・`design_system`・`part_load`・`cutoff_speed`・`fan_op`）
    - 数値の元: `data/hvac-pumpfan/operating_point.csv`、`parallel_series.csv`、`affinity.csv`、`part_load.csv`、`fan_density.csv`

    手を動かす所は「対話」の 4 つ。`.mo` の実行の節は、このノートが omc を動かさない理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    hs = mo.ui.slider(0, 10, step=1, value=0, label="静揚程 m", show_value=True, full_width=True)
    speed = mo.ui.slider(0.5, 1.0, step=0.1, value=1.0, label="回転数比 N/N0", show_value=True, full_width=True)
    config = mo.ui.dropdown(options=list(dd.CONFIGS), value="single", label="台数と並べ方")
    mo.vstack([
        mo.md("## 対話 1: 運転点（L1-4）\n\n配管は 09 章のもの。ポンプの特性は全速で 3 点（0・10・20 L/s）の 2 次式で、3 点の外は直線で延ばす。"),
        hs,
        speed,
        config,
    ])
    return config, hs, speed


@app.cell(hide_code=True)
def _(config, dd, hs, mo, speed):
    _o = dd.pump_point(float(hs.value), speed.value, config.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 流量 | {_o['v_l_s']:.2f} L/s（1 台・全速のときの {_o['ratio']:.3f} 倍） |",
            f"| 揚程（1 台あたり） | {_o['head']:.2f} m |",
            f"| 圧力差 | {_o['dp'] / 1000:.1f} kPa |",
            f"| 軸動力（効率 一定） | {_o['P']:.0f} W |",
        ])),
        mo.Html(dd.pump_chart(float(hs.value), speed.value, config.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    s_aff = mo.ui.dropdown(options={"0": 0.0, "0.3": 0.3, "0.6": 0.6, "0.9": 0.9}, value="0.3", label="静揚程の割合 s（設計点の揚程のうち）")
    r_aff = mo.ui.slider(0.5, 1.0, step=0.05, value=0.8, label="回転数比", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 相似則（L2-3）\n\n設計点（0.012 m³/s）を通る 2 次式の系統。静揚程の割合 s を上げると、相似則からのずれが大きくなる。"),
        s_aff,
        r_aff,
    ])
    return r_aff, s_aff


@app.cell(hide_code=True)
def _(dd, mo, r_aff, s_aff):
    _a = dd.affinity_row(s_aff.value, r_aff.value)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 流量比（全速に対して） | {_a['v_ratio']:.4f}（回転数比 {r_aff.value:g}） |",
        f"| 動力比 | {_a['p_ratio']:.4f}（回転数比の 3 乗は {_a['cube']:.4f}） |",
        f"| 流れ始める回転数比 | {_a['cutoff']:.3f} |",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    kind = mo.ui.dropdown(options={"効率 一定": "const", "効率が流量で変わる": "curve"}, value="効率 一定", label="効率の置き方")
    s_pl = mo.ui.dropdown(options={"0": 0.0, "0.3": 0.3, "0.6": 0.6, "0.9": 0.9}, value="0.3", label="静揚程の割合 s")
    ff = mo.ui.slider(0.3, 0.9, step=0.1, value=0.6, label="流量 ÷ 設計流量", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 回転数制御と絞り（L2-3）\n\n同じ流量を、回転数を下げて送る場合と、全速のままバルブで絞って送る場合の軸動力（設計点の動力に対する比）。"),
        kind,
        s_pl,
        ff,
    ])
    return ff, kind, s_pl


@app.cell(hide_code=True)
def _(dd, ff, kind, mo, s_pl):
    _r = dd.part_load_row(kind.value, s_pl.value, ff.value)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 回転数比（回転数制御） | {_r['r']:.3f} |",
        f"| 回転数制御の動力比 | {_r['speed']:.4f} |",
        f"| 絞りの動力比 | {_r['throttle']:.4f} |",
        f"| 流量の 3 乗 | {_r['cube']:.4f} |",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    rho = mo.ui.dropdown(options={"1.2 kg/m³（ページの基準）": 1.2, "1.0 kg/m³（軽い空気）": 1.0}, value="1.2 kg/m³（ページの基準）", label="空気の密度")
    fixed = mo.ui.dropdown(options={"0 Pa": 0.0, "50 Pa": 50.0}, value="0 Pa", label="ダクトの固定の圧力損失（フィルタなど）")
    mo.vstack([
        mo.md("## 対話 4: ファンと空気の密度（L1-4）\n\n特性は密度に比例して縮む。ダクトの抵抗は密度 × 流量の 2 乗。"),
        rho,
        fixed,
    ])
    return fixed, rho


@app.cell(hide_code=True)
def _(dd, fixed, mo, rho):
    _o = dd.fan_row(rho.value, fixed.value)
    _ref = dd.fan_row(1.2, fixed.value)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 流量 | {_o['V']:.4f} m³/s（密度 1.2 のとき {_ref['V']:.4f}） |",
        f"| 静圧の上昇 | {_o['dp']:.2f} Pa（密度 1.2 のとき {_ref['dp']:.2f}） |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値をページと同じ書式の文字列で比べる
    _checks = {
        "operating_point.csv・parallel_series.csv（L1-4。静揚程と並べ方）": dd.compare_operating_point(),
        "affinity.csv（L2-3。静揚程の割合と回転数）": dd.compare_affinity(),
        "part_load.csv（L2-3。流量の割合）": dd.compare_part_load_pump(),
        "fan_density.csv（L1-4。空気の密度）": dd.compare_fan(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた行（値）の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートは omc を動かさない

    ページ L3-2 は MSL の `Modelica.Fluid.Machines` のポンプと Buildings の `SpeedControlled_y` を omc で動かした記録（`data/hvac-pumpfan-omc/`、手元の実行）と Python の運転点を比べている。ノートはボタンも omc も置かず、記録を読み直さない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 壁体: [L1-6](../../book/deep-dive/hvac/l1-6-wall-heat-transmission.md)（ノート `dd_hvac_envelope.py`）
    - 確かめる問い: [exercises/pumpfan.md](../../book/deep-dive/hvac/exercises/pumpfan.md)
    """)
    return


if __name__ == "__main__":
    app.run()
