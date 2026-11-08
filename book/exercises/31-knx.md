# 演習 31: KNX group addressとDPT

## 目的
group addressとデータ型、gateway越しの限界を区別する。

## 問題1: 計算
1/2/3に温度21 ℃を関連付ける場合、最低限記録する型・単位は？

## ヒント1
単位を揃えてから [章の原理](../chapters/31-knx.md) の式を用いる。

## 解答1
DPT 9.001、℃、read/write権限と範囲。UDP loopbackの限定telegramはあるが実gatewayやbusは未接続。

## 問題2: 実行
章の実行手順を実施し、実装された対象と実行していない外部対象を区別する。

## ヒント2
期待出力だけでなく、依存不足の表示や実通信・模擬の境界を確認する。

## 解答2・評価
`python3 -m unittest tests.test_adapter_acceptance -v`。20 ℃のDPT 9コードは`07d0`、負値の復号・往復も検査する。protocol通信試験ではない。 結果と異なるときはエラー全文を記録する。

## 問題3: 安全・検証
境界の不一致または測定誤差を一つ挙げ、どの検証で検出できるか説明する。

## 解答3・評価
未知のgroupや範囲外はValueError。アドレス文字列が正しくてもDPTと単位の合致は自動保証されない。 再接続前に値の鮮度を無効化し、再読込と許可状態の確認後に出力を許す。実gateway、バス回線、ネットワーク遅延はこのmockでは評価不能。 失敗を成功に数えないこと。

## 問題4: tunnelの通信順序
[loopback検証](../../doc/reports/protocol-loopback-validation.md)を実行し、接続、read、ack、応答telegramを区別する。解答: 接続応答の後にread requestとack、続いてDPT 9.001応答requestとack。timeout時は古い値を自動利用しない設計が必要だが本例に自動再接続処理はない。
