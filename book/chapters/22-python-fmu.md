# 22 PythonによるFMU実行

## 学習目標・前提・時間
目的はPythonによるFMU実行の境界と検証範囲を説明できること。前提は基本的な微分方程式とPython、目安30分。安全上、実設備に接続しない。

## 原理と用語
FMPyのsimulate_fmuに時刻付き構造化配列を与え、通信点出力をCSVとSVGへ保存する。入力は単調増加の秒で、FMU内の実際の入力名と厳密に一致させる。

## 適用時の判断
公式Reference FMUsのFMI 2 Feedthroughを実行済み。missing input警告の他変数は未指定であり、明示入力した連続入力のみを比較する。OMPythonではなくFMPyの例である。

## データの流れ

```mermaid
flowchart LR
  A[入力と単位の確認] --> B[モデル・変換]
  B --> C[出力と品質]
  C --> D[残差・範囲の確認]
```

入力と出力の対応を保つため、各境界で単位、時刻、失敗時の扱いを確認する。矢印は実ネットワークの存在を意味しない。

## コードと具体例
[入力CSV](../../data/fmi/feedthrough_input.csv)はu(t)=tの線形補間。FMPy 0.3.26のFMI2 CSでは通信点t_nで入力を設定し、次の点まで保持して`doStep`、t_(n+1)として出力を保存する。直接通過FMUならy(t_(n+1))=u(t_n)=t_n（初期値は0）。同じ行の時刻との差を許容差で隠さず、直前の時刻と1e-12で比較する[テスト](../../tests/test_integration_fmu_runner.py)。この遅れはFMPyの実行順序に依存し、すべてのmasterに一般化しない。

```sh
REFERENCE_FMU="$PWD/data/cache/fmi-ssp/Feedthrough.fmu" .venv/bin/python -m unittest tests.test_integration_fmu_runner -v
```

501行のCSVとSVGを一時領域に生成し検証する。未供給の他の型の入力についてFMPyは警告を出す。

## OMPython と掃引
[OMPython最小呼出](../../src/Python/examples/ompython_example.py) は `OMCSessionZMQ` を開始し MSL をロードしてバージョンを照会する。別途 OMPython、OpenModelica/omc と MSL が必要。CIにはOpenModelica本体はあるがOMPythonは入っておらず、この例は未実行。`python3 src/Python/examples/ompython_example.py` で実行し、起動失敗時は PATH とインストール先を確認する。FMU 実行ではない。

[掃引](../../src/Python/examples/parameter_sweep.py) は次のコマンドで熱抵抗 1, 2, 3 K/kW と不正値 -1 を評価する。標準ライブラリのみの合成 1R1C モデルであり、FMU 掃引ではない。

```sh
python3 src/Python/examples/parameter_sweep.py /tmp/sweep.csv
```

4行のうち3行は `ok`、負の抵抗は `error` と理由を記録し、エネルギー欄は空。失敗をゼロ値と混同しない。出力先への書込権限がなければ作業可能なパスを選ぶ。

## 実行と期待値
上記テストを実行。依存FMPyとreference FMUが必要で、環境変数がない場合はスキップする。

## エラーと対処
入力名がFMU定義と異なると入力されない。時刻の重複・逆順・非有限値はrunnerが拒否する。

## 演習
入力時刻が逆順なら？ ヒント: 対象の入力と符号を上の定義に戻す。

## 解答・評価
呼出前の検証でValueErrorとし、結果を作らない。 根拠と単位を説明できたかを評価する。

## 制約と一次出典
確認日2026-11-05 UTC、対象: FMPy 0.3.26。一次情報: https://fmpy.readthedocs.io/en/latest/ 。取得状態は[出典台帳](../../doc/research/sources-integration.json)を参照。実行済み範囲と未実施は[検証記録](../../doc/reports/integration-validation.md)。
