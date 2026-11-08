# 演習 26: OpenFOAMと熱境界

## 目的
0Dと3Dの熱授受を定義し、保存則と数値誤差を分けて評価する。

## 問題1: 計算
wallHeatFlux q=[10,20] W/m²（CFD内向きが正）、A=[2,3] m²の界面積分は？

## ヒント1
単位を揃えてから [章の原理](../chapters/26-openfoam.md) の式を用いる。

## 解答1
Q=10×2+20×3=80 W（wallHeatFlux正はCFD内向き）。CFD側の流入は+80 W、0D側は−80 W。step・時刻の不一致なら古い値として拒否する。

## 問題2: 実行
章の実行手順を実施し、実装された対象と実行していない外部対象を区別する。

## ヒント2
期待出力だけでなく、依存不足の表示や実通信・模擬の境界を確認する。

## 解答2・評価
Foundation 12環境で `blockMesh && foamRun` は未検証。`python3 -m unittest tests.test_openfoam_field -v` は人工fieldの80 W、5 sで0D側−400 J、300→296 Kを検査する。合成fixtureであり実CFDではない。 結果と異なるときはエラー全文を記録する。

## 問題4: field符号と刻み
人工fieldの`wallHeatFlux=[10,20]` W/m²、面積`[2,3]` m²、熱容量100 J/K、初期300 K、5秒で0D温度は？ `python3 -m unittest tests.test_openfoam_field -v` で合成fixtureと刻み掃引を実行し、独立した固定温度との差も確認する。

## ヒント・解答4
Foundation 12 solidの`wallHeatFlux`正はCFD内向き。0Dへは−80 W、−400 J、296 K。独立した固定温度300 Kとの差は−4 K。一定人工流束の刻み1、0.5、0.25 sはこの積分では同じ結果だが、これは実CFDの刻み収束を証明しない。再現手順・限定・未検証は[記録](../../doc/reports/openfoam-field-validation.md)。

## 問題3: 安全・検証
境界の不一致または測定誤差を一つ挙げ、どの検証で検出できるか説明する。

## 解答3・評価
`foamRun: command not found` はFoundation 12未導入または環境未読込。case成功を推測しない。正しい版の環境を準備し、blockMeshと初期条件から再確認する。 単独CFDは他モデルと連成せず固定温度で解き、定常線形温度分布とkAΔT/Lを照合。連成後は両側の界面積分の和と各領域の蓄熱変化・外部熱源の時間積分を比較。通信刻みΔt、Δt/2、Δt/4を同じ終時刻で比較し、さらにメッシュも細分する。 失敗を成功に数えないこと。
