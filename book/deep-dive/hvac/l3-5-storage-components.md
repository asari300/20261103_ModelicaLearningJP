# L3-5 蓄熱槽のライブラリ部品

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-11 蓄熱槽の成層](l2-11-stratified-storage.md)（層の熱収支、数値拡散、逆転の入れ方）、[11 Buildings](../../chapters/11-buildings.md)・[13 AixLib](../../chapters/13-aixlib.md)（ライブラリの名前）
- 読む時間: 約 40 分
- ここで分かること:
  - Buildings の `Stratified`・`StratifiedEnhanced` の式を写した L2-11 の Python が、手元の omc の結果と最大 9.3e-6 K で合うこと
  - `nSeg`・`tau`・断熱のパラメータの意味と、`StratifiedEnhanced` が数値拡散を減らす仕組みと、その代償
  - AixLib の蓄熱槽が Buildings と同じ部品と、別の逆転の扱いを持つこと（読むだけ）
  - 差が出たとき、条件を 1 つずつそろえて原因を切り分ける手順

## Buildings の蓄熱槽の部品

`Buildings.Fluid.Storage` には、`Stratified`、`StratifiedEnhanced`、`StratifiedEnhancedInternalHex`（内部に熱交換器）、`ExpansionVessel`（L3-3 で読みました）、氷蓄熱の `Ice` があります。ユーザーズガイドは槽のモデルを 3 つと数え、`nSeg` 個の体積で成層を表し、最上段の番号が 1 だと書きます [1068]。`PartialStratified` は `nSeg` 個の `MixingVolume` を直列につなぎ（`port_a` が 1 番の上の層、`port_b` が最下層）、層の間に熱コンダクタンス `A λ/h_seg`（`λ` は媒体の熱伝導率）、断熱を通した損失、浮力のモデルを足します [1063]、[1067]。L2-11 の式と同じ構造です。

主なパラメータは次のとおりです。

| パラメータ | 既定 | 意味 |
| --- | --- | --- |
| `nSeg` | 2（`StratifiedEnhanced` は 4） | 層の数。`StratifiedEnhanced` は 4 以上 |
| `tau` | 1 s | 浮力の混合の時定数 |
| `kIns`・`dIns` | 0.04 W/(m K)・指定なし | 断熱の熱伝導率と厚さ |
| `VTan`・`hTan` | 指定なし | 体積と高さ（断面積は `VTan/hTan`） |
| `TFlu_start[nSeg]` | `T_start` | 層の初期温度（添字 1 が上） |

`heaPorSid`・`heaPorTop`・`heaPorBot` は断熱の外側で、つながないと熱流 0 になります。ただし側面の熱コンダクタンスは層の間の経路でもあり、つながなくても残ります [1068]。このページの実験では 3 つとも 20 ℃に固定しました。

## 浮力の式と、読んで気づく点

`Buoyancy` は逆転した隣の層の間に `Q = k dT²` を流します（`k = V ρ c/τ/nSeg`）[1064]。ソースは `k` の単位を W/K と宣言して `dT²` を掛けるので、式の単位は W·K になり、値は W として使われています。L2-11 の Python はこの式（`k = C/τ`）をそのまま使いました。

## `StratifiedEnhanced` と数値拡散

`StratifiedEnhanced` は、各層の出口の温度を 3 次の風上差分（QUICK）で求め、1 次の風上との差の熱を層へ戻します。戻す量には緩和係数 `alpha` = 0.5 を掛けます。両端の隣の面は 1 次の風上のままで、そのため `nSeg ≥ 4` が要ります [1065]、[1066]。高次の方法は温度の振動を起こしうる、とソースの説明にあります。

## 手元の omc で動かした結果

自作の `StorageExperiments`（体積 1 m³、高さ 1.5 m、断熱 0.1 m、周囲 20 ℃、水は `Buildings.Media.Water`。[1073]）で、60 ℃の槽に 20 ℃の水を 0.25 kg/s で下から入れ、5400 s 放熱しました。omc は手元の 1.28.0-dev.beta.2、Buildings 12.1.2（Modelica は 4.1.0。`getVersion(Modelica)` の答えで、Buildings の `uses` も 4.1.0）で、**1.27.2 と CI の Buildings v12.1.0 では未実行**です。v12.1.0 と v12.1.2 の `PartialStratified`・`Buoyancy`・`ThirdOrderStratifier`・`StratifiedEnhanced` の 4 つは、バイト単位で同一でした [1069]。

L2-11 の Python（同じ式、4 次のルンゲ・クッタ法）との、全層の温度の最大差です。

| 場合 | 層の数 | 最大差 (K) |
| --- | --- | --- |
| 放熱 `Stratified` | 10 | 4.9e-6 |
| 放熱 `Stratified` | 20 | 9.3e-6 |
| 放熱 `Stratified` | 40 | 5.8e-6 |
| 放熱 `StratifiedEnhanced` | 10 | 5.4e-6 |
| 放熱 `StratifiedEnhanced` | 20 | 7.7e-6 |
| 待機 24 時間 | 10 | 5.4e-6 |
| 逆転（τ = 1 s） | 20 | 2.8e-6 |
| 逆転（τ = 60 s） | 20 | 1.3e-6 |

この突き合わせは、ソースを読んで Python に写した実装の照合です。読み方の誤りは両方に入るので、式の独立の検証とは言えません。条件を 1 つずつそろえた、放熱 10 層の切り分けです。Python に要素を足していくと、最大差は次のように変わります。

| Python の式 | 最大差 (K) |
| --- | --- |
| 移流だけ | 0.0773 |
| ＋層の間の伝導 | 0.0526 |
| ＋断熱を通した損失 | 0.0026 |
| ＋浮力（τ = 1 s） | 4.9e-6 |

浮力を足すと 0.0026 K が 4.9e-6 K になります。全部入りの Python から 1 つだけ外すと、浮力で 0.0026 K、伝導で 0.0275 K、損失で 0.0526 K で、足す順で段の大きさは変わっても、損失、伝導、浮力の順は同じです。放熱の最中でも、損失で冷えた最上層が 2 層目より低くなる逆転が起きます。Python で浮力を切ると逆転は最大 0.0071 K、τ = 1 s では 0.0033 K で、上下の蓋の損失も切ると 0 でした。原因は蓋の損失で、浮力がそれを直します。omc の損失の熱流は初めに 98.09 W で、`G` × 40 K = 98.09 W と一致しました。残った最大 9.3e-6 K（20 層）は、Python の刻みを 1/4 にしても変わらず（Python 自身の変化は 4e-9 K）、omc の許容誤差によります。`tolerance` を 1e-8 から 1e-11 にすると最大差は 1.3e-8 K（DASSL では 8.3e-9 K）になりました。

## 使える量と、層の数の関係

出口が 50 ℃を下回るまでに取り出せる体積（槽の体積に対する割合）を、omc の 100 s ごとの記録から求めました。

| 層の数 | `Stratified` | `StratifiedEnhanced` | 式の鎖（L2-11） |
| --- | --- | --- | --- |
| 10 | 0.771 | 0.816 | 0.773 |
| 20 | 0.840 | 0.879 | 0.842 |
| 40 | 0.887 | （未実行） | 0.889 |

式の鎖は伝導・損失・浮力を切った値で、全部入りの Python は N = 10 で 0.7710、N = 40 で 0.8875 です（L2-11）。Python の 200 層は 0.949 です。`StratifiedEnhanced` の 10 層（0.816）は `Stratified` の 10 層と 20 層の間にあります。層が 40 の `StratifiedEnhanced` を Python で動かすと 0.918 でした（omc では未実行）。代償として、`StratifiedEnhanced` の温度は初期と入口の範囲 [20, 60] ℃を外れます。omc の記録で、10 層は 20 ℃を 0.011 K 下回り、60 ℃を 0.004 K 上回りました。

![omc の Buildings の 10 層の槽（`Stratified` と `StratifiedEnhanced`）と、Python の 200 層、ピストン流れの出口温度](../../../data/hvac-storage/l35_outlet.svg)

## AixLib の蓄熱槽

手元の AixLib 3.0.1 には `Fluid.Storage` の `Stratified`・`StratifiedEnhanced`・`StratifiedEnhancedInternalHex` と、独自の `StorageDetailed`・`StorageSimple` があります。AixLib の `PartialStratified` は、ライブラリ名を揃えて比べると、Buildings v12.1.2 とは注釈の末尾の 1 箇所（`__Dymola_LockedEditing`）しか違いませんでした [1072]。`StorageDetailed` は層の数 `n`（既定 5、最小 3）を持ち、層間の熱移動を差し替えられます（既定は伝導のみ）[1071]。逆転の扱いは L2-11 の `HeatTransferLambdaEff` です [1070]。**AixLib のモデルは omc で動かしていません**（読むだけ）。層の番号は AixLib の `StorageDetailed` では下が 1（最下層の接続の判定に `== 1` を使う）、Buildings では上が 1 です [1071]、[1068]。

## 数値例（この教材で実行したもの）

omc は手元の 1.28.0-dev.beta.2（Buildings 12.1.2。1.27.2 では未実行）、Python は 3.14.7（標準ライブラリ）です。記録は [`data/hvac-storage-omc/`](../../../data/hvac-storage-omc/provenance.json)（層ごとの温度の CSV と `provenance.json`）、モデルは [`src/Modelica/hvac-experiments/storage/StorageExperiments.mo`](../../../src/Modelica/hvac-experiments/storage/StorageExperiments.mo) です。

```bash
python3 src/Modelica/hvac-experiments/storage/refresh_hvac_storage.py
.venv/bin/python src/Python/figures/fig_hvac_storage.py
```

## よくある誤り

- `Stratified` のポートの上下の取り違え: `port_a` が上で、下から水を入れる放熱は `port_a` から負の流れです。
- 「`StratifiedEnhanced` は温度が範囲に収まる」: 10 層で 20 ℃を 0.011 K 下回りました。
- 「`nSeg` を増やせば `Stratified` は実機に合う」: 40 層でも 0.887 で、200 層の 0.949 に届きません。層は離散化の細かさで、実機の混合は別です。
- AixLib と Buildings の層の番号の向きの混同: `StorageDetailed` は下が 1 です。
- 「CI の Buildings v12.1.0 でも同じ結果」: 4 つのファイルが同一でも、実行はしていません。

## もっと深く

- 層の熱収支と逆転の入れ方: [L2-11 蓄熱槽の成層](l2-11-stratified-storage.md)
- 閉じた回路の圧力の基準（`ExpansionVessel`）: [L3-3 配管網と圧力の基準](l3-3-network-pressure.md)
- ライブラリの名前の紹介: [13 AixLib](../../chapters/13-aixlib.md)

## 出典

- 確認日: 2026-12-25。omc 1.28.0-dev.beta.2（Buildings 12.1.2）で実行（手元）。Python 3.14.7。
- [1063] [Buildings v12.1.2: `Fluid/Storage/BaseClasses/PartialStratified.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/BaseClasses/PartialStratified.mo)（確認日 2026-12-25。`nSeg`（11 行）、`tau`（38 行）、層の間と壁の熱コンダクタンス（88〜104 行）。ファイルを読んだ）。
- [1064] [Buildings v12.1.2: `Fluid/Storage/BaseClasses/Buoyancy.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/BaseClasses/Buoyancy.mo)（確認日 2026-12-25。`k`（26 行）と `Q_flow`（33 行）。ファイル全体を読んだ）。
- [1065] [Buildings v12.1.2: `Fluid/Storage/BaseClasses/ThirdOrderStratifier.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/BaseClasses/ThirdOrderStratifier.mo)（確認日 2026-12-25。`nSeg(min=4)`（11 行）、`alpha` = 0.5（13〜15 行）、QUICK の式（80〜103 行）。ファイル全体を読んだ）。
- [1066] [Buildings v12.1.2: `Fluid/Storage/StratifiedEnhanced.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/StratifiedEnhanced.mo)（確認日 2026-12-25。`nSeg=4` の既定（4 行）と `ThirdOrderStratifier` の接続。ファイル全体を読んだ）。
- [1067] [Buildings v12.1.2: `Fluid/Storage/Stratified.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Stratified.mo)（確認日 2026-12-25。`port_a` を `vol[1]`、`port_b` を `vol[nSeg]` に、層を直列に接続する式（11〜18 行）。ファイル全体を読んだ）。
- [1068] [Buildings v12.1.2: `Fluid/Storage/UsersGuide.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/UsersGuide.mo)（確認日 2026-12-25。槽のモデルの説明、最上段が 1、断熱の外側の熱ポートの扱い。ファイル全体を読んだ）。
- [1069] [Buildings v12.1.0: `Fluid/Storage/BaseClasses/PartialStratified.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Fluid/Storage/BaseClasses/PartialStratified.mo)（確認日 2026-12-25。同じパスの 4 ファイルを v12.1.0 と v12.1.2 で取得し、`cmp` でバイト単位の一致を確かめた。本文を取得）。
- [1070] [AixLib v3.0.1: `Fluid/Storage/BaseClasses/HeatTransferLambdaEff.mo`](https://raw.githubusercontent.com/RWTH-EBC/AixLib/v3.0.1/AixLib/Fluid/Storage/BaseClasses/HeatTransferLambdaEff.mo)（確認日 2026-12-25。逆転した組の有効熱伝導率の式（32・33 行）。ファイル全体を読んだ）。
- [1071] [AixLib v3.0.1: `Fluid/Storage/StorageDetailed.mo`](https://raw.githubusercontent.com/RWTH-EBC/AixLib/v3.0.1/AixLib/Fluid/Storage/StorageDetailed.mo)（確認日 2026-12-25。`n`（33 行）、`HeatTransfer` の既定（42〜43 行）、最下層の判定（134〜138 行）。パラメータの部分を読んだ。一部）。
- [1072] [AixLib v3.0.1: `Fluid/Storage/BaseClasses/PartialStratified.mo`](https://raw.githubusercontent.com/RWTH-EBC/AixLib/v3.0.1/AixLib/Fluid/Storage/BaseClasses/PartialStratified.mo)（確認日 2026-12-25。library 名を置換して Buildings v12.1.2 の同じファイルと `diff` した。差は注釈の末尾の 1 箇所。本文を取得）。
- [1073] [Modelica Standard Library v4.1.0: `Modelica/Media/Water/package.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/Water/package.mo)（確認日 2026-12-25。`Buildings.Media.Water` が拡張する `ConstantPropertyLiquidWater` の定数。該当の部分を読んだ。一部）。
- S236 の監査の記録（確認日 2026-12-25。手元の omc 1.28.0-dev.beta.2。1.27.2 では未実行）: [`data/hvac-bodies-audit-2026-12-h6/`](../../../data/hvac-bodies-audit-2026-12-h6/provenance.json)（読み込まれた Modelica の版（`omc_libs.txt`）、許容誤差を変えた 20 層の放熱（`storage_tolerance.csv`）、要素を 1 つずつ外した差（`storage_ablation.csv`）、逆転の最大（`storage_inversion.csv`））。
- `ExpansionVessel` は L3-3 で読んだ（[1045]）。AixLib の `Stratified` 系を omc で動かした結果と、層の数を実機の測定に合わせる手順は、この教材にありません。
- 【未確認】Buildings v12.1.0 と omc 1.27.2 での実行結果。AixLib のモデルの実行結果。`StorageDetailedBaseDataDefinition` の既定値。氷蓄熱（`Ice`）の中身。
