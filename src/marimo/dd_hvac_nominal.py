import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/nominal.py）。ページが手元の omc で動かした記録（data/hvac-nominal-omc/）は読むだけで、ノートからは omc を動かさない。ノートが動かすモデルは無い


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 公称値と流れの正則化: 同じ抵抗の別の書き方、正則化の幅、ニュートン法、属性 `nominal`

    ページ: [L2-6 流体モデルの公称値](../../book/deep-dive/hvac/l2-6-nominal-values.md)、[L2-7 流れの正則化](../../book/deep-dive/hvac/l2-7-flow-regularization.md)。

    - 動かすもの: 公称の流量・公称の差圧・正則化の幅 deltaM・差圧、ニュートン法の初期値と正則化の幅、属性 `nominal` の値とソルバーの設定（omc の記録を読む）。
    - 見るもの: 流量を平方根則 k√Δp で割った比、正則化のずれの最大値とその差圧、ニュートン法の反復の回数、記録した最大誤差と歩数。
    - 確かめること: 同じ k の抵抗でも、公称の差圧が大きいほど低い差圧の流量の比は小さい。公称の流量だけを変えても比は変わらない。ずれの最大値は deltaM に比例し、その差圧は deltaM の 2 乗に比例する。ニュートン法で収束する初期値の数は、正則化の幅を狭めるほど減り、正則化が無いと 1 つも収束しない。属性 `nominal` を小さくするほど、最大誤差は小さく、歩数は多い。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _dps = (10.0, 100.0, 1000.0, 1e5)
    _head = " | ".join(lab for lab, *_ in dd.NM_DESCRIPTIONS[:3])
    _rows = "\n".join(
        f"| {dp:g} | {dd.nm_row(dp, 1.0, 1e4, 0.3)['true']:.3g} | " + " | ".join(f"{dd.nm.flow_at(dp, m, d, dm):.3g}" for _, m, d, dm, _ in dd.NM_DESCRIPTIONS[:3]) + " |"
        for dp in _dps)
    mo.md(f"""
    ## スライド 1: 問い

    同じ抵抗 k = 0.01 を、公称値の別の組で書く。**低い差圧の流量は同じか。**（deltaM = 0.3。流量は kg/s）

    | 差圧 Pa | k√Δp | {_head} |
    | --- | --- | --- | --- | --- |
    {_rows}

    高い差圧ではどれも k√Δp に一致し、低い差圧では正則化の領域が動いて別の流量になる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {dm:g} | {r['gap'] * 100:.3f} | {r['gap'] / dm:.4f} | {r['gap_at'] * 100:.4f} | {r['gap_at'] / dm ** 2:.4f} |"
        for dm in (0.3, 0.1, 0.01, 0.001) for r in [dd.nm_row(10.0, 1.0, 1e4, dm)])
    mo.md(f"""
    ## スライド 2: 正則化のずれ

    正則化した流量が k√Δp からずれる最大の量（公称の流量に対する ％）と、そのときの差圧（公称の差圧に対する ％）。

    | deltaM | 最大のずれ ％ | ずれ ÷ deltaM | その差圧 ％ | 差圧 ÷ deltaM² |
    | --- | --- | --- | --- | --- |
    {_rows}

    最大のずれは deltaM に比例し、その差圧は deltaM の 2 乗に比例する。狭めれば小さくなる一方、次のスライドの代償がある。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _cols = ("正則化なし",) + tuple(f"{w:g}" for w in dd.NM_WIDTHS)
    _rows = "\n".join(
        f"| {p0:g} | " + " | ".join(str(dd.newton_case(p0, w)['iterations'] or '-') for w in (None,) + tuple(dd.NM_WIDTHS)) + " |"
        for p0 in dd.NM_P0)
    mo.md(f"""
    ## スライド 3: ニュートン法の初期値

    等しい 2 つの抵抗の間の節点の圧力を、初期値から解く反復の回数（60 回で収束しなければ「-」）。列は正則化の幅 deltaM。

    | 初期値 Pa | {" | ".join(_cols)} |
    | --- | --- | --- | --- | --- | --- | --- |
    {_rows}

    幅を狭めると、収束する初期値が減る。正則化が無いと、平方根の傾きが 0 で無限大になり、収束しない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {k[0]} | {k[1]} | {v['steps']} | {v['fails']} | {v['err']:.1e} |"
        for k, v in dd.nm_attr_rows().items() if k[1] == 'default')
    mo.md(f"""
    ## スライド 4: 属性 `nominal`

    慣性のある流れで、変数の `nominal` だけを変えたときの omc の記録（既定の設定）。厳密解は式。

    | nominal | 設定 | 歩数 | 誤差テストの失敗 | 最大誤差 kg/s |
    | --- | --- | --- | --- | --- |
    {_rows}

    `nominal` が大きいと許容が緩み、歩数は少なく、誤差は大きい。小さくすると逆になる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・導出・出典はページにある。ここでは繰り返さない。

    - ページ: [L2-6](../../book/deep-dive/hvac/l2-6-nominal-values.md)、[L2-7](../../book/deep-dive/hvac/l2-7-flow-regularization.md)
    - 計算: `src/Python/hvac/nominal.py`（`flow_at`・`bld_flow`・`reg_gap_max`・`newton_node`・`inertia_flow`）
    - 数値の元: `data/hvac-nominal/scale_descriptions.csv`、`regularization_gap.csv`、`newton_iterations.csv`、`nominal_attr_errors.csv`、`functions_check.csv`、`mixing_bias.csv`
    - 記録（読むだけ）: `data/hvac-nominal-omc/`（`nominal_series.csv`・`nominal_stats.csv`・`functions.csv`・`mixing.csv`）

    属性 `nominal` の実験とほかの関数の値は、手元の omc の記録で、このノートは記録を読むだけ。自分の式の結果を omc の結果とは呼ばない。手を動かす所は「対話」の 3 つ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    m_nom = mo.ui.dropdown(options={"0.1 kg/s": 0.1, "1 kg/s（ページ）": 1.0, "10 kg/s": 10.0}, value="1 kg/s（ページ）", label="公称の流量")
    dp_nom = mo.ui.dropdown(options={"100 Pa": 100.0, "10 kPa（ページ）": 1e4, "1 MPa": 1e6}, value="10 kPa（ページ）", label="公称の差圧")
    delta_m = mo.ui.dropdown(options={"0.3（ページ）": 0.3, "0.1": 0.1, "0.03": 0.03, "0.01": 0.01}, value="0.3（ページ）", label="正則化の幅 deltaM")
    lg = mo.ui.slider(-1.0, 6.0, step=0.5, value=1.0, label="差圧の常用対数（Pa）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 同じ抵抗の書き方と正則化の幅（L2-6）\n\nk は公称の流量 ÷ √公称の差圧。差圧が正則化の領域に入ると、流量は k√Δp より小さくなる。"),
        m_nom,
        dp_nom,
        delta_m,
        lg,
    ])
    return delta_m, dp_nom, lg, m_nom


@app.cell(hide_code=True)
def _(dd, delta_m, dp_nom, lg, m_nom, mo):
    _dp = 10.0 ** lg.value
    _r = dd.nm_row(_dp, m_nom.value, dp_nom.value, delta_m.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| k | {_r['k']:.4g} |",
            f"| 差圧 | {_dp:.3g} Pa |",
            f"| 正則化した流量 | {_r['flow']:.4g} kg/s（k√Δp は {_r['true']:.4g}） |",
            f"| 流量 ÷ k√Δp | {_r['ratio']:.4f} |",
            f"| 正則化の領域の端（差圧・流量） | {_r['dp_t']:.4g} Pa・{_r['m_t']:.4g} kg/s |",
            f"| 差圧 0 での傾き | {_r['slope0']:.4g} |",
            f"| 最大のずれ（公称の流量に対して）・その差圧 | {_r['gap'] * 100:.3f} ％・{_r['gap_at'] * 100:.4f} ％（公称の差圧に対して） |",
        ])),
        mo.Html(dd.nm_chart(m_nom.value, dp_nom.value, delta_m.value, _dp)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    p0 = mo.ui.dropdown(options={f"{v:g} Pa": v for v in dd.NM_P0}, value="50 Pa", label="初期値")
    width = mo.ui.dropdown(options={"正則化なし": 0.0, **{f"{w:g}": w for w in dd.NM_WIDTHS}}, value="0.1", label="正則化の幅 deltaM")
    mo.vstack([
        mo.md("## 対話 2: ニュートン法の初期値（L2-7）\n\n境界の圧力が等しい 2 つの同じ抵抗の間の節点。解は 0 Pa。"),
        p0,
        width,
    ])
    return p0, width


@app.cell(hide_code=True)
def _(dd, mo, p0, width):
    _w = None if width.value == 0.0 else width.value
    _c = dd.newton_case(p0.value, _w)
    _all = [dd.newton_case(v, _w)['iterations'] for v in dd.NM_P0]
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| この初期値の反復の回数 | {'収束しない（60 回）' if _c['iterations'] is None else _c['iterations']} |",
            f"| 収束する初期値の数（{len(dd.NM_P0)} 通りのうち） | {dd.newton_count(_w)} |",
            f"| 正則化の差圧の幅 | {'なし' if _c['dp_t'] is None else format(_c['dp_t'], '.3g') + ' Pa'} |",
            f"| 各初期値の反復 | {', '.join('-' if n is None else str(n) for n in _all)} |",
        ])),
        mo.Html(dd.newton_chart(p0.value, _w)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    nominal = mo.ui.dropdown(options={"1": "nominal=1", "1e-3": "nominal=1e-3", "1e3": "nominal=1e3"}, value="1e3", label="属性 nominal")
    setting = mo.ui.dropdown(options={"cvode、許容 1e-6（既定）": "default", "dassl、1e-6": "dassl", "cvode、1e-9": "default_tol1e-9"}, value="cvode、許容 1e-6（既定）", label="ソルバーの設定")
    mo.vstack([
        mo.md("## 対話 3: 属性 `nominal` の記録（L2-6）\n\n慣性のある流れ。30 秒で差圧 100 Pa から 400 Pa への段を与えた、手元の omc の記録を読む（ここで omc は動かさない）。"),
        nominal,
        setting,
    ])
    return nominal, setting


@app.cell(hide_code=True)
def _(dd, mo, nominal, setting):
    _r = dd.nm_attr_rows()[(nominal.value, setting.value)]
    _final = dd.nm.inertia_flow(30.0)
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 歩数 | {_r['steps']} |",
        f"| 誤差テストの失敗 | {_r['fails']} |",
        f"| 最大誤差 | {_r['err']:.1e} kg/s（最終の流量 {_final:.2e} kg/s の {_r['err'] / _final * 100:.2g} ％） |",
        f"| 許容 | {_r['tol']:g} × nominal {_r['nominal']:g} |",
        f"| 誤差 ÷ 許容 | {_r['ratio']:.2f} 倍 |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を比べる（桁はページの書式）。omc の列は記録を読んだ値
    _checks = {
        "scale_descriptions.csv・regularization_gap.csv（L2-6。公称値の書き方と正則化のずれ）": dd.compare_nm_scale(),
        "newton_iterations.csv・functions_check.csv・mixing_bias.csv・nominal_attr_errors.csv（L2-6・L2-7。ニュートン法と omc の記録）": dd.compare_nm_newton_and_record(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの CSV と一致している。関数の値（`functions_check.csv`）は、記録した omc の値と Python の式の差で、式を写したものの確認であり、独立した検証ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の式で、このノートから omc は動かさない。属性 `nominal` と混合の記録は、手元の omc で作った CSV で、読むだけ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 成層蓄熱槽: [L2-11](../../book/deep-dive/hvac/l2-11-stratified-storage.md)（ノート `dd_hvac_storage.py`）
    - 確かめる問い: [exercises/nominal.md](../../book/deep-dive/hvac/exercises/nominal.md)
    """)
    return


if __name__ == "__main__":
    app.run()
