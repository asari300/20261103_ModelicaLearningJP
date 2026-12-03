import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、KNX の DPT 9.001（2 バイト浮動小数）の符号化と量子化誤差（`adapters.encode_dpt9`・`decode_dpt9`、メモリ上の計算）で、実行できる Modelica のモデルは無い。温度を扱う Modelica のモデルは 10 章（RoomControl）。このノートはソケットを開かず、通信もしない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_register_encoding as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 31 KNX の DPT 9.001：2 バイト浮動小数の符号化と量子化誤差

    本文: [31 KNX の DPT 9.001](../../book/chapters/31-knx.md)。演習: [演習 31](../../book/exercises/31-knx.md)。

    学習目標

    - グループアドレスとデータポイント型（DPT）の役割を説明できる。
    - DPT 9.001 の 2 バイトを手で組み立て、温度と符号を行き来できる。
    - 室温の範囲で刻みと量子化誤差が何 K か、刻みが変わる温度はどこかを、数値で答えられる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_register_encoding.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    室温 21 ℃ を 2 バイトで送る。**どんな符号になり、戻した値はどれだけずれるか。**

    KNX の点はグループアドレス（`1/2/3`）で指し、値の型は DPT が決める。9.001 は温度 ℃ の 2 バイト浮動小数で、`v = 0.01 × M × 2^E`。このノートは実バスとも通信せず、ソケットも開かない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 2: 2 バイトの割り当て

    上位から、符号 S（1 ビット）、指数 E（4 ビット）、仮数 M（11 ビットの 2 の補数、-2048〜2047）。

    - 刻みは `0.01 × 2^E` K。E が 1 増えると刻みも最大誤差（刻みの半分）も 2 倍。
    - 温度から符号を作るときは、E = 0 から順に `M = round(100 × v / 2^E)` を作り、収まる最初の E を採る。
    - 同じ値に複数の符号がある。`encode_dpt9` は最小の E を採る。
    - `0x7FFF` は型 9.xxx で無効データに予約されている。この教材の `decode_dpt9` は `ValueError` で弾く。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _rows = "\n".join(
        f"    | {t} | `{w}` | {e} | {m} | {d:.2f} |" for t, w, _b, e, m, d, _err in base["dpt9"]
        if t in (-5.0, -1.0, 20.0, 21.0, 21.5, 60.0)
    )
    mo.md(f"""
    ## スライド 3: 20・21・21.5 ℃ の符号

    | 入力 ℃ | 符号 | E | M | 戻した値 ℃ |
    | --- | --- | --- | --- | --- |
    {_rows.strip()}

    21 ℃ は 2100 が 2047 を超えるので E = 1（1050）。-5 ℃ は M = -500 で、下位 11 ビットは 1548（0x60C）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _rows = "\n".join(f"    | {e} | {step} | {lo}〜{hi} | {err} |" for e, step, lo, hi, err in base["dpt9_exponents"][:5])
    mo.md(f"""
    ## スライド 4: 指数ごとの刻み

    | E | 刻み K | 範囲 ℃ | 最大誤差 K |
    | --- | --- | --- | --- |
    {_rows.strip()}

    室温は 20.47 ℃ までが E = 0（0.01 K）。**20.48 ℃ から E = 1（0.02 K）**。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    _rows = "\n".join(
        f"    | {t} | `{w}` | {e} | {d:.2f} | {err:+.3f} |" for t, w, _b, e, _m, d, err in base["dpt9"]
        if t in (20.47, 20.474, 20.48, 20.49, 40.94, 40.95)
    )
    mo.md(f"""
    ## スライド 5: 量子化誤差

    | 入力 ℃ | 符号 | E | 戻した値 ℃ | 誤差 K |
    | --- | --- | --- | --- | --- |
    {_rows.strip()}

    20.49 ℃ は `2049 / 2 = 1024.5` を偶数の 1024 に丸めて 20.48 ℃（誤差 -0.010 K）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の区分

    | 内容 | 区分 |
    | --- | --- |
    | 符号の表、誤差の表と図 | 実行した（手元、Python。既存の `encode_dpt9`・`decode_dpt9`） |
    | `1/2/3` への GroupValueRead と DPT 9.001 の応答（21.5 ℃） | loopback（127.0.0.1 の UDP、XKNX の codec）。CI の `protocols` ジョブ。手元では未実行 |
    | 実バス・実 gateway・他社機器、KNX Secure | 未実行 |
    | 仕様書 03.07.02 の本文との照合 | 未実行（仕様書を取得できていない） |
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [31 KNX の DPT 9.001](../../book/chapters/31-knx.md)
    - 図解（2 バイトの割り当て、指数と刻み、誤差の表）: [ch31-dpt9-quantization.html](../../book/figures/explainers/ch31-dpt9-quantization.html)
    - 図と数値の元: `src/Python/figures/fig_register_encoding.py`、`data/register-encoding/dpt9_codes.csv`、`dpt9_exponents.csv`、`dpt9_error.svg`
    - 呼んでいる既存のコード: `src/Python/controls/adapters.py`（`encode_dpt9`・`decode_dpt9`。読むだけ）

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n入力の温度 20.300〜20.699 ℃ に対する量子化誤差（`data/register-encoding/dpt9_error.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/register-encoding/dpt9_error.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch31-dpt9-quantization.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch31-dpt9-quantization-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch31-dpt9-quantization"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    temperature = mo.ui.slider(-40.0, 100.0, step=0.01, value=21.37, label="温度 ℃", show_value=True, full_width=True)
    mo.vstack([
        mo.md("## 対話: 温度を動かして、符号・戻した値・誤差を見る\n\n`encode_dpt9` で 2 バイトにし、`decode_dpt9` で戻す。メモリ上の計算で、ソケットは開かず、通信しない。20.47 → 20.48 ℃ をまたぐと、E と刻みが変わる。"),
        temperature,
    ])
    return (temperature,)


@app.cell(hide_code=True)
def _(fig, mo, temperature):
    _t = round(float(temperature.value), 2)
    _input, _word, _wire, _e, _m, _decoded, _err = fig.dpt9_row(_t)
    _codes = fig.dpt9_equal_codes(fig.encode_dpt9(_t))
    _others = "、".join(f"E = {e}（M = {m}、`0x{w:04X}`）" for e, m, w in _codes) if len(_codes) > 1 else "なし"
    _step = 0.01 * 2 ** _e
    mo.md(f"""
    | 入力 ℃ | 符号 | バイト | E | M | 戻した値 ℃ | 誤差 K | 刻み K | 最大誤差 K |
    | --- | --- | --- | --- | --- | --- | --- | --- | --- |
    | {_t} | `{_word}` | `{_wire}` | {_e} | {_m} | {_decoded:.2f} | {_err:+.3f} | {_step:.2f} | {_step / 2:.3f} |

    同じ値に戻る符号（E ごと）: {_others}。`encode_dpt9` は最小の E を採る。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、KNX の DPT 9.001 の符号化（メモリ上の `encode_dpt9`・`decode_dpt9`）で、実行できる Modelica のモデルは無い。温度を扱う Modelica のモデル（`RoomControl`）は 10 章のノートで、ボタンを押したときだけ `omc` が動く。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。実バス、実 gateway、他社の KNX 機器との通信は未実行。`1/2/3` への GroupValueRead の loopback は `tests/test_protocol_loopback.py`（CI の `protocols` ジョブ）が確かめる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 31](../../book/exercises/31-knx.md): 点表と符号 / 実行 / 符号の手計算 / 負の温度 / 刻みと誤差 / 結果の区分 / 誤りの指摘 / 発展（通信の途絶）。

    「符号の手計算」「負の温度」「刻みと誤差」は、上の対話で温度を 22.5・-5.0・60.0 に合わせて確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
