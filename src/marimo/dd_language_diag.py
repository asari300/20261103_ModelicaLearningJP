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
    # 診断を読み、式と未知数の対応と、初期条件の数を確かめる

    ページ: [L1-5 エラーと警告の読み方と最小例への縮小](../../book/deep-dive/language/l1-5-read-diagnostics.md)・[L2-8 式の過不足と構造的特異](../../book/deep-dive/language/l2-8-singular-systems.md)・[L2-9 初期化の失敗を読む](../../book/deep-dive/language/l2-9-init-failures.md)・[L3-2 診断のフラグと版ごとの文面](../../book/deep-dive/language/l3-2-diag-flags.md)。確かめる問い: [exercises/diag.md](../../book/deep-dive/language/exercises/diag.md)。

    - 動かすもの: モデルの選択（診断を段ごとに読む）、式と未知数の対応表（最大マッチング）、初期化の例と旗の選択、omc のボタン（モデルを実際に動かす）。
    - 見るもの: 診断が出る段（読み込み・検査・翻訳と実行）、式と変数の数、縮小の各段、最大マッチングと割り当てられない未知数・式の候補、初期条件の数（与えた条件 − 状態）と警告の語、旗（`-d=`・`-lv=`）が足す行、版で変わる診断。
    - 確かめること: 壊れ方の種類ごとに出る段が違う。式の数と変数の数が合っていても、最大マッチングが数より小さければ解けない。omc が名指しする 1 つの変数は、候補の 1 つにすぎない。初期条件の数が状態の数と違うと、警告か失敗になる。旗は結果の値を変えず、診断だけを増やす。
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
def _(dd, mo):
    _lines = ["| 例 | 与えた条件 − 状態 | 警告の語 | 結果 |", "| --- | --- | --- | --- |"]
    for _r in dd.read_rows("diag", "init_cases.csv"):
        if _r["options"] or _r["flags"]:
            continue
        _words = [w for w, k in (("not fully specified", "says_not_fully"), ("over specified", "says_over"), ("inconsistent", "says_inconsistent"), ("non-linear system の失敗", "says_nls_failed")) if _r[k] == "True"]
        _lines.append(f"| {_r['model']}({_r['mods']}) | {int(_r['given']) - int(_r['states']):+d} | {'・'.join(_words) or 'なし'} | {'出る' if _r['has_result'] == 'True' else '出ない'} |")
    mo.md("\n".join([
        "## スライド 4: 初期条件の数を数える（L2-9）",
        "",
        "与えた条件は、`fixed = true` を付けた連続の変数と、`initial equation` の式の数の和。状態の数との差が負なら足りず（`not fully specified`）、正なら多すぎる（`over specified`）。多くても矛盾しなければ走り、矛盾すれば `inconsistent` で結果が出ない。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _d = dd.read_json("diag", "init_diag.json")
    _rows = ["| 旗 | 付ける所 | 例 | 足される行 |", "| --- | --- | --- | --- |"]
    _first = lambda s: next((l for l in s.splitlines() if l.strip() and "dassl" not in l and "deprecated" not in l), "").replace("|", "/")[:100]
    for _flag, _where, _label, _key in (("-d=initialization", "setCommandLineOptions（コンパイル）", "few_d", "sim"), ("-lv=LOG_INIT", "simulate の simflags（実行）", "few_lv", "messages"),
                                         ("-lv=LOG_NLS", "simulate の simflags（実行）", "nl_none_nls", "messages")):
        _text = _d[_label]["stages"]["sim"] if _key == "sim" else _d[_label]["sim_messages"]
        _rows.append(f"| `{_flag}` | {_where} | {_d[_label]['model']}({_d[_label]['mods']}) | {_first(_text)} |")
    mo.md("\n".join([
        "## スライド 5: 旗が足す診断（L3-2）",
        "",
        "`-d=` はコンパイルの診断、`-lv=` は実行のログを増やす。旗は結果の値を変えない。旗の案内（`no suitable start values`）は、原因とは限らない。",
        "",
        *_rows,
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    - 診断が名指しする変数は、割り当てられない未知数の候補の 1 つ。足りないのは、現れる式がいちばん少なく `der` を持たない変数（`TB`）の式だった。
    - `connect` は接続集合ごとに式を作る。つなぎ忘れは、`flow` の 0 の式が足されるので式の数が変わらず、診断も出ない。2 つの温度源を同じ接続集合につなぐと、数は合うのに特異になる。
    - 警告が出ても結果は出る。`start` だけの変数は、`start` が初期値に使われる。
    - `initial equation` が決めた変数の `start` は推測値にとどまる。代数変数に `fixed = true` を付けると、式と矛盾する。非線形の初期の式は、`start` が解を選び、解が無ければ `start` を変えても直らない。
    - 手元の版が止める形を、ほかの版が止めるとは限らない。文面は版で変わるので、鍵の語と数で照合する。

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
    _labels = [r["label"] for r in dd.read_rows("diag", "init_cases.csv")]
    init_case = mo.ui.dropdown(options={l: l for l in _labels}, value="few_d", label="初期化の例（旗つきを含む）")
    mo.vstack([mo.md("## 対話 3: 初期化の失敗と旗\n\n手元の omc（1.28.0-dev.beta.2）の記録。`few_d` は `-d=initialization`、`few_lv` は `-lv=LOG_INIT`、`nl_none_nls` は `-lv=LOG_NLS` を付けた実行。"), init_case])
    return (init_case,)


@app.cell(hide_code=True)
def _(dd, init_case, mo):
    _x = dd.read_json("diag", "init_diag.json")[init_case.value]
    _c = {r["label"]: r for r in dd.read_rows("diag", "init_cases.csv")}[init_case.value]
    mo.md("\n".join([
        f"{_x['model']}（変更: {_x['mods'] or 'なし'}、コンパイルの旗: {_x['options'] or 'なし'}、実行の旗: {_x['flags'] or 'なし'}）。与えた条件 {_c['given']}・状態 {_c['states']}。結果は{'出た' if _x['produced_result'] else '出ない'}。",
        "",
        "**翻訳（simulate の診断）**",
        "",
        "```text",
        _x["stages"]["sim"] or "（診断なし）",
        "```",
        "",
        "**実行のログ（messages）**",
        "",
        "```text",
        _x["sim_messages"] or "（なし）",
        "```",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.diag_record_checks() + dd.diag_init_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## ページの数字との照合",
        "",
        "記録（`data/language-diag/`）が、厳密に決まる量と合っているかを見る。式と変数の数は `.mo` の式から作った対応表と、室の温度は指数の厳密解と、2 室の定常と壁の熱流は式の値と比べる。初期化の例は、与えた条件と状態の数の差と警告の語、初期値、厳密解（2 状態の固有値分解・4 次式の根）との差を比べる。許容は experiment の Tolerance の 1000 倍。",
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
        "## `.mo` の実行: 24 のモデルを omc で動かす",
        "",
        "`src/Modelica/language-experiments/diag/` のモデルを 1 つずつ omc で検査し、実行する。正しいモデル 6 つは厳密解と比べ、壊したモデル 11 は「結果が出ない」と式・変数の数を見る。版で変わるかもしれない 2 つ（`BrokenAssert`・`WarnStart`）は、結果が出たときだけ値を見る。初期化の 5 つ（`Init*`）は、診断が出ない形（5 通り）だけ値を照合し、警告する・止める形（7 通り）と旗つきの実行（3 通り）は、値と文面を `LANG-DIAG` に出すだけにする。",
        "method は `dassl`、許容誤差と刻みは各モデルの experiment 注釈の値で、版の既定に任せない。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 記録した omc | {_p['omc']} |",
        "| CI の 1.27.2 | 式と変数の数・壊した例の「結果が出ない」・厳密解との差・QA・QB・熱流は合った。TA・TB・壁の両面の温度は csv に列が無く、値は読めていない（原因は【未確認】）。初期化の `Init*` も 1.27.2 で動き、診断の鍵の語と値は手元と同じだった（違いは検査の数の行と `LOG_NLS` の関数評価の回数） |",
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
    _checks = dd.diag_live_all() + dd.guarded('diag（版で変わる形）', dd.diag_live_version_dependent) + dd.guarded('diag の初期化', dd.diag_init_live_all) + dd.guarded('diag の初期化（版で変わる形・旗）', dd.diag_init_observe)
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

    - 初期化の失敗のログ: [L2-9](../../book/deep-dive/language/l2-9-init-failures.md)
    - 診断のフラグと版ごとの文面: [L3-2](../../book/deep-dive/language/l3-2-diag-flags.md)
    - 確かめる問い: [exercises/diag.md](../../book/deep-dive/language/exercises/diag.md)
    """)
    return


if __name__ == "__main__":
    app.run()
