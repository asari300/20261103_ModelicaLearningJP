# L3-9 チラーと冷却塔（氷蓄熱と PCM を含む）

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-2 ε-NTU 法と部分負荷](l2-2-effectiveness-ntu.md)、[L2-8 冷凍サイクルの損失](l2-8-cycle-losses.md)、[L3-5 蓄熱槽のライブラリ部品](l3-5-storage-components.md)
- 読む時間: 約 45 分
- ここで分かること:
  - Buildings のチラー 2 種と冷却塔 3 種が、どの式で何を使うか
  - 部分負荷・凝縮温度・湿球温度の掃引と、記録の範囲の中と外で逆転する例
  - Python の写しの照合と、別の式（Merkel の積分）による検証の違い
  - 氷蓄熱槽の曲線と、PCM は読んだだけで動かしていないこと

## 部品の式

`ElectricEIR` は DOE-2 と EnergyPlus の係数法です。蒸発器出口と凝縮器入口の温度の双二次式 `capFunT` が能力を、`EIRFunT` が電力比を、`EIRFunPLR` が部分負荷の電力比を決め、`P = Q_ava/COP_nominal·EIRFunT·EIRFunPLR(PLR2)·CR` になります。`PLR2 = max(PLRMinUnl, PLR1)` なので `PLRMinUnl` 未満はホットガスバイパスで電力が下がらず、`CR = min(PLR1/PLRMin, 1)` は別の量で `PLRMin` 未満の断続運転の割合です [1135]、[1136]。記録は McQuay の 471.2 kW、COP 5.89 で、約 160 の記録の 1 つです [1137]。`Carnot_TEva` は `COP = η·COP_Carnot·η_PL` で、温度差には負荷に比例する `TApp` を足し、部分負荷の多項式 `a = {1}` なら効率は一定です [1138]、[1139]。

冷却塔は 3 種です。`FixedApproach` は出口水温を湿球温度 + `TApp` にします [1144]。`YorkCalc` は 27 係数の相関 [1140]、[1141] で、範囲（湿球 −34.4〜26.7 ℃、レンジ 1.1〜22.2 K）は `BoundsYorkCalc.mo`（番号なし）にあります。`Merkel` は等価な湿り空気の ε-NTU です [1142]、[1143]。これらのファイルの式は CI の v12.1.0 と同じで、違いは図の注釈だけでした。

## 数値例（この教材で実行したもの）

omc は手元の 1.28.0-dev.beta.2（Buildings 12.1.2、MSL 4.1.0、状態のある系は cvode、状態の無い掃引は euler）です。1.27.2 と Buildings v12.1.0 では未実行です。記録は [`data/hvac-plant-omc/`](../../../data/hvac-plant-omc/provenance.json)、モデルは [`PlantExperiments.mo`](../../../src/Modelica/hvac-experiments/plant/PlantExperiments.mo)、Python は [`plant.py`](../../../src/Python/hvac/plant.py) です。冷水 10.35 kg/s、冷却水 19.24 kg/s、出口の設定 8.89 ℃で、値はこの記録での値で、一般則ではありません。

### チラー

定格点の COP は omc で 5.859 で、記録の 5.89 にならないのは、`EIRFunT` が定格で 1.0038（これだけなら 5.867）で、能力が 0.15 % 足りず、負荷率が 1.0011 になるからです。部分負荷は次のとおりです（凝縮器入口 26.67 ℃）。

| 負荷率 | `ElectricEIR` の COP | `Carnot_TEva` の COP | 同（アプローチ固定） | 同（温度上昇固定） |
| --- | --- | --- | --- | --- |
| 1.00 | 5.86 | 5.89 | 5.89 | 5.89 |
| 0.81 | 6.03 | 6.37 | 6.18 | 6.06 |
| 0.62 | 5.96 | 6.93 | 6.49 | 6.24 |
| 0.43 | 5.39 | 7.58 | 6.84 | 6.43 |
| 0.24 | 3.89 | 8.35 | 7.21 | 6.63 |
| 0.05 | 1.92 | 9.28 | 7.63 | 6.84 |

![チラーの COP と負荷率（EIR は 0.76 付近が頂点）](../../../data/hvac-plant/l39_plr.svg)

EIR は負荷率 0.76 の 6.04 が頂点で、0.10 以下では COP は 1.92 で一定です（`CR` が能力と電力を同じ割合で減らすので、落ちる原因は `EIRFunPLR` の定数項 0.278 です）。カルノー形は低負荷ほど良く見えます。冷却水流量が一定で、負荷が減ると冷却水の温度上昇が縮み、アプローチも負荷に比例して縮むからです。右の 2 列はそれぞれを全負荷の値に固めた COP で、温度上昇の効きのほうが大きくなります。冷却水の温度では次のとおりです（負荷は冷水流量の割合）。

| 流量 | 冷却水（℃） | EIR の COP | カルノー形の COP |
| --- | --- | --- | --- |
| 1.0 | 12.78 → 26.67 | 8.38 → 5.86 | 11.97 → 5.89 |
| 0.5 | 12.78 → 26.67 | 7.83 → 5.68 | 19.07 → 7.33 |
| 0.4 | 14 → 32 | 23.0 ℃で 5.02、32 ℃で 5.99 | 32 ℃で 6.17 |

記録の範囲は凝縮温度 26.67 ℃までです。流量 0.4 の EIR の COP は範囲の中の 23.0 ℃で最小になり、26.67 ℃の 5.23 まで上がります。冷却水が温かいと `capFunT` が下がって負荷率が上がり、`PLR/EIRFunPLR` の改善が `EIRFunT` の悪化を上回るからです。逆転は蒸発器出口 8.89 ℃では流量 0.15〜0.65 で範囲の中にあり、0.7 以上は単調です。範囲の外の 32 ℃は `capFunT` が 0.53 です。「冷却水が冷たいほど良い」は全負荷付近だけで、外は外挿です。蒸発器出口を 1 K 上げると `capFunT` が 5.2 % 上がって負荷率が 4.9 % 下がり、`EIRFunPLR` の下がり方が負荷率で違うので、EIR の COP の符号が分かれます（冷却水 24 ℃、下の表）。

| 流量 | 負荷率 | `EIRFunPLR` | EIR の COP | カルノー形の COP |
| --- | --- | --- | --- | --- |
| 1.0 | 0.88 | 5.4 % 下 | 1.2 % 上 | 4.6 % 上 |
| 0.5 | 0.44 | 3.0 % 下 | 1.3 % 下 | 5.7 % 上 |
| 0.3 | 0.26 | 1.7 % 下 | 2.6 % 下 | 6.3 % 上 |

### 冷却塔

設計点（湿球 22 ℃、水 33.52 → 26.67 ℃）で合わせた 3 種は、湿球が変わると別れます。

![冷却塔の出口水温と湿球温度（固定アプローチだけ低い湿球で離れる）](../../../data/hvac-plant/l39_tower.svg)

| 湿球（℃） | York の出口（℃）、放熱（kW） | 固定の出口、放熱 | Merkel の出口、放熱 |
| --- | --- | --- | --- |
| 5 | 20.2、1073 | 9.7、1920 | 20.8、1024 |
| 26 | 28.8、379 | 30.7、229 | 28.7、387 |

`YorkCalc` のアプローチは湿球 5 ℃で 15.2 K です。固定のアプローチは York と Merkel に比べ、低い湿球では過大評価に、高い湿球では過小評価になります。同じ乾球 30 ℃でも出口は 1.9 K 違います。

| 乾球 30 ℃の相対湿度 | 湿球（℃） | York の出口（℃） |
| --- | --- | --- |
| 40 % | 20.1 | 25.7 |
| 60 % | 23.8 | 27.6 |

ファンの信号を 0 から 1 にすると、Merkel も York も出口は約 32 ℃から 24.8〜24.9 ℃に下がります。ファンの動力は信号 0.5 で 943 W と、立方 `y³` の 1000 W より小さく、支持点（0、0.1、0.3、0.6、1）を結ぶ単調な 3 次補間です（説明の文の既定は `y³`）。

### 実装の照合と独立の検証

ソースから写した Python の関数は同じ式の写しなので「実装の照合」、Merkel の積分は別の式なので「独立の検証」です。差は全行の最大です。ソースの平滑化関数（`smoothMax`・`smoothMin`）を `max`・`min` で置いても、`ElectricEIR` の掃引では差が出ませんでした。Merkel の積分は設計点で数 Me = 1.510 を決め、湿球 5 ℃の差が最大で、原因は飽和線の直線近似で、等価な比熱を湿球と出口空気の間の飽和エンタルピーの弦にして ε-NTU を Python で解くと、既定の記録の UA 補正の係数 1.0039 を掛けて omc に合います（表）。

| 照合の相手 | 最大の差 |
| --- | --- |
| `ElectricEIR`（5 つの掃引の電力、相対） | 1.9e-9 |
| `Carnot_TEva`（電力、相対） | 2.7e-10 |
| `YorkCalc`（出口水温） | 5e-8 K |
| ファンの動力（信号 0.3 以上） | 1.1e-7 W |
| Merkel の積分（湿球 5〜26 ℃、入口水 19〜40 ℃） | 0.18 K、0.06 K |
| Merkel の ε-NTU の弦（湿球 5〜26 ℃。係数 1.0039 を掛ける、掛けない） | 0.0051、0.029 K |
| Merkel（既定の記録の湿球補正を入れる。湿球 5 ℃） | −0.78 K |
| 氷槽の曲線（1 時間後の 1027 行、相対） | 9e-14 |

`YorkCalc` の相関は範囲内の 13640 点で負のアプローチは 0 点でした。Plant の t = 0 で `TAppCor` が −0.5939 になる警告は、水流量が 0 で範囲の外です。設計点の放熱 551.2 kW を全部潜熱としたときの蒸発量 `Q/h_fg` は、30 ℃の h_fg で 0.227 kg/s（循環量の 1.18 %）、33.52 ℃の h_fg で 0.2275 kg/s と、温度で変わる目安です。

## 氷蓄熱と PCM

`Tank` の熱流量は `q*Δt = C1 + C2x + C3x² + (C4 + C5x + C6x²)·LMTD*` に槽の容量（`Hf·mIce_max`）を掛けたもので、充電は `x = SOC`、放電は `x = 1 − SOC` です [1145]、[1146]、[1148]。氷 1000 kg の槽（92.7 kWh）に、30 % のグリコール 1 kg/s を −5 ℃で 12 時間、その後 10 ℃で通すと、SOC は 0.05 から 0.949 に上がり、放電は切り替えの一瞬の −38.6 kW を除くと最大 −29.4 kW で、18.4 時間に空になりました（60 秒刻み）。最初の 19.3 kW は `m·cp·ΔT` の上限（3857 W/K）で、Python の曲線は、切り替えの一瞬（曲線は −39.0 kW）を除いて合いました（表）。

`SOC_start = 0` では `discharged = true` で始まり、`when` は条件が偽から真に変わる瞬間にだけ動くので、`Q_flow > 1` が最初から真だと充電が始まらない、と読めます（SOC の最大 0.000）。最初の 1 時間に温かいグリコールを通すと 3660 秒に始まり、SOC は 0.947 まで上がりました。記録の初期値を 0.05 にしたのはこのためです [1147]。氷と PCM の潜熱を、同じ質量の顕熱と比べます。

| 蓄熱材（1 kg あたり） | 潜熱（kJ） | 顕熱（kJ） | 潜熱は顕熱の何倍 |
| --- | --- | --- | --- |
| 氷（水の 6 K と比べる） | 333.6 | 25.1 | 13.3 |
| 氷（水の 40 K と比べる） | 333.6 | 167.4 | 2.0 |
| `PCM020`（壁ボード、4 K と比べる） | 38.9 | 5.36 | 7.3 |

氷をつくる蒸発器出口 −5 ℃では、冷却水 24 ℃、流量 0.5 の `Carnot_TEva`（水を媒体にした数値の掃引）の COP は 9 ℃の 8.37 から 4.65 に下がります（0.56 倍）。PCM は読んだだけです。壁ボード（パラフィン 20 %）の `PCM020` は 23〜27 ℃で潜熱を持ちます [1149]、[1150]。`SingleLayer` は相変化があると、内部エネルギー `u` を状態（`der(u)`）にして温度を求めます。omc では動かしていません。

```bash
python3 src/Modelica/hvac-experiments/plant/refresh_hvac_plant.py
.venv/bin/python src/Python/figures/fig_hvac_plant.py
```

## よくある誤り

- 「COP は部分負荷で上がる」: 上がり続けるのは `Carnot_TEva` の形だけです。
- 「冷却水は冷たいほど COP が良い」: 蒸発器出口 8.89 ℃では流量 0.15〜0.65 で範囲の中でも逆です。
- 「冷却塔は乾球で決まる」: 入力は湿球です。

## もっと深く

- ε-NTU の式と、熱交換器の部分負荷: [L2-2 ε-NTU 法と部分負荷](l2-2-effectiveness-ntu.md)
- 部分負荷の効率の見方: [L2-9](l2-9-heat-pump-part-load.md)
- チラー、ポンプ、塔をつないだ 1 日の電力: [L3-8 熱源プラントの組立](l3-8-plant-assembly.md)

## 出典

- 確認日: 2026-12-25。omc 1.28.0-dev.beta.2（Buildings 12.1.2）で実行（手元）。Python 3.14.7。
- 【未確認】: omc 1.27.2 と Buildings v12.1.0 での実行。`YorkCalc` の範囲（`Correlations/BoundsYorkCalc.mo`）とファン動力の支持点（`BaseClasses/CoolingTowerVariableSpeed.mo`）は、手元の Buildings 12.1.2 のコピーを読んだもので、出典の番号は付けていない。EnergyPlus と DOE-2 の資料（係数の元）。PCM の `SingleLayer` を omc で動かした結果。
- [1135] [Buildings v12.1.2: `Fluid/Chillers/ElectricEIR.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/ElectricEIR.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1136] [Buildings v12.1.2: `Fluid/Chillers/BaseClasses/PartialElectric.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/BaseClasses/PartialElectric.mo)（確認日 2026-12-25。`PLR1`・`PLR2`・`CR`・`P` の式。ファイル全体を読んだ）。
- [1137] [Buildings v12.1.2: `Fluid/Chillers/Data/ElectricEIR.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/Data/ElectricEIR.mo)（確認日 2026-12-25。McQuay の記録だけ読み、ファイル全体は読んでいない）。
- [1138] [Buildings v12.1.2: `Fluid/Chillers/Carnot_TEva.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/Carnot_TEva.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1139] [Buildings v12.1.2: `Fluid/Chillers/BaseClasses/Carnot.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/BaseClasses/Carnot.mo)（確認日 2026-12-25。`TConAct`・`TEvaAct`・`COP` の式。ファイル全体を読んだ）。
- [1140] [Buildings v12.1.2: `Fluid/HeatExchangers/CoolingTowers/YorkCalc.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/YorkCalc.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1141] [Buildings v12.1.2: `Fluid/HeatExchangers/CoolingTowers/Correlations/yorkCalc.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/Correlations/yorkCalc.mo)（確認日 2026-12-25。27 係数。範囲の値は別の `BoundsYorkCalc.mo` にあり、このファイルは参照するだけ。ファイル全体を読んだ）。
- [1142] [Buildings v12.1.2: `Fluid/HeatExchangers/CoolingTowers/Merkel.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/Merkel.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1143] [Buildings v12.1.2: `Fluid/HeatExchangers/CoolingTowers/BaseClasses/Merkel.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/BaseClasses/Merkel.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1144] [Buildings v12.1.2: `Fluid/HeatExchangers/CoolingTowers/FixedApproach.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/FixedApproach.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1145] [Buildings v12.1.2: `Fluid/Storage/Ice/Tank.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/Tank.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1146] [Buildings v12.1.2: `Fluid/Storage/Ice/BaseClasses/Tank.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/BaseClasses/Tank.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1147] [Buildings v12.1.2: `Fluid/Storage/Ice/BaseClasses/StateOfCharge.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/BaseClasses/StateOfCharge.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1148] [Buildings v12.1.2: `Fluid/Storage/Ice/Data/Tank/EnergyPlus.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/Data/Tank/EnergyPlus.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1149] [Buildings v12.1.2: `HeatTransfer/Data/SolidsPCM.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Data/SolidsPCM.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1150] [Buildings v12.1.2: `HeatTransfer/Conduction/SingleLayer.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Conduction/SingleLayer.mo)（確認日 2026-12-25。相変化の部分だけ読み、ファイル全体は読んでいない）。
