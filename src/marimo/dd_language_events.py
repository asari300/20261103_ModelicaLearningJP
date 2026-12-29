import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_language as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # サーモスタットを when で書き、切り替えを滑らかに置き換え、状態機械で書き比べる

    ページ: [L1-3 離散事象の書き方](../../book/deep-dive/language/l1-3-discrete-events.md)・[L2-7 不連続の滑らかな置き換え](../../book/deep-dive/language/l2-7-smooth-noevent.md)・[L3-1 状態機械](../../book/deep-dive/language/l3-1-state-machines.md)。確かめる問い: [exercises/events.md](../../book/deep-dive/language/exercises/events.md)。

    - 動かすもの: 帯の幅の選択（入切の時刻・周期・デューティは閉じた式）、滑らかな段の幅の選択（尖った切り替えとの差）、状態機械の時計の周期の選択（入切の遅れは閉じた式）、omc のボタン（モデルを実際に動かす）。
    - 見るもの: 入切の数と事象の数、`when` と `if`・`pre` の同じ結果、`noEvent`・`smooth` の違いが出る事象・刻み・棄却の数、`when`・`StateGraph`・17 章の状態機械の式の数と入切の時刻。
    - 確かめること: 帯が狭いほど入切と事象が増える。事象を作らない書き方でも、結果の精度は変わらない。滑らかにした分の差は、幅の 2 乗で増える。`when` と `StateGraph` は連続の入切と同じ時刻で切り替わり、17 章の状態機械は時計の刻みに載って遅れる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = [r for r in dd.read_rows("events", "switching.csv")]
    _lines = ["| モデル | 帯（度） | 入切 | 事象 | 刻み | 周期（s） | デューティ |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for _r in _rows:
        _lines.append(f"| {_r['model']} | {float(_r['Tlow']):g}〜{float(_r['Thigh']):g} | {_r['switchings_exact']} | {_r['state_events']} | {_r['steps']} | {float(_r['period_exact']):.2f} | {float(_r['duty_exact']):.4f} |")
    mo.md("\n".join([
        "## スライド 1: when と if・pre は同じ入切、帯を狭めると事象が増える",
        "",
        "`ThermoWhen`（`when` と `elsewhen`）と `ThermoIfPre`（`if` と `pre`）は、同じ入切・同じ事象・同じ刻みだった。事象は、入切の時刻ごとに入切を決めた関係式の事象が同じ時刻に 2 回、最初の上昇で 1 回（2 × 入切 + 1）。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _c = {r["name"]: r for r in dd.read_rows("events", "counters.csv")}
    mo.md("\n".join([
        "## スライド 2: pre・edge・change・reinit、条件が最初から真のとき",
        "",
        "| 見るもの | omc の記録 | 厳密な値 |",
        "| --- | --- | --- |",
        f"| `edge(heater)` で数えた入の回数（`ThermoCount`） | {float(_c['ThermoCount nOn_last']['omc']):.0f} | {_c['ThermoCount nOn_last']['exact']} |",
        f"| `change(heater)` で数えた入切の回数 | {float(_c['ThermoCount nSwitch_last']['omc']):.0f} | {_c['ThermoCount nSwitch_last']['exact']} |",
        f"| `reinit` で戻した回数（`ThermoReinit`） | {float(_c['ThermoReinit nReset_last']['omc']):.0f} | {_c['ThermoReinit nReset_last']['exact']} |",
        f"| メーター `E` の最後の値（J） | {float(_c['ThermoReinit E_last']['omc']):.2f} | {float(_c['ThermoReinit E_last']['exact']):.2f} |",
        f"| `ThermoNoInit` の最高温度（条件が最初から真） | {_c['ThermoNoInit T_max']['omc']} | {_c['ThermoNoInit T_max']['exact']} |",
        f"| `ThermoStartOn` の最高温度（`start` を真に） | {_c['ThermoStartOn T_max']['omc']} | {_c['ThermoStartOn T_max']['exact']} |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lines = ["| モデル | 書き方 | 状態事象 | 時間事象 | 刻み | 棄却 | 関数の呼び出し | 最大誤差 |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    _how = {"RampIf": "if 式", "RampMinMax": "min・max", "RampNoEvent": "noEvent(if …)", "RampSmooth0": "smooth(0, if …)", "RampSmoothStep": "滑らかな段 + noEvent の clip",
            "StepTimeIf": "if time < t1", "StepTimeNoEvent": "noEvent(if time < t1)", "StepTimeSmooth": "滑らかな段"}
    for _r in dd.read_rows("events", "smooth.csv"):
        _name = _r["model"] + (f"({_r['mods']})" if _r["mods"] else "")
        _lines.append(f"| {_name} | {_how[_r['model']]} | {_r['state_events']} | {_r['time_events']} | {_r['steps']} | {_r['error_test_failures']} | {_r['f_calls']} | {float(_r['max_T_error_all_rows']):.1e} |")
    mo.md("\n".join([
        "## スライド 3: 事象を作らない書き方",
        "",
        "表のどの書き方も、厳密解との最大誤差は同じ大きさ。変わるのは事象・刻み・棄却の数。不連続な式に `noEvent` を付けると、事象の代わりに棄却が増える。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lines = ["| モデル | 書き方 | 式・変数 | 入切の数 | 室温の最大誤差 | 暖房の時間（s） |", "| --- | --- | --- | --- | --- | --- |"]
    _how = {"SmWhen": "`when` と Integer", "SmStateGraph": "MSL の `StateGraph`", "SmSpec": "17 章の状態機械"}
    for _r in dd.read_rows("events", "sm_runs.csv"):
        if _r["model"] in _how:
            _name = _r["model"] + (f"({_r['mods']})" if _r["mods"] else "")
            _lines.append(f"| {_name} | {_how[_r['model']]} | {_r['equations']}・{_r['variables']} | {_r['switchings']} | {float(_r['max_T_error_all_rows']):.1e}（{_r['reference']}の厳密解） | {float(_r['onTime_end']):.2f} |")
    mo.md("\n".join([
        "## スライド 4: 同じサーモスタットの 3 通りの書き方",
        "",
        "`when` と `StateGraph` は連続の入切と同じ時刻で切り替わる。17 章の状態機械は時計の刻み（`dt`）に載るので、切り替えが遅れ、暖房の時間が長くなる。式の数は書き方で違う。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    - `when` の中の式は、条件が偽から真に変わった瞬間だけ働く。`if` と `pre` で書くと、同じ動きを「常に成り立つ式」で書ける。
    - 開始時に条件が真の `when` は働かない（`start` 属性と初期値が同じとき）。`when initial()` か `start` で最初の値を与える。
    - `noEvent` は連続な式に付ける。`when` の条件には付けられない。滑らかな段は事象を作らないが、結果は幅の 2 乗で変わる。
    - 事象の数・刻み・棄却の数は、版・ソルバーで変わる。CI では照合せず、ログに出すだけ。
    - 状態機械は、`when` と Integer・MSL の `StateGraph`・仕様 17 章の 3 通りで書ける。17 章の状態機械は時計つきで、条件は `sample`、結果は `hold` で連続へ戻す。

    手を動かす所は、下の「対話」と「`.mo` の実行」。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    band = mo.ui.dropdown(options={f"{lo:g}〜{hi:g} 度": (lo, hi) for lo, hi, *_ in dd.events_band_rows()}, value="3〜6 度", label="サーモスタットの帯")
    mo.vstack([mo.md("## 対話 1: 帯の幅と入切の数\n\n閉じた式で出した入切の時刻・周期・デューティ。omc は使わない。"), band])
    return (band,)


@app.cell(hide_code=True)
def _(band, dd, mo):
    _lo, _hi = band.value
    _sw = dd.EV.switch_times(_lo, _hi)
    _first = "、".join(f"{t:.1f} s（{'入' if k == 'on' else '切'}）" for t, k in _sw[:5])
    mo.md("\n".join([
        f"20000 s までの入切は {len(_sw)} 回、周期は {dd.EV.period(_lo, _hi):.2f} s、デューティは {dd.EV.duty(_lo, _hi):.4f}、積算時間は {dd.EV.on_time(dd.EV.STOP, _lo, _hi):.2f} s。",
        "",
        f"最初の {len(_sw[:5])} 回: {_first}",
        "",
        f"事象の数は、手元の omc の記録では 2 × 入切 + 1 = {2 * len(_sw) + 1}。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    width = mo.ui.dropdown(options={f"半幅 {h} s": float(h) for h in (25, 50, 100, 200, 400)}, value="半幅 100 s", label="滑らかな段の幅")
    mo.vstack([mo.md("## 対話 2: 滑らかにした分の差\n\n6000 s にヒーターを切る室を、幅 2h の滑らかな段で書き換えたとき、最後の室温が尖った切り替えからどれだけ離れるか（厳密解の式）。"), width])
    return (width,)


@app.cell(hide_code=True)
def _(dd, mo, width):
    _h = width.value
    _d = dd.EV.smooth_time_exact(12000.0, dd.EV.T1, _h) - dd.EV.step_time_exact(12000.0)
    _d2 = dd.EV.smooth_time_exact(12000.0, dd.EV.T1, 2 * _h) - dd.EV.step_time_exact(12000.0)
    mo.md("\n".join([
        f"半幅 {_h:g} s の差は {_d:.3e} 度。半幅を 2 倍にすると差は {_d2:.3e} 度で、{_d2 / _d:.2f} 倍。",
        "",
        "幅の 2 乗で増えるので、滑らかにする幅は、許せる差から決める。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    tick = mo.ui.dropdown(options={f"周期 {d} s": float(d) for d in (1, 2, 5, 10, 50)}, value="周期 1 s", label="状態機械の時計の周期")
    mo.vstack([mo.md("## 対話 3: 時計の周期と入切の遅れ\n\n17 章の状態機械は、条件が成り立ったあとの最初の tick で切り替える。連続の入切からの遅れを、閉じた式で出す。omc は使わない。"), tick])
    return (tick,)


@app.cell(hide_code=True)
def _(dd, mo, tick):
    _dt = tick.value
    _clk = dd.EV.clocked_switch_times(_dt)
    _cont = dd.EV.switch_times()
    _delays = [t - c for (t, _), (c, _) in zip(_clk, _cont)]
    mo.md("\n".join([
        f"周期 {_dt:g} s の切り替えは {'、'.join(f'{t:g}' for t, _ in _clk)} s。",
        "",
        f"連続の入切からの遅れ（s）: {'、'.join(f'{d:.2f}' for d in _delays)}。暖房の時間は {dd.EV.clocked_on_time(dd.EV.STOP, _dt):.2f} s（連続の厳密な値 {dd.EV.on_time(dd.EV.STOP):.2f} s）。",
        "",
        "遅れた分だけ室温が行き過ぎ、次の境界への到達も遅れる。このため遅れは切り替えのたびに積み上がる。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.events_record_checks() + dd.sm_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## ページの数字との照合",
        "",
        "記録（`data/language-events/`）が、厳密に決まる量と合っているかを見る。入切の数と積算時間は閉じた式と、帯の平衡は式と、滑らかな段の室温は RK4 の参照と、状態機械の入切の時刻と室温は（時計に載った）閉じた式と比べる。許容は、室温 1e-6 度、積算時間 0.01 s（事象の時刻のずれを見込んだ値。Tolerance の 1000 倍では足りない）。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 比べた量の数 | {_n} |",
        f"| 合わなかった数 | {_bad} |",
        f"| 室温の許容 | {dd.EV_TOL_T:.0e} |",
        "",
        *([dd.describe(c) for c in dd.failures(_checks)] or ["0 なら、記録は厳密に決まる量と合っている。"]),
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _p = dd.provenance("events")
    mo.md("\n".join([
        "## `.mo` の実行: events のモデルを omc で動かす",
        "",
        "`src/Modelica/language-experiments/events/` のモデルを 1 つずつ omc で検査し、実行する。状態（室温・積算時間・メーター）と、入切の変数・カウンター（`heater`・`nOn`・`nSwitch`・`nReset`）を必ず読み、厳密解と比べる。",
        "壊したモデルは「結果が出ない」を見る。`when` の条件が最初から真の形と、事象の反復が尽きる形は、結果が出たときだけ値を見る。状態機械は `SmWhen`（`when` と Integer）の状態だけを必ず見て、`StateGraph`・17 章の状態機械・壊した例は、1.27.2 で動いた run が無いので、起きたことを LANG-DIAG に出すだけ（最初の run のあとで必須に上げる）。事象の数・刻み・棄却は、ログに出すだけで比べない。",
        "method は `dassl`、許容誤差と刻みは各モデルの experiment 注釈の値で、版の既定に任せない。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 記録した omc | {_p['omc']} |",
        "| CI の 1.27.2 | run 52464546783 で、この節の照合が通った（写しは `data/language-ci-1272/`） |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    run_omc = mo.ui.run_button(label="omc で events のモデルを実行する")
    mo.hstack([run_omc, mo.md("omc あり" if dd.common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(dd, mo, run_omc):
    mo.stop(not (run_omc.value or dd.STRICT))
    assert dd.common.omc_path() or not dd.STRICT, "STRICT なのに omc が無い"
    mo.stop(dd.common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録を読む。"))
    _checks = dd.events_live_all() + dd.guarded('events（版で変わる形）', dd.events_live_version_dependent) + dd.sm_live_all()
    _n, _bad = dd.require(_checks)
    _version = dd.O.omc_version()
    mo.md("\n".join([
        f"**実行した（この機械の omc {_version}）**: {_n} 件の量を、厳密解・「結果が出ない」と比べた。合わなかったのは {_bad} 件。",
        "",
        *[dd.describe(c) for c in dd.failures(_checks)],
        "",
        "教材の数値の根拠にはしない。根拠は記録（手元の 1.28.0-dev.beta.2）と、CI の run 52464546783（1.27.2）。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 状態機械（`StateGraph`・仕様 17 章）: [L3-1](../../book/deep-dive/language/l3-1-state-machines.md)
    - 事象でソルバーが止まる仕組み: [ソルバー L1-7](../../book/deep-dive/solvers/l1-7-dae-events.md)
    - 確かめる問い: [exercises/events.md](../../book/deep-dive/language/exercises/events.md)
    """)
    return


if __name__ == "__main__":
    app.run()
