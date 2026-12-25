# L3-9 チラーと冷却塔（氷蓄熱と PCM を含む）

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-2 ε-NTU 法と部分負荷](l2-2-effectiveness-ntu.md)、[L2-8 冷凍サイクルの損失](l2-8-cycle-losses.md)、[L3-5 蓄熱槽のライブラリ部品](l3-5-storage-components.md)
- 読む時間: 約 45 分
- ここで分かること:
  - Buildings のチラー 2 種と冷却塔 3 種が、どの式で何を使うか
  - 部分負荷・凝縮温度・湿球温度の掃引と、記録の範囲の外で逆転する例
  - Python の写しの照合と、別の式（Merkel の積分）による検証の違い
  - 氷蓄熱槽の曲線と、PCM は読んだだけで動かしていないこと

## 部品の式

`ElectricEIR` は DOE-2 と EnergyPlus の係数法です。蒸発器出口と凝縮器入口の温度の双二次式 `capFunT` が能力を、`EIRFunT` が電力比を、`EIRFunPLR` が部分負荷の電力比を決め、`P = Q_ava/COP_nominal·EIRFunT·EIRFunPLR·CR` になります。`PLRMinUnl` 未満はホットガスバイパスで `CR = PLR/PLRMin` が掛かります [1135]、[1136]。記録は McQuay の 471.2 kW、COP 5.89 で、約 160 の記録の 1 つです [1137]。`Carnot_TEva` は `COP = η·COP_Carnot·η_PL` で、温度差には負荷に比例する `TApp` を足し、部分負荷の多項式 `a = {1}` なら効率は一定です [1138]、[1139]。

冷却塔は 3 種です。`FixedApproach` は出口水温を湿球温度 + `TApp` にします [1144]。`YorkCalc` は 27 係数の相関で、湿球 −34.4〜26.7 ℃、レンジ 1.1〜22.2 K が範囲です [1140]、[1141]。`Merkel` は等価な湿り空気の ε-NTU です [1142]、[1143]。これらのファイルの式は CI の v12.1.0 と同じで、違いは図の注釈だけでした。

## 数値例（この教材で実行したもの）

omc は手元の 1.28.0-dev.beta.2（Buildings 12.1.2、MSL 4.1.0、状態のある系は cvode、状態の無い掃引は euler）です。1.27.2 と Buildings v12.1.0 では未実行です。記録は [`data/hvac-plant-omc/`](../../../data/hvac-plant-omc/provenance.json)、モデルは [`PlantExperiments.mo`](../../../src/Modelica/hvac-experiments/plant/PlantExperiments.mo)、Python は [`plant.py`](../../../src/Python/hvac/plant.py) です。冷水 10.35 kg/s、冷却水 19.24 kg/s、出口の設定 8.89 ℃で、値はこの記録での値で、一般則ではありません。

### チラー

定格点の COP は omc で 5.859 で、記録の 5.89 ではありません。曲線が定格で 1 にならず、全負荷では能力が足りずに出口が 8.9 ℃を超えるからです。部分負荷は次のとおりです（凝縮器入口 26.67 ℃）。

| 負荷率 | `ElectricEIR` の COP | `Carnot_TEva` の COP |
| --- | --- | --- |
| 1.00 | 5.86 | 5.89 |
| 0.81 | 6.03 | 6.37 |
| 0.62 | 5.96 | 6.93 |
| 0.43 | 5.39 | 7.58 |
| 0.24 | 3.89 | 8.35 |
| 0.05 | 1.92 | 9.28 |

![チラーの COP と負荷率。EIR は 0.76 付近の 6.04 を頂点に下がり、カルノー形は上がり続ける](../../../data/hvac-plant/l39_plr.svg)

EIR は負荷率 0.76 の 6.04 が頂点で、0.05 では `CR` が 0.50 になって 1.92 に落ちます。カルノー形はアプローチが負荷に比例して縮むので、低負荷ほど良く見えます。冷却水の温度では次のとおりです（負荷は冷水流量の割合）。

| 流量 | 冷却水（℃） | EIR の COP | カルノー形の COP |
| --- | --- | --- | --- |
| 1.0 | 12.78 → 26.67 | 8.38 → 5.86 | 11.97 → 5.89 |
| 0.5 | 12.78 → 26.67 | 7.83 → 5.68 | 19.07 → 7.33 |
| 0.4 | 14 → 32 | 23.0 ℃で 5.02、32 ℃で 5.99 | 32 ℃で 6.17 |

記録の範囲は凝縮温度 26.67 ℃までです。流量 0.4 で 23.0 ℃を越えると、EIR の COP は 5.02 から上がり、32 ℃で `capFunT` が 0.53 になるため 5.99 に戻ります。「冷却水が冷たいほど良い」は範囲の中だけで、外は外挿です。蒸発器出口を 1 K 上げたときの COP は、冷却水 24 ℃で、全負荷では 1.2 % 上がり、負荷 0.5 では 1.3 %、0.3 では 2.6 % 下がりました。カルノー形は 4.6〜6.3 % 上がり、符号は変わりません。

### 冷却塔

設計点（湿球 22 ℃、水 33.52 → 26.67 ℃）で合わせた 3 種は、湿球が変わると別れます。

![冷却塔の出口水温と湿球温度。York、Merkel、Python の積分は近く、固定アプローチは低い湿球で大きく離れる](../../../data/hvac-plant/l39_tower.svg)

湿球 5 ℃では `YorkCalc` の出口は 20.2 ℃（アプローチ 15.2 K）で放熱は 1073 kW、固定アプローチは 9.7 ℃で 1920 kW です。固定のアプローチは低い湿球では過大評価になります。湿球 26 ℃では 379 kW と 229 kW です。同じ乾球 30 ℃でも、相対湿度 40 % は湿球 20.1 ℃で出口 25.7 ℃、60 % は 23.8 ℃で 27.6 ℃と、1.9 K 違います。塔の入力は乾球でなく湿球です。ファンの信号を 0 から 1 にすると、Merkel も York も出口は 32 ℃台から 24.8〜24.9 ℃に下がります。ファンの動力は、信号 0.5 で 943 W と、立方 `y³` の 1000 W より小さく、支持点（0.1、0.3、0.6、1）を結ぶ単調な 3 次補間です。Python に同じ補間を入れると、0.3 以上で最大 1.1e-7 W の差で合いました。

### 実装の照合と独立の検証

ソースから写した Python の `ElectricEIR` は 5 つの掃引の電力に対して最大 1.9e-9（相対）で omc に合いました。ソースの平滑化関数（`smoothMax`・`smoothMin`）を `max`・`min` で置いても、この掃引では差が出ませんでした。`Carnot_TEva` は 2.7e-10、`YorkCalc` は出口水温で 5e-8 K 以内です。同じ式の写しなので「実装の照合」です。Merkel の積分は別の式なので「独立の検証」で、設計点で数 Me = 1.510 を決め、湿球 5〜26 ℃で omc と最大 0.18 K（湿球 5 ℃）、入口水 19〜40 ℃で 0.06 K 一致しました。差の原因の候補は飽和線の直線近似ですが、切り分けていません。既定の記録の湿球補正を入れると、湿球 5 ℃で −0.78 K ずれます。

`YorkCalc` の相関は範囲内の 13640 点で負のアプローチは 0 点でした。Plant の t = 0 で `TAppCor` が −0.5939 になる警告は、水流量が 0 で範囲の外です。蒸発損失の上限 `Q/h_fg` は 0.227 kg/s（循環量の 1.18 %）で、上限としてだけ書けます。

## 氷蓄熱と PCM

`Tank` の熱流量は `q*Δt = C1 + C2x + C3x² + (C4 + C5x + C6x²)·LMTD*` に槽の容量（`Hf·mIce_max`）を掛けたもので、充電は `x = SOC`、放電は `x = 1 − SOC` です [1145]、[1146]、[1148]。氷 1000 kg の槽（92.7 kWh）に、30 % のグリコール 1 kg/s を −5 ℃で 12 時間、その後 10 ℃で通すと、SOC は 0.05 から 0.949 に上がり、放電は最大 −27.0 kW で、18.8 時間に空になりました。最初の 19.3 kW は `m·cp·ΔT` の上限（3857 W/K）で、Python の曲線は最初の行を除いて 2.7e-8 で合いました。

`SOC_start = 0` では `discharged` の判定が残り、充電が始まりません（SOC の最大 0.000）。記録の初期値を 0.05 にしたのはこのためです [1147]。1 kg あたり、氷の潜熱は 333.6 kJ で、6 K の顕熱（25.1 kJ）の 13.3 倍、40 K の顕熱（167.4 kJ）の 2.0 倍です。氷をつくる蒸発温度は −5 ℃で、`Carnot_TEva` の COP は 9 ℃の 8.37 から 4.65 に下がります（0.56 倍）。PCM は読んだだけです。`PCM020` は 23〜27 ℃で潜熱 38900 J/kg を持ち、4 K の顕熱（5.4 kJ/kg）の 7.3 倍です [1149]、[1150]。`SingleLayer` は相変化があると内部エネルギーを従属変数にします。omc では動かしていません。

```bash
python3 src/Modelica/hvac-experiments/plant/refresh_hvac_plant.py
.venv/bin/python src/Python/figures/fig_hvac_plant.py
```

## よくある誤り

- 「COP は部分負荷で上がる」: `Carnot_TEva` の形では上がり続けますが、EIR の記録では負荷率 0.76 を頂点に、0.05 で 1.92 に落ちます。
- 「冷却水は冷たいほど COP が良い」: 記録の範囲（26.67 ℃以下）の中だけです。負荷 0.4 の外挿では 23.0 ℃から逆に上がります。
- 「冷却塔は乾球で決まる」: 入力は湿球です。固定アプローチは湿球 5 ℃で、`YorkCalc` の 1.8 倍の放熱をします。

## もっと深く

- ε-NTU の式と、熱交換器の部分負荷: [L2-2 ε-NTU 法と部分負荷](l2-2-effectiveness-ntu.md)
- 部分負荷の効率の見方: [L2-9 ヒートポンプの部分負荷](l2-9-heat-pump-part-load.md)
- チラー、ポンプ、塔をつないだ 1 日の電力: [L3-8 熱源プラントの組立](l3-8-plant-assembly.md)

## 出典

- 確認日: 2026-12-25。omc 1.28.0-dev.beta.2（Buildings 12.1.2）で実行（手元）。Python 3.14.7。
- 【未確認】: omc 1.27.2 と Buildings v12.1.0 での実行。ファン動力の支持点は手元の `BaseClasses/CoolingTowerVariableSpeed.mo` の宣言を読んだもので、出典の番号は付けていない。EnergyPlus と DOE-2 の資料（係数の元）。PCM の `SingleLayer` を omc で動かした結果。
- [1135] [Buildings v12.1.2: `Fluid/Chillers/ElectricEIR.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/ElectricEIR.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1136] [Buildings v12.1.2: `Fluid/Chillers/BaseClasses/PartialElectric.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/BaseClasses/PartialElectric.mo)（確認日 2026-12-25。`PLR1`・`PLR2`・`CR`・`P` の式。ファイル全体を読んだ）。
- [1137] [Buildings v12.1.2: `Fluid/Chillers/Data/ElectricEIR.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/Data/ElectricEIR.mo)（確認日 2026-12-25。McQuay の記録だけ読み、ファイル全体は読んでいない）。
- [1138] [Buildings v12.1.2: `Fluid/Chillers/Carnot_TEva.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/Carnot_TEva.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1139] [Buildings v12.1.2: `Fluid/Chillers/BaseClasses/Carnot.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/BaseClasses/Carnot.mo)（確認日 2026-12-25。`TConAct`・`TEvaAct`・`COP` の式。ファイル全体を読んだ）。
- [1140] [Buildings v12.1.2: `Fluid/HeatExchangers/CoolingTowers/YorkCalc.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/YorkCalc.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1141] [Buildings v12.1.2: `Fluid/HeatExchangers/CoolingTowers/Correlations/yorkCalc.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/Correlations/yorkCalc.mo)（確認日 2026-12-25。27 係数と入力の範囲。ファイル全体を読んだ）。
- [1142] [Buildings v12.1.2: `Fluid/HeatExchangers/CoolingTowers/Merkel.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/Merkel.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1143] [Buildings v12.1.2: `Fluid/HeatExchangers/CoolingTowers/BaseClasses/Merkel.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/BaseClasses/Merkel.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1144] [Buildings v12.1.2: `Fluid/HeatExchangers/CoolingTowers/FixedApproach.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/FixedApproach.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1145] [Buildings v12.1.2: `Fluid/Storage/Ice/Tank.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/Tank.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1146] [Buildings v12.1.2: `Fluid/Storage/Ice/BaseClasses/Tank.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/BaseClasses/Tank.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1147] [Buildings v12.1.2: `Fluid/Storage/Ice/BaseClasses/StateOfCharge.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/BaseClasses/StateOfCharge.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1148] [Buildings v12.1.2: `Fluid/Storage/Ice/Data/Tank/EnergyPlus.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/Data/Tank/EnergyPlus.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1149] [Buildings v12.1.2: `HeatTransfer/Data/SolidsPCM.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Data/SolidsPCM.mo)（確認日 2026-12-25。ファイル全体を読んだ）。
- [1150] [Buildings v12.1.2: `HeatTransfer/Conduction/SingleLayer.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Conduction/SingleLayer.mo)（確認日 2026-12-25。相変化の部分だけ読み、ファイル全体は読んでいない）。
