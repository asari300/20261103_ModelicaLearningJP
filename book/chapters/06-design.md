# 再利用できるモデルの設計

## 目標と前提
40分。03〜04章を前提に、共通部分の抽象化と実装の置換を区別します。変更の影響範囲を説明できることが目標です。

## packageによる整理
[例のpackage](../../src/Modelica/ModelicaLearningJP/package.mo)はRCと熱容量をひとまとめにします。名前空間を分けることで同名モデルの衝突を避けやすくなります。

## extendsと継承
`extends Base;` は基底クラスの定義を取り込む仕組みです。[1] 共通パラメータを一箇所に置けますが、深い継承はどこから式が来たか見えにくくします。

## partialと契約
`partial model` は未完成な共通定義を表します。[1] 例えば熱源の共通インターフェースを定め、具体的な熱供給式は派生側に残す設計ができます。

```mermaid
classDiagram
  class HeatSource { +Q }
  class ElectricHeater
  class HeatPump
  HeatSource <|-- ElectricHeater
  HeatSource <|-- HeatPump
```

概念図は共通契約と二つの実装を区別します。例のpackageにはこのクラス自体は含まれません。

## replaceableとredeclare
`replaceable` は置換可能な型や部品を宣言し、`redeclare` はその具体型を変更します。[1] 流体の媒体選択に使える一方、インターフェースと物性の互換性を確認する必要があります。

## 修飾
インスタンス化時に `RC(R=2, C=1)` とすればパラメータを変更できます。RはΩ、CはFで、時定数RCは2秒です。基底を直接変更せず設定を切り替えられます。

## 実行と期待結果
`python3 src/Python/examples/basics.py` で既定のR=C=1の応答を確認します。[コード](../../src/Python/examples/basics.py)。上の修飾値は説明例で、Pythonの既定値は自動で変わりません。

## エラーと演習
redeclare先が要求インターフェースを満たさない場合は型や制約を照合します。[演習06](../exercises/06.md)で時定数を計算し、解答を確認します。

## 版と出典
確認日 2026-11-05 UTC。構文は言語仕様3.6参照、Modelicaの実行は未確認です。[1] [Modelica Language Specification 3.6](https://specification.modelica.org/maint/3.6/)。

### 制約付きの置換と修飾の読み方
以下は構文の説明用で未実行です。`partial` の共通変数と、置換先が守るべき型を区別します。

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

`Consumer` の既定は100 W、`Variant` は200 Wの型に置き換える意図です。`power` の値だけの変更は例えば `SmallSource h(power=150)` のような部品修飾です。クラス置換と値変更は別です。制約に合わないredeclareは拒否されるので、まず基底型と名前を確認します。ソースの物理的振る舞いまで型制約が保証するわけではありません。
