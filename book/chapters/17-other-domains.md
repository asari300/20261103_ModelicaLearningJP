# 化学と多分野のライブラリ

## 学習目標・前提・時間

目標：同名 Chemical を区別し、分野地図と空白を読む。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

Mateják の Chemical は反応・溶液・電気化学を扱う Modelica ライブラリ。[6] FOSSEE の OMChemSim は別の Modelica 化学プロセスコンポーネント群であり同一物ではない。[7] MSL は電気・機械・熱・流体等の汎用部品を含む。[10]

## 構成と境界

```mermaid
flowchart LR
  反応 --> 熱
  反応 --> 電気化学
  電気 --> 制御 --> 機械
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

A → B の一次反応なら dcA/dt = −k cA。cA [mol/m³]、k [1/s]、時間 [s]。定温・完全混合の仮定を明記する。

## 手順と期待結果

[カタログ](../../catalog/libraries.md) で chemical や電気を検索し、提供主体・リポジトリ・版を照合する。水素、車両、航空、最適化の候補も比較し、公式一覧を追加調査の起点とする。[12]

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

同じ名称でも package.mo、著者、URL を確認。物性、化学量論、単位系が違うモデルを無検証で接続しない。

## 演習とヒント

初期濃度 c0 の式を導き、保存則を一つ記す。

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../../exercises/17-other-domains.md)。

## 解答・評価基準

cA(t)=c0 exp(−kt)。副反応と流入出がなければ A と B の合計モル濃度は一定。

## 制約と確認日

広い分野の網羅性と候補ごとの版・実行は未確認。 情報確認日：2026-11-05 UTC。

## 電力・水素・航空・車両の具体候補

PowerSystems は AC/DC と可変周波数の系統モデルで、v2.0.0 は MSL 4.0.0 を宣言する。[23] VirtualFCS は燃料電池・電解槽・蓄電池を扱い、実行環境の制約を確認する。[26] AircraftDynamics は空力・飛行力学用で、README は 6 自由度剛体部品を未完成とする。[25] DLR の VDCWorkbench は車両制御・エネルギー管理用だが、CC BY-NC-ND 4.0 なので商用・改変物の条件に注意する。[24] ModelicaGym は Python の FMU/Gym 接続ツールであり、Modelica ライブラリと区別する。[27] 各 README の宣言はこの環境での動作実証ではない。

## Sources

[6] https://raw.githubusercontent.com/modelica-3rdparty/Chemical/master/README.md — Chemical
[7] https://raw.githubusercontent.com/FOSSEE/OMChemSim/master/README.md — OMChemSim
[10] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/README.md — MSL
[12] https://modelica.org/libraries — Modelica libraries

[23] https://raw.githubusercontent.com/modelica-3rdparty/PowerSystems/master/README.md — PowerSystems README

[24] https://raw.githubusercontent.com/DLR-VSDC/VDCWorkbench/main/README.md — VDCWorkbench README

[25] https://raw.githubusercontent.com/zeta-plusplus/AircraftDynamics/master/README.md — AircraftDynamics README

[26] https://raw.githubusercontent.com/Virtual-FCS/VirtualFCS/master/README.md — VirtualFCS README

[27] https://raw.githubusercontent.com/ucuapps/modelicagym/master/README.md — ModelicaGym README
