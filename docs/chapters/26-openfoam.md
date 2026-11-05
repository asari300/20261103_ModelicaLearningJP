# 26 OpenFOAMとの熱境界

## 学習目標・前提・時間
目的はOpenFOAMとの熱境界の境界と検証範囲を説明できること。前提は基本的な微分方程式とPython、目安30分。安全上、実設備に接続しない。

## 原理と用語
対象はOpenFOAM Foundation 12。温度T[K]、熱伝達率h[W/(m² K)]、面積A[m²]としてQ=hA(Ta−Tb)[W]を定義する。aから出る熱を負、bへの流入を正にする。

## 適用時の判断
一様界面の簡略式は Q_a+Q_b=0 を満たす。実際のCFDでは面積分と法線方向、face mappingと時間積分を照合する。ここは数値境界mockのみで、CFD実行もadapter接続も未実施。

## データの流れ
```mermaid
flowchart LR
  A[入力と単位の確認] --> B[モデル・変換]
  B --> C[出力と品質]
  C --> D[残差・範囲の確認]
```
入力と出力の対応を保つため、各境界で単位、時刻、失敗時の扱いを確認する。矢印は実ネットワークの存在を意味しない。

## コードと具体例
参照: [examples/controls/local.py](../../examples/controls/local.py)。同じ信号でも名前、型、単位、因果関係、開始値の確認なしに接続しない。

## 実行と期待値
リポジトリのルートで `python3 -m unittest discover -s tests -p 'test_integration_local.py' -v`。局所制御と熱収支のテストが通る。このテストは本章の外部製品やプロトコルの動作を証明しない。

## エラーと対処
依存・ツール不足やABIの相違は成功に読み替えない。実行時のエラー全文と版を記録し、名称・パス・単位と対象の対応を点検する。

## 演習
h=5、A=2、温度差10 Kの熱流は？ ヒント: 対象の入力と符号を上の定義に戻す。

## 解答・評価
100 W。反対側は−100 W。 根拠と単位を説明できたかを評価する。

## 制約と一次出典
確認日2026-11-05 UTC、対象: OpenFOAM Foundation 12。一次情報: https://openfoam.org/release/12/ 。取得状態は[出典台帳](../../reports/sources-integration.json)を参照。実行済み範囲と未実施は[検証記録](../../reports/integration-validation.md)。
