# L3-10 地中熱と太陽熱

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-2 有効度-NTU 法](l2-2-effectiveness-ntu.md)、[L1-7 太陽位置と面の日射](l1-7-solar-position.md)、[L2-14 窓の日射](l2-14-window-solar-gain.md)（入射角の依存）
- 読む時間: 約 50 分
- ここで分かること:
  - Buildings の地中熱交換器の応答（g 関数と負荷の集約）を、無限線熱源の解と突き合わせた独立の検証。2 日から 70 日は 1 % 以内で一致し、外では 1 時間で +73 %、10 年で −5.6 % ずれる
  - 太陽熱集熱器 `EN12975` の式を Python に写した実装の照合（最大差 3.6e-8 K）と、そこで見つけた拡散日射の入力の落とし穴
  - 集熱効率が入口温度・流量・入射角で変わる様子と、水が止まったときの温度
  - `-override` が黙って効かない場合があること

## 地中熱交換器の部品

`Buildings.Fluid.Geothermal.Borefields` は、U 字管のボアホールの内部と、外の地盤の応答（g 関数）を組にします。過去の負荷は時間の幅を広げながらまとめ（負荷の集約）、`tLoaAgg` ごとに更新します。壁温の変化は `der(delTBor) = dTStepdt·QBor_flow + derDelTBor0` です [1120]。

g 関数の表は 1 s から 1 h を短時間、その先を `ts = H²/(9α)` の `exp(5)` 倍まで取り、値は `g = FLS + (CHS − ILS)`（有限線熱源に、円筒熱源と無限線熱源の差を足す）です [1121]。表は `tmp/temperatureResponseMatrix/<SHA-1>TStep.mat` に書かれ、場所は実行した作業フォルダからの相対です [1122]。

実験の設定は `α = 1.157e-6 m²/s`（砂岩の記録、熱伝導率 `k = 2.5`）、長さ 100 m、半径 0.075 m です。地温の勾配 `dT_dz`（既定 0.01 K/m [1119]）は 0 で、`ts` は 30.4 年です。

## 無限線熱源との独立の検証

無限線熱源（`ILS`）の解は閉じた式で、`ΔT = q′/(4πk)·E1(r²/(4αt))` です（`E1` は指数積分）。Python が `E1` を級数と連分数で自前に計算します（`E1(1) = 0.2194`）。3000 W を 1 本の 100 m に一定に入れた（30 W/m）ときの壁温の上昇を、omc と比べます。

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
| 3 年 | 9.86 | 10.19 | −3.3 |
| 10 年 | 10.71 | 11.34 | −5.6 |

1 % 以内で合うのは 2.0 日から 70 日です。外では逆向きにずれ、短い時間は omc が大きく、長い時間は小さくなります。長い側は無限線熱源が無限に長いためです。10 年で `t/ts` は 0.33 になり、有限の長さの効果が出ます。熱伝導率を 5.0 に上げて `ts` を半分にすると、同じ 10 年（`t/ts` は約 0.66）の差は −7.5 % に増え、差が `t/ts` で決まる読みと合います。短い側はソースの `CHS − ILS`（円筒の補正）が効くと読めますが [1121]、円筒熱源の式は独立に計算していないので、確かめていません。

## 熱伝導率、本数、年周期

熱伝導率を 2 倍（`kSoi = 5.0`）にすると、10 年の壁温の上昇は 10.71 K から 5.55 K で、比は 0.518 です（無限線熱源は 0.529）。`α` も倍になるので、半分にはなりません。

2 本（それぞれに 3000 W）の 10 年の壁温は、間隔 6 m で 13.17 K（1 本より 2.46 K、23 % 高い）、3 m で 14.39 K（3.68 K、34 % 高い）です。無限線熱源の増分は 3.00 K と 4.30 K で、omc の値は −8.2 % と −8.0 % ずれました。

年周期の負荷（平均 500 W、振幅 3000 W の正弦）を 10 年入れると、壁温の年平均は 1 年目 1.72 K、5 年目 1.74 K、10 年目 1.78 K で、年内の山と谷の差は約 13.9 K です。無限線熱源の重ね合わせとの最大の差は 0.17 K でした。

## ボアホールの内側と、集約が効かない設定

`BoreholeLoop`（内側の抵抗を含む。流体に 3000 W、0.3 kg/s、地温 10 ℃）では、地盤に入る熱が 1 時間で 2056 W（68.5 %）、20 時間で 2963 W、5 日で 2994 W です。差は流体と充填材の温度を上げる分と読めますが、内訳は調べていません。見かけの抵抗は 1 時間で 0.068、5 日で 0.090 m K/W です。30 日で入口 20.6 ℃、出口 18.2 ℃、壁温は 6.72 K 上昇で、地盤だけのモデルと同じです。

`-override` は効かないことがあります。`kSoi=5.0,tLoaAgg=300` を渡した結果は既定と同じ数字でした。`tLoaAgg` には「It is not possible to override the following quantity: tLoaAgg」と出ましたが、`kSoi` には何も出ません。設定ごとに別のクラスを作りました。

## 太陽熱集熱器 `EN12975`

`Buildings.Fluid.SolarCollectors.EN12975` は、`nSeg` 個の区間を直列につなぎ、各区間に取得と損失を与えます。取得は `A/nSeg·η0·(IAM·HDirTil + IAMDiff·H拡散)` [1124]、損失は `A/nSeg·dT·(a1 − a2·dT)` です [1125]。`IAM` は記録の 10° 刻みの表を 3 次エルミートで補間し、外は直線で延ばします [1126]。記録 `FP_VerificationModel`（`A` = 4.302 m²、`η0` = 0.720、`a1` = 2.8312、`a2` = 0.00119）は、検証用の**同梱のデータ**で、実機の値ではありません [1127]。

omc と、同じ式を Python に写した結果を 17 の条件で比べました。**実装の照合**で、式の正しさの検証ではありません。取得の最大の相対差は 3.1e-10、出口温度の最大差は 3.6e-8 K です。記録は有効数字 10 桁で、その丸めの大きさで、`tolerance` を 1e-6、1e-8、1e-10 にしても同じでした。

写す途中で、取得が 3.74 W（0.18 %）ずれました。`EN12975` が `HSkyDifTil`（空からの拡散）の入力へ `HDifTilIso`（空と地面の反射を合わせた拡散）を渡すためでした [1123]、[1130]。傾斜面で空だけは 113.3 W/m²、渡される値は 122.4 W/m² です。名前から空だけと読むと、取得を小さく見積もります。

| 入口温度 (℃) | 出口 (℃) | 効率 omc | 効率 Python |
| --- | --- | --- | --- |
| 20 | 24.9 | 0.605 | 0.605 |
| 40 | 44.3 | 0.534 | 0.534 |
| 60 | 63.7 | 0.461 | 0.461 |
| 80 | 83.1 | 0.388 | 0.388 |
| 90 | 92.8 | 0.351 | 0.351 |

条件は傾斜面の日射 789.0 W/m²（直達 666.6、拡散 122.4。入射角 17.8°）、外気 20 ℃、0.1 kg/s で、効率は有効な熱を面積と日射で割ったものです。取得は 2093 W（効率 0.617）で、損失が 90 ℃で 902 W に増えます。

流量を 0.1、0.05、0.02、0.01 kg/s にすると、60 ℃の入口で出口は 63.7、67.3、77.3、91.6 ℃、効率は 0.461、0.452、0.427、0.389 です。出口が熱いほど成績は悪くなります。入射角が 17.8°、33.9°、60.3°、74.0° のとき `IAM` は 0.989、0.957、0.803、0.615、得た熱（入口 40 ℃）は 1811、1494、644、153 W です。L2-14 の単板ガラスの `τ/τ(0)` は、50° で 0.942（記録は 0.887）、80° で 0.442（0.491）と、大きさが逆になります（別の物で、理由は調べていません）。

水が流れない（`m_flow = 0`）とき、40 時間後の区間の水温は、直達 300 W/m² で 91.9 ℃、Python の釣り合いも 91.9 ℃でした。出口の温度センサーは 56.0 ℃しか示しません。流れが 0 の出口は水温を測らないからです。直達 900 W/m² では omc が 129.0 ℃で止まります。取得が 2678 W から 1388 W に絞られるためで [1124]、Python の釣り合いだけでは 222.6 ℃です。`Buildings.Media.Water` は液体の水（最高 130 ℃）だけを扱い [1073]、沸騰を表しません。区間の数の効果は次のとおりです（80 ℃、0.01 kg/s）。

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

- 無限線熱源の式を、どの時間にも使う: 2 日より前は小さく、70 日より後は大きく見えます。
- `-override` の結果が変わらないのを、設定が効いたと読む: `kSoi` の変更は気づかないうちに捨てられました。
- 水が止まった集熱器の温度を、出口のセンサーで読む: 56.0 ℃と、実際の 91.9 ℃は別です。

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
- 無限線熱源の式は標準の解で、出典は読んでいません。この教材では Python の数値の確認（`E1(1)`）と、omc との一致の範囲で扱います。
- 【未確認】Buildings v12.1.0 と omc 1.27.2 での実行結果。円筒熱源 `CHS` の式の独立の計算。ボアホールの内側の熱抵抗の式（多重極法）。実機の集熱器・ボアホールの性能。熱応答試験との比較。
