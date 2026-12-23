import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/solvers/events.py と、RoomControl の定数を使う格子の検出）で、実行できる Modelica のモデルは無い。OpenModelica・FMPy は動かさない。L3-6 の 127 回・137.6 s は CSV の記録で、このノートの Python の計算が同じ値を再現する


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 切替（イベント）: 刻みの終わりでしか見ないと、何が起きるか

    ページ: [L1-7 DAE とイベントの入口](../../book/deep-dive/solvers/l1-7-dae-events.md)、[L3-6 他の FMU 形式とソルバー](../../book/deep-dive/solvers/l3-6-other-fmu-types.md)、[L3-9 外部のソルバーを借りる](../../book/deep-dive/solvers/l3-9-borrowing-solvers.md)。

    - 動かすもの: 暖房の切替の固定刻み、ボールの刻み、零点を探す刻み、サーモスタットの検出の格子の刻み。
    - 見るもの: 「切替を刻みの中に抱え込む（または刻みの終わりで見る）」と「切替の時刻を探して刻みを区切る」の最大誤差と、見つけた切替の回数。
    - 確かめること: 刻みを細かくしても、探さない方法の誤差は着実には減らない。1 s の格子でも、遅れは切替ごとに積み上がる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _a, _b = dd.heater_row(96), dd.heater_row(192)
    mo.md(f"""
    ## スライド 1: 問い

    `y' = -y + u`（`y` が 0.5 に達したら `u` を 1 から 0 にする暖房）を固定刻みの RK4 で解く。**刻みを半分にすると、誤差は 16 分の 1 になるか。**

    切替の時刻を探さないと、dt = {_a["dt"]:g} s の最大誤差は {dd.fmt(_a["jump"])}、半分の dt = {_b["dt"]:g} s では {dd.fmt(_b["jump"])}。減るどころか、約 {_b["jump"] / _a["jump"]:.0f} 倍になる。誤差は、切替が刻みのどこに落ちるかで決まる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _a, _b = dd.heater_row(96), dd.heater_row(192)
    mo.md(f"""
    ## スライド 2: 切替の時刻を探す

    切替の条件 `y = 0.5` を二分法で探して刻みを区切り、`u` を替えてから続けると、dt = {_a["dt"]:g} s で {dd.fmt(_a["located"])}、{_b["dt"]:g} s で {dd.fmt(_b["located"])}。4 次の方法の誤差がそのまま出る。

    不連続のある式を、連続な式の前提で作られた積分器に渡してはいけない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _b = dd.ball_row(0.05)
    _x = dd.evt.crossings_seen(0.25), dd.evt.crossings_seen(0.0625)
    mo.md(f"""
    ## スライド 3: 見逃し

    刻みの終わりの符号だけで判定すると、数え落とす。高さ 1 m から落として反発係数 0.8 のボールは、3.5 s までに衝突が {dd.evt.ball_impacts()[0]} 回。dt = 0.05 s で刻みの終わりだけを見ると {_b["n_naive"]} 回しか数えられず、高さの誤差は {dd.fmt(_b["naive"])} m。位置を探すと {_b["n_located"]} 回すべて見つかる。

    1 刻みの中に零点が 2 つあると、符号が変わらず 2 つとも見逃す: 刻み 0.25 s で {_x[0]} / 2 個、0.0625 s で {_x[1]} / 2 個。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _t = dd.thermostat_switches(1.0)
    mo.md(f"""
    ## スライド 4: 遅れが積み上がる

    10 章のサーモスタット（86400 s の間に切替が {len(_t["exact"])} 回）を、1 s の格子の終わりで条件を見る方法で追うと、{len(_t["found"])} 回見つかる。ただし毎回、切替より遅れて見つかる。遅れは前の切替の遅れの上に積み上がり、最後の切替は {_t["delay"][-1]:.1f} s 遅れる。

    刻みが 1 s でも、切替が何度もあれば、時刻のずれは大きくなる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    切替の探し方・二分法・ゼロ交差の定義はページにある。ここでは繰り返さない。

    - ページ: [L1-7](../../book/deep-dive/solvers/l1-7-dae-events.md)、[L3-6](../../book/deep-dive/solvers/l3-6-other-fmu-types.md)、[L3-9](../../book/deep-dive/solvers/l3-9-borrowing-solvers.md)
    - 計算: `src/Python/solvers/events.py`（`heater_fixed`、`ball_fixed`、`crossings_seen`）。サーモスタットの格子の検出は `src/marimo/_dd_solver.py` の `thermostat_switches`（定数は `src/Python/figures/fig_room_control.py`）
    - 数値の元: `data/solvers/heater_fixed.csv`、`ball_bounce.csv`、`missed_crossings.csv`、`data/solver-fmu-types/me_events.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    heater = mo.ui.slider(steps=list(dd.evt.SWITCH_STEPS), value=48, label="暖房: 3 s の歩数（dt = 3 ÷ 歩数）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 暖房の切替\n\n歩数 48（dt = 0.0625 s）がページの表の行。RK4 の固定刻み。"),
        heater,
    ])
    return (heater,)


@app.cell(hide_code=True)
def _(dd, heater, mo):
    _r = dd.heater_row(heater.value)
    mo.md(f"""
    | 歩数 | dt | 切替を探さない最大誤差 V | 切替を探す最大誤差 V | 誤差 ÷ dt（探さない） |
    | --- | --- | --- | --- | --- |
    | {_r["steps"]} | {_r["dt"]:.6g} s | {_r["jump"]:.4g} | {_r["located"]:.4g} | {_r["jump"] / _r["dt"]:.3f} |

    探す方法の誤差は dt の 4 乗で小さくなる。探さない方法の誤差は、dt のおよそ 0.01〜0.3 倍の範囲で行きつ戻りつする。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    ball = mo.ui.slider(steps=list(dd.evt.BALL_DTS), value=0.05, label="ボール: 刻み dt（s）", show_value=True, full_width=True)
    crossing = mo.ui.slider(steps=[0.5, 0.25, 0.125, 0.0625], value=0.25, label="零点探し: 刻み h（s）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: ボールの衝突と、零点の見逃し\n\nボールは 3.5 s まで RK4 の固定刻み。零点探しは `g(t) = (t-1.03)(t-1.12)` の符号を、0.75 から 1.25 までの格子で比べる（零点は 2 個）。"),
        ball,
        crossing,
    ])
    return ball, crossing


@app.cell(hide_code=True)
def _(ball, crossing, dd, mo):
    _b = dd.ball_row(ball.value)
    mo.md(f"""
    | dt | 刻みの終わりで判定: 高さの誤差 m | 数えた衝突 | 位置を探す: 誤差 m | 衝突 |
    | --- | --- | --- | --- | --- |
    | {ball.value:g} s | {_b["naive"]:.4g} | {_b["n_naive"]} | {_b["located"]:.4g} | {_b["n_located"]} |

    格子の符号の変化で見つかった零点: h = {crossing.value:g} s で **{dd.evt.crossings_seen(crossing.value)} / 2**。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    grid = mo.ui.slider(steps=list(dd.THERMOSTAT_STEPS), value=1.0, label="サーモスタット: 検出の格子の刻み（s）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 3: サーモスタットの切替の遅れ\n\n10 章の室モデル（86400 s）の切替を、刻み h の格子の終わりで条件を見て探す。1 歩の中は厳密解（積分器の誤差は混ぜない）。"),
        grid,
    ])
    return (grid,)


@app.cell(hide_code=True)
def _(dd, grid, mo):
    _t = dd.thermostat_switches(grid.value)
    _n = len(_t["exact"])
    if _t["delay"]:
        _step = (_t["delay"][-1] - _t["delay"][0]) / (_n - 1)
        _tail = f"最大の遅れ {max(_t['delay']):.1f} s。1 回の切替ごとに平均 {_step:.2f} s ずつ遅れが増える。"
        _chart = mo.Html(dd.delay_chart(_t["delay"]))
    else:
        _tail = "個数が合わないので、遅れは出せない（切替を取りこぼしている）。"
        _chart = mo.md("")
    mo.vstack([
        mo.md(f"""
        | 格子の刻み | 見つけた切替 | 厳密な切替 | 結果 |
        | --- | --- | --- | --- |
        | {grid.value:g} s | {len(_t["found"])} | {_n} | {_tail} |

        刻みを 1 s に細かくしても、切替の時刻を探していないので、遅れは切替ごとに積み上がる。切替の時刻を探す積分器は、この遅れを積み上げない作りになっている。ただし L3-6 の CVode の記録は 68 回と 106 回で、68 回は FMPy 0.3.26 の再初期化の欠如が原因で、許容誤差 1e-8 の 106 回は原因を確かめていない。
        """),
        _chart,
    ])
    return


@app.cell(hide_code=True)
def _(dd, grid, heater, mo, ball, crossing):
    # ページの CSV（data/solvers/・data/solver-fmu-types/）との照合
    _h = dd.pick(dd.csv_rows("solvers/heater_fixed.csv"), steps=heater.value)
    _hr = dd.heater_row(heater.value)
    _b = dd.pick(dd.csv_rows("solvers/ball_bounce.csv"), dt_s=f"{ball.value:g}")
    _br = dd.ball_row(ball.value)
    _c = dd.pick(dd.csv_rows("solvers/missed_crossings.csv"), step_s=f"{crossing.value:g}")
    _me = dd.pick(dd.csv_rows("solver-fmu-types/me_events.csv"), model="RoomControl", solver="Euler", output_interval_s=f"{grid.value:g}")
    _t = dd.thermostat_switches(grid.value)
    _max = f"{max(_t['delay']):.4g}" if _t["delay"] else ""
    mo.md(f"""
    ## ページの数字との照合

    - `heater_fixed.csv`: 計算 {_hr["jump"]:.4g} / {_hr["located"]:.4g}、CSV は {_h["max_error_jump_inside_step"]} / {_h["max_error_event_located"]}。
    - `ball_bounce.csv`: 計算 {_br["naive"]:.4g}（{_br["n_naive"]} 回）/ {_br["located"]:.4g}（{_br["n_located"]} 回）、CSV は {_b["error_step_end_check_m"]}（{_b["impacts_step_end_check"]} 回）/ {_b["error_located_m"]}（{_b["impacts_located"]} 回）。
    - `missed_crossings.csv`: 計算 {dd.evt.crossings_seen(crossing.value)}、CSV は {_c["zero_crossings_found_of_2"]}。
    - `me_events.csv`（RoomControl、Euler の出力間隔 {grid.value:g} s）: 計算 {len(_t["found"])} 回・最大の遅れ {_max or "（空）"} s、CSV は {_me["switches"] if _me else "（この刻みは CSV に無い）"} 回・{(_me["max_switch_time_error_s"] or "（空）") if _me else ""} s。CSV の記録は FMPy の Euler で、このノートの Python の計算が同じ値を再現する。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。RoomControl を OpenModelica で動かすのは 10 章のノート `ch10_room_control.py` で、FMPy の Euler の記録（L3-6）は `data/solver-fmu-types/me_events.csv`。ここにはボタンも新しい記録も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 借りた積分器でイベントを見落とす理由: [L3-9](../../book/deep-dive/solvers/l3-9-borrowing-solvers.md)
    - 連成で刻みを大きくすると: [L3-7](../../book/deep-dive/solvers/l3-7-master-algorithm.md)（ノート `dd_solver_cosim.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
