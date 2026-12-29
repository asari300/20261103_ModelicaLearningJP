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
    # 名前の解決と import、inner・outer と置換、媒体の構造: どの宣言が選ばれるかを値で確かめる

    ページ: [L2-3 名前の解決と import](../../book/deep-dive/language/l2-3-name-lookup.md)・[L2-4 inner・outer と置換の落とし穴](../../book/deep-dive/language/l2-4-inner-outer.md)・[L2-6 媒体の構造と選び方](../../book/deep-dive/language/l2-6-media-structure.md)。確かめる問い: [exercises/names.md](../../book/deep-dive/language/exercises/names.md)。

    - 動かすもの: モデルの選択（選ばれた宣言と診断の文）、時刻（部屋の温度の厳密解）、媒体と点の選択・圧力・温度（4 つの媒体の `h`・`d`・`cp`）、壊した媒体のモデルの選択、omc のボタン（モデルを実際に動かす）。
    - 見るもの: 同じ名前 `v` を 5 か所に宣言したパッケージで、`y = v` が何を読むか。近い `inner` を読む部屋の温度。壊したモデルの診断。同じ加熱を 4 つの媒体で動かした `h`・`d`・`cp` と、参照値との差。
    - 確かめること: 名前は、そのクラスの宣言、修飾つきの import、`.*` の import、外側のクラスの順に探される。`outer` は最も近い `inner` を読む。壊した例は結果が出ない。媒体の値は、版に依らない参照値と合う。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _lines = ["| モデル | 変数 | 値 |", "| --- | --- | --- |"]
    for _m, _v, _x in dd.names_lookup_rows():
        _lines.append(f"| {_m} | {_v} | {_x:g} |")
    mo.md("\n".join([
        "## スライド 1: 問い",
        "",
        "`NameLab` は `v` を 5 か所に宣言する（`NameLab` に 1、`Lib1` に 10、`Lib2` に 20、`Parent` に 3、モデルの中に 2）。各モデルは `y = v` と書くだけで、**`y` の値が、選ばれた宣言を表す**。",
        "",
        "手元の omc（1.28.0-dev.beta.2）の結果。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 探索の順

    - 内側のクラスから外側へ、各クラスで次の順に探す: そのクラスの宣言（継承を含む）、修飾つきの import、`.*` の import。
    - 見つかったところで止まる。外側のクラスが `encapsulated` なら、そこで止まる。
    - import は継承されない。先頭の点（`.NameLab.v`）は最上位から探す。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _d = dd.read_json("names", "diag.json")
    _lines = ["| モデル | 診断の最初の Error（omc 1.28.0-dev.beta.2） |", "| --- | --- |"]
    for _m in dd.NM.BROKEN_ANY:
        _err = next((l for l in _d[_m]["diag"].splitlines() if "Error:" in l), "")
        _lines.append(f"| {_m} | {_err.split('Error: ', 1)[-1].replace('|', '/')[:100]} |")
    mo.md("\n".join([
        "## スライド 3: 壊したモデルを読む",
        "",
        "どれも結果が出ない。「見つからない」は、綴り・`encapsulated` の止まり・同名の部品のどれでも出る。診断の位置の行を開き、探索の道の上に宣言があるかを確かめる。2 つ以上のエラーが出るときは、最初のエラーが原因。",
        "",
        *_lines,
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    chosen = mo.ui.dropdown(options={m: m for m in dd.NM.BROKEN_ANY}, value="BrokenAmbiguous.Use", label="壊したモデル")
    mo.vstack([
        mo.md("## 対話 1: 診断の文を読む\n\n手元の omc（1.28.0-dev.beta.2）の記録。CI の 1.27.2 でも、`final` の `redeclare` を除く壊したモデルは同じ鍵の語で止まった。文面の全文は run のログ（`LANG-DIAG|` の行）から取る。"),
        chosen,
    ])
    return (chosen,)


@app.cell(hide_code=True)
def _(chosen, dd, mo):
    _d = dd.read_json("names", "diag.json")[chosen.value]
    mo.md("\n".join([
        f"結果は{'出た' if _d['produced_result'] else '出ない'}。",
        "",
        "```text",
        _d["diag"],
        "```",
    ]))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 4: 近い inner を読む

    `Room` は `outer Site site;` で外気温 `Tout` を読む。建物に `inner Site site(Tout = 10)`、`Annex` の中に `inner Site site(Tout = 20)` を置くと、`roomA` は 10 K、`annex.room` は近い方の 20 K を読む。
    部屋の温度は `Tout (1 - exp(-t/τ))`（τ = C/(k G) = 2000 s）。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    t_room = mo.ui.slider(0, 10000, step=500, value=10000, label="時刻（s）", show_value=True, full_width=True)
    mo.vstack([mo.md("## 対話 2: 部屋の温度（厳密解）\n\n壁を `Insulated`（k = 0.5）に替えると、時定数は 2 倍の 4000 s。"), t_room])
    return (t_room,)


@app.cell(hide_code=True)
def _(dd, mo, t_room):
    _t = float(t_room.value)
    mo.vstack([
        mo.md("\n".join([
            "| 部屋 | 温度（K） |",
            "| --- | --- |",
            f"| roomA（10 K） | {dd.NM.room_exact(_t, 10.0):.4f} |",
            f"| annex.room（20 K） | {dd.NM.room_exact(_t, 20.0):.4f} |",
            f"| roomB（10 K、Insulated） | {dd.NM.room_exact(_t, 10.0, dd.NM.G, dd.NM.K_INSULATED):.4f} |",
        ])),
        mo.Html(dd.names_room_chart()),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 媒体は定数と関数の束

    - `Medium` は `PartialMedium` を継いだパッケージで、定数（`nX`・`singleState`・`ThermoStates`）、`ThermodynamicState`、`BaseProperties`、`setState_*` と基本の関数を持つ。
    - 同じ加熱のモデルに 4 つの媒体を入れ、3 つの点の `h`・`d`・`cp` を `setState_pTX` と基本の関数で読む。参照値は、ライブラリの定数・IAPWS の検証値・NASA の式・同じ最小二乗の多項式。
    - 手元の omc は 1.28.0-dev.beta.2。1.27.2 では未実行。
    """)
    return


@app.cell(hide_code=True)
def _(dd, mo):
    medium = mo.ui.dropdown(options={k: k for k in dd.MD.MODELS}, value="WaterIF97", label="媒体")
    mo.vstack([mo.md("## 対話 3: 媒体の 3 つの点（記録）\n\n点 a は 3 MPa・300 K、点 b は 80 MPa・300 K、点 c は 3 MPa と媒体ごとの温度。`h`（J/kg）の零点は媒体で違うので、媒体の間で比べない。"), medium])
    return (medium,)


@app.cell(hide_code=True)
def _(dd, medium, mo):
    _lines = ["| 点 | p（Pa）・T（K） | h（J/kg） | d（kg/m3） | cp（J/(kg K)） | 参照値との相対の差 |", "| --- | --- | --- | --- | --- | --- |"]
    for _pt, _h, _d, _cp, _rel in dd.media_point_rows(medium.value):
        _p, _t = dd.MD.point_of(medium.value, _pt)
        _f = lambda _x: "—" if _x is None else format(_x, ".8g")
        _lines.append(f"| {_pt} | {_p:g}・{_t:g} | {_f(_h)} | {_f(_d)} | {_f(_cp)} | {_rel:.2e} |")
    _c = [r for r in dd.read_rows("names", "media/counts.csv") if r["model"] == medium.value][0]
    mo.md("\n".join([*_lines, "", f"式 {_c['equations']}、変数 {_c['variables']}。「—」は記録に無い量（理想気体の `h` は点 c-a の差だけを記録した）（手元の版。CI の版では数が違うかもしれないので、CI では LANG-DIAG に出すだけ）。"]))
    return


@app.cell(hide_code=True)
def _(mo):
    p_mpa = mo.ui.slider(3, 80, step=1, value=3, label="圧力（MPa）", show_value=True, full_width=True)
    t_k = mo.ui.slider(280, 380, step=10, value=300, label="温度（K）", show_value=True, full_width=True)
    mo.vstack([mo.md("## 対話 4: 圧力と温度を動かす\n\n物性一定の水・`Glycol47`・空気は閉じた式（`singleState` が真の 2 つは圧力に依らない）。IF97 は IAPWS の表の点だけ。"), p_mpa, t_k])
    return p_mpa, t_k


@app.cell(hide_code=True)
def _(dd, mo, p_mpa, t_k):
    _lines = ["| 媒体 | d（kg/m3、300 K、選んだ圧力） |", "| --- | --- |"]
    for _k, _d in dd.media_pressure_rows(float(p_mpa.value)):
        _lines.append(f"| {_k} | {'—' if _d is None else format(_d, '.6g')} |")
    _lines += ["", "| 媒体 | d（kg/m3、3 MPa、選んだ温度） | cp（J/(kg K)） |", "| --- | --- | --- |"]
    for _k, _d, _cp in dd.media_temperature_rows(float(t_k.value)):
        _lines.append(f"| {_k} | {'—' if _d is None else format(_d, '.6g')} | {'—' if _cp is None else format(_cp, '.6g')} |")
    mo.md("\n".join(_lines))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    bad_media = mo.ui.dropdown(options={m: m for m in dd.MD.BROKEN}, value="NoRedeclare", label="壊した媒体のモデル")
    mo.vstack([mo.md("## 対話 5: 止まる段を読む\n\n`NoRedeclare` は `Medium` を置き換えない、`WrongXSize` は 2 物質の媒体に質量分率を 3 つ渡す、`OutOfRange` は IF97 の範囲の外。手元の版の記録。"), bad_media])
    return (bad_media,)


@app.cell(hide_code=True)
def _(bad_media, dd, mo):
    _d = dd.read_json("names", "media/diag.json")[bad_media.value]
    _text = (_d["diag"] or _d["build_log"] or "(診断は空)").replace("Error:", "Error -")
    mo.md("\n".join([
        f"結果は{'出た' if _d['has_result'] else '出ない'}。検査: {_d['check_text'].splitlines()[1] if len(_d['check_text'].splitlines()) > 1 else ''}",
        "",
        "```text",
        _text,
        "```",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _checks = dd.names_record_checks() + dd.media_record_checks()
    _n, _bad = dd.require(_checks)
    mo.md("\n".join([
        "## ページの数字との照合",
        "",
        "記録（`data/language-names/`）が、厳密に決まる量と合っているかを見る。選ばれた宣言の値は整数、式と変数の数は予想と、部屋の温度は厳密解との最大誤差を許容（experiment の Tolerance の 1000 倍）と比べる。壊したモデルは、結果が出ず、診断に鍵の語が入っているかを見る（手元の版の記録。`final` の `redeclare` だけ、1.27.2 は止めなかった）。媒体は、3 つの点の `h`・`d`・`cp` と参照値の差、加熱の `h(t)` の厳密解との最大差を、許容と比べる。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 比べた量の数 | {_n} |",
        f"| 合わなかった数 | {_bad} |",
        f"| 許容 | {dd.tolerance_of('names', 'InnerLab.Nested'):.1e} |",
        "",
        *([dd.describe(c) for c in dd.failures(_checks)] or ["0 なら、記録は厳密に決まる量と合っている。"]),
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    _p = dd.provenance("names")
    mo.md("\n".join([
        "## `.mo` の実行: 名前の探索・inner と outer・置換・4 つの媒体を omc で動かす",
        "",
        "`src/Modelica/language-experiments/names/` のパッケージ 1 つ 1 ファイルのモデルを、点つきの名前（`NameLab.Examples.FromLocal` など）で 1 つずつ omc で検査し、実行する（名前の探索の 12 個、部屋の 5 個、壊したモデル 11 個。結果が出ないことを要求するのは 10 個で、`final` の `redeclare` は版で変わるので結果が出ても落とさない）。",
        "`import` の `{}`・import とローカルの同名・`inner outer`・自動で足される `inner`・置換の修飾の残り方・制約に無い要素の読み方は、版で結果が変わるかもしれない形として、結果が出たときだけ値を見る。",
        "媒体の 4 つ（`MediaLab.Examples`）は、3 つの点の積分の状態と加熱の `h(t)` の厳密解との差だけを必ず読み、式と変数の数・列は LANG-DIAG に出すだけ。1.27.2 では未実行。",
        "method は `dassl`、許容誤差と刻みは各クラスの experiment 注釈の値で、版の既定に任せない。",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 記録した omc | {_p['omc']} |",
        "| CI の 1.27.2 | 壊したモデル 10 個は結果が出ず、`final` の `redeclare` だけ止まらなかった（検査に診断が無く、結果が出た）。ほかは記録と合った |",
    ]))
    return


@app.cell(hide_code=True)
def _(dd, mo):
    run_omc = mo.ui.run_button(label="omc で names のモデルを実行する")
    mo.hstack([run_omc, mo.md("omc あり" if dd.common.omc_path() else "omc が PATH に無い（押しても未実行）")])
    return (run_omc,)


@app.cell(hide_code=True)
def _(dd, mo, run_omc):
    mo.stop(not (run_omc.value or dd.STRICT))
    assert dd.common.omc_path() or not dd.STRICT, "STRICT なのに omc が無い"
    mo.stop(dd.common.omc_path() is None, mo.md("**未実行**: omc が PATH に無い。上の記録を読む。"))
    _checks = (dd.guarded("L2-3 と L2-4", lambda: dd.names_live_all()) + dd.guarded("L2-3 と L2-4（版で変わる形）", lambda: dd.names_live_version_dependent())
               + dd.guarded("L2-6（4 つの媒体）", lambda: dd.media_live_all()))
    _n, _bad = dd.require(_checks)
    _version = dd.O.omc_version()
    mo.md("\n".join([
        f"**実行した（この機械の omc {_version}）**: {_n} 件の量を、選ばれた宣言の値・式と変数の数・部屋の温度の厳密解と比べた。合わなかったのは {_bad} 件。",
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

    - 湿り空気の媒体: [hvac L3-1](../../book/deep-dive/hvac/l3-1-moistair-media.md)。冷媒の媒体: [hvac L3-4](../../book/deep-dive/hvac/l3-4-r134a-media.md)
    - ライブラリの命名と `package.order`: L3-5（準備中）
    - 確かめる問い: [exercises/names.md](../../book/deep-dive/language/exercises/names.md)
    """)
    return


if __name__ == "__main__":
    app.run()
