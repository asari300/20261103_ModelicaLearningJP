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
    # linearize で A・B・C・D を取り、極と伝達関数を読む

    ページ: [L1-6 linearize と状態空間の入口](../../book/deep-dive/language/l1-6-linearize.md)・[L2-10 極・固有値・伝達関数](../../book/deep-dive/language/l2-10-poles-tf.md)・[L2-12 結果の比較の作法](../../book/deep-dive/language/l2-12-compare-results.md)・[L3-6 回帰試験の仕組み](../../book/deep-dive/language/l3-6-regression-tests.md)。確かめる問い: [exercises/analysis.md](../../book/deep-dive/language/exercises/analysis.md)。

    - 動かすもの: 回帰試験の層・許容の種類・CI の run の選択（L3-6。この教材の CI の照合の読み方。omc なし）、許容・補間・比べる量の選択（L2-12。2 つの結果の比べ方）、P 制御のゲイン Kp の選択（極と時定数。閉じた式）、PI 制御の Kp の選択（極と減衰比、ステップ応答）、omc のボタン（モデルを実際に動かして線形化する）。
    - 見るもの: omc の A・B・C・D と手計算の行列の差、状態の並び、極と伝達関数、ステップ応答。
    - 確かめること: 手で書いた行列は omc の線形化と合う。ゲインを上げると P 制御の極は左へ動く。積分を足すと次数が 1 上がる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _counts = {r["case"]: r for r in dd.read_rows("analysis", "counts.csv")}
    _diff = {}
    for _r in dd.read_rows("analysis", "matrices.csv"):
        _diff.setdefault(_r["case"], {})[_r["matrix"]] = float(_r["max_abs_diff_vs_hand"])
    _lines = ["| モデル | 状態（omc の並び） | 式・変数 | A の最大の差 | B の最大の差 |", "| --- | --- | --- | --- | --- |"]
    for _m in ("LinRoom1", "LinRoom2", "LinLoopP", "LinLoopPI", "LinLoopPID"):
        _c = _counts[_m]
        _lines.append(f"| {_m} | {_c['states']} | {_c['equations']} | {_diff[_m]['A']:.1e} | {_diff[_m]['B']:.1e} |")
    mo.md("\n".join([
        "## スライド 1: omc の A・B・C・D は、手計算の行列と合う",
        "",
        "部屋 1 室・2 室と、PID を式で書いて閉じた形（P・PI・PID）を、omc の `linearize` で線形化した（手元の記録）。2 室の状態は宣言の順（Tliving、Tbedroom）でなく名前の順（Tbedroom、Tliving）に並んだ。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lines = ["| 場合 | 線形化した時刻 | 線形化した点の T（K） | A（omc） | A（手計算） |", "| --- | --- | --- | --- | --- |"]
    for _r in dd.read_rows("analysis", "rad.csv"):
        _lines.append(f"| {_r['mods']} | {float(_r['linearized_at']):g} s | {float(_r['T_at_linearization_omc']):.4f} | {float(_r['A_omc']):.4e} | {float(_r['A_hand_at_omc_T']):.4e} |")
    mo.md("\n".join([
        "## スライド 2: 非線形のモデルでは、線形化する点で A が変わる",
        "",
        "放射と対流で熱を失う部屋は、`A = -(4 Gr T^3 + Gc) / C` が温度で変わる。T0 を替えるか、線形化する時刻を替えると、A も替わった。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    - `linearize` は、`input`・`output` を付けた量を入力・出力として、`der(x) = A x + B u`・`y = C x + D u` の行列を書く。付けないと、`m`・`p` が 0 の行列が出る（エラーにならない）。
    - 状態の並びは、手計算の行列の並びとは限らない。ファイルの `x_<名前>` の行で対応を読む。
    - 極は A の固有値。実部がすべて負なら、状態は 0 に向かって減衰する。
    - 伝達関数は `C (sI - A)^-1 B + D`。分母は A の特徴多項式で、極と同じ。
    - 手を動かす所は、下の「対話」と「`.mo` の実行」。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    kp_p = mo.ui.dropdown(options={f"Kp = {k}": k for k in (0.05, 0.2, 0.5, 1.0, 2.0)}, value="Kp = 0.2", label="P 制御のゲイン Kp（1/K）")
    mo.vstack([mo.md("## 対話 1: P 制御のゲインと極\n\n1 室を P 制御で閉じた系の極は `-(G + Qmax Kp) / C`。閉じた式。omc は使わない。"), kp_p])
    return (kp_p,)


@app.cell(hide_code=True)
def _(dd, kp_p, mo):
    _kp = kp_p.value
    _pole = dd.AL.eigenvalues(dd.AL.loop_hand("P", kp=_kp)["A"])[0].real
    mo.md("\n".join([
        f"Kp = {_kp:g} 1/K のとき、極は {_pole:.4e} 1/s、時定数は {-1.0 / _pole:.1f} s。",
        "",
        "ゲインを上げるほど極は左へ動き、時定数は短くなる。1 次の系なので、極は実軸の上にとどまる。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    kp_pi = mo.ui.dropdown(options={f"Kp = {k}": k for k in (0.05, 0.2, 0.5, 1.0)}, value="Kp = 0.2", label="PI 制御のゲイン Kp（1/K）")
    mo.vstack([mo.md("## 対話 2: PI 制御の極とステップ応答\n\nKi = 2e-4 のまま Kp を替える。極は 2 つ（次数が 1 上がる）。伝達関数のステップ応答（高さ 1 K）。閉じた式。"), kp_pi])
    return (kp_pi,)


@app.cell(hide_code=True)
def _(dd, kp_pi, mo):
    _kp = kp_pi.value
    _poles = dd.AL.eigenvalues(dd.AL.loop_hand("PI", kp=_kp)["A"])
    _text = "、".join(f"{p.real:.4e}{p.imag:+.4e}j" if abs(p.imag) > 0 else f"{p.real:.4e}" for p in _poles)
    mo.vstack([
        mo.md("\n".join([
            f"Kp = {_kp:g} 1/K、Ki = 2e-4 のとき、極は {_text}。",
            "",
            "虚部があれば、振動しながら収まる（減衰振動）。虚部が無ければ、振動しない。",
        ])),
        mo.Html(dd.analysis_step_chart(("P", "PI"), kp=_kp)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.analysis_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## ページの数字との照合",
        "",
        "記録（`data/language-analysis/`）が、厳密に決まる量と合っているかを見る。式と変数の数、手計算の行列との要素ごとの差、手計算の行列の伝達関数のステップ応答と状態の時間応答との最大誤差、放射の部屋の T と、線形化した点の A。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 比べた量の数 | {_n} |",
        f"| 合わなかった数 | {_bad} |",
        f"| 数値の線形化の相対差の許容 | {dd.AL_LIN_RTOL:.0e} |",
        "",
        *([dd.describe(c) for c in dd.failures(_checks)] or ["0 なら、記録は厳密に決まる量と合っている。"]),
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _p = dd.provenance("analysis")
    mo.md("\n".join([
        "## `.mo` の実行: analysis のモデルを omc で動かす",
        "",
        "`src/Modelica/language-experiments/analysis/` のモデルを 1 つずつ omc で検査し、実行し、同じ呼び出しの中で `linearize` する（omc は 10 回）。必ず読むのは、式と変数の数、状態の時間応答と、手計算の行列の伝達関数のステップ応答との最大誤差、放射の部屋の T の最大誤差。",
        "CI の 1.27.2 と手元で同じだった `linearize` の量（状態・入力・出力の数と名前の並び、手計算の行列との要素ごとの相対差、記号の線形化、放射の部屋の A・B と線形化した点）も必須。行列の最後の桁・結果の行数は起きたことを `LANG-DIAG` の行に出し、落とさない。",
        "method は `dassl`、許容誤差と刻みは各モデルの experiment 注釈の値。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 記録した omc | {_p['omc']} |",
        "| CI の 1.27.2 | run 52532929014 で動き、必須の照合が通った（写し: `data/language-ci-1272/diag_run52532929014.csv`） |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    run_omc = mo.ui.run_button(label="omc で analysis のモデルを実行する")
    mo.hstack([run_omc, mo.md("omc あり" if dd.common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(dd, mo, run_omc):
    mo.stop(not (run_omc.value or dd.STRICT))
    assert dd.common.omc_path() or not dd.STRICT, "STRICT なのに omc が無い"
    mo.stop(dd.common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録を読む。"))
    _checks = dd.analysis_live_all()
    _n, _bad = dd.require(_checks)
    _version = dd.O.omc_version()
    mo.md("\n".join([
        f"**実行した（この機械の omc {_version}）**: {_n} 件の量を、手計算の行列のステップ応答・RK4・式と変数の数と比べた。合わなかったのは {_bad} 件。",
        "",
        *[dd.describe(c) for c in dd.failures(_checks)],
        "",
        "教材の数値の根拠にはしない。根拠は記録（手元の 1.28.0-dev.beta.2）と、main に入ったあとの CI の run。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.compare_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## L2-12 結果の比べ方: 記録との照合",
        "",
        "`ThermoWhen` を 3 通りに動かした記録（`data/language-analysis/compare_*.csv`、手元の omc）が、厳密解と合っているか。omc は使わない。",
        "",
        f"比べた量 {_n} 件、合わなかったのは {_bad} 件。" + ("" if _bad == 0 else " 合わなかった量は次のとおり。"),
        "",
        *[dd.describe(c) for c in dd.failures(_checks)],
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    tol_exp = mo.ui.slider(start=-10, stop=0, step=1, value=-3, label="許容の指数（許容 = 10^指数）")
    interp = mo.ui.dropdown(options={"線形（行の間を直線で）": (), "段（前の行の値を保つ）": ("T", "heater")}, value="線形（行の間を直線で）", label="補間")
    quantity = mo.ui.dropdown(options={q: q for q in dd.CMP_QUANTITIES}, value=dd.CMP_QUANTITIES[0], label="比べる量")
    mo.vstack([mo.md("## 対話 2: 許容・補間・比べる量を選ぶ\n\n`ref` と、`coarse`・`tol6`・`grid` を比べる。3 つとも選べる。omc は使わない。"), tol_exp, interp, quantity])
    return interp, quantity, tol_exp


@app.cell(hide_code=True)
def _(dd, interp, mo, quantity, tol_exp):
    _tol = 10.0 ** tol_exp.value
    _rows = dd.compare_table(quantity.value, _tol, hold=interp.value)
    mo.md("\n".join([
        f"許容 {_tol:.0e} で、{quantity.value}（補間: {'段' if interp.value else '線形'}）を比べる。",
        "",
        "| 結果 | 最大の差 | 許容 | 判定 |",
        "| --- | --- | --- | --- |",
        *[f"| {_n} | {'-' if _v is None else f'{_v:.4g}'} | {_t:.0e} | {_j} |" for _n, _v, _t, _j in _rows],
        "",
        "`tol6` の `heater` は、切替が 6.0e-2 s ずれるので、値で比べると許容をどう決めても落ちる（切替の時刻のずれで比べる）。`grid` は事象の行が無く、切替の時刻が測れない。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    import regress as rg

    layer = mo.ui.dropdown(options={_r[1]: _r[0] for _r in rg.LAYERS}, value=rg.LAYERS[0][1], label="層")
    mo.vstack([mo.md("## 対話 3: 回帰試験の層を選ぶ（L3-6）\n\nこの教材の CI が結果を照合する層は 3 つ。選ぶと、何を比べ、どこで動き、何が落とすかが出る。数は `data/language-regress/` の記録。omc は使わない。"), layer])
    return layer, rg


@app.cell(hide_code=True)
def _(layer, mo, rg):
    _note = next(_r for _r in rg.LAYERS if _r[0] == layer.value)
    _nb = rg.read_rows("notebooks.csv")
    _count = {
        "record": f"記録の照合 {sum(int(_r['record_checks']) for _r in _nb)} 件（失敗 {sum(int(_r['record_failures']) for _r in _nb)} 件）",
        "strict": f"omc のセルが omc を動かす回数 {sum(int(_r['omc_calls']) for _r in _nb)}（結果を出さない代役で数えた下限）",
        "observe": f"写した行 {sum(int(_r['rows']) for _r in rg.read_rows('ci_copies.csv'))}（{len(rg.read_rows('ci_copies.csv'))} ファイル）",
    }[layer.value]
    mo.md("\n".join([
        f"- 比べるもの: {_note[1]}",
        f"- 動く所: {_note[2]}",
        f"- 落とすもの: {_note[3]}",
        f"- この教材の数: {_count}",
    ]))
    return


@app.cell(hide_code=True)
def _(mo, rg):
    _kinds = sorted({_v[1] for _v in rg.tolerance_table().values()})
    kind = mo.ui.dropdown(options={_k: _k for _k in _kinds}, value=_kinds[0], label="許容の種類")
    measured = mo.ui.slider(start=-12, stop=0, step=1, value=-6, label="測った最大差の指数（差 = 10^指数）")
    tolerance = mo.ui.dropdown(options={"1e-10": 1e-10, "1e-8": 1e-8, "1e-6": 1e-6}, value="1e-10", label="experiment の Tolerance（Tolerance 倍の種類だけ使う）")
    mo.vstack([mo.md("## 対話 4: 許容の種類を選ぶ（L3-6）\n\n許容は Tolerance の `SAFETY` 倍だけではない。種類を選ぶと、その種類の定数と、測った最大差が通るかが出る。omc は使わない。"), kind, measured, tolerance])
    return kind, measured, tolerance


@app.cell(hide_code=True)
def _(kind, measured, mo, rg, tolerance):
    _diff = 10.0 ** measured.value
    _rows = []
    for _name, (_value, _kind, _uses) in rg.tolerance_table().items():
        if _kind != kind.value:
            continue
        _allowed = rg.allowed_difference(tolerance.value, "safety", safety=_value) if _kind == "Tolerance 倍" else _value
        _margin = rg.margin(_allowed, _diff)
        _rows.append(f"| {_name} | {_allowed:.3g} | {_uses} | {'通る' if rg.passes(_diff, _allowed) else '**落ちる**'} | {_margin:.3g} |")
    mo.md("\n".join([
        f"測った最大差 {_diff:.0e} を、{kind.value} の許容と比べる。",
        "",
        "| 定数 | 許容 | 使う箇所 | 判定 | 余裕（許容 ÷ 最大差） |",
        "| --- | --- | --- | --- | --- |",
        *_rows,
        "",
        "余裕が 1 に近いと、次に誤差が少し増えただけで落ちる。余裕が大きすぎる許容は、小さな誤りを通す。通ることは同じ値であることではない。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo, rg):
    _runs = rg.lang_runs()
    run = mo.ui.dropdown(options={f"{_r['run']}（{_r['conclusion']}）": _r["run"] for _r in _runs}, value=f"{_runs[0]['run']}（{_runs[0]['conclusion']}）", label="CI の run")
    mo.vstack([mo.md("## 対話 5: CI の run を選ぶ（L3-6）\n\n言語の資料の 1.27.2 の写しが始まってからの main の run（`data/ci-run-numbers-2026-12/`）。どのジョブが落ちたか、`openmodelica` ジョブの所要、教材が書いた理由が出る。"), run])
    return (run,)


@app.cell(hide_code=True)
def _(mo, rg, run):
    _r = rg.ledger_run(run.value)
    _bad = _r["jobs_not_success"] or "なし"
    mo.md("\n".join([
        f"- 結論: {_r['conclusion']}（{_r['jobs']} ジョブ。成功でないもの: {_bad}）",
        f"- 日時と SHA: {_r['created_at']}、{_r['sha']}",
        f"- `openmodelica` ジョブの所要: {rg.openmodelica_seconds(run.value)} s",
        f"- 教材が書いた理由: {rg.RUN_NOTES.get(run.value, 'この資料は、この run の理由を書いていない')}",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - PID の調整を時間応答で評価する: [28 章](../../book/chapters/28-controls.md)
    - 固有値と刻みの安定: [ソルバー L1-5](../../book/deep-dive/solvers/l1-5-stiffness.md)・[L2-3](../../book/deep-dive/solvers/l2-3-stability-regions.md)
    - 結果の比べ方: [L2-12](../../book/deep-dive/language/l2-12-compare-results.md)。回帰試験の仕組み: [L3-6](../../book/deep-dive/language/l3-6-regression-tests.md)
    - 確かめる問い: [exercises/analysis.md](../../book/deep-dive/language/exercises/analysis.md)
    """)
    return


if __name__ == "__main__":
    app.run()
