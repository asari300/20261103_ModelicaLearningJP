import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 掘り下げ資料の対象は Python の標準ライブラリだけの実験（src/Python/optimization/estimate.py）で、実行できる Modelica のモデルは無い。OpenModelica の状態推定の機能は扱っていない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _dd_optimization_extra as dx

    return dx, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 状態推定: 過程雑音の調整と、移動区間推定とカルマンフィルタの一致

    ページ: [L2-13 状態推定](../../book/deep-dive/optimization/l2-13-state-estimation.md)。

    - 動かすもの: 雑音の種、フィルタの過程雑音 sd_d（W / サンプル）、移動区間推定の窓の長さ・到着コストの有無・窓の中の sd_d、拡張カルマンフィルタの出発点の G。
    - 見るもの: 温度と未測定の熱取得 d の誤差、d の推定の軌跡、移動区間推定とカルマンフィルタの最大差、拡張カルマンフィルタが報告する標準偏差と実際のばらつき。
    - 確かめること: sd_d は小さすぎても大きすぎても悪い。移動区間推定がカルマンフィルタと一致するのは、窓の中の雑音の設定をそろえたときだけ。短い窓が良く見えるのは、フィルタの sd_d の調整の産物。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _k = dx.kf_spread(75.0)
    _o = dx.open_loop_spread()
    mo.md(f"""
    ## スライド 1: 測れない熱取得を状態に足す

    1R1C の部屋（37 点、一様な ±0.2 K の雑音）に、測れない熱取得 d（3 時間は 0 W、そのあと 400 W）を足す。状態は温度と d で、d は 1 サンプルごとに標準偏差 sd_d のランダムウォークと仮定する。初期の温度の推定は 2 K 外す。30 通りの中央値で、温度の誤差は、測定そのもの {_k["raw"][0]:.3f} K、モデルだけ（フィードバックなし）{_o[0]:.3f} K、sd_d = 75 W のフィルタ {_k["rt"][0]:.3f} K。

    フィルタは測定そのものより小さい誤差で温度を推定できる。ただし 75 は真の d を知って選んだ値で、実際には残差を見て決める。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _a, _b = dx.kf_spread(0.001), dx.kf_spread(75.0)
    mo.md(f"""
    ## スライド 2: 過程雑音は調整の値

    sd_d = 0.001 W（d を一定とみなす）の d の誤差は中央値 {_a["rd"][0]:.0f} W、sd_d = 75 W では {_b["rd"][0]:.0f} W と 2 倍違う。小さいと階段に追従できず、大きいと測定の雑音を d と取り違える（sd_d = 300 W では {dx.kf_spread(300.0)["rd"][0]:.0f} W）。

    既定の値のまま使わず、数通りの値で残差を比べる。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _same = dx.mhe_study(6, True, 15.0, 15.0)
    _diff = dx.mhe_study(6, True, 15.0, 75.0)
    mo.md(f"""
    ## スライド 3: 一致するのは、雑音の設定がそろったとき

    移動区間推定（窓 6 点）に、到着コスト（カルマンフィルタの予測値と共分散）を付けると、窓の最後の状態はカルマンフィルタと同じになる。最大差は、窓の中の sd_d をフィルタと同じ 15 W にしたとき {_same["diff_to_kf"]:.0e} W。窓の中だけ 75 W にすると {_diff["diff_to_kf"]:.0f} W ずれる。

    出どころは Rao・Rawlings・Mayne（書誌だけ確認）で、一致そのものは自作の実験で確かめた。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    _e = dx.ekf_study(60.0)
    mo.md(f"""
    ## スライド 4: 報告される不確かさは仮定の産物

    G の自然対数を状態に足した拡張カルマンフィルタ（出発点 G = 60、真の値 100）は、30 通りの中央値で G = {_e["ekf"]:.2f}、バッチ（ガウス・ニュートン法）は {_e["batch"]:.2f}。フィルタが報告する ln G の標準偏差の中央値は {_e["reported"]:.4f}、30 通りの実際のばらつきは {_e["actual"]:.4f}（バッチは {_e["batch_actual"]:.4f}）で、報告は約 2 倍大きい。

    温度に足した過程雑音が過去の測定を割り引くため。報告される不確かさを、そのまま推定の不確かさと信じない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    カルマンフィルタ・移動区間推定・拡張カルマンフィルタの式はページにある。ここでは繰り返さない。

    - ページ: [L2-13](../../book/deep-dive/optimization/l2-13-state-estimation.md)
    - 計算: `src/Python/optimization/estimate.py`（`truth`、`kalman`、`mhe`、`ekf_g`、`batch_g`、`open_loop`）
    - 数値の元: `data/optimization-extra-b/est_kf.csv`、`est_mhe.csv`、`est_ekf.csv`

    手を動かす所は「対話」。乱数は `random()` だけで、既定の種は 160000 から 30 通り（ページと同じ）。EKF の過程雑音（温度に足す 0.02 K）をノートで変える操作は置いていない（1e-6 K に減らす実験はページの文と試験にある）。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    seed = mo.ui.number(0, 10_000_000, step=1, value=dx.SEED_EST, label="雑音の種（1 通りの表示用。ページは 160000 から 30 通り）")
    sd_d = mo.ui.dropdown(options={f"{v:g} W": v for v in (0.001, 1.0, 3.0, 15.0, 75.0, 300.0, 1000.0)}, value="75 W", label="フィルタの過程雑音 sd_d")
    mo.vstack([
        mo.md("## 対話 1: カルマンフィルタの過程雑音\n\n1 つの種の d の推定（階段に追従するか）と、30 通りの中央値・範囲。sd_d を変えて、小さすぎる・大きすぎるときの崩れ方を見る。"),
        mo.hstack([seed, sd_d], justify="start"),
    ])
    return sd_d, seed


@app.cell(hide_code=True)
def _(dx, mo, sd_d, seed):
    _r = dx.kf_run(int(seed.value), sd_d.value)
    _s = dx.kf_spread(sd_d.value)
    _med = lambda t: f"{t[0]:.3f}（{t[1]:.3f}〜{t[2]:.3f}）"
    mo.vstack([
        mo.md(f"""
        sd_d = {sd_d.value:g} W。

        | 推定 | 温度の誤差（K） | d の誤差（W） |
        | --- | --- | --- |
        | 種 {int(seed.value)} の 1 通り | {_r["rt"]:.3f}（測定そのもの {_r["raw"]:.3f}） | {_r["rd"]:.0f} |
        | 30 通りの中央値（最小〜最大） | {_med(_s["rt"])} | {_s["rd"][0]:.0f}（{_s["rd"][1]:.0f}〜{_s["rd"][2]:.0f}） |
        """),
        mo.Html(dx.kf_chart(_r, sd_d.value)),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    window = mo.ui.dropdown(options={str(n): n for n in (2, 3, 6, 12, 24, 36)}, value="6", label="窓の長さ（点）")
    arrival = mo.ui.checkbox(value=True, label="到着コストを付ける（カルマンフィルタの予測値と共分散）")
    sd_filter = mo.ui.dropdown(options={f"{v:g} W": v for v in (15.0, 75.0)}, value="15 W", label="カルマンフィルタの sd_d")
    sd_window = mo.ui.dropdown(options={f"{v:g} W": v for v in (15.0, 75.0)}, value="15 W", label="窓の中の sd_d")
    mo.vstack([
        mo.md("## 対話 2: 移動区間推定\n\n窓の中の最小二乗で、24 点目と 36 点目の d を推定し、30 通りの誤差の絶対値の中央値・最悪と、同じ点でのカルマンフィルタとの最大差を見る。到着コストの有無と、2 つの sd_d を変える。"),
        mo.hstack([window, arrival, sd_filter, sd_window], justify="start"),
    ])
    return arrival, sd_filter, sd_window, window


@app.cell(hide_code=True)
def _(arrival, dx, mo, sd_filter, sd_window, window):
    _r = dx.mhe_study(window.value, arrival.value, sd_filter.value, sd_window.value)
    _kf = dx.kf_d_error_at_marks(sd_filter.value)
    _same = sd_filter.value == sd_window.value
    mo.md(f"""
    窓 {window.value} 点、到着コスト{"あり" if arrival.value else "なし"}、フィルタの sd_d = {sd_filter.value:g} W、窓の中の sd_d = {sd_window.value:g} W。

    | d の誤差（絶対値）の中央値 | 最悪 | カルマンフィルタ（同じ点）の中央値 | カルマンフィルタとの最大差 |
    | --- | --- | --- | --- |
    | {_r["median"]:.1f} W | {_r["max"]:.1f} W | {_kf:.1f} W | {_r["diff_to_kf"]:.1e} W |

    {"到着コストあり・2 つの sd_d が同じなので、カルマンフィルタと一致する（差は丸めの大きさ）。" if arrival.value and _same else ""}{"到着コストあり・2 つの sd_d が違うので、窓の結果はフィルタからずれる。" if arrival.value and not _same else ""}{"到着コストなし: 窓の長さで結果が変わる。短い窓は d の推定が速く動くが、短すぎると d を決める測定が足りず最悪が大きい。窓の長さも sd_d と同じ、忘れ方の調整の値。" if not arrival.value else ""}

    フィルタの sd_d = 15 W だと、短い窓（6 点）が良く見える。75 W に合わせると、窓の利点は消える（24 点目と 36 点目だけの比較で、一般則ではない）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    g0 = mo.ui.dropdown(options={f"{g:g}": g for g in (10.0, 25.0, 60.0, 150.0, 400.0)}, value="60", label="拡張カルマンフィルタの出発点の G（真の値 100）")
    mo.vstack([
        mo.md("## 対話 3: パラメータを状態にする\n\nG の自然対数を状態に足し、d = 0 のデータから G を逐次に推定する（C は既知）。バッチのガウス・ニュートン法と比べる。出発点を遠くすると、差が広がる。"),
        g0,
    ])
    return (g0,)


@app.cell(hide_code=True)
def _(dx, g0, mo):
    _e = dx.ekf_study(g0.value)
    mo.md(f"""
    出発点 G = {g0.value:g}（30 通りの雑音）。

    | EKF の G（中央値） | バッチの G（中央値） | 最大差 | フィルタが報告する ln G の標準偏差 | 実際のばらつき（EKF） | 実際のばらつき（バッチ） |
    | --- | --- | --- | --- | --- | --- |
    | {_e["ekf"]:.2f} | {_e["batch"]:.2f} | {_e["worst"]:.2f} | {_e["reported"]:.4f} | {_e["actual"]:.4f} | {_e["batch_actual"]:.4f} |

    報告される標準偏差は、実際のばらつきの約 1.5〜2 倍。ページは、温度に足した過程雑音を 1e-6 K に減らすと報告が 0.0035（測定の雑音から決まる下限）と一致することを書いている。
    """)
    return


@app.cell(hide_code=True)
def _(dx, mo):
    # ページの CSV との照合（既定の値。乱数は random() だけで、版によらない）
    _n, _bad = dx.check_estimation()
    mo.md(f"""
    ## ページの数字との照合

    - `est_kf.csv`（5 つの sd_d）、`est_mhe.csv`（窓 4 つ × 到着コストの有無）、`est_ekf.csv`（3 つの出発点）の {_n} 行（各 30 通り）: 一致しない行 {len(_bad)} 件（0 なら全行が一致）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: このノートに実行できるモデルは無い

    対象は標準ライブラリだけの Python の実験（33 章の 1R1C と合成データ）で、実行できる Modelica のモデルは無い。無香料フィルタ・粒子フィルタ・制約つきの移動区間推定・実測データは扱っていない。推定つきの MPC の閉ループも実行していない。ここにはボタンも記録済みの値の表も置かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 同定と窓: [L1-3](../../book/deep-dive/optimization/l1-3-identification.md)（ノート `dd_optimization_identify.py`）
    - 残差の診断: [L1-13](../../book/deep-dive/optimization/l1-13-validate-fit.md)（ノート `dd_optimization_validate.py`）
    - MPC: [L1-9](../../book/deep-dive/optimization/l1-9-multistep-mpc.md)（ノート `dd_optimization_mpc.py`）
    """)
    return


if __name__ == "__main__":
    app.run()
