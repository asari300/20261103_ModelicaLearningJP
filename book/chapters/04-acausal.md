# 非因果モデリングと接続

## 学習目標・前提・時間

- potential 変数と `flow` 変数の違いを、`Pin` と `HeatPort` の宣言から説明できる。
- `connect` が接続集合の大きさ k ごとに足す k 本の式と、`flow` の符号を説明できる。
- `RCComponents` の 23 本を、部品の式 16 本と接続の式 7 本に分けて数えられる。

前提は [03](03-language.md) の数え方。時間は 60 分。次は [05](05-numerics.md) です。

## 原理: 因果と非因果、potential と flow

03 章の `C*der(v)=(V-v)/R` は解く向きを書かない関係です。式を関係として書き、どの変数を解くかを道具に任せる書き方が非因果（acausal）モデリングです。仕様は acausal の定義を載せず、acausal な接続を言語の特徴に挙げ [195]、変数を手で解かなくてよいと述べます [51]。向きを先に決めるブロック線図（因果）は [06](06-design.md) です。

部品はコネクタ（端子）でつなぎ、その変数は 2 種類です [190]。

- potential 変数（`flow` の無い変数）: つなぐと等しくなります。電位、温度、圧力です。
- `flow` 変数: つなぐと和が 0 です。電流、熱流量、質量流量で、部品に流れ込む向きを正とします。

| コネクタ | potential | flow | 出典 |
| --- | --- | --- | --- |
| `Pin`（電気） | `v`（電位、V） | `i`（電流、A） | [192] |
| `HeatPort`（熱） | `T`（温度、K） | `Q_flow`（熱流量、W） | [193] |
| `FluidPort`（流体） | `p`（圧力、Pa） | `m_flow`（質量流量、kg/s） | [194] |

端子には potential と `flow` が 1 つずつ組になります（仕様 9.3.1 節）[190]。03 章の「k 本」はこの組から決まります。

## 式の導出と単位の確認: connect が足す式

`connect` でつながった端子の集まりが接続集合で、大きさ k の集合は次の k 本の式を足します [190]。

1. potential 変数は a1 = a2 = … = ak の等号 k-1 本です。
2. `flow` 変数は z1 + z2 + … + zk = 0 の 1 本です。符号は、同じ階層の端子が +1、外側の端子が -1 です。
3. 端子 a・b・c なら、`a.v=b.v`、`b.v=c.v`、`a.i+b.i+c.i=0` の 3 本です（説明用で未実行）。

単位は、和や等号で結ぶ項どうしが同じです。`Pin` は A、`HeatPort` は W、`FluidPort` は kg/s どうしの和です。

熱の部品版 `HeatCapacityComponents` の式をたどると、03 章の `HeatCapacity` の 1 本に戻ります。使う式は `Q_flow = G*dT`、`port_b.Q_flow = -Q_flow`、`C*der(T) = port.Q_flow` です [193]。

```text
conductor.port_a.T = TOut                      ambient との接続と port.T = T
conductor.port_b.T = capacity.port.T = T       接続（potential の等号）
conductor.port_b.Q_flow = -G*(TOut - T)        Q_flow = G*dT と port_b.Q_flow = -Q_flow
capacity.port.Q_flow = G*(TOut - T)            接続（flow の和が 0）
C*der(T) = G*(TOut - T)                        HeatCapacitor の式。03 章の HeatCapacity と同じ
```

右辺の G×(TOut-T) は W/K×K、左辺の C×der(T) は J/K×K/s で、どちらも W です。

## stream と因果のブロック

流れが逆向きになると、運ばれる比エンタルピーの上流側が入れ替わります。この量を `stream` 変数（`FluidPort` の `h_outflow`）で表します [191]。読み方は [09](09-fluid-media.md) で、ここは名前だけです。`input`・`output` の `block` は [06](06-design.md) です。

## 数値例 1: RCComponents の 23 本の内訳

`RCComponents`（[package.mo](../../src/Modelica/ModelicaLearningJP/package.mo)）は、MSL の部品を `connect` でつないだ model です。

```modelica
  model RCComponents "MSL electrical components; compare with RC"
    Modelica.Electrical.Analog.Sources.ConstantVoltage source(V=1);
    Modelica.Electrical.Analog.Basic.Resistor resistor(R=1);
    Modelica.Electrical.Analog.Basic.Capacitor capacitor(C=1, v(start=0, fixed=true));
    Modelica.Electrical.Analog.Basic.Ground ground;
  equation
    connect(source.p, resistor.p);
    connect(resistor.n, capacitor.p);
    connect(capacitor.n, source.n);
    connect(source.n, ground.p);
    annotation(experiment(StopTime=5));
  end RCComponents;
```

部品の式は MSL のソースから数えました [192]。`OnePort` の `v = p.v - n.v`、`0 = p.i + n.i`、`i = p.i` の 3 本を、`source`・`resistor`・`capacitor` が引き継ぎます。`Resistor` は熱の端子を使わないので、`T_heatPort = T` を含む 4 本を足します。

| 部品 | 変数 | 式 | 式の中身 |
| --- | --- | --- | --- |
| source | 6 | 4 | OnePort の 3 本と `v = V` |
| resistor | 9 | 7 | OnePort の 3 本と、`T_heatPort = T`・`R_actual = R*(...)`・`v = R_actual*i`・`LossPower = v*i` |
| capacitor | 6 | 4 | OnePort の 3 本と `i = C*der(v)` |
| ground | 2 | 1 | `p.v = 0` |
| 部品の合計 | 23 | 16 | |
| connect | 0 | 7 | 接続集合 2・2・3 で 2+2+3 |
| 全体 | 23 | 23 | CI の checkModel の印字と同じ |

大きさ 3 の集合（capacitor.n・source.n・ground.p）は、電位の等号 2 本と `capacitor.n.i + source.n.i + ground.p.i = 0` の 3 本です。`ground` の `p.v = 0` が電位の基準です。変数は 6+9+6+2 = 23、式は 16+7 = 23 で、印字と合います（CI、run 46891730483）。

## 数値例 2: 熱の部品版 HeatCapacityComponents の 12 本

`HeatCapacityComponents` は、03 章の `HeatCapacity` を 3 つの部品でつないだ model です（`package.mo` から）。

```modelica
  equation
    connect(ambient.port, conductor.port_a);
    connect(conductor.port_b, capacity.port);
```

接続集合は 2 つで、どちらも大きさ 2、式は 2+2 = 4 本です。部品の式 8 本と合わせて 12 本、変数は 12 です（CI、run 46891730483）。

| 部品 | 変数 | 式 | 式の中身 |
| --- | --- | --- | --- |
| ambient | 2 | 1 | `port.T = T` |
| conductor | 6 | 4 | Element1D の 3 本と `Q_flow = G*dT` |
| capacity | 4 | 3 | `T = port.T`・`der_T = der(T)`・`C*der(T) = port.Q_flow` |
| 部品の合計 | 12 | 8 | |
| connect | 0 | 4 | 接続集合 2・2 で 2+2 |
| 全体 | 12 | 12 | CI の checkModel の印字と同じ |

符号を初期値で確かめます。T=283.15 K、TOut=293.15 K、G=10 W/K なら、通る熱は 10×10 = 100 W です。`conductor.port_a.Q_flow` は +100 W（部品に入る）、`conductor.port_b.Q_flow` は -100 W、`capacity.port.Q_flow` は +100 W、`ambient.port.Q_flow` は -100 W で、集合ごとの和は 0 です。C=1000 J/K なので der(T) = 100/1000 = 0.1 K/s です（手計算）。

## 構成図

```mermaid
flowchart LR
  A[source.p] --- J1(("k = 2"))
  B[resistor.p] --- J1
  C[resistor.n] --- J2(("k = 2"))
  D[capacitor.p] --- J2
  E[capacitor.n] --- J3(("k = 3"))
  F[source.n] --- J3
  G[ground.p] --- J3
```

丸が接続集合で、数字が大きさ k です。式は 2+2+3 = 7 本です。`connect` は 4 本ですが、`source.n` が 2 本に出るので、集合は 3 つにまとまります。

## 実行

```bash
python3 src/Modelica/model_counts.py
python3 -m unittest tests.test_ch04_connection_equations -v
omc src/Modelica/ModelicaLearningJP/check.mos
```

1 本目は接続集合の大きさと接続の式の数を出します。2 本目は本文の表と演習の答えの照合です。3 本目は OpenModelica が要り、`has N equation(s) and N variable(s)` を印字します。

## 期待結果と図の読み方

この章に結果の図はありません。内訳は表と[図解](../figures/explainers/ch04-connection-equations.html)にあります。

| 確かめること | 期待 | 区分 |
| --- | --- | --- |
| `model_counts.py` の接続の式 | `RCComponents` は `[2, 2, 3]` と 7、`HeatCapacityComponents` は `[2, 2]` と 4 | 手元で実行（Python、正規表現） |
| 部品の式の内訳 | `RCComponents` は 16 本、`HeatCapacityComponents` は 8 本 | MSL のソースを読んで数えた。試験は表の足し算だけを見る |
| checkModel の印字 | 23 と 23、12 と 12 | CI の既存の記録（run 46891730483） |
| 3 端子の式、基準電位の無い model | 本文と演習の説明用 | 未実行 |

内訳の合計は CI の印字と合います。ただし 1 本ずつの中身は印字ではなく、誤りが打ち消し合えば合計では見つかりません。

## よくある誤りと切り分け

- 症状: 熱が逆向きに流れる。原因: `Q_flow` を「出る向きが正」と読んだ。確認: `HeatPort` の `Q_flow` は部品に入る向きが正で、`port_b.Q_flow = -Q_flow` は負です [193]。
- 症状: 式の数が合わない。原因: `connect` の本数で数えた。確認: 端子を集合にまとめ、大きさ k ごとに k 本で数える（`model_counts.py`）。
- 症状: 数は合うのに解けない。原因: `ground` のような基準が無く、電位が決まらない。`RCComponents` から外すと 21 変数と 21 本で合います（説明用で未実行）。確認: `p.v = 0` のような基準の式があるか。

## 演習

[演習 04](../exercises/04.md) の「接続集合」「符号と数」「基準電位」「誤りの指摘」と発展問題。

図解は [ch04-connection-equations.html](../figures/explainers/ch04-connection-equations.html)、ノートは `src/marimo/ch04_connection_equations.py`。

## まとめと次の章

- potential は等しく、`flow` は和が 0 で、部品に入る向きが正です。
- 大きさ k の集合は k 本を足します。`RCComponents` は 16+7 = 23 本、`HeatCapacityComponents` は 8+4 = 12 本です。

次は [05](05-numerics.md) です。

## 制約と出典

- 確認日: 2026-12-02。Python 3.12 で数えた（手元）。CI は OpenModelica 1.27.2。MSL v4.0.0 の 14 ファイルは手元の 4.0.0+maint.om と同じで、この教材が使う 4.1.0 とは `Fluid/Interfaces.mo` だけ 1 行違います（03 章）。
- 範囲: 内訳はソースを読んだ数え方で、印字は合計だけです。階層をまたぐ接続と `stream` の式は扱いません。
- 【未確認】: OpenModelica の 23 と 12 の式が表の式と 1 本ずつ対応するか。階層をまたぐ接続の符号の実例。
- [51] [Modelica Language Specification 3.6](https://specification.modelica.org/maint/3.6/)（要旨、2026-12-02。入口のページに「どの変数も手で解かなくてよい」とある。acausal の語は無い）。
- [195] [Introduction](https://specification.modelica.org/maint/3.6/introduction1.html)（2026-12-09。1.1 に「acausal connection of components governed by mathematical equations」とある。定義の文ではない。本文を取得）。
- [190] [Connectors and Connections](https://specification.modelica.org/maint/3.6/connectors-and-connections.html)（2026-12-02 UTC。本文を取得。9.1〜9.3）。
- [191] [Stream Connectors](https://specification.modelica.org/maint/3.6/stream-connectors.html)（同。15 章）。
- [192] https://github.com/modelica/ModelicaStandardLibrary/tree/v4.0.0/Modelica/Electrical/Analog（同。`Interfaces`・`Basic`・`Sources` の 8 ファイルを raw で取得）。
- [193] https://github.com/modelica/ModelicaStandardLibrary/tree/v4.0.0/Modelica/Thermal/HeatTransfer（同。`Interfaces`・`Sources`・`Components` の 5 ファイル）。
- [194] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Fluid/Interfaces.mo（同。`FluidPort`）。

[//]: # (chapter-type: v2)
