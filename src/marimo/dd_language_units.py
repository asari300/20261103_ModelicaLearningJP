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
    # 注釈は何を決めるか、単位の型は何を決めるか、Documentation はどう書くか

    ページ: [L1-4 annotation の読み方](../../book/deep-dive/language/l1-4-annotations.md)・[L2-5 単位と displayUnit](../../book/deep-dive/language/l2-5-units-displayunit.md)・[L3-4 Documentation 注釈](../../book/deep-dive/language/l3-4-documentation.md)。確かめる問い: [exercises/annot.md](../../book/deep-dive/language/exercises/annot.md)。

    - 動かすもの: 設定温度の選択（K で書いた値と、22 を K と読んだ罠の室温。閉じた式）、heater 出力 Q の選択（`-override` の厳密解）、Documentation を書いたクラスの選択（.mo の文字列とタグの数）、omc のボタン（モデルを実際に動かす）。
    - 見るもの: 注釈だけが違う同じ式の部屋の結果（式と変数の数、T の最大差）、`displayUnit` を替えた部屋の結果、度 C と K を取り違えた室温。
    - 確かめること: 式を変えない注釈は結果を変えない。`displayUnit` は結果の csv の値を変えない。単位の検査は 22 を度 C と取り違えた誤りを見つけない。`Documentation` の info・revisions は、書いた文字列のまま取り出せ、式も結果も変えない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _counts = {r["model"] + r["flags"]: r for r in dd.read_rows("annot", "counts.csv")}
    _acc = {r["model"]: r for r in dd.read_rows("annot", "accuracy.csv")}
    _hide = {r["model"] + r["flags"]: r for r in dd.read_rows("annot", "hide.csv")}
    _lines = ["| モデル | 付けた注釈 | 式 | 変数 | T の最大誤差 | AnnotPlain との最大差 | Qloss の列 |", "| --- | --- | --- | --- | --- | --- | --- |"]
    _what = {"AnnotPlain": "experiment と uses だけ", "AnnotRich": "Documentation・Icon・Placement・Dialog・choices", "AnnotHide": "HideResult = true（Qloss）",
             "AnnotEval": "Evaluate = true（Q）", "AnnotVendor": "`__Acme_tool`（存在しない道具）", "AnnotNoExp": "experiment なし"}
    for _m, _w in _what.items():
        _c, _a = _counts[_m], _acc[_m]
        _h = _hide.get(_m)
        _lines.append(f"| {_m} | {_w} | {_c['equations']} | {_c['variables']} | {float(_a['max_T_error_all_rows']):.1e} | {float(_h['max_T_difference_vs_AnnotPlain']) if _h else 0.0:.1e} | {'在る' if 'Qloss' in _c['columns'].split() else '無い'} |")
    mo.md("\n".join([
        "## スライド 1: 式を変えない注釈は、式も結果も変えない",
        "",
        "同じ式の部屋（`C dT/dt = Q - Qloss`、`Qloss = G (T - Tout)`）に、注釈だけを替えて付けた。式と変数の数は同じで、T は閉じた式（`Tinf (1 - exp(-G t / C))`）と全部の行で合う。`HideResult = true` だけが、結果の列（Qloss）を消した（手元の記録）。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lines = ["| モデル | 場合 | stopTime | 区間数 | tolerance | 最後の時刻 |", "| --- | --- | --- | --- | --- | --- |"]
    for _r in dd.read_rows("annot", "experiment.csv"):
        _lines.append(f"| {_r['model']} | {_r['case']} | {_r['stopTime']} | {_r['numberOfIntervals']} | {_r['tolerance']} | {float(_r['last_time']):g} |")
    _o = {r["model"]: r for r in dd.read_rows("annot", "override.csv")}
    mo.md("\n".join([
        "## スライド 2: experiment の既定と、Evaluate = true の `-override`",
        "",
        "`simulate` に引数を渡さないと、omc はモデルの `experiment` を使った。`stopTime` だけ渡すと、そこだけが変わった。`experiment` が無いモデルは、omc 自身の既定（1 s、500 区間）だった。",
        "",
        *_lines,
        "",
        f"実行時の `-override=Q=1000` は、注釈のない Q では最後の T を {float(_o['AnnotPlain']['T_last']):.3f}（厳密解 {float(_o['AnnotPlain']['T_last_exact_Q1000']):.3f}）に変えた。`Evaluate = true` の Q では変わらず {float(_o['AnnotEval']['T_last']):.3f}（Q = 500 の値）で、警告が出た。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lines = ["| モデル | 最後の T（K） | 厳密解（K） | 最大誤差 | UnitRoomPlain との最大差 | 単位の警告 |", "| --- | --- | --- | --- | --- | --- |"]
    for _r in dd.read_rows("annot", "units.csv"):
        _exact = f"{float(_r['T_last_exact']):.4f}" if _r["T_last_exact"] else "-"
        _err = f"{float(_r['max_T_error_all_rows']):.1e}" if _r["max_T_error_all_rows"] else "-"
        _diff = f"{float(_r['max_T_difference_vs_UnitRoomPlain']):.1e}" if _r["max_T_difference_vs_UnitRoomPlain"] else "-"
        _lines.append(f"| {_r['model']} | {float(_r['T_last']):.4f} | {_exact} | {_err} | {_diff} | {'あり' if _r['inconsistent_warning'] == 'True' else 'なし'} |")
    mo.md("\n".join([
        "## スライド 3: displayUnit を替えても結果は同じ、度 C の罠は検査に掛からない",
        "",
        "`UnitRoomDegC`・`UnitRoomDegF` は `displayUnit` を替えただけで、結果の csv の T は K のまま同じ。`UnitTrapWrong` は設定温度に 22 を書き（度 C のつもり）、K と読まれて室温が約 34 K に向かった。単位の検査は、これを見つけなかった。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _runs = {r["model"]: r for r in dd.read_rows("annot", "doc_runs.csv")}
    _lines = ["| モデル | 付けたもの | 式 | 変数 | T の最大誤差 | AnnotPlain との最大差 |", "| --- | --- | --- | --- | --- | --- |"]
    for _m, _w in {"AnnotPlain": "Documentation なし", "DocRoom": "info（HTML 5 種）・revisions", "DocPkg.Room": "パッケージの中の部屋（info・revisions）"}.items():
        _r = _runs[_m]
        _lines.append(f"| {_m} | {_w} | {_r['equations']} | {_r['variables']} | {float(_r['max_T_error_all_rows']):.1e} | {_r['max_T_difference_vs_AnnotPlain'] or '-'} |")
    _doc = {r["class"]: r for r in dd.read_rows("annot", "doc.csv")}
    _api = ["| クラス | .mo の info の文字数 | 取り出した文字数 | 同じか | revisions の同じか | クラスの `Documentation` の名前 |", "| --- | --- | --- | --- | --- | --- |"]
    for _c, _r in _doc.items():
        _api.append(f"| {_c} | {_r['source_info_chars']} | {_r['api_info_chars']} | {'同じ' if _r['info_equal'] == 'True' else '違う'} | {'同じ' if _r['revisions_equal'] == 'True' else '違う'} | {_r['modifier_names'] or '-'} |")
    mo.md("\n".join([
        "## スライド 4: Documentation は式を変えず、書いた文字列のまま取り出せる",
        "",
        "同じ式の部屋に、HTML の `info` と `revisions` を書いた。式・変数・結果は `Documentation` の無い `AnnotPlain` と変わらない（手元の記録）。構文の誤り（`\\` の無い `\"`）の `BrokenDoc` は、結果を出さなかった。",
        "",
        *_lines,
        "",
        "`getDocumentationAnnotation` が返す 3 つの文字列を `writeFile` でファイルに書き、`.mo` に書いた文字列（`\\\"` を `\"` に戻したもの）と比べた。3 つ目（`infoHeader`）は、どのクラスでも空だった。存在しないクラスは、エラーではなく空の 3 つ組を返した。",
        "",
        *_api,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _src = {**dd.AN.documentation_sources("DocRoom"), **dd.AN.documentation_sources("DocPkg")}
    doc_class = mo.ui.dropdown(options=list(_src), value="DocRoom", label="クラス")
    mo.vstack([mo.md("## 対話 3: Documentation を書いたクラスの info\n\n`.mo` に書いた info を読み直した文字列と、HTML のタグの数。omc は使わない。"), doc_class])
    return (doc_class,)


@app.cell(hide_code=True)
def _(dd, doc_class, mo):
    _s = {**dd.AN.documentation_sources("DocRoom"), **dd.AN.documentation_sources("DocPkg")}[doc_class.value]
    _c = dd.AN.html_counts(_s["info"])
    mo.md("\n".join([
        f"`{doc_class.value}` の info は {len(_s['info'])} 文字、revisions は {len(_s['revisions'])} 文字。",
        "",
        "```html",
        _s["info"],
        "```",
        "",
        "タグの数: " + "、".join(f"`<{k}>` {v}" for k, v in _c.items() if v) + "。`href` の `\"` は、`.mo` では `\\\"` と書いてある。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    - 注釈は、式の外の欄。Documentation・Icon・Placement・Dialog・choices は、式と変数の数も結果も変えない。
    - `experiment`・`HideResult`・`Evaluate`・`__OpenModelica_simulationFlags` は、道具のふるまいを変える。仕様が決めるのは意味の提案で、効き方は道具と版で違う。
    - `unit` は式で使う単位、`displayUnit` は表示の既定。`displayUnit` を替えても式と結果は変わらない。
    - `Documentation(info = "<html>…", revisions = "<html>…")` は人が読む欄。文字列の中の `"` は `\\"` と書く。式も結果も変わらず、`getDocumentationAnnotation` で書いた文字列のまま取り出せる。
    - 単位の検査は、式の単位の整合を見る。数値に 273.15 を足し忘れた誤りは、単位が合っているので見つからない。
    - 版で変わる所（列が消えるか、`-override` が効くか、単位の警告が出るか）は、CI の 1.27.2 の結果をログで読む。

    手を動かす所は、下の「対話」と「`.mo` の実行」。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    setpoint = mo.ui.dropdown(options={f"{c:g} 度 C を K で書く（{k:.2f} K）": c for c, k, _t, _tc in dd.annot_unit_rows()[:-1]} | {"22 をそのまま書く（K と読まれる）": -1.0},
                              value="22 度 C を K で書く（295.15 K）", label="設定温度")
    mo.vstack([mo.md("## 対話 1: 設定温度と、最後の室温\n\n外気 0 度 C（273.15 K）、heater の利得 1000 W/K、壁 50 W/K の部屋が、2000 s 後に着く室温。閉じた式。omc は使わない。"), setpoint])
    return (setpoint,)


@app.cell(hide_code=True)
def _(dd, mo, setpoint):
    _v = setpoint.value
    _tset = dd.AN.TSET_WRONG if _v < 0 else dd.AN.ZERO_C + _v
    _t = dd.AN.unit_room_exact(dd.AN.USTOP, _tset)
    mo.md("\n".join([
        f"設定温度の値 {_tset:.2f}（単位 K）→ 2000 s 後の室温は {_t:.2f} K、{dd.AN.to_celsius(_t):.2f} 度 C。",
        "",
        "室温は設定温度に届かない（壁から逃げる分の偏差が残る）。22 をそのまま書くと、室温は約 34 K（約 -239 度 C）へ向かい、heater の出力は大きな負の値になる。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    heat = mo.ui.dropdown(options={f"Q = {q} W": float(q) for q in (250, 500, 1000, 2000)}, value="Q = 1000 W", label="heater 出力 Q（-override の値）")
    mo.vstack([mo.md("## 対話 2: `-override=Q=...` の厳密解\n\n`Evaluate` の無い Q を実行時に替えたとき、20000 s 後の室温。閉じた式。"), heat])
    return (heat,)


@app.cell(hide_code=True)
def _(dd, heat, mo):
    _q = heat.value
    mo.md("\n".join([
        f"Q = {_q:g} W のとき、20000 s 後の室温は {dd.AN.room_exact(dd.AN.STOP, _q):.4f} 度 C（平衡は {dd.AN.TOUT + _q / dd.AN.G:g} 度 C）。",
        "",
        "`Evaluate = true` の Q では、手元の omc はこの値を使わず、Q = 500 W の値のままだった（警告つき）。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.annot_record_checks() + dd.doc_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## ページの数字との照合",
        "",
        "記録（`data/language-annot/`）が、厳密に決まる量と合っているかを見る。式と変数の数、T の閉じた式との最大誤差、注釈だけが違うモデルどうしの最大差、単位の型の部屋の厳密解、`Documentation` の文字列（`.mo` に書いた数と、取り出した数）。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 比べた量の数 | {_n} |",
        f"| 合わなかった数 | {_bad} |",
        f"| 単位の型の部屋の T の許容 | {dd.ANNOT_UNIT_TOL:.0e} K |",
        "",
        *([dd.describe(c) for c in dd.failures(_checks)] or ["0 なら、記録は厳密に決まる量と合っている。"]),
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _p = dd.provenance("annot")
    mo.md("\n".join([
        "## `.mo` の実行: annot のモデルを omc で動かす",
        "",
        "`src/Modelica/language-experiments/annot/` のモデルを 1 つずつ omc で検査し、実行する。必ず読むのは、式と変数の数、状態 T と計算された Qloss・Q の厳密解との差、同じ式のモデルどうしの T の差、旗・ベンダー・uses を付けた室の T、構文の誤りが結果を出さないこと。Documentation を付けた部屋（`DocRoom`・`DocPkg.Room`）も同じ形で、`BrokenDoc` は結果を出さないこと。",
        "列の消え方、`-override` の効き方、`experiment` の既定、単位の警告、`uses` の警告、旗の名前は、版で変わるので、起きたことを `LANG-DIAG` の行に出し、落とさない。`getDocumentationAnnotation` の戻り値のうち、info・revisions が書いた文字列と同じこと、クラスのコメント、`Documentation` の名前の一覧、`list` の `DocumentationClass` は、手元の 1.28.0-dev と CI の 1.27.2 で同じだったので必須（S281）。3 つ目の `infoHeader` は 1.27.2 で読んでいないので見ない。",
        "method は `dassl`（既定値の確認の実行だけ、method も omc に任せる）、許容誤差と刻みは各モデルの experiment 注釈の値。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 記録した omc | {_p['omc']} |",
        "| CI の 1.27.2 | 動いた。列・既定・警告の写しは `data/language-ci-1272/diag_run52495073518.csv`、Documentation の部屋と API の写しは `diag_run52521479302.csv`。Qloss・Q・旗の室の T の厳密解との照合も、必須に上げたあとの run で通った |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    run_omc = mo.ui.run_button(label="omc で annot のモデルを実行する")
    mo.hstack([run_omc, mo.md("omc あり" if dd.common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(dd, mo, run_omc):
    mo.stop(not (run_omc.value or dd.STRICT))
    assert dd.common.omc_path() or not dd.STRICT, "STRICT なのに omc が無い"
    mo.stop(dd.common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録を読む。"))
    _checks = dd.annot_live_all() + dd.doc_live_all() + dd.guarded('annot（版で変わる形）', dd.annot_live_version_dependent) + dd.guarded('doc の API', dd.doc_live_api)
    _n, _bad = dd.require(_checks)
    _version = dd.O.omc_version()
    mo.md("\n".join([
        f"**実行した（この機械の omc {_version}）**: {_n} 件の量を、厳密解・「結果が出ない」と比べた。合わなかったのは {_bad} 件。",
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

    - `Documentation` の中身の書き方: [L3-4 Documentation 注釈](../../book/deep-dive/language/l3-4-documentation.md)
    - 公称値 `nominal` と単位の型の置き方: [hvac L2-6](../../book/deep-dive/hvac/l2-6-nominal-values.md)
    - 確かめる問い: [exercises/annot.md](../../book/deep-dive/language/exercises/annot.md)
    """)
    return


if __name__ == "__main__":
    app.run()
