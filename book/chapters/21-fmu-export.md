# 21 ModelicaからFMUを生成する

## 学習目標・前提・時間
目的はModelicaからのFMU生成の境界と検証範囲を説明できること。前提は基本的な微分方程式とPython、目安30分。安全上、実設備に接続しない。

## 原理と用語
熱容量モデル C dT/dt = G(Tenv−T)+Q をCSとしてexportする。CはJ/K、GはW/K、TはK、QはWである。初期温度はパラメータ T0（既定 293.15 K）で与える（S016）。

## 適用時の判断
定常点は T∞=Tenv+Q/G、時定数は C/G=100 s。一定入力の解析解とFMU結果を比較し、初期値と出力時刻を揃える。CI（OpenModelica 1.27.2）で生成・比較した。刻み10 sではFMUは陽的オイラー法の漸化式と5.68e-14 Kで一致し、解析解とは0.96 K（刻み1 sでは0.0924 K）離れる（S012、run 42459071712）。FMU内の積分法をCVODEにすると、刻み10 sでの解析解との最大差は5.79e-4 Kになる（S014、run 42459651986）。

## データの流れ

```mermaid
flowchart LR
  A[入力と単位の確認] --> B[モデル・変換]
  B --> C[出力と品質]
  C --> D[残差・範囲の確認]
```

入力と出力の対応を保つため、各境界で単位、時刻、失敗時の扱いを確認する。矢印は実ネットワークの存在を意味しない。

## コードと具体例
熱モデルの定常温度は `T_ss = Tenv + Q/G`、時定数は `tau=C/G` [s]。定数入力なら `T(t)=T_ss+(T(0)-T_ss) exp(-t/tau)` と比較できる。温度はK、熱入力QはW、GはW/K、CはJ/K。これらを混ぜて摂氏との差分を絶対温度と扱わない。

```sh
cd src/Modelica/ThermalPlant
omc export.mos
```

[モデル](../../src/Modelica/ThermalPlant/ThermalPlant.mo)をFMI 2 CSとして出力する手順。結果の実測はCIの `openmodelica` ジョブ（`src/Modelica/verify.mos` と `verify_results.py`）が行い、出力だけでは解の正しさは証明できない。

## 実行と期待値
`omc --version` の後、上のexportを実施し、生成FMUのmodelDescriptionと定常解・時定数を照合する。

## エラーと対処
`omc: command not found`はコンパイラ未導入。失敗をFMU生成成功と記録しない。

## 演習
Q=100 W、Tenv=293.15 Kの定常温度は？ ヒント: 対象の入力と符号を上の定義に戻す。

## 解答・評価
303.15 K。 根拠と単位を説明できたかを評価する。

## 制約と一次出典
確認日2026-11-05 UTC、対象: OpenModelica 1.27.2（CI、2026-11-08）。2026-11-05 時点は版未確認。一次情報: https://fmi-standard.org/docs/3.0.2/ 。取得状態は[出典台帳](../../doc/research/sources-integration.json)を参照。実行済み範囲と未実施は[検証記録](../../doc/reports/integration-validation.md)。

## C製熱FMUによる再現可能な閉ループ

一定入力TEnv=300 K、Q=50 W、C=1000 J/K、G=10 W/K、初期293.15 Kを100秒保持すると、解析解とFMPyの出力が一致する（テストは温度10桁まで）。これは独立C製FMUでありOpenModelica生成物ではない。 [手順・式と制約](../../src/C/thermal-fmu/README.md)、[検証記録](../../doc/reports/thermal-closed-loop-validation.md)、[CSV](../../data/thermal-native/thermal_closed_loop.csv)、[SVG](../../data/thermal-native/thermal_closed_loop.svg)。
