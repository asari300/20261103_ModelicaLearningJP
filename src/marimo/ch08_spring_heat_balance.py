import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_numerics as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 08 RC・ばね質点・熱容量を比べる

    本文: [08 RC・ばね質点・熱容量を比べる](../../book/chapters/08-basic-models.md)。演習: [演習 08](../../book/exercises/08.md)。

    学習目標

    - 電気（RC）・熱（集中熱容量）・機械（ばね質点）の式を、蓄えと流れの保存則から立て、1 階と 2 階の違いを説明できる。
    - ばねのエネルギーの式 `dE/dt=-d*v^2` と熱の収支を導き、各項が W（時間で積分すれば J）になることを確かめられる。
    - Euler の収支の残差が刻みにほぼ比例して減ることを表と図で示し、熱の収支が独立な検証にならない理由を言える。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_numerics.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    ばね質点（`m*der(v)=-k*x-d*v`）、熱容量（`C*der(T)=G*(TOut-T)`）、RC 回路（`C*der(v)=(V-v)/R`）は、どれも「蓄えの変化率 = 流入 - 流出」から立つ。

    **陽 Euler で解くと、収支はどれだけずれ、刻みを変えるとどう変わるか。**
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 3 つの系の対応

    | | 電気（RC） | 熱 | 機械（ばね質点） |
    | --- | --- | --- | --- |
    | 状態 | v | T | x と v |
    | 式 | `C*der(v)=(V-v)/R` | `C*der(T)=G*(TOut-T)` | `m*der(v)=-k*x-d*v` |
    | 時間の尺度 | R*C = 1 s | C/G = 100 s | 周期 6.29 s、包絡線 20 s |

    RC と熱は R を 1/G に置き換えれば同じ式（1 階）。ばねは状態が 2 つ（2 階）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: エネルギーの式

    `E=(m*v^2+k*x^2)/2` [J] を微分すると `dE/dt=-d*v^2` [W]。初期は 0.5 J。

    Euler の 1 ステップの残差の増分は `(dt^2/2)*(v^2+(x+d*v)^2)`（常に 0 以上）。20/dt 回積み上がって、残差は約 **{base['sh_envelope']}*dt** J。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _r = base['sh_residual']
    mo.md(f"""
    ## スライド 4: 残差は dt に比例する

    | dt s | ばねの残差 J | {base['sh_envelope']}*dt J | 次数 |
    | --- | --- | --- | --- |
    | 0.01 | {_r['0.01']['res']} | {_r['0.01']['est']} | {_r['0.01']['order']} |
    | 0.005 | {_r['0.005']['res']} | {_r['0.005']['est']} | {_r['0.005']['order']} |
    | 0.002 | {_r['0.002']['res']} | {_r['0.002']['est']} | {_r['0.002']['order']} |

    dt を 5 分の 1（0.01 → 0.002 s）にすると残差は {base['sh_ratio_residual']} 倍小さい。05 章の最大誤差の 1 次の収束と同じ。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _e = base['sh_energy']
    mo.md(f"""
    ## スライド 5: 刻みが d より大きいとエネルギーが増える

    1 周期で平均した 1 ステップのエネルギーの変化は約 `E*dt*(dt-d)`（d = 0.1）。

    | dt s | 20 s のエネルギー J（初期 0.5） |
    | --- | --- |
    | 0.05 | {_e['0.05']} |
    | 0.1 | {_e['0.1']} |
    | 0.2 | {_e['0.2']} |
    """)
    return


@app.cell(hide_code=True)
def _(base, fig, mo):
    mo.md(f"""
    ## スライド 6: 熱の収支は誤差を測れない。Modelica の結果との比較

    熱は `C*(T_next-T)=dt*G*(TOut-T)` で、更新式がそのまま収支の式。残差は丸め誤差だけ（dt = 0.002 s で {base['sh_heat_002']} J）。誤差は解析解との差で見る（{base['sh_err']['0.002']['heat']} K）。

    OpenModelica の解析解との差は、CI の記録で、ばね **{fig.RECORDED[1][0]} m**、熱 **{fig.RECORDED[2][0]} K**。Euler（dt = 0.002 s）のばね {base['sh_err']['0.002']['spring']} m の約 {base['sh_omc_spring_ratio']} 分の 1。熱は逆に OpenModelica の方が約 {base['sh_omc_heat_ratio']} 倍大きい。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [08 RC・ばね質点・熱容量を比べる](../../book/chapters/08-basic-models.md)
    - 図解（エネルギー収支と刻み）: [ch08-spring-heat-balance.html](../../book/figures/explainers/ch08-spring-heat-balance.html)
    - 図と数値の元: `src/Python/figures/fig_numerics.py`、`data/numerics/spring_heat.csv`、`data/numerics/spring_heat_max_error.csv`
    - Euler の元: `src/Python/examples/basics.py`（このノートは書き換えない）

    手を動かす所は、下の「対話」と「`.mo` の実行」の 2 つ。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\nばねの変位（`data/numerics/spring_response.svg`。青が解析解、赤が dt = 0.1 s、緑が dt = 0.02 s の Euler）。"),
        mo.Html((common.ROOT / "data/numerics/spring_response.svg").read_text(encoding="utf-8")),
        mo.md("熱容量の温度（`data/numerics/heat_response.svg`。dt = 50 s と 10 s の Euler）。"),
        mo.Html((common.ROOT / "data/numerics/heat_response.svg").read_text(encoding="utf-8")),
        mo.md("収支の残差と刻み（`data/numerics/spring_heat.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/numerics/spring_heat.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch08-spring-heat-balance.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch08-spring-heat-balance-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch08-spring-heat-balance"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    spring_ms = mo.ui.slider(1, 200, step=1, value=10, label="ばねの刻み dt (ms)")
    heat_s = mo.ui.slider(1, 250, step=1, value=50, label="熱の刻み dt (s)")
    mo.vstack([mo.md("## 対話: 刻み dt を動かす\n\n`fig_numerics` の `energy_balance_errors`・`spring_energy_end`・`heat_euler` で再計算する（既定は 10 ms と 50 s）。"), mo.hstack([spring_ms, heat_s])])
    return heat_s, spring_ms


@app.cell(hide_code=True)
def _(fig, heat_s, mo, spring_ms):
    _dt = spring_ms.value / 1000
    _shown = fig.energy_balance_errors(_dt)
    _end = fig.spring_energy_end(_dt)
    _hdt = float(heat_s.value)
    _g = 1.0 - _hdt * 10.0 / 1000.0
    _err = max(abs(_T - fig.heat_exact(_t)) for _t, _T in fig.heat_euler(_hdt))
    mo.md(f"""
    | ばね | いまの設定 |
    | --- | --- |
    | 刻み dt s | {_dt:g} |
    | 収支の残差 J（20 s） | {_shown['spring']:.3g} |
    | {fig.ENVELOPE:.2f}*dt J（見積り） | {fig.spring_residual_estimate(_dt):.3g} |
    | 20 s のエネルギー J（初期 0.5） | {_end:.3g} |
    | 判定（d = 0.1 との比較） | {'エネルギーは減る側' if _dt < 0.1 else 'エネルギーは増える側（境目は dt = 0.1）'} |

    | 熱 | いまの設定 |
    | --- | --- |
    | 刻み dt s | {_hdt:g} |
    | 増幅率 g = 1-dt*G/C | {_g:.3g} |
    | 解析解との最大差 K（600 s） | {_err:.3g} |
    | 判定 | {'安定（減衰）' if abs(_g) < 1 else '安定でない（dt が 2*C/G = 200 s 以上）'} |

    結果の区分: Python の計算（実行した）。OpenModelica の結果ではない。ばねの刻みを 100 ms の前後に動かすと、エネルギーの判定が切り替わる。
    """)
    return


@app.cell(hide_code=True)
def _(base, fig, mo):
    mo.md(f"""
    ## `.mo` の実行: SpringMass と HeatCapacity

    `src/Modelica/ModelicaLearningJP/package.mo` の `SpringMass`（20 s）と `HeatCapacity`（600 s）を `omc` で実行して、解析解との最大差を比べる。

    記録済みの値（出どころつき。omc を動かさなくても読める）:

    | 値 | ばね m | 熱 K | 出どころ |
    | --- | --- | --- | --- |
    | Python の陽 Euler（dt = 0.002 s） | {base['sh_err']['0.002']['spring']} | {base['sh_err']['0.002']['heat']} | `fig_numerics.spring_heat_figure`（いま計算） |
    | CI の OpenModelica 1.27.2 | {fig.RECORDED[1][0]} | {fig.RECORDED[2][0]} | `{fig.RECORDED[1][1]}`（run {fig.RECORDED[1][2]}） |

    CI のログ（run 48304977822）はソルバ dassl、許容誤差 1e-6、500 区間を印字した。判定は CI の `src/Modelica/verify_results.py` と同じ、どちらも 1e-3 以内。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    run_omc = mo.ui.run_button(label="omc で SpringMass と HeatCapacity を実行する")
    mo.hstack([run_omc, mo.md("omc あり" if common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(common, fig, mo, run_omc):
    mo.stop(not (run_omc.value or common.STRICT))
    assert common.omc_path() or not common.STRICT, "STRICT なのに omc が無い"
    mo.stop(common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録済みの値を読む。"))
    _runs = {_m: common.run_modelica(_m, _s) for _m, _s in (("SpringMass", 20), ("HeatCapacity", 600))}
    _sp, _ht = _runs["SpringMass"], _runs["HeatCapacity"]
    _err_sp = max(abs(_x - fig.spring_exact(_t)) for _t, _x in zip(_sp["time"], _sp["x"]))
    _err_ht = max(abs(_T - fig.heat_exact(_t)) for _t, _T in zip(_ht["time"], _ht["T"]))
    _ok = _err_sp <= 1e-3 and _err_ht <= 1e-3
    _cmp = fig.compare_spring_and_heat()
    assert _ok or not common.STRICT, f"omc が解析解と違う: ばね {_err_sp:.3g} m、熱 {_err_ht:.3g} K（基準 1e-3）"
    mo.md(f"""
    **実行した（この機械の omc）**: 解析解との最大差は、ばね {_err_sp:.3g} m、熱 {_err_ht:.3g} K（基準はどちらも 1e-3）。Python の Euler（dt = 0.002 s）は {_cmp['spring']:.3g} m、{_cmp['heat']:.3g} K。
    {'基準内だった。' if _ok else '基準を超えた。版・出力の刻み・許容誤差を疑う。'}

    教材の数値の根拠にはしない。根拠は上の記録済みの値と CI。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 08](../../book/exercises/08.md): 時定数と対応 / 熱の解析解 / ばねのエネルギー / 減衰振動 / 収支の残差 / 誤りの指摘 / 発展（刻みと減衰）。

    「収支の残差」と発展問題は、上のスライダーで dt を 10 ms と 2 ms、50 ms・100 ms・200 ms にして答えを確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
