# 総合：HVAC、最適制御、検証

## 学習目標・前提・時間

目標：プラント、制御、検証基盤、実装の責任境界を設計する。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

BOPTEST は建物制御の性能評価フレームワークとして公開される。[9] Buildings は Spawn を介した EnergyPlus 実行時結合を説明する。[1] モデルベース制御は予測器と制御対象の分離、測定同化、誤差監視が要る。

## 構成と境界

```mermaid
flowchart LR
  気象予測 --> MPC
  MPC --> 設備モデル --> 室温
  室温 --> 測定同化 --> MPC
  BOPTEST --> MPC
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

目的関数の例 J=Σ(価格 p [通貨/kWh] × 消費 E [kWh] + λ × 温度偏差² [K²])。λ は通貨/K² とし、快適性制約を別途設定する。

## 手順と期待結果

最初に開ループ熱収支、次に PID、最後に予測制御を同じ入力で比較。SIL はソフト同士、HIL は実ハードをループに含み、実時間制約と安全停止を確認する。

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

予測時刻ずれ・単位・気象データと測定の時刻系・推定値の stale を確認。物理機器に接続する前に安全条件と人手介入を設計。

## 演習とヒント

価格だけを最小化すると何が欠けるか。

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../../exercises/36-integrated-hvac.md)。

## 解答・評価基準

温度快適性、設備制約、始動回数、安全性など。温度制約や重み付き罰則を追加し、ベースラインと同条件で比較する。

## 制約と確認日

BOPTEST、EnergyPlus、MPC、HIL の実行は今回未実施。概念図は統合の成功を意味しない。 情報確認日：2026-11-05 UTC。

## BOPTESTとEnergyPlusを区別する

BOPTEST はテストケース、気象・価格などの境界条件、KPI とサービス API を提供し、Modelica の信号交換ブロックから wrapper FMU を作る仕組みを持つ。[9] EnergyPlus は建物エネルギー計算側で、Buildings の Spawn 結合は別の統合経路である。[1][15] 例として同じ天候・初期状態・評価期間で既定制御と MPC を比較し、エネルギーだけでなく温度逸脱時間、ピーク、制約違反を記録する。測定同化ではセンサ値の時刻・欠測・単位を点検し、推定状態をコントローラに戻す前に不確かさを監視する。SIL 合格だけで HIL の実時間期限や機器安全は保証できない。

## Sources

[1] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/README.md — Buildings
[9] https://raw.githubusercontent.com/ibpsa/project1-boptest/master/README.md — BOPTEST

[15] https://www.energy.gov/cmei/buildings/articles/spawn-energyplus-spawn — Spawn DOE
