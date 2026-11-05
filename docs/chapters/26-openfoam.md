# 26 OpenFOAMと熱境界

## 学習目標・前提・時間
0Dと3Dの熱授受を定義し、保存則と数値誤差を分けて評価する。前提: Python、温度と熱量の基本。目安45分。実設備には接続しない。

## 原理と変数
Foundation 12のsolid moduleは固体の非定常熱伝導を扱う。ρc ∂T/∂t=∇·(k∇T)。T[K]、t[s]、ρ[kg/m³]、c[J/(kg K)]、k[W/(m K)]。1D定常の熱流はkA(T_hot−T_cold)/L [W]。

## 構成とデータの流れ
```mermaid
flowchart LR
  A[温度境界 K] --> B[solid slab: CFD候補] --> C[面ごとの外向き熱流 W/m²]
  C --> D[面積積分 W] --> E[外部モデルへ +Q]
```
矢印は契約上の情報の流れを表し、実接続の存在を保証しない。

## 信号と境界条件
面fの外向きq_f[W/m²]と面積A_f[m²]からQ=Σq_f A_f[W]。CFDに入る熱は−Q、相手への流入は+Q。`boundary.exchange_flux`は面リストの積分のみ。[file_adapter.py](../../examples/openfoam/file_adapter.py)は独自JSONの人工面データを読み、陽Euler法で0D温度を更新して次の境界JSONを原子的に書く。OpenFOAM固有のfield形式やソルバ実行との接続は未実装であり、実CFD連成ではない。

## 実装と読解
[境界積分](../../examples/openfoam/boundary.py)、[2lump surrogate](../../examples/openfoam/coupling.py)、[solid slabケース](../../examples/openfoam/solid-slab/README.md)。物性・数値設定は公式例由来、[ライセンス](../../examples/openfoam/solid-slab/OPENFOAM-COPYING)。

## 実行と期待結果
Foundation 12環境でケースへ移動して `blockMesh && foamRun`。未導入のため実行未検証。`python3 -m unittest tests.test_adapter_acceptance -v`は[人工fixture](../../examples/openfoam/fixtures/flux.json)から80 W、5 sで外部+400 J、CFD側−400 J、C=100 J/Kの温度300→304 Kを検査する。入力JSONはstep、time_s、flux_unit=`W/m2`、area_unit=`m2`、faces=`[[flux,area],...]`。出力は次step/time、temperature_kと単位、双方のエネルギーを含む。安全な相対パスと実在する信頼済みディレクトリが必要。呼出側がstep/timeの単調性・再生防止と並行変更防止を担う。

## 比較・検証方法
単独CFDは他モデルと連成せず固定温度で解き、定常線形温度分布とkAΔT/Lを照合。連成後は両側の界面積分の和と各領域の蓄熱変化・外部熱源の時間積分を比較。通信刻みΔt、Δt/2、Δt/4を同じ終時刻で比較し、さらにメッシュも細分する。

## よくあるエラーと対処
`foamRun: command not found` はFoundation 12未導入または環境未読込。case成功を推測しない。正しい版の環境を準備し、blockMeshと初期条件から再確認する。

## 演習・ヒント
q=[10,20] W/m²、A=[2,3] m²の界面積分は？ ヒント: 式の変数・単位・符号を先に揃える。[追加演習](../../exercises/26-openfoam.md)。

## 解答・評価基準
Q=10×2+20×3=80 W。CFD側の流入は−80 W、相手側は+80 W。step不一致なら古い値として拒否する。

## 制約と一次出典
確認日2026-11-05 UTC。一次資料: https://openfoam.org/release/12/。実行範囲と制約は[検証記録](../../reports/controls-cfd-validation.md)。
