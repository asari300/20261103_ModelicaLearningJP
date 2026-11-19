# Modelica Standard Libraryの地図

## 目標と前提
35分。部品ライブラリと処理系を区別し、電気・機械・熱・流体のどの領域から始めるかを選べるようになります。04章の接続を前提とします。

## Blocks
Blocksは信号処理や制御の構成に役立ちます。例えば制御器出力を設定値と測定値から計算します。信号線の向きと物理ポートの保存則を混同しないことが重要です。

## ElectricalとMechanics
Electricalで電圧と電流、Mechanicsで変位・速度・力を扱います。まずRCやばね質点のように、解の予測ができる小さな系を選びます。[対応例](../../src/Modelica/ModelicaLearningJP/package.mo)

## Thermal
熱容量に流入する熱流は温度を変化させます。熱容量C [J/K] と温度T [K] を用い、`C*der(T)=Q`、QはWです。

## FluidとMedia
Fluidの配管や境界には媒体モデルを与えます。Mediaは密度などの物性に関係します。媒体の適合性と流体境界の条件が計算結果を左右します。[2]

```mermaid
flowchart LR
  M[Media: 物性] --> F[Fluid: 配管と境界]
  B[Blocks: 制御信号] --> F
  T[Thermal: 熱交換] --> F
```

図は依存の概念図で、配線図そのものではありません。

## モデル選択
最初に決めるのは精密さではなく、何を予測するかです。配管全体の圧力損失だけが必要なら、3次元の速度分布を表現しない簡単なモデルが候補になります。

## 実行と期待値
`python3 src/Python/examples/basics.py` でRCを実行し、電圧が1 Vへ近づくことを確認します。これは標準ライブラリの電気部品を動かす試験ではありません。

## エラーと演習
`Class Modelica not found` が出たらMSLの導入と検索パスを確認します。[演習07](../exercises/07.md)では目的に応じた領域を選びます。

## 版と出典
確認日 2026-11-05 UTC。例はMSL 4.0.0想定、実ツール上の読み込みと実行はCI（OpenModelica 1.27.2、MSL 4.0.0、2026-11-08、S012）で確認（RCComponents、SpringMassComponents、HeatCapacityComponentsを含む8モデル）。[2] [MSL 4.0.0 Fluid User's Guide](https://doc.modelica.org/Modelica%204.0.0/Resources/helpDymola/Modelica_Fluid_UsersGuide.html)。

### 実際の名前と役割をたどる
[package.mo](../../src/Modelica/ModelicaLearningJP/package.mo) の `RCComponents` は `Electrical.Analog.Sources.ConstantVoltage`、`Basic.Resistor`、`Basic.Capacitor`、`Basic.Ground` を接続します。`SpringMassComponents` は `Mechanics.Translational.Components` のFixed、Spring、Damper、Massを使い、`HeatCapacityComponents` は `Thermal.HeatTransfer` のFixedTemperature、ThermalConductor、HeatCapacitorを使用します。比較元の式モデルと同じ初期値・設定値を使う設計です。`FluidCircuit` の媒体は `Media.Water.ConstantPropertyLiquidWater`、流路は `Fluid.Pipes.StaticPipe` です。`Blocks` は信号、他の物理ポートは接続に保存則を伴います。これらは静的教材でコンパイル未確認です。一次資料 [MSL 4.0.0 Mechanics Components](https://doc.modelica.org/Modelica%204.0.0/Resources/helpDymola/Modelica_Mechanics_Translational_Components.html)（2026-11-05 UTC取得）。
