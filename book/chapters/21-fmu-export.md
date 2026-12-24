# 21 ModelicaからFMUを書き出す：ThermalPlantの陽Eulerと刻みの誤差

## 学習目標・前提・時間

- Modelica から書き出した FMU の中身と、ソルバが FMU の中か外かを説明できる。
- ThermalPlant の陽 Euler と解析解の差を手計算し、刻みとの関係を数値で言える。
- CI が記録した FMU の値と Python の値を、区分を分けて比べられる。

前提は [05](05-numerics.md) の陽 Euler と 1 次の収束、[08](08-basic-models.md) の熱容量。時間は 50 分。実設備には接続しない。

## 原理

FMU は zip で、ルートに `modelDescription.xml`、`binaries/<プラットフォーム>/` に共有ライブラリを置く [131]。xml は変数の名前・単位・役割（`input`・`output`・`parameter`）と、`CoSimulation` 要素の `modelIdentifier` などを宣言する [132]。使う側は xml を読み、変数を名前で引く。

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| C | 熱容量 | J/K |
| G | 熱コンダクタンス | W/K |
| TEnv | 外気温（入力） | K |
| Q | 加熱（入力） | W |
| T | 室温（状態、出力） | K |
| dt | 通信刻み（`doStep` の `h`） | s |

## ソルバの置き場所

| | Model Exchange | Co-Simulation |
| --- | --- | --- |
| 積分する側 | 使う側 | FMU の中 |
| 使う側が呼ぶもの | 導関数 | `fmi2DoStep(t, h)` |
| この章 | 扱わない | ThermalPlant（`fmuType="cs"`） |

Model Exchange は微分方程式を渡し、積分は使う側が行う。Co-Simulation は FMU が自分のソルバを持ち、使う側は `t + h` まで進める [130][62]。OpenModelica は `buildModelFMU(ThermalPlant, version="2.0", fmuType="cs")` で書き出す。積分法は Forward Euler か CVODE で、前者は `fmi2DoStep` の中で通信刻みの Euler 刻みを 1 回行う [133]。手元の omc 1.27.2 の xml は、`Q`・`TEnv` が `input`、`T` が `output`、`C`・`G`・`T0` が `parameter` だった。

## 式の導出と単位の確認

1. `C*der(T) = G*(TEnv - T) + Q`。各項は J/K × K/s、W/K × K、W で、すべて W。
2. 一定入力の定常点は `T_eq = TEnv + Q/G`、時定数は `tau = C/G`。解析解は `T(t) = T_eq + (T0 - T_eq) exp(-t/tau)`。
3. 陽 Euler は `T_next = T + (dt/tau)(T_eq - T)`。n 刻み後は `T_eq + (T0 - T_eq)(1 - dt/tau)^n`。
4. t = tau では `(1 - dt/tau)^(tau/dt)` が `exp(-1)` より小さい。差の主要項は `|T_eq - T0| dt / (2 e tau)` で、05 章の RC の `dt/(2e)` と同じ形。

## 数値例 1: 刻み 10 s の最初の 1 刻みと、最大差

CI の条件（`src/Modelica/verify_results.py` の `FMU_CASE`）は、C = 1000 J/K、G = 10 W/K、TEnv = 293.15 K、Q = 500 W、T0 = 293.15 K。`T_eq = 343.15 K`、`tau = 100 s`。

dt = 10 s の最初の 1 刻みは、Euler が `293.15 + 10 × 500 / 1000 = 298.15 K`、解析解が `343.15 - 50 exp(-0.1) = 297.9081 K`。Euler が 0.2419 K 先に進む。600 s まで続けると、差は t = 100 s（= tau）で最大 0.96005 K で、その後は縮む。1 次の見積もりは 0.9197 K。

## 数値例 2: 刻みを細かくしたときの誤差

dt = 1 s の最大差は 0.092355 K（t = 100 s）で、dt = 10 s の 10.4 分の 1。

| dt s | 最大差 K | 1 次の見積もり K |
| --- | --- | --- |
| 10 | 0.96005 | 0.9197 |
| 5 | 0.46968 | 0.4598 |
| 2 | 0.1855 | 0.1839 |
| 1 | 0.092355 | 0.09197 |
| 0.5 | 0.046081 | 0.04598 |

dt = 10 s から 5 s への次数は 1.03 で、1 次の方法。誤差 0.1 K 以内の最大の刻みは約 1.08 s。

## 構成図

```mermaid
flowchart LR
  MO["ThermalPlant.mo: C*der(T)=G*(TEnv-T)+Q"] -->|"omc buildModelFMU(cs)"| FMU["ThermalPlant.fmu: modelDescription.xml と ThermalPlant.so（Euler 刻み h）"]
  M["使う側（FMPy など）: 時計を持つ"] -->|"setReal TEnv, Q と doStep(t, h)"| FMU
  FMU -->|"getReal T"| M
```

時間を進めるのは使う側の `doStep(t, h)` だけで、刻み h の中の積分は FMU の中の Euler の 1 刻みである。

## 実行

```bash
python3 src/Python/figures/fig_thermal_plant_euler.py
D=$(mktemp -d) && cp src/Modelica/ThermalPlant/* "$D" && cd "$D" && omc export.mos
```

1 本目は CSV 2 本と図 2 枚を作る（FMU は動かさない）。2 本目は一時フォルダで FMU に書き出す（`omc` が要る）。CI は `src/Modelica/verify.mos` で書き出し、`verify_results.py` が FMPy で照合する。

## 期待結果と図の読み方

![ThermalPlant の陽 Euler と解析解の差。刻み 10 s は t = 100 s で 0.96 K、刻み 1 s は 0.0924 K。破線は CI の記録](../../data/thermal-plant-euler/error_vs_time.svg)

縦軸は Euler − 解析解（K）。差は常に正で、t = 100 s の山の高さが刻みに比例する。破線は CI の記録で、頂点に重なる。

![陽 Euler の最大差と刻み。ほぼ直線で、1 次の見積もりに近く、CI の 2 点が乗る](../../data/thermal-plant-euler/error_vs_dt.svg)

| 値 | 刻み 10 s | 刻み 1 s | 区分 |
| --- | --- | --- | --- |
| FMU と解析解の最大差 | 0.96 K | 0.0924 K | CI で実行（OpenModelica 1.27.2、run 42459071712） |
| Python の Euler と解析解の最大差 | 0.96005 K | 0.092355 K | 手元で実行（Python。この章の図のモジュール） |
| FMU と Euler の漸化式の最大差 | 5.68e-14 K | 5.68e-14 K | CI で実行（同じ run） |
| 手元で書き出した FMU（omc 1.27.2、FMPy 0.3.26）の最大差 | 0.96 K | 0.0924 K | 手元で実行（2026-12-02。再現の確認で、根拠は CI） |

CI の印字（3 桁）では Python の値との差は 0。0.96 と 0.96005 の差 0.00005 K、0.0924 と 0.092355 の差 0.000045 K は表示の丸めで、印字されない桁を含めた差の上限は 5.68e-14 K。

## 積分法を替える（CVODE）と、版による既定

`--fmiFlags=s:cvode` で書き出した FMU は刻み 10 s で解析解との最大差が 5.79e-4 K だった（S014、run 42459651986、CI で実行）。許容誤差は書き出し時の 1e-6 で決まり、`relative_tolerance` で変わらなかった（手元、2026-12-16、掘り下げ L3-5）。

既定は版で変わる。手引きは v1.26.0 と 1.27 系で Forward Euler、開発版で CVODE を既定と書く [133][350][134]。CI の 1.27.2 も Euler。

## よくある誤りと切り分け

- 0.96 K の差を FMU の故障と見る: 刻み 10 s の Euler の誤差。確認: 刻み 1 s で 0.0924 K に下がるか。
- 入力を与えずに室温が合わない: `TEnv`・`Q` の `start` は 0.0 で、`.mo` の既定 293.15 K は入らない（手元の xml）。確認: 毎刻み前に `setReal`。
- 初期温度が合わない: 状態 `T` の start は設定できず `T0` を使う（S016）。確認: [ThermalPlant](../../src/Modelica/ThermalPlant/ThermalPlant.mo)。
- C 製の熱 FMU と取り違える: C 製は保持入力に厳密な指数の更新で、T_eq = 305 K の 100 s 後は 300.64 K（記録 300.6406286221184 K、[検証記録](../../doc/reports/thermal-closed-loop-validation.md)）。ThermalPlant は Euler。[手順](../../src/C/thermal-fmu/README.md)。

## 演習

[演習 21](../exercises/21-fmu-export.md) の 6 問と発展 1 問。図解は [ch21-fmu-export-solver.html](../figures/explainers/ch21-fmu-export-solver.html)。スライド・対話のノートは `src/marimo/ch21_fmu_export_solver.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- Co-Simulation の FMU はソルバを中に持ち、使う側は `doStep(t, h)` で時間を進める。
- OpenModelica 1.27.2 の既定は通信刻みの陽 Euler で、最大差は刻みに比例する（10 s で 0.96 K、1 s で 0.0924 K）。CI の値は漸化式と 5.68e-14 K で一致する。
- CVODE にすると 5.79e-4 K。既定は版で変わる。

次は [22](22-python-fmu.md)。

## 制約と出典

- 確認日: 2026-12-02。FMU の値は CI の記録（S012・S014、[STATUS.md](../../doc/reports/STATUS.md)）と手元の再現。
- 範囲: 一定入力、600 s。入力を切り替える閉ループは [32](32-integration.md)。
- 【未確認】: T の `nominal`。
- [130] FMI 2.0.5 概要。<https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/1___overview.adoc>（確認日 2026-12-03、本文を取得）。
- [131] FMI 2.0.5 FMU の配布。<https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_3_fmu_distribution.adoc>（同上）。
- [132] FMI 2.0.5 CS のスキーマ。<https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_3_co-simulation_schema.adoc>（同上）。
- [133] OpenModelica 手引き v1.26.0（FMI）。<https://openmodelica.org/doc/OpenModelicaUsersGuide/v1.26.0/fmitlm.html>（要旨のみ）。
- [134] OpenModelica 手引き（開発版、FMI）。<https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/fmitlm.html>（同上）。
- [350] OpenModelica 手引き 1.27。<https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/fmitlm.html>（2026-12-16、本文）。
- [62] FMI 2.0.5 Co-Simulation API（`fmi2DoStep`）。書誌は `book/references.md`。

[//]: # (chapter-type: v2)
