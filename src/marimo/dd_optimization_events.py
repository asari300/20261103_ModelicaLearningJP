import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/eventnoise.py と autodiff.py）で、実行できる Modelica のモデルは無い。OpenModelica の前進感度（IDA）の実行は L1-15・L3-3 のページ（手元の omc 1.27.2 の記録）にあり、このノートでは動かさない。FMU は実行していない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization_extra as dx

    return dx, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # イベントのある目的関数と自動微分: 階段・差分の幅・経路の微分

    ページ: [L1-15 イベントのある目的関数と階層モデルの感度](../../book/deep-dive/optimization/l1-15-noise-events.md)、[L3-11 自動微分と FMI 3.0](../../book/deep-dive/optimization/l3-11-ad-fmi3.md)。

    - 動かすもの: 刻みの幅、切り替えの判定の方法、閾値 p、差分の幅 h、勾配降下の始点、パラメータの数 N。
    - 見るもの: J(p) の形、勾配が 0 になる点の割合、差分と自動微分の勾配、降下の終点、自動微分と中心差分の勾配の誤差。
    - 確かめること: 刻みの終わりで判定すると J は階段になり、差分の勾配が 0 になって勾配降下が動かず止まる。h を縮めても階段の差分は収束しない。自動微分は実行した経路の微分で、判定が p に依存しない経路では 0 を返す。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _a, _b, _c = (dx.staircase_row(0.25, "step end"), dx.staircase_row(0.05, "step end"), dx.staircase_row(0.25, "located"))
    mo.md(f"""
    ## スライド 1: 刻みの終わりで判定すると、階段になる

    サーモスタット（下限 p、上限 p + 1 K）の部屋の 1 日の費用 J を、p = 19.5〜20.5 ℃ の 401 点で計算する。刻み 0.25 時間で刻みの終わりに判定すると、隣と 1 円を超えて違う点が {_a["big"]} 個、幅 0.001 の中心差分が 0 の点が {_a["zero"] * 100:.0f} %。11 通りの始点からの勾配降下は {_a["stopped"]} 本が 2 反復以内に動かず止まる。

    刻みを 0.05 時間に細かくしても、段差が増えて小さくなるだけ（{_b["big"]} 個、0 の点 {_b["zero"] * 100:.0f} %）。切り替えの時刻を求めると段差は {_c["big"]} 個になるが、切り替えの回数が変わる所の段差は刻みに関係なく残る。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _v = [dx.fd_at(19.6, 0.25, "step end", h) for h in (1e-1, 1e-2, 1e-3, 1e-4)]
    _w = [dx.fd_at(19.6, 0.25, "located", h) for h in (1e-1, 1e-2, 1e-3, 1e-4)]
    mo.md(f"""
    ## スライド 2: 差分の幅 h を縮めても、階段は収束しない

    p = 19.6 の中心差分。刻みの終わりで判定（0.25 h）は h = 0.1・0.01・0.001・0.0001 で {"・".join(f"{x:.1f}" for x in _v)}。段差をまたぐかどうかで -206.6 から 0.0 へ動く。切り替えの時刻を求める方法は {"・".join(f"{x:.1f}" for x in _w)} と、-54.9 に落ち着く。

    勾配が 0 でも、最小とは限らない。滑らかにしても、段差は越えられない。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _p = (19.6, 20.0, 20.3)
    _ad = [dx.ad_at(p, 0.25, "located") for p in _p]
    _fd = [dx.fd_at(p, 0.25, "located", 1e-4) for p in _p]
    _st = [dx.ad_at(p, 0.25, "step end") for p in _p]
    mo.md(f"""
    ## スライド 3: 自動微分は実行した経路を微分する

    p = 19.6・20・20.3 で、切り替えの時刻を求める方法の自動微分は {"・".join(f"{x:.2f}" for x in _ad)}、中心差分（h = 1e-4）は {"・".join(f"{x:.2f}" for x in _fd)} で合う。刻みの終わりで判定する方法は、判定が p に依存しない経路なので {"・".join(f"{x:.0f}" for x in _st)}（0）を返す。

    自動微分に差分の幅 h は無いが、イベントの時刻の動きは拾わない。OpenModelica の IDA の前進感度は、切り替えのたびに感度を 0 に戻す（ページに、手元の実行とソースの記述）。ここでは動かしていない。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    mo.md(f"""
    ## スライド 4: 差分は h で崩れ、自動微分は崩れない

    N = 8 個の入力の部屋の勾配を、随伴法を基準に比べる。前向き自動微分（8 回の実行）の最大の相対差は {dx.ad_gap(8):.1e}。中心差分は h = 1e-1 で {dx.fd_gap(8, 1e-1):.1e}、h = 1e-5 で {dx.fd_gap(8, 1e-5):.1e}、h = 1e-13 で {dx.fd_gap(8, 1e-13):.1e}。

    目的関数が 2 次式なので、打ち切り誤差は 0 に近く、h を縮めるほど丸め誤差が増える。普通の非線形な問題では、打ち切りと丸めが釣り合う最適な h がある。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    切り替えの判定・二重数の式はページにある。ここでは繰り返さない。

    - ページ: [L1-15](../../book/deep-dive/optimization/l1-15-noise-events.md)、[L3-11](../../book/deep-dive/optimization/l3-11-ad-fmi3.md)
    - 計算: `src/Python/optimization/eventnoise.py`（`day`、`sweep`、`central_difference`、`gradient_descent`）、`autodiff.py`（`Dual`、`thermostat_gradient`、`room_gradient`）、`adjoint.py`（`Room`）
    - 数値の元: `data/optimization-extra-b/ev_staircase.csv`、`ev_fd.csv`、`ev_ad.csv`、`ad_fd_error.csv`、`ad_summary.csv`

    手を動かす所は「対話」。乱数は使わない（始点は固定の格子）。OpenModelica の階層モデルの感度と IDA のイベントをまたぐ感度は、手元の omc の実行の記録（ページ）で、このノートは再実行しない。FMI 3.0 の随伴微分と `tunable` の FMU の実行は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    dt = mo.ui.dropdown(options={f"{d:g} 時間": d for d in dx.DTS}, value="0.25 時間", label="刻み")
    detect = mo.ui.dropdown(options=dx.DETECTS, value="刻みの終わりで判定", label="切り替えの判定")
    hh = mo.ui.dropdown(options={f"{h:g}": h for h in (1e-1, 1e-2, 1e-3, 1e-4, 1e-5)}, value="0.001", label="差分の幅 h（勾配 0 の割合を数えるとき）")
    mo.vstack([
        mo.md("## 対話 1: J(p) の形\n\np を 19.5〜20.5 ℃ の 401 点に並べる。刻みと判定を変えて、階段の細かさ・段差の数・勾配が 0 の点の割合を見る。"),
        mo.hstack([dt, detect, hh], justify="start"),
    ])
    return detect, dt, hh


@app.cell(hide_code=True)
def _(detect, dt, dx, hh, mo):
    _r = dx.staircase_row(dt.value, detect.value)
    _j = _r["jumps"]
    mo.vstack([
        mo.md(f"""
        刻み {dt.value:g} 時間、{"刻みの終わりで判定" if detect.value == "step end" else "切り替えの時刻を求める"}。

        | 異なる J の値の数（401 点） | 隣と 1 円を超えて違う数 | 最大の段差（円） | J の最小（円） | 勾配が 0 の点の割合（h = {hh.value:g}、41 点） | 11 本の降下のうち 2 反復以内に止まった数 |
        | --- | --- | --- | --- | --- | --- |
        | {_j["distinct"]} | {_r["big"]} | {_j["largest_change"]:.1f} | {_r["min_j"]:.1f} | {dx.zero_share(dt.value, detect.value, hh.value) * 100:.0f} % | {_r["stopped"]} / {_r["n"]} |
        """),
        mo.Html(dx.stair_chart(dt.value, detect.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    pval = mo.ui.slider(19.5, 20.5, step=0.05, value=19.6, label="閾値 p（℃）", show_value=True)
    hfd = mo.ui.dropdown(options={f"{h:g}": h for h in (1e-1, 1e-2, 1e-3, 1e-4, 1e-5)}, value="0.0001", label="中心差分の幅 h")
    mo.vstack([
        mo.md("## 対話 2: 1 点での勾配\n\n選んだ p で、3 通りの計算の中心差分と、自動微分（p を二重数にして 1 回実行）を並べる。h を変えると、階段の差分だけが動く。"),
        mo.hstack([pval, hfd], justify="start"),
    ])
    return hfd, pval


@app.cell(hide_code=True)
def _(dx, hfd, mo, pval):
    _cases = ((0.25, "step end", "刻みの終わりで判定（0.25 h）"), (0.05, "step end", "刻みの終わりで判定（0.05 h）"), (0.25, "located", "切り替えの時刻を求める（0.25 h）"))
    _lines = "\n    ".join(f"| {name} | {dx.fd_at(pval.value, d, m, hfd.value):.2f} | {dx.ad_at(pval.value, d, m):.2f} |" for d, m, name in _cases)
    mo.md(f"""
    p = {pval.value:g} ℃、h = {hfd.value:g}。

    | 計算 | 中心差分 dJ/dp（円/K） | 自動微分 |
    | --- | --- | --- |
    {_lines}

    刻みの終わりで判定する計算は、自動微分が 0（判定が p に依存しない経路）。差分は h をまたいだ段差で動く。切り替えの時刻を求める計算は、差分と自動微分が合う。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    start = mo.ui.slider(19.5, 20.5, step=0.1, value=19.6, label="勾配降下の始点 p（℃）", show_value=True)
    mo.vstack([
        mo.md("## 対話 3: 勾配降下の終点\n\n固定の刻みの勾配降下法（中心差分、h = 0.001）を、選んだ始点から回す。階段では動かずに止まり、滑らかにしても段差の右の局所最小で止まる。"),
        start,
    ])
    return (start,)


@app.cell(hide_code=True)
def _(dx, mo, start):
    _cases = ((0.25, "step end", "刻みの終わりで判定（0.25 h）"), (0.25, "located", "切り替えの時刻を求める（0.25 h）"))
    _rows = []
    for _d, _m, _name in _cases:
        _p, _k, _g = dx.ev.gradient_descent(dx.j_of(_d, _m), start.value)
        _rows.append(f"| {_name} | {_p:.3f} | {_k} | {_g:.2g} | {dx.ev.day(_p, _d, _m)[0]:.1f} |")
    _lines = "\n    ".join(_rows)
    _best = {m: min(dx.sweep(d, m)[1]) for d, m, _ in _cases}
    mo.md(f"""
    始点 p = {start.value:.1f} ℃。

    | 計算 | 終点の p | 反復 | 最後の勾配 | 終点の J（円） |
    | --- | --- | --- | --- | --- |
    {_lines}

    401 点の格子での J の最小は、刻みの終わりで判定 {_best["step end"]:.1f}、切り替えの時刻を求める {_best["located"]:.1f}。終点の J がこれより高ければ、局所の最小または勾配 0 の段で止まっている。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    npar = mo.ui.dropdown(options={str(n): n for n in (1, 2, 4, 8, 16, 32, 96)}, value="8", label="パラメータ（入力）の数 N")
    hstep = mo.ui.dropdown(options={f"{h:.0e}": h for h in dx.AD_HS}, value="1e-05", label="中心差分の幅 h")
    mo.vstack([
        mo.md("## 対話 4: 自動微分と中心差分の誤差\n\nN 個の入力の部屋の費用の勾配を、随伴法（基準）と比べる。自動微分は N 回の実行で、h が無い。中心差分は h で誤差が決まる。"),
        mo.hstack([npar, hstep], justify="start"),
    ])
    return hstep, npar


@app.cell(hide_code=True)
def _(dx, hstep, mo, npar):
    mo.vstack([
        mo.md(f"""
        N = {npar.value}（自動微分の実行は {npar.value} 回）。随伴法との最大の相対差: 前向き自動微分 {dx.ad_gap(npar.value):.1e}、中心差分（h = {hstep.value:.0e}）{dx.fd_gap(npar.value, hstep.value):.1e}。
        """),
        mo.Html(dx.gap_chart(npar.value, hstep.value)),
    ])
    return


@app.cell(hide_code=True)
def _(dx, mo):
    # ページの CSV との照合（既定の値。乱数は使わない）
    _n, _bad = dx.check_events()
    mo.md(f"""
    ## ページの数字との照合

    - `ev_staircase.csv`（3 通り）・`ev_fd.csv`（9 点 × 4 つの h）・`ev_ad.csv`（3 点）・`ad_fd_error.csv`（7 つの h）・`ad_summary.csv` の {_n} 行: 一致しない行 {len(_bad)} 件（0 なら全行が一致）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験（36 章のサーモスタットの部屋と、L2-3 の部屋）で、実行できる Modelica のモデルは無い。OpenModelica 1.27.2 の前進感度（階層モデル・イベントをまたぐ IDA の感度）は、ページに手元で実行した値があり、ここでは再実行しない。FMI 3.0 の随伴微分は未実行（仕様とソースを読んだだけ）。ここにはボタンも記録済みの値の表も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 勾配法と差分の幅: [L1-5](../../book/deep-dive/optimization/l1-5-gradient-methods.md)、[L1-2](../../book/deep-dive/optimization/l1-2-sensitivity.md)（ノート `dd_optimization_sensitivity.py`）
    - 随伴法: [L2-3](../../book/deep-dive/optimization/l2-3-adjoint.md)（同じノート）
    """)
    return


if __name__ == "__main__":
    app.run()
