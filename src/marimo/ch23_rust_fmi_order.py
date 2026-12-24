import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、Rust から FMU を動かす呼び出しの順と後始末の順序で、実行できる Modelica のモデルは無い。Rust の実行（cargo）は CI の記録で、このノートでは cargo も FMU も動かさず、ソースのテキストを読むだけ


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_rust_fmi_order as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 23 RustとFMUライフサイクル：所有権で、作った順の逆に片付ける

    本文: [23 RustとFMUライフサイクル](../../book/chapters/23-rust.md)。演習: [演習 23](../../book/exercises/23-rust.md)。

    学習目標

    - Rust の FMI 呼び出しで、作る順と壊す順を、ソースの行つきで説明できる。
    - FFI で呼ぶ FMI の関数と `unsafe` の数を、ソースから数えられる。
    - 失敗して戻っても `fmi2FreeInstance`、`dlclose` の順で片付く理由を、`Drop` で説明できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 行と数は図のモジュール（src/Python/figures/fig_rust_fmi_order.py）が Rust のソースを正規表現で読んだ値。cargo も FMU も動かさない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    FMU は C の共有ライブラリで、作った物を決まった順に壊さないと、閉じたライブラリの関数を呼ぶことになる。**Rust はこの順序を、どの行で、何に任せているのか。**

    このノートはソースを読む。Rust も FMU も動かさず、実設備にも接続しない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 2: 作る順

    `dlopen` で開いて `Library` に包み（{base["l_dlopen"]}・{base["l_lib"]} 行）、`dlsym` で FMI の関数 {base["n_fmi"]} 個を探し、`fmi2Instantiate` の結果を `Instance` に包む（{base["l_instantiate"]}・{base["l_inst"]} 行）。初期化、`SetReal`、`DoStep`、`GetReal` で使い、`fmi2Terminate`（{base["l_terminate"]} 行、成功のときだけ）で終える。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: 壊す順

    `Library` と `Instance` に `Drop` がある（{base["l_drop_lib"]}・{base["l_drop_inst"]} 行）。Rust はローカル変数を宣言の逆順に破棄するので、`lib` を先に宣言した（{base["l_lib"]} 行）このコードは、`fmi2FreeInstance`、`dlclose` の順になる。成功の経路は {base["l_drops"]} 行で明示し、`Instance` を作った後に戻る {base["exits"]} か所（`?` が {base["exits_q"]}、`return Err` が {base["exits_return"]}）も同じ順になる。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: 型が守らないこと

    `Instance` は `Library` を借用しないので、順序を守るのは宣言の並びと明示の `drop` で、入れ替えてもコンパイラは止めない。順序を直接見る試験は無いが、入れ替えるとモックの試験が落ちる（手元で実行。ソースの並びは図のモジュールも見る）。`dlsym` の結果を `transmute` で関数ポインタにするので、C の署名との一致も人が守る。`unsafe` ブロックは {base["n_blocks"]} か所、`extern` の関数は {base["n_extern"]} 個。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | 行と数の読み取り、図 | 実行した（手元、Python の標準ライブラリ） |
    | モック FMU の試験 3 件、実 FMU の試験 1 件（`t=1 output=2`） | CI で実行（`rust` ジョブ、run 46887221268。値は S009 の手元の記録） |
    | 後始末のモック試験 4 件（`fmi_shutdown.rs`） | CI（`rust` ジョブ、run 51244138043）と手元（2026-12-23）で実行 |
    | 手元の実 FMU の試験、他 ABI、実機 | 未実行 |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    数値例と誤りは本文にある。ここでは繰り返さない。

    - 本文: [23 RustとFMUライフサイクル](../../book/chapters/23-rust.md)
    - 図解（作る順、壊す順、`unsafe` の境界）: [ch23-rust-ownership-order.html](../../book/figures/explainers/ch23-rust-ownership-order.html)
    - 図と数の元: `src/Python/figures/fig_rust_fmi_order.py`、`data/rust-fmi-order/rust_fmi_order.csv`

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n作る順と壊す順（`data/rust-fmi-order/ownership_order.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/rust-fmi-order/ownership_order.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch23-rust-ownership-order.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch23-rust-ownership-order-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch23-rust-ownership-order"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    stage = mo.ui.dropdown(
        options=["1 読む", "2 作る", "3 初期化", "4 刻みごとに繰り返す", "5 終える"],
        value="2 作る",
        label="22 章の呼び出しの段",
    )
    mo.vstack([
        mo.md("## 対話: 段を選ぶと、Rust と Python の行が並ぶ\n\n22 章の 5 段を選ぶ。Rust（`fmi2-feedthrough.rs`）と Python（`fmu_bridge.py`）の対応する行を、ソースのテキストから読んで並べる。実行はしない。"),
        stage,
    ])
    return (stage,)


@app.cell(hide_code=True)
def _(common, mo, stage):
    # 行番号は本文の「22 章との対応」の表と同じ。ソースを読むだけ
    _plan = {
        "1 読む": ([41, 47, 49], (10, 15)),
        "2 作る": ([24, 26, 34, 35, 36, 41, 43], (19, 22)),
        "3 初期化": ([45], (23, 25)),
        "4 刻みごとに繰り返す": ([47, 48, 49], (27, 29)),
        "5 終える": ([10, 19, 51, 53], (30, 37)),
    }
    _rust_lines, (_p_lo, _p_hi) = _plan[stage.value]
    _rust = (common.ROOT / "src/Rust/fmi-feedthrough/src/bin/fmi2-feedthrough.rs").read_text(encoding="utf-8").splitlines()
    _py = (common.ROOT / "src/Python/controls/fmu_bridge.py").read_text(encoding="utf-8").splitlines()
    _r = "\n".join(f"{n:>3}  {_rust[n - 1].strip()[:150]}" for n in _rust_lines)
    _p = "\n".join(f"{n:>3}  {_py[n - 1]}" for n in range(_p_lo, _p_hi + 1))
    _note = "Rust は `modelDescription.xml` を読まず、GUID と値の参照を直書きしている。" if stage.value.startswith("1") else ""
    mo.md("**Rust**\n\n```text\n" + _r + "\n```\n\n**Python**\n\n```python\n" + _p + "\n```\n\n" + _note)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、Rust から FMU を動かす呼び出しの順と後始末で、実行できる Modelica のモデルは無い。FMU の元の `ThermalPlant` は 21 章。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。Rust の試験は CI の `rust` ジョブの記録で、このノートでは cargo を動かさない。手元のモック試験 7 件は 2026-12-23 に章の外で実行した。実 FMU の試験は手元では未実行（CI では実行）。他 ABI、実機は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 23](../../book/exercises/23-rust.md): 作る順と壊す順 / 22 章との読み替え / 戻る経路 / 数える / 結果の区分 / 発展（型で縛る）。

    「22 章との読み替え」は対話で確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
