# 29 Modbus TCPとレジスタ

## 学習目標・前提・時間
レジスタ上の整数表現をTCP通信と単位変換に分解する。前提: Python、温度と熱量の基本。目安45分。実設備には接続しない。

## 原理と変数
本例はholding register 0に符号付き16 bit整数の0.1 ℃単位を格納。値v[℃]はrawの2の補数を符号拡張して10で割る。FC03が読取、register番号0は通信上の0-based addressである。

## 構成とデータの流れ

```mermaid
flowchart LR
  Client[loopback client] -->|MBAP + FC03| Server[127.0.0.1 server]
  Server -->|uint16 0.1 C| Client --> Decode[符号拡張]
```

矢印は契約上の情報の流れを表し、実接続の存在を保証しない。

## 信号と境界条件
MBAPはtransaction ID・protocol ID・length・unit ID、続いてPDU。float32を2レジスタで運ぶ場合はbyte/word順を契約に書く。例の固定int16形式を一般の機器に当てはめない。

## 実装と読解
[実TCPの最小例](../../src/Python/controls/modbus_loopback.py)、[float32変換](../../src/Python/controls/extended.py)、[FC03読値→FMU変数setter写像](../../src/Python/controls/adapters.py)。setterは注入式で、明示したKまたはdegCに変換する。loopbackとmock setterに加え、公式Feedthroughを使う[結合試験](../../tests/test_modbus_fmu_integration.py)もある。このFMUの単位属性は未指定で、degCは試験上の仮定である。FMUメタデータの単位照合・鮮度管理・実設備接続は未実装。書込みFCはサーバで実装していない。

## 実行と期待結果
`python3 src/Python/controls/modbus_loopback.py` → `loopback FC03 register 0: 21.5 °C`。実socketだが両端自作であり、他社機器との相互運用試験ではない。`python3 -m unittest tests.test_adapter_acceptance -v` はFC03読値−1 ℃をmock setterに272.15 Kで渡す。

## 比較・検証方法
clientは毎回接続し直すため再接続は新規接続として試験。通信断・タイムアウト・古い値は出力安全側へ、装置に合わせた仕様を別途設計する。実設備への接続は禁止。

## よくあるエラーと対処
loopback以外のアドレスはValueError。アドレス誤り、unit ID、応答長、符号・word順を確認する。テストはnetwork fault injectionを網羅しない。

## 演習・ヒント
−1.0 ℃の格納値を符号なし10進数に変換する。 ヒント: 式の変数・単位・符号を先に揃える。[追加演習](../exercises/29-modbus.md)。

## 解答・評価基準
−10の16 bit 2の補数は65526。復号は65526−65536=−10、10で割り−1.0 ℃。

## 制約と一次出典
確認日2026-11-05 UTC。一次資料: https://www.modbus.org/modbus-specifications。実行範囲と制約は[検証記録](../../doc/reports/controls-cfd-validation.md)。
