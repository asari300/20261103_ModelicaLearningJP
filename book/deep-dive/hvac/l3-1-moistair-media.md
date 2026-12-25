# L3-1 MSL の湿り空気 Media

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-1 湿り空気の状態量](l1-1-psychrometrics.md)、[09 流体と媒体](../../chapters/09-fluid-media.md)（`Medium` を差し替える形。水は一定物性）
- 読む時間: 約 35 分
- ここで分かること:
  - `Modelica.Media.Air.MoistAir` の `X` は湿り空気 1 kg あたりの質量分率で、空調の絶対湿度 `x`（乾き空気 1 kg あたり）と基準が違うこと。換算と、取り違えたときの大きさ
  - `setState_pTX`・`relativeHumidity`・`specificEnthalpy` などの関数の使い方と、引数と戻り値の基準
  - 手元の omc で回した値が、L1-1 の Python と、どの量でどれだけ合い、合わない量は何が原因か

## MoistAir の約束事

`MoistAir` は、成分が水（`Water = 1`）と空気（`Air = 2`）の 2 つで、組成の独立な変数は水の質量分率 `Xi[1]` の 1 つだけです（`reducedX = true`、`nX = 2`・`nXi = 1`）。状態の変数は温度・圧力・`Xi` で、理想気体の式を使い、温度は 190〜647 K の範囲です [937]。

ソースの注釈に基準が書かれています。大文字の `X` は湿り空気の質量あたりの絶対湿度、小文字の `x` は乾き空気の質量あたりの絶対湿度です [937]。`BaseProperties` の `x_water` は `Xi[1]/(1 - Xi[1])`、つまり乾き空気基準の量です。比エンタルピー `h` は湿り空気 1 kg あたり（J/kg）で、乾き空気 1 kg あたりの値にするには `(1 - X)` で割ります。

使う関数は次のとおりです。

- `massFraction_pTphi(p, T, phi)`: 相対湿度から `X`（湿り空気基準）を返す。
- `setState_pTX(p, T, X)`: 状態を作る。`X` は長さ 2 でも、水だけの長さ 1 でもよい（長さ 1 なら残りを `1 - sum(X)` で補う）。
- `relativeHumidity(state)`: 相対湿度。ソースでは 0〜1 に頭打ちされる（読んだだけで、実行していない）。
- `xsaturation(state)`・`Xsaturation(state)`: 飽和の `x`（乾き空気基準）と `X`（湿り空気基準）。
- `saturationPressure(T)`・`saturationTemperature(p_v)`: 飽和水蒸気圧と、その逆（数値反転。既定の探索範囲は 190〜647 K）。露点は `saturationTemperature(φ p_ws(T))` で出ます。
- `specificEnthalpy(state)`・`density(state)`・`specificHeatCapacityCp(state)`: 湿り空気 1 kg あたり。

このファイルに、湿球温度を返す関数は見当たりません（関数名を調べた範囲）。湿球温度は L1-1 のように、`h` の式から自分で解きます。

## 小さな自作モデルで実行する

温度を `time` で掃引する小さなモデルで、関数を呼びました。モデルは [`PsychroProbe.mo`](../../../src/Modelica/hvac-experiments/psychro/PsychroProbe.mo) に 5 つあります（温度の掃引、相対湿度の掃引、圧力の掃引、`BaseProperties` の 1 点、`X` の取り違えの実験）。抜粋です。

```modelica
model SweepT
  package Medium = Modelica.Media.Air.MoistAir;
  parameter Real phi_set = 0.5;
  parameter Real p = 101325;
  Real T = 263.15 + time;
  Real X_w;  Real phi_back;  Real h_dry;  Real T_dew;
  Medium.ThermodynamicState st;
equation
  X_w = Medium.massFraction_pTphi(p, T, phi_set);
  st = Medium.setState_pTX(p, T, {X_w});
  phi_back = Medium.relativeHumidity(st);
  h_dry = Medium.specificEnthalpy(st)/(1 - X_w);
  T_dew = Medium.saturationTemperature(phi_set*Medium.saturationPressure(T));
end SweepT;
```

実行した環境は、omc v1.28.0-dev.beta.2（手元。教材と CI の固定は 1.27.2 で、**1.27.2 では未実行**）、MSL 4.1.0、2026-12-25 です。どのモデルも初期化・シミュレーションとも成功しました（警告 0 件。記録は `data/hvac-psychro-omc/messages.txt`）。この結果を 1.27.2 のふるまいとして読まないでください。CI の openmodelica ジョブには、まだ足していません。

## Python との照合

61 点（-10〜50 ℃、相対湿度 50 %、101325 Pa）で、omc の値と L1-1 の Python の値を比べました。最大差は次のとおりです。

| 量 | 単位 | 最大差 | 相対 | その温度 [℃] |
| --- | --- | --- | --- | --- |
| psat | Pa | 4.63e-08 | 3.7e-12 | 50 |
| X_w | kg/kg | 4.73e-14 | 1.8e-12 | 43 |
| x_dry | kg/kg(DA) | 4.86e-14 | 2.0e-12 | 41 |
| phi_back | - | 0.00e+00 | 0.0e+00 | -10 |
| rho | kg/m3 | 4.98e-12 | 4.2e-12 | 25 |
| x_sat | kg/kg(DA) | 4.76e-14 | 1.2e-12 | 37 |
| T_dew | K | 4.86e-10 | 1.8e-12 | 4 |
| h_dry | J/kg(DA) | 56.7 | 0.052 % | 42 |

飽和水蒸気圧・湿度比・密度・露点は、相対で 1e-11 以下で一致しました（Python が同じ式を書き写したため当然の一致で、MSL の式が正しいことの確認ではありません）。**一致しないのはエンタルピーだけ**で、最大差は 56.7 J/kg(DA)（0.052 %）です。

エンタルピーの差は 2 つの部分の和に分かれます。乾き空気の項（omc の `enthalpyOfNonCondensingGas` − 1006 t）と、水蒸気の項（`x ×` omc の `enthalpyOfCondensingGas` − (2501000 + 1860 t)）です。61 点すべてで、和は差と 1e-3 J/kg 以内に一致しました。

| t [℃] | omc [J/kg(DA)] | Python | 差 | 乾き空気の項 | 水蒸気の項 |
| --- | --- | --- | --- | --- | --- |
| -10 | -8053.1 | -8077.3 | 24.2 | 24.2 | -0.0 |
| 0 | 4705.4 | 4705.6 | -0.2 | -0.1 | -0.1 |
| 10 | 19593.6 | 19615.0 | -21.4 | -21.2 | -0.2 |
| 20 | 38516.9 | 38555.4 | -38.5 | -38.4 | -0.2 |
| 30 | 64169.1 | 64219.9 | -50.8 | -51.1 | 0.3 |
| 40 | 100765.4 | 100822.0 | -56.5 | -58.6 | 2.1 |
| 50 | 154973.7 | 155026.5 | -52.8 | -60.4 | 7.6 |

![omc と Python のエンタルピーの差と、その 2 つの部分。差の主な部分が乾き空気の項で、温度とともに大きくなる](../../../data/hvac-psychro/omc_enthalpy.svg)

差の主な部分は乾き空気の項です。MSL の乾き空気の比熱は温度で変わります。手元の MSL 4.1.0+maint.om の係数（`SingleGasesData.mo` の `Air`）から計算すると、0 ℃ で 1003.7、50 ℃ で 1006.1 J/(kg K) で、0〜30 ℃ の平均が 1004.3 です。Python の定数 1006 はこの平均より 1.7 大きく、50 ℃ 付近の値に近いので、0 ℃ から積み上げた差が高温ほど大きくなります。水蒸気側の差は小さく、50 ℃ でも 7.6 J/kg です。つまり差の主な原因は、**Python が乾き空気の比熱を定数 1006 で置いたこと**です（50 ℃ では水蒸気の項が逆向きに 7.6 を戻します）。係数から差を作り直すと、上の 2 つの項は 0.06 J/kg 以内で再現できました（記録は `data/hvac-bodies-audit-2026-12/`）。

## X と x の取り違え

| T [℃] | φ [%] | x [g/kg(DA)] | X [g/kg] | X/x − 1 [%] |
| --- | --- | --- | --- | --- |
| 26 | 50 | 10.50 | 10.39 | -1.0 |
| 35 | 50 | 17.77 | 17.46 | -1.7 |
| 40 | 80 | 38.51 | 37.08 | -3.7 |

`X` は湿り空気基準なので、`x` より小さく（`X = x/(1+x)`）、湿度が高いほど差が開きます。`setState_pTX` の `X` に `x` をそのまま入れると、相対湿度が違います。26 ℃・50 % の `x`（0.0104983）を入れた実行では `relativeHumidity` が 50.52 % で、`x/(1+x)` を入れると 50.00 % でした（`WrongX` モデルの実行結果）。

`BaseProperties` の 1 点（26 ℃、50 %）では、`Xi[1]` が 0.01039、`x_water` が 0.01050 で、密度は 1.1726 kg/m3、`h` は 52.32 kJ/kg（湿り空気 1 kg あたり）、モル質量は 28.78 g/mol でした。`x_water` は L1-1 の Python の `x` と 1e-9 以内で一致します。

## 数値例（この教材で実行したもの）

```bash
.venv/bin/python src/Modelica/hvac-experiments/psychro/refresh_psychro_omc.py   # omc が要る（手元の 1.28.0-dev.beta.2）
python3 src/Python/figures/fig_hvac_psychro.py                                  # 記録の CSV から照合と図。omc は要らない
python3 -m unittest tests/test_hvac_psychro.py
```

omc を呼ぶのは 1 本目だけです。記録は [`data/hvac-psychro-omc/`](../../../data/hvac-psychro-omc/provenance.json)、照合の結果は [`data/hvac-psychro/omc_vs_python.csv`](../../../data/hvac-psychro/omc_vs_python.csv) と `h_attribution.csv` です。区分は次のとおりです。omc の関数は「実行した（手元、omc 1.28.0-dev.beta.2、MSL 4.1.0）」、`relativeHumidity` の頭打ちは「ソースを読んだだけ」、CI の 1.27.2 は「未実行」です。ここまでの `Medium` は関数と `BaseProperties` の使い方で、`Medium` を流体モデルへ差した配管や空調機は組んでいません（未実行）。

## よくある誤り

- `X` を乾き空気基準の `x` と読む（逆も）: 26 ℃・50 % で 1.0 %、40 ℃・80 % で 3.7 % ずれます。確認: `x_water` と `X/(1-X)` が一致するか、単位に DA を書いたか。
- `specificEnthalpy` を乾き空気 1 kg あたりと読む: 湿り空気 1 kg あたりです。26 ℃・50 % で 52.32 kJ/kg（湿り空気）と 52.92 kJ/kg（乾き空気、L1-1）で、約 1 % 違います。確認: `(1 - X)` で割ったか。
- `relativeHumidity` が 1 以下に収まることを、飽和していない証拠と読む: 頭打ちされるので、過飽和でも 1 です（ソースを読んだだけ）。確認: `X` と `Xsaturation(state)` を比べます。
- Python と合わないエンタルピーを MSL の誤りと決める: 上の 2 つの項に分けると、差は比熱の置き方でした。確認: 成分ごと（乾き空気・水蒸気）に分けて比べます。

## もっと深く

- 前のページ: [L2-1 湿り空気の物性式](l2-1-moist-air-formulas.md)（式の差と、圧力の影響）
- 空調機・VAV の組立（`Medium` を流体モデルへ差す）: [L3-7 空調機と VAV の組立](l3-7-ahu-vav-assembly.md)
- 冷媒の物性（R134a）: [L3-4 冷媒の物性と R134a](l3-4-r134a-media.md)

## 出典

- 確認日: 2026-12-25。omc v1.28.0-dev.beta.2（手元）で実行。1.27.2 では未実行。
- [937] [Modelica Standard Library v4.1.0: `Media/Air/MoistAir.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/Air/MoistAir.mo)（確認日 2026-12-25。`Water = 1`・`Air = 2`、`reducedX = true`、190〜647 K、`BaseProperties` の注釈（大文字 `X` は湿り空気基準、小文字 `x` は乾き空気基準）、`setState_pTX`・`relativeHumidity_pTX`（`max(0, min(1, ...))`）・`saturationTemperature` の定義。本文を取得し、手元の MSL 4.1.0 と同じファイルであることを確かめた）。
- 【未確認】omc 1.27.2 での同じ実行（CI にまだ足していない）。MSL の比熱の多項式の係数の元の文献。`Medium` を流体モデルへ差した場合の挙動。
