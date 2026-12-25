import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の式（src/Python/hvac/psychro.py）で、ノートが動かすモデルは無い。Modelica.Media.Air.MoistAir を omc で動かした記録（data/hvac-psychro-omc/）は L3-1 が読むだけで、このノートは omc を動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_hvac as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 湿り空気: 状態量・冷却コイル・飽和水蒸気圧の式

    ページ: [L1-1 湿り空気の状態量](../../book/deep-dive/hvac/l1-1-psychrometrics.md)、[L1-2 空調の状態変化](../../book/deep-dive/hvac/l1-2-air-processes.md)、[L2-1 湿り空気の物性式](../../book/deep-dive/hvac/l2-1-moist-air-formulas.md)、[L3-1 MSL の湿り空気 Media](../../book/deep-dive/hvac/l3-1-moistair-media.md)。

    - 動かすもの: 乾球温度・相対湿度・気圧（標高）、冷却コイルの装置露点と接触率、飽和水蒸気圧の近似式と温度。
    - 見るもの: 絶対湿度・露点・湿球温度・比エンタルピー、コイルの出口の状態と顕熱比、近似式の誤差、温度と絶対湿度の平面の図。
    - 確かめること: 絶対湿度を変えずに冷やすと、露点で相対湿度が 100 % になる。装置露点を上げると潜熱が減る。顕熱比は既定の入口（32 ℃・60 %）では ADP 9 ℃ 前後で最小になり、それより ADP が高いと 1 に近づく。標高が上がると、同じ温度・相対湿度で絶対湿度が増える。近似式の誤差は温度の範囲で入れ替わる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.state_row(26.0, 0.5)
    mo.md(f"""
    ## スライド 1: 問い

    26 ℃・相対湿度 50 %・101325 Pa の空気は、**水蒸気をどれだけ含み、何℃まで冷やすと結露するか。**

    | 絶対湿度 g/kg(DA) | 比エンタルピー kJ/kg(DA) | 露点 ℃ | 湿球温度 ℃ | 飽和水蒸気圧 Pa |
    | --- | --- | --- | --- | --- |
    | {_r["x"] * 1000:.2f} | {_r["h"] / 1000:.2f} | {_r["dew"]:.2f} | {_r["wb"]:.2f} | {_r["p_ws"]:.0f} |

    量は乾き空気 1 kg あたり（DA）。湿り空気 1 kg あたりの質量分率 X は {_r["X"] * 1000:.2f} g/kg で、絶対湿度とは基準が違う（L3-1）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(f"| {t:g} | {dd.phi_after_cooling(26.0, 0.5, t) * 100:.1f} |" for t in (26.0, 22.0, 18.0, 15.0))
    mo.md(f"""
    ## スライド 2: 絶対湿度を変えずに冷やす

    水蒸気の量が変わらないまま温度が下がると、同じ量の水蒸気が占める割合（相対湿度）が上がる。100 % に着く温度が露点。

    | 温度 ℃ | 相対湿度 % |
    | --- | --- |
    {_rows}

    100 % を超える温度（露点より下）では、超えた分が水になる（結露）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _adps = (10.0, 14.0, 18.0, 22.0)
    _rows = "\n".join(
        f"| {a:g} | {c['t2']:.2f} | {c['x2'] * 1000:.2f} | {c['shr']:.3f} |" for a in _adps for c in [dd.coil_row(32.0, 0.6, a, 0.9)])
    mo.md(f"""
    ## スライド 3: 冷却コイルと顕熱比

    32 ℃・60 % の空気を、装置露点（ADP、コイル表面の飽和の点）に向けて冷やす。接触率 0.9 は、入口から ADP への線の 9 割まで進んだ出口になる（バイパス係数は 1 から接触率を引いた値）。

    | ADP ℃ | 出口温度 ℃ | 出口の絶対湿度 g/kg(DA) | 顕熱比 |
    | --- | --- | --- | --- |
    {_rows}

    ADP が高いほど除湿が減り、この表（ADP 10 ℃ 以上）では顕熱比（顕熱 ÷ 顕熱と潜熱の和）が 1 に近づく。ADP を 9 ℃ より下げると、顕熱比はむしろ上がる（対話 2 の 4〜24 ℃ で見られる）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = "\n".join(
        f"| {lo:g} 〜 {hi:g} | " + " | ".join(f"{dd.approx_range_pct(n, lo, hi):.2f}" for n in dd.APPROX_NAMES) + " |" for lo, hi in ((0, 40), (0, 60), (60, 100)))
    mo.md(f"""
    ## スライド 4: 近似式は範囲で入れ替わる

    飽和水蒸気圧の近似式 5 つの、基準の式（MSL の湿り空気の媒体が使う式）に対する最大の相対誤差（%）。

    | 範囲 ℃ | {" | ".join(dd.APPROX_NAMES)} |
    | --- | --- | --- | --- | --- | --- |
    {_rows}

    5 つの中の最良は 3 つの範囲とも Buck のままで、2 位以下の順位が入れ替わる。Magnus 型の 3 式（Tetens・Sonntag・Bolton）の中の最良は範囲で入れ替わる（0〜40 ℃ は Bolton、0〜60 ℃ は Sonntag、60〜100 ℃ は Tetens）。基準の式そのものの精度はページも確かめていない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式・基準・出典はページにある。ここでは繰り返さない。

    - ページ: [L1-1](../../book/deep-dive/hvac/l1-1-psychrometrics.md)、[L1-2](../../book/deep-dive/hvac/l1-2-air-processes.md)、[L2-1](../../book/deep-dive/hvac/l2-1-moist-air-formulas.md)、[L3-1](../../book/deep-dive/hvac/l3-1-moistair-media.md)
    - 計算: `src/Python/hvac/psychro.py`（`x_from_phi`・`t_dew`・`t_wet_bulb`・`cool_dehumidify`・`APPROX`・`pressure_at_altitude`）
    - 数値の元: `data/hvac-psychro/states.csv`、`coil.csv`、`approx_errors.csv`、`approx_range.csv`、`altitude.csv`、`wetbulb_iterations.csv`

    手を動かす所は「対話」の 3 つ。`.mo` の実行の節は、このノートが omc を動かさない理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    t_in = mo.ui.slider(0, 40, step=1, value=26, label="乾球温度 ℃", show_value=True, full_width=True)
    phi_in = mo.ui.slider(10, 100, step=5, value=50, label="相対湿度 %", show_value=True, full_width=True)
    alt = mo.ui.dropdown(options={f"{z:g} m": z for z in (0.0, 500.0, 1000.0, 1500.0, 2000.0)}, value="0 m", label="標高（気圧は ISA）")
    mo.vstack([
        mo.md("## 対話 1: 状態量\n\n温度・相対湿度・標高を動かす。標高が上がると気圧が下がり、同じ相対湿度でも絶対湿度が増える（L2-1）。"),
        t_in,
        phi_in,
        alt,
    ])
    return alt, phi_in, t_in


@app.cell(hide_code=True)
def _(alt, dd, mo, phi_in, t_in):
    _p = dd.pressure_at(alt.value)
    _r = dd.state_row(float(t_in.value), phi_in.value / 100.0, _p)
    _dry = dd.state_row(float(t_in.value), phi_in.value / 100.0)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 気圧 | {_p:.0f} Pa |",
            f"| 飽和水蒸気圧 | {_r['p_ws']:.0f} Pa |",
            f"| 絶対湿度 x | {_r['x'] * 1000:.2f} g/kg(DA)（海面では {_dry['x'] * 1000:.2f}） |",
            f"| 質量分率 X（湿り空気基準） | {_r['X'] * 1000:.2f} g/kg |",
            f"| 比エンタルピー h | {_r['h'] / 1000:.2f} kJ/kg(DA) |",
            f"| 露点 | {_r['dew']:.2f} ℃ |",
            f"| 湿球温度 | {_r['wb']:.2f} ℃（二分法の評価 {_r['wb_evals']} 回） |",
            f"| 比体積 | {_r['v']:.4f} m³/kg(DA) |",
            f"| 密度 | {_r['rho']:.3f} kg/m³ |",
        ])),
        mo.Html(dd.psy_chart(float(t_in.value), phi_in.value / 100.0, _p)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    t_coil = mo.ui.slider(20, 40, step=1, value=32, label="コイル入口の乾球温度 ℃", show_value=True, full_width=True)
    phi_coil = mo.ui.slider(30, 90, step=5, value=60, label="コイル入口の相対湿度 %", show_value=True, full_width=True)
    adp = mo.ui.slider(4, 24, step=1, value=10, label="装置露点 ADP ℃", show_value=True, full_width=True)
    beta = mo.ui.slider(0.5, 1.0, step=0.05, value=0.9, label="接触率（バイパス係数は 1 から引いた値）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 冷却コイル\n\n出口は入口から ADP への直線の上にあるとする（ADP の飽和が入口より乾いているとき）。ADP の飽和の絶対湿度が入口の絶対湿度以上なら除湿は起きず、出口の絶対湿度は入口のまま（温度だけ ADP へ向かう）。ADP が入口の乾球温度より高いと、空気は冷えずに暖まる。"),
        t_coil,
        phi_coil,
        adp,
        beta,
    ])
    return adp, beta, phi_coil, t_coil


@app.cell(hide_code=True)
def _(adp, beta, dd, mo, phi_coil, t_coil):
    _c = dd.coil_row(float(t_coil.value), phi_coil.value / 100.0, float(adp.value), beta.value)
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 入口の絶対湿度・露点 | {_c['x1'] * 1000:.2f} g/kg(DA)・{_c['dew_in']:.2f} ℃ |",
            f"| 出口 | {_c['t2']:.2f} ℃・{_c['x2'] * 1000:.2f} g/kg(DA)・相対湿度 {_c['phi2'] * 100:.1f} % |",
            f"| 顕熱 | {_c['q_s'] / 1000:.2f} kJ/kg(DA) |",
            f"| 潜熱 | {_c['q_l'] / 1000:.2f} kJ/kg(DA) |",
            f"| 顕熱比 | {_c['shr']:.3f} |",
            f"| 凝縮水が持ち去る熱 | {_c['q_cond'] / 1000:.2f} kJ/kg(DA) |",
            f"| コイルの負荷（顕熱 + 潜熱 - 凝縮水） | {_c['coil_load'] / 1000:.2f} kJ/kg(DA) |",
        ])),
        mo.Html(dd.psy_chart(float(t_coil.value), phi_coil.value / 100.0, extra=dd.coil_extra(_c, float(adp.value)), title="Coil process on the humidity ratio chart")),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    formula = mo.ui.dropdown(options=["Tetens", "Sonntag", "Bolton", "Buck", "Antoine"], value="Buck", label="近似式")
    t_formula = mo.ui.slider(0, 100, step=5, value=20, label="温度 ℃", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: 飽和水蒸気圧の近似式\n\n基準の式との相対誤差。範囲は 0 ℃ から、選んだ温度まで（5 ℃ 未満を選んだときは 0〜5 ℃）。"),
        formula,
        t_formula,
    ])
    return formula, t_formula


@app.cell(hide_code=True)
def _(dd, formula, mo, t_formula):
    _f = dd.formula_row(formula.value, float(t_formula.value))
    mo.md(f"""
    | 量 | 値 |
    | --- | --- |
    | 基準の飽和水蒸気圧 | {_f["p_ws"]:.1f} Pa |
    | {formula.value} の相対誤差 | {_f["err"]:.2f} % |
    | 0 〜 {_f["hi"]:g} ℃ の最大の相対誤差 | {_f["worst"]:.2f} %（{_f["worst_at"]:g} ℃） |
    | 露点を {formula.value} で逆算したときの誤差 | {_f["dew_err"]:.3f} K |
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合。各関数はページの既定の値で計算し直し、CSV の全部の値を比べる
    _checks = {
        "states.csv（L1-1。状態ごと）": dd.compare_states(),
        "coil.csv（L1-2。ADP ごと）": dd.compare_coil(),
        "approx_errors.csv・approx_range.csv（L2-1。近似式ごと）": dd.compare_approx(),
        "altitude.csv（L2-1。標高ごと）": dd.compare_altitude(),
        "wetbulb_iterations.csv（L2-1。許容ごと）": dd.compare_wetbulb(),
    }
    _rows = "\n".join(f"| {k} | {n} | {len(bad)} |" for k, (n, bad) in _checks.items())
    mo.md(f"""
    ## ページの数字との照合

    | CSV | 比べた値の数 | 一致しなかった数 |
    | --- | --- | --- |
    {_rows}

    0 なら、このノートの計算がページの表と同じ書式で一致している。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートは omc を動かさない

    ページ L3-1 は `Modelica.Media.Air.MoistAir`（MSL 4.1.0）を omc で動かした記録（`data/hvac-psychro-omc/`、手元の実行）と Python の式を比べている。この記録はページの本文が読む。ノートはボタンも omc も置かず、記録を読み直さない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 熱交換器の有効度: [L1-3](../../book/deep-dive/hvac/l1-3-heat-exchanger.md)（ノート `dd_hvac_hx.py`）
    - 確かめる問い: [exercises/psychro.md](../../book/deep-dive/hvac/exercises/psychro.md)
    """)
    return


if __name__ == "__main__":
    app.run()
