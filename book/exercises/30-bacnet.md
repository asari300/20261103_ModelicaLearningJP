# 演習 30: BACnetと優先度

## 目的
オブジェクト、プロパティ、優先順位と所有権を説明する。

## 問題1: 計算
優先度8に0.4、4に0.8を書き、4を解放した有効値は？

## ヒント1
単位を揃えてから [章の原理](../chapters/30-bacnet.md) の式を用いる。

## 解答1
書込み中は0.8、解放後は0.4。値0を書くことと優先度slotを解放することは異なる。

## 問題2: 実行
章の実行手順を実施し、実装された対象と実行していない外部対象を区別する。

## ヒント2
期待出力だけでなく、依存不足の表示や実通信・模擬の境界を確認する。

## 解答2・評価
`python3 -m unittest tests.test_adapter_acceptance -v`。優先度4の0.8が8の0.4を上書きし、4解放後0.4へ戻り、単位不一致を拒否する。通信試験ではない。 結果と異なるときはエラー全文を記録する。

## 問題3: 安全・検証
境界の不一致または測定誤差を一つ挙げ、どの検証で検出できるか説明する。

## 解答3・評価
範囲外・NaN・未知priorityはValueError。これはmock内部の拒否で実BACnetの例外応答ではない。リンク切れは `RetryLink` のイベント模擬のみ。 サービス発見、device instance競合、COV、有効期限、priority-arrayとrelinquish-defaultの実装差を実機前に仕様照合。writeは対象allowlist、単位・範囲・mode・監査を揃える必要がある。 失敗を成功に数えないこと。

## 問題4: 実UDPと模擬priorityの切り分け
[loopback検証](../../doc/reports/protocol-loopback-validation.md)を実行し、UDP上のReadPropertyとメモリ内priority操作を区別する。解答: 実UDP読取は21.5 ℃、priority書込みはUDP通信していない。
