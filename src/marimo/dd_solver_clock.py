import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は標準ライブラリだけの Python の実験（src/Python/solvers/clocked.py）で、実行できる Modelica のモデルは無い。OpenModelica・Dymola・Simulink のクロックつきモデルは実行していない（ページの本文のとおり）


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_solver_extra as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # クロック: サンプル周期・ゲイン・刻みが、制御とソルバーの歩数をどう変えるか

    ページ: [L1-10 離散時間とクロック](../../book/deep-dive/solvers/l1-10-clocks.md)（前提: [L1-6 刻み制御と許容誤差](../../book/deep-dive/solvers/l1-6-step-control.md)、[L1-7 DAE とイベントの入口](../../book/deep-dive/solvers/l1-7-dae-events.md)）。

    - 動かすもの: 比例ゲイン Kp、サンプル周期 Ts、固定刻み h。
    - 見るもの: 厳密に離散化したループのスペクトル半径と行き過ぎ量、刻みがティックを割り切るかと誤差、可変刻みの試行と f 評価の数。
    - 確かめること: Ts が限界（Kp = 4 で約 0.55 s）を超えると発散する。刻みが Ts を割り切らないと誤差が桁で増える。**不安定な設定では歩数が少なく見える**ので、歩数は安定かどうかと一緒に読む。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.loop_row(0.05, 4.0)
    mo.md(f"""
    ## スライド 1: 問い

    遅れと積分器の系 `x1' = x2`、`x2' = -x2 + u` を、比例ゲイン 4 の制御器 `u = 4·(1 - x1)` で目標 1 に追従させる。制御器を周期 Ts で更新し、次の更新まで保つ（ゼロ次ホールド）。**Ts を短くすれば、連続の制御器と同じになるか。**

    連続の制御器の行き過ぎ量は {_r["continuous"]:.2f} %。Ts = 0.05 s でも {dd.loop_row(0.05, 4.0)["overshoot"]:.2f} % と、まだ大きい。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _a, _b = dd.loop_row(0.5, 4.0), dd.loop_row(1.0, 4.0)
    mo.md(f"""
    ## スライド 2: 不安定になる Ts

    ここまで、ホールドの間の系の積分は厳密。それでも Ts = 0.5 s のスペクトル半径は {_a["radius"]:.4f}（行き過ぎ量 {_a["overshoot"]:.2f} %）、Ts = 1 s は {_b["radius"]:.4f}（1 を超えて発散）。限界は Ts = {_a["critical"]:.4f} s。

    不安定の原因は、ソルバーの誤差ではなく、離散化された制御の性質。許容誤差を小さくしても直らない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _fit, _miss = dd.align_row(0.05), dd.align_row(0.07)
    mo.md(f"""
    ## スライド 3: 刻みがティックを割り切るか

    固定刻み RK4 で、ティック以降の最初の刻みの端で制御器を更新する（Ts = 0.25 s）。刻み 0.05 s は Ts を割り切り、最大誤差 {dd.fmt(_fit["error"], 3)}。刻み 0.07 s は割り切らず、更新が最大で 1 刻み遅れて、最大誤差 {dd.fmt(_miss["error"], 3)}（約 {_miss["error"] / _fit["error"]:.0f} 倍）。

    遅れの分だけ別の系を解いている。誤差の種類が違うので、倍率は目安。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r4, _r1 = dd.clock_rows(4.0), dd.clock_rows(1.0)
    mo.md(f"""
    ## スライド 4: 歩数の罠

    可変刻み（Dormand–Prince 5(4)、rtol = 1e-6）の試行の数。ゲイン 4 では、連続 {_r4[0][1]} に対して Ts = 1 s は **{_r4[1][1]}** と少ない。ティックの間は入力が一定で、系の固有値が 0 と -1 になり、連続の制御器（固有値の大きさ 2）より遅い系を解くから。値が大きくなるせいではない。この比べは 20 s の間の結果で、40 s にすると逆転する（連続 232、Ts = 1 s は 284）。

    ゲイン 1（安定）にすると、連続 {_r1[0][1]} に対して Ts = 1 s は {_r1[1][1]} で、クロックつきの方が多い。ティックで入力が変わるので、1 歩の f 評価は 6 回から 7 回に増える。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    離散化の式・Modelica の `sample` と `Clock` の書き方・連続時間の方程式をクロックの領域で解くとき、仕様がティックを「イベントでなく積分器が着く点」とする記述はページにある。ここでは繰り返さない。

    - ページ: [L1-10](../../book/deep-dive/solvers/l1-10-clocks.md)
    - 計算: `src/Python/solvers/clocked.py`（`radius`、`critical_ts`、`sampled_response`、`hybrid_run`、`adaptive_run`）
    - 数値の元: `data/solver-extra-a/clock_loop.csv`、`clock_align.csv`、`clock_steps.csv`

    手を動かす所は「対話」の 3 つ。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    gain = mo.ui.slider(steps=list(dd.GAINS), value=4.0, label="比例ゲイン Kp", show_value=True, full_width=True)
    ts = mo.ui.slider(steps=list(dd.TS_GRID), value=0.5, label="サンプル周期 Ts（s）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: ゲインと周期を動かす\n\n既定は Kp = 4、Ts = 0.5 s（ページの表の行）。ゲインを上げると限界の Ts は短くなる。"),
        gain,
        ts,
    ])
    return gain, ts


@app.cell(hide_code=True)
def _(dd, gain, mo, ts):
    _r = dd.loop_row(ts.value, gain.value)
    _over = "発散" if _r["overshoot"] is None else f"{_r['overshoot']:.2f} %"
    mo.vstack([
        mo.md(dd.tbl(["Kp", "Ts", "スペクトル半径", "判定", "行き過ぎ量", "連続の行き過ぎ量", "限界の Ts"],
                     [(f"{gain.value:g}", f"{ts.value:g} s", f"{_r['radius']:.4f}", "安定" if _r["stable"] else "不安定", _over, f"{_r['continuous']:.2f} %", f"{_r['critical']:.4f} s")])),
        mo.Html(dd.radius_chart(ts.value, gain.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    step = mo.ui.slider(steps=list(dd.ALIGN_GRID), value=0.05, label="固定刻み h（s）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 2: 刻みがティックを割り切るか\n\nTs = 0.25 s の固定刻み RK4（t = 10 s まで）。刻み 0.05 s は割り切る側、0.07 s と 0.11 s は割り切らない側。基準は刻み 0.001 s。"),
        step,
    ])
    return (step,)


@app.cell(hide_code=True)
def _(dd, mo, step):
    _r = dd.align_row(step.value)
    mo.vstack([
        mo.md(dd.tbl(["刻み h", "Ts / h", "Ts を割り切るか", "最大誤差"], [(f"{step.value:g} s", f"{dd.clocked.ALIGN_TS / step.value:.4g}", "割り切る" if _r["divides"] else "割り切らない", dd.fmt(_r["error"], 3))])),
        mo.Html(dd.align_chart(step.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, gain, mo):
    _rows = dd.clock_rows(gain.value)
    _table = [("連続" if t is None else f"{t:g} s", a, f, k, "-" if s is None else ("安定" if s else "不安定")) for t, a, f, k, s in _rows]
    _cont, _one = _rows[0], _rows[1]
    if _one[4] is False and _one[1] < _cont[1]:
        _note = f"Ts = 1 s は不安定なのに、試行は連続の {_cont[1]} より少ない {_one[1]}。ティックの間は入力が一定で系が遅くなるため（値が大きくなるせいではない）。歩数が少ないことを、制御がうまくいっている証拠にしない。"
    elif _one[1] > _cont[1]:
        _note = f"Ts = 1 s は安定で、試行は連続の {_cont[1]} より多い {_one[1]}。ティックで刻みが切られ、入力が変わるので 1 歩の f 評価も増える。"
    else:
        _note = "試行の数は連続とほぼ同じ。"
    mo.vstack([
        mo.md(f"## 対話 3: 同じゲインで歩数を数える\n\n対話 1 のゲイン（Kp = {gain.value:g}）で、t = 20 s まで、rtol = 1e-6・atol = 1e-9 の可変刻み。ゲインを 1 や 4 にして、Ts = 1 s の行を比べる。"),
        mo.md(dd.tbl(["Ts", "試行（採用 + 棄却）", "f 評価", "ティック", "このゲインでの判定"], _table)),
        mo.md(_note),
    ])
    return


@app.cell(hide_code=True)
def _(dd, gain, mo, step, ts):
    # ページの CSV（data/solver-extra-a/）との照合。CSV はゲイン 4 だけ
    _r = dd.loop_row(ts.value, gain.value)
    _l = dd.pick(dd.csv_rows("solver-extra-a/clock_loop.csv"), Ts_s=f"{ts.value:g}") if gain.value == 4.0 else None
    _a = dd.pick(dd.csv_rows("solver-extra-a/clock_align.csv"), step_s=f"{step.value:g}")
    _al = dd.align_row(step.value)
    _s = dd.clock_rows(gain.value) if gain.value == 4.0 else None
    _csv_s = " / ".join(f"{r['attempts']}・{r['f_evals']}・{r['ticks']}" for r in dd.csv_rows("solver-extra-a/clock_steps.csv"))
    mo.md(f"""
    ## ページの数字との照合

    - `clock_loop.csv`（ゲイン 4 のとき）: 計算 半径 {dd.g6(_r["radius"])}・行き過ぎ {dd.g6(_r["run"])}（不安定なときは、発散するまでの最大値。ページの表では「発散」）、CSV は {"（この Ts かゲインは CSV に無い）" if _l is None else f"半径 {_l['spectral_radius']}・行き過ぎ {_l['overshoot_percent']}"}。
    - `clock_align.csv`: 計算 {dd.g6(_al["error"])}、CSV は {"（この刻みは CSV に無い）" if _a is None else _a["max_error"]}。
    - `clock_steps.csv`（ゲイン 4 のとき。連続・1 s・0.1 s・0.01 s の試行・f 評価・ティック）: 計算 {"（ゲイン 4 でない）" if _s is None else " / ".join(f"{a}・{f}・{k}" for _, a, f, k, _ in _s)}、CSV は {_csv_s}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験で、実行できる Modelica のモデルは無い。`sample(start, interval)` と `Clock` をどう実行するかは、OpenModelica でも Dymola でも Simulink でも実行していない（ページの本文のとおり）。ここにはボタンも記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 前のページ: [L1-9 初期化](../../book/deep-dive/solvers/l1-9-initialization.md)（ノート `dd_solver_init.py`）
    - 刻み制御の基本: [L1-6](../../book/deep-dive/solvers/l1-6-step-control.md)（ノート `dd_solver_step_control.py`）
    - FMU 側のイベントと刻み: [L3-6](../../book/deep-dive/solvers/l3-6-other-fmu-types.md)
    """)
    return


if __name__ == "__main__":
    app.run()
