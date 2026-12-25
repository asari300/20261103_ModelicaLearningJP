# L2-6 流体モデルの公称値

- 段: L2（アルゴリズムの中身）
- 前提: [11 Buildings](../../chapters/11-buildings.md)（`m_flow_nominal` を渡す例）。[L2-4 配管網の流量配分](l2-4-pipe-network.md)
- 読む時間: 約 40 分
- ここで分かること:
  - 「公称値」が 3 つの別のものを指すこと（Buildings のパラメーター、変数の属性 `nominal`、MSL の `system` の小さい流量）
  - 同じ抵抗を `m_flow_nominal` と `dp_nominal` の別の組で書くと、正則化の領域が動いて、低い差圧の流量が変わること
  - 属性 `nominal` を桁で変えると、ソルバーが許す誤差が動き、答えの誤差が流量そのものの大きさに達すること
  - 実際の流量が公称値から離れたときに出たメッセージ

## 公称値は 3 種類ある

(a) Buildings の `PressureDrop` はパラメーター `m_flow_nominal` と `dp_nominal` から抵抗係数 `k = m_flow_nominal/√dp_nominal` を作り、流量 `m` を `k√Δp` で出します。式が滑らかに切り替わる幅も `m_flow_turbulent = deltaM·|m_flow_nominal|`（`deltaM` の既定は 0.3）です [1093]。(b) Modelica の変数の属性 `nominal` はスケーリングと、相対の許容誤差の基準に使うための値です [1092]。(c) MSL の `Modelica.Fluid` は `system.m_flow_small`（既定 1e-2 kg/s）と `system.dp_small`（既定 1 Pa）という絶対値の小さい量を持ちます [1100]。

(a) は (b) へつながります。`PartialResistance` は `dp` と `m_flow` の `nominal` に、`dp_nominal` と `m_flow_nominal` を渡します [1094]。一方で、Buildings の `m_flow_small = 1e-4·|m_flow_nominal|` は `PressureDrop` の流量の式には現れず、`dTMax` の検査と出口のエンタルピーの切替（幅は `m_flow_small/1e3`）が使います [1094]、[1097]。

## (a) 同じ抵抗を別の組で書く

`k = 0.01` の抵抗（`m` kg/s、`Δp` Pa）を、(1 kg/s, 10 kPa)・(10 kg/s, 1 MPa)・(0.1 kg/s, 100 Pa) の 3 通りで書きます。`deltaM = 0.3` なら正則化の差圧の幅 `dp_t = deltaM²·dp_nominal` は 900・90000・9 Pa です。高い差圧では 3 つとも `k√Δp` に一致し、低い差圧では別の流量になります。表は流量（kg/s）です。

| 差圧 Pa | `k√Δp` | 1 kg/s・10 kPa | 10 kg/s・1 MPa | 0.1 kg/s・100 Pa |
| --- | --- | --- | --- | --- |
| 10 | 0.0316 | 0.00469 | 0.000469 | 0.0316 |
| 100 | 0.1 | 0.0466 | 0.00469 | 0.1 |
| 1000 | 0.316 | 0.316 | 0.0469 | 0.316 |
| 100000 | 3.16 | 3.16 | 3.16 | 3.16 |

(1 kg/s, 10 kPa) で `deltaM` を 0.1・0.01 にすると `dp_t` は 100・1 Pa で、差圧 10 Pa の流量は `k√Δp` の 0.443 倍と 1.0 倍です（0.3 では 0.148 倍）。`m_flow_nominal` だけを 0.1 倍・1 倍・10 倍にして `dp_nominal = 10 kPa` を保つと、差圧 5000 Pa の流量は 0.0707・0.707・7.07 kg/s と比例して変わり、100 Pa の流量の `k√Δp` に対する比は 0.466 のままです。幅を動かすのは `dp_nominal` と `deltaM` です。

![同じ k を 3 通りの公称値で書いたときの、流量と k√Δp の比。横軸は差圧の対数。omc の結果](../../../data/hvac-nominal/scale_ratio.svg)

正則化は低い差圧の流量を `k√Δp` からずらします。ずれは `deltaM = 0.3` で最大 `m_flow_nominal` の 5.37 %、差圧 `dp_nominal` の 1.19 % の点で起きます。`deltaM` が 0.1・0.01・0.001 なら 1.79・0.18・0.018 % です。

## (b) 属性 `nominal` はソルバーの許す誤差を決める

OpenModelica v1.27.2 の `dassl.c` は `atol = tolerance·max(|nominal|, 1e-32)` を設定します [362]。手元の omc 1.28.0-dev.beta.2 の既定は cvode で、その式は読んでいません【未確認】。慣性のある流れ `L dm/dt = Δp − R m|m|` に、30 秒で差圧 100 Pa から 400 Pa への段を与え、`m` の `nominal` だけを 1・1e-3・1e3 に変えました。厳密解は `tanh` の式で、最終の流量は 2 g/s です。

| `nominal` | 設定 | 歩数 | 誤差テスト失敗 | 最大誤差 kg/s | 誤差 ÷（`tolerance·nominal`） |
| --- | --- | --- | --- | --- | --- |
| 1 | cvode、1e-6 | 84 | 5 | 1.0e-6 | 1.03 |
| 1e-3 | cvode、1e-6 | 212 | 12 | 7.0e-9 | 6.96 |
| 1e3 | cvode、1e-6 | 31 | 0 | 1.8e-3 | 1.79 |
| 1e3 | dassl、1e-6 | 37 | 0 | 9.1e-5 | 0.09 |
| 1e3 | cvode、1e-9 | 86 | 4 | 1.0e-6 | 1.03 |

`nominal = 1e3` の cvode の最大誤差は 1.8e-3 kg/s で、最終の流量 2e-3 kg/s の 89 % です。`nominal` を 1e-3 に直すと誤差は 7.0e-9 kg/s に下がり、歩数は 31 から 212 に増えます。9 通りの実行で、誤差は `tolerance·nominal` の 0.09〜16 倍でした。上限ではなく大きさの目安です。

![`nominal` を 1e-3・1・1e3 にした流量の時間変化。1e3 は厳密解から外れる](../../../data/hvac-nominal/nominal_attr.svg)

## (c) MSL は絶対値で、Buildings は公称値に比例する

`System.mo` の注釈は、既定の絶対値がローカルの公称値を持つモデルでは誤りやすいと書きます [1100]。`SimpleGenericOrifice` で (0.5 kg/s, 5 Pa) の絞りを書くと、`dp_small = 1 Pa` は公称差圧の 20 % で、0.5 Pa の流量は `k√Δp` の 0.84 倍です [1101]。`use_eps_Re = true` なら幅はレイノルズ数 1e4 から決まります。(1 kg/s, 10 kPa、直径 0.05 m) で 1542 Pa で、差圧 100 Pa の流量は `k√Δp` の 0.318 倍でした（既定の 1 Pa なら 1.0 倍）。

## 公称値と実際の流量が離れたとき

`HeaterCooler_u`（1000 W、`m_flow_nominal` 1 kg/s、定常のエネルギー式、入口 20 °C）に実際の流量 0.1・0.01・0.001 kg/s を流しました。0.1 と 0.01 は走り、出口は 22.4 と 43.9 °C です。0.001 kg/s は初期化で止まり、「The heat flow rate equals 1000 W and the mass flow rate equals 0.001 kg/s, which results in a temperature difference 239.006 K > dTMax=200 K」と出ました。この検査は `|Q_flow|` と `max(m_flow_small/1e3, |m_flow|)` の比で、下限は `m_flow_nominal` の 1e-7 倍です。流量がそれを上回るあいだ公称値は関わりません [1097]。`m_flow_nominal` が 1e5 kg/s だと下限は 0.01 kg/s で、検査が働かず出口は 21.2 °C（本来は約 259 °C）でした（0.01・100 kg/s は同じ検査で止まりました）。体積を持つ Buildings のモデルのビルドでは、「alias variables with redundant start and/or conflicting nominal values」という警告が出ました。別名の変数の間で `nominal` が食い違うときの警告で、どの変数が食い違ったかは調べていません。

## 数値例（この教材で実行したもの）

Python の標準ライブラリ（手元、3.14.7）と、手元の omc 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2。CI は 12.1.0。1.27.2 では未実行）で実行しました。コードは [`nominal.py`](../../../src/Python/hvac/nominal.py)、モデルは [`NominalExperiments.mo`](../../../src/Modelica/hvac-experiments/nominal/NominalExperiments.mo)、記録は [`data/hvac-nominal-omc/`](../../../data/hvac-nominal-omc/sweep.csv) と [`data/hvac-nominal/`](../../../data/hvac-nominal/nominal_attr_errors.csv) です。差圧の掃引 510 点で Python の式は omc と相対 5.3e-9 以内、絞りは 9.7e-9 以内で合いました。式を写したので、これは実装の照合で、独立の検証ではありません。`nominal` の実験は 1 つのモデルだけです。

```bash
python3 src/Python/figures/fig_hvac_nominal.py
python3 src/Modelica/hvac-experiments/nominal/refresh_hvac_nominal.py
```

## よくある誤り

- 「`m_flow_nominal` を変えても結果は変わらない」: 流量は比例して変わり、`k` を保って組を替えると幅が動いて、100 Pa の流量が 0.0466・0.00469・0.1 kg/s と最大で 21 倍違いました。
- 「`nominal` を大きくすれば安全」: 許容誤差も同じだけ大きくなります。`nominal = 1e3` で誤差は流量の 89 % でした。
- 「`m_flow_small` が正則化の幅を決める」: 幅は `deltaM·|m_flow_nominal|` です。

## もっと深く

- [L2-7 逆流・ゼロ流量の正則化](l2-7-flow-regularization.md): 流量がゼロを通るときの式と、逆流の扱い
- [L2-5 制御弁の特性](l2-5-control-valve.md): 弁の `Av` と開度の流量の式
- [ソルバーの掘り下げ L1-6 刻みの制御](../solvers/l1-6-step-control.md): `atol` と `rtol` の働き

## 出典

- 確認日: 2026-12-25。Python 3.14.7 で実行（手元）。omc は 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2）。
- [1092] [Modelica Language Specification v3.6: `chapters/classes.tex`](https://raw.githubusercontent.com/modelica/ModelicaSpecification/v3.6/chapters/classes.tex)（確認日 2026-12-25。`nominal` 属性は、スケーリングと相対の許容誤差のための値であること、既定値が無く式で伝わること。該当の節だけ読んだ。一部）。
- [362] [OpenModelica v1.27.2 `dassl.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/dassl.c)（確認日 2026-12-16。`atol = tolerance·max(|nominal|, 1e-32)`。ソルバーの掘り下げで取得）。
- [1093] [Buildings v12.1.2: `Fluid/FixedResistances/PressureDrop.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/FixedResistances/PressureDrop.mo)（確認日 2026-12-25。`k`、`deltaM` と `m_flow_turbulent`。本文を取得し、手元の 12.1.2 と差が無いことを確かめた）。
- [1094] [Buildings v12.1.2: `Fluid/BaseClasses/PartialResistance.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/BaseClasses/PartialResistance.mo)（確認日 2026-12-25。`dp`・`m_flow` の `nominal`、`final m_flow_small = 1E-4*abs(m_flow_nominal)`。本文を取得し、手元の 12.1.2 と差が無いことを確かめた）。
- [1097] [Buildings v12.1.2: `Fluid/Interfaces/StaticTwoPortConservationEquation.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Interfaces/StaticTwoPortConservationEquation.mo)（確認日 2026-12-25。`dTMax` の検査と `regStep` の `x_small = m_flow_small/1E3`。該当の行を読んだ。一部）。
- [1100] [Modelica Standard Library v4.1.0: `Modelica/Fluid/System.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/System.mo)（確認日 2026-12-25。`m_flow_small`・`dp_small`・`use_eps_Re` の既定と注釈。本文を取得し、手元の MSL 4.1.0+maint.om と差が無いことを確かめた）。
- [1101] [Modelica Standard Library v4.1.0: `Modelica/Fluid/Fittings.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Fittings.mo)（確認日 2026-12-25。`SimpleGenericOrifice` の既定の公称値と `dp_small`。該当のモデルを読んだ。一部）。
- S236 の監査の記録（確認日 2026-12-25。手元の omc 1.28.0-dev.beta.2。1.27.2 では未実行）: [`data/hvac-bodies-audit-2026-12-h6/`](../../../data/hvac-bodies-audit-2026-12-h6/provenance.json)（公称流量 0.01・100・1e5 kg/s の `dTMax` の検査と別名の警告の出るモデル（`omc_controls.csv`））。
- 【未確認】cvode の許容誤差の式（`nominal` の使い方）。1.27.2 での `nominal` の実験の再現。実機の機器の公称値と、設計の手順（容量の決め方）。
