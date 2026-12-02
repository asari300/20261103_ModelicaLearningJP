# 30 BACnet の優先度配列：書込み・解除の順と Present_Value

## 学習目標・前提・時間

- BACnet の点をオブジェクトとプロパティで指し、Modbus のレジスタの番地との違いを説明できる。
- 16 段の優先度配列に書込みと解除（NULL）を順に行い、Present_Value を表で追える。
- 28 章の PID の出力を BACnet の点に書いたとき、優先度が低いと上書きされて効かない理由を、数値で説明できる。

前提は [28 PID・オンオフ・1 ステップ MPC](28-controls.md) の操作量 u と、[29 Modbus のレジスタ](29-modbus.md) の温度の扱い。時間は 50 分。次は [31 KNX の DPT 9.001：2 バイト浮動小数の符号化と量子化誤差](31-knx.md)。この章は実設備にも実機にも接続せず、優先度の書込みは通信していない。

## 原理

BACnet の点はオブジェクトとそのプロパティで指す。Modbus は「0 番地の 16 ビット」と番地で呼ぶが、BACnet は種類と番号を持つ名前で呼ぶ。たとえば BACpypes3 の文書の例は `analog-output,3` の `present-value` である [91]。Analog Input・Analog Output・Analog Value は標準のオブジェクトの種類に含まれる [95]。

| 語 | 意味 |
| --- | --- |
| オブジェクト | 種類と番号で指す点。例: `analog-input,1`（この教材では温度センサの点） |
| Present_Value | 点の現在値。入力ならセンサの値、出力なら最後に効いている指令 |
| Units | 単位を表す別のプロパティ。値から推定しない |
| Priority_Array | 出力の Present_Value に付く 16 段の指令の表（1 が最優先） [92][94] |
| Relinquish_Default | 16 段が全部空のときに Present_Value になる値 [92][94] |

出力のように書込みできるプロパティ（commandable）は、書き手が優先度（1〜16）を付けて指令を置く [91][94]。この章の対象はその優先度配列である。Analog Value が優先度配列を持つかと、Analog Input の Present_Value を書けるかは【未確認】（規格の本文を取得していない）。

## 優先度配列

優先度配列は 16 個の段（スロット）で、各段は「値」か「空（NULL）」を持つ。番号が小さい段ほど優先度が高い [92][93]。

- 1: Manual-Life Safety、2: Automatic-Life Safety、5: Critical Equipment Control、6: Minimum On/Off、8: Manual Operator。3・4・7・9〜16 は Available（決まった用途が無い） [92][93]。
- 優先度を付けない書込みは 16 として扱う [92]（ベンダーの文書。規格の本文は【未確認】）。
- 手動の上書き（8）・安全系・スケジュール・制御ループがそれぞれ何番を使うかは、規格の表では 1・2・5・6・8 以外は割り当てが無く、設計者が決める [93]。ベンダーの文書には 3・4・7・15 などに独自の名前を付けた例があるが、検索の要約で見ただけで【未確認】。

## 式の導出と単位の確認

Present_Value を決める規則は 3 つだけである。

1. 値を持つ段のうち、番号が最も小さい段の値が Present_Value になる [92][94]。
2. NULL を同じ段に書くと、その段の指令が解除され、次に番号の小さい値の段が効く [91][92]。
3. 16 段が全部空なら、Relinquish_Default が Present_Value になる [92][94]。

値 0 を書くのは指令であり、解除ではない。0 を置いた段は 0 のまま番号の大きい段を隠す。単位は Units が別に持ち、この教材のモック（`adapters.MockAnalogOutput`）は無次元の 0〜1（操作量 u と同じ）だけを受ける。モックは全部空のとき 0.0 を返す。これは Relinquish_Default の代わりで、実機の値は機器の設定による【未確認】。

## 数値例 1: 書込みと解除の順

`adapters.MockAnalogOutput` に次の順で書いた。値は図のモジュールの出力（`priority_steps.csv`）で、通信はしていない。

| 手順 | 操作 | 埋まっている段 | 効く段 | Present_Value |
| --- | --- | --- | --- | --- |
| 0 | 開始 | `-` | なし | 0.0 |
| 1 | `write 8 = 0.4` | `8=0.4` | 8 | 0.4 |
| 2 | `write 4 = 0.8` | `4=0.8, 8=0.4` | 4 | 0.8 |
| 3 | `write 12 = 0.6` | `4=0.8, 8=0.4, 12=0.6` | 4 | 0.8 |
| 4 | `write 4 = 0.0` | `4=0.0, 8=0.4, 12=0.6` | 4 | 0.0 |
| 5 | `release 4` | `8=0.4, 12=0.6` | 8 | 0.4 |
| 6 | `release 8` | `12=0.6` | 12 | 0.6 |
| 7 | `release 12` | `-` | なし | 0.0 |

手順 3 では 12 に 0.6 を書いたが、4 の 0.8 が効くので Present_Value は変わらない。手順 4 は 0.0 を書いた例で、段 4 は埋まったままなので Present_Value は 0.0 になる。0.4 に戻るのは、手順 5 で NULL を書いて解除したあとである。手順 7 で全部が空になり、モックは 0.0 を返す。

## 数値例 2: PID の出力を書くと何が起きるか

28 章の一室（外気 5 ℃、目標 20 ℃、G = 100 W/K、Qmax = 3000 W）で、定常は `T = Tout + Qmax*u/G` である。20 ℃ を保つ u は `100*(20 - 5)/3000 = 0.5`（28 章の数値例 1 と同じ）。この u を PID が BACnet の出力点に書く。優先度は 12 とした。9〜16 は Available なので使えるが、12 はこの章が仮に選んだ値で、制御ループが使うべき段を一次情報では確かめていない【未確認】。

| 場合 | 書込み | 埋まっている段 | Present_Value | 定常の室温 ℃ |
| --- | --- | --- | --- | --- |
| A | `write 12 = 0.5` | `12=0.5` | 0.5 | 20.0 |
| B | `write 12 = 0.5 / write 8 = 0.2` | `8=0.2, 12=0.5` | 0.2 | 11.0 |
| C | `write 12 = 0.5 / write 8 = 0.2 / release 8` | `12=0.5` | 0.5 | 20.0 |
| D | `write 4 = 0.5 / write 8 = 0.2` | `4=0.5, 8=0.2` | 0.5 | 20.0 |

B では運転員の上書き（Manual Operator、8）が 0.2 を書き、12 の PID の 0.5 は隠れる。室温は 11.0 ℃ に向かい、PID から見た偏差は 9.0 K になる。PID が 0.5 を書き続けても、点には効かない。C で 8 を解除すると、PID の 0.5 が効き 20.0 ℃ に向かう。PID が偏差を積分し続けていれば、解除の瞬間に積分でたまった出力が一気に効く。この行き過ぎは 28 章の飽和と積分の問題と同じ向きだが、この章では数値を作っていない（未計算）。

D は PID が 4 に書いた場合で、運転員の 8 の上書きは効かない。逆に運転員が操作できないので、運用の意図に合うかは設計で決める。ここで確かめたのは、モックで段の番号が結果を決めることだけである。

## 数値例 3: モックが拒否する書込み

`MockAnalogOutput.write` が `ValueError` で拒否する入力を `rejected_writes.csv` にした。

| 入力 | モックのメッセージ |
| --- | --- |
| priority 0 | invalid priority or unit |
| priority 17 | invalid priority or unit |
| priority 4.0 (float) | invalid priority or unit |
| priority True | invalid priority or unit |
| value 1.2 | invalid analog value |
| value -0.1 | invalid analog value |
| value NaN | invalid analog value |
| unit K | invalid priority or unit |

優先度は 1〜16 の整数、値は 0〜1 の有限な数、単位は `'1'` だけを受ける。これはモックの内部の検査で、実機の BACnet が返すエラーの種類や文言とは別である（実機は未実行）。

## 構成図

```mermaid
flowchart LR
  PID["28 章の PID: u = 0.5"] -->|"優先度 12"| PA["優先度配列 1..16"]
  OP["運転員の上書き: 0.2"] -->|"優先度 8"| PA
  PA -->|"最小の番号の値"| PV["Present_Value"]
  PA -.->|"全部空"| RD["Relinquish_Default"]
  PV --> OUT["出力点 analog-output"]
```

複数の書き手が 1 つの点に指令を置き、配列が 1 つの値を決める。PID は自分の指令が効いているかを、配列を読まなければ知らない。

## 実行

```bash
python3 src/Python/figures/fig_register_encoding.py
python3 -m unittest tests.test_adapter_acceptance -v
.venv-protocols/bin/python src/Python/controls/protocol_loopback.py
```

1 本目は `data/register-encoding/` に優先度の CSV 3 本と図 1 枚を作る（メモリ上の計算）。2 本目はモックの試験で、優先度 4 と 8 の競合と解除、単位の拒否を確かめる。3 本目は BACpypes3 の 2 つのアプリケーションで、127.0.0.1 の UDP の ReadProperty だけを行う（`.venv-protocols` が要る。優先度の書込みは含まない）。

## 期待結果と図の読み方

![書込みの手順ごとの Present_Value と、埋まっている段 4・8・12 の値。Present_Value は 0.4、0.8、0.8、0.0、0.4、0.6、0.0 と変わる](../../data/register-encoding/priority_steps.svg)

横軸は書込みの手順（0〜7）、縦軸は無次元の値（0〜1）である。実線の青が Present_Value、赤の破線が段 4、点線が段 8、一点鎖線が段 12 の値で、段が埋まっている手順だけ描く。青の線はいつも最も番号の小さい段の線に重なる。手順 3 の段 12 は隠れ、手順 4 の 0.0 は段 4 が埋まっているので青も 0.0 に落ちる。

結果の区分を分ける。

| 内容 | 区分 | 根拠 |
| --- | --- | --- |
| 優先度配列の表、PID の例、拒否される書込み | 実行した（手元、Python。メモリ上のモック） | 図のモジュール（2026-12-02、S068） |
| `analog-input,1` の `present-value` の ReadProperty（21.5 ℃） | loopback（127.0.0.1 の UDP、BACpypes3 0.0.110、両端とも自作）。手元では未実行 | `tests/test_protocol_loopback.py`、CI の `protocols` ジョブ（この章が根拠にする記録は run 44459563568、2026-11-19 の全ジョブ成功、S045）。[検証記録](../../doc/reports/protocol-loopback-validation.md) |
| WriteProperty の優先度、Relinquish_Default の読取り | 未実行 | モックはメモリ内で、UDP に何も送らない |
| 実機・他社の BACnet 機器 | 未実行 | 機器が無い |

## よくある誤りと切り分け

- PID の出力を書いたのに Present_Value が変わらない: 番号の小さい段に別の指令がある。確認: 優先度配列を読み、埋まっている段のうち最小の番号を探す（数値例 2 の B）。
- 0 を書いたのに元の値に戻らない: 0 は指令で、解除ではない。確認: 段の値が NULL（空）か 0 かを区別する（数値例 1 の手順 4 と 5）。
- 優先度 16 が最優先だと思う: 1 が最優先で、16 が最も低い [92]。確認: 配列の添字の最小を探す。
- 値は合っているのに温度が 100 倍ずれる: 単位や倍率を値から推定した。確認: Units を別に読む。この教材は ReadProperty で単位を読み、照合する処理を作っていない。

## 演習

[演習 30](../exercises/30-bacnet.md) の「優先度配列」「実行」「PID の上書き」「室温の逆算」「結果の区分」「誤りの指摘」と、発展問題「拒否される入力」の 7 問。

仕組みの図解は [ch30-priority-array.html](../figures/explainers/ch30-priority-array.html)。スライド・対話（優先度と値を選んで書き込み・解除する）をまとめたノートは `src/marimo/ch30_priority_array.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- BACnet の点は種類と番号のオブジェクトとプロパティで指す。出力の Present_Value は 16 段の優先度配列で決まり、番号が小さい段の値が効く。
- NULL の書込みが解除で、0 の書込みは指令である。全部空なら Relinquish_Default。PID の出力は番号の小さい段に別の指令があると点に効かない。
- この章の数値はメモリ上のモックの結果で、WriteProperty の優先度は通信していない。

次は [31 KNX の DPT 9.001：2 バイト浮動小数の符号化と量子化誤差](31-knx.md) で、もう 1 つのプロトコルの値の表し方（DPT）を見る。

## 制約と出典

- 確認日: 2026-12-02。Python は手元で実行（図のモジュール）。BACnet の loopback は CI の記録による（手元では未実行）。
- 範囲: 優先度配列はモック（`adapters.MockAnalogOutput`）で、WriteProperty、書込み権限、優先度の予約、最小のオン・オフ時間、COV、有効期限は扱わない。実機・他社機器・BACnet/IP の探索は未実行。
- 【未確認】: ASHRAE 135 の本文（有料で、取得していない）の条番号と表の細部。Analog Value の優先度配列の有無、Analog Input の Present_Value の書込み。優先度を付けない書込みが 16 になる規定の根拠（ベンダーの文書のみ）。手動の上書き・スケジュール・制御ループが使う段。Relinquish_Default の値の決まり方。
- [90] BACnet 公式サイト。<https://bacnet.org/>（確認日 2026-12-02 UTC。ASHRAE 135 は BACnet 委員会が維持し、2024-12-31 に ANSI/ASHRAE 135-2024 が公開された。規格は購入する。要約モデル経由）。
- [91] BACpypes3 Getting Started: Running。<https://bacpypes3.readthedocs.io/en/latest/gettingstarted/running.html>（確認日 2026-12-02 UTC。優先度は 1〜16 の整数、`analog-output,3` の `present-value` の書込み、同じ優先度への `null` の書込みで解除。要約モデル経由）。
- [92] Beckhoff TF8020 BACnet、Command prioritization。<https://infosys.beckhoff.com/content/1033/tf8020_bacnetrev14/12319323787.html>（確認日 2026-12-02 UTC。16 段の名前、Present_Value は最も優先度の高い段の値、NULL で解除、全部 NULL なら Relinquish_Default、優先度の指定が無ければ 16。ベンダーの文書。要約モデル経由）。
- [93] Chipkin、What is a BACnet priority array。<https://store.chipkin.com/articles/bacnet-what-is-a-bacnet-priority-array>（確認日 2026-12-02 UTC。16 段の名前の表、最も優先度の高い段は配列の添字が最小、割り当ては開発者の裁量。要約モデル経由）。
- [94] OPC Foundation、OPC 30030（BACnet の統合）3.2.1 Command Prioritization。<https://reference.opcfoundation.org/specs/OPC-30030/3.2.1>（確認日 2026-12-02 UTC。16 段で 1 が最優先、出力のオブジェクトの Present_Value のような commandable なプロパティ、全部 NULL なら Relinquish_Default。要約モデル経由）。
- [95] BACnet（Wikipedia）。<https://en.wikipedia.org/wiki/BACnet>（確認日 2026-12-02 UTC。Analog Input・Analog Output・Analog Value が標準のオブジェクトの種類に載る。要約モデル経由）。
- 検証記録: [protocol-loopback-validation.md](../../doc/reports/protocol-loopback-validation.md)、[controls-cfd-validation.md](../../doc/reports/controls-cfd-validation.md)。

[//]: # (chapter-type: v2)
