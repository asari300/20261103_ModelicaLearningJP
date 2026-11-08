# 20 FMIとFMUの境界

## 学習目標・前提・時間
目的はFMIとFMUの境界の境界と検証範囲を説明できること。前提は基本的な微分方程式とPython、目安30分。安全上、実設備に接続しない。

## 原理と用語
MEは積分器を呼出側が持ち、CSは各FMU内部の時間発展を通信点で進める。FMI 3のSEは外部スケジューラがクロックによりmodel partitionを起動する。FMI 2にはSEはない。

## 適用時の判断
ZIP内のmodelDescription.xmlで版、因果性、単位、変数参照を読み、binariesのプラットフォームとOS・CPU・ABIを照合する。DLLがあっても外部共有ライブラリ不足ならロードは失敗する。

## データの流れ
```mermaid
flowchart LR
  A[入力と単位の確認] --> B[モデル・変換]
  B --> C[出力と品質]
  C --> D[残差・範囲の確認]
```
入力と出力の対応を保つため、各境界で単位、時刻、失敗時の扱いを確認する。矢印は実ネットワークの存在を意味しない。

## コードと具体例
FMUはZIPであり、`modelDescription.xml`の`fmiVersion`、`guid`、`CoSimulation`と各変数の`causality`・`valueReference`を読む。`binaries/linux64/Feedthrough.so`が現在の例のLinux x86_64共有ライブラリで、別OSやCPUでは同じバイナリを使えない。`resources/`はモデルの追加資産であり、FMUの実行は信頼できる配布元に限定する。

```python
import zipfile, xml.etree.ElementTree as ET
with zipfile.ZipFile('data/cache/fmi-ssp/Feedthrough.fmu') as z:
    root = ET.fromstring(z.read('modelDescription.xml'))
    print(root.get('fmiVersion'), root.get('guid'))
```
期待は`2.0`とGUID。これはFMI 2固有の例で、`fmi2ValueReference`は変数順序ではなくXML宣言値である。FMI 2は`guid`をinstantiateに渡し、例のLinux配置は`binaries/linux64/`、関数は`fmi2*`。FMI 3は`instantiationToken`、platform tupleの`binaries/x86_64-linux/`、`fmi3*` APIを使う。構造体・型・コールバック等のABIも版ごとに異なり、名前やライブラリだけ置き換えて互換にはならない。

## 実行と期待値
`python3 scripts/fetch_reference_fmu.py` で固定ハッシュを確認してから上記を実行。

## エラーと対処
`wrong ELF class`はOS/CPUのABI不一致。XMLの版と`binaries`を確認する。

## 演習
MEとCSの積分器の所在は？ ヒント: 対象の入力と符号を上の定義に戻す。

## 解答・評価
MEはホスト、CSはFMU内部。 根拠と単位を説明できたかを評価する。

## 制約と一次出典
確認日2026-11-05 UTC、対象: FMI 3.0.2。一次情報: https://fmi-standard.org/docs/3.0.2/ 。取得状態は[出典台帳](../../doc/research/sources-integration.json)を参照。実行済み範囲と未実施は[検証記録](../../doc/reports/integration-validation.md)。
