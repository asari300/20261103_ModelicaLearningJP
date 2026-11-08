# 演習 32: FMU・制御・通信の分離

## 目的
simulation timeとwallclock、信号の鮮度、安全境界を区別する。

## 問題1: 計算
FMU温度293.15 KをPIDの℃入力に変換すると？

## ヒント1
単位を揃えてから [章の原理](../chapters/32-integration.md) の式を用いる。

## 解答1
20 ℃。絶対値は273.15を引く。温度差はKと℃で同じ数値。

## 問題2: 実行
章の実行手順を実施し、実装された対象と実行していない外部対象を区別する。

## ヒント2
期待出力だけでなく、依存不足の表示や実通信・模擬の境界を確認する。

## 解答2・評価
OpenModelica環境で `cd src/Modelica/ThermalPlant && omc export.mos` でFMI 2 CS生成を試す。OpenModelica生成FMUでの制御ループは、CI（OpenModelica 1.27.2、S016、run 42460560782）でC製熱FMUとの最大差が陽的オイラー版0.0239 K、CVODE版0.0127 Kだった。独立C実装の熱FMU閉ループも実行済み。また `.venv/bin/python src/Python/controls/fmu_bridge.py data/cache/fmi-ssp/Feedthrough.fmu` は実FMU信号とMockPlantを接続し `FMU=18.0 C output=1.0 mock_plant=19.0 C` と表示した。`.venv/bin/python -m unittest tests.test_modbus_fmu_integration -v`はFC03 loopback→Feedthroughの試験であり、単位未指定の同FMUに℃を仮定している。 結果と異なるときはエラー全文を記録する。

## 問題3: 安全・検証
境界の不一致または測定誤差を一つ挙げ、どの検証で検出できるか説明する。

## 解答3・評価
`omc: command not found` は未導入。無関係なFeedthrough FMUを設備モデルと誤認しない。測定staleや通信失敗を前回値で黙って埋めない。 公式Feedthrough FMUの別テスト成功は設備FMUの成功ではない。FMU初期化、setReal、doStep、getReal、終了を明示し、独立した解析解および遅延・再接続負例と比較する必要がある。 失敗を成功に数えないこと。

## 熱FMU追試

温度が11秒古い場合の加熱指令は？ 評価: PIDの安全分岐で0 W、実機の安全認証ではない。 [再現手順](../../src/C/thermal-fmu/README.md)。
