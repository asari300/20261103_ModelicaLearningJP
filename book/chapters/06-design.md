# 再利用できるモデルの設計

## 学習目標・前提・時間

- `package.mo` と `package.order` から、パッケージの構成を読める。
- `extends` の共有と、`replaceable`・`redeclare` の差し替えを区別できる。
- `block` と、`input`・`output` を付けた model を使い分けられる。

前提は [03](03-language.md) です。コネクタは [04](04-acausal.md)、MSL の部品の地図は [07](07-msl.md) にあります。時間は 40 分。

## 原理: 部品に分ける単位とパッケージの構成

部品は 1 つの物理の関係ごとに分け、境はコネクタか `input`・`output` に出します。[package.mo](../../src/Modelica/ModelicaLearningJP/package.mo) の 8 つの model は、自分の式を持つ 4 つ（`RC` など）と、MSL の部品を `connect` でつなぐ 4 つ（`FluidCircuit` など）に分かれます。

| ファイル・句 | 役割 | このリポジトリ |
| --- | --- | --- |
| `package.mo` | ディレクトリにした package の本体 [202] | `ModelicaLearningJP` |
| `package.order` | 中のクラスを 1 行 1 名で並べる [202] | 8 行 |
| `within` | 入れ物のクラスの名前。最上位は名前なし [202] | `within ;` |

`Modelica.Mechanics.Rotational` は `within Modelica.Mechanics;` で始まります [202]。

## 継承: extends と partial

`extends` は基底クラスの要素を取り込み、`final` でない要素は取り込んだ側が変更できます [200]。`partial` は、そのクラスだけでは使えない基底の印です [201]。

MSL の `StaticPipe` は `PartialStraightPipe` を、それは `PartialTwoPort` を `extends` します [203]。`PartialTwoPortTransport` は `extends PartialTwoPort(final port_a_exposesState=false, ...)` と、`final` で値を固定します [203]。`package.mo` は `extends` も `partial` も使いません。基底が深いと式の出どころが遠くなります。

## 置換: replaceable と redeclare

`replaceable` を付けた型や部品は、後から `redeclare` で替えられます [200]。替え先は拘束型の部分型でなければならず、`constrainedby` で書かなければ宣言した型自身が拘束型です [200]。実例は `FluidCircuit` です。

```modelica
    replaceable package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater;
    // ...
    Modelica.Fluid.Sources.Boundary_pT source(redeclare package Medium=Medium, nPorts=1, p=200000, T=293.15);
    Modelica.Fluid.Sources.Boundary_pT sink(redeclare package Medium=Medium, nPorts=1, p=100000, T=293.15);
    Modelica.Fluid.Pipes.StaticPipe pipe(redeclare package Medium=Medium, length=10, diameter=0.05);
```

`PartialTwoPort` は `replaceable package Medium = Modelica.Media.Interfaces.PartialMedium` を持ち [203]、`FluidCircuit` は自分の `Medium` を 3 つの部品へ `redeclare` します。

```mermaid
flowchart LR
  FC[FluidCircuit の Medium] -->|redeclare package| SP[StaticPipe]
  SP -->|extends| PS[PartialStraightPipe]
  PS -->|extends| TP[PartialTwoPort]
  TP -->|replaceable package| PM[PartialMedium が拘束型]
```

次は説明用で、手元の omc で実行しました。

```modelica
partial model Source
  Real q(unit="W");
end Source;
model SmallSource
  extends Source;
  parameter Real power(unit="W")=100;
equation
  q=power;
end SmallSource;
model LargeSource
  extends Source;
  parameter Real power(unit="W")=200;
equation
  q=power;
end LargeSource;
model Consumer
  replaceable model Heat = SmallSource constrainedby Source;
  Heat heater;
end Consumer;
model Variant
  Consumer c(redeclare model Heat = LargeSource);
end Variant;
```

`Consumer` は 100 W、`Variant` は 200 W になります。

## 因果のあるブロック: block・input・output

`block` は model と同じですが、公開のコネクタの変数すべてに `input` か `output` を付けます [201]。向きが決まるので制御器に向きます。熱や流体の部品は非因果です（[04](04-acausal.md)）。

MSL の `Modelica.Blocks.Continuous.PI` は `extends Interfaces.SISO;` と書き、`SISO` は `RealInput u` と `RealOutput y` を持つ partial block です。`RealInput` は `input Real` のコネクタです [203]。

教材の `ThermalPlant` は block でなく、model の次の宣言が FMU の入出力です（[21](21-fmu-export.md)）。

```modelica
  input Real TEnv(unit="K") = 293.15;
  input Real Q(unit="W") = 0;
  output Real T(unit="K", start=T0, fixed=true);
```

## パラメータの公開: parameter・既定値・final

`parameter Real R(unit="Ohm")=1;` の `=1` が既定値で、`RC(R=2, C=1)` と修飾すれば基底を直さずに替えられます。時定数 R×C は 2 秒です。変えさせない要素は `final` にします [200]。値の修飾（`SmallSource h(power=150)`）と型の置換（`redeclare model Heat = LargeSource`）は別の操作です。

## 数値例 1: package.mo の中を数える

`package.mo` と `package.order` を数えます。

| 数えるもの | 数 |
| --- | --- |
| `package.order` の行と、`package.mo` の model | 8 と 8（並びも同じ） |
| 自分の式を持つ model と、`connect` だけの model | 4 と 4 |
| `extends`・`partial`・`block` | 0・0・0 |
| `replaceable` と `redeclare` | 1 と 3（すべて `FluidCircuit`） |
| `ThermalPlant.mo` の `input` と `output` | 2 と 1 |

継承は MSL の側にあります。数は `tests/test_ch06_package_structure.py` が見ます。

## 数値例 2: extends の段数を数える

MSL の `extends` の連なりを数えます。

| 部品 | 連なり | 段 |
| --- | --- | --- |
| `StaticPipe` | → `PartialStraightPipe` → `PartialTwoPort` | 2 |
| `PI` | → `SISO` → `Icons.Block` | 2 |

どちらも途中の基底は partial で、端の `PartialTwoPort` と `Icons.Block` に `extends` はありません。手元の MSL で数え、同じ行を配布元でも確かめました [203]。派生ライブラリでは `extends` の先頭の名前が替わります（[12](12-ibpsa.md)）。

## 実行

```bash
grep -nE "extends|partial|replaceable|redeclare" src/Modelica/ModelicaLearningJP/package.mo
python3 src/Modelica/model_counts.py
python3 -m unittest tests.test_ch06_package_structure -v
```

1 本目は `FluidCircuit` の 4 行、2 本目は式を持つ model の数、3 本目は表との一致です。

## 期待結果と図の読み方

この章に結果の図はありません。

| 確かめること | 期待 | 区分 |
| --- | --- | --- |
| `grep` の出力 | 4 行 | 手元で実行 |
| 数値例 1 の表 | 試験が一致を見る | 手元で実行（Python） |
| `extends` の連なり | 2 段と 2 段 | 読んだだけ（MSL のソース） |
| `Source`・`Consumer` のスニペット | `Consumer` は 100 W、`Variant` は 200 W | 手元で実行（omc 1.27.2、2026-12-23） |

## よくある誤りと切り分け

- 症状: `redeclare` が効かない。原因: 宣言に `replaceable` が無い。確認: `grep -n replaceable` です。
- 症状: `redeclare` が拒否される。原因: 替え先が拘束型の部分型でない。確認: 拘束型と替え先の `extends` の連なりを比べます。
- 症状: 派生側で値を変えられない。原因: 基底の `final`。確認: `extends` の修飾を見ます。

## 演習

[演習 06](../exercises/06.md) の「時定数」「数える」「修飾と置換」「block」「誤りの指摘」と発展問題。

図解は [ch06-package-design.html](../figures/explainers/ch06-package-design.html)、ノートは `src/marimo/ch06_package_design.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- パッケージは `package.mo` と `package.order` で組み、部品は 1 つの物理の関係ごとに分けます。
- `extends` は共有、`replaceable` と `redeclare` は差し替えです。
- 向きを決めるなら `block` か `input`・`output` です。

次は [07](07-msl.md) です。

## 制約と出典

- 確認日: 2026-12-02。MSL は手元の 4.0.0+maint.om を読み、配布元の v4.0.0 は要旨のみ。v4.1.0 も同じ（全文、12-03）。
- [51] [Modelica Language Specification 3.6](https://specification.modelica.org/maint/3.6/)（要旨、2026-12-02）。
- [200] [Inheritance, Modification, and Redeclaration](https://specification.modelica.org/maint/3.6/inheritance-modification-and-redeclaration.html)（同。7.1 extends、7.2.6 final、7.3 redeclare・constrainedby。要約モデル経由）。
- [201] [Classes, Predefined Types, and Declarations](https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html)（同。4.6 block、4.4.2 partial。要約モデル経由）。
- [202] [Packages](https://specification.modelica.org/maint/3.6/packages.html)（同。13.4.1 package.mo・package.order、13.4.3 within。要約モデル経由）。
- [203] Modelica Standard Library v4.0.0（同。raw の本文を要約モデル経由で確認）: https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/ の `Fluid/`・`Blocks/`。
- [308] 仕様 5.4（2026-12-09。本文）。`outer` は最も近い同名の `inner` を指す。

[//]: # (chapter-type: v2)
