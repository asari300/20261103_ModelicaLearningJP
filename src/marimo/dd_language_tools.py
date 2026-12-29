import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: 読むだけのページ（L3-5 ライブラリの規約、L3-7 OMEdit の使い方）と、記録を読むページ（L2-13 性能の測り方）のノート。動かすモデルは無く、OpenModelica も OMEdit も動かさない。対象は、手元の MSL 4.1.0 の写しを数えた記録と、手引きを数えた記録（data/language-tools/）と、手元で測った時間の記録（data/language-performance/。時間は版・機械・ほかの負荷で変わるので、ここでは測り直さず、記録を読む）


@app.cell(hide_code=True)
def _():
    import sys

    import marimo as mo
    import _common as common

    sys.path.insert(0, str(common.ROOT / "src/Python/language"))
    import performance as PF
    import tools as T

    return PF, T, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # ライブラリの規約と OMEdit の手引きを、記録から読む

    ページ: [L3-5 ライブラリの規約](../../book/deep-dive/language/l3-5-library-conventions.md)・[L3-7 OMEdit の使い方](../../book/deep-dive/language/l3-7-omedit.md)・[L2-13 性能の測り方](../../book/deep-dive/language/l2-13-performance.md)。確かめる問い: [exercises/tools.md](../../book/deep-dive/language/exercises/tools.md)。

    - 動かすもの: 名前の約束の判定、`package.order` の並びの判定、変換の規則の書き換え（文字列だけ）。
    - 見るもの: MSL 4.1.0 の写しを数えた記録、この教材のライブラリが約束を守るかの表、手引きを数えた記録。
    - 確かめること: MSL は 388 個の `package.order` を持ち、どれもフォルダの子を全部載せる。この教材のライブラリは、守る約束と守らない約束がある。OMEdit は動かしておらず、手引きに書いてあることだけを数えた。
    """)
    return


@app.cell(hide_code=True)
def _(T, mo):
    _c = {r["key"]: r for r in T.read_rows("msl_counts.csv")}
    _v = {r["key"]: r for r in T.read_rows("conversion.csv")}
    mo.md("\n".join([
        "## スライド 1: MSL 4.1.0 の写しを数えた",
        "",
        "手元の写しを数えた記録（読むだけ。MSL はここでは読まない）。",
        "",
        "| 数えたもの | 値 |",
        "| --- | --- |",
        f"| `package.order` と、`package.mo` を持つフォルダ | {_c['order_files']['value']}・{_c['package_mo_dirs']['value']} |",
        f"| `package.order` が子を全部載せる数 | {_c['order_lists_all_children']['value']} |",
        f"| `UsersGuide` を載せる `package.order` と、先頭に置く数 | {_c['guide_lists']['value']}・{_c['guide_first']['value']} |",
        f"| 関数以外の個別ファイルと、大文字始まり | {_c['other_files']['value']}・{_c['other_upper']['value']} |",
        f"| 変換スクリプトの行数と、行頭の呼び出し | {_v['script_lines']['value']}・{_v['calls_total']['value']} |",
    ]))
    return


@app.cell(hide_code=True)
def _(T, mo):
    _rows = T.read_rows("own_library.csv")
    _lines = ["| 約束 | この教材 | 判定 |", "| --- | --- | --- |"]
    _lines += [f"| {r['convention']} | {r['ours']} | {r['status']} |" for r in _rows]
    mo.md("\n".join([
        "## スライド 2: この教材のライブラリは、どこまで守るか",
        "",
        "`ModelicaLearningJP` と `ThermalPlant` を、ファイルから計算した記録。直していない。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(T, mo):
    _c = {r["key"]: r for r in T.read_rows("omedit_counts.csv")}
    mo.md("\n".join([
        "## スライド 3: OMEdit の手引きを数えた",
        "",
        "動かしていない。手引きの取得した本文の見出しと項目を数えた（画面を数えたものではない）。",
        "",
        "| 数えたもの | 値 |",
        "| --- | --- |",
        f"| ブラウザ・perspective | {_c['browsers']['value']}・{_c['perspectives']['value']} |",
        f"| メニューの節・Simulation メニューの項目 | {_c['menus']['value']}・{_c['simulation_menu_items']['value']} |",
        f"| 誤りの種類・実行の段 | {_c['message_kinds']['value']}・{_c['simulation_phases']['value']} |",
        f"| 本文に `Placement`・`HideResult`・`connect(` が出てくる回数 | {_c['guide_Placement']['value']}・{_c['guide_HideResult']['value']}・{_c['guide_connect_call']['value']} |",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    - 命名の約束は MSL の文書で、仕様は決めない。クラスは大文字、関数・変数は小文字で始める。
    - `package.order` は順を保つための置き物で、載せ方が子と合わないと、順は道具しだいになる。
    - `uses` は使う版を宣言し、`conversion` は上げ方を宣言する。変換スクリプトは名前の変更を書き換え、できないものは通知する。
    - 図の操作が書き換える注記の組は、手引きの章に無い。確かめていない。
    - 手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(T, mo):
    kind = mo.ui.dropdown(options=list(T.FIRST_LETTER), value="クラス", label="名前の種類")
    name = mo.ui.dropdown(options=["Room", "room", "calcHeat", "CalcHeat", "T", "TOut", "heatPort_a", "SteadyState"], value="Room", label="名前")
    mo.vstack([mo.md("## 対話 1: 名前の約束\n\n種類と名前を選ぶ。MSL の `Conventions.mo` の 1 文字目の約束だけを見る。"), mo.hstack([kind, name])])
    return kind, name


@app.cell(hide_code=True)
def _(T, kind, mo, name):
    _ok, _why = T.name_verdict(kind.value, name.value)
    mo.md(f"{kind.value}の `{name.value}`: **{'守る' if _ok else '約束と違う'}**（{_why}）。")
    return


@app.cell(hide_code=True)
def _(T, mo):
    _order = [l.strip() for l in (T.PKG / "package.order").read_text(encoding="utf-8").splitlines() if l.strip()]
    variants = {"今のまま": _order, "逆の順": _order[::-1], "1 行を抜く": _order[1:], "余計な名前を足す": _order + ["Extra"]}
    pick = mo.ui.dropdown(options=list(variants), value="今のまま", label="package.order の形")
    mo.vstack([mo.md("## 対話 2: package.order\n\n`ModelicaLearningJP` の `package.order` を替えたとき、仕様 13.4.1 がどう扱うか。"), pick])
    return pick, variants


@app.cell(hide_code=True)
def _(T, mo, pick, variants):
    _classes = variants["今のまま"]
    mo.md(f"**{pick.value}**: {T.order_verdict(variants[pick.value], _classes)}。")
    return


@app.cell(hide_code=True)
def _(T, mo):
    samples = {
        "convertClass": ("Modelica.Blocks.Sources.Clock clk;", ("Modelica.Blocks.Sources.Clock", "Modelica.Blocks.Sources.ContinuousClock")),
        "convertElement": ("Modelica.Media.Water.WaterIF97_base.BaseProperties props(R=287);", ("Modelica.Media.Water.WaterIF97_base.BaseProperties", "R", "R_s")),
        "convertModifiers": ("Modelica.Magnetic.FluxTubes.Basic.LeakageWithCoefficient leak;", ("Modelica.Magnetic.FluxTubes.Basic.LeakageWithCoefficient", "c_usefulFlux=0.7")),
        "convertModifiers（書いてある値が優先）": ("Modelica.Magnetic.FluxTubes.Basic.LeakageWithCoefficient leak(c_usefulFlux=0.5);", ("Modelica.Magnetic.FluxTubes.Basic.LeakageWithCoefficient", "c_usefulFlux=0.7")),
    }
    rule = mo.ui.dropdown(options=list(samples), value="convertClass", label="変換の規則")
    mo.vstack([mo.md("## 対話 3: 変換の規則の書き換え\n\n変換スクリプトの実例の規則を、1 行のモデルに当てる。文字列の置き換えで、omc の変換ではない。"), rule])
    return rule, samples


@app.cell(hide_code=True)
def _(T, mo, rule, samples):
    _text, _args = samples[rule.value]
    _kind = rule.value.split("（")[0]
    mo.md("\n".join([
        f"- 前: `{_text}`",
        f"- 後: `{T.apply_rule(_kind, _text, *_args)}`",
    ]))
    return


@app.cell(hide_code=True)
def _(T, mo):
    _c = {r["key"]: int(r["value"]) for r in T.read_rows("msl_counts.csv")}
    _v = {r["key"]: int(r["value"]) for r in T.read_rows("conversion.csv")}
    _checks = {
        "package.order の数 = package.mo を持つフォルダの数": _c["order_files"] == _c["package_mo_dirs"],
        "UsersGuide を載せる 21 個は先頭に置く": _c["guide_first"] == _c["guide_lists"],
        "変換の呼び出しの合計 = 4 つの関数の和": _v["calls_total"] == sum(_v[k] for k in ("convertClass", "convertElement", "convertModifiers", "convertMessage")),
        "この教材の表は、ファイルから計算し直した値と同じ": [list(r.values()) for r in T.read_rows("own_library.csv")] == [list(r) for r in T.own_rows()],
    }
    mo.md("\n".join([
        "## ページの数字との照合",
        "",
        "記録の中の関係と、この教材のライブラリの表（ファイルから計算し直した）を見る。",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        *[f"| {k} | {'合う' if v else '合わない'} |" for k, v in _checks.items()],
    ]))
    assert all(_checks.values()), [k for k, v in _checks.items() if not v]
    return


@app.cell(hide_code=True)
def _(PF, mo):
    _rows = PF.read_runs()
    size = mo.ui.dropdown(options=sorted({r["N"] for r in PF.runs_of(_rows, group="size")}, key=int), value="200", label="壁の大きさ N")
    mo.vstack([mo.md("## 性能 対話 1: 大きさと、段ごとの時間\n\n記録した 3 回の中央値と、3 回の開きを見る。手元の機械・手元の版の値で、測り直さない。"), size])
    return (size,)


@app.cell(hide_code=True)
def _(PF, mo, size):
    _rows = PF.read_runs()
    _rep = PF.repeats(_rows, group="size", N=size.value)
    _top = max(_rep[k][0] for k in PF.STAGES)
    _lines = ["| 段 | 中央値 (s) | | 3 回の開き |", "| --- | --- | --- | --- |"]
    _lines += [f"| {k} | {_rep[k][0]:.4g} | {PF.bar(_rep[k][0], _top)} | {_rep[k][1]:.0%} |" for k in PF.STAGES]
    mo.md("\n".join([
        f"N = {size.value}: 全体 {_rep['timeTotal'][0]:.4g} s。刻み {_rep['steps'][0]:.0f}、右辺の呼び出し {_rep['f_calls'][0]:.0f}、結果の行 {_rep['rows'][0]:.0f}。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(PF, mo):
    _rows = PF.read_runs()
    _opts = {lab: where for lab, where in PF.distinct(_rows).values() if where["group"] != "size" or where["N"] == "200"}
    setting = mo.ui.dropdown(options=_opts, value=next(iter(_opts)), label="N = 200 の設定")
    mo.vstack([mo.md("## 性能 対話 2: 書き方・method・許容・結果ファイル・C の旗\n\n同じ壁 200 層を、設定を替えて動かした記録。"), setting])
    return (setting,)


@app.cell(hide_code=True)
def _(PF, mo, setting):
    _rows = PF.read_runs()
    _rep = PF.repeats(_rows, **setting.value)
    _n = len(PF.runs_of(_rows, **setting.value))
    _top = max(_rep[k][0] for k in PF.STAGES)
    _lines = ["| 段 | 中央値 (s) | |", "| --- | --- | --- |"] + [f"| {k} | {_rep[k][0]:.4g} | {PF.bar(_rep[k][0], _top)} |" for k in PF.STAGES]
    mo.md("\n".join([f"{_n} 回の中央値。刻み {_rep['steps'][0]:.0f}、結果の行 {_rep['rows'][0] if 'rows' in _rep else float('nan'):.0f}。", "", *_lines]))
    return


@app.cell(hide_code=True)
def _(PF, mo):
    stage = mo.ui.dropdown(options=list(PF.TIMES), value="timeSimulation", label="見る段")
    mo.vstack([mo.md("## 性能 対話 3: 3 回の繰り返し\n\n同じ実行を 3 回繰り返した値と、中央値・開き。最初の 1 回が遅いとは限らない。"), stage])
    return (stage,)


@app.cell(hide_code=True)
def _(PF, mo, stage):
    _rows = PF.read_runs()
    _lines = ["| N | 1 回目 (s) | 2 回目 (s) | 3 回目 (s) | 中央値 (s) | 開き |", "| --- | --- | --- | --- | --- | --- |"]
    for _n in sorted({r["N"] for r in PF.runs_of(_rows, group="size")}, key=int):
        _v = [float(r[stage.value]) for r in PF.runs_of(_rows, group="size", N=_n)]
        _m, _s = PF.median_and_spread(_v)
        _lines.append(f"| {_n} | " + " | ".join(f"{x:.4g}" for x in _v) + f" | {_m:.4g} | {_s:.0%} |")
    mo.md("\n".join(_lines))
    return


@app.cell(hide_code=True)
def _(PF, mo):
    _rows = PF.read_runs()
    _sizes = sorted({int(r["N"]) for r in PF.runs_of(_rows, group="size")})
    _eq = {int(n): int(PF.runs_of(_rows, group="size", N=str(n))[0]["equations"]) for n in _sizes}
    _checks = {
        "段の時間の和は、全体の時間以下（全部の実行）": all(PF.stage_sum({k: float(r[k]) for k in PF.TIMES}) <= float(r["timeTotal"]) for r in _rows),
        "式の数は N の一次式（N の 4 通りで、同じ差の割合）": len({(_eq[b] - _eq[a]) / (b - a) for a, b in zip(_sizes, _sizes[1:])}) == 1,
        "どの実行も結果が出た": all(r["ok"] == "1" for r in _rows),
    }
    mo.md("\n".join([
        "## 性能: 記録の中の関係",
        "",
        "時間の値は版・機械・ほかの負荷で変わるので照合しない。版に依らない関係だけを見る。",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        *[f"| {k} | {'合う' if v else '合わない'} |" for k, v in _checks.items()],
    ]))
    assert all(_checks.values()), [k for k, v in _checks.items() if not v]
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 次に読む

    - 注記の働きと `uses`: [L1-4](../../book/deep-dive/language/l1-4-annotations.md)。文書の置き場: [L3-4](../../book/deep-dive/language/l3-4-documentation.md)
    - パッケージと版の要求: [06 設計](../../book/chapters/06-design.md)・[07 MSL](../../book/chapters/07-msl.md)
    - 確かめる問い: [exercises/tools.md](../../book/deep-dive/language/exercises/tools.md)
    """)
    return


if __name__ == "__main__":
    app.run()
