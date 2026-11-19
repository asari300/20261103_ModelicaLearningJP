# 31 KNX group addressとDPT

## 学習目標・前提・時間
group addressとデータ型、gateway越しの限界を区別する。前提: Python、温度と熱量の基本。目安45分。実設備には接続しない。

## 原理と変数
group address 1/2/3 は教室内の識別子で温度[℃]を格納するmock。KNXのDPT 9.001は温度の2-octet floating-point形式で、単にPython floatを送ればKNX telegramになるわけではない。

## 構成とデータの流れ

```mermaid
flowchart LR
  Value[Python float °C] --> Mapping[1/2/3 + DPT 9.001 契約]
  Mapping --> Gateway[loopback tunnel emulator]
  Gateway -.未接続.-> Bus[実KNX bus]
```

矢印は契約上の情報の流れを表し、実接続の存在を保証しない。

## 信号と境界条件
点表にはgroup address、読取/書込、DPT、単位、許容範囲、更新周期、所有者を明記。DPT 1はboolean、DPT 9.001は温度といった型が一致しないと変換できない。

## 実装と読解
[mock_point](../../src/Python/controls/extended.py)と[DPT 9温度codec](../../src/Python/controls/adapters.py)に加え、[loopback例](../../src/Python/controls/protocol_loopback.py)はXKNXのframe/cEMI APIでUDP接続、トンネルrequest/ackとgroup read/responseを送る。完全なgatewayや実busではなく、KNX Secureもない。

## 実行と期待結果
`python3 -m unittest tests.test_adapter_acceptance -v`。20 ℃のDPT 9コードは`07d0`、負値の復号・往復も検査する。protocol通信試験ではない。

## 比較・検証方法
再接続前に値の鮮度を無効化し、再読込と許可状態の確認後に出力を許す。実gateway、バス回線、ネットワーク遅延はこのmockでは評価不能。

## よくあるエラーと対処
未知のgroupや範囲外はValueError。アドレス文字列が正しくてもDPTと単位の合致は自動保証されない。

## 演習・ヒント
1/2/3に温度21 ℃を関連付ける場合、最低限記録する型・単位は？ ヒント: 式の変数・単位・符号を先に揃える。[追加演習](../exercises/31-knx.md)。

## 解答・評価基準
DPT 9.001、℃、read/write権限と範囲。loopback通信は限定実装だが実gatewayやbusは未接続である。

## 制約と一次出典
確認日2026-11-05 UTC。一次資料: https://www.knx.org/。実行範囲と制約は[検証記録](../../doc/reports/controls-cfd-validation.md)。

## UDP tunnel演習（追加）
[固定依存と検証記録](../../doc/reports/protocol-loopback-validation.md)を用意して `.venv-protocols/bin/python src/Python/controls/protocol_loopback.py` を実行。接続要求→応答、group readを含むtunnel request→ack、DPT 9.001応答を含む逆方向request→ackが127.0.0.1上で流れ、21.5 ℃になる。XKNXはframeとcEMIのcodecとして使い、完全なXKNX clientとの相互運用ではない。実機探索、heartbeat、secure、再送はない。
