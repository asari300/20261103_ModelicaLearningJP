# L2-7 逆流・ゼロ流量の正則化

- 段: L2（アルゴリズムの中身）
- 前提: [L2-6 流体モデルの公称値](l2-6-nominal-values.md)。[L2-4 配管網の流量配分](l2-4-pipe-network.md)（節点の圧力のニュートン法）
- 読む時間: 約 40 分
- ここで分かること:
  - `m = k√Δp` が `Δp = 0` で壊れる理由と、正則化した式の形
  - 正則化の幅を狭くしても、ニュートン法が収束するとは限らないこと
  - 流量が 0 を通るときに温度の読みが狂う条件と、`allowFlowReversal = false` で逆流が起きたときの結果

## ゼロ流量で何が壊れるか

`m = k·sgn(Δp)√|Δp|` は `Δp = 0` で傾きが無限大です。節点が 2 つの同じ抵抗の間にあり、両端の圧力が等しいと、節点の圧力 `p` の残差は `-2k·sgn(p)√|p|` で、その傾きは `-k/√|p|` です。ニュートン法の 1 歩は `p - g/g' = -p` になり、`p0 = 1000 Pa` から 1000、-1000、1000 … と続いて、60 回では収束しませんでした。

正則化した式は `Δp = 0` で傾きが有限です。ただし、収束するのは反復が領域に入ったときだけです。同じ抵抗（`k = 0.01`、1 kg/s・10 kPa）で、`deltaM`（1.0・0.3・0.1・0.03・0.01 で、差圧の幅 `dp_t` は 10000・900・100・9・1 Pa）と初期値を変えた反復回数です。表の「-」は 60 回で収束しなかったものです。

| 初期値 Pa | 正則化なし | 1.0 | 0.3 | 0.1 | 0.03 | 0.01 |
| --- | --- | --- | --- | --- | --- | --- |
| 1000 | - | 4 | - | - | - | - |
| 500 | - | 4 | 5 | - | - | - |
| 50 | - | 3 | 4 | 5 | - | - |
| 5 | - | 3 | 3 | 3 | 5 | - |

`deltaM = 0.3` の初期値 500 Pa は 500・-149.9・3.4・-3.8e-5 … と 5 回で 0 に着きます。1000 Pa は領域（900 Pa）の外から始まり、反復がまた外へ出ます。実際のソルバーはここに減衰やホモトピーを足します。

![節点の圧力のニュートン反復。正則化なしは ±1000 Pa を往復し、deltaM 0.3 の 500 Pa からは 0 に着く](../../../data/hvac-nominal/newton_paths.svg)

## 正則化の形

MSL の `Modelica.Fluid.Utilities` の `regRoot` は `x/(x²+δ²)^¼` で、`δ = 0.01` の `x = 0.01` で `√x` から 16 % ずれます [1099]。`regRoot2` と `regSquare2` は 2 つの 3 次式を継ぎ、2 つの向きの密度を区別します [1099]。`SimpleGenericOrifice` も `regRoot2` を使います [1101]。Buildings の `basicFlowFunction_dp` は領域の中の C2 の多項式 `(1.40625 + (0.15625x² - 0.5625)x²)·m_t·x`（`x = Δp/dp_t`）を使い、外で平方根です。`basicFlowFunction_m_flow` は逆関数と注釈されますが、領域の中の多項式は厳密な逆ではありません。差圧 300 Pa の流量 0.1346 kg/s を後者に入れると 210 Pa が戻り、100 Pa の流量は後者の式から解くと 0.0466 でなく 0.0783 kg/s（1.68 倍）です [1095]、[1096]。omc の既定（`from_dp = false`）の掃引は前者の値と一致しました。omc が `inverse` 注釈を使うことは、偽の逆関数を付けた関数の対照で確かめました（解は 1.667。注釈なしは 2.5）。前者の原点の傾きは `1.40625·m_t/dp_t` で、`deltaM = 0.3` の例では 4.7e-4 kg/s/Pa、`dp_t` の点の `k√Δp` の傾き 1.7e-4 の 2.8 倍です。

流量から差圧へ見ると、同じ流量を流す差圧は 2 次式の何倍かを、`deltaM = 0.3`・流量 `0.01・0.03・0.1・0.2·m_nom` で見ます。`basicFlowFunction_m_flow` では 11.3・3.82・1.37・1.03 倍、omc の既定の `basicFlowFunction_dp`（の逆）では 21.3・7.13・2.18・1.19 倍です。

## 流れの向きと `inStream`

2 つの流入を混ぜる `inStream` は、流量が全部ゼロのとき特異になります。仕様はゼロ付近で適切に近似することを求め、近似の小さい流量を `nominal` から作る例を挙げます [1091]。omc で 80 °C と 20 °C の流入（流量比 2:1、厳密な混合は 60 °C）を同時に 1 kg/s から 1e-8 kg/s へ減らし、MSL の `TeeJunctionIdeal` につないだ温度センサーを読みました。

| 熱側の流量 kg/s | 既定 | flowThreshold 1e-3 | flowThreshold 1e-10 |
| --- | --- | --- | --- |
| 0.025 | 60.00 | 58.97 | 60.00 |
| 6.3e-4 | 60.00 | 35.00 | 60.00 |
| 1.6e-5 | 59.83 | 35.00 | 60.00 |
| 8.3e-7 | 57.03 | 35.00 | 60.00 |
| 1.9e-7 | 49.15 | 35.00 | 59.99 |
| 4.4e-8 | 35.00 | 35.00 | 59.94 |

温度は °C です。既定の omc は `1e-7` を明示した実行と同じ結果で、既定は 1e-7 kg/s と読めます。しきい値の `--flowThreshold` を大きくすると、読みの崩れが大きい流量で起き、60 °C にも 50 °C にもならない 35 °C に落ちます。35 °C は、接合部の混合 50 °C とシンクの 20 °C の平均です（シンクが 60 °C なら 55 °C）。崩れた温度に掛かる流量は小さく熱量の誤差も小さいものの、温度を制御や物性に使えば影響します。

![2 つの流入が 0 へ向かうときの、混合温度の読み。厳密な値は 60 °C](../../../data/hvac-nominal/mixing_floor.svg)

## 流量が 0 を通る

5 kg の水の体積を 2 つの抵抗で挟み、差圧を `±2000 Pa` の余弦で振ります（周期 60 秒、各抵抗は 1 kg/s・5000 Pa、流量 ±0.447 kg/s）。60 秒の実行の歩数と、終わりの温度（80 °C と 20 °C の流入）です。omc の既定は cvode で、状態イベントと時間イベントは全部の実行で 0 でした。

| 実行 | 歩数 | 誤差テスト失敗 | 終わりの温度 °C |
| --- | --- | --- | --- |
| `deltaM` 0.3 | 175 | 17 | 60.206 |
| `deltaM` 0.1 | 190 | 25 | 60.296 |
| `deltaM` 0.03 | 195 | 25 | 60.299 |
| `deltaM` 0.01 | 207 | 26 | 60.299 |
| `deltaM` 0.001 | 203 | 20 | 60.299 |
| MSL の絞り | 134 | 16 | 60.295 |

## `allowFlowReversal = false` で逆流させる

同じ振動を `allowFlowReversal = false` に変えて流すと、結果は 3 通りでした。抵抗とセンサーだけ（状態なし）の `PressureDrop` は、15.12 秒に変数の下限（`min = 0`）の警告を 1 回出して、止まらずに最後まで走りました。最小流量の点でセンサーは 80.00 °C を読みました。逆流を許すと同じ点で 20.00 °C を読みます。誤った温度がエラーなしで出ました。体積のある Buildings のモデルは同じ 15.12 秒に `PartialMixingVolume` の assert（「Model has flow reversal, but the parameter allowFlowReversal is set to false」）で止まりました [1098]。MSL の絞り（`SimpleGenericOrifice`）も「Reversing flow occurs even though allowFlowReversal is false」で止まりました [1102]。止まった 2 つは 15 秒までの結果だけ残ります。

## 幅は狭いほどよいか

「幅は狭いほどよい」は `k√Δp` からのずれの側では正しく、`deltaM` が 0.3・0.1・0.01・0.001 で最大のずれは `m_nom` の 5.37・1.79・0.18・0.018 % です。ただし反復の側では逆でした。`dp_t` が 1 Pa（`deltaM = 0.01`）の領域は、表の初期値（5 Pa 以上）は外で収束せず、領域の中の 0.1・0.5・0.9 Pa からは 3・5・7 回で収束します。体積の実験の歩数は 175 から 190〜207 に増え、0.001 で 203 と単調ではありません。「誤差を入れるから悪い」の側では、0.3 の終わりの温度が 0.1 以下より 0.090〜0.093 K 低く、0.1 以下の 4 つは 0.003 K の中に入りました。幅は数値の誤差と収束の間で選ぶ量です。

## 数値例（この教材で実行したもの）

Python の標準ライブラリ（手元、3.14.7）と、手元の omc 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2。CI は 12.1.0。1.27.2 では未実行）で実行しました。コードは [`nominal.py`](../../../src/Python/hvac/nominal.py)、モデルは [`NominalExperiments.mo`](../../../src/Modelica/hvac-experiments/nominal/NominalExperiments.mo)、記録は [`data/hvac-nominal-omc/`](../../../data/hvac-nominal-omc/functions.csv) と [`data/hvac-nominal/`](../../../data/hvac-nominal/newton_iterations.csv) です。10 個の関数を 19 点で、Python と omc が最大 2.4e-9 以内で合いました。式を写したので、これは実装の照合で、独立の検証ではありません。体積の実験は単発の実行です。`inStream` の読みはモデルと omc の版の組です。

```bash
python3 src/Python/figures/fig_hvac_nominal.py
python3 src/Modelica/hvac-experiments/nominal/refresh_hvac_nominal.py
```

## よくある誤り

- 「正則化すればニュートン法は収束する」: 反復が領域に入らなければ往復が続きます。
- 「`allowFlowReversal = false` なら逆流でエラーになる」: 抵抗だけなら警告 1 回で止まらず、止まるのは `assert` を持つ部品が入ったときです。
- 「流量が小さくても混合の温度は同じ」: 既定の omc で 1.9e-7 kg/s の読みは 49.15 °C（正しくは 60 °C）でした。

## もっと深く

- [L2-6 流体モデルの公称値](l2-6-nominal-values.md): `nominal` と `m_flow_nominal` が幅につながる道すじ
- [L3-3 配管網と圧力の基準](l3-3-network-pressure.md): 閉じた網の圧力と MSL の部品
- [ソルバーの掘り下げ L1-6 刻みの制御](../solvers/l1-6-step-control.md): 誤差テスト失敗と歩数

## 出典

- 確認日: 2026-12-25。Python 3.14.7 で実行（手元）。omc は 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2）。
- [1091] [Modelica Language Specification v3.6: `chapters/stream.tex`](https://raw.githubusercontent.com/modelica/ModelicaSpecification/v3.6/chapters/stream.tex)（確認日 2026-12-25。ゼロ流量の `inStream` の特異性と近似の要求、`positiveMax` の `eps` を `nominal` から作る例。該当の節を読んだ。一部）。
- [1095] [Buildings v12.1.2: `Fluid/BaseClasses/FlowModels/basicFlowFunction_dp.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/BaseClasses/FlowModels/basicFlowFunction_dp.mo)（確認日 2026-12-25。`smooth(2, …)` と C2 の多項式。本文を取得し、手元の 12.1.2 と差が無いことを確かめた）。
- [1096] [Buildings v12.1.2: `Fluid/BaseClasses/FlowModels/basicFlowFunction_m_flow.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/BaseClasses/FlowModels/basicFlowFunction_m_flow.mo)（確認日 2026-12-25。逆関数の多項式。本文を取得し、手元の 12.1.2 と差が無いことを確かめた）。
- [1098] [Buildings v12.1.2: `Fluid/MixingVolumes/BaseClasses/PartialMixingVolume.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/MixingVolumes/BaseClasses/PartialMixingVolume.mo)（確認日 2026-12-25。逆流の assert と `m_flow_small`。該当の行を読んだ。一部）。
- [1099] [Modelica Standard Library v4.1.0: `Modelica/Fluid/Utilities.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Utilities.mo)（確認日 2026-12-25。`regRoot`・`regSquare`・`regRoot2`・`regSquare2`・`regStep`。該当の関数を読み、手元の MSL 4.1.0+maint.om と差が無いことを確かめた。一部）。
- [1101] [Modelica Standard Library v4.1.0: `Modelica/Fluid/Fittings.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Fittings.mo)（確認日 2026-12-25。`SimpleGenericOrifice` の `regRoot2`・`regSquare2` の使い方。該当のモデルを読んだ。一部）。
- [1102] [Modelica Standard Library v4.1.0: `Modelica/Fluid/Interfaces.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Interfaces.mo)（確認日 2026-12-25。`PartialTwoPortTransport` の `m_flow` の下限と「Reversing flow occurs …」の assert。該当の行を読んだ。一部）。
- S236 の監査の記録（確認日 2026-12-25。手元の omc 1.28.0-dev.beta.2。1.27.2 では未実行）: [`data/hvac-bodies-audit-2026-12-h6/`](../../../data/hvac-bodies-audit-2026-12-h6/provenance.json)（`inverse` 注釈の対照、シンクを 60 °C にした混合の下限（`omc_controls.csv`）、流量から差圧への倍率（`dp_form_excess.csv`）、ニュートン法の初期値（`newton_starts.csv`））。
- 【未確認】omc の `inStream` の実装（`--flowThreshold` の既定の根拠は実行の結果だけ）。1.27.2 での再現。実機の逆流の挙動。
