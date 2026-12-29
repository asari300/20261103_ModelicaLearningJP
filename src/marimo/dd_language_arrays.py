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
    # 配列と for 方程式: 壁を N 個のセルに分け、式の数を数える

    ページ: [L1-1 配列と for 方程式](../../book/deep-dive/language/l1-1-arrays-for.md)・[L1-2 record・enumeration・型の別名](../../book/deep-dive/language/l1-2-record-enum.md)・[L2-1 配列の規則と条件付き宣言](../../book/deep-dive/language/l2-1-array-rules.md)・[L2-2 関数の規則](../../book/deep-dive/language/l2-2-functions.md)。確かめる問い: [exercises/arrays.md](../../book/deep-dive/language/exercises/arrays.md)。

    - 動かすもの: セルの数 N と時刻（断面の図）、壊したモデルの選択（診断の文）、omc のボタン（モデルを実際に動かす）。
    - 見るもの: checkModel が数える式と変数の数、連続の解析解との最大誤差と、N を 2 倍にしたときの次数、壊したモデルの診断。
    - 確かめること: 同じ壁を 2 通りに書くと式の数は N と 2N+1 になるが、結果は同じ。N を 2 倍にすると誤差は約 1/4（2 次）。式が 1 本足りない・多いモデルは、結果が出ず、式と変数の数がずれる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = dd.read_rows("arrays", "counts.csv")
    _by = {(r["model"], r["N"]): r for r in _rows}
    _lines = ["| N | WallDirect の式・変数 | WallFaceFlux の式・変数 |", "| --- | --- | --- |"]
    for _n in ("2", "4", "8", "16", "32"):
        _d, _f = _by[("WallDirect", _n)], _by[("WallFaceFlux", _n)]
        _lines.append(f"| {_n} | {_d['equations']}・{_d['variables']} | {_f['equations']}・{_f['variables']} |")
    mo.md("\n".join([
        "## スライド 1: 問い",
        "",
        "壁を N 個のセルに分けて `for` 方程式で書く。**式は何本になるか。2 通りの書き方で数は変わるか。**",
        "",
        "手元の omc（1.28.0-dev.beta.2）の checkModel の数。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 端のセルと内側のセル

    - `WallDirect`: 左端のセル 1 つ、`for i in 2:N - 1` の内側、右端のセル 1 つ。式は 1 + (N - 2) + 1 = N 本。
    - `WallFaceFlux`: 面を通る熱流 `q[1..N+1]` も未知数にする。面の式が N + 1 本、セルの式が N 本で 2N + 1 本。変数も 2N + 1 個。

    `for` 方程式は、添字ごとに 1 本のスカラー方程式に展開される。式の数は、範囲の長さの和。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lines = ["| N | 連続の解析解との最大誤差（K） | N を 2 倍にしたときの次数 |", "| --- | --- | --- |"]
    for _n, _e, _o in dd.arrays_error_rows():
        _lines.append(f"| {_n} | {_e:.3e} | {'-' if _o is None else format(_o, '.2f')} |")
    mo.md("\n".join([
        "## スライド 3: N を増やすと誤差は 1/4 ずつ",
        "",
        "セル中心の差分は 2 次なので、N を 2 倍にすると誤差は約 1/4。1 時間から 2 時間までの全部の行で測った（N 個の ODE の厳密解から計算。omc なし）。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _diag = dd.read_json("arrays", "diag.json")
    _lines = ["| モデル | 式の数 | 変数の数 | 診断の最初の文（omc 1.28.0-dev.beta.2） |", "| --- | --- | --- | --- |"]
    for _m, _d in _diag.items():
        _first = _d["diag"].splitlines()[0].replace("|", "/")[:90] if _d["diag"] else ""
        _lines.append(f"| {_m} | {_d['equations'] if _d['equations'] is not None else '-'} | {_d['variables'] if _d['variables'] is not None else '-'} | {_first} |")
    mo.md("\n".join([
        "## スライド 4: 壊したモデルを読む",
        "",
        "どれも結果が出ない。式が足りない・多いときは、checkModel が式と変数の数を出す。添字の範囲外は、数を数える前に止まる。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    - `size(a, 1)` は 1 次元目の要素数、`fill(0.5, N)` は N 個の 0.5、`sum(z)` は要素の和。添字は 1 から N まで。
    - `1:N - 1` は `1:(N - 1)`（範囲演算子は加減算より後）。`(1:N) - 1` は配列からスカラーを引く演算で、Modelica では書けない。要素ごとの `(1:N) .- 1` が 0 から N - 1 まで。
    - `for` 方程式は式を増やす。`algorithm` の `for` は代入を順に実行し、その節が代入する変数の数だけの式になる。
    - 壊したモデルの診断は、式と変数の数の差から読む。診断が名指しする変数は、足りない式の持ち主とは限らない。

    手を動かす所は、下の「対話」と「`.mo` の実行」。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    n_cells = mo.ui.dropdown(options={str(n): n for n in dd.A.SIZES}, value="8", label="セルの数 N")
    t_slice = mo.ui.slider(600, 7200, step=600, value=7200, label="時刻（s）", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話 1: 断面と誤差\n\n左の面を 1 K、右の面を 0 K に保った厚さ 0.2 m のコンクリートの壁。折れ線は連続の解析解、点は N 個のセルの温度（N 個の ODE の厳密解）。"),
        n_cells,
        t_slice,
    ])
    return n_cells, t_slice


@app.cell(hide_code=True)
def _(dd, mo, n_cells, t_slice):
    _n, _t = n_cells.value, float(t_slice.value)
    _exact = dd.A.semi_discrete(_n, _t)
    _gap = max(abs(_exact[i - 1] - dd.A.continuum(dd.A.x_cell(_n, i), _t)) for i in range(1, _n + 1))
    _eq = dd.A.predicted_counts("direct", _n)[0]
    _ff = dd.A.predicted_counts("faceflux", _n)[0]
    mo.vstack([
        mo.md("\n".join([
            "| 量 | 値 |",
            "| --- | --- |",
            f"| 式の数（WallDirect・WallFaceFlux） | {_eq}・{_ff} |",
            f"| セルの幅 | {dd.A.L / _n * 1000:.4g} mm |",
            f"| この時刻の、セルの温度と連続の解析解の最大の差 | {_gap:.3e} K |",
        ])),
        mo.Html(dd.arrays_profile_chart(_n, _t)),
    ])
    return


@app.cell(hide_code=True)
def _(dd, mo):
    broken = mo.ui.dropdown(options={m: m for m in dd.BROKEN}, value="BrokenMissingEq", label="壊したモデル")
    mo.vstack([
        mo.md("## 対話 2: 診断の文を読む\n\n手元の omc（1.28.0-dev.beta.2）の記録。1.27.2 の文面の写しは `data/language-ci-1272/`（CI の run 52441958705）。"),
        broken,
    ])
    return (broken,)


@app.cell(hide_code=True)
def _(broken, dd, mo):
    _d = dd.read_json("arrays", "diag.json")[broken.value]
    mo.md("\n".join([
        f"式 {_d['equations'] if _d['equations'] is not None else '-'} 本、変数 {_d['variables'] if _d['variables'] is not None else '-'} 個。",
        "",
        "```text",
        _d["check_text"],
        "",
        _d["diag"],
        "```",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.arrays_record_checks()
    _n, _bad = dd.require(_checks)
    _rows = [c for c in dd.failures(_checks)]
    mo.md("\n".join([
        "## ページの数字との照合",
        "",
        "記録（`data/language-arrays/`）が、厳密に決まる量と合っているかを見る。式と変数の数は N からの予想と、最大誤差は N 個の ODE の厳密解から計算した値と、"
        "ソルバーの誤差・定常の直線との差・2 通りの書き方の最大差は許容と比べる。許容は experiment の Tolerance の 1000 倍。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 比べた量の数 | {_n} |",
        f"| 合わなかった数 | {_bad} |",
        f"| 許容 | {dd.tolerance_of('arrays', 'WallDirect'):.1e} |",
        "",
        *([dd.describe(c) for c in _rows] or ["0 なら、記録は厳密に決まる量と合っている。"]),
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _p = dd.provenance("arrays")
    mo.md("\n".join([
        "## `.mo` の実行: 壁・配列の演算・壊したモデルを omc で動かす",
        "",
        "`src/Modelica/language-experiments/arrays/` のモデルを、1 つずつ omc で検査し、実行する（WallDirect と WallFaceFlux の 5 つの N、WallSteady の 3 つの N、ArrayOps、RangeProbe、元の `RangeProbe` から分けた範囲の式の 5 つ（版で結果が変わるかもしれない形。要求しない）、壊したモデル 4 つと、WallDirect の N = 1）。",
        "L1-2 の LayerTable・LayerFlat・NodeRecord・EnumProbe と壊したモデル 3 つ、版で結果が変わるかもしれない TypeMinViolated、L2-1 の WallSlice・WallIfN・CondLoad・SliceProbe・SizeInferred と壊したモデル 4 つ、版で変わるかもしれない SliceEnd と `-override` の 2 つも動かす。",
        "L2-2 の FnWallG・FnRecord・FnDefaults・FnInterp（状態の応答を厳密解と比べる）と、型の合わない呼び出し（BrokenFnType）の「結果が出ない」は要求し、配列を返す関数・ベクトル化・関数を微分させる形・record を返す関数・規則の違反を検査で止める壊したモデル 7 つ（版で見逃すかもしれない形）は、結果が出たときだけ値を見る。",
        "method は `dassl`、許容誤差と刻みは各モデルの experiment 注釈の値で、版の既定に任せない。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 記録した omc | {_p['omc']} |",
        f"| 記録した版の既定の積分法 | {'、'.join(_p['default_of_this_omc']['log_lines'][:1])} |",
        "| CI の 1.27.2 | run 52441958705 の `openmodelica` ジョブで実行した（文面の写しは `data/language-ci-1272/`）。 |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    run_omc = mo.ui.run_button(label="omc で arrays のモデルを実行する")
    mo.hstack([run_omc, mo.md("omc あり" if dd.common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(dd, mo, run_omc):
    mo.stop(not (run_omc.value or dd.STRICT))
    assert dd.common.omc_path() or not dd.STRICT, "STRICT なのに omc が無い"
    mo.stop(dd.common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録を読む。"))
    _checks = (dd.guarded("L1-1", lambda: dd.arrays_live_all()) + dd.guarded("L1-2", lambda: dd.arrays_l12_live_all()) + dd.guarded("L1-2（版で変わる形）", lambda: dd.arrays_l12_version_dependent())
               + dd.guarded("L2-1", lambda: dd.arrays_l21_live_all()) + dd.guarded("L2-1（版で変わる形）", lambda: dd.arrays_l21_version_dependent())
               + dd.guarded("L2-2", lambda: dd.arrays_l22_live_all()) + dd.guarded("L2-2（版で変わる形）", lambda: dd.arrays_l22_version_dependent()))
    _n, _bad = dd.require(_checks)
    _version = dd.O.omc_version()
    mo.md("\n".join([
        f"**実行した（この機械の omc {_version}）**: {_n} 件の量を、N から予想した式と変数の数・N 個の ODE の厳密解・連続の解析解・記録と比べた。合わなかったのは {_bad} 件。",
        "",
        *[dd.describe(c) for c in dd.failures(_checks)],
        "",
        "教材の数値の根拠にはしない。根拠は記録（手元の 1.28.0-dev.beta.2）と、CI の run（1.27.2 は run 52441958705）。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = dd.read_rows("arrays", "l12_layers.csv")
    _lines = ["| 層 | 時定数 τ（s） | 厳密解との最大誤差（K） |", "| --- | --- | --- |"]
    for _r in _rows:
        _lines.append(f"| {_r['material']} | {float(_r['tau_s']):.1f} | {float(_r['max_error_vs_exact']):.1e} |")
    _c = {(r["model"]): r for r in dd.read_rows("arrays", "l12_counts.csv")}
    mo.md("\n".join([
        "## L1-2: record と列挙型で 3 つの層を書く",
        "",
        "`Layer` の record を `lib[Material]` の表に並べ、`for m in Material loop` で層ごとの式を 1 本書く。record も列挙型も、式と変数の数を増やさない。",
        "",
        f"checkModel の数（手元の omc）: LayerTable は式 {_c['LayerTable']['equations']}・変数 {_c['LayerTable']['variables']}、record を使わない LayerFlat も式 {_c['LayerFlat']['equations']}・変数 {_c['LayerFlat']['variables']}。"
        f"record の変数 `Node a`（2 要素）と record 方程式を持つ NodeRecord は式 {_c['NodeRecord']['equations']}・変数 {_c['NodeRecord']['variables']}。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    material = mo.ui.dropdown(options={m: m for m in dd.A.LAYERS}, value="Wood", label="層の材料")
    hours = mo.ui.slider(1, 10, step=1, value=10, label="時間（h）", show_value=True, full_width=True)
    mo.vstack([mo.md("## 対話 3: 層の温度（厳密解）\n\n外の温度が 0 から 1 K へ変わったあとの、集中定数の層の温度 `1 - exp(-t/τ)`。"), material, hours])
    return hours, material


@app.cell(hide_code=True)
def _(dd, hours, material, mo):
    _m, _t = material.value, hours.value * 3600.0
    _k, _rho, _c, _d = dd.A.LAYERS[_m]
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| k・ρ・c・d | {_k}・{_rho:.0f}・{_c:.0f}・{_d} |",
        f"| 時定数 τ = ρ c d² / k | {dd.A.layer_tau(_m):.1f} s |",
        f"| {hours.value} 時間後の温度 | {dd.A.layer_exact(_m, _t):.4f} K |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _d = dd.read_json("arrays", "l12_diag.json")
    _lines = ["| モデル | 式 | 変数 | 結果 | 診断の最初の文（omc 1.28.0-dev.beta.2） |", "| --- | --- | --- | --- | --- |"]
    for _m, _x in _d.items():
        _first = _x["diag"].splitlines()[0].replace("|", "/")[:100] if _x["diag"] else "（診断なし）"
        _lines.append(f"| {_m} | {_x['equations'] if _x['equations'] is not None else '-'} | {_x['variables'] if _x['variables'] is not None else '-'} | {'出た' if _x['produced_result'] else '出ない'} | {_first} |")
    mo.md("\n".join([
        "## L1-2: 壊した例と、壊れない例",
        "",
        "record 変数の式の不足、列挙型を整数で読む・比べる誤りは、結果が出ない。`TypeMinViolated` は `min` に反する値でも、この版は検査も実行も通す。1.27.2 の文面の写しは `data/language-ci-1272/`。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.arrays_l12_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## L1-2: ページの数字との照合",
        "",
        "記録（`data/language-arrays/` の `l12_*`）が、厳密に決まる量（層の数と同じ式の数、指数の厳密解、record の関数の値、列挙型の `Integer()`）と合っているかを見る。",
        "",
        f"比べた量 {_n} 件のうち、合わなかったのは {_bad} 件。",
        *[dd.describe(c) for c in dd.failures(_checks)],
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _c = {(r["model"], r["mods"]): r for r in dd.read_rows("arrays", "l21_counts.csv")}
    _lines = ["| N | WallSlice（配列方程式）の式・変数 | WallIfN（if 方程式）の式・変数 |", "| --- | --- | --- |"]
    for _n in (2, 4, 8, 16):
        _s = _c[("WallSlice", f"N={_n}")]
        _i = _c.get(("WallIfN", f"N={_n}"))
        _lines.append(f"| {_n} | {_s['equations']}・{_s['variables']} | {(_i['equations'] + '・' + _i['variables']) if _i else '-'} |")
    _i1 = _c[("WallIfN", "N=1")]
    mo.md("\n".join([
        "## L2-1: スライスと if 方程式で壁を書く",
        "",
        "内側の `for` を、スライスの配列方程式 `C * der(T[2:N - 1]) = ...` 1 本に替える。配列方程式は要素ごとのスカラー方程式に展開されるので、式の数は N のまま。",
        f"`if N == 1 then ... else ... end if` は、条件が parameter の式なので枝の式の数が違ってよく、N = 1 でも式 {_i1['equations']}・変数 {_i1['variables']} で書ける。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    with_gain = mo.ui.checkbox(value=True, label="熱源あり（withGain）")
    hours_c = mo.ui.slider(1, 6, step=1, value=3, label="時間（h）", show_value=True, full_width=True)
    mo.vstack([mo.md("## 対話 4: 条件付き部品の有無\n\n`FixedQ gain if withGain;` の有無で、室温の定常値と、式・変数の数が変わる（厳密解）。"), with_gain, hours_c])
    return hours_c, with_gain


@app.cell(hide_code=True)
def _(dd, hours_c, mo, with_gain):
    _g, _t = with_gain.value, hours_c.value * 3600.0
    _rows = {r["withGain"]: r for r in dd.read_rows("arrays", "l21_cond.csv")}
    _r = _rows["true" if _g else "false"]
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 式・変数の数（手元の omc） | {_r['equations']}・{_r['variables']} |",
        f"| 定常の室温 | {dd.A.cond_steady(_g):.1f} K |",
        f"| {hours_c.value} 時間後の室温（厳密解） | {dd.A.cond_exact(_t, _g):.3f} K |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _d = dd.read_json("arrays", "l21_diag.json")
    broken21 = mo.ui.dropdown(options={m: m for m in _d}, value="BrokenIfVarying", label="壊したモデル（L2-1）")
    mo.vstack([mo.md("## 対話 5: L2-1 の診断の文を読む\n\n手元の omc（1.28.0-dev.beta.2）の記録。`BrokenCondRef(withGain=true)` は通る。"), broken21])
    return (broken21,)


@app.cell(hide_code=True)
def _(broken21, dd, mo):
    _x = dd.read_json("arrays", "l21_diag.json")[broken21.value]
    mo.md("\n".join([
        f"式 {_x['equations'] if _x['equations'] is not None else '-'} 本、変数 {_x['variables'] if _x['variables'] is not None else '-'} 個。結果は{'出た' if _x['produced_result'] else '出ない'}。",
        "",
        "```text",
        _x["check_text"],
        "",
        _x["diag"],
        "```",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.arrays_l21_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## L2-1: ページの数字との照合",
        "",
        "記録（`l21_*`）が、厳密に決まる量（式と変数の数、`WallDirect` との最大差、単一セルと熱源つきの室の指数、表のスライスの値、`-override` の結果）と合っているかを見る。",
        "",
        f"比べた量 {_n} 件のうち、合わなかったのは {_bad} 件。",
        *[dd.describe(c) for c in dd.failures(_checks)],
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _c = {r["model"]: r for r in dd.read_rows("arrays", "l22_counts.csv")}
    _e = {(r["model"], r["quantity"]): float(r["max_error_vs_exact_all_rows"]) for r in dd.read_rows("arrays", "l22_errors.csv")}
    mo.md("\n".join([
        "## L2-2: 関数で壁と空気の式を書く",
        "",
        "`function` は入力・出力・`protected` の局所変数と `algorithm` 節だけで書く。`wallG` は層の厚さ `d[:]` と熱伝導率 `k[:]` の配列を受け、`size(d, 1)` 回の `for` で `sum(d/k)` を作って `1/R` を返す。同じ関数を 3 層の壁と 2 層の壁に呼ぶ。",
        "",
        "関数の呼び出しは式の数を変えない。式 1 本が、関数の値を使う状態の式になる。",
        "",
        "| モデル | 式 | 変数 | 厳密解との最大誤差（手元の omc） |",
        "| --- | --- | --- | --- |",
        f"| FnWallG（3 層・2 層の壁） | {_c['FnWallG']['equations']} | {_c['FnWallG']['variables']} | {_e[('FnWallG', 'T3')]:.1e} K・{_e[('FnWallG', 'T2')]:.1e} K |",
        f"| FnRecord（record を受けて 2 つ返す） | {_c['FnRecord']['equations']} | {_c['FnRecord']['variables']} | {_e[('FnRecord', 'T')]:.1e} K・{_e[('FnRecord', 'Tt')]:.1e} K |",
        f"| FnDefaults（既定値つき・名前つきの呼び出し） | {_c['FnDefaults']['equations']} | {_c['FnDefaults']['variables']} | 相対 {_e[('FnDefaults', 'pDefault')]:.1e} |",
        f"| FnInterp（表を読む線形補間） | {_c['FnInterp']['equations']} | {_c['FnInterp']['variables']} | {_e[('FnInterp', 'T')]:.1e} K |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    layers = mo.ui.dropdown(options={"1 層（コンクリート）": 1, "2 層（+ れんが）": 2, "3 層（+ 木）": 3}, value="3 層（+ 木）", label="壁の層")
    hours_w = mo.ui.slider(1, 10, step=1, value=5, label="時間（h）", show_value=True, full_width=True)
    mo.vstack([mo.md("## 対話 6: 層の数で壁のコンダクタンスと時定数が変わる\n\n`wallG` と同じ式を Python で書いた値。外が 0 から 1 K へ変わったあとの室温 `1 - exp(-G t / C)`（`C` は壁の面積あたりの熱容量）。"), layers, hours_w])
    return hours_w, layers


@app.cell(hide_code=True)
def _(dd, hours_w, layers, mo):
    _n, _t = layers.value, hours_w.value * 3600.0
    _g = dd.A.wall_g(dd.A.FN_D3[:_n], dd.A.FN_K3[:_n])
    mo.md("\n".join([
        "| 量 | 値 |",
        "| --- | --- |",
        f"| 熱抵抗 R = sum(d/k) | {1.0 / _g:.4f} m²K/W |",
        f"| コンダクタンス G = 1/R | {_g:.4f} W/(m²K) |",
        f"| 時定数 C/G（C = {dd.A.FN_C:.0f} J/(m²K)） | {dd.A.FN_C / _g:.0f} s |",
        f"| {hours_w.value} 時間後の室温 | {dd.A.fn_first_order(_g, dd.A.FN_C, _t):.4f} K |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _h = {r["model"]: r for r in dd.read_rows("arrays", "l22_hold.csv")}
    _lines = ["| モデル | 関数の導関数 | 結果 | T の最大誤差 | Q の最大誤差（W） |", "| --- | --- | --- | --- | --- |"]
    for _m, _how in (("FnHoldSmooth", "omc が式から作る（なめらかな式）"), ("FnHoldRamp", "annotation(derivative = ...) で名指し"), ("FnHoldNoDer", "omc が式から作る（if だけの式）"),
                     ("FnHoldInterp", "omc が式から作る（for と if の補間）"), ("FnHoldExt", "external の C 関数、導関数なし"), ("FnHoldExtDer", "external の C 関数 + derivative")):
        _r = _h[_m]
        _lines.append(f"| {_m} | {_how} | {'出た' if _r['produced_result'] == 'yes' else '出ない'} | " + (f"{float(_r['max_T_error']):.1e} | {float(_r['max_Q_error']):.1e} |" if _r["produced_result"] == "yes" else "- | - |"))
    mo.md("\n".join([
        "## L2-2: 状態でない変数を関数に決めさせると、関数が微分される",
        "",
        "`T = f(time)` と `C * der(T) = Q` の部屋。T は式で決まるので、`der(T)` を得るために omc は式を時間で微分する（指数の低減）。関数の中身が微分できないと、手元の版は翻訳が止まる（`derivative` の無い `external` の関数）。ほかの版は止めずに、誤った値を出すことがある。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _d = dd.read_json("arrays", "l22_diag.json")
    broken22 = mo.ui.dropdown(options={m: m for m in _d}, value="BrokenFnDer", label="関数のモデル（L2-2）")
    mo.vstack([mo.md("## 対話 7: L2-2 の診断の文を読む\n\n手元の omc（1.28.0-dev.beta.2）の記録。`WarnFnImpure` は警告だけで結果が出る。"), broken22])
    return (broken22,)


@app.cell(hide_code=True)
def _(broken22, dd, mo):
    _x = dd.read_json("arrays", "l22_diag.json")[broken22.value]
    mo.md("\n".join([
        f"式 {_x['equations'] if _x['equations'] is not None else '-'} 本、変数 {_x['variables'] if _x['variables'] is not None else '-'} 個。結果は{'出た' if _x['produced_result'] else '出ない'}。",
        "",
        "```text",
        _x["check_text"],
        "",
        _x["diag"],
        "```",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.arrays_l22_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## L2-2: ページの数字との照合",
        "",
        "記録（`l22_*`）が、厳密に決まる量（式と変数の数、関数の値を通した状態の応答の厳密解、`Inline` の有無の最大差、導関数を使った熱量の厳密値、record の関数の値）と合っているかを見る。",
        "",
        f"比べた量 {_n} 件のうち、合わなかったのは {_bad} 件。",
        *[dd.describe(c) for c in dd.failures(_checks)],
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 外部の C の関数を書く側: L3-3（準備中）。関数の規則は [L2-2](../../book/deep-dive/language/l2-2-functions.md)
    - 式の過不足の直し方: L2-8（準備中）
    - 確かめる問い: [exercises/arrays.md](../../book/deep-dive/language/exercises/arrays.md)
    """)
    return


if __name__ == "__main__":
    app.run()
