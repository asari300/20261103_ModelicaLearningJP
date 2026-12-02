import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、SHA-256 が保証することとしないことで、実行できる Modelica のモデルは無い。ハッシュの計算は Python の hashlib と zipfile だけで、このノートは FMU を取得せず、通信もしない


@app.cell(hide_code=True)
def _():
    import hashlib
    import marimo as mo
    import _common as common
    import fig_sha256_example as fig

    return common, fig, hashlib, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 35 FMUの流通と再現可能性：SHA-256 が保証することと、しないこと

    本文: [35 FMUの流通と再現可能性](../../book/chapters/35-fmu-distribution.md)。演習: [演習 35](../../book/exercises/35-fmu-distribution.md)。

    学習目標

    - SHA-256 の一致が言えること（内容が同じ）と言えないこと（誰が作ったか、安全か）を分けられる。
    - 1 バイトの変更と ZIP の作り直しで、ハッシュがどう変わるかを説明できる。
    - このリポジトリの固定（ハッシュ・指紋・版）を、何を何で確かめるかで言える。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数は図のモジュール（src/Python/figures/fig_sha256_example.py）が計算した値。メモリ上で ZIP を作るだけで、FMU は取得しない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    FMU を受け取ったとき、SHA-256 が期待値と一致した。**それで何が言えて、何が言えないのか。**

    このノートは Python の `hashlib` と `zipfile` だけで確かめる。FMU は取得せず、通信もせず、実設備にも接続しない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: 1 バイトを変える

    `Feedthrough.fmu`（文字列、{base["n_bytes"]} バイト）は {base["h_msg8"]}…。最後の 1 ビットだけ変えると {base["h_chg8"]}… で、{base["n_bits"]} ビットのうち {base["n_diff"]} が変わる。120 通りの 1 ビット反転では {base["flip_min"]}〜{base["flip_max"]}、平均 {base["flip_mean"]}。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: 入れ物のハッシュ

    同じ 1 ファイルの ZIP を、更新時刻 2 秒違いで 2 つ作る。{base["zip_len"]} バイトのうち違うのは {base["zip_diff"]} バイト。中身の SHA-256 は同じ（{base["member8"]}…）で、ZIP 全体は {base["zip_a8"]}… と {base["zip_b8"]}…。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: このリポジトリの固定

    参照 FMU と SSP の ZIP は取得のたびに SHA-256 を照合する（`fetch_reference_fmu.py:{base["l_fmu_hash"]}`、不一致は `:{base["l_mismatch"]}`）。mise.lock は {base["n_lock_tools"]} 道具の {base["n_lock_checksums"]} 件。OpenModelica の apt 鍵は指紋 2 本（{base["fp_new8"]}…、{base["fp_old8"]}…）を比べる。GitHub Actions は主版のタグで、完全なコミット SHA の固定は無い。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | ハッシュの計算、図、固定の数 | 実行した（手元、Python の標準ライブラリ） |
    | 参照 FMU・SSP の取得と照合 | CI で実行（`fmi` ジョブ、run 46887221268） |
    | GitHub の digest との一致 | 読んだ（メタデータ、2026-12-03） |
    | 署名の検証、発行元の確認 | 未実行 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    数値例と誤りは本文にある。ここでは繰り返さない。

    - 本文: [35 FMUの流通と再現可能性](../../book/chapters/35-fmu-distribution.md)
    - 図解（照合の流れ、固定の表）: [ch35-sha256-pins.html](../../book/figures/explainers/ch35-sha256-pins.html)
    - 図と数の元: `src/Python/figures/fig_sha256_example.py`、`data/sha256-example/bit_flip.csv`

    手を動かす所は「対話」。ハッシュの一致は「同じバイト列」を言うだけで、作者や安全は言えない。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n1 バイトを変えたときの差と、同じ中身の 2 つの ZIP（`data/sha256-example/sha256_example.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/sha256-example/sha256_example.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch35-sha256-pins.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch35-sha256-pins-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch35-sha256-pins"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    text = mo.ui.text(value="Feedthrough.fmu", label="文字列", full_width=True)
    bit = mo.ui.slider(start=0, stop=119, step=1, value=0, label="反転するビットの番号（文字列のビット数で割った余り）", full_width=True)
    mo.vstack([
        mo.md("## 対話: 1 ビット変えると、何ビット変わるか\n\n文字列を入力し、反転するビットを選ぶ。UTF-8 のバイト列の SHA-256 を `hashlib` で計算し、反転前と後を比べる。通信もファイルの読み書きもしない。"),
        text,
        bit,
    ])
    return bit, text


@app.cell(hide_code=True)
def _(bit, hashlib, mo, text):
    _data = text.value.encode("utf-8")
    if not _data:
        _view = mo.md("文字列が空。何か入力する。")
    else:
        _n = len(_data) * 8
        _i = bit.value % _n
        _flipped = bytearray(_data)
        _flipped[_i // 8] ^= 1 << (_i % 8)
        _a = hashlib.sha256(_data).hexdigest()
        _b = hashlib.sha256(bytes(_flipped)).hexdigest()
        _diff = bin(int(_a, 16) ^ int(_b, 16)).count("1")
        _view = mo.md(
            f"{len(_data)} バイト（{_n} ビット）の {_i} 番のビットを反転した。\n\n"
            f"- 反転前: `{_a}`\n- 反転後: `{_b}`\n- 違うビット: **{_diff}** / 256\n\n"
            "ハッシュが一致しないことは分かるが、一致しても作者や安全は言えない。"
        )
    _view
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、ハッシュと照合の考え方で、実行できる Modelica のモデルは無い。FMU の元の `ThermalPlant` は 21 章。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。参照 FMU の取得と照合は CI の `fmi` ジョブの記録で、このノートでは FMU を取得しない。署名の検証は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 35](../../book/exercises/35-fmu-distribution.md): 1 バイトを変える / 取得と照合の 2 段 / 入れ物のハッシュ / 誤りを探す / 結果の区分 / 発展（期待値の経路）。

    「1 バイトを変える」は対話で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
