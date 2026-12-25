# L3-4 冷媒の物性と R134a

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-5 冷凍サイクルと p-h 線図](l1-5-refrigeration-cycle.md)、[09 配管の流れと圧力損失](../../chapters/09-fluid-media.md)（`Medium` を差し替える形。水は一定物性で、沸騰・蒸気は表さない）
- 読む時間: 約 35 分
- ここで分かること:
  - `Modelica.Media.R134a.R134a_ph` の状態の指定（`p` と `h`）、二相域と飽和の関数の使い方と、`setState_pTX` の制限
  - 使える範囲の外で何が起きるか。MSL は黙って値を返すこと
  - 基準状態（`h` と `s` の零点）と、ほかの表との換算
  - `isentropicEnthalpy` が、ある条件でエントロピーのずれた状態を返したこと（手元の実行）

## R134a_ph の約束事

`Modelica.Media.R134a` に入っているのは `R134a_ph` の 1 つで、状態の変数は圧力 `p` と比エンタルピー `h` です（`ph_explicit = true`）。状態の記録には `p`・`h`・`d`・`T` が入ります [991]。使える範囲は温度 169.85〜455 K、圧力 389.56 Pa〜70 MPa と書かれています [991]。密度と温度は Tillner-Roth と Baehr（1994）の基礎状態方程式で計算すると書かれています [991]。この式は、170〜455 K、70 MPa までの式として報告されています（要旨のみ、[996]）。

実装は 2 つの部分に分かれます [991]。単相は `p` と `h` から密度と温度をニュートン法で求め、状態方程式に入れます。飽和線は状態方程式から作った 3 次スプラインで、`p` または `T` を引数にします。スプラインは三重点から臨界点までの二相域でだけ有効と書かれています。

使う関数は次のとおりです（`Medium` は上の名前の別名）。

```modelica
package Medium = Modelica.Media.R134a.R134a_ph;
Medium.SaturationProperties se = Medium.setSat_T(Te);                 // 飽和の状態（psat と Tsat）
Real hv = Medium.dewEnthalpy(se);                                      // 飽和蒸気のエンタルピー。bubbleEnthalpy は飽和液
Medium.ThermodynamicState st = Medium.setState_phX(pe, hv, fill(0, 0)); // 単相も二相も、p と h で指定する
Real T = Medium.temperature(st);                                       // 二相域では飽和温度
Real h2s = Medium.isentropicEnthalpy(pc, st);                          // 等エントロピー圧縮。下の節で注意
```

`X` は 1 成分なので `fill(0, 0)` です。`setState_pTX` は単相だけで、臨界圧力に 1000 Pa を足した値より低い圧力で、飽和温度の ±1 K 以内の `T` を入れると `assert` で止まります（`phaseBoundaryAssert`、[991] の 2583 行付近）。蒸発器の出口を飽和蒸気にするなら、`T` ではなく `dewEnthalpy` を `p` と一緒に `setState_phX` へ渡します。実行した記録では 1.0 bar・247.5 K（飽和温度 246.8 K の 0.7 K 上）と 5 bar・288 K（飽和温度の 1 K 以内）で止まり、`Fluid state is too close to the two-phase region` と出ました。

## 数値例（外の表との照合）

NIST の飽和表 [992] の 8 行（234〜374 K）の圧力を入れて、MSL の飽和温度とエンタルピーを比べました。差は MSL − NIST で、温度は K、エンタルピーは kJ/kg です。

| NIST の T [K] | 温度の差 | 飽和液 h の差 | 飽和蒸気 h の差 |
| --- | --- | --- | --- |
| 234.35 | -0.0034 | -0.0022 | +0.0014 |
| 273.01 | -0.0039 | -0.0033 | -0.0005 |
| 273.64 | +0.0003 | -0.0010 | -0.0007 |
| 313.10 | -0.0048 | -0.0026 | +0.0047 |
| 333.23 | -0.0043 | -0.0020 | -0.0001 |
| 353.13 | -0.0032 | -0.0040 | -0.0037 |
| 366.75 | +0.0009 | -0.0013 | -0.0009 |
| 374.05 | +0.0002 | +0.0144 | -0.0169 |

温度の差は最大 0.0048 K で、NIST の表示（0.01 K 刻み）の丸めの範囲です。エンタルピーの差は、臨界温度（374.21 K）に近い最後の行だけが 0.0169 kJ/kg と大きく、ほかは 0.005 以下です。エントロピーの差は最大 4.0e-05 kJ/(kg K) でした。8 行の範囲で、MSL の飽和線は NIST の表と合います。

スプラインの精度も見ました。61 点（-50〜100 ℃）で、スプラインの飽和エンタルピーと、その飽和密度を状態方程式へ入れ直したエンタルピーの差は、飽和液で最大 0.04 J/kg、飽和蒸気で最大 0.13 J/kg です。`saturationTemperature(saturationPressure(T))` の往復の差は 1.9e-06 K 以下でした。

## 範囲の端で何が起きるか

範囲の外の入力で、関数を呼びました。記録は `data/hvac-refcycle-omc/edges.csv` と `messages.txt` にあります。どの呼び出しも、警告も `assert` も出さず、値を返しました。

| 関数 | 入力 | 戻り値 |
| --- | --- | --- |
| saturationPressure(T) | T = 150 K | -109.5 Pa |
| saturationPressure(T) | T = 169.85 K | 389.6 Pa |
| saturationPressure(T) | T = 300 K | 7.028e+05 Pa |
| saturationPressure(T) | T = 374.2 K | 4.058e+06 Pa |
| saturationPressure(T) | T = 380 K | -1.265e+10 Pa |
| saturationTemperature(p) | p = 100 Pa | 160.197 K |
| saturationTemperature(p) | p = 4.1e+06 Pa | 465.973 K |
| saturationTemperature(p) | p = 5e+06 Pa | 1.10158e+06 K |
| temperature(setState_phX(p, h)) | p = 100000 Pa, h = 0 J/kg | 169.95 K |
| temperature(setState_phX(p, h)) | p = 100000 Pa, h = 1e+06 J/kg | 775.68 K |
| temperature(setState_phX(p, h)) | p = 100 Pa, h = 400000 J/kg | 265.36 K |
| specificEnthalpy(setState_pTX(p, T)) | p = 100000 Pa, T = 100 K | -27.0 kJ/kg |

臨界温度の上の `saturationPressure` は負の圧力を返し、臨界圧力の上の `saturationTemperature` は 465.973 K や 100 万 K を返します。`h = 0` の液は、反復が温度を三重点の温度に 0.1 K を足した値に止める処理（[991] の 1978 行）に当たり、169.95 K になります。範囲の外であることを、MSL は教えてくれません。呼ぶ側で、`T` と `p` が上の範囲に入るか見張ってください。

## isentropicEnthalpy のずれ

L1-5 の圧縮の出口を、MSL の `isentropicEnthalpy` で出すと、等エントロピーのはずの状態のエントロピーが元より 6.1 J/(kg K) 低く出ました。出口の状態の `specificEntropy` から、入口のエントロピーを引いた差で確かめています。

| 蒸発 [℃] | 出口のエントロピーの差 [J/(kg K)] | h2s の差 [kJ/kg] | COP（MSL） | COP（二分法） | COP の誤差 [%] |
| --- | --- | --- | --- | --- | --- |
| -20 | 0.00 | 0.00 | 3.064 | 3.064 | -0.0 |
| -12.5 | 0.00 | 0.00 | 3.752 | 3.752 | -0.0 |
| -10 | -6.08 | -1.94 | 4.274 | 4.029 | +6.1 |
| 0 | -6.10 | -1.93 | 5.938 | 5.494 | +8.1 |
| 5 | -6.11 | -1.93 | 7.172 | 6.547 | +9.5 |
| 7.5 | 0.00 | 0.00 | 7.197 | 7.197 | -0.0 |
| 10 | 0.00 | 0.00 | 7.957 | 7.957 | -0.0 |

凝縮 40 ℃の蒸発温度の掃引です。実行した 476 条件のうち 74 条件で、差が 0.5 J/(kg K) を超えました（最大 6.11）。そのとき `h2s` は最大 1.94 kJ/kg 低く、COP は最大 12.4 % 高く出ました。2.5 K 刻みの掃引では、-10〜5 ℃の点でずれ、-12.5 ℃と 7.5 ℃以上の点ではずれませんでした。帯の端は、この刻みより細かくは調べていません。

![MSL の isentropicEnthalpy と二分法の h2s の差。2.5 K 刻みの蒸発温度で -10〜5 ℃の点でだけ約 -1.9 kJ/kg](../../../data/hvac-refcycle/isentropic.svg)

原因のうち、確かめられたことを書きます。`isentropicEnthalpy` は `specificEnthalpy_psX` を呼び、それは `setState_psX` を通ります（手元の MSL 4.1.0 の `Media/package.mo` 4561 行と 5646 行）。その中の反復 `dtofpsOnePhase` は収束の判定に `abs(ds/s) <= dels` と `abs(dp/p) <= delp` を使います（[991] の 2075 行）。呼ぶ側が渡す `dels = 0.1`、`delp = 0.01`（366〜368 行）は、判定の式では**相対**の許容です。ところが同じ関数の入力の説明は「絶対」の許容と書いています（2001〜2002 行）。エントロピーの 10 %、圧力の 1 % で止まれます。同じ反復を `dels = delp = 1e-9` で直接呼ぶと、エントロピーの差は 1e-12 J/(kg K) 以下になり、`h2s` は二分法の値と記録の桁（12 桁）で一致しました。許容を厳しくすると消えるので、許容の緩さがずれの原因です。どの条件でずれるかは切り分けていません。`setState_phX` の反復は絶対の許容（1964 行）で、`setState_pTX` も絶対（2543 行）なので、ここで使った範囲ではそちらは正確です。

このページの数値は `isentropicEnthalpy` を使わず、`specificEntropy(setState_phX(pc, h))` が入口のエントロピーに等しくなる `h` を二分法で探した値です。MSL の別のバージョンや、1.27.2 の omc で同じずれが出るかは未実行です。

## 基準状態

エンタルピーとエントロピーは零点の取り方で値が変わります。CoolProp の文書は IIR（0 ℃の飽和液で `h` = 200 kJ/kg、`s` = 1 kJ/(kg K)）、ASHRAE（-40 ℃の飽和液で `h` = 0、`s` = 0）、NBP（1 気圧の飽和液で 0）の 3 つの基準を挙げています [993]。

MSL の飽和液は 0 ℃で `h` = 200.00 kJ/kg、`s` = 1000.0 J/(kg K) でした。IIR と同じ値です。-40 ℃では `h` = 148.14 kJ/kg、`s` = 795.6 J/(kg K) でした。ASHRAE の基準の表と比べるなら、MSL の値からこの 2 つを引きます（算術で、ASHRAE の表の値との照合は未実行です）。`R134aData` に `ReferenceStates` という記録（`h0 = 1.0`、`s0 = 1.0`）がありますが、ファイルの中で使われている所は見つかりませんでした（9323 行）。

## 実行の区分

関数の実行は omc v1.28.0-dev.beta.2（手元）で、模型 `RefCycleProbe`（`src/Modelica/hvac-experiments/refcycle/`）をコンパイルして行いました（1.27.2 では未実行）。omc のスクリプトから関数を直接呼ぶと、気相の `setState_pTX(1e5, 300 K)` が `exponent must be an Integer when the base is negative` で止まりました。同じ呼び出しはコンパイルした模型の中では通ります。関数の確かめは小さな模型に包んで行ってください。

## よくある誤り

- 範囲の外の値を、エラーが無いので正しいと読む: 380 K の飽和圧力が -1.265e+10 Pa でも、止まりません。確認: 入力が範囲の中か。
- `setState_pTX` で二相域や飽和の近くを指定する: 止まります。確認: `p` と `h` で指定したか。
- MSL の `isentropicEnthalpy` を、出口のエントロピーを確かめずに使う: 条件により 6 J/(kg K) ずれました。確認: 出口の `specificEntropy` と入口の差。
- 基準の違う表の `h` を混ぜる: IIR と ASHRAE では 148.14 kJ/kg ずれます。確認: 0 ℃の飽和液が 200 kJ/kg か。

## もっと深く

- 前のページ: [L1-5 冷凍サイクルと p-h 線図](l1-5-refrigeration-cycle.md)、[L2-8 冷凍サイクルの損失](l2-8-cycle-losses.md)
- 冷媒の物性ライブラリ（CoolProp など）や、サイクルを部品で組む例: 15 章の VCLib の記述。ここでは実行していません。

## 出典

- 確認日: 2026-12-25。omc v1.28.0-dev.beta.2（手元）で実行。1.27.2 では未実行。
- [991] [Modelica Standard Library v4.1.0: `Media/R134a.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/R134a.mo)（確認日 2026-12-25。範囲・関数・反復の収束判定・`phaseBoundaryAssert`・`ReferenceStates`。本文を取得し、手元の MSL 4.1.0 と同じファイルであることを確かめた）。
- [992] [NIST Chemistry WebBook, Thermophysical Properties of Fluid Systems: R134a の飽和表](https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C811972&Type=SatT&Digits=5&THigh=313.15&TLow=273.15&TInc=40&RefState=IIR&TUnit=K&PUnit=MPa&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm)（確認日 2026-12-25。温度・圧力・飽和液と蒸気のエンタルピーとエントロピーの 8 行を読んだ。温度の指定は効かず、圧力刻みの既定の表が返った。基準は表の値から 0 ℃の飽和液が約 200 kJ/kg と読めたが、表の本文に基準の記述は見つからなかった）。
- [993] [CoolProp: High-Level API（Reference States の節）](http://www.coolprop.org/coolprop/HighLevelAPI.html)（確認日 2026-12-25。IIR・ASHRAE・NBP の基準状態の定義を読んだ）。
- [996] [Tillner-Roth and Baehr (1994), J. Phys. Chem. Ref. Data 23, 657–729](https://doi.org/10.1063/1.555958)（確認日 2026-12-25。書誌と要旨を Crossref の記録で確かめた。170〜455 K、70 MPa までの基礎式。本文は未取得）。
- 【未確認】MSL の基礎式と NIST の表が同じ式から作られたか。ASHRAE 基準の表との照合。MSL の別バージョン・omc 1.27.2 での `isentropicEnthalpy` のずれ。ずれる条件。
