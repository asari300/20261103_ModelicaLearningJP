# 演習 29: Modbus TCPとレジスタ

## 目的
レジスタ上の整数表現をTCP通信と単位変換に分解する。

## 問題1: 計算
−1.0 ℃の格納値を符号なし10進数に変換する。

## ヒント1
単位を揃えてから [章の原理](../book/chapters/29-modbus.md) の式を用いる。

## 解答1
−10の16 bit 2の補数は65526。復号は65526−65536=−10、10で割り−1.0 ℃。

## 問題2: 実行
章の実行手順を実施し、実装された対象と実行していない外部対象を区別する。

## ヒント2
期待出力だけでなく、依存不足の表示や実通信・模擬の境界を確認する。

## 解答2・評価
`python3 examples/controls/modbus_loopback.py` → `loopback FC03 register 0: 21.5 °C`。実socketだが両端自作であり、他社機器との相互運用試験ではない。`.venv-integration/bin/python -m unittest tests.test_modbus_fmu_integration -v`はloopback読値を公式Feedthrough FMUに渡す。FMUの単位未指定のため℃は試験上の仮定。 結果と異なるときはエラー全文を記録する。

## 問題3: 安全・検証
境界の不一致または測定誤差を一つ挙げ、どの検証で検出できるか説明する。

## 解答3・評価
loopback以外のアドレスはValueError。アドレス誤り、unit ID、応答長、符号・word順を確認する。テストはnetwork fault injectionを網羅しない。 clientは毎回接続し直すため再接続は新規接続として試験。通信断・タイムアウト・古い値は出力安全側へ、装置に合わせた仕様を別途設計する。実設備への接続は禁止。 失敗を成功に数えないこと。
