# 32 FMU・制御・通信の分離

## 学習目標・前提・時間
simulation timeとwallclock、信号の鮮度、安全境界を区別する。前提: Python、温度と熱量の基本。目安45分。実設備には接続しない。

## 原理と変数
設備 C dT/dt=G(TEnv−T)+Q。T,TEnv[K]、C[J/K]、G[W/K]、Q[W]。controllerの温度[℃]とは絶対温度差273.15を変換し、入力Qは0〜1の出力に最大加熱電力[W]を掛ける。

## 構成とデータの流れ
```mermaid
flowchart LR
  FMU[熱plant FMU 候補] -->|T K| Convert[K to C] --> Controller[PID]
  Controller -->|0..1| Scale[加熱 W] --> FMU
  Clock[monotonic pacing] --> Controller
```
矢印は契約上の情報の流れを表し、実接続の存在を保証しない。

## 信号と境界条件
周期dt[s]で読み、値の年齢、範囲、mode、timeoutを検査してから出力。時間切れ時は安全側の値を選び、復帰時は新鮮なデータを待つ。wallclockを使ってもOSの遅延・時刻精度は保証されない。

## 実装と読解
[ThermalPlant](../../src/Modelica/ThermalPlant/ThermalPlant.mo)、[export.mos](../../src/Modelica/ThermalPlant/export.mos)、[PID](../../src/Python/controls/extended.py)、[wallclock関数](../../src/Python/controls/learning.py)。[FMU信号経由のPIDとMockPlant](../../src/Python/controls/fmu_bridge.py) は公式Feedthroughを使うが、Feedthrough自体は設備FMUではない。独立C実装の熱FMUを使ったPID閉ループは実行済み。[FC03→変数写像](../../src/Python/controls/adapters.py)はsetter注入方式で、loopbackとmock setter、および公式Feedthrough FMUとの結合を検証した（`.venv-integration/bin/python -m unittest tests.test_modbus_fmu_integration -v`）。Feedthroughの単位属性は未指定のため℃は試験上の仮定であり、設備FMUではない。

## 実行と期待結果
OpenModelica環境で `cd src/Modelica/ThermalPlant && omc export.mos` でFMI 2 CS生成を試す。OpenModelica生成FMUでの閉ループは、CI（OpenModelica 1.27.2、S016）で同じPIDを使い、C製熱FMUとの最大差が陽的オイラー版で0.0239 K、CVODE版で0.0127 Kでした。CVODE版の差は、入力を切り替えた刻みで一度だけ入り、その後は室の応答で減っていきます（入力の変化で積分器を初期化し直していないためと推定）。初期温度はパラメータ `T0` で与えます（状態 `T` のstartはFMUから設定できませんでした）。代わりに `.venv-integration/bin/python src/Python/controls/fmu_bridge.py data/cache/fmi-ssp/Feedthrough.fmu` は実FMU信号とMockPlantを接続し `FMU=18.0 C output=1.0 mock_plant=19.0 C` と表示した。

## 比較・検証方法
公式Feedthrough FMUの別テスト成功は設備FMUの成功ではない。FMU初期化、setReal、doStep、getReal、終了を明示し、独立した解析解および遅延・再接続負例と比較する必要がある。

## よくあるエラーと対処
`omc: command not found` は未導入。無関係なFeedthrough FMUを設備モデルと誤認しない。測定staleや通信失敗を前回値で黙って埋めない。

## 演習・ヒント
FMU温度293.15 KをPIDの℃入力に変換すると？ ヒント: 式の変数・単位・符号を先に揃える。[追加演習](../exercises/32-integration.md)。

## 解答・評価基準
20 ℃。絶対値は273.15を引く。温度差はKと℃で同じ数値。

## 制約と一次出典
確認日2026-11-05 UTC。一次資料: https://fmi-standard.org/。実行範囲と制約は[検証記録](../../doc/reports/controls-cfd-validation.md)。

## C製熱FMUによる再現可能な閉ループ

この熱FMUは外気Kと熱入力Wを受け、室温Kを返す。adapterでK→℃へ変換してPIDに渡し、0～1を0～100 Wに変換する。3600秒、10秒刻みの結果は終点293.051902 K、電力量354647.194924 J。stale/非有限値は安全側0 Wだが、実センサ・実設備・壁時計保証はない。 [手順・式と制約](../../src/C/thermal-fmu/README.md)、[検証記録](../../doc/reports/thermal-closed-loop-validation.md)、[CSV](../../data/thermal-native/thermal_closed_loop.csv)、[SVG](../../data/thermal-native/thermal_closed_loop.svg)。
