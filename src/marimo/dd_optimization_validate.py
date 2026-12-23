import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/validate.py）で、実行できる Modelica のモデルは無い。OpenModelica のパラメータ推定（OMSysIdent）は L3-5 のページにある（動かしていない）


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization_extra as dx

    return dx, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 同定の妥当性確認: 残差・信頼区間・点数と検定・時間順の交差検証

    ページ: [L1-13 同定の妥当性確認](../../book/deep-dive/optimization/l1-13-validate-fit.md)。

    - 動かすもの: 実物の暖房の遅れ（0・300・600 s）、雑音の組数と種、1 つの種、正規性の検定の点数、多項式の次数。
    - 見るもの: 残差の自己相関 r1・ダービン・ワトソン d の警告の率、95 % 区間が真の値を含む率（被覆）、ヤルク・ベラ検定が棄却する率、時間順と交互の交差検証の誤差。
    - 確かめること: 構造が違う（遅れがある）と、区間の幅は変わらず、偏りのために外れる。正規性の検定は 37 点では棄却せず、点が増えると一様な雑音も棄却する。1 回の実験の警告の有無で決めない。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _s = {lag: dx.validation(lag) for lag in dx.LAGS}
    mo.md(f"""
    ## スライド 1: 構造の誤りは残差に出る

    1R1C の部屋を、遅れなし・遅れ 300 s・遅れ 600 s の実物から測り、どれも遅れのない 1R1C で当てはめる（雑音は同じ ±0.2 K、{dx.va.N_SEEDS} 通り）。残差の二乗平均平方根の中央値は {_s[0.0]["median_rms"]:.3f}・{_s[300.0]["median_rms"]:.3f}・{_s[600.0]["median_rms"]:.3f} K。遅れ 300 s でも雑音の 1.3 倍ほどで、RMS だけでは気づきにくい。

    d で警告（d < 1.5）する割合は {_s[0.0]["flag_dw"] * 100:.0f} %・{_s[300.0]["flag_dw"] * 100:.0f} %・{_s[600.0]["flag_dw"] * 100:.0f} %。r1 で警告（|r1| > {_s[0.0]["band"]:.2f}）は {_s[0.0]["flag_r1"] * 100:.0f} %・{_s[300.0]["flag_r1"] * 100:.0f} %・{_s[600.0]["flag_r1"] * 100:.0f} %。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _s = {lag: dx.validation(lag) for lag in dx.LAGS}
    mo.md(f"""
    ## スライド 2: 区間の幅は変わらず、偏りのために外れる

    ヤコビアンから作る 95 % 区間が真の G・C を含む率（被覆）。遅れなしは {_s[0.0]["cover_g"] * 100:.0f} % と {_s[0.0]["cover_c"] * 100:.0f} %。遅れ 300 s は {_s[300.0]["cover_g"] * 100:.0f} % と {_s[300.0]["cover_c"] * 100:.0f} %、遅れ 600 s は {_s[600.0]["cover_g"] * 100:.0f} % と {_s[600.0]["cover_c"] * 100:.0f} %。

    G の標準偏差の中央値は遅れなしで {_s[0.0]["median_sd_g"] * 100:.2f} %、遅れ 300 s でも {_s[300.0]["median_sd_g"] * 100:.2f} %（区間の幅は変わらない。外れるのは偏りのため）。区間の数字は、残差が白いと確かめたあとに報告する。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    mo.md(f"""
    ## スライド 3: 正規性の検定は点数で変わる

    ヤルク・ベラ検定（臨界値 {dx.JB_CRITICAL:g}）。当てはめ後の残差 37 点は、遅れなしの 300 通りのうち棄却が {dx.jb_reject_fit(0.0) * 100:.0f} %。一様な雑音そのものでも、37 点で {dx.jb_reject_noise(37) * 100:.0f} %、100 点で {dx.jb_reject_noise(100) * 100:.0f} %、200 点で {dx.jb_reject_noise(200) * 100:.0f} %。

    点が多いと、棄却はモデルの誤りの印にならない。最小二乗の推定は、残差が正規分布であることを要しない。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _r = {r["model"]: r for r in dx.cv_default()}
    mo.md(f"""
    ## スライド 4: 時系列は時間順に分ける

    4 分割の交差検証の予測誤差（K、遅れなしのデータ 20 通りの中央値）。多項式 6 次は交互に分けると {_r["poly6"]["interleaved"]:.3f}（3 次は {_r["poly3"]["interleaved"]:.3f}）で良く見えるが、時間順のブロックでは {_r["poly6"]["blocked"]:.3f}。1R1C は {_r["1R1C"]["blocked"]:.3f} と {_r["1R1C"]["interleaved"]:.3f}。

    交互の点は学習の点の間にあって補間になる。時間順のブロックは端が外挿になり、外挿で壊れるモデルを見つける。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    ダービン・ワトソン統計量・区間の式・交差検証の手順はページにある。ここでは繰り返さない。

    - ページ: [L1-13](../../book/deep-dive/optimization/l1-13-validate-fit.md)
    - 計算: `src/Python/optimization/validate.py`（`study`、`measure`、`fit`、`diagnostics`、`intervals`、`cv_table`）。ヤルク・ベラ統計量は `diagnostics` の歪度・尖度から n/6 (歪度² + 超過尖度²/4) をノートの部品が出す
    - 数値の元: `data/optimization-extra-a/valid_residuals.csv`、`valid_cv.csv`

    手を動かす所は「対話」。乱数は `random()` だけで、種は `157000` から 1 つずつ。種を変えると警告の率や被覆が動く（二項分布の標準誤差が 50 % で 2.9 点）。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    lag = mo.ui.dropdown(options={f"{int(v)} s": v for v in dx.LAGS}, value="300 s", label="実物の暖房の遅れ")
    reps = mo.ui.dropdown(options={str(n): n for n in (10, 30, 100, 300)}, value="300", label="雑音の組数")
    seed0 = mo.ui.number(0, 10_000_000, step=1000, value=dx.SEED_VALID, label="組の先頭の種（ページは 157000）")
    mo.vstack([
        mo.md("## 対話 1: 組数と種を変えて、率の動きを見る\n\n同じ遅れでも、組数を減らしたり先頭の種を変えたりすると、警告の率と被覆は動く。1 回の実験や少ない組数の率を、一般の結論にしない。"),
        mo.hstack([lag, reps, seed0], justify="start"),
    ])
    return lag, reps, seed0


@app.cell(hide_code=True)
def _(dx, lag, mo, reps, seed0):
    _s = dx.validation(lag.value, reps.value, int(seed0.value))
    _alt = [dx.validation(lag.value, reps.value, int(seed0.value) + 1000 * k) for k in (1, 2, 3)]
    _p = lambda v: f"{v * 100:.0f} %"
    _lines = "\n    ".join(
        f"| {int(seed0.value) + 1000 * k if k else int(seed0.value)} | {_p(x['flag_r1'])} | {_p(x['flag_dw'])} | {_p(x['cover_g'])} | {_p(x['cover_c'])} |"
        for k, x in enumerate([_s, *_alt]))
    mo.md(f"""
    遅れ {int(lag.value)} s、{reps.value} 組（種 {int(seed0.value)} から）。

    | RMS 中央値 K | r1 中央値 | d 中央値 | G 中央値 | C 中央値 | G の標準偏差（中央値） |
    | --- | --- | --- | --- | --- | --- |
    | {_s["median_rms"]:.3f} | {_s["median_r1"]:.2f} | {_s["median_dw"]:.2f} | {_s["median_g"]:.1f} | {_s["median_c"] / 1e6:.3f}e6 | {_s["median_sd_g"] * 100:.2f} % |

    先頭の種を 1000 ずつずらした 4 つの組での率:

    | 先頭の種 | r1 で警告 | d で警告 | G の区間の被覆 | C の区間の被覆 |
    | --- | --- | --- | --- | --- |
    {_lines}
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    seed1 = mo.ui.number(0, 10_000_000, step=1, value=157000, label="1 回の実験の種")
    mo.vstack([
        mo.md("## 対話 2: 1 回の実験の残差\n\n上で選んだ遅れで、種を 1 つ選んで当てはめる。残差の形と、その 1 回の判定を見る。種を変えると、警告が出たり出なかったりする。"),
        seed1,
    ])
    return (seed1,)


@app.cell(hide_code=True)
def _(dx, lag, mo, seed1):
    _r = dx.one_run(lag.value, int(seed1.value))
    _yn = lambda b: "警告" if b else "警告なし"
    mo.vstack([
        mo.md(f"""
        遅れ {int(lag.value)} s、種 {int(seed1.value)}。

        | 推定した G | 推定した C | r1 | d | r1 の判定（\\|r1\\| > {_r["band"]:.2f}） | d の判定（d < 1.5） | G の区間は真の値を含むか | C の区間は含むか |
        | --- | --- | --- | --- | --- | --- | --- | --- |
        | {_r["g"]:.2f} | {_r["c"]:.0f} | {_r["r1"]:.2f} | {_r["dw"]:.2f} | {_yn(_r["flag_r1"])} | {_yn(_r["flag_dw"])} | {"含む" if _r["cover_g"] else "外れる"} | {"含む" if _r["cover_c"] else "外れる"} |
        """),
        mo.Html(dx.residual_chart(_r)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    points = mo.ui.dropdown(options={str(n): n for n in (20, 37, 50, 100, 150, 200, 300)}, value="37", label="雑音の点数")
    mo.vstack([
        mo.md("## 対話 3: 正規性の検定と点数\n\n一様な雑音（±0.2 K）そのものを 300 通り作り、ヤルク・ベラ検定が棄却した割合。点数を増やすと、正しいモデルの残差でも棄却される。"),
        points,
    ])
    return (points,)


@app.cell(hide_code=True)
def _(dx, lag, mo, points):
    _noise = dx.jb_reject_noise(points.value)
    _fit = dx.jb_reject_fit(lag.value)
    mo.md(f"""
    一様な雑音 {points.value} 点: 棄却 {_noise * 100:.0f} %（300 通り、二項分布の標準誤差は最大で 2.9 点）。

    当てはめ後の残差 37 点（遅れ {int(lag.value)} s、300 通り）: 棄却 {_fit * 100:.0f} %。遅れがあっても、この検定は構造の誤りの印にならない。自己相関 r1・d の方が、構造の誤りに敏感。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    degree = mo.ui.dropdown(options={f"{d} 次": d for d in range(1, 9)}, value="6 次", label="多項式の次数")
    mo.vstack([
        mo.md("## 対話 4: 交差検証の分け方\n\n多項式（次数を選ぶ）と 1R1C を、時間順のブロックと交互の 4 分割で比べる。遅れなしのデータ 20 通りの中央値。"),
        degree,
    ])
    return (degree,)


@app.cell(hide_code=True)
def _(degree, dx, mo):
    _rows = dx.cv_rows(degree.value)
    _lines = "\n    ".join(f"| {r['model'] if r['model'] == '1R1C' else f'多項式 {degree.value} 次'} | {r['blocked']:.3f} | {r['interleaved']:.3f} | {r['blocked'] / r['interleaved']:.1f} |" for r in _rows)
    mo.md(f"""
    | モデル | 時間順のブロック（K） | 交互（K） | 比（ブロック / 交互） |
    | --- | --- | --- | --- |
    {_lines}

    次数を上げると、交互の誤差は 3 次あたりから変わらないのに、時間順のブロックの誤差は 4 次から増える。比が大きいモデルは、補間では良く見えて外挿で壊れる。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    # ページの CSV との照合（既定の値。乱数は random() だけで、版によらない）
    _n, _bad = dx.check_validate()
    mo.md(f"""
    ## ページの数字との照合

    - `valid_residuals.csv`（3 つの遅れ、各 300 通り）と `valid_cv.csv`（6 つのモデル）の {_n} 行: 一致しない行 {len(_bad)} 件（0 なら全行が一致）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験（33 章の 1R1C と合成データ）で、実行できる Modelica のモデルは無い。実測データ（雑音が一様でない・欠測・季節の変化）は扱っていない。ここにはボタンも記録済みの値の表も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 窓と雑音と区間の予測: [L1-3](../../book/deep-dive/optimization/l1-3-identification.md)（ノート `dd_optimization_identify.py`）
    - 停止基準と初期値: [L1-12](../../book/deep-dive/optimization/l1-12-stop-scale-start.md)（ノート `dd_optimization_stop_start.py`）
    - 同定に使う入力の設計: [L2-10](../../book/deep-dive/optimization/l2-10-experiment-design.md)（ノート `dd_optimization_experiment_design.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
