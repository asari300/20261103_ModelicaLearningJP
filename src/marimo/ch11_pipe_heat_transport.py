import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、熱輸送 Q = m_dot*cp*dT と配管の輸送遅れの Python の算術、package.mo の uses の読み方、CI の buildings ジョブが記録した Buildings v12.1.0 の SimpleHouse の値の読み方。Buildings は手元にも CI の openmodelica ジョブにも無く（buildings ジョブが別に取得する）、このノートから動かせるのは MSL だけの小さなモデルで、章の式そのままのものはリポジトリに無い。新しい .mo は足していない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_pipe_heat_transport as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 11 Buildings：熱輸送・配管の遅れ・依存の読み方

    本文: [11 Buildings：熱輸送・配管の遅れ・依存の読み方](../../book/chapters/11-buildings.md)。演習: [演習 11](../../book/exercises/11-buildings.md)。

    学習目標

    - 熱輸送 `Q = m_dot*cp*dT` を保存則から導き、単位が W になることを確かめられる。
    - 配管の輸送遅れ `tau = rho*A*L/m_dot` を、流量を変えて計算し、完全混合の近似との違いを数値で示せる。
    - `package.mo` の `uses` から依存する MSL の版を読み、SimpleHouse の CI の記録を、何が実行され何が実行されていないかと分けて説明できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_pipe_heat_transport.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    水が配管を流れると、熱は `Q = m_dot*cp*dT` で運ばれ、温度の変化は `tau = rho*A*L/m_dot` だけ遅れて届く。遅れは質量流量 m_dot で決まり、熱は dT が同じなら質量流量 m_dot で決まる。

    **09 章の配管（14.62 kg/s）では、運ぶ熱と遅れはいくつか。流量を変えるとどう変わるか。SimpleHouse の水の回路にその遅れはあるか。**
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: 09 章の配管の熱と遅れ

    L = 10 m、D = 0.05 m、rho = 995.586 kg/m3、cp = 4184 J/(kg K)。

    | 量 | 式 | 値 |
    | --- | --- | --- |
    | 水の質量 | `rho*A*L`（A = {base['area']} m2） | {base['mass']} kg |
    | 遅れ | `M/m_dot`（m_dot = {base['mdot']} kg/s） | {base['tau_pipe']} s |
    | 熱流（1 K あたり） | `m_dot*cp` | {base['qk_kw']} kW/K |
    | 熱流（dT = 10 K） | `m_dot*cp*dT` | {base['q10_kw']} kW |
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _f = base['flow']
    mo.md(f"""
    ## スライド 3: 流量を変える

    | m_dot kg/s | v m/s | Re | tau s | Q kW（dT = 10 K） |
    | --- | --- | --- | --- | --- |
    | {_f['pipe']['m']} | {_f['pipe']['v']} | {_f['pipe']['re']} | {_f['pipe']['tau']} | {_f['pipe']['q10']} |
    | {_f['one']['m']} | {_f['one']['v']} | {_f['one']['re']} | {_f['one']['tau']} | {_f['one']['q10']} |
    | {_f['tenth']['m']} | {_f['tenth']['v']} | {_f['tenth']['re']} | {_f['tenth']['tau']} | {_f['tenth']['q10']} |
    | {_f['house']['m']} | {_f['house']['v']} | {_f['house']['re']} | {_f['house']['tau']} | {_f['house']['q10']} |

    dT が同じなら Q は m_dot に比例し、tau は反比例する。遅れは質量の収支だけで決まり、摩擦（Re）には依らない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 完全混合の近似

    n 個の完全混合の体積を直列にすると、入口の階段に対する出口の上昇は `1 - exp(-x)*sum(x^k/k!)`、`x = n*t/tau`。平均の遅れはどの n でも tau。

    | n | t = tau の上昇 |
    | --- | --- |
    | 1 | {base['mixed_1_at_tau']} |
    | 5 | {base['mixed_5_at_tau']} |
    | 20 | {base['mixed_20_at_tau']} |

    1 個が 90 % に達するのは `tau*ln(10)` = {base['rise90_1']} s。n を増やすと階段（plug flow）の途中の 0.5 に近づく。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 5: SimpleHouse の流量

    公称 700 W、放熱器 50 ℃ → 40 ℃（dT = 10 K）。SimpleHouse（v12.1.0）は `mWat_flow_nominal = 700/10/4200` と書く。

    | 計算 | 値 |
    | --- | --- |
    | 公称の水量 | {base['house_flow']} kg/s |
    | cp = 4184 のときの熱 | {base['house_q_msl']} W |
    | 700 W を出す dT | {base['house_dt_msl']} K |
    | 4200 と 4184 の差 | {base['cp_gap']} % |
    """)
    return


@app.cell(hide_code=True)
def _(base, fig, mo):
    mo.md(f"""
    ## スライド 6: CI の記録と区分

    実行した（CI、run {fig.RUN}、Buildings v12.1.0、OpenModelica 1.27.2）。手元では未実行。

    | 記録 | 値 | 割り算（Python の算術） |
    | --- | --- | --- |
    | 加熱器が入れた熱 | {fig.RECORDED[3][0]} J | 平均 {base['heater_w']} W、700 W のオン率 {base['on_fraction']}（記録 85 %） |
    | 放熱器が出した熱 | {fig.RECORDED[2][0]} J | 平均 {base['radiator_w']} W |
    | 壁の C ΔT | {fig.RECORDED[0][0]} J | C = 5e7 J/K なら {base['wall_dt']} K |

    SimpleHouse の水の回路は、加熱器・ポンプ・放熱器・圧力境界で、配管は無い。配管の遅れは、仮に 09 章の配管を入れたときの算数で、Buildings の結果ではない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、`uses` の読み方、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [11 Buildings：熱輸送・配管の遅れ・依存の読み方](../../book/chapters/11-buildings.md)
    - 図解（流量が決める熱と遅れ）: [ch11-pipe-heat-transport.html](../../book/figures/explainers/ch11-pipe-heat-transport.html)
    - 図と数値の元: `src/Python/figures/fig_pipe_heat_transport.py`、`data/pipe-heat-transport/outlet_step.csv`、`delay_vs_flow.csv`、`flows.csv`
    - 配管の元: `src/Python/figures/fig_pipe_flow.py`（09 章。このノートは書き換えない）
    - CI の記録: `doc/reports/STATUS.md`、`src/Modelica/external/README.md`

    手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n出口の水温（`data/pipe-heat-transport/outlet_step.svg`。入口を 20 ℃ から 30 ℃ に変えたとき。青の階段が plug flow、赤の破線が完全混合 1 個、緑の点線が 5 個）。"),
        mo.Html((common.ROOT / "data/pipe-heat-transport/outlet_step.svg").read_text(encoding="utf-8")),
        mo.md("遅れと質量流量（`data/pipe-heat-transport/delay_vs_flow.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/pipe-heat-transport/delay_vs_flow.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch11-pipe-heat-transport.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch11-pipe-heat-transport-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch11-pipe-heat-transport"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    flow = mo.ui.slider(0.01, 20.0, step=0.01, value=14.62, label="質量流量 m_dot (kg/s)")
    d_t = mo.ui.slider(1.0, 30.0, step=0.5, value=10.0, label="温度差 dT (K)")
    length = mo.ui.slider(1.0, 100.0, step=1.0, value=10.0, label="配管の長さ L (m)")
    mo.vstack([mo.md("## 対話: 流量・温度差・配管の長さを動かす\n\n`fig_pipe_heat_transport` の `heat_flow`・`delay`・`mixed_step` で再計算する（既定は 14.62 kg/s、10 K、10 m）。内径は 0.05 m のまま。"), mo.hstack([flow, d_t, length])])
    return d_t, flow, length


@app.cell(hide_code=True)
def _(d_t, fig, flow, length, mo):
    _m, _l = flow.value, length.value
    _q = fig.heat_flow(_m, d_t.value)
    _tau = fig.delay(_m, _l)
    _v = _m / (fig.pipe.RHO * fig.pipe.AREA)
    mo.md(f"""
    | | いまの設定 |
    | --- | --- |
    | 熱流 Q（cp = 4184） | {_q / 1000:.4g} kW |
    | 配管の水の質量 M | {fig.pipe_mass(_l):.4g} kg |
    | 流速 v | {_v:.4g} m/s |
    | 輸送遅れ tau | {_tau:.4g} s（{_tau / 60:.3g} 分） |
    | t = tau の上昇（完全混合 1 個 / 5 個） | {fig.mixed_step(_tau, _tau, 1):.3f} / {fig.mixed_step(_tau, _tau, 5):.3f} |
    | 完全混合 1 個が 90 % に達する時間 | {_tau * 2.302585:.4g} s |

    結果の区分: Python の計算（実行した）。Modelica の結果ではない。流量を 1 kg/s、長さを 10 m にすると tau は 19.55 s。流量を 0.01667 kg/s にすると約 20 分になるが、SimpleHouse の水の回路に配管は無く、仮の算数である。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、熱輸送と輸送遅れの Python の算術、`uses` の読み方、CI の `buildings` ジョブが記録した SimpleHouse の値の読み方。Buildings は手元にも CI の `openmodelica` ジョブにも無く、`buildings` ジョブが別に取得して動かす（`src/Modelica/external/README.md`）。実行できる Modelica のモデルは無い。

    したがって、ここにはボタンも記録済みの Modelica の値の再実行も置かない。SimpleHouse の値は、上のスライド 6 に、run 42466555449 の記録として出どころつきで載せた。MSL だけで動く `FluidCircuit` は 09 章のノートで、ボタンを押したときだけ `omc` が動く。熱輸送を MSL で実行する `.mo` は、まだ足していない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 11](../../book/exercises/11-buildings.md): 熱輸送 / SimpleHouse の流量 / 輸送遅れ / 完全混合の近似 / uses の読み方 / CI の記録を読む / 誤りの指摘 / 発展（混合の数）。

    「熱輸送」「輸送遅れ」は、上のスライダーで流量・温度差・長さを動かして答えを確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
