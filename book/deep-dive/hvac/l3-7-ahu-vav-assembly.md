# L3-7 空調機と VAV の組立

- 段: L3（ツールとライブラリ）
- 前提: [L1-4 ポンプ・ファンの特性曲線と運転点](l1-4-pump-fan-curve.md)。[L2-2 ε-NTU 法と部分負荷](l2-2-effectiveness-ntu.md)。[L2-6 流体モデルの公称値](l2-6-nominal-values.md)
- 読む時間: 約 45 分
- ここで分かること:
  - 部品から組むとき、公称値がどこで効くか
  - ダンパーを絞ると残りの枝が増える理由と、圧力を保つ制御での違い
  - コイルの熱量にファンの熱が入ること
  - 大きな例 `VAVReheat` を、どこまで確かめたか

## 組んだ系統

外気（30 °C）から、ファン、冷却コイル（出口 13 °C を指定）、主ダクトを通り、2 つの VAV の枝（ダンパーとダクト）に分かれ、50 m³ の部屋を通って周囲の圧力の境界に出ます。Buildings の部品で組みました（`SpeedControlled_y`・`PrescribedOutlet`・`Exponential`・`PressureDrop`）[1109]、[1117]、[1112]。公称は枝 1 本 0.3 kg/s で、損失はコイル 50 Pa、主ダクト 80 Pa、ダンパー 40 Pa、枝のダクト 60 Pa です。

## ファンの曲線は公称値から作られる

`SpeedControlled_y` は、公称の流量 `m_flow_nominal` と圧力 `dp_nominal` の 1 組から曲線を作ります。流量 0・公称・公称の 2 倍の 3 点を通り、圧力はそれぞれ公称の 1.12 倍・1 倍・0 です [1109]、[1110]。3 点の間は単調な 3 次のエルミート補間で、端の外は直線です [1111]。0.6 kg/s・230 Pa の組なら、流量 0 で 257.6 Pa、公称で 230 Pa、2 倍で 0 です。

密度は `Buildings.Media.Air` では温度に依らず `1.2·p/101325` です [1114]。30 °C の乾き空気の理想気体なら 1.164 kg/m³ で、3 % ずれます。omc の質量流量と体積流量の比は 1.20 でした。両方のダンパーが全開のとき、流量 0.6 kg/s、ファンの圧力 230 Pa、分岐の節点の圧力 100 Pa でした。

## ダンパーの開度と流量

`Exponential` ダンパーの係数 `kDam`（`m = k√Δp` の `k`）は全開で `m_flow_nominal/√dpDamper_nominal`、この系統では 0.3/√40 = 0.04743 kg/s/√Pa で、omc の値と Python の式が一致しました [1112]、[1113]。ダンパー 1 つに 100 Pa をかけると、全開で 0.4743 kg/s、開度 0.5 で 0.0576 kg/s（0.12 倍）でした。Python の式との最大差は 4.6e-10 kg/s でした。

流量を差圧から出す式（`from_dp = true`、この実験）と、差圧を流量から出す既定の式では、ゼロ付近の値が違います。開度 0.5 を後者で解くと 0.0632 kg/s で、10 % 大きくなります（L2-7 の続き）。

## ダンパーを絞ると、もう片方の枝が増える

ファンの速度を一定にして、枝 2 のダンパーを開度 1 から 0.1 まで閉じ、枝 1 は全開のままにしました。枝 2 の流量は 0.00109 kg/s まで落ち、枝 1 は 0.300 から 0.410 kg/s へ 37 % 増えました。ファンの全流量は 0.60 から 0.411 kg/s、分岐の節点の圧力は 100 から 186.4 Pa、ファンの圧力は 247.3 Pa、動力は 235.0 から 199.0 W です。Python の式との最大差は、流量が 7.1e-6 kg/s、圧力が 8.1e-3 Pa（実装の照合）でした。

理由は、全体の流量が減って主ダクトとコイルの損失が減り、同じファンの曲線の上で節点の圧力が上がるからです。

![ダンパー 2 を閉じるときの枝の流量。速度一定なら枝 1 が増え、圧力を保つと 0.30 kg/s のまま](../../../data/hvac-tmyvav/branch_split.svg)

ダクトの圧力を保つ制御（PI、目標 100 Pa）を入れると、枝 1 は 0.3000 kg/s のままでした。ファンの速度は 0.7323 まで下がり、動力は 93.6 W で、固定速度の 199.0 W の 0.47 倍です。2 つの動作点は相似で、水力の動力の比は速度の 3 乗 0.393 です。電力の比 0.47 が大きいのは、既定のモーター効率の曲線（`GenericCurve`）が部分負荷で下がるためです。一定効率（`NotProvided`）の別の実行は 0.393 でした [1109]。閉じる間は、圧力が最大 2.37 Pa ずれ、枝 1 は最大 0.3035 kg/s でした。理想の制御（Python）の速度 0.7323 と合い、流量の差は 6.1e-8 kg/s でした。

![PI 制御でダンパー 2 を閉じる間の流量とファン速度の信号](../../../data/hvac-tmyvav/pi_run.svg)

37 % は主ダクトの結果で、損失を 20 Pa にすると 28 %、400 Pa にすると 62 % でした（曲線は公称の組のまま、Python の式）。速度 0.6 でも 36.6 % で、ほとんど依りません。制御にも限りがあり、目標 300 Pa には速度 1.27（上限は 1）が要ります。

## 熱の収支とコイル

部屋の熱を 0 にして定常にすると、2 つの部屋の温度は供給の 13 °C でした。コイルの熱量は 10583 W です。0.6 kg/s に比熱 1014.54 J/kg/K と、入口 30 °C との差を掛けると 10348 W で、実際の熱量はこれより 2.3 % 大きくなります。ファンの動力（235 W）が空気の温度を 0.39 K 上げ、その分もコイルが取るからです（設定 `addPowerToMedium` と、ファンがコイルの上流にある配置の結果）。入口を 30.39 °C とした Python の 10583 W との差は 1.1e-5 W でした。`PrescribedOutlet` は出口温度だけを指定し水蒸気量を変えない、顕熱だけの理想のコイルです [1117]。入口の空気（30 °C、水蒸気 0.01）の露点は 14.2 °C で、13 °C への冷却は実際は結露し、潜熱 1152 W（顕熱の 11 %）が加わりますが、扱いません。

比熱 1014.54 は湿り空気の既定の組成（水蒸気 0.01）の値です。乾き空気の 1006 を使うと、熱量を 0.84 % 小さく見積もります。部屋に 2 kW と 1 kW の熱を入れると、枝 1 の部屋は 19.57 °C、枝 2 は 16.29 °C で、供給温度に `熱量/(ṁ·cp)` を足した値と 4.2e-6 K 以内で一致しました。枝 2 のダンパーを 0.4 に絞ると、枝 2 の流量は 0.0504 kg/s になり、1 kW の熱で部屋は 32.55 °C まで上がります。負荷が変わらないまま絞ると、再熱のない VAV は温度が保てません。

## 公称値が動作点を動かす

ダンパーの `m_flow_nominal` だけを 0.5 倍・1 倍・2 倍にすると、全開の流量は 0.498・0.600・0.635 kg/s、節点の圧力は 151.6・100.0・78.5 Pa でした。`k` が公称流量に比例するので、公称値は抵抗を変えます。

## 閉じた系統と圧力の基準

ファンから 150 Pa のダクト、部屋、80 Pa のダクトを経てファンへ戻る閉じた輪（ファンの熱は空気に入れない）に圧力の境界を 1 つ置くと、流量は 0.5999 kg/s（公称 0.6）でした。境界を置かないモデルは「Circular Equalities Detected for Variables」「System is structurally singular」でビルドが止まりました。

## 大きな例を読む

`Buildings.Examples.VAVReheat.ASHRAE2006` は 5 区画の VAV の例です [1118]。`PartialHVAC` は加熱・冷却コイル、送風機 `fanSup`（上の `SpeedControlled_y`）、外気と還気の `Exponential` ダンパー、区画ごとの `VAVReheatBox` を並べ [1116]、箱の中は `Exponential` のダンパーと再熱コイルと弁です [1115]。

`checkModel` は成功し（警告 40、方程式と変数が 11,290 個ずつで釣り合い、うち 8,060 は自明）、最大の使用メモリは 1,811 MB でした。警告 40 はすべて単位の不整合で、`SkyRadiationExchange.mo` が 16 式、`GasConvection.mo` が 4 式です。`checkModel` は検査だけで、シミュレーションは未実行です。

## 数値例（この教材で実行したもの）

手元の omc 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2。CI は 12.1.0。1.27.2 では未実行）と、Python の標準ライブラリで実行しました。コードは [`tmyvav.py`](../../../src/Python/hvac/tmyvav.py)、モデルは [`TmyVavExperiments.mo`](../../../src/Modelica/hvac-experiments/tmyvav/TmyVavExperiments.mo)、記録は [`data/hvac-tmyvav-omc/`](../../../data/hvac-tmyvav-omc/sweep.csv) です。結果は 1 つの系統・1 組の公称値の単発の実行で、Python との一致は実装の照合です。

```bash
python3 src/Python/figures/fig_hvac_tmyvav.py
python3 src/Modelica/hvac-experiments/tmyvav/refresh_hvac_tmyvav.py
```

## よくある誤り

- 「コイルの熱量は流量と温度差だけで決まる」: ファンの動力が空気に入るので、10348 W のはずが 10583 W でした。

## もっと深く

- [L3-3 配管網と圧力の基準](l3-3-network-pressure.md): 閉じた網の圧力
- [L2-3 相似則・回転数制御・動力](l2-3-affinity-power.md): 速度と動力
- [L3-6 気象ファイルの読み込み](l3-6-weather-reader.md): 外気を入力にする

## 出典

- 確認日: 2026-12-25。Python 3.14.7 で実行（手元）。omc は 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2）。
- [1109] [Buildings v12.1.2: `Fluid/Movers/Preconfigured/SpeedControlled_y.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Movers/Preconfigured/SpeedControlled_y.mo)（確認日 2026-12-25。公称の組から作る曲線。本文を取得）。
- [1110] [Buildings v12.1.2: `Fluid/Movers/BaseClasses/Characteristics/pressure.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Movers/BaseClasses/Characteristics/pressure.mo)（確認日 2026-12-25。圧力の曲線の関数。本文を取得）。
- [1111] [Buildings v12.1.2: `Utilities/Math/Functions/splineDerivatives.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Utilities/Math/Functions/splineDerivatives.mo)（確認日 2026-12-25。単調な補間の導関数。本文を取得）。
- [1112] [Buildings v12.1.2: `Fluid/Actuators/BaseClasses/PartialDamperExponential.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Actuators/BaseClasses/PartialDamperExponential.mo)（確認日 2026-12-25。ダンパーの `k` と正則化。本文を取得）。
- [1113] [Buildings v12.1.2: `Fluid/Actuators/BaseClasses/exponentialDamper.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Actuators/BaseClasses/exponentialDamper.mo)（確認日 2026-12-25。開度と損失係数の関数。本文を取得）。
- [1114] [Buildings v12.1.2: `Media/Air.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Media/Air.mo)（確認日 2026-12-25。密度の式と比熱。該当の行を読んだ。一部）。
- [1115] [Buildings v12.1.2: `Examples/VAVReheat/BaseClasses/VAVReheatBox.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Examples/VAVReheat/BaseClasses/VAVReheatBox.mo)（確認日 2026-12-25。VAV の箱の部品。部品の一覧を読んだ。一部）。
- [1116] [Buildings v12.1.2: `Examples/VAVReheat/BaseClasses/PartialHVAC.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Examples/VAVReheat/BaseClasses/PartialHVAC.mo)（確認日 2026-12-25。空調機の部品の一覧。部品の宣言を読んだ。一部）。
- [1117] [Buildings v12.1.2: `Fluid/HeatExchangers/PrescribedOutlet.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/PrescribedOutlet.mo)（確認日 2026-12-25。出口温度を指定するコイル。パラメーターを読んだ。一部）。
- [1118] [Buildings v12.1.2: `Examples/VAVReheat/ASHRAE2006.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Examples/VAVReheat/ASHRAE2006.mo)（確認日 2026-12-25。例の構成と実験の設定。冒頭と注釈を読んだ。一部）。
- 【未確認】`VAVReheat` のシミュレーションの結果（`checkModel` だけを実行）。潜熱を扱うコイル（`VAVReheat` の冷却コイルは湿りコイル）での熱量。ファンをコイルの下流に置いた配置の熱量（`VAVReheat` の `fanSup` はコイルの下流）。気体以外（水など）でのファンの曲線の 3 点（ソースでは 1.14・1・0.42 倍）。実機のファン・ダンパーの特性との一致。熱量の測定との照合。1.27.2 と Buildings 12.1.0 での再現。
