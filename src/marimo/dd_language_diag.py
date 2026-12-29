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
    # 診断を読み、式と未知数の対応を確かめる

    ページ: [L1-5 エラーと警告の読み方と最小例への縮小](../../book/deep-dive/language/l1-5-read-diagnostics.md)・[L2-8 式の過不足と構造的特異](../../book/deep-dive/language/l2-8-singular-systems.md)。確かめる問い: [exercises/diag.md](../../book/deep-dive/language/exercises/diag.md)。

    - 動かすもの: モデルの選択（診断を段ごとに読む）、式と未知数の対応表（最大マッチング）、omc のボタン（モデルを実際に動かす）。
    - 見るもの: 診断が出る段（読み込み・検査・翻訳と実行）、式と変数の数、縮小の各段、最大マッチングと割り当てられない未知数・式の候補。
    - 確かめること: 壊れ方の種類ごとに出る段が違う。式の数と変数の数が合っていても、最大マッチングが数より小さければ解けない。omc が名指しする 1 つの変数は、候補の 1 つにすぎない。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _d = dd.read_json("diag", "diag.json")
    _kinds = [("BrokenSyntax", "読み込み"), ("BrokenName", "検査"), ("BrokenType", "検査"), ("ReduceFull", "検査は通り、翻訳で停止"), ("BrokenAssert", "実行"), ("WarnStart", "翻訳（警告）")]
    _lines = ["| モデル | 出た段 | 診断の最初の文（omc 1.28.0-dev.beta.2） | 結果 |", "| --- | --- | --- | --- |"]
    for _m, _stage in _kinds:
        _x = _d[_m]
        _text = (_x["diag"] or _x["sim_messages"]).splitlines()
        _first = next((l for l in _text if "assertion" in l or "Error" in l or "Warning" in l), _text[0] if _text else "").replace("|", "/")[:90]
        _lines.append(f"| {_m} | {_stage} | {_first} | {'出た' if _x['produced_result'] else '出ない'} |")
    mo.md("\n".join([
        "## スライド 1: 同じ室に誤りを 1 つずつ入れる",
        "",
        "読み込み・検査・翻訳と実行のどの段で出るかは、誤りの種類で決まる。診断は 1 行が `[ファイル:行:列-行:列:writable] Error: 文`。最初の `Error:` から直す。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _c = {r["model"]: r for r in dd.read_rows("diag", "counts.csv")}
    _steps = [("0", "ReduceFull"), ("1", "ReduceHalf"), ("2", "ReduceMin"), ("切る", "ReduceCut")]
    _lines = ["| 段 | モデル | 行 | 式・変数 | 結果 |", "| --- | --- | --- | --- | --- |"]
    for _s, _m in _steps:
        _lines.append(f"| {_s} | {_m} | {dd.DG.code_lines(_m)} | {_c[_m]['equations']}・{_c[_m]['variables']} | {'出る' if _c[_m]['has_result'] == 'True' else '出ない'} |")
    mo.md("\n".join([
        "## スライド 2: 最小例へ縮める",
        "",
        "縮めるたびに、同じ誤りが出ているか（`Too few equations`、式と変数の差が 1）を確かめる。誤りが消えた側に、原因は無い。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lines = ["| モデル | 式 | 未知数 | 最大マッチング | 未知数の候補 | 余る式の候補 |", "| --- | --- | --- | --- | --- | --- |"]
    for _row in dd.diag_structure_rows(["SingFixed", "SingFew", "SingMany", "SingSquare", "ConnOk", "ConnForgot", "ConnDoubleFix"]):
        _lines.append("| " + " | ".join(str(x) for x in _row) + " |")
    mo.md("\n".join([
        "## スライド 3: 式と未知数の対応（最大マッチング）",
        "",
        "式を未知数に 1 対 1 に割り当てたときの最大の数。式・未知数・マッチングが全部同じなら解ける。式と未知数の数が同じでも、マッチングが小さければ構造的に特異（`SingSquare`・`ConnDoubleFix`）。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    - 診断が名指しする変数は、割り当てられない未知数の候補の 1 つ。足りないのは、現れる式がいちばん少なく `der` を持たない変数（`TB`）の式だった。
    - `connect` は接続集合ごとに式を作る。つなぎ忘れは、`flow` の 0 の式が足されるので式の数が変わらず、診断も出ない。2 つの温度源を同じ接続集合につなぐと、数は合うのに特異になる。
    - 警告が出ても結果は出る。`start` だけの変数は、`start` が初期値に使われる。

    手を動かす所は、下の「対話」と「`.mo` の実行」。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    model = mo.ui.dropdown(options={m: m for m in dd.read_json("diag", "diag.json")}, value="Grow3", label="モデル")
    mo.vstack([mo.md("## 対話 1: 診断を段ごとに読む\n\n手元の omc（1.28.0-dev.beta.2）の記録。CI の 1.27.2 の文面は、run のログ（`LANG-DIAG|` の行）から取る。"), model])
    return (model,)


@app.cell(hide_code=True)
def _(dd, mo, model):
    _x = dd.read_json("diag", "diag.json")[model.value]
    _parts = []
    for _stage, _label in (("load", "読み込み（loadFile）"), ("check", "検査（checkModel）"), ("sim", "翻訳・ビルド・実行（simulate）")):
        _parts += [f"**{_label}**", "", "```text", _x["stages"][_stage] or "（診断なし）", "```", ""]
    mo.md("\n".join([
        f"式 {_x['equations'] if _x['equations'] is not None else '-'} 本、変数 {_x['variables'] if _x['variables'] is not None else '-'} 個。結果は{'出た' if _x['produced_result'] else '出ない'}。",
        "",
        "```text",
        _x["check_text"] or "（検査の文なし）",
        "```",
        "",
        *_parts,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    sing = mo.ui.dropdown(options={m: m for m in ("SingFixed", "SingFew", "SingMany", "SingSquare")}, value="SingSquare", label="2 室のモデル")
    mo.vstack([mo.md("## 対話 2: 式と未知数の対応表\n\n`.mo` の式から作った、式ごとの未知数。最大マッチングで、割り当てられない未知数と式の候補が決まる。"), sing])
    return (sing,)


@app.cell(hide_code=True)
def _(dd, mo, sing):
    _eqs, _inc, _unknowns = dd.DG.incidence_of(sing.value)
    _s = dd.DG.structure(sing.value)
    _lines = ["| 式 | 現れる未知数 |", "| --- | --- |"] + [f"| `{e}` | {'、'.join(row)} |" for e, row in zip(_eqs, _inc)]
    mo.md("\n".join([
        *_lines,
        "",
        f"式 {_s['equations']} 本、未知数 {_s['unknowns']} 個（{'、'.join(_unknowns)}）、最大マッチング {_s['matching']}。",
        f"割り当てられない未知数の候補: {'、'.join(_s['free_unknowns']) or 'なし'}。余る式の候補: {'、'.join('`' + e + '`' for e in _s['surplus_equations']) or 'なし'}。",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.diag_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## ページの数字との照合",
        "",
        "記録（`data/language-diag/`）が、厳密に決まる量と合っているかを見る。式と変数の数は `.mo` の式から作った対応表と、室の温度は指数の厳密解と、2 室の定常と壁の熱流は式の値と比べる。許容は experiment の Tolerance の 1000 倍。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 比べた量の数 | {_n} |",
        f"| 合わなかった数 | {_bad} |",
        f"| 許容 | {dd.tolerance_of('diag', 'Grow1'):.1e} |",
        "",
        *([dd.describe(c) for c in dd.failures(_checks)] or ["0 なら、記録は厳密に決まる量と合っている。"]),
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _p = dd.provenance("diag")
    mo.md("\n".join([
        "## `.mo` の実行: 19 のモデルを omc で動かす",
        "",
        "`src/Modelica/language-experiments/diag/` のモデルを 1 つずつ omc で検査し、実行する。正しいモデル 6 つは厳密解と比べ、壊したモデル 11 は「結果が出ない」と式・変数の数を見る。版で変わるかもしれない 2 つ（`BrokenAssert`・`WarnStart`）は、結果が出たときだけ値を見る。",
        "method は `dassl`、許容誤差と刻みは各モデルの experiment 注釈の値で、版の既定に任せない。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 記録した omc | {_p['omc']} |",
        "| CI の 1.27.2 | 式と変数の数・壊した例の「結果が出ない」・厳密解との差・QA・QB・熱流は合った。TA・TB・壁の両面の温度は csv に列が無く、値は読めていない（原因は【未確認】） |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    run_omc = mo.ui.run_button(label="omc で diag のモデルを実行する")
    mo.hstack([run_omc, mo.md("omc あり" if dd.common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(dd, mo, run_omc):
    mo.stop(not (run_omc.value or dd.STRICT))
    assert dd.common.omc_path() or not dd.STRICT, "STRICT なのに omc が無い"
    mo.stop(dd.common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録を読む。"))
    _checks = dd.diag_live_all() + dd.guarded('diag（版で変わる形）', dd.diag_live_version_dependent)
    _n, _bad = dd.require(_checks)
    _version = dd.O.omc_version()
    mo.md("\n".join([
        f"**実行した（この機械の omc {_version}）**: {_n} 件の量を、式から作った対応表の式・変数の数、厳密解、「結果が出ない」と比べた。合わなかったのは {_bad} 件。",
        "",
        *[dd.describe(c) for c in dd.failures(_checks)],
        "",
        "教材の数値の根拠にはしない。根拠は記録（手元の 1.28.0-dev.beta.2）と、CI の run のログ。",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 初期化の失敗のログ: L2-9（準備中）
    - 診断のフラグと版ごとの文面: L3-2（準備中）
    - 確かめる問い: [exercises/diag.md](../../book/deep-dive/language/exercises/diag.md)
    """)
    return


if __name__ == "__main__":
    app.run()
