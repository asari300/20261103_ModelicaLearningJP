# 33 検証・推定・感度・不確かさ

## 学習目標・前提・時間
保存則・同定・感度を別々の仮定と共に評価する。前提: Python、温度と熱量の基本。目安45分。実設備には接続しない。

## 原理と変数
損失無視の単純モデルΔT=g P Δt。g[K/(W s)]、P[W]、Δt[s]。観測からg=(T1−T0)/(PΔt)と推定するが、未計測の熱損失があるとgは偏る。

## 構成とデータの流れ

```mermaid
flowchart LR
  Measurements[温度・電力・時刻] --> Estimate[利得推定]
  Estimate --> Predict[予測]
  Predict --> Residual[残差・保存則]
  Estimate --> Sweep[感度・不確かさ]
```

矢印は契約上の情報の流れを表し、実接続の存在を保証しない。

## 信号と境界条件
有限差分感度はS≈(y(p+δ)−y(p−δ))/(2δ)、単位は出力単位/パラメータ単位。センサ校正誤差、時刻ずれとモデル誤差を分け、入力分布を仮定して複数回評価する。乱数ならseedも保存。

## 実装と読解
[estimate_gain](../../src/Python/controls/learning.py)、[2lump解析解との収束](../../tests/test_cfd_coupling.py)。後者はCFDの検証ではない。

## 実行と期待結果
`python3 -m unittest discover -s tests -p test_cfd_coupling.py -v` と `python3 -m unittest discover -s tests -p test_controls_learning.py -v`。熱保存とstep細分での誤差減少、利得計算の各試験が通る。

## 比較・検証方法
保存残差は蓄熱変化−境界熱量−発熱量[J]。刻みと空間格子を別々に細分し、同じ時刻を比較する。残差が小さくても実測と一致することは意味しない。

## よくあるエラーと対処
dt≤0、電力≤0や非有限入力はValueError。無励振データは利得を同定できず、熱損失を無視した推定も一般には偏る。

## 演習・ヒント
20→22 ℃、2 s、1 Wでの利得と、測定温度差±0.2 Kに基づく範囲は？ ヒント: 式の変数・単位・符号を先に揃える。[追加演習](../exercises/33-validation.md)。

## 解答・評価基準
g=1 K/(W s)。温度差を1.8〜2.2 Kと置けば0.9〜1.1 K/(W s)。この範囲は指定した測定温度差の誤差幅（±0.2 K）だけによるもので、損失・電力誤差は含まない。

## 制約と一次出典
確認日2026-11-05 UTC。一次資料: https://www.bipm.org/en/committees/jc/jcgm/publications。実行範囲と制約は[検証記録](../../doc/reports/controls-cfd-validation.md)。
