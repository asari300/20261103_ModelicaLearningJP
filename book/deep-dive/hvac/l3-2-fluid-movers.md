# L3-2 ポンプ・ファンのモデル

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-4 ポンプ・ファンの特性曲線と運転点](l1-4-pump-fan-curve.md)・[09 配管の流れと圧力損失](../../chapters/09-fluid-media.md)。L2-3（[相似則](l2-3-affinity-power.md)）を読んでいると、回転数の表が読みやすい
- 読む時間: 約 30 分
- ここで分かること:
  - MSL の `Modelica.Fluid.Machines` のポンプが、特性曲線・回転数・効率から揚程と動力をどう出すか
  - L1-4 のポンプを MSL の部品で動かすと、Python の運転点と何 % ずれるか
  - Buildings の `Fluid.Movers`（`SpeedControlled_y`）の例で、並列のポンプの 1 台を止めると何が起きるか
  - 例を動かしたときに出る警告の読み方

## 3 つの例を実行した

手元の omc で、次の 3 つを動かしました。版は omc 1.28.0-dev.beta.2、MSL 4.1.0、Buildings 12.1.2 です。教材と CI が固定する omc は 1.27.2 で、**この結果は 1.27.2 では未実行**です（1.28.0-dev の結果を 1.27.2 のふるまいとして読まないでください。Buildings も、CI の `buildings` ジョブは別の版 v12.1.0 です）。

| 例 | 中身 | 比べた相手 |
| --- | --- | --- |
| 自作の `PumpFanExperiments.PumpPipe` | MSL の `PrescribedPump`（L1-4 の 3 点の曲線）と、09 章の 10 m・50 mm の `StaticPipe` | L1-4 の Python |
| `Modelica.Fluid.Examples.PumpingSystem`（MSL 付属） | 水槽・配管・弁・ポンプの給水系 | 曲線から計算した揚程 |
| `Buildings.Fluid.Movers.Examples.PumpsParallel`（Buildings 付属） | 並列の 2 台。150 s で 1 台の回転数を 0 にする | 抵抗の式から解いた流量 |

## MSL のポンプ: 曲線は揚程（m）、回転数は rpm

`PrescribedPump` は、`flowCharacteristic` に 3 点の曲線を `quadraticFlow(V_flow_nominal={0,0.010,0.020}, head_nominal={20,14,0})` の形で渡し、`N_nominal` に基準の回転数（rpm）、`N_const` に実際の回転数を渡します。体積流量は m³/s で、L/s ではありません（0.010 を 10 と書くと 1000 倍になります）。揚程の変数 `head` は `dp_pump/(rho*g)`（m）で [967]、効率の既定は 0.8 の一定です [967]。回転数は `max(N, 1e-3)` で下限が付き、0 にはなりません [967]。MSL 付属の `PumpingSystem` の説明にも、待機を小さな回転数で表すのは、特性曲線の特異点を避けるためと書かれています [968]。

自作の `PumpPipe` で、回転数を 1200 から 600 rpm まで、配管の出口の高さ（静圧）を 0 m と 5 m にして実行し、同じ条件の Python（L1-4 と同じ式）と比べました。

| 回転数 | 静圧 0 m: omc | Python | 静圧 5 m: omc | Python |
| --- | --- | --- | --- | --- |
| 1200 rpm | 14.0104 L/s | 14.0099 L/s | 11.9613 L/s | 11.9609 L/s |
| 960 rpm | 11.1644 L/s | 11.1640 L/s | 8.4867 L/s | 8.4864 L/s |
| 720 rpm | 8.3225 L/s | 8.3222 L/s | 4.2565 L/s | 4.2564 L/s |
| 600 rpm | 6.9042 L/s | 6.9040 L/s | 0 | 0 |

![回転数と流量。静圧 0 m と 5 m の Python の曲線の上に、omc の点が載る。静圧 5 m の曲線は 600 rpm で 0 になる](../../../data/hvac-pumpfan/omc_vs_python.svg)

縦軸が流量、横軸が回転数です。14 の条件（並列 2 台を含む）の最大差は、流量が 0.007 %、揚程が 0.008 %、動力が 0.004 % でした（流量が 0 の 1 条件を除く）。1200 rpm・静圧 0 では、揚程が omc 9.3462 m・Python 9.3470 m、軸動力が 1598.07 W・1598.14 W です。差の原因は摩擦式の粗さの項です。MSL の `Pipes.mo` の `Detailed.massFlowRate_dp` は Colebrook の式の粗さの項を `0.27 Δ`（`Δ` は相対粗さ）と書き、Python は `Δ/3.7`（= 0.27027 `Δ`）です。Python の式を 0.27 に替えると、6 回転数の配管の損失が omc と相対 1e-8 以内で合い、ポンプの揚程は曲線と 1e-8 以内で合っています。09 章の `FluidCircuit` も、omc と Python が 0.01 % 未満で一致しました。

600 rpm・静圧 5 m は、Python の遮断の回転数比 `√(5/20) = 0.5`（600 rpm）にちょうど当たる条件で、omc の流量は 5.9e-27 m³/s、ポンプの昇圧は 48817 Pa（5 m の静圧 `ρgH` と同じ）でした。この条件より回転数を下げた場合（逆止弁が無いと逆流するのか）は、実行していません。Python は逆止弁つきで流量 0 と置いています。

`PumpingSystem` は、同じ相似則をダイナミックな例で確かめる材料になります。実行した 100 点（ポンプが回っている区間から間引いた点。回転数は 868 から 1200 rpm）で、`head` を `(N/N0)²·H0(V·N0/N)`（`H0` は例の曲線 `{0,0.25,0.5} m³/s`・`{100,60,0} m` [968]）と比べると、最大差は 7.2e-7 m でした。全速（1200 rpm）では、流量 0.2732 m³/s のとき揚程 55.27 m で、曲線の値 55.27 m と同じです。これは MSL の式が書かれたとおりに動くことの確認で、式が実機に合うことの確認ではありません。軸動力も `ρ·g·head·V/0.8` と 4.9e-9（相対）で一致しました。

## Buildings の `SpeedControlled_y`: 圧力（Pa）の曲線と相対回転数

Buildings のポンプは曲線を `per.pressure`（流量 m³/s と昇圧 Pa の対）で渡し、入力は相対回転数 `y`（0〜1）です。`PumpsParallel` は、`V_flow={0, 0.001}`・`dp={8000, 0}` の 2 点の曲線を使っています [969]。回転数が変わると、昇圧は `r_N²·f(V/r_N)` で、`r_N → 0` では 2 次で 0 になります [970]。

150 s までは、2 台が全速で、各枝の質量流量は 0.4993 kg/s、合計は 0.9985 kg/s でした。この値はポンプの曲線 `dp = 8000(1 - V/0.001)`（`V = m/ρ`、`ρ = 995.586 kg/m³` は omc の結果の `m/V` から読んだ値）と、各枝の 2 つの抵抗、共通の 2 つの抵抗の式から解くと 0.9985 kg/s で、omc と同じです。

150 s で 1 台（`floMac1`）の `y` が 0 になると、300 s の状態は次のようになりました。

| 量 | omc | Python（停止中のポンプは昇圧 0 の抵抗と置く） |
| --- | --- | --- |
| 合計の質量流量 | 0.3993 kg/s | 0.3992 kg/s |
| 止めたポンプの枝 | -0.1995 kg/s（逆流） | -0.1996 kg/s |
| 回っているポンプの枝 | 0.5989 kg/s | 0.5989 kg/s |

止めたポンプの昇圧は 0.40 Pa で、回っているポンプの昇圧 3188 Pa に比べて無視できます。Python の置いた「止めたポンプは抵抗だけ」という仮定は、この結果と、`r_N → 0` で昇圧が 0 になるというソースの記述 [970] に合います。回っているポンプの出す圧力の一部が、止めたポンプの枝を逆向きに通って回り込むので、合計の流量は 2 台のときの約 0.4 倍の 0.3993 kg/s に下がります。

## 動かしたときに出た警告

- `PumpingSystem`: 初期化で、`pipe.flowModel.m_flows[1]` が下限 0 を割った（-141.424 kg/s）という assertion の警告が 1 件、200 s に弁の開度が上限 1 を 1e-6 超えた（1.000001）という情報が 1 件出ました。どちらも、実行は最後まで成功しました。出たことと、結果が正しいことは別なので、上の揚程の確認で結果を見ました。
- `PumpsParallel`: 止めたポンプに逆流が流れる区間で、水力効率 `etaHyd`（`heaDis.etaHyd` で -2.86 など）とモータの `yMot` が負になる、という下限の警告が出ました。止めたポンプの動力（`floMac1.P`、-0.0028 W）は、この区間では意味のある値ではありません。

## 数値例（この教材で実行したもの）

omc の結果は `src/Modelica/hvac-experiments/pumpfan/refresh_hvac_pumpfan.py` が書いた [`data/hvac-pumpfan-omc/`](../../../data/hvac-pumpfan-omc/pump_pipe.csv) の CSV（`pump_pipe.csv`・`pumps_parallel.csv`・`pumping_system.csv`）と `provenance.json`（版、日付）、`messages.txt`（警告の要点）です。Python との突き合わせは、この CSV を読む `fig_hvac_pumpfan.py` が `data/hvac-pumpfan/comparison.csv` に書きます（omc は呼びません）。手元で omc を回し直すコマンドは次のとおりです（一時フォルダで回し、終わると消えます）。

```bash
python3 src/Modelica/hvac-experiments/pumpfan/refresh_hvac_pumpfan.py
python3 src/Python/figures/fig_hvac_pumpfan.py
python3 -m unittest tests/test_hvac_pumpfan.py
```

実行したのは手元の omc 1.28.0-dev.beta.2 だけです。1.27.2（CI）では回していません。

## よくある誤り

- 揚程（m）の曲線に圧力（Pa）を、または Buildings の `dp`（Pa）の曲線に揚程を渡す: MSL は `head` が m、Buildings は `dp` が Pa です。取り違えると、水で 9763 倍ずれます。
- 体積流量の単位を L/s にする: 曲線の `V_flow_nominal` は m³/s です。
- 警告が出たので計算が間違いだと決めつける、または無視してよいと決めつける: 上の 2 つの例は、警告が出ても実行は成功し、揚程や流量は式と合いました。どちらの結論も、結果を式で確かめてから出します。
- 止めたポンプの動力や効率を使う: 逆流の区間では `P` と `etaHyd` が負になります。

## もっと深く

- [L1-4 ポンプ・ファンの特性曲線と運転点](l1-4-pump-fan-curve.md)、[L2-3 相似則・回転数制御・動力](l2-3-affinity-power.md)
- Buildings のポンプの効率・動力の曲線（`per.etaHydMet` など）と、ファンの `FlowControlled_dp`: 読んでいません
- [L2-4 配管網の流量配分](l2-4-pipe-network.md)、[L3-3 配管網と圧力の基準](l3-3-network-pressure.md)

## 出典

- 確認日: 2026-12-25。omc 1.28.0-dev.beta.2（手元）で実行。
- [967] [Modelica Standard Library v4.1.0: `Modelica/Fluid/Machines.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Machines.mo)（確認日 2026-12-25。`head = dp_pump/(rho*g)`（401 行）、`N = max(N_in_internal,1e-3)`（273 行）、既定の効率 0.8（354 行）、相似則の揚程（440 行）。本文を取得し、手元の MSL 4.1.0+maint.om と差が無いことを確かめた）。
- [968] [Modelica Standard Library v4.1.0: `Modelica/Fluid/Examples/PumpingSystem.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Examples/PumpingSystem.mo)（確認日 2026-12-25。ポンプの曲線 `{0,0.25,0.5}`・`{100,60,0}`（35 行）、`N_nominal=1200`（32 行）、待機の小さな回転数の説明（134 行）。本文を取得）。
- [969] [Buildings v12.1.2: `Fluid/Movers/Examples/PumpsParallel.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Movers/Examples/PumpsParallel.mo)（確認日 2026-12-25。2 点の曲線 `V_flow={0, m_flow_nominal/rho_nominal}`・`dp={2*4*1000, 0}`（20 行）、150 s での回転数の変更と逆流の説明（120〜123 行）。本文を取得）。
- [970] [Buildings v12.1.2: `Fluid/Movers/BaseClasses/Characteristics/pressure.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Movers/BaseClasses/Characteristics/pressure.mo)（確認日 2026-12-25。昇圧が `r_N^2*` 曲線で、`r_N -> 0` で 2 次で 0 になる記述（56 行、59 行）。本文を取得）。
- 【未確認】MSL 4.1.0 と Buildings 12.1.2 の、omc 1.27.2 での結果。Buildings のポンプの効率・動力の曲線と、`FlowControlled_*`・ファンのモデル。逆止弁の無いポンプを遮断の回転数より下げたときの挙動（実行していない）。
