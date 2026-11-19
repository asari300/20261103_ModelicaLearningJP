# 28 PID・状態機械・MPC

## 学習目標・前提・時間
三種類の制御則と飽和時の安全な状態遷移を比較する。前提: Python、温度と熱量の基本。目安45分。実設備には接続しない。

## 原理と変数
偏差e=r−y [K]、u=Kp e+Ki∫e dt+Kd de/dt、uは0〜1。Kp[1/K]、Ki[1/(K s)]、Kd[s/K]。温度差は℃でもKでも同じだが絶対値の変換には273.15が要る。

## 構成とデータの流れ

```mermaid
flowchart LR
  R[目標 r] --> E[偏差] --> C[PID / MPC / thermostat]
  Y[測定 y] --> E
  C --> S[範囲・鮮度] --> P[模擬plant] --> Y
```

矢印は契約上の情報の流れを表し、実接続の存在を保証しない。

## 信号と境界条件
PIDは飽和を悪化させる積分更新を停止。Thermostatは下限以下でON、上限以上でOFF、中間は前状態維持。MPCは0/1候補から1刻み先偏差二乗が小さい方を選ぶ限定例。

## 実装と読解
[PID等](../../src/Python/controls/extended.py) の `PID`, `Thermostat`, `mpc`、`control_step` を読む。出力の上限は `PID(kp, ki, kd, out_max=1)` の `out_max` で渡せる（既定は 1。第36章の総合例は 6 kW で同じ `PID` を使う）。これは設備制御ではない。

## 実行と期待結果
`python3 -m unittest discover -s tests -p test_controls_extended.py -v`。飽和・手動・stale・状態とMPCを含む5件成功。

## 比較・検証方法
PIDはゲインや積分飽和、状態機械は切替頻度、MPCは予測モデル誤差に注意。各法を同一plant・初期条件・目標・刻みで比較し、追従誤差とON回数を別々に記録する。

## よくあるエラーと対処
測定値NaN、age>10 s、未知modeはPID出力0。安全出力の0が実設備で安全とは限らないため、このコードを流用しない。

## 演習・ヒント
下限19、上限21 ℃で18→20→22→20 ℃と変化。初期OFF時の状態は？ ヒント: 式の変数・単位・符号を先に揃える。[追加演習](../exercises/28-controls.md)。

## 解答・評価基準
1→1→0→0。境界内では前状態を保持し、チャタリングを抑える。

## 制約と一次出典
確認日2026-11-05 UTC。一次資料: https://specification.modelica.org/。実行範囲と制約は[検証記録](../../doc/reports/controls-cfd-validation.md)。
