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
    # omc の結果ファイルを読み、時系列の表を入力にし、C の関数を呼ぶ

    ページ: [L1-7 結果ファイルの読み方と作図](../../book/deep-dive/language/l1-7-result-files.md)・[L2-11 時系列を入力にする](../../book/deep-dive/language/l2-11-time-tables.md)・[L3-3 外部関数](../../book/deep-dive/language/l3-3-external-functions.md)。確かめる問い: [exercises/data.md](../../book/deep-dive/language/exercises/data.md)。

    - 動かすもの: `.mat` の変数の選択（標準ライブラリだけの読み手が返す値）、表の読み方の選択（補間・外挿・開始時刻。厳密解は閉じた式）、外部関数のモデルの記録（L3-3）と、型の対応と配列の添字の計算、omc のボタン（モデルを実際に動かす）。
    - 見るもの: 同じ計算の csv と mat の列の数と最大差、`dataInfo` の表・番号・符号、表を 3 通りに読んだ室温の誤差と事象の数、表の外の値、壊した表の診断、C の関数を呼ぶ 7 つのモデルの誤差と止まった段。
    - 確かめること: csv と mat は同じ数字になる。csv にパラメータは無く、mat にはある。表の補間と外挿は、書いた式どおりの値になる。表の誤りは、検査を通り、実行の初期化で止まる。外部関数の C の誤りも検査を通り、C のコンパイルかリンクで止まる。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lines = ["| モデル | 行 | csv の列 | mat の列 | csv のバイト | mat のバイト | csv と mat の最大差 | 同じ時刻の行がある時刻 |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for _r in dd.read_rows("data", "files.csv"):
        _lines.append(f"| {_r['model']} | {_r['rows']} | {_r['csv_columns']} | {_r['mat_columns']} | {_r['csv_bytes']} | {_r['mat_bytes']} | {float(_r['max_csv_mat_difference']):.1e}（{_r['worst_column']}） | {_r['repeated_times']} |")
    _f = {r["format"]: r for r in dd.read_rows("data", "filter.csv")}
    mo.md("\n".join([
        "## スライド 1: csv と mat は同じ数字、列の集まりは違う",
        "",
        "同じ 1 回の計算を csv と mat で書き、標準ライブラリだけの読み手で mat を読んで、全部の行・全部の列を比べた（手元の記録）。mat だけにある列は、パラメータ（`C`・`G`・`Q`・`tau` など）。",
        "",
        *_lines,
        "",
        f"`variableFilter = \"T|Qloss\"` では、csv は {_f['csv']['column_count']} 列（{_f['csv']['columns']}）、mat は {_f['mat']['column_count']} 列（{_f['mat']['columns']}）だった。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _names = [r["name"] for r in dd.read_rows("data", "layout.csv")]
    mat_var = mo.ui.dropdown(options=_names, value="Tneg" if "Tneg" in _names else _names[0], label="変数")
    mo.vstack([mo.md("## 対話 1: `ResultRoom.mat` の変数\n\n標準ライブラリだけの読み手（`data_io.read_mat_result`）に、`dataInfo` の表・番号・符号と、最後の値を聞く。omc は使わない。"), mat_var])
    return (mat_var,)


@app.cell(hide_code=True)
def _(dd, mat_var, mo):
    _lay = dd.DIO.mat_layout(dd.ROOT / "data/language-data/ResultRoom.mat")
    _i = _lay["names"].index(mat_var.value)
    _table, _index, _interp, _extrap = _lay["info"][_i]
    _got = dd.DIO.read_mat_result(dd.ROOT / "data/language-data/ResultRoom.mat")[mat_var.value]
    _where = {0: "時刻の行", 1: "`data_1`（パラメータ）の行", 2: "`data_2`（時系列）の行"}[_table]
    mo.md("\n".join([
        f"`{mat_var.value}`（{_lay['descriptions'][_i]}）: `dataInfo` の表は {_table}（{_where}）、番号は {_index}（{'負なので、符号を反転した別名' if _index < 0 else '正'}）、補間は {_interp}、外挿は {_extrap}。",
        "",
        f"読み手が返した値は、最初が {_got[0]:.6g}、最後が {_got[-1]:.6g}（{len(_got)} 行）。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _names = {"linear": "線形（既定）", "constant": "一定", "smooth": "滑らか", "hold": "外挿は最後の行を保つ", "last2": "外挿は最後の 2 行の直線（既定）", "periodic": "外挿は周期", "shift": "startTime を替える",
              "jump": "同じ時刻の 2 行（ジャンプ）", "noevents": "時間事象なし", "file_txt": "ファイル（テキスト）", "file_csv": "ファイル（CSV）"}
    _rec = {r["key"]: r for r in dd.read_rows("data", "tables.csv")}
    table_key = mo.ui.dropdown(options={_names[k]: k for k in _rec}, value=_names["linear"], label="表の読み方")
    mo.vstack([mo.md("## 対話 2: 表の読み方と、記録の結果\n\n同じ室を、読み方だけ替えて動かした記録（手元の omc）。T の誤差は、全部の行の厳密解との最大差。"), table_key])
    return (table_key,)


@app.cell(hide_code=True)
def _(dd, mo, table_key):
    _r = {r["key"]: r for r in dd.read_rows("data", "tables.csv")}[table_key.value]
    _mods = _r["mods"] or "（既定）"
    _err = f"{float(_r['max_T_error_all_rows']):.2e}" if _r["max_T_error_all_rows"] else "厳密解を書いていない"
    mo.md("\n".join([
        f"修飾 `{_mods}`、{_r['stop_s']} s まで、{_r['rows']} 行。式 {_r['equations']}・変数 {_r['variables']}。",
        "",
        f"T の最大誤差は {_err}。時間事象 {_r['time_events']} 回、状態事象 {_r['state_events']} 回、刻み {_r['steps']}、誤差の検定の失敗 {_r['error_test_failures']}。",
        "",
        f"最後の行は T = {float(_r['T_last']):.4f}、Tout = {float(_r['Tout_last']):.4g}、Q = {float(_r['Q_last']):.4g}。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    ext = mo.ui.dropdown(options={"最後の 2 行の直線": "last2", "最後の行を保つ": "hold", "周期": "periodic"}, value="最後の 2 行の直線", label="外挿")
    hours = mo.ui.slider(start=2, stop=12, step=1, value=8, label="終わりの時刻（時間）")
    mo.vstack([mo.md("## 対話 3: 表の外の値（閉じた式）\n\n表は 5 時間まで。終わりの時刻と外挿を選ぶと、そこでの表の値と室温の厳密解を返す。omc は使わない。"), ext, hours])
    return ext, hours


@app.cell(hide_code=True)
def _(dd, ext, hours, mo):
    _t = hours.value * 3600.0
    _tout = dd.DIO.table_y([(r[0], r[1]) for r in dd.DIO.TABLE], _t, extrapolation=ext.value)
    _q = dd.DIO.table_y([(r[0], r[2]) for r in dd.DIO.TABLE], _t, extrapolation=ext.value)
    _T = dd.DIO.room_exact(dd.DIO.TABLE, [_t], extrapolation=ext.value, t_end=_t)[0]
    mo.md("\n".join([
        f"{hours.value} 時間のとき、表の値は Tout = {_tout:.4g} 度、Q = {_q:.4g} W。室温の厳密解は {_T:.4f} 度。",
        "",
        "表の範囲（5 時間）の中なら、外挿の選択は結果を変えない。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _rows = {r["model"]: r for r in dd.read_rows("data/ext", "runs.csv")}
    _bad = {r["model"]: r for r in dd.read_rows("data/ext", "broken.csv")}
    ext_model = mo.ui.dropdown(options=[*_rows, *_bad], value="ExtObject", label="モデル")
    mo.vstack([mo.md("## 対話 4: 外部関数のモデルの記録（L3-3）\n\nC の関数を呼ぶ 7 つのモデルを手元の omc で動かした記録。動く 4 つは T の厳密解との最大誤差と、Modelica の関数で書いた Tmo との最大差、壊した 3 つは止まった段。"), ext_model])
    return (ext_model,)


@app.cell(hide_code=True)
def _(dd, ext_model, mo):
    _rows = {r["model"]: r for r in dd.read_rows("data/ext", "runs.csv")}
    _bad = {r["model"]: r for r in dd.read_rows("data/ext", "broken.csv")}
    if ext_model.value in _rows:
        _r = _rows[ext_model.value]
        _text = [f"式 {_r['equations']}・変数 {_r['variables']}、{_r['rows']} 行。T の厳密解との最大誤差は {float(_r['max_T_error_all_rows']):.2e}、T と Tmo の最大差は {float(_r['max_T_minus_Tmo']):.1e}（全部の行）。"]
        if ext_model.value == "ExtObject":
            _o = dd.read_rows("data/ext", "object.csv")[0]
            _text.append(f"constructor が確保した表の点の数は {_o['points_of_each_constructed_table']}、destructor が出した評価の回数は {_o['evaluations_counted_by_each_destructor']}（刻みで決まる数）。")
    else:
        _r = _bad[ext_model.value]
        _text = [f"検査は{'通り' if _r['check_completed'] == 'True' else '落ち'}（式 {_r['equations']}・変数 {_r['variables']}）、結果は{'出た' if _r['has_result'] == 'True' else '出ない'}。止まった段は `{_r['stage']}`（{_r['compiler']}）。", f"最初の文: `{_r['first_error_line']}`"]
    mo.md("\n\n".join(_text))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    ctype = mo.ui.dropdown(options=list(dd.EX.TYPE_MAP), value="Real[m, n]", label="Modelica の型")
    mo.vstack([mo.md("## 対話 5: Modelica の型から C の型へ\n\n仕様 3.6 の外部関数の節にある既定の対応。入力と出力で C の型が違う。配列は先頭のアドレスのあとに、次元ごとの `size_t` が続く。"), ctype])
    return (ctype,)


@app.cell(hide_code=True)
def _(ctype, dd, mo):
    _in, _out = dd.EX.TYPE_MAP[ctype.value]
    mo.md(f"`{ctype.value}` は、入力で `{_in}`、出力で `{_out}`。")
    return


@app.cell(hide_code=True)
def _(mo):
    rows_n = mo.ui.slider(start=2, stop=6, step=1, value=3, label="行の数 m")
    cols_n = mo.ui.slider(start=2, stop=6, step=1, value=4, label="列の数 n")
    row_i = mo.ui.slider(start=1, stop=6, step=1, value=2, label="Modelica の行 i（1 から）")
    col_j = mo.ui.slider(start=1, stop=6, step=1, value=3, label="Modelica の列 j（1 から）")
    mo.vstack([mo.md("## 対話 6: 配列は C の何番目か\n\n`Real a[m, n]` は行優先で C に渡る。`a[i, j]` の C の添字（0 から）は `(i - 1) n + (j - 1)`。"), mo.hstack([rows_n, cols_n]), mo.hstack([row_i, col_j])])
    return cols_n, col_j, row_i, rows_n


@app.cell(hide_code=True)
def _(col_j, cols_n, dd, mo, row_i, rows_n):
    try:
        _k = dd.EX.row_major_offset((rows_n.value, cols_n.value), (row_i.value, col_j.value))
        _msg = f"`a[{row_i.value}, {col_j.value}]` は C の `a[{_k}]`（全部で {rows_n.value * cols_n.value} 個、大きさの引数は {rows_n.value} と {cols_n.value}）。"
    except ValueError:
        _msg = f"`a[{row_i.value}, {col_j.value}]` は、{rows_n.value} × {cols_n.value} の配列の外。"
    mo.md(_msg)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    - 結果ファイルは 2 種類。csv は変数だけ、mat（既定）はパラメータも入る。mat の 6 つの行列のうち、`dataInfo` の 1 列が 1 変数の行で、表・番号・補間・外挿を持つ。負の番号は、符号を反転した別名。
    - 事象のある計算は、同じ時刻の行が 2 つ並ぶ。時刻を鍵に 1 行を引くと、どちらの行かが決まらない。
    - `CombiTimeTable` は、表を入力にする部品。補間（線形・一定・滑らか）、外挿、`timeScale`・`startTime`、ファイルの形式を引数で選ぶ。線形と一定の節点は時間事象になり、滑らかは事象を作らない。
    - 表の誤り（時刻の順序・列の番号・ファイル名）は、検査を通り、実行の初期化で止まる。`NoExtrapolation` は、結果が出ても、最後の時刻が頼んだ終わりに届かない。
    - 版で変わる所（mat の形、事象の数、診断の文面）は、CI の 1.27.2 の結果をログで読む。
    - `external "C"` の関数は、`Include` に C を書けば別のファイル無しで動く。配列は先頭のアドレスと `size_t` の大きさで、行優先で渡る。`ExternalObject` は constructor で確保し、destructor で解放する。
    - C の誤りは `checkModel` を通り、`simulate` の C のコンパイルかリンクで止まる。文は C のコンパイラの言葉で、版で変わる。

    手を動かす所は、下の「対話」と「`.mo` の実行」。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.data_record_checks() + dd.ext_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## ページの数字との照合",
        "",
        "記録（`data/language-data/` と `data/language-data/ext/`）が、厳密に決まる量と合っているかを見る。コミットした `.mat` を読み手で読んだ値と厳密解、csv と mat の最大差、表を読んだ室温と表の出力の全部の行の誤差、C の関数を呼ぶモデルの `T` の誤差と、Modelica の関数で書いた `Tmo` との差。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 比べた量の数 | {_n} |",
        f"| 合わなかった数 | {_bad} |",
        f"| T の許容 | {dd.DATA_TOL_T:.0e} K |",
        "",
        *([dd.describe(c) for c in dd.failures(_checks)] or ["0 なら、記録は厳密に決まる量と合っている。"]),
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _p = dd.provenance("data")
    mo.md("\n".join([
        "## `.mo` の実行: data のモデルを omc で動かす",
        "",
        "`src/Modelica/language-experiments/data/` のモデルを omc で動かす。必ず読むのは、T の厳密解との最大誤差（全部の行）だけ。L1-7 は `ResultRoom` と `ThermoWhen` の csv（式と変数の数、T）、L2-11 は線形・一定・ファイル（テキスト）・最後の 2 行の外挿の 4 通り。表から読んだ `Tout`・`Q` の列は、在れば表との差も見る。",
        "L3-3 は、`Include` に C を書いた 3 つのモデル（`ExtLoss`・`ExtInterp`・`ExtObject`）の `T` の厳密解との最大誤差と、C の関数で書いた `T` と Modelica の関数で書いた `Tmo` の最大差だけを必ず読む。",
        "mat の中身（行列の名前・並び・別名の符号）、滑らかな補間、周期、壊した表の診断は、1.27.2 では未実行なので、起きたことを `LANG-DIAG` の行に出し、落とさない。ヘッダから読む形（`ExtLossH`）と壊した C の 3 つの止まった段は、1.27.2 の run 52575472434 で動いたが、コンパイラの文面と位置は版で変わるので、同じく `LANG-DIAG` に出すだけで落とさない。",
        "method は `dassl`、許容誤差は 1e-10（各モデルの experiment 注釈の値）。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 記録した omc | {_p['omc']} |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    run_omc = mo.ui.run_button(label="omc で data のモデルを実行する")
    mo.hstack([run_omc, mo.md("omc あり" if dd.common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(dd, mo, run_omc):
    mo.stop(not (run_omc.value or dd.STRICT))
    assert dd.common.omc_path() or not dd.STRICT, "STRICT なのに omc が無い"
    mo.stop(dd.common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録を読む。"))
    _checks = dd.data_live_all() + dd.ext_live_all() + dd.guarded('data（版で変わる形）', dd.data_live_version_dependent) + dd.guarded('ext（版で変わる形）', dd.ext_live_version_dependent)
    _n, _bad = dd.require(_checks)
    _version = dd.O.omc_version()
    mo.md("\n".join([
        f"**実行した（この機械の omc {_version}）**: {_n} 件の量を、厳密解と比べた。合わなかったのは {_bad} 件。",
        "",
        *[dd.describe(c) for c in dd.failures(_checks)],
        "",
        "教材の数値の根拠にはしない。根拠は記録（手元の 1.28.0-dev.beta.2）と、main に入ったあとの CI の run。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - サーモスタットの事象: [L1-3 離散事象の書き方](../../book/deep-dive/language/l1-3-discrete-events.md)
    - 気象ファイルを表として読む: [hvac L3-6](../../book/deep-dive/hvac/l3-6-weather-reader.md)
    - 外部関数: [L3-3](../../book/deep-dive/language/l3-3-external-functions.md)
    - 確かめる問い: [exercises/data.md](../../book/deep-dive/language/exercises/data.md)
    """)
    return


if __name__ == "__main__":
    app.run()
