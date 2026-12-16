import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/pareto.py。NSGA-II は既存の CSV を読むだけ）で、実行できる Modelica のモデルは無い。OpenModelica は動かさない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization as dd

    return dd, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 多目的: 重み λ で選ばれる設計と、重みでは取れない点

    ページ: [L1-7 重み付き和とパレート前線](../../book/deep-dive/optimization/l1-7-pareto-front.md)、[L2-8 多目的最適化（NSGA-II）](../../book/deep-dive/optimization/l2-8-nsga2.md)。

    - 動かすもの: 重み λ、逸脱の数え方（二乗逸脱・逸脱の和）、制約の上限 ε、罰則の重み μ、NSGA-II の前線の重ね書き。
    - 見るもの: 17 設計の費用と逸脱の散布、λ で選ばれる設計、前線の上にあるのに重みでは選ばれない点、失敗した実行の返し方による探索の違い。
    - 確かめること: λ を動かすと選ばれる設計が切り替わる。前線の点の一部は、どんな λ でも選ばれない。ε 制約はその点を選べる。失敗した実行に何を返すかで、探索の結果が変わる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _d = dd.designs()
    _front, _hull = dd.pareto_sets("dev")
    _ffront, _fhull = dd.pareto_sets("sq")
    mo.md(f"""
    ## スライド 1: 17 の設計

    36 章の 3 つの制御（PID・ヒステリシス・1 ステップ MPC）と、MPC の電力の重み w を {len(_d) - 3} 通りに変えた設計、計 {len(_d)} 通りを、費用（円）と逸脱で並べる。逸脱の数え方が二乗逸脱 S2 のとき、前線は {len(_ffront)} 点、重みで選べる頂点は {len(_fhull)} 点。逸脱の和 |e| のとき、前線は {len(_front)} 点で、重みで選べるのは {len(_hull)} 点。

    非支配（前線）の点でも、重み付き和が選べない点がある。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _p = dd.pa
    _pts = [(x, y) for _, x, y in _p.TOY]
    _lams = [10 ** (k / 10) for k in range(-20, 21)]
    _chosen = sorted(set(dd.toy_choices(_lams)))
    mo.md(f"""
    ## スライド 2: 玩具の 3 点

    A = (1, 9)、B = (5, 6)、C = (9, 1)。B は A と C を結ぶ線の上側にある。λ を 0.01 から 100 まで 41 通り動かして `x + λy` を最小にする点は、{"、".join(_chosen)} だけで、B は一度も選ばれない。

    B は A にも C にも支配されない（前線の点）。凹の形の前線は、重み付き和では取れない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _r = dd.pa.epsilon_choice(dd.points("dev"), dd.pa.LIMIT)
    _d = dd.designs()[_r]
    _front, _hull = dd.pareto_sets("dev")
    mo.md(f"""
    ## スライド 3: ε 制約

    「逸脱の和が {dd.pa.LIMIT:g} K h 以下」という制約をつけて費用を最小にする（ε 制約）と、{_d["name"]}（費用 {_d["cost"]:.1f} 円、逸脱 {_d["dev"]:.2f} K h）が選ばれる。この設計は重み付き和の頂点{"である" if _r in _hull else "ではない（どんな λ でも選ばれない）"}。

    制約は、凹の前線の点も選べる。ただし、上限の値は設計者が決める。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _f = dd.failure_rows()
    mo.md(f"""
    ## スライド 4: 失敗した実行に何を返すか

    重み w を探す Nelder–Mead で、探索が w < 0 に出ると実行が失敗する（モデルが拒む）。失敗に何も返さない（例外のまま）と、探索は {_f["exception"]["evals"]} 回目の評価で止まる。`nan` を返すと {_f["nan"]["evals"]} 回で w = {_f["nan"]["w"]:.4f} に着く。`0` を返すと w = {_f["zero"]["w"]:.2f} に逃げ（失敗 {_f["zero"]["failed"]} 回）、`1e9` を返すと w = {_f["large"]["w"]:.4f} に着く。

    失敗の値は、目的関数の一部。`0` は「最良」と読まれる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    支配の定義・凸包・ε 制約・NSGA-II の手順はページにある。ここでは繰り返さない。

    - ページ: [L1-7](../../book/deep-dive/optimization/l1-7-pareto-front.md)、[L2-8](../../book/deep-dive/optimization/l2-8-nsga2.md)
    - 計算: `src/Python/optimization/pareto.py`（`designs`、`pareto_front`、`supported`、`breakpoints`、`weighted_choice`、`epsilon_choice`、`penalty_choice`、`search_with_failures`）
    - 数値の元: `data/optimization/pareto_designs.csv`、`pareto_lambda.csv`、`pareto_penalty.csv`、`pareto_failure.csv`、`data/optimization-l2c/nsga_front_seed0.csv`（読むだけ）

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    kind = mo.ui.dropdown(options=dd.PENALTY_KINDS, value="逸脱 |e|（K h）", label="逸脱の数え方")
    lam = mo.ui.slider(-3.0, 3.0, step=0.25, value=0.0, label="重み λ = 10^(指数)（費用 + λ × 逸脱）", show_value=True, full_width=True)
    limit = mo.ui.slider(15.0, 235.0, step=5.0, value=95.0, label="ε 制約の上限（逸脱 ≤ 上限、K h または K²h）", show_value=True, full_width=True)
    mu = mo.ui.dropdown(options={f"{m:g}": m for m in dd.fo.PENALTY_MUS}, value="0.1", label="罰則の重み μ（逸脱が上限を超えた分の二乗に掛ける）")
    nsga = mo.ui.checkbox(value=True, label="NSGA-II の前線（CSV）を重ねる")
    mo.vstack([
        mo.md("## 対話 1: λ・ε・μ を動かす\n\nページの表は、二乗逸脱では λ = 0・1・3・10・100・1000、逸脱の和では ε = 95 と μ = 0.01〜10。二乗逸脱を選ぶと、ε の上限は K²h の値として読む（既定の 95 は逸脱の和の例の値）。"),
        mo.hstack([kind, nsga], justify="start"),
        lam,
        limit,
        mu,
    ])
    return kind, lam, limit, mu, nsga


@app.cell(hide_code=True)
def _(dd, kind, lam, limit, mo, mu, nsga):
    _k = kind.value
    _pts = dd.points(_k)
    _d = dd.designs()
    _front, _hull = dd.pareto_sets(_k)
    _l = 10.0 ** lam.value
    _i = dd.pa.weighted_choice(_pts, _l)
    _e = dd.pa.epsilon_choice(_pts, limit.value)
    _p = dd.pa.penalty_choice(_pts, limit.value, mu.value)
    _bp = dd.pa.breakpoints(_pts, _hull)
    _edges = [0.0] + _bp + [float("inf")]
    _hl = "\n        ".join(f"| {_edges[j]:.3g} 〜 {_edges[j + 1]:.3g} | {_d[i]['name']} | {_pts[i][0]:.1f} | {_pts[i][1]:.2f} |" for j, i in enumerate(_hull))
    _marks = [(_i, f"lambda {_d[_i]['name']}")] + ([(_e, f"epsilon {_d[_e]['name']}")] if _e is not None else []) + [(_p, f"penalty {_d[_p]['name']}")]
    _eps_text = "上限を満たす設計が無い" if _e is None else f"{_d[_e]['name']}（費用 {_pts[_e][0]:.1f}、逸脱 {_pts[_e][1]:.2f}）{'。重み付き和の頂点' if _e in _hull else '。**重み付き和の頂点ではない**'}"
    _over = max(0.0, _pts[_p][1] - limit.value)
    mo.vstack([
        mo.md(f"""
        λ = {_l:.3g} のとき、重み付き和が選ぶのは **{_d[_i]["name"]}**（費用 {_pts[_i][0]:.1f} 円、逸脱 {_pts[_i][1]:.2f}）。

        ε = {limit.value:g} の制約つきで費用最小: {_eps_text}。

        罰則（μ = {mu.value:g}）で選ばれるのは {_d[_p]["name"]}（費用 {_pts[_p][0]:.1f}、逸脱 {_pts[_p][1]:.2f}、上限超過 {_over:.2f}）。μ が小さいと、制約を破ったほうが得になる。

        ### 重み付き和が選ぶ頂点（{len(_hull)} 点）と、選ばれる λ の範囲

        | λ の範囲 | 設計 | 費用 円 | 逸脱 |
        | --- | --- | --- | --- |
        {_hl}

        前線は {len(_front)} 点で、重みで選べない前線の点は {len(_front) - len(_hull)} 点。
        """),
        mo.Html(dd.pareto_chart(_k, _marks, dd.nsga_front() if (nsga.value and _k == "dev") else None)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    # ページの CSV との照合（既定の値。pareto.py は random を使わない）
    _d = dd.designs()
    _csv = dd.csv_rows("optimization/pareto_designs.csv")
    _bad = [c["design"] for c, r in zip(_csv, _d) if (c["cost_yen"], c["sq_deviation_k2h"], c["deviation_kh"]) != (f"{r['cost']:.2f}", f"{r['sq']:.3f}", f"{r['dev']:.3f}")]
    _front_sq, _hull_sq = dd.pareto_sets("sq")
    _front_dev, _hull_dev = dd.pareto_sets("dev")
    _flags = [(int(i in _front_sq), int(i in _hull_sq), int(i in _front_dev), int(i in _hull_dev)) for i in range(len(_d))]
    _bad_flag = [c["design"] for c, f in zip(_csv, _flags) if (int(c["front_sq"]), int(c["weighted_sq"]), int(c["front_dev"]), int(c["weighted_dev"])) != f]
    _lam = [c for c in dd.csv_rows("optimization/pareto_lambda.csv") if c["penalty"] == "sq"]
    _bad_lam = [c["lambda"] for c in _lam if _d[dd.pa.weighted_choice(dd.points("sq"), float(c["lambda"]))]["name"] != c["chosen_design"]]
    _pen = dd.csv_rows("optimization/pareto_penalty.csv")
    _bad_pen = [c["mu"] for c in _pen if _d[dd.pa.penalty_choice(dd.points("dev"), dd.pa.LIMIT, float(c["mu"]))]["name"] != c["chosen_design"]]
    _fail = dd.failure_rows()
    _bad_fail = [c["strategy"] for c in dd.csv_rows("optimization/pareto_failure.csv")
                 if (c["status"], c["evaluations"], c["failed_runs"]) != (_fail[c["strategy"]]["status"], str(_fail[c["strategy"]]["evals"]), str(_fail[c["strategy"]]["failed"]))]
    mo.md(f"""
    ## ページの数字との照合

    - `pareto_designs.csv`（{len(_csv)} 設計の費用・逸脱）: 一致しない行 {len(_bad)} 件。前線と頂点の印: 一致しない行 {len(_bad_flag)} 件。
    - `pareto_lambda.csv`（二乗逸脱の λ {len(_lam)} 通り）: 選ぶ設計が違う行 {len(_bad_lam)} 件。`pareto_penalty.csv`（μ {len(_pen)} 通り）: {len(_bad_pen)} 件。
    - `pareto_failure.csv`（失敗の返し方 {len(_fail)} 通り）: 状態・評価回数・失敗回数が違う行 {len(_bad_fail)} 件。
    - NSGA-II の前線 {len(dd.nsga_front())} 点は、`nsga_front_seed0.csv` を読んで重ねただけ（再計算していない。種 142 の 1 回の結果で、L2-8 の表は 16 個の種の中央値）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験（36 章の部屋）で、実行できる Modelica のモデルは無い。NSGA-II は再計算せず、既存の CSV を読む。ここにはボタン（`.mo` の実行）も記録済みの値も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 予測区間を伸ばす MPC: [L1-9](../../book/deep-dive/optimization/l1-9-multistep-mpc.md)（ノート `dd_optimization_mpc.py`）
    - 探索法: [L1-4](../../book/deep-dive/optimization/l1-4-search-methods.md)（ノート `dd_optimization_search.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
