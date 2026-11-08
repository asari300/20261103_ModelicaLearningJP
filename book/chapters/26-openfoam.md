# 26 OpenFOAMと熱境界

## 学習目標・前提・時間
0Dと3Dの熱授受を定義し、保存則と数値誤差を分けて評価する。前提: Python、温度と熱量の基本。目安45分。実設備には接続しない。

## 原理と変数
Foundation 12のsolid moduleは固体の非定常熱伝導を扱う。ρc ∂T/∂t=∇·(k∇T)。T[K]、t[s]、ρ[kg/m³]、c[J/(kg K)]、k[W/(m K)]。1D定常の熱流はkA(T_hot−T_cold)/L [W]。

## 構成とデータの流れ
```mermaid
flowchart LR
  A[温度境界 K] --> B[solid slab: CFD候補] --> C[面ごとの wallHeatFlux W/m²<br>CFD内向きが正]
  C --> D[面積積分 W] --> E[0D モデルへ −Q]
```
矢印は契約上の情報の流れを表し、実接続の存在を保証しない。

## 信号と境界条件
交換コードは[field_adapter.py](../../src/Python/openfoam/field_adapter.py)の1本で、符号と時刻の約束も1つ。Foundation 12 solidの`wallHeatFlux`q_f[W/m²]は実装上、輸送モデルの外向きqの負であり、**CFD内向きを正**とする。面積A_f[m²]からQ=Σq_f A_f[W]がCFDに入る熱で、0Dへは−Qが流入する（陽Euler更新はT←T+(−Q)Δt/C）。時刻time_sは**ステップ終了時刻**で、場のファイルは時刻time_sのディレクトリにあり、time_s=(step+1)Δt。出力のstepは次の値step+1。ASCII field合成fixtureで検証済み、実CFDとは未接続・未検証。

## 実装と読解
[field adapter](../../src/Python/openfoam/field_adapter.py)と[実行driver](../../src/Python/openfoam/run_field.py)、交換相手のいない教材用の[2lump surrogate](../../src/Python/openfoam/coupling.py)（符号はA→Bが正で別の約束）、[solid slabケース](../../src/OpenFOAM/solid-slab/README.md)。物性・数値設定は公式例由来、[ライセンス](../../src/OpenFOAM/solid-slab/OPENFOAM-COPYING)。

## 実行と期待結果
Foundation 12環境でケースへ移動して `blockMesh && foamRun`。未導入のため実行未検証。検証は `python3 -m unittest tests.test_openfoam_field -v`。入力は[合成fixture](../../src/OpenFOAM/fixtures/synthetic-field/5/wallHeatFlux)のASCII field。安全な相対パスと実在する信頼済みディレクトリが必要で、シンボリックリンクによる脱出と面積の不一致・単位違いは拒否する。呼出側がstep/timeの単調性・再生防止と並行変更防止を担う。

人工値wallHeatFlux=[10,20] W/m²、面積=[2,3] m²ならCFD内向き80 W、0Dは−80 W、5秒・100 J/Kで300→296 K。`python3 src/Python/openfoam/run_field.py /tmp/foam-slab-new --dt 1 --steps 10` はFoundation 12を事前設定した環境でのみ実行する。既存パスを上書きせず、ケースをコピーしてblockMeshと時間区間ごとのfoamRunを起動、cold面積1 m²・0D熱容量10000 J/Kで交換する。未導入なら明示エラー。実行契約と制限、一次資料は[専用記録](../../doc/reports/openfoam-field-validation.md)。

## 比較・検証方法
単独CFDは他モデルと連成せず固定温度で解き、定常線形温度分布とkAΔT/Lを照合。連成後は両側の界面積分の和と各領域の蓄熱変化・外部熱源の時間積分を比較。通信刻みΔt、Δt/2、Δt/4を同じ終時刻で比較し、さらにメッシュも細分する。

## よくあるエラーと対処
`foamRun: command not found` はFoundation 12未導入または環境未読込。case成功を推測しない。正しい版の環境を準備し、blockMeshと初期条件から再確認する。

## 演習・ヒント
wallHeatFlux q=[10,20] W/m²（CFD内向きが正）、A=[2,3] m²の界面積分は？ ヒント: 式の変数・単位・符号を先に揃える。[追加演習](../exercises/26-openfoam.md)。

## 解答・評価基準
Q=10×2+20×3=80 W（wallHeatFlux正はCFD内向き）。CFD側の流入は+80 W、0D側は−80 W。step・時刻の不一致なら古い値として拒否する。

## 制約と一次出典
確認日2026-11-05 UTC。一次資料: https://openfoam.org/release/12/。実行範囲と制約は[検証記録](../../doc/reports/controls-cfd-validation.md)。
