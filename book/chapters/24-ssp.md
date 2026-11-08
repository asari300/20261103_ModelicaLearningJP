# 24 SSPの構造とパラメータ

## 学習目標・前提・時間
目的はSSPの構造とパラメータの境界と検証範囲を説明できること。前提は基本的な微分方程式とPython、目安30分。安全上、実設備に接続しない。

## 原理と用語
SSP 2.0ではZIPルートにSystemStructure.ssdを置き、SSDがシステム、コンポーネント、コネクタと接続を記述する。SSVはパラメータ値、SSMはその名前等の写像を担う。

## 適用時の判断
SSDのParameterBindingがSSVと必要なSSMを参照する。例専用検査はコネクタとFMUおよび接続両端の単位属性の文字列一致を確認する。両方未指定なら通すが、無次元と断定せず単位不明として扱う。片側だけ未指定や異なる単位は拒否する。単位定義の次元等価性・変換、SSVパラメータの単位整合、一般SSP全体の検証は行わない。XSD検証は構文の検査であり、SSP実行器による動作は未検証。

## データの流れ
```mermaid
flowchart LR
  A[入力と単位の確認] --> B[モデル・変換]
  B --> C[出力と品質]
  C --> D[残差・範囲の確認]
```
入力と出力の対応を保つため、各境界で単位、時刻、失敗時の扱いを確認する。矢印は実ネットワークの存在を意味しない。

## コードと具体例
[SSD](../../src/Python/ssp/SystemStructure.ssd)でfirst出力をsecond入力へ接続し、[SSV](../../src/Python/ssp/resources/parameters.ssv)の`gainSetting`を[SSM](../../src/Python/ssp/resources/mapping.ssm)でfirstの`Float64_fixed_parameter`に写像する。この値は固定パラメータであり、信号のゲインを意味しない。XMLはZIPを開かず閲覧できる。

```sh
python3 scripts/fetch_reference_fmu.py
python3 src/Python/ssp/build_ssp.py data/cache/fmi-ssp/two.ssp
.venv-integration/bin/python src/Python/ssp/build_ssp.py --validate --xsd data/cache/fmi-ssp/two.ssp
```
独自の例専用参照検査に加え、公式SSP 2.0 XSDで3文書を検証する。適合する構造でもSSP実行器での動作や数値結果は未検証。

## 実行と期待値
上記コマンドで構築とXSD確認。lxmlが必要。

## エラーと対処
`missing resource`ならSSDの相対パス、XML namespace、ZIPのルートを確認。schema不足は取得scriptで補う。

## 演習
パッケージの必須ルート項目は？ ヒント: 対象の入力と符号を上の定義に戻す。

## 解答・評価
SystemStructure.ssd。 根拠と単位を説明できたかを評価する。

## 制約と一次出典
確認日2026-11-05 UTC、対象: SSP 2.0。一次情報: https://ssp-standard.org/docs/2.0/ 。取得状態は[出典台帳](../../doc/research/sources-integration.json)を参照。実行済み範囲と未実施は[検証記録](../../doc/reports/integration-validation.md)。
