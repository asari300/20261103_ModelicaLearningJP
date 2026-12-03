# Modelica Standard Libraryの地図

## 学習目標・前提・時間

- 4 つの手順で、MSL の部品を領域から探せる。
- `package.mo` が引く MSL のクラスを数え、どのコネクタでつながるかを読める。
- `uses` で要求した版と、処理系が読み込んだ版を区別して書ける。

前提は [03](03-language.md)（宣言）と [04](04-acausal.md)（接続）です。時間は 45 分。次は [08](08-basic-models.md) です。

## 原理: 最上位のパッケージ

MSL は Modelica Association が言語と並行して開発する無償のライブラリで、機械・電気・磁気・熱・流体・制御の部品を含みます [10]。`Modelica` の下に 17 のパッケージが並び、v4.0.0 と v4.1.0 で同じです [210]。主軸の建築設備・熱流体・制御は Thermal・Fluid・Media・Blocks に当たります。電気と機械は、解を予測しやすい小さな系で部品の仕組みを学ぶ入口です。

右の列はこの教材の `package.mo` が引く異なるクラスの数です。

| パッケージ | 中身（配布元の 1 行説明の要約 [210]） | 引くクラス数 |
| --- | --- | --- |
| UsersGuide | 利用者向けの文書 | 0 |
| Blocks | 入出力の向きが決まった制御ブロック | 0 |
| ComplexBlocks | 複素信号のブロック | 0 |
| Clocked | 同期的なふるまいのクロックつきブロック | 0 |
| StateGraph | 階層的な状態機械 | 0 |
| Electrical | 電気（アナログ、ディジタル、機械、多相） | 4 |
| Magnetic | 磁気 | 0 |
| Mechanics | 1 次元と 3 次元の機械 | 4 |
| Fluid | 1 次元の熱流体（媒体は Media） | 3 |
| Media | 媒体の物性 | 1 |
| Thermal | 伝熱と簡単な配管流れ | 3 |
| Math | 数学関数、ベクトルと行列 | 0 |
| ComplexMath | 複素数の関数 | 0 |
| Utilities | ファイル・文字列などスクリプト用の関数 | 0 |
| Constants | 数学定数と物理定数 | 0 |
| Icons | アイコン | 0 |
| Units | 型と単位の定義 | 0 |

Blocks と Units が 0 なのは、教材の 8 つの model が単位を `unit="V"` の属性で書き、切替を `when` で書くからです。MSL の能力とは関係ありません。

## 部品の探し方

1. パッケージの木をたどります。領域の下は `Examples`・`Interfaces` と、部品の種類（`Components`・`Basic`・`Sources`・`Sensors`・`Pipes` など）に分かれます。熱は `Thermal.HeatTransfer` の `Components` に `ThermalConductor` と `HeatCapacitor`、`Sources` に `FixedTemperature` があります [211]。
2. `Examples` を見ます。電気・並進機械・伝熱・流体の下位のパッケージの一覧に、それぞれ `Examples` があります [211]〜[214]。中身は読んでおらず、使い方の見本としての質は【未確認】です。
3. コネクタの型で絞ります。つなげるのは同じ領域の端子どうしで、熱は `HeatPort`、電気は `Pin`、並進は `Flange`、流体は `FluidPort` です（変数の表は [17](17-other-domains.md)）。信号の `Blocks` は保存則を伴いません。
4. `extends` をたどります。`ThermalConductor` は端子を自分で宣言せず、`Interfaces.Element1D` から `port_a` と `port_b` を受けます [217]。継承は [06](06-design.md) です。

## 数値例 1: 教材が名前で引く MSL のクラス

`src/Modelica/msl_usage.py` が `package.mo` の 8 つの model を数えます。`RC`・`SpringMass`・`HeatCapacity`・`RoomControl` は式で書き、MSL を引きません。残る 4 つが引くクラスは異なる 15 個で、使用は 16 回です（`Boundary_pT` を `source` と `sink` で 2 回）。最上位ごとに、Electrical 4、Mechanics 4、Fluid 3、Thermal 3、Media 1 で、合計 15 です。

| クラス（`Modelica.` を略） | 使う model | 端子の型 |
| --- | --- | --- |
| `Electrical.Analog.Sources.ConstantVoltage` | RCComponents | `p` PositivePin、`n` NegativePin [215] |
| `Electrical.Analog.Basic.Resistor` | RCComponents | `p` PositivePin、`n` NegativePin [215] |
| `Electrical.Analog.Basic.Capacitor` | RCComponents | `p` PositivePin、`n` NegativePin [215] |
| `Electrical.Analog.Basic.Ground` | RCComponents | `p` Pin |
| `Mechanics.Translational.Components.Fixed` | SpringMassComponents | `flange` Flange_b |
| `Mechanics.Translational.Components.Spring` | SpringMassComponents | `flange_a` Flange_a、`flange_b` Flange_b [216] |
| `Mechanics.Translational.Components.Damper` | SpringMassComponents | `flange_a` Flange_a、`flange_b` Flange_b [216] |
| `Mechanics.Translational.Components.Mass` | SpringMassComponents | `flange_a` Flange_a、`flange_b` Flange_b [216] |
| `Thermal.HeatTransfer.Sources.FixedTemperature` | HeatCapacityComponents | `port` HeatPort_b |
| `Thermal.HeatTransfer.Components.ThermalConductor` | HeatCapacityComponents | `port_a` HeatPort_a、`port_b` HeatPort_b [217] |
| `Thermal.HeatTransfer.Components.HeatCapacitor` | HeatCapacityComponents | `port` HeatPort_a |
| `Fluid.System` | FluidCircuit | 無し（`inner` で環境の既定値を与える） |
| `Fluid.Sources.Boundary_pT` | FluidCircuit | `ports[nPorts]` FluidPorts_b [218] |
| `Fluid.Pipes.StaticPipe` | FluidCircuit | `port_a` FluidPort_a、`port_b` FluidPort_b [56] |
| `Media.Water.ConstantPropertyLiquidWater` | FluidCircuit | 端子ではなく、`Medium` として渡す媒体 [55] |

実在の `package.mo` から、熱の部品版を抜きます。

```modelica
  model HeatCapacityComponents "MSL thermal parts; compare with HeatCapacity"
    Modelica.Thermal.HeatTransfer.Sources.FixedTemperature ambient(T=293.15);
    Modelica.Thermal.HeatTransfer.Components.ThermalConductor conductor(G=10);
    Modelica.Thermal.HeatTransfer.Components.HeatCapacitor capacity(C=1000, T(start=283.15, fixed=true));
  equation
    connect(ambient.port, conductor.port_a);
    connect(conductor.port_b, capacity.port);
    annotation(experiment(StopTime=600));
  end HeatCapacityComponents;
```

式は `connect` の 2 本だけで、`ambient.port` と `conductor.port_a` はどちらも熱の端子です。CI の checkModel の印字は `RCComponents` が 23 と 23、`SpringMassComponents` が 23 と 23、`HeatCapacityComponents` が 12 と 12、`FluidCircuit` が 72 と 72 でした（CI、run 46892562086）。部品の中の式が加わった数で、`RCComponents` の内訳は [04](04-acausal.md)。部品版が式版と許容差内で一致することは、CI の `src/Modelica/verify_results.py` が比べます（`RCComponents` の `capacitor.v` と `RC` の `v` は 1e-4、他の 2 つは 1e-3）。

## 数値例 2: 要求した版と、読み込まれた版

`package.mo` の末尾は `uses(Modelica(version="4.1.0"))` で、`check.mos` と `verify.mos` も `loadModel(Modelica, {"4.1.0"})` で 4.1.0 を要求します。S104（2026-12-03）までは 4.0.0 を要求しており、CI の `openmodelica` ジョブのログに次の通知がありました（run 46892562086）。

```text
Notification: ModelicaLearningJP requested package Modelica of version 4.0.0. Modelica 4.1.0 is used instead which states that it is fully compatible without conversion script needed.
```

4.1.0 にそろえたので、この通知は出ません（手元で実行、2026-12-03）。要求と読み込みが違う例は Buildings v12.1.0 で、`uses` は 4.0.0、`buildings` ジョブは `Buildings requested package Modelica of version 4.0.0 …` と、同じ形で通知しました（同じ run、[11](11-buildings.md)）。確かめるには `uses`、`getVersion(Modelica)`、翻訳ログの通知を読みます。「互換」は処理系の通知の文で、互換性を確かめたわけではありません。

## 構成図

```mermaid
flowchart LR
  E[Electrical 4] -->|Pin| RCC[RCComponents]
  M[Mechanics 4] -->|Flange| SMC[SpringMassComponents]
  T[Thermal 3] -->|HeatPort| HCC[HeatCapacityComponents]
  F[Fluid 3] -->|FluidPort| FC[FluidCircuit]
  Me[Media 1] -->|Medium| FC
```

左が領域、数字が引くクラス数、右が部品をつなぐ model です。矢印の上の語はつなぐコネクタの型の種類です。`Blocks` は 0 件なので描きません。

## 実行

```bash
python3 src/Modelica/msl_usage.py
python3 -m unittest tests.test_ch07_msl_usage -v
omc src/Modelica/msl_version.mos
```

1 本目は引くクラスの一覧を出し、2 本目は本文の表との一致を試験します。3 本目は OpenModelica が要り、要求した 4.1.0 に対して読み込まれた版を印字します。

## 期待結果と図の読み方

この章に結果の図はありません。数えるのは名前だけで、部品の時間応答は [08](08-basic-models.md) と [09](09-fluid-media.md) です。

| 確かめること | 期待 | 区分 |
| --- | --- | --- |
| `msl_usage.py` の数 | 異なるクラス 15、使用 16、最上位ごとに 4・4・3・3・1 | 手元で実行（Python、正規表現） |
| `getVersion(Modelica)` | `"4.1.0"` | 手元で実行（omc 1.27.2）。CI は回さず、run 46892562086 の通知が同じ事実（4.1.0 が使われた） |
| checkModel の印字 | 23・23・12・72 | CI の既存の記録（run 46892562086） |
| 端子の型の表 | 配布元のソースの宣言と一致 | 手で読んだ（機械の照合は無い） |

Python の一致は OpenModelica が通した証拠ではありません。

## よくある誤りと切り分け

- 症状: `Class Modelica not found`。原因: MSL が読み込まれていません。確認: `loadModel(Modelica)` が `true` を返すかを見ます。
- 症状: 要求した版で動いたと書いたら、別の版が使われていた。原因: `uses` と `loadModel` は要求で、処理系が替えます。確認: `omc src/Modelica/msl_version.mos`。
- 症状: `Blocks` の信号線を `HeatPort` につなぎたくなる。原因: 信号と物理端子は別物です。確認: 両端の宣言を `extends` までたどり、端子の型を比べます（説明で、実行していません）。

## 演習

[演習 07](../exercises/07.md) の「数える」「領域」「端子」「版」「誤りの指摘」と発展問題の 6 問。

図解は [ch07-msl-usage-map.html](../figures/explainers/ch07-msl-usage-map.html)、ノートは `src/marimo/ch07_msl_usage_map.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- MSL は 17 のパッケージで、この教材は Electrical・Mechanics・Fluid・Thermal・Media の 15 クラスだけを引きます。
- 部品は領域のコネクタでつながり、端子は `extends` の先に書いてあります。
- この教材は MSL 4.1.0 を要求し、4.1.0 が読み込まれます。版は処理系の出力で確かめます。

次は [08](08-basic-models.md) です。

## 制約と出典

- 確認日: 2026-12-02 UTC。数えたのは Python 3.12（手元）。CI は OpenModelica 1.27.2。
- 範囲: 数えるのは `package.mo` の名前の字面で、`extends` の先と `import` は数えません。`ThermalPlant.mo` と `Decay.mo` は MSL を引きません。
- 【未確認】: `Examples` の中身、他の内訳、4.0.0 を実際に読み込んだときのふるまい。
- 配布元のファイルは全文を取得し、必要な宣言を読みました（要約を使っていません）。端子の表で番号の無い行はそのクラス自身の `.mo`（v4.1.0）の宣言を読みました。

| 番号 | URL | 裏づける事実 |
| --- | --- | --- |
| [10] | https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/README.md | 用途、3-Clause BSD、現行は v4.1.0（2025-05-23） |
| [55] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Media/Water/package.mo | `ConstantPropertyLiquidWater` の定義（v4.1.0 も同一、2026-12-03） |
| [56] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Fluid/Pipes.mo | `StaticPipe` は `PartialStraightPipe` から `PartialTwoPort` を受ける（v4.1.0 も同じ、2026-12-03） |
| [210] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/package.order | 17 のパッケージの並び（v4.0.0 も同じ）。1 行説明は各パッケージの冒頭 |
| [211] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Thermal/HeatTransfer/package.order | `Examples`・`Components`・`Sources`・`Sensors`・`Interfaces` |
| [212] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Electrical/Analog/package.order | `Examples`・`Basic`・`Sources`・`Interfaces` |
| [213] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Mechanics/Translational/package.order | `Examples`・`Components`・`Sources`・`Interfaces` |
| [214] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Fluid/package.order | `Examples`・`Pipes`・`Sources`・`Interfaces` |
| [215] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Electrical/Analog/Interfaces/TwoPin.mo | `p` は PositivePin、`n` は NegativePin |
| [216] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Mechanics/Translational/Interfaces/PartialTwoFlanges.mo | `flange_a` は Flange_a、`flange_b` は Flange_b |
| [217] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Thermal/HeatTransfer/Interfaces/Element1D.mo | `port_a` は HeatPort_a、`port_b` は HeatPort_b |
| [218] | https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Fluid/Sources.mo | `Boundary_pT` の `ports` は FluidPorts_b の配列 |

[//]: # (chapter-type: v2)
