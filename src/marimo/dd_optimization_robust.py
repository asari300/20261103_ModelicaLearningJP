import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/robust.py と mpcday.py）で、実行できる Modelica のモデルは無い


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization_extra as dx

    return dx, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 不確かさのもとでの最適化: 暖房の上限を、断熱の不確かさのもとで選ぶ

    ページ: [L2-11 不確かさのもとでの最適化](../../book/deep-dive/optimization/l2-11-uncertain-opt.md)。

    - 動かすもの: 設計用の標本の数と種、断熱 R（既知の場合）、設計用の標本の取り直し（ボタン）。
    - 見るもの: 4 つの決め方（公称・標本平均・最悪・確率制約）が選ぶ上限と、別の 2000 通りの R で評価した平均費用・95 % 点・最悪・基準を守る率。
    - 確かめること: 平均費用はほとんど差が無く、違いは悪い側の端に出る。設計用の標本を取り直すと、基準を守る率は散る（標本平均は 63〜79 %）。表の 1 組の結果を、一般の結論にしない。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _r = {x["rule"]: x for x in dx.rule_rows(20, dx.rb.SEED)}
    mo.md(f"""
    ## スライド 1: 4 つの決め方

    決める量は暖房の上限（kW）。費用は 100 × 上限 + 30 E + 3 S2（円 / 日）、断熱 R は 2〜4 K/kW の一様分布（公称 3）。設計用の標本は 20 通り（種 {dx.rb.SEED}）、評価は別の 2000 通り。

    | 決め方 | 上限（kW） | 平均費用（円） | 基準を守る率 |
    | --- | --- | --- | --- |
    | 公称の R = 3 だけ | {_r["nominal"]["cap"]:g} | {_r["nominal"]["mean"]:.0f} | {_r["nominal"]["within"] * 100:.0f} % |
    | 標本平均 | {_r["mean"]["cap"]:g} | {_r["mean"]["mean"]:.0f} | {_r["mean"]["within"] * 100:.0f} % |
    | 最悪の場合 | {_r["worst"]["cap"]:g} | {_r["worst"]["mean"]:.0f} | {_r["worst"]["within"] * 100:.0f} % |
    | 確率制約（90 %） | {_r["chance"]["cap"]:g} | {_r["chance"]["mean"]:.0f} | {_r["chance"]["within"] * 100:.0f} % |
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _b = {r: dx.best_for_r(r) for r in (2.0, 3.0, 4.0)}
    mo.md(f"""
    ## スライド 2: R が分かれば最良の上限は大きく違う

    R が分かっているときの最良の上限は、R = 2・3・4 K/kW で {_b[2.0][0]:g}・{_b[3.0][0]:g}・{_b[4.0][0]:g} kW（費用 {_b[2.0][1]:.0f}・{_b[3.0][1]:.0f}・{_b[4.0][1]:.0f} 円）。R が不確かなときは 1 つの上限を決めなければならない。

    公称の 3 だけで決めた 5 kW は、R が小さい（断熱が悪い）日に基準を守れない。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _r = {x["rule"]: x for x in dx.rule_rows(20, dx.rb.SEED)}
    mo.md(f"""
    ## スライド 3: 平均では差が見えない

    平均費用は、公称だけ {_r["nominal"]["mean"]:.0f} 円と標本平均 {_r["mean"]["mean"]:.0f} 円でほとんど差が無い。違いは悪い側の端に出る。95 % 点は {_r["nominal"]["p95"]:.0f}（公称）・{_r["mean"]["p95"]:.0f}（標本平均）・{_r["worst"]["p95"]:.0f}（最悪）円。

    どの決め方が良いかは、平均を重く見るか、悪い日の損を重く見るかで決まる、設計者の選択。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 4: 表は設計用の標本 1 組の結果

    設計用の標本の取り直しで、基準を守る率は散る。下の対話 1 で種を変え、ボタンで 30 組を取り直して確かめる。ページは、30 組で標本平均の守る率が中央値 69 %（63〜79 %）、確率制約が 87 %（74〜98 %）で目標の 90 % を満たしたのは 30 組中 14 組と書いている。

    標本を増やすと設計は安定する（上限の揺れは小さくなる）が、この表ではそこまで測っていない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    標本平均近似・最悪の場合・確率制約の定義はページにある。ここでは繰り返さない。

    - ページ: [L2-11](../../book/deep-dive/optimization/l2-11-uncertain-opt.md)
    - 計算: `src/Python/optimization/robust.py`（`scenarios`、`choose`、`evaluate`、`day`）。基準は偏差の二乗の積分 S2 ≤ 80 K²h
    - 数値の元: `data/optimization-extra-a/rob_rules.csv`、`rob_by_r.csv`

    手を動かす所は「対話」。乱数は `random()` だけ（設計用の標本は種 157、試験の標本は種 158）。標本の数別の表（`rob_sample_size.csv`）は計算が重い（約 10 秒以上）のでノートでは動かさない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    n_design = mo.ui.dropdown(options={str(n): n for n in (5, 10, 20, 40, 100)}, value="20", label="設計用の標本の数（R の通り数）")
    seed = mo.ui.number(0, 100000, step=1, value=157, label="設計用の標本の種（ページは 157）")
    mo.vstack([
        mo.md("## 対話 1: 標本の数と種を変える\n\n設計用の標本で 4 つの決め方の上限を選び、別の 2000 通りの R（種 158）で評価する。種を変えると、選ぶ上限と基準を守る率が動く。"),
        mo.hstack([n_design, seed], justify="start"),
    ])
    return n_design, seed


@app.cell(hide_code=True)
def _(dx, mo, n_design, seed):
    _rows = dx.rule_rows(n_design.value, int(seed.value))
    _fmt = lambda r: "- | - | - | - | -（基準を守る上限が無い）" if r["cap"] is None else f"{r['cap']:g} | {r['mean']:.0f} | {r['p95']:.0f} | {r['worst']:.0f} | {r['within'] * 100:.0f} %"
    _lines = "\n    ".join(f"| {dx.RULE_JP[r['rule']]} | {_fmt(r)} |" for r in _rows)
    _seeds = [int(seed.value) + k for k in range(6)]
    _alt = {s: {r["rule"]: r for r in dx.rule_rows(n_design.value, s)} for s in _seeds}
    _share = lambda r: "-" if r["cap"] is None else f"{r['within'] * 100:.0f} %"
    _slines = "\n    ".join(f"| {s} | {_alt[s]['mean']['cap']:g} | {_share(_alt[s]['mean'])} | {'-' if _alt[s]['chance']['cap'] is None else format(_alt[s]['chance']['cap'], 'g')} | {_share(_alt[s]['chance'])} |" for s in _seeds)
    mo.md(f"""
    設計用の標本 {n_design.value} 通り（種 {int(seed.value)}）。

    | 決め方 | 上限（kW） | 平均費用（円） | 95 % 点（円） | 最悪（円） | 基準を守る率 |
    | --- | --- | --- | --- | --- | --- |
    {_lines}

    ### 種を 6 通り変える（{_seeds[0]}〜{_seeds[-1]}）

    | 種 | 標本平均の上限（kW） | 基準を守る率 | 確率制約の上限（kW） | 基準を守る率 |
    | --- | --- | --- | --- | --- |
    {_slines}

    確率制約は、設計用の標本の 9 割が基準を守るように選んでも、試験の標本では 9 割を下回ることがある。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    r_known = mo.ui.slider(2.0, 4.0, step=0.5, value=3.0, label="断熱 R（K/kW。事前に分かっているとする）", show_value=True)
    mo.vstack([
        mo.md("## 対話 2: R が事前に分かるなら\n\nR を知ってから上限を選ぶと、費用はどれだけ下がるか。R を知らずに標本平均で選んだ上限（種 157・20 通り）で運用したときと比べる。"),
        r_known,
    ])
    return (r_known,)


@app.cell(hide_code=True)
def _(dx, mo, r_known):
    _cap, _cost = dx.best_for_r(r_known.value)
    _saa = {x["rule"]: x for x in dx.rule_rows(20, dx.rb.SEED)}["mean"]["cap"]
    _with = dx.rb.day(_saa, r_known.value)[0]
    mo.md(f"""
    R = {r_known.value:g} K/kW の最良の上限は {_cap:g} kW（費用 {_cost:.0f} 円）。標本平均で選んだ上限 {_saa:g} kW のままだと {_with:.0f} 円（差 {_with - _cost:+.0f} 円）。

    この差が、R を事前に知る価値の目安。R が分かってから運転を変える仕組み（MPC の解き直し、2 段階の確率計画）は、ページが扱っていない別の枠組み。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    run30 = mo.ui.run_button(label="設計用の標本を 30 組取り直す（2〜3 秒）")
    mo.vstack([
        mo.md("## 対話 3: 30 組の取り直し\n\n設計用の標本 20 通りを、種 157 + 7000 から 1 つずつ変えた 30 組で取り直し、3 つの決め方の「基準を守る率」を集める（ページの段落と同じ）。"),
        run30,
    ])
    return (run30,)


@app.cell(hide_code=True)
def _(dx, mo, run30):
    mo.stop(not run30.value, mo.md("ボタンを押すと表示します。"))
    import statistics as _st

    _s = dx.redraw_study(20, 30)
    _lines = "\n    ".join(f"| {dx.RULE_JP[k]} | {_st.median(v) * 100:.0f} % | {min(v) * 100:.0f}〜{max(v) * 100:.0f} % | {sum(x >= 0.9 for x in v)} / {len(v)} |" for k, v in _s.items())
    mo.md(f"""
    | 決め方 | 基準を守る率の中央値 | 範囲 | 率が 90 % 以上だった組 |
    | --- | --- | --- | --- |
    {_lines}

    表の 1 組（種 157）の率は、この散らばりの中の 1 点。設計用の標本 20 通りでの 90 % は、試験での 90 % を保証しない。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    # ページの CSV との照合（既定の値。乱数は random() だけで、版によらない）
    _n, _bad = dx.check_robust()
    mo.md(f"""
    ## ページの数字との照合

    - `rob_rules.csv`（4 つの決め方）と `rob_by_r.csv`（R = 2・3・4）の {_n} 行: 一致しない行 {len(_bad)} 件（0 なら全行が一致）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験（36 章の 1 ステップ MPC の一日）で、実行できる Modelica のモデルは無い。不確かさの分布（一様）は仮定。ここにはボタン（`.mo` の実行）も記録済みの値の表も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 制約と実行可能性: [L2-9](../../book/deep-dive/optimization/l2-9-constraints.md)（ノート `dd_optimization_feasible_integer.py`）
    - モンテカルロ法と標本の数: [L1-8](../../book/deep-dive/optimization/l1-8-monte-carlo.md)
    - 重みと逸脱の罰則: [L1-7](../../book/deep-dive/optimization/l1-7-pareto-front.md)（ノート `dd_optimization_pareto.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
