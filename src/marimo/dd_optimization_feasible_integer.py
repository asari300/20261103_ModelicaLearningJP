import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/constraints.py と mixedint.py）で、実行できる Modelica のモデルは無い。OpenModelica の最適化（Ipopt）は L3-4 のページ（手元の記録）にある


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization_extra as dx

    return dx, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 制約の実務と混合整数: 実行不能・有効な制約・分枝限定

    ページ: [L2-9 制約の実務](../../book/deep-dive/optimization/l2-9-constraints.md)、[L2-12 混合整数最適化](../../book/deep-dive/optimization/l2-12-mixed-integer.md)。

    - 動かすもの: 直線の制約 x + y ≥ k の k、昼の最低温度、x の上限 cx、暖房の上限、制約の倍率 s と罰則の係数 μ、ブロック数・断熱 R・分枝の規則。
    - 見るもの: μ × 違反（実行不能なら増え続ける）、必要な最小の上限、推測・確認・修正の各回、余裕と乗数、緩和の下限と整数の最適、緩和を解いた回数。
    - 確かめること: 実行不能な問題でも罰則法は点を返す（違反の縮み方で見分ける）。余裕が小さい制約と乗数が大きい制約は別。緩和の解を四捨五入しても最適にならず、節点の数は条件で大きく動く。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _rows = dx.infeasible_rows(2.0)
    _t = "・".join(f"{r['mu'] * r['line']:.0f}" for r in _rows)
    _f = "・".join(f"{r['mu'] * r['feas']:.3f}" for r in _rows)
    mo.md(f"""
    ## スライド 1: 実行不能でも罰則法は点を返す

    単位円の内側で (x − 2)² + 2(y − 1)² を最小にする問題 P に、x + y ≥ 2 を足す。円の内側は x + y = √2 までなので解は無い。μ = 10〜1e5 での μ × 違反は、実行可能（円だけ）で {_f}（乗数 1.4533 に近づく）、実行不能で {_t}（μ に比例して増え続ける）。

    実行不能のときの点は、違反の二乗和を最小にした妥協点。罰則法の出力は、違反の大きさを見てから使う。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _c = [(t, dx.min_cap(t)) for t in (19.0, 20.0, 20.5, 21.0)]
    mo.md(f"""
    ## スライド 2: 解く前に最良の場合を計算する

    L3-4 の部屋は、暖房 q が増えると温度も増える。昼（8〜18 時）に T_min 以上に保てるかは、上限で一日中暖めたときの昼の最低温度で決まる。必要な上限は T_min = 19・20・20.5・21 ℃ で {"・".join(f"{c:.2f}" for _, c in _c)} kW。

    上限が 6 kW なら、「昼は 21 ℃ 以上」を厳しい制約にすると実行不能。最適化の前に 1 回の計算で分かる。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _w = {cx: dx.weak_row(cx) for cx in (0.8152, 0.8153)}
    mo.md(f"""
    ## スライド 3: 余裕が小さくても、乗数が 0 なら効いていない

    x ≤ cx の cx を、解の x = 0.81522 のまわりで動かす。cx = 0.8152 は乗数 {_w[0.8152]["lam"]:.6f}（解は x = {_w[0.8152]["x"]:.5f} まで動く）。cx = 0.8153 は余裕 {_w[0.8153]["slack"]:.1e} で乗数 {_w[0.8153]["lam"]:.6f}（外しても解は変わらない）。

    余裕の許容 1e-3 で判定すると 0.8153 も「有効」と読む。余裕と乗数の両方を見て、境界の近くは「弱く有効」と書く。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _r = dx.bnb(12)
    mo.md(f"""
    ## スライド 4: 四捨五入では最適にならない

    暖房を 0 か 6 kW の入切だけにし、24 時間を 12 ブロック（2 時間ごと）に分ける。連続に緩めた最小（下限）は {_r["root_bound"]:.2f}。緩和の解を 0.5 で丸めると {_r["rounded_cost"]:.1f}、最良のしきい値で丸めても {_r["heuristic_cost"]:.1f}。分枝限定法の最適は {_r["cost"]:.2f}（パターン {_r["pattern"]}）。

    緩和を解いた回数は {_r["nodes"]} 回で、全探索の 2^12 = {_r["leaves"]:,} 通りの約 {_r["leaves"] // _r["nodes"]} 分の 1。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    罰則法・有効集合法・分枝限定法の式と手順はページにある。ここでは繰り返さない。

    - ページ: [L2-9](../../book/deep-dive/optimization/l2-9-constraints.md)、[L2-12](../../book/deep-dive/optimization/l2-12-mixed-integer.md)
    - 計算: `src/Python/optimization/constraints.py`（`penalty_solution`、`guess_check_fix`、`room_active_set`、`minimum_cap`）、`mixedint.py`（`branch_and_bound`、`relax`、`brute_force`）。x + y ≥ k の直線は、ノートの部品が `constraints.constraints()` の直線の式の定数だけを替える
    - 数値の元: `data/optimization-extra-a/cons_*.csv`、`data/optimization-extra-b/mi_*.csv`

    手を動かす所は「対話」。乱数は使わない。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    kline = mo.ui.slider(steps=[0.5, 1.0, 1.3, 1.4, 1.5, 2.0, 2.5], value=2.0, label="直線の制約 x + y ≥ k の k（円の内側の x + y は √2 = 1.414 まで）", show_value=True)
    mo.vstack([
        mo.md("## 対話 1: 実行可能と実行不能の境目\n\nk が √2 を超えると解が無くなる。罰則の係数 μ を 10 倍ずつ上げたときの違反の縮み方で、実行可能か実行不能かを見分ける。"),
        kline,
    ])
    return (kline,)


@app.cell(hide_code=True)
def _(dx, kline, mo):
    import math as _math

    _rows = dx.infeasible_rows(kline.value)
    _lines = "\n        ".join(f"| {r['mu']:g} | {dx.sci(r['feas'])} | {r['mu'] * r['feas']:.3f} | {r['line']:.4f} | {r['mu'] * r['line']:.3f} |" for r in _rows)
    _grow = _rows[-1]["mu"] * _rows[-1]["line"] > 1.5 * _rows[-2]["mu"] * _rows[-2]["line"]
    mo.vstack([
        mo.md(f"""
        k = {kline.value:g}。√2 = {_math.sqrt(2):.3f} なので、解が{"ある（実行可能）" if kline.value < _math.sqrt(2) else "無い（実行不能）"}。

        | μ | 円だけ: 違反 | μ × 違反 | 円 + 直線: 最大の違反 | μ × 最大の違反 |
        | --- | --- | --- | --- | --- |
        {_lines}

        μ を 10 倍にしたとき、円 + 直線の μ × 違反は {"約 10 倍に増えた（μ に比例して増え続ける → 実行不能）" if _grow else "ほぼ一定（乗数に近づく → 実行可能）"}。
        """),
        mo.Html(dx.chart([{"name": "circle only", "x": [_math.log10(r["mu"]) for r in _rows], "y": [_math.log10(r["mu"] * r["feas"]) for r in _rows], "color": dx.BLUE},
                          {"name": "circle and line", "x": [_math.log10(r["mu"]) for r in _rows], "y": [_math.log10(r["mu"] * r["line"]) for r in _rows], "color": dx.RED, "dash": "7 4"}],
                         title="mu times the violation of the penalty method against mu", desc="log10 of mu times the largest violation against log10 of mu; a flat line is feasible, a rising line is infeasible.",
                         x_label="log10 of mu (-)", y_label="log10 of mu * violation (-)")),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    tmin = mo.ui.slider(18.0, 22.0, step=0.5, value=21.0, label="昼（8〜18 時）の最低温度 T_min（℃）", show_value=True)
    mo.vstack([
        mo.md("## 対話 2: 必要な最小の上限\n\n昼に T_min 以上を保つための暖房の上限（kW）を二分法で求める。L3-4 の上限は 6 kW。"),
        tmin,
    ])
    return (tmin,)


@app.cell(hide_code=True)
def _(dx, mo, tmin):
    _c = dx.min_cap(tmin.value)
    mo.md(f"""
    T_min = {tmin.value:g} ℃ に必要な上限は {"100 kW でも足りない" if _c is None else f"{_c:.2f} kW"}。上限 6 kW では、この制約は{"実行不能（最適化の前に分かる）" if _c is None or _c > 6.0 else "満たせる"}。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    cx = mo.ui.slider(steps=[0.6, 0.7, 0.8, 0.8152, 0.8153, 0.8162, 0.83, 0.9], value=0.7, label="x ≤ cx の cx（円の解は x = 0.81522）", show_value=True)
    slack_tol = mo.ui.dropdown(options={f"{t:.0e}": t for t in (1e-1, 1e-2, 1e-3, 1e-4, 1e-6)}, value="1e-03", label="余裕で「有効」と判定する許容")
    mo.vstack([
        mo.md("## 対話 3: 有効な制約を推測して直す\n\nP に円・x ≤ cx・y ≥ 0 を足し、「推測 → 解く → 違反を足す・負の乗数を外す」を回す。余裕の許容を変えると「有効」の判定が変わるが、乗数は変わらない。"),
        mo.hstack([cx, slack_tol], justify="start"),
    ])
    return cx, slack_tol


@app.cell(hide_code=True)
def _(cx, dx, mo, slack_tol):
    _rounds, _ok = dx.p_rounds(cx.value)
    _lines = "\n    ".join(
        f"| {i} | {' + '.join(dx.NAMES[n] for n in r['active']) or '（なし）'} | {r['x'][0]:.4f} | {r['x'][1]:.4f} | {', '.join(f'{dx.NAMES[n]} {v:.4f}' for n, v in r['lam'].items()) or '-'} | {r['violation']:.4f} |"
        for i, r in enumerate(_rounds))
    _w = dx.weak_row(cx.value)
    mo.md(f"""
    cx = {cx.value:g}（{"終了" if _ok else "12 回で終わらなかった"}）。

    | 回 | 推測した有効な制約 | x | y | 乗数 | 守れていない制約の最大の違反 |
    | --- | --- | --- | --- | --- | --- |
    {_lines}

    最後の x ≤ cx の余裕は {_w["slack"]:.1e}、乗数は {_w["lam"]:.6f}。余裕 ≤ {slack_tol.value:.0e} で判定すると**{"有効" if _w["slack"] <= slack_tol.value else "無効"}**、乗数 > 1e-6 で判定すると**{"有効" if _w["lam"] > 1e-6 else "無効"}**。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    cap = mo.ui.dropdown(options={f"{c:g} kW": c for c in dx.CAPS_ROOM}, value="6 kW", label="暖房の上限")
    mo.vstack([
        mo.md("## 対話 4: 部屋の 192 個の境界\n\nL3-4 の部屋（96 区間）で、0 ≤ q ≤ 上限の境界の有効な組を、推測・確認・修正で見つける。各回は連立 1 次方程式 1 回。上限を変えると、上限に張り付く区間の数と乗数の和（上限を少し上げたときの J の下がる割合）が変わる。"),
        cap,
    ])
    return (cap,)


@app.cell(hide_code=True)
def _(cap, dx, mo):
    _res = dx.room_rounds(cap.value)
    _lines = "\n        ".join(f"| {i} | {r['upper']} | {r['lower']} | {r['violation']:.2f} | {r['min_multiplier']:.4f} | {r['cost']:.4f} |" for i, r in enumerate(_res["rounds"]))
    mo.vstack([
        mo.md(f"""
        上限 {cap.value:g} kW。{len(_res["rounds"])} 回で{"終了" if _res["ok"] else "30 回では終わらなかった"}。この回数は、超過した区間をまとめて足し、負の乗数の区間をまとめて外した場合で、1 区間ずつにすると増える。上限に張り付く区間 {_res["upper"]}、下限（0）に張り付く区間 {_res["lower"]}、J = {_res["cost"]:.4f}、乗数の和 {_res["nu_sum"]:.3f}。

        | 回 | 上限に張り付く区間 | 下限に張り付く区間 | 最大の違反（kW） | 最も負の乗数 | J |
        | --- | --- | --- | --- | --- | --- |
        {_lines}
        """),
        mo.Html(dx.rounds_chart(_res)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mu = mo.ui.dropdown(options={f"{m:g}": m for m in (10.0, 100.0, 1000.0, 1e5)}, value="100", label="罰則の係数 μ")
    scale = mo.ui.dropdown(options={f"{s:g}": s for s in (0.1, 1.0, 10.0, 1000.0)}, value="1", label="円の制約を何倍にするか s")
    mo.vstack([
        mo.md("## 対話 5: 制約の単位\n\n円の制約 g を s 倍にして罰則法を解き、元の単位の違反を見る。同じ μ でも、単位だけで違反が桁で変わる。"),
        mo.hstack([mu, scale], justify="start"),
    ])
    return mu, scale


@app.cell(hide_code=True)
def _(dx, mo, mu, scale):
    _r = dx.scale_row(mu.value, scale.value)
    mo.md(f"""
    μ = {mu.value:g}、s = {scale.value:g}: 元の単位の違反 {dx.sci(_r["violation"], 3)}。式 λ / (μ s²) は {dx.sci(_r["formula"], 3)}（比 {_r["violation"] / _r["formula"]:.2f}）。

    違反が大きい（s = 0.1 など）と、式の前提の線形の近似が外れ、比が 1 から離れる。制約は典型の大きさが 1 になるよう正規化し、許容を何の単位で決めたかを記録する。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    nb = mo.ui.dropdown(options={str(n): n for n in dx.NB_OPTIONS}, value="12", label="ブロック数（24 時間をいくつに分けるか）")
    res_r = mo.ui.dropdown(options={f"{r:g}": r for r in dx.RESISTANCES_MIP}, value="3", label="断熱 R（K/kW）")
    rule = mo.ui.dropdown(options={"0.5 に近い変数": "most-fractional", "番号の若い変数": "first"}, value="0.5 に近い変数", label="分枝する変数")
    order = mo.ui.dropdown(options={"深さ優先": "depth", "下限の小さい順": "best"}, value="深さ優先", label="節点を調べる順")
    inc = mo.ui.checkbox(value=True, label="緩和の解をしきい値で丸めた値から始める")
    mo.vstack([
        mo.md("## 対話 6: 分枝限定法\n\nヒーターを 0 か 6 kW に決める。緩和（0 ≤ z ≤ 1）を解いた回数（節点）を、条件ごとに数える。最適値は同じでも、節点は条件で大きく動く。"),
        mo.hstack([nb, res_r, rule, order, inc], justify="start"),
    ])
    return inc, nb, order, res_r, rule


@app.cell(hide_code=True)
def _(dx, inc, mo, nb, order, res_r, rule):
    _r = dx.bnb(nb.value, res_r.value, rule.value, order.value, inc.value)
    _other = dx.bnb(nb.value, res_r.value, rule.value, order.value, not inc.value)
    _brute = f"{dx.brute(nb.value, res_r.value):.4f}（全探索の最小。{'一致' if abs(dx.brute(nb.value, res_r.value) - _r['cost']) < 1e-9 else '不一致'}）" if nb.value <= 12 else "16 ブロックの全探索は数秒かかるので、ここでは行わない"
    mo.vstack([
        mo.md(f"""
        ブロック {nb.value}（全探索なら 2^{nb.value} = {_r["leaves"]:,} 通り）、R = {res_r.value:g} K/kW。

        | 緩和を解いた回数 | 緩和の下限 | 整数の最適 | 0.5 で丸めた値 | 最良のしきい値で丸めた値 | 止めたブロック | パターン（1 = つける） |
        | --- | --- | --- | --- | --- | --- | --- |
        | {_r["nodes"]} | {_r["root_bound"]:.2f} | {_r["cost"]:.2f} | {_r["rounded_cost"]:.1f} | {_r["heuristic_cost"]:.1f} | {_r["off"]} | {_r["pattern"]} |

        全探索との照合: {_brute}。

        最初の上界に、緩和の解を丸めた値を{"使った" if inc.value else "使わなかった"}: 緩和を解いた回数 {_r["nodes"]}。{"使わなかった" if inc.value else "使った"}設定では {_other["nodes"]}。{"回数が減らない組もある（同じ最適値）。" if _other["nodes"] == _r["nodes"] else ""}
        """),
        mo.Html(dx.mip_chart(_r)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    run24 = mo.ui.run_button(label="24 ブロックを解く（3 秒ほど）")
    mo.vstack([mo.md("### 24 ブロック（全探索なら 16,777,216 通り）\n\nページの表の最後の行。重いので、ボタンを押したときだけ計算する。"), run24])
    return (run24,)


@app.cell(hide_code=True)
def _(dx, mo, run24):
    mo.stop(not run24.value, mo.md("ボタンを押すと表示します。"))
    _r = dx.bnb(24)
    mo.md(f"""
    24 ブロック: 緩和を解いた回数 {_r["nodes"]}、緩和の下限 {_r["root_bound"]:.2f}、整数の最適 {_r["cost"]:.2f}。全探索の {_r["leaves"]:,} 通りの約 {_r["leaves"] // _r["nodes"]:,} 分の 1。全探索はしていない。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    # ページの CSV との照合（既定の値。乱数は使わない）
    _n1, _b1 = dx.check_constraints()
    _n2, _b2 = dx.check_mixed()
    mo.md(f"""
    ## ページの数字との照合

    - `cons_*.csv`（実行不能・最小の上限・推測の回・余裕と乗数・倍率・上限ごとの部屋）の {_n1} 行: 一致しない行 {len(_b1)} 件（0 なら全行が一致）。
    - `mi_*.csv`（ブロック数 6〜16・分枝の規則・断熱・パターン。24 ブロックは重いので除く）の {_n2} 行: 一致しない行 {len(_b2)} 件。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験（L2-2 の問題 P と L3-4 の部屋の離散化）で、実行できる Modelica のモデルは無い。商用・公開のソルバー（HiGHS・Gurobi など）と、Ipopt・SLSQP の許容の挙動は、ページも実行していない（未実行）。ここにはボタン（`.mo` の実行）も記録済みの値の表も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - KKT 条件・罰則法・障壁法: [L2-2](../../book/deep-dive/optimization/l2-2-kkt-sqp-interior-point.md)（ノート `dd_optimization_constrained.py`）
    - 不確かさのもとでの上限の選び方: [L2-11](../../book/deep-dive/optimization/l2-11-uncertain-opt.md)（ノート `dd_optimization_robust.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
