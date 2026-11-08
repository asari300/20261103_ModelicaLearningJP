# 30 BACnetと優先度

## 学習目標・前提・時間
オブジェクト、プロパティ、優先順位と所有権を説明する。前提: Python、温度と熱量の基本。目安45分。実設備には接続しない。

## 原理と変数
例の観測点 analogInput:1 は温度[℃]を表す教室内の名前。BACnetのobject identifierとpresent-value、unitsは別属性であり単に変数名を合わせるだけでは相互運用できない。

## 構成とデータの流れ
```mermaid
flowchart LR
  Sensor[温度 mock] --> AI[analogInput:1]
  App[制御意図 0..1] --> PA[模擬優先度配列 1..16] --> Out[模擬出力]
```
矢印は契約上の情報の流れを表し、実接続の存在を保証しない。

## 信号と境界条件
模擬配列は1が最優先、Noneでslotを解放し次の有効値を選び、空なら0。priority、型、有限値、0〜1を検査する。ただしBACnetの完全なpriority semanticsや予約優先度、書込権限の実装ではない。

## 実装と読解
[点mappingと再試行](../../src/Python/controls/extended.py)、[模擬priority](../../src/Python/controls/learning.py)、[単位1の有限なRealとpriorityを検査するmock](../../src/Python/controls/adapters.py)はメモリ内。一方 [protocol_loopback.py](../../src/Python/controls/protocol_loopback.py) はBACpypes3の2 application間で実UDP ReadPropertyを行う。読取限定の例であり、priority mockの操作は通信していない。

## 実行と期待結果
`python3 -m unittest tests.test_adapter_acceptance -v`。優先度4の0.8が8の0.4を上書きし、4解放後0.4へ戻り、単位不一致を拒否する。通信試験ではない。

## 比較・検証方法
サービス発見、device instance競合、COV、有効期限、priority-arrayとrelinquish-defaultの実装差を実機前に仕様照合。writeは対象allowlist、単位・範囲・mode・監査を揃える必要がある。

## よくあるエラーと対処
範囲外・NaN・未知priorityはValueError。これはmock内部の拒否で実BACnetの例外応答ではない。リンク切れは `RetryLink` のイベント模擬のみ。

## 演習・ヒント
優先度8に0.4、4に0.8を書き、4を解放した有効値は？ ヒント: 式の変数・単位・符号を先に揃える。[追加演習](../exercises/30-bacnet.md)。

## 解答・評価基準
書込み中は0.8、解放後は0.4。値0を書くことと優先度slotを解放することは異なる。

## 制約と一次出典
確認日2026-11-05 UTC。一次資料: https://bacnet.org/。実行範囲と制約は[検証記録](../../doc/reports/controls-cfd-validation.md)。

## UDP読取演習（追加）
[固定依存と検証記録](../../doc/reports/protocol-loopback-validation.md)を用意し、`.venv-protocols/bin/python src/Python/controls/protocol_loopback.py` を実行する。BACnetの`analog-input,1` / `present-value` が21.5 ℃。送信先は固定の127.0.0.1、実設備設定の読込みはない。単位は別propertyであり値から推定してはいけない。この例はunitsをdeviceに固定するがclientによるunits読取・照合は未実装。FMU setterへの変換例と鮮度/priorityの境界は検証記録を参照。
