import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章の対象は、Modbus のレジスタの符号化とフレームのバイト列（Python の自作のサーバ処理とクライアントをメモリ上で呼ぶ計算、Rust の試験の値との照合）で、実行できる Modelica のモデルは無い。温度を扱う Modelica のモデルは 10 章（RoomControl）。このノートはソケットを開かず、通信もしない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import fig_register_encoding as fig

    return common, fig, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 29 Modbus のレジスタ：温度の符号化、float32 のバイト順、FC03 のフレーム

    本文: [29 Modbus のレジスタ](../../book/chapters/29-modbus.md)。演習: [演習 29](../../book/exercises/29-modbus.md)。

    学習目標

    - 温度を 0.1 ℃ 単位の符号付き 16 ビットのレジスタ語に符号化・復号し、負の値の 2 の補数を手計算できる。
    - float32 を 2 つのレジスタに置く 4 通りの順序を区別し、取り違えたときの値を見積もれる。
    - FC03 の要求と応答を、TCP と RTU のバイト列で読み、CRC-16 を手順どおりに計算できる。
    """)
    return


@app.cell(hide_code=True)
def _(common, fig):
    # 数値は図のモジュール（src/Python/figures/fig_register_encoding.py）の計算。ここでは作り直さない
    base, base_files = common.rebuild(fig)
    return base, base_files


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 1: 問い

    温度を保持レジスタの 0 番地に置いて FC03 で読む。**21.5 ℃ は何バイトの何になり、取り違えると何が読めるか。**

    Python の TCP（`modbus_loopback.py`）と Rust の RTU（`esp32-modbus`）は、枠は違うが PDU は同じ（`{base['pdu_rsp']}`）。このノートは実機とも通信せず、ソケットも開かない。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    r = {row[0]: row for row in base['rows']}
    mo.md(f"""
    ## スライド 2: 温度をレジスタ語に

    `raw = round(10*T)`、負は 65536 を足す（2 の補数）。

    | T ℃ | raw | 語 | 16 進 | 復号 ℃ |
    | --- | --- | --- | --- | --- |
    | 21.5 | {r[21.5][1]} | {r[21.5][2]} | {r[21.5][3]} | {r[21.5][5]} |
    | -1.0 | {r[-1.0][1]} | {r[-1.0][2]} | {r[-1.0][3]} | {r[-1.0][5]} |
    | -0.25 | {r[-0.25][1]} | {r[-0.25][2]} | {r[-0.25][3]} | {r[-0.25][5]} |

    -0.25 ℃ は 0.1 ℃ の刻みに載らず、-3 に丸まって -0.3 ℃ に戻る。Python の `round` は偶数丸め（{base['half_py']}）で、Rust は 0 から遠ざける（-3）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 3: TCP の枠

    MBAP の 7 バイトと PDU。CRC は無い。

    | 枠 | バイト列 |
    | --- | --- |
    | 要求 | `{base['tcp_req']}` |
    | 応答（21.5 ℃） | `{base['tcp_rsp']}` |
    | 例外 02（番地 1） | `{base['tcp_ex02']}` |

    応答の長さの欄 5 は、ユニット識別子 1 と PDU 4 の合計（{base['tcp_len_rsp']} バイト）。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    mo.md(f"""
    ## スライド 4: RTU の枠と CRC

    宛先と PDU の後ろに CRC-16 を付ける。**下位バイトが先**。

    | 枠 | バイト列 |
    | --- | --- |
    | 要求 | `{base['rtu_req']}`（CRC {base['crc_req']}） |
    | 応答（21.5 ℃） | `{base['rtu_rsp']}`（CRC {base['crc_rsp']}） |
    | 例外 02 | `{base['rtu_ex02']}` |

    この枠は Rust の試験の値と同じバイト列（図のモジュールが作るたびに照合する）。Rust の試験自体は CI の `rust` ジョブ。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    m = base['fl_abcd']
    c = base['fl_cdab']
    mo.md(f"""
    ## スライド 5: float32 の 4 通りの順序

    21.5 ℃ = 0x41AC0000。A（41）・B（AC）・C（00）・D（00）。

    | 機器の順序 | 語 0 と 1 | ABCD と読む | CDAB と読む |
    | --- | --- | --- | --- |
    | ABCD | {base['fl_hex']['ABCD']} | {m['ABCD']} | {c['ABCD']} |
    | CDAB | {base['fl_hex']['CDAB']} | {m['CDAB']} | {c['CDAB']} |
    | BADC | {base['fl_hex']['BADC']} | {m['BADC']} | {c['BADC']} |
    | DCBA | {base['fl_hex']['DCBA']} | {m['DCBA']} | {c['DCBA']} |

    間違えた値は 0 に近く、通信が途切れたときの 0 と見分けにくい。
    """)
    return


@app.cell(hide_code=True)
def _(base, mo):
    ms = base['misreads']
    mo.md(f"""
    ## スライド 6: 取り違えの化け方

    | 取り違え | 語 | 読み値 |
    | --- | --- | --- |
    | 負の温度（-1.0 ℃）を符号なしで読む | {ms[0][1]} | {ms[0][2]:.1f} ℃ |
    | 倍率を 1/100 にする（21.5 ℃） | {ms[1][1]} | {ms[1][2]:.2f} ℃ |
    | float32 の上位語だけを int16 として読む | {ms[2][1]} | {ms[2][2]:.1f} ℃ |

    結果の区分: Python の計算（実行した、ソケットなし）。実機（ESP32、RS-485）と他社機器は未実行。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    式の導出、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [29 Modbus のレジスタ](../../book/chapters/29-modbus.md)
    - 図解（TCP と RTU の枠、符号化、float32 の順序）: [ch29-register-encoding.html](../../book/figures/explainers/ch29-register-encoding.html)
    - 図と数値の元: `src/Python/figures/fig_register_encoding.py`、`data/register-encoding/*.csv`
    - 呼んでいる既存のコード: `src/Python/controls/modbus_loopback.py`（`Handler` と `read_temperature`）、`src/Python/controls/extended.py`（`float_registers` と `registers_float`）、`src/Rust/esp32-modbus/src/lib.rs`（読むだけ。Rust は動かさない）

    手を動かす所は「対話」。`.mo` の実行の節は、実行できるモデルが無い理由を書いている。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\nレジスタ語と温度（`data/register-encoding/int16_wrap.svg`。本文と同じファイル）。"),
        mo.Html((common.ROOT / "data/register-encoding/int16_wrap.svg").read_text(encoding="utf-8")),
        mo.md("float32 の読み順の取り違え（`data/register-encoding/float32_orders.svg`）。"),
        mo.Html((common.ROOT / "data/register-encoding/float32_orders.svg").read_text(encoding="utf-8")),
        mo.md("図解の HTML（`book/figures/explainers/ch29-register-encoding.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch29-register-encoding-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch29-register-encoding"), height="640px"),
    ])
    return


@app.cell(hide_code=True)
def _(fig, mo):
    temp = mo.ui.slider(-40.0, 100.0, step=0.1, value=21.5, label="温度 (℃)")
    device = mo.ui.dropdown(list(fig.ORDERS), value="ABCD", label="機器の float32 の順序")
    reader = mo.ui.dropdown(list(fig.ORDERS), value="ABCD", label="読み手が仮定する順序")
    mo.vstack([
        mo.md("## 対話: 温度とバイト順を選ぶ\n\n温度は 1 語（int16、0.1 ℃）と float32（2 語）の両方に符号化する。メモリ上の計算で、ソケットは開かず、通信しない。既定は 21.5 ℃、ABCD と ABCD。"),
        mo.hstack([temp, device, reader]),
    ])
    return device, reader, temp


@app.cell(hide_code=True)
def _(device, fig, mo, reader, temp):
    t = round(float(temp.value), 1)
    word = fig.encode_int16(t)
    _, decoded = fig.read_via_client(word)
    request = bytes.fromhex("000100000006010300000001")
    tcp = fig.tcp_reply(request, word)
    rtu = fig.rtu_response(word)
    words = fig.float_words(t, device.value)
    wire = b"".join(w.to_bytes(2, "big") for w in words)
    value = fig.read_float(words, reader.value)
    same = "元の値に戻る" if device.value == reader.value else "順序が違うので値が化ける"
    mo.md(f"""
    温度 {t} ℃。

    **int16（0.1 ℃）**: 語 {word}（0x{word:04X}）、復号 {decoded} ℃。

    | 枠 | バイト列 |
    | --- | --- |
    | TCP 応答 | `{fig.hexs(tcp)}` |
    | RTU 応答 | `{fig.hexs(rtu)}` |

    **float32（2 語）**: 機器の順序 {device.value} で語 `{words[0]:04X} {words[1]:04X}`、線上のバイト `{fig.hexs(wire)}`。読み手が {reader.value} と仮定すると {value:.6g}（{same}）。

    int16 の復号が元の値と 0.1 ℃ 以内で違うのは、0.1 ℃ の刻みに載らない値の丸め（誤差 0.05 ℃ 以下）。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章の対象は、Modbus のレジスタの符号化と、FC03 のフレームのバイト列。Python の自作のサーバ処理とクライアントをメモリ上でつないで作る計算と、Rust の試験の値との照合で、実行できる Modelica のモデルは無い。温度を扱う Modelica のモデル（`RoomControl`）は 10 章のノートで、ボタンを押したときだけ `omc` が動く。

    したがって、ここにはボタンも記録済みの Modelica の値も置かない。実機（ESP32、RS-485）と他社の Modbus 機器との通信は未実行。TCP の実ソケットの loopback は `tests/test_modbus_loopback.py`（core）、Rust の試験は CI の `rust` ジョブが確かめる。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 29](../../book/exercises/29-modbus.md): 符号化 / CRC / TCP のフレーム / float32 の語順 / 例外 / 誤りの指摘 / 発展（丸めの流儀）。

    「符号化」と「float32 の語順」は、上の対話で温度と順序を変えて確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
