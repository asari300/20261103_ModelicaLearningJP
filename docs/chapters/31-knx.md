# 31 KNX group addressとDPT

## 学習目標・前提・時間
group addressとデータ型、gateway越しの限界を区別する。前提: Python、温度と熱量の基本。目安45分。実設備には接続しない。

## 原理と変数
group address 1/2/3 は教室内の識別子で温度[℃]を格納するmock。KNXのDPT 9.001は温度の2-octet floating-point形式で、単にPython floatを送ればKNX telegramになるわけではない。

## 構成とデータの流れ
```mermaid
flowchart LR
  Value[Python float °C] --> Mapping[1/2/3 + DPT 9.001 契約]
  Mapping -.未実装.-> Gateway[KNXnet/IP gateway]
  Gateway -.未接続.-> Bus[KNX bus]
```
矢印は契約上の情報の流れを表し、実接続の存在を保証しない。

## 信号と境界条件
点表にはgroup address、読取/書込、DPT、単位、許容範囲、更新周期、所有者を明記。DPT 1はboolean、DPT 9.001は温度といった型が一致しないと変換できない。

## 実装と読解
[mock_point](../../examples/controls/extended.py)は1/2/3の有限な温度のみ受け取る。[DPT 9温度codec](../../examples/controls/adapters.py)は2 octetの符号化・復号を行う。telegram、KNXnet/IP、gatewayは未実装で、通信成功を意味しない。

## 実行と期待結果
`python3 -m unittest tests.test_adapter_acceptance -v`。20 ℃のDPT 9コードは`07d0`、負値の復号・往復も検査する。protocol通信試験ではない。

## 比較・検証方法
再接続前に値の鮮度を無効化し、再読込と許可状態の確認後に出力を許す。実gateway、バス回線、ネットワーク遅延はこのmockでは評価不能。

## よくあるエラーと対処
未知のgroupや範囲外はValueError。アドレス文字列が正しくてもDPTと単位の合致は自動保証されない。

## 演習・ヒント
1/2/3に温度21 ℃を関連付ける場合、最低限記録する型・単位は？ ヒント: 式の変数・単位・符号を先に揃える。[追加演習](../../exercises/31-knx.md)。

## 解答・評価基準
DPT 9.001、℃、read/write権限と範囲。codecは実装済みだがtelegramや通信は未実装である。

## 制約と一次出典
確認日2026-11-05 UTC。一次資料: https://www.knx.org/。実行範囲と制約は[検証記録](../../reports/controls-cfd-validation.md)。
