import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は Python の合成の一室（hvac_capstone.py）の熱収支・熱抵抗の掃引・目的関数と、記録した C 製熱 FMU の CSV の再読みで、実行できる Modelica のモデルは無い。ThermalPlant の .mo から生成した FMU の閉ループの比較は CI で実行済み（S016、run 42460560782）で、この章は扱わない。室モデルの Modelica 版（RoomControl）は 10 章のノートで omc を動かす


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_capstone_sweep as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 36 総合：一室とヒートポンプの離散熱収支、熱抵抗の掃引、3 方式の比較

    本文: [36 総合：一室とヒートポンプの離散熱収支、熱抵抗の掃引、3 方式の比較](../../book/chapters/36-integrated-hvac.md)。演習: [演習 36](../../book/exercises/36-integrated-hvac.md)。

    学習目標

    - 一室の熱収支を陽 Euler で離散化し、各項が kW になることと、保存則の残差の定義、残差が見つけられない誤りを説明できる。
    - 熱抵抗 R を掃引して 3 方式の電力量と温度逸脱を比べ、容量の上限で方式の差がほぼ消える条件を言える。
    - 目的関数 J の重み λ で方式の順位が変わることを数値で示し、結果の区分を書き分けられる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_capstone_sweep.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 1: 問い

    C = 3 kWh/K、R = 2 K/kW の一室に、最大 6 kW のヒートポンプ（固定 COP 3）。PID・ヒステリシス・1 ステップ MPC を同じ入力で 24 時間動かす。

    **熱抵抗 R を変えると、方式の差はどう変わるか。** 時定数は RC = {base['tau_h']} h、刻みは dt/(RC) = {base['dt_tau']}。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: 1 ステップを手で

    0 h、T = 19 °C、外気 {base['tout0']} °C。損失 {base['loss0']} kW、PID の暖房 {base['heat0']} kW。正味 **{base['net0']} kW**。

    ΔT = {base['dt0']} K、T_next = {base['t1']} °C。蓄熱 {base['stored0']} kWh は dt × 正味の熱流と一致し、残差の最大は {base['residual']} kWh。**残差は式の内部の整合しか見ない。**
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: 6 kW では夜を越せない

    21 °C を保つ熱量は 2 h に最大 **{base['need_peak']} kW**、14 h に最小 {base['need_low']} kW、日平均 {base['need_mean']} kW。6 kW を超える刻みは 96 のうち {base['over']}。

    6 kW を終日出しても電力量は {base['limit_kwh']} kWh が上限。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    c = base['cm']
    mo.md(f"""
    ## スライド 4: R = 2 の 3 方式

    | 方式 | 電力量 kWh | 逸脱 K h | 6 kW の刻み |
    | --- | --- | --- | --- |
    | PID | {c['pid']['energy']} | {c['pid']['dev']} | {c['pid']['sat']} |
    | ヒステリシス | {c['hysteresis']['energy']} | {c['hysteresis']['dev']} | {c['hysteresis']['sat']} |
    | 1 ステップ MPC | {c['mpc']['energy']} | {c['mpc']['dev']} | {c['mpc']['sat']} |

    電力量が最小の PID は逸脱が最大。MPC の暖房は `Q = g(21 - free)/(g² + 0.002)`、係数 {base['k_mpc']} kW/K（28 章の 0/1 の MPC とは別物）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    s = base['sweep']
    mo.md(f"""
    ## スライド 5: R の掃引

    | R K/kW | PID | ヒステリシス | MPC |
    | --- | --- | --- | --- |
    | 1.0 | {s['1.0']['pid'][0]} | {s['1.0']['hysteresis'][0]} | {s['1.0']['mpc'][0]} |
    | 3.0 | {s['3.0']['pid'][0]} | {s['3.0']['hysteresis'][0]} | {s['3.0']['mpc'][0]} |
    | 6.0 | {s['6.0']['pid'][0]} | {s['6.0']['hysteresis'][0]} | {s['6.0']['mpc'][0]} |

    電力量（kWh）。R = 1.0 では 6 kW の上限（{base['limit_kwh']} kWh）に張り付いて差がほぼ消える。R が 2.5 以上では MPC の逸脱が最小。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    j = base['j']
    mo.md(f"""
    ## スライド 6: 目的関数 J

    `J = p×E + λ×S2`、p = {base['price']} 円/kWh（仮定）。

    | λ | PID | ヒステリシス | MPC | 最小 |
    | --- | --- | --- | --- | --- |
    | 0 | {j['0']['pid']} | {j['0']['hysteresis']} | {j['0']['mpc']} | {base['best']['0']} |
    | 3 | {j['3']['pid']} | {j['3']['hysteresis']} | {j['3']['mpc']} | {base['best']['3']} |
    | 10 | {j['10']['pid']} | {j['10']['hysteresis']} | {j['10']['mpc']} | {base['best']['10']} |

    PID が負け始める λ は、MPC に対して {base['lam_pid_mpc']}、ヒステリシスに対して {base['lam_pid_hys']}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [36 総合：一室とヒートポンプの離散熱収支、熱抵抗の掃引、3 方式の比較](../../book/chapters/36-integrated-hvac.md)
    - 図解（容量の上限、R の掃引、J）: [ch36-capstone-sweep.html](../../book/figures/explainers/ch36-capstone-sweep.html)
    - 図と数値の元: `src/Python/figures/fig_capstone_sweep.py`、`data/capstone-sweep/r_sweep.csv`、`data/capstone-sweep/objective.csv`、`data/capstone-sweep/capacity.csv`
    - 室と 3 方式そのもの: `src/Python/examples/hvac_capstone.py`、`src/Python/examples/parameter_sweep.py`（このノートは書き換えない）

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n必要な熱量と 6 kW の上限（`data/capstone-sweep/capacity.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/capstone-sweep/capacity.svg").read_text(encoding="utf-8")),
        mo.md("R = 2 から 6 K/kW の電力量と逸脱（`data/capstone-sweep/tradeoff.svg`）。"),
        mo.Html((common.ROOT / "data/capstone-sweep/tradeoff.svg").read_text(encoding="utf-8")),
        mo.md("R と 24 時間の電力量（`data/capstone-sweep/sweep_r.svg`）。"),
        mo.Html((common.ROOT / "data/capstone-sweep/sweep_r.svg").read_text(encoding="utf-8")),
        mo.md("3 方式の 24 時間の室温（`data/hvac/hvac_temperature.svg`。`hvac_capstone.py` の出力で、読むだけ）。"),
        mo.Html((common.ROOT / "data/hvac/hvac_temperature.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch36-capstone-sweep.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch36-capstone-sweep-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch36-capstone-sweep"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    r = mo.ui.slider(1.0, 6.0, step=0.5, value=2.0, label="熱抵抗 R (K/kW)")
    qmax = mo.ui.slider(3.0, 12.0, step=1.0, value=6.0, label="暖房の最大 (kW)")
    mo.vstack([
        mo.md("## 対話: R と暖房の最大を変える\n\n`hvac_capstone.simulate` を 3 方式で呼び直す（既定は R = 2、最大 6 kW で、本文の値）。最大を変えると 21 °C を保てる時間が変わる。"),
        mo.hstack([r, qmax]),
    ])
    return qmax, r


@app.cell(hide_code=True)
def _(fig, mo, qmax, common, r):
    with common.patched(fig.hv, MAX_HEAT=float(qmax.value)):
        res = {m: fig.run(m, float(r.value)) for m in fig.METHODS}
    names = {'pid': 'PID', 'hysteresis': 'ヒステリシス', 'mpc': '1 ステップ MPC'}
    lines = "\n".join(
        f"| {names[m]} | {res[m]['energy']:.2f} | {res[m]['dev']:.2f} | {res[m]['sq']:.2f} | {res[m]['sat']} | {res[m]['tmin']:.2f} |"
        for m in fig.METHODS)
    mo.md(f"""
    R = {r.value} K/kW、最大 {qmax.value} kW。

    | 方式 | 電力量 kWh | 逸脱 K h | 2 乗の逸脱 K² h | 最大出力の刻み | 最低温度 °C |
    | --- | --- | --- | --- | --- | --- |
    {lines}

    R が小さいか最大が小さいと、最大出力の刻みが増えて 3 方式の電力量が上限に近づく。結果の区分: Python の計算（実行した）。合成の 1 室で、実測ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、Python の合成の一室の熱収支・熱抵抗の掃引・目的関数と、記録した C 製熱 FMU の CSV の再読み。実行できる Modelica のモデルは無い。OpenModelica で生成した FMU の閉ループの比較は CI で実行済み（S016、run 42460560782）で、この章は扱わない。一室の Modelica 版（`src/Modelica/ModelicaLearningJP/package.mo` の `RoomControl`）は 10 章のノートで、ボタンを押したときだけ `omc` が動く。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。本文の数値は、図のモジュールの計算（上の対話と同じ式）と、2026-11-06 に記録した熱 FMU の CSV だけ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 36](../../book/exercises/36-integrated-hvac.md): 境界 / 離散収支 / 再実行と残差 / 容量 / 方式の比較 / R の掃引 / 目的関数 J / 誤りの指摘 / C 製熱 FMU / 発展（外部試験と運用）。

    「R の掃引」と「容量」は、上のスライダーで R と最大出力を動かして確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
