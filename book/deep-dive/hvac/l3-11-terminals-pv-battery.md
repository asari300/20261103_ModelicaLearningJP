# L3-11 放熱器・ファンコイル・太陽光発電・蓄電池

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-2 有効度-NTU 法](l2-2-effectiveness-ntu.md)、[L1-7 太陽位置と面の日射](l1-7-solar-position.md)、[L2-9 ヒートポンプの部分負荷](l2-9-heat-pump-part-load.md)
- 読む時間: 約 50 分
- ここで分かること:
  - 放熱器 `RadiatorEN442_2` の式の照合（最大差 5e-8 W）と、流量を半分にしても熱が半分にならない理由、供給温度を下げたときの大きさ（35 ℃で約 9 倍）
  - 太陽光発電 `PVSimple` の式と傾き・向きによる発電量。蓄電池 `Battery` が SOC の範囲の外へ出たときに omc で起きたこと
  - 1 日の自家消費の収支（omc と Python の突き合わせ）。ファンコイルは読むだけ

## 放熱器

`Buildings.Fluid.HeatExchangers.Radiators.RadiatorEN442_2` は、水が `nEle`（既定 5）個の混合体積を直列に通ります。各要素の熱は対流の `(1 − fraRad)·UAEle·ΔT·|ΔT|^(n−1)` と放射の `fraRad·UAEle·ΔT·|ΔT|^(n−1)` の和です（`n` = 1.24、`fraRad` = 0.35）。`UAEle` は公称の条件から初期の方程式で決まります [1128]。実験は 1000 W、75/65 ℃、室温 20 ℃、公称流量 0.0239 kg/s の定常で、1 要素の `UAEle` は 1.6112 W/K（20 要素なら 0.3953）です。

omc と、同じ式を直列の要素へ写した Python を、14 の条件で比べました。熱の最大差は 5e-8 W で、記録の有効数字 10 桁の丸めの大きさです（`tolerance` を変えても同じ）。これは**実装の照合**で、式の検証ではありません。流量と熱の関係です（供給 75 ℃）。

| 流量 / 公称 | 5 要素 (W) | 20 要素 (W) | 要素が無限に多い式 (W) |
| --- | --- | --- | --- |
| 1.0 | 1000.0 | 1000.0 | 1000.0 |
| 0.5 | 876.2 | 888.0 | 892.0 |
| 0.1 | 422.6 | 440.2 | 446.6 |

流量を半分にしても熱は 87.6 % が残ります（5 要素。出口は 57.5 ℃）。流量 0.1 では 42.3 % で、熱は流量に比例しません。水が冷えて、後ろの要素の温度差が小さくなるためです。要素の数でも変わり、5 要素は極限の式より 0.5 流量で 15.8 W、0.1 で 24.0 W 小さく、20 要素でも 4.1 W と 6.4 W 小さいままです。要素が少ないほど水温を段で切り、熱を小さく見積もります。対数平均温度差の `n` 乗の特性式（出口に 20 要素の値を入れたもの）は 894.4 W で、20 要素より 6.5 W 大きくなりました。

供給温度を下げた場合は次のとおりです（流量は公称）。

| 供給温度 (℃) | 熱 (W) | 公称に対する割合 (%) | 1000 W に要る `UAEle` の倍率 |
| --- | --- | --- | --- |
| 75 | 1000 | 100 | 1.00 |
| 55 | 579 | 58 | 1.93 |
| 45 | 385 | 39 | 3.32 |
| 35 | 207 | 21 | 9.35 |

35 ℃の供給で 1000 W を出すには、同じ流量なら `UAEle` が 9.35 倍の放熱器が要ります（体積の倍率ではありません）。流量を 3 倍にしても 223 W で、7.5 % しか増えません。要素に流れる水の温度がほとんど下がらないので、温度差が頭打ちになるためです。供給温度を下げる見返りはヒートポンプの COP です。L2-9 の合成の曲線では外気 5 ℃で供給 35 ℃が 4.85、55 ℃が 3.14 です。

床暖房・放射パネルはこの教材で扱いません。

## ファンコイル（読むだけ）

`Buildings.DHC.Loads.BaseClasses.FanCoil4Pipe` は、ライブラリの説明では「顕熱だけ」の 4 管式ファンコイルです [1133]。暖房用の `DryCoilEffectivenessNTU`、冷房用の結露を扱う `WetCoilEffectivenessNTU`、`FlowControlled_m_flow` のファン、2 つの PI 制御を持ちますが、「顕熱だけ」との関係は確かめていません。制御の出力を水量（0 から公称）へ線形に写し、大きいほうを空気量へ写します。逆モデルは使わず、部屋の温度は測定した室温を入力します [1133]。omc では**動かしていません**。

## 太陽光発電

`Buildings.Electrical.DC.Sources.PVSimple` の出力は `P = A·fAct·η·G` です（`A` は面積、`fAct` は有効な面積の割合、`η` は効率、`G` は傾斜面の全日射）[1129]。**セルの温度の項はありません。** 日射が同じなら、気温が上がっても出力は変わりません。実際の太陽電池は温度で効率が下がるので、夏の昼の発電量はこの式より小さくなります（この教材では量を示していません）。

20 m²、`fAct` = 0.9、`η` = 0.18 の配列で、`A·fAct·η` = 3.240 m² です（面積 20 m² ではなく、日射に掛ける係数）。L1-7 の晴天の日射（東京、傾斜 30° の南向き、12 月 21 日）のピーク（11 時 45 分）の `G` は 714 W/m² で、出力の最大は 2313 W です。傾き・向きによる 1 日の発電量を、L1-7 の関数で求めました（晴天のみ、雲と影はありません）。

| 面 | 冬至 (kWh/m²) | 夏至 (kWh/m²) | 冬至 配列 (kWh) | 夏至 配列 (kWh) |
| --- | --- | --- | --- | --- |
| 水平 | 2.44 | 8.20 | 7.9 | 26.6 |
| 南 30° | 4.18 | 7.40 | 13.5 | 24.0 |
| 南 60° | 4.91 | 5.13 | 15.9 | 16.6 |
| 南 90°（壁） | 4.45 | 2.21 | 14.4 | 7.2 |
| 東 30° | 2.27 | 7.47 | 7.4 | 24.2 |
| 北 30° | 0.41 | 7.18 | 1.3 | 23.3 |

5° 刻みで探した最適な傾きは、冬至が 65°（4.92 kWh/m²）、夏至が 0°（8.20）で、**季節で逆になります**（1° 刻みでも差は 0.01 kWh/m² 未満で、冬至 63°、夏至 2°）。南の壁は冬至に水平の 2 倍近く（4.45 と 2.44）ですが、夏至には 4 分の 1（2.21 と 8.20）です。北向きは冬至に 0.41、夏至に 7.18 と大きく変わります。西向きは東向きと同じ数字になりますが（晴天が午前と午後で対称なため）、実際の雲の出方は対称ではありません。

## 蓄電池

`Buildings.Electrical.DC.Storage.Battery`（`etaCha`・`etaDis` の既定は 0.9、`SOC_start` は 0.1 [1131]）の中の `Charge` は、`PAct = etaCha·P`（充電、`P` > 0）または `P/etaDis`（放電）と、`der(SOC) = PAct/EMax` を解きます [1132]。往復の効率は `etaCha·etaDis` = 0.81 です。10 kWh、SOC 0.1 から 2 kW で 3 時間充電すると SOC は 0.64 になり、2 kW の放電で 0.1 に戻るまで 8748 s かかりました。出した電力量は入れた 6.00 kWh の 0.810 倍です（Python と omc は一致）。

SOC には `min=0`、`max=1` の属性がありますが、**打ち切りや上限の制限はありません**。SOC の指令が範囲を超えたときの omc の記録です。

- 8 時間充電（`bat_over`）: 18000 s で `Warning: Battery is above maximum charge.` が 1 回だけ出て、続けて `Variable violating min/max constraint: 0.0 <= bat.cha.SOC <= 1.0, has value: 1` が出ます。その後も充電は続き、SOC は 1.54 まで上がります。
- 放電の続行（`bat_under`）: SOC が 0 を下回っても放電の電力 2000 W が出続け、SOC は −1.94 まで下がります。
- 初期値の 1.2（`bat_full_start`）: 時刻 0 に、同じ種類の警告が 3 件出て、そのまま走ります。

警告は `when` が範囲の出入りに反応して出るので、超えたままの間は出ません（出入りのたびに出ます）。実機の電池を模すには、制御の側で SOC を 0 から 1 に収めます。

## 1 日の収支

12 月 21 日、傾斜 30° の南向きの配列、3 kW の暖房（供給 35 ℃のヒートポンプ。L2-9 の COP）と常時 300 W の負荷、10 kWh の電池（SOC 0.5 から、最大 3 kW、自家消費を優先する規則）の 1 日を、omc の `PvBattery` と Python で比べました。負荷は 22.06 kWh、発電は 13.54 kWh です。

| | 買う電力量 (kWh) | 売る電力量 (kWh) | 自家消費の割合 (%、発電のうち系統へ売らない割合) | 自給の割合 (%、負荷のうち系統から買わない割合) |
| --- | --- | --- | --- | --- |
| 電池なし（Python） | 15.09 | 6.56 | 52 | 32 |
| 電池あり（Python） | 5.27 | 0.00 | 100 | 76 |
| 電池あり（omc） | 5.33 | 0.18 | — | — |
| 電池あり（Python、omc と同じ数え方） | 5.33 | 0.18 | — | — |

発電の最大差は 0.0000 W、SOC の最大差は 8.1e-11（丸めの大きさ）です。買う電力量の 5.27 と 5.33 の差は数え方でした。Python を omc の記録と同じ数え方（各時刻の値を整流して 15 分の台形で足す）にすると、5.33 と 0.18 で一致します。電池は 4 時 45 分から 8 時 15 分まで空で、15 時に 0.59 まで充電し、21 時 45 分に再び空になります。10 kWh では冬の夜の負荷をまかなえません。

![1 日の発電・負荷・電池・系統](../../../data/hvac-renewables/l311_day.svg)

![放熱器の流量と熱](../../../data/hvac-renewables/l311_rad.svg)

## 数値例（この教材で実行したもの）

omc は手元の 1.28.0-dev.beta.2（Buildings 12.1.2、Modelica 4.1.0）で、**CI の omc 1.27.2 と Buildings v12.1.0 では未実行**です（関係する 17 ファイルは 12 が同一、5 つは型の宣言などの差 [1134]）。電気側は 48 V の直流と理想の電圧源で、交流の系統・変換器・送配電は扱いません。記録は [`data/hvac-renewables-omc/`](../../../data/hvac-renewables-omc/provenance.json)、モデルは [`RenewablesExperiments.mo`](../../../src/Modelica/hvac-experiments/renewables/RenewablesExperiments.mo) です。

```bash
.venv/bin/python src/Modelica/hvac-experiments/renewables/refresh_hvac_renewables.py radiator battery pv
.venv/bin/python src/Python/figures/fig_hvac_renewables.py
```

## よくある誤り

- 「流量を半分にすれば放熱は半分」: 5 要素の放熱器は 87.6 % が残ります。
- `PVSimple` の出力に、気温による低下が出ると思う: 式に温度の項がありません。
- 電池が SOC の範囲を守ると思う: 警告は範囲を出たときに出るだけで、SOC は 1.54 や −1.94 まで進みます。

## もっと深く

- 地中熱と太陽熱: [L3-10 地中熱と太陽熱](l3-10-ground-solar-thermal.md)

## 出典

- 確認日: 2026-12-25。omc 1.28.0-dev.beta.2（Buildings 12.1.2）で実行（手元）。Python 3.14.7。
- [1128] [Buildings v12.1.2: `Fluid/HeatExchangers/Radiators/RadiatorEN442_2.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/Radiators/RadiatorEN442_2.mo)（確認日 2026-12-25。`m_flow_nominal`（5 行）、`nEle`（17 行）、`fraRad`（19 行）、`n` = 1.24（38 行）、`UAEle`（112〜116 行）、対流と放射の熱（136〜159 行）。式の部分を読んだ。一部）。
- [1129] [Buildings v12.1.2: `Electrical/DC/Sources/PVSimple.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Electrical/DC/Sources/PVSimple.mo)（確認日 2026-12-25。`P = A fact η G`（67〜73 行）。ファイル全体を読んだ）。
- [1131] [Buildings v12.1.2: `Electrical/DC/Storage/Battery.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Electrical/DC/Storage/Battery.mo)（確認日 2026-12-25。`etaCha`・`etaDis`（3〜5 行）、`SOC_start`（7 行）、`SOC` の `min`・`max`（20 行）。ファイル全体を読んだ）。
- [1132] [Buildings v12.1.2: `Electrical/DC/Storage/BaseClasses/Charge.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Electrical/DC/Storage/BaseClasses/Charge.mo)（確認日 2026-12-25。`PAct`・`der(SOC)`（35〜36 行）、`when` と `assert`（41〜46 行）。ファイル全体を読んだ）。
- [1133] [Buildings v12.1.2: `DHC/Loads/BaseClasses/PartialFanCoil4Pipe.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/DHC/Loads/BaseClasses/PartialFanCoil4Pipe.mo)（確認日 2026-12-25。暖房コイルの `DryCoilEffectivenessNTU`（45 行）、冷房コイルの `WetCoilEffectivenessNTU`（65 行）、説明（PI 制御、空気量、室温の入力）。`FanCoil4Pipe.mo` も取得して、`PartialFanCoil4Pipe` を拡張するだけの 37 行だと確かめた。ファイル全体を読んだ）。
- [1134] [Buildings v12.1.0: 17 ファイル（`Fluid/Geothermal/…`、`Fluid/SolarCollectors/…`、`Fluid/HeatExchangers/Radiators/RadiatorEN442_2.mo`、`Electrical/…`、`DHC/Loads/BaseClasses/…`）](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Fluid/SolarCollectors/EN12975.mo)（確認日 2026-12-25。同じパスの 17 ファイルを v12.1.0 と v12.1.2 で取得して `cmp` した。12 が同一。5 つの差は `diff` で読んだ。本文を取得）。
- 【未確認】Buildings v12.1.0 と omc 1.27.2 での実行結果。ファンコイルと床暖房の実行結果。太陽電池の温度の効果の大きさ。交流の系統と変換器。実機の放熱器・電池の性能。雲のある日の発電量。
