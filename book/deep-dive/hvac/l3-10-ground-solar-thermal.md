# L3-10 地中熱と太陽熱

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-2 ε-NTU 法と部分負荷](l2-2-effectiveness-ntu.md)、[L1-7 日射と太陽位置](l1-7-solar-position.md)、[L2-14 窓の日射取得](l2-14-window-solar-gain.md)
- 読む時間: 約 50 分
- ここで分かること:
  - 地中熱交換器の応答と無限線熱源の解の突き合わせ。2 日から 70 日は 1 % 以内で一致し、外のずれは円筒熱源と有限線熱源で説明
  - `EN12975` の式の照合と、水が止まったときの温度。`-override` が黙って効かない場合

## 地中熱交換器の部品

`Buildings.Fluid.Geothermal.Borefields` は、U 字管のボアホールの内部と、外の地盤の応答（g 関数）を組にします。過去の負荷は時間の幅を広げながらまとめ（負荷の集約）、`tLoaAgg` ごとに更新します。壁温の変化は `der(delTBor) = dTStepdt·QBor_flow + derDelTBor0` です [1120]。

g 関数の表は 1 s から 1 h を短時間、その先を `ts = H²/(9α)` の `exp(5)` 倍まで取り、値は `g = FLS + (CHS − ILS)`（有限線熱源に、円筒熱源と無限線熱源の差を足す）です [1121]。表は `tmp/temperatureResponseMatrix/<SHA-1>TStep.mat` に書かれ、場所は実行した作業フォルダからの相対です [1122]。

実験の設定は `α = 1.157e-6 m²/s`（砂岩の記録、熱伝導率 `k = 2.5`）、長さ 100 m、半径 0.075 m、埋設深さ 1 m です。地温の勾配 `dT_dz`（既定 0.01 K/m [1119]）は `BoreholeLoop` で 0 にしました（地盤だけの実験にはありません）。`ts` は 30.4 年（1 年 = 365 日）です。

## 無限線熱源との独立の検証

無限線熱源（`ILS`）の解は閉じた式で、`ΔT = q′/(4πk)·E1(r²/(4αt))` です。`E1` は Python で自前に計算します（`E1(1) = 0.2194`。数値積分と 1e-12 以内で一致）。3000 W を 1 本の 100 m に一定に入れた（30 W/m）ときの壁温の上昇を、omc と比べます。

| 経過 | omc (K) | 無限線熱源 (K) | omc の差 (%) |
| --- | --- | --- | --- |
| 5 分 | 0.47 | 0.003 | （大きい） |
| 1 時間 | 1.36 | 0.78 | 73.1 |
| 6 時間 | 2.50 | 2.25 | 11.0 |
| 1 日 | 3.62 | 3.53 | 2.5 |
| 2 日 | 4.23 | 4.19 | 1.0 |
| 5 日 | 5.06 | 5.06 | 0.0 |
| 30 日 | 6.72 | 6.77 | −0.7 |
| 360 日 | 8.96 | 9.14 | −2.0 |
| 1080 日 | 9.86 | 10.19 | −3.3 |
| 3600 日 | 10.71 | 11.34 | −5.6 |

1 % 以内で合うのは 2.0 日から 70 日（表の行の範囲）です。表の 1080・3600 日は 1 年 = 360 日で数えた行です。3600 日で `t/ts` = 0.32 になり、有限の長さの効果が出ます。有限線熱源（一様な熱流束、埋設深さ 1 m の鏡像つき）を自前で計算すると 3600 日で −4.9 %（omc は −5.6 %）で、差の約 9 割を説明できます。熱伝導率 5.0 では `ts` が半分になり、同じ 3600 日（`t/ts` = 0.65）で omc は −7.5 %、有限線熱源は −6.7 % です。`g(5.0, t) = g(2.5, 2t)` に 0.1 % 以内で重なり、差は `t/ts` で決まります。残りは確かめていません。

短い側は円筒熱源 `CHS` を半径方向の有限体積法で自前に計算し、ソースの式 `g = FLS(rLin) + CHS − ILS(rLin)`（`rLin` = 0.0005·H = 0.05 m [1121]）に入れると、表の 100 s から 1 時間の 14 行を 0.06 % 以内で再現しました。ただしソースの円筒の積分は `u` = 100 で打ち切るので、`CHS` から 0.0064（1 時間で `g` の 0.9 %）を引きます。1 時間の `CHS` は 0.717 で、無限線熱源の 0.410 より 75 % 大きく（omc の表は 0.711、+73 %）、短い側のずれは円筒熱源の効果です。

## 熱伝導率、本数、年周期

熱伝導率を 2 倍（`kSoi = 5.0`）にすると `α` も倍になり、上昇は半分にならず、比は omc 0.518、無限線熱源 0.529 です。2 本（各 3000 W）の無限線熱源との差は壁温の合計で −8 % 前後、1 本との差の増分で −18 % と −14 % です。有限線熱源の合計との差は −1.4 % でした。

| 3600 日の壁温 | omc (K) | 無限線熱源 (K) | 有限線熱源 (K) |
| --- | --- | --- | --- |
| 1 本、`k` = 2.5 | 10.71 | 11.34 | 10.79 |
| 1 本、`k` = 5.0 | 5.55 | 6.00 | 5.60 |
| 2 本、間隔 6 m | 13.17 | 14.34 | 13.35 |
| 2 本、間隔 3 m | 14.39 | 15.64 | 14.59 |

年周期の負荷（平均 500 W、振幅 3000 W、周期 365 日の正弦）を 3650 日入れました。年内の山と谷の差は約 13.9 K で、無限線熱源の重ね合わせとの最大の差は 10 日刻みの 365 行の全部で 0.31 K でした。

| 壁温の年平均 | 1 年目 | 5 年目 | 10 年目 |
| --- | --- | --- | --- |
| 上昇 (K、10 日刻みの平均で ±0.02 K ほどゆれる) | 1.72 | 1.74 | 1.78 |

## ボアホールの内側と、集約が効かない設定

`BoreholeLoop`（内側の抵抗を含む。流体に 3000 W、0.3 kg/s、地温 10 ℃）で地盤に入る熱は次のとおりです。差は流体と充填材の温度を上げる分と読めますが、内訳は調べていません。見かけの抵抗は（流体の平均温度 − 壁温）を、流体に入れた 30 W/m で割った値と、壁を通る熱で割った値です（m K/W）。

| 経過 | 地盤に入る熱 (W) | 30 W/m で割る | 壁を通る熱で割る |
| --- | --- | --- | --- |
| 1 時間 | 2056（68.5 %） | 0.068 | 0.100 |
| 20 時間 | 2963 | 0.089 | 0.090 |
| 5 日 | 2994 | 0.090 | 0.090 |

30 日で入口 20.6 ℃、出口 18.2 ℃、壁温は 6.72 K 上昇で、地盤だけのモデルと同じです。

`-override` が効かないことがあります（手元の omc 1.28.0-dev.beta.2 の結果で、1.27.2 では未実行）。`kSoi=5.0,tLoaAgg=300` を渡した結果は既定と同じ数字でした。`tLoaAgg` には「It is not possible to override the following quantity: tLoaAgg」と出ましたが、`kSoi` には何も出ません。

## 太陽熱集熱器 `EN12975`

`Buildings.Fluid.SolarCollectors.EN12975` は、`nSeg` 個の区間を直列につなぎ、各区間に取得と損失を与えます。取得は `A/nSeg·η0·(IAM·HDirTil + IAMDiff·H拡散)` [1124]、損失は `A/nSeg·dT·(a1 − a2·dT)` で、`dT` は外気 − 流体で、集熱中は負です [1125]。`IAM` は記録の 10° 刻みの表を 3 次エルミートで補間し、外は直線で延ばします [1126]。記録 `FP_VerificationModel`（下の表）は、検証用の**同梱のデータ**で、実機の値ではありません [1127]。

| `A` (m²) | `η0` | `a1` | `a2` |
| --- | --- | --- | --- |
| 4.302 | 0.720 | 2.8312 | 0.00119 |

omc と、同じ式を Python に写した結果を 17 の条件で比べました。**実装の照合**で、式の正しさの検証ではありません。取得の最大の相対差は 3.1e-10、出口温度の最大差は 3.6e-8 K です。記録は有効数字 10 桁で、その丸めの大きさで、`tolerance` を 1e-6〜1e-10 にしても同じでした。

写す途中で、取得が 3.74 W（0.18 %）ずれました。`EN12975` が `HSkyDifTil`（空からの拡散）の入力へ、`DiffusePerez` の出力 `H`（`HDifTilIso`。空と地面の反射を合わせた拡散。地面の反射率 0.2）を渡すためでした [1123]、[1130]。傾斜面で空だけは 113.3 W/m²、渡される値は 122.4 W/m² です。空だけと読むと、取得を小さく見積もります。

| 入口温度 (℃) | 出口 (℃) | 効率 omc | 効率 Python |
| --- | --- | --- | --- |
| 20 | 24.9 | 0.605 | 0.605 |
| 40 | 44.3 | 0.534 | 0.534 |
| 60 | 63.7 | 0.461 | 0.461 |
| 80 | 83.1 | 0.388 | 0.388 |
| 90 | 92.8 | 0.351 | 0.351 |

条件は傾斜面の日射 789.0 W/m²（直達 666.6、拡散 122.4。入射角 17.8°）、外気 20 ℃、0.1 kg/s で、効率は有効な熱を面積と日射で割ったものです。取得は 2093 W（効率 0.617）で、損失が 90 ℃で 902 W に増えます。

流量（入口 60 ℃）と入射角（入口 40 ℃）を変えた結果です。出口が熱いほど成績は悪くなります。

| 流量 (kg/s) | 出口 (℃) | 効率 |
| --- | --- | --- |
| 0.1 | 63.7 | 0.461 |
| 0.05 | 67.3 | 0.452 |
| 0.02 | 77.3 | 0.427 |
| 0.01 | 91.6 | 0.389 |

| 入射角 (°) | `IAM` | 得た熱 (W) |
| --- | --- | --- |
| 17.8 | 0.989 | 1811 |
| 33.9 | 0.957 | 1494 |
| 60.3 | 0.803 | 644 |
| 74.0 | 0.615 | 153 |

L2-14 の単板ガラスの `τ/τ(0)` は 50° で 0.942、80° で 0.442 で、記録の `IAM`（0.887、0.491）とは 77° 付近で大小が入れ替わります（別の物で、理由は調べていません）。

水が流れない（`m_flow = 0`）とき、40 時間後の水温は次のとおりです。流れが 0 のとき、センサーは両側の温度の平均を返すので、シンク 20 ℃と区間の平均になります（シンクを 10 ℃・30 ℃にすると 69.5 ℃・79.5 ℃）。取得は 128 ℃から滑らかに絞られ、130 ℃で 0、129 ℃で半分になるので [1124]、直達 900 W/m² では 2678 W から 1388 W に落ちたところで損失と釣り合い、区間は 129 ℃で頭打ちになります（Python にはこの打ち切りがありません）。

| 直達（法線面）と拡散（水平面） | 区間 omc (℃) | Python の釣り合い (℃) | センサー (℃) |
| --- | --- | --- | --- |
| 法線面の直達 300 W/m²（水平面の拡散 50 W/m²） | 91.9 | 91.9 | 56.0 |
| 法線面の直達 900 W/m²（水平面の拡散 100 W/m²） | 129.0 | 222.6 | 74.5 |

`Buildings.Media.Water` は液体の水（最高 130 ℃）だけを扱い [1073]、沸騰を表しません。区間の数の効果は次のとおりです（80 ℃、0.01 kg/s）。

| 区間の数 | 出口 (℃) | 得た熱 (W) |
| --- | --- | --- |
| 3 | 106.5 | 1109 |
| 10 | 107.3 | 1142 |

![壁温の上昇](../../../data/hvac-renewables/l310_rise.svg)

![集熱効率](../../../data/hvac-renewables/l310_eff.svg)

## 数値例（この教材で実行したもの）

omc は手元の 1.28.0-dev.beta.2（Buildings 12.1.2、`uses` が求める Modelica 4.1.0）で、**CI の omc 1.27.2 と Buildings v12.1.0 では未実行**です。両版の関係する 17 ファイルは 12 が同一で、残る 5 つの差は型の宣言・`when` の書き換え・配列の初期化・注釈でした [1134]。記録は [`data/hvac-renewables-omc/`](../../../data/hvac-renewables-omc/provenance.json)、モデルは [`RenewablesExperiments.mo`](../../../src/Modelica/hvac-experiments/renewables/RenewablesExperiments.mo) です。

```bash
.venv/bin/python src/Modelica/hvac-experiments/renewables/refresh_hvac_renewables.py ground collector
.venv/bin/python src/Python/figures/fig_hvac_renewables.py
```

## よくある誤り

- `-override` の結果が変わらないのを、設定が効いたと読む: 手元の omc では `kSoi` の変更が気づかないうちに捨てられました。
- 止まった集熱器の水温を、出口のセンサーで読む: 両側の平均です。

## もっと深く

- 放熱器・太陽光発電・蓄電池: [L3-11 放熱器・ファンコイル・太陽光発電・蓄電池](l3-11-terminals-pv-battery.md)

## 出典

- 確認日: 2026-12-25。omc 1.28.0-dev.beta.2（Buildings 12.1.2）で実行（手元）。Python 3.14.7。
- [1119] [Buildings v12.1.2: `Fluid/Geothermal/Borefields/BaseClasses/PartialBorefield.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Geothermal/Borefields/BaseClasses/PartialBorefield.mo)（確認日 2026-12-25。`TExt0_start`（54 行）、`z0`・`dT_dz`（69〜73 行）。パラメータの部分を読んだ。一部）。
- [1120] [Buildings v12.1.2: `Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/GroundTemperatureResponse.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/GroundTemperatureResponse.mo)（確認日 2026-12-25。`tLoaAgg`・`nCel`（3〜5 行）、`lvlBas`（30 行）、`der(delTBor)`（129 行）、`sample`（132 行）。ファイルを読んだ）。
- [1121] [Buildings v12.1.2: `Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/ThermalResponseFactors/gFunction.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/ThermalResponseFactors/gFunction.mo)（確認日 2026-12-25。`ts`（27 行）、時間の領域（28〜33 行）、`g[k+1] := FLS + (CHS - ILS)`（133 行）。ファイルを読んだ）。
- [1122] [Buildings v12.1.2: `Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/LoadAggregation/temperatureResponseMatrix.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/LoadAggregation/temperatureResponseMatrix.mo)（確認日 2026-12-25。`tmp/temperatureResponseMatrix/` の保存先（37 行、70〜71 行）。ファイルを読んだ）。
- [1123] [Buildings v12.1.2: `Fluid/SolarCollectors/EN12975.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/EN12975.mo)（確認日 2026-12-25。`connect(HDifTilIso.H, solGai.HSkyDifTil)`（45 行）。ファイルを読んだ）。
- [1124] [Buildings v12.1.2: `Fluid/SolarCollectors/BaseClasses/EN12975SolarGain.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/BaseClasses/EN12975SolarGain.mo)（確認日 2026-12-25。取得の式と上限温度の打ち切り（51〜56 行、81〜85 行）。ファイルを読んだ）。
- [1125] [Buildings v12.1.2: `Fluid/SolarCollectors/BaseClasses/EN12975HeatLoss.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/BaseClasses/EN12975HeatLoss.mo)（確認日 2026-12-25。損失の式（4 行）。ファイルを読んだ）。
- [1126] [Buildings v12.1.2: `Fluid/SolarCollectors/BaseClasses/IAM.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/BaseClasses/IAM.mo)（確認日 2026-12-25。エルミート補間と `smoothMax`（26〜35 行）。ファイルを読んだ）。
- [1127] [Buildings v12.1.2: `Fluid/SolarCollectors/Data/GlazedFlatPlate/FP_VerificationModel.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/Data/GlazedFlatPlate/FP_VerificationModel.mo)（確認日 2026-12-25。記録の値と、検証用に作った記録だという説明。ファイル全体を読んだ）。
- [1130] [Buildings v12.1.2: `Fluid/SolarCollectors/BaseClasses/PartialSolarCollector.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/BaseClasses/PartialSolarCollector.mo)（確認日 2026-12-25。`HDifTilIso` は `outSkyCon=true`・`outGroCon=true` の `DiffusePerez`（67〜73 行）。該当の部分を読んだ。一部）。
- [1134] [Buildings v12.1.0: 17 ファイル（`Fluid/Geothermal/…`、`Fluid/SolarCollectors/…`、`Fluid/HeatExchangers/Radiators/RadiatorEN442_2.mo`、`Electrical/…`、`DHC/Loads/BaseClasses/…`）](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Fluid/SolarCollectors/EN12975.mo)（確認日 2026-12-25。同じパスの 17 ファイルを v12.1.0 と v12.1.2 で取得して `cmp` した。12 が同一。5 つの差は `diff` で読んだ。本文を取得）。
- [1073] [Modelica Standard Library v4.1.0: `Modelica/Media/Water/package.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/Water/package.mo)（確認日 2026-12-25。`Buildings.Media.Water` が拡張する `ConstantPropertyLiquidWater` の最高温度 130 ℃。該当の部分を読んだ。一部）。
- 無限線熱源の式は標準の解で、出典は読んでいません。この教材では Python の数値の確認（`E1(1)`）と、omc との一致の範囲で扱います。円筒熱源の積分の上限（`u` = 100）と、流れが 0 のときの温度センサー（`TemperatureTwoPort`）は、手元の Buildings 12.1.2 の `cylindricalHeatSource.mo` と `TemperatureTwoPort.mo` を読みました（出典の台帳にはありません）。
- 【未確認】Buildings v12.1.0 と omc 1.27.2 での実行結果。ボアホールの内側の熱抵抗の式（多重極法）。実機の集熱器・ボアホールの性能。熱応答試験との比較。
