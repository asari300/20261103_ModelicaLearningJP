# OpenModelica の挙動に関する【未確認】を、手元の実行で解く（S116、2026-12-10）

所有者の判断（2026-12-09、`doc/plan/book.md` 8 節の判断 1、S112）「手元の実行結果を根拠にしてよい」に従い、S115 が「仕様に答えが無く、ツールの挙動」として残した【未確認】（`claim-verification-2026-12-09.md` 6 節）と、S112 が残した 2 件を、手元の `omc` で実際に実行して確かめた。推測で実行結果を補っていない。

## 0. 条件

| 項目 | 内容 |
| --- | --- |
| 実行日 | 2026-12-10 |
| omc | OpenModelica 1.27.2（`getVersion()` の印字）。WSL2 の手元（CI ではない） |
| MSL | 4.1.0 だけを読んだ（`loadModel(Modelica, {"4.1.0"})`。項目 4 の B だけは意図して 4.0.0+maint.om を読んだ） |
| 実行場所 | リポジトリの根（worktree）から `omc <ファイル>.mos`。出力は `data/cache/omc-behaviour/`（`.gitignore` 済み、コミットしない） |
| 置いたもの | `src/Modelica/omc-behaviour/`（`OmcBehaviour.mo` の実験用 model、`*.mos` 6 本、`room_diff.py`）。教材の `package.mo` と `verify.mos` は変えていない |
| CI の記録 | 直近の成功 run 48304977822（`main`、S115 のマージ、2026-12-09、`openmodelica` ジョブ 148306860228）。`gh run view 48304977822 --job 148306860228 --log` で読んだ |
| 伏せ字 | omc の出力にあるホームのパスは `~` に、CI の runner のパスは `<runner>` に直して引いた |

結果の一覧（結論は各節）:

| 項目 | 結論 |
| --- | --- |
| 1. 演習 03 の問 4（初期条件が 1 つ足りない） | 解けた |
| 2. 04 章の 23 と 12 の式の 1 本ずつの対応 | 解けた |
| 3. 05 章の既定の積分法と許容誤差 | 解けた（絶対許容誤差の値だけ印字が無く【未確認】） |
| 4. 07 章の MSL 4.0.0 を読み込んだときのふるまい | 解けた（`Examples` の中身は対象外のまま） |
| 5. `RoomControl` の差 0.0122 K の原因 | 解けた（許容誤差。表は 5 節） |
| 6. `FluidCircuit` の checkModel 72 と 72 | 解けた（CI のログと一致） |

## 1. 演習 03 の問 4: 初期条件が 1 つ足りないとき

実行: `omc src/Modelica/omc-behaviour/initial_condition.mos` と `initial_condition_d.mos`。`OmcBehaviour.mo` の 3 つの model は、`SpringMass` から次のように 1 か所だけ変えた。

| model | 変更 | 状態 | `fixed=true` |
| --- | --- | --- | --- |
| `SpringMassXNotFixed` | x の `fixed=true` を外す（`start=1` は残す）。演習の問 4 そのもの | x・v | v だけ（1 つ） |
| `SpringMassNoneFixed` | x・v の両方から外す（`start` は残す） | x・v | 0 |
| `SpringMassXNoStart` | x から `fixed=true` と `start` を外す | x・v | v だけ |

結果（3 つとも `checkModel` と `simulate` は成功し、`simulate` は `The initialization finished successfully without homotopy method.`、`The simulation finished successfully.`）:

- `checkModel` の印字は 3 つとも `has 2 equation(s) and 2 variable(s).`。式と変数の数は初期条件を数えないので、足りなくても通る。
- `simulate` の後の `getErrorString()` に、3 つとも次の警告が 1 本出る。

```text
Warning: The initial conditions are not fully specified. For more information set -d=initialization. In OMEdit Tools->Options->Simulation->Show additional information from the initialization process, in OMNotebook call setCommandLineOptions("-d=initialization").
```

- 結果の CSV の 0 秒の行（`time, v, x, der(v), der(x)`）: `SpringMassXNotFixed` は `0,0,1,-1,0`（x(0) = 1 は `start` の値）、`SpringMassNoneFixed` も `0,0,1,-1,0`、`SpringMassXNoStart` は `0,0,0,-0,0`（`start` が無ければ x(0) = 0）。
- 警告が案内する `-d=initialization` を付けて同じ 3 つを実行（`initial_condition_d.mos`）すると、警告は次の形になる。

```text
Warning: Assuming fixed start value for the following 1 variables:
         x:VARIABLE(start = 1.0 unit = "m" fixed = true )  type: Real
```

  `SpringMassNoneFixed` は「2 variables」で x と v を並べ、`SpringMassXNoStart` は x の行に `start` が無い（`x:VARIABLE(unit = "m" fixed = true )`）。

結論: OpenModelica 1.27.2 は、`fixed=true` が足りない状態に **警告を出し、`start` の値（無ければ 0）を fixed とみなして進む**。実行は止まらない。これは仕様 8.6 が許す扱い（診断つきで fixed でない `start` を fixed とみなしてよい）と合う。方程式が初期条件を決めたのではなく、ツールが補ったので、「条件を満たしたことにはならない」という演習の評価基準は変えない。警告の文は既定では「fully specified でない」とだけ言い、どの変数かは `-d=initialization` で出る。

## 2. 04 章: 23 と 12 の式が表と 1 本ずつ対応するか

実行: `omc src/Modelica/omc-behaviour/flatten.mos`（`instantiateModel` で flatten した model を印字）。印字の `equation` 節を 1 本ずつ数えて 04 章の表と突き合わせた。

`RCComponents`（式 23、変数 23）:

| 部品・接続 | flatten の式 | 本数 | 表の本数 |
| --- | --- | --- | --- |
| connect（電位の等号） | `source.p.v = resistor.p.v`、`resistor.n.v = capacitor.p.v`、`source.n.v = ground.p.v`、`source.n.v = capacitor.n.v` | 4 | 接続集合 2・2・3 の電位 1+1+2 |
| connect（電流の和） | `resistor.p.i + source.p.i = 0`、`capacitor.p.i + resistor.n.i = 0`、`ground.p.i + capacitor.n.i + source.n.i = 0` | 3 | 1+1+1 |
| source | `v = V`、`0 = p.i + n.i`、`i = p.i`、`v = p.v - n.v` | 4 | 4 |
| resistor | `R_actual = R*(1 + alpha*(T_heatPort - T_ref))`、`v = R_actual*i`、`LossPower = v*i`、`T_heatPort = T`、`0 = p.i + n.i`、`i = p.i`、`v = p.v - n.v` | 7 | 7 |
| capacitor | `i = C*der(v)`、`0 = p.i + n.i`、`i = p.i`、`v = p.v - n.v` | 4 | 4 |
| ground | `p.v = 0` | 1 | 1 |
| 合計 | | 23 | 16 + 7 = 23 |

`resistor` には `assert(... >= 2.22e-16, "Temperature outside scope of model!")` も出るが、これは式に数えない（checkModel の 23 にも入らない）。変数は source 6（`v`・`p.v`・`p.i`・`n.v`・`n.i`・`i`）、resistor 9（上の 6 に `LossPower`・`T_heatPort`・`R_actual`）、capacitor 6、ground 2 の 23 で、表と同じ。パラメータ（`source.V`・`resistor.R`・`T_ref`・`alpha`・`T`・`capacitor.C`）は変数に数えない。

`HeatCapacityComponents`（式 12、変数 12）:

| 部品・接続 | flatten の式 | 本数 | 表の本数 |
| --- | --- | --- | --- |
| connect（温度の等号） | `ambient.port.T = conductor.port_a.T`、`conductor.port_b.T = capacity.port.T` | 2 | 2 |
| connect（熱流の和） | `conductor.port_a.Q_flow + ambient.port.Q_flow = 0`、`capacity.port.Q_flow + conductor.port_b.Q_flow = 0` | 2 | 2 |
| ambient | `port.T = T` | 1 | 1 |
| conductor | `Q_flow = G*dT`、`dT = port_a.T - port_b.T`、`port_a.Q_flow = Q_flow`、`port_b.Q_flow = -Q_flow` | 4 | 4（Element1D の 3 本と `Q_flow = G*dT`） |
| capacity | `T = port.T`、`der_T = der(T)`、`C*der(T) = port.Q_flow` | 3 | 3 |
| 合計 | | 12 | 8 + 4 = 12 |

変数は ambient 2（`port.T`・`port.Q_flow`）、conductor 6、capacity 4（`T`・`der_T`・`port.T`・`port.Q_flow`）の 12。

結論: 表の部品ごとの式の中身（04 章の 2 つの表の「式の中身」の列）は、omc の flatten の式と **1 本ずつ対応した**（式の数、変数の数も一致）。残る【未確認】は「階層をまたぐ接続の符号の実例」だけで、これは今回の対象外。

## 3. 05 章: 既定の積分法と許容誤差

実行: `omc src/Modelica/omc-behaviour/solver_defaults.mos`。

手元（1.27.2）:

- `getSimulationOptions(ModelicaLearningJP.RC)` は `(0.0, 5.0, 1e-6, 500, 0.01)`（startTime、stopTime、tolerance、numberOfIntervals、interval）。`experiment` 注釈の無い model（`OmcBehaviour.NoExperiment`）は `(0.0, 1.0, 1e-6, 500, 0.002)`。つまり `StopTime` 以外の既定は tolerance 1e-6、500 区間。
- `method` を指定しない `simulate(ModelicaLearningJP.RC, stopTime=5, ...)` が返した `simulationOptions` は `startTime = 0.0, stopTime = 5.0, numberOfIntervals = 500, tolerance = 1e-6, method = 'dassl', ...`。実行体に `-lv=LOG_SOLVER` を付けると `recognized solver: dassl`、`The relative tolerance is 1e-06.`（続く絶対許容誤差の列は印字が空で、値は読めなかった）、`maximum integration order 5`、`use equidistant time grid YES`。
- `method="auto"` は 1.27.2 では動かない: `unrecognized option -s auto`、続く選択肢の一覧で `dassl [dassl (default) - BDF method - implicit (dense solver), variable step size control, adaptive order 1-5, event location]`。一覧は dassl・ida・cvode・gbode・euler・rungekutta・symSolver・symSolverSsc・qss・optimization。

CI の記録（run 48304977822、`openmodelica` ジョブ。`verify.mos` は `method` も `tolerance` も指定しない）:

```text
simulationOptions = "startTime = 0.0, stopTime = 5.0, numberOfIntervals = 500, tolerance = 1e-6, method = 'dassl', fileNamePrefix = 'RC', options = '', outputFormat = 'csv', variableFilter = '.*', cflags = '', simflags = ''",
```

8 つの model（RC・SpringMass・HeatCapacity・RoomControl・FluidCircuit・RCComponents・SpringMassComponents・HeatCapacityComponents）すべてで `tolerance = 1e-6, method = 'dassl'`、区間は 500。

結論: CI の RC が 2.72e-6 V の最大差を出したときの積分法は **DASSL、許容誤差 1e-6**（run 48304977822 のログの印字。run 42459071712 の当時のログは読み直していないが、`verify.mos` は同じ指定なしで、手元の 1.27.2 の既定も同じ）。OpenModelica 1.27.2 の既定の積分法は dassl、許容誤差は 1e-6。利用者の手引き（最新版）の「既定は auto」は、1.27.2 の実行体には無い値で、1.27.2 の既定とは違う。手引きのどの版から `auto` が既定かは確かめていない【未確認】。絶対許容誤差の値は LOG_SOLVER の印字が空で確かめていない【未確認】。

## 4. 07 章: MSL 4.0.0 を要求して読み込んだときのふるまい

S104・ADR-0007 の根拠（`loadModel(Modelica, {"4.0.0"})` は 4.1.0 を読む。CI のログの通知 `requested package Modelica of version 4.0.0. Modelica 4.1.0 is used instead …`、run 46892562086）はそのまま使い、残る【未確認】の「4.0.0 を実際に読み込んだとき」だけを実行した。`omc src/Modelica/omc-behaviour/msl_400.mos`（1 回の実行で読む MSL を 1 つにするため `clear()` で区切る）。

| 手順 | 印字 |
| --- | --- |
| A: `loadModel(Modelica, {"4.0.0"})` | `getVersion(Modelica)` は `"4.1.0"`、`getSourceFile(Modelica)` は `~/.openmodelica/libraries/Modelica 4.1.0+maint.om/package.mo`（S104 と同じ） |
| B: 4.0.0+maint.om の `package.mo` を `loadFile` で直接読む | `getVersion(Modelica)` は `"4.0.0"`、`getSourceFile` は `Modelica 4.0.0+maint.om/package.mo`。`Complex 4.1.0` と `ModelicaServices 4.1.0` が「uses annotation from Modelica」で自動で読まれる |
| B の続き: 教材の `package.mo`（`uses` は 4.1.0）を読む | `Warning: Requested package Modelica of version 4.1.0, but this package was already loaded with version 4.0.0. There are no conversion annotations for this version but 4.1.0 is newer than 4.0.0. There is a possibility that 4.1.0 remains backwards compatible, but it is not loaded so OpenModelica cannot verify this.` その後も `getVersion(Modelica)` は `"4.0.0"` のまま |
| B の続き: `checkModel` | `RCComponents` 23 と 23、`SpringMassComponents` 23 と 23、`HeatCapacityComponents` 12 と 12、`FluidCircuit` 72 と 72（4.1.0 と同じ） |
| B の続き: `simulate(FluidCircuit, stopTime=10)` | `pipe.port_a.m_flow` は 14.62353486929266 kg/s（10 秒の最後）。4.1.0 の `data/modelica-results/FluidCircuit.csv` の最後の行と、印字の桁まで同じ |

結論: 本当に 4.0.0 を読み込ませるには `loadFile` で 4.0.0 の `package.mo` を直接読む必要がある（`loadModel` や `uses` の要求では、4.0.0 を要求しても 4.1.0 が読まれる）。4.0.0 を読んだ状態でも、MSL を使う 4 つの model の式と変数の数と、`FluidCircuit` の流量は 4.1.0 と同じだった。その状態で 4.1.0 を要求する package を読むと、4.1.0 は読まれずに警告だけ出て 4.0.0 のまま進む。実行しなかった `Examples` の中身は対象外のまま【未確認】。

## 5. S112 の残り: `RoomControl` の omc と厳密解の差（最大 0.0122 K）の原因

実行: `omc src/Modelica/omc-behaviour/room_control_variants.mos`、続けて `python3 src/Modelica/omc-behaviour/room_diff.py`（`fig_room_control.py` の厳密解と、各実行の CSV の最大差を取る）。86400 秒、`RoomControl` は教材のまま。`base` は `verify.mos` と同じ（tolerance 1e-6、500 区間、dassl）。

| 実行 | 変えたこと | 行数 | 切替 | 最大差 [K] | その時刻 [s] | 最後の切替の時刻の差 omc - 厳密 [s] |
| --- | --- | --- | --- | --- | --- | --- |
| base | なし | 1012 | 127 | 0.0122 | 86227.2 | -7.900 |
| n50 | 50 区間 | 562 | 127 | 0.01076 | 86400.0 | -7.085 |
| n5000 | 5000 区間 | 5512 | 127 | 0.01392 | 86209.9 | -8.997 |
| noEventEmit | `-noEventEmit`（切替の行を出さない） | 501 | 127 | 0.0122 | 86227.2 | （行が出ないので読めない） |
| tol1e-4 | tolerance 1e-4 | 1012 | 127 | 0.02466 | 86227.2 | -15.981 |
| tol1e-8 | tolerance 1e-8 | 1012 | 127 | 0.0007213 | 86227.2 | -0.467 |
| tol1e-8n5000 | tolerance 1e-8、5000 区間 | 5512 | 127 | 0.0007075 | 86209.9 | -0.457 |
| tol1e-10 | tolerance 1e-10 | 1012 | 127 | 5.205e-06 | 86193.4 | +0.003 |
| cvode | `method="cvode"` | 885 | 127 | 0.04011 | 86219.3 | +25.911 |
| ida | `method="ida"` | 1012 | 127 | 0.01219 | 86227.2 | -7.897 |
| rk1s | `method="rungekutta"`、86400 区間（1 s の固定刻み） | 86912 | 127 | 1.707e-05 | 86193.4 | +0.011 |

読み取れること（実行で確かめた順に）:

1. 切替は全部 127 回で、回数は設定で変わらない。差は切替の数ではなく、切替の時刻のずれから来る。
2. 出力の区間数（50・500・5000）と `-noEventEmit` は、最大差をほぼ動かさない（0.0108〜0.0139 K。`-noEventEmit` は 0.0122 のまま）。出力間隔や出力する行が原因ではない。
3. 許容誤差を 1e-4 → 1e-6 → 1e-8 → 1e-10 と締めると、最大差は 0.0247 → 0.0122 → 0.00072 → 5.2e-6 K と単調に小さくなる（比は一定ではない）。
4. 固定刻み 1 s の RK4 は 1.7e-5 K で、Python の厳密解と合う。厳密解の方が正しく、差は omc 側の積分から来る。
5. base の切替の時刻は、127 回とも厳密解より早く、1 回あたり平均 0.062 s（最小 0.041 s、最大 0.141 s）。差は 1 回ごとに積み上がり、最後の切替で -7.9 s。熱が入る間の変化率は 1.5e-3 K/s なので、7.9 s × 1.5e-3 K/s = 0.012 K で、最大差 0.0122 K と合う。tolerance 1e-8 では 1 回あたり平均 0.0037 s、最後で -0.467 s。
6. 最初の切替の時点で、omc の温度は切替のしきい値と 1e-7 K 以内で一致している（切替の位置は正しく決まっている）。一方、1036.8 s（最初の切替の前）の omc の温度は厳密解より 1.1e-4 K 高く、2073.6 s で 1.8e-4 K。tolerance 1e-8 ではそれぞれ 3.4e-6 K、8.6e-6 K。つまり、切替の間の温度の積分が許容誤差の分だけ先に進んでいる。

結論: 差の原因は、**DASSL の積分誤差（許容誤差 1e-6 の程度。1e-4 K 前後）で、温度が毎回わずかに早くしきい値に着き、切替が毎回 0.06 s ほど早まって、127 回で約 8 s ずれること**。切替の位置を決める処理（イベント検出）は 1e-7 K 以内で、原因ではない。許容誤差を締めれば消える。`cvode` は差が増える（0.040 K）ので、DASSL が悪いのではなく 1e-6 の積分誤差が積み上がる、という読み方で、ソルバごとの優劣は調べていない。なぜ誤差の向きが毎回同じかは確かめていない【未確認】。

## 6. S112 の残り: `FluidCircuit` の checkModel と CI のログ

run 48304977822 の `openmodelica` ジョブのログ（引用）:

```text
Class ModelicaLearningJP.FluidCircuit has 72 equation(s) and 72 variable(s).
FluidCircuit: min pipe.port_a.m_flow = 14.62 kg/s
```

手元（`data/modelica-results/counts.csv`）は 72 と 72、流量は 14.6235 kg/s（10 秒の最後の値）。72 と 72 は一致し、流量も CI の印字 14.62（有効数字 4 桁）と同じ。`FluidCircuit` の 72 は 07 章の表が引く run 46892562086 の記録とも一致する。

結論: 一致したので、`comparison.csv` に `checkModel FluidCircuit`（72/72）の行を足し、流量の行の CI の値を STATUS の丸め 14.6 から run 48304977822 のログの 14.62 に替えた。`fig_modelica_results.py` の照合で 72 の行を数え、`tests/test_modelica_results.py` の行数を 16 から 17 に直した。

## 7. 同じログで解けた、隣の【未確認】（範囲外の確認）

run 48304977822 のログには `RoomControl: T after 10000 s in [292.650, 293.650] K, heater switches 127` もある（`verify_results.py` の印字。`RoomControl` の実行は `stopTime = 86400.0`）。10 章の「CI の S012 と手元の 86400 秒が同じ窓か【未確認】」は、同じ 86400 秒の実行で同じ 10000 秒以降の帯と切替 127 回の印字があるので解けた（手元は 292.650〜293.650 K、127 回）。

## 8. 実行しなかったもの

- `Examples` の中身（07 章）。
- 階層をまたぐ接続の符号の実例（04 章）。
- LOG_SOLVER が印字しなかった絶対許容誤差の値（05 章）。
- run 42459071712 など、当時の CI ログの読み直し（保存期間の都合で、今回は直近の成功 run を使った）。

## 9. 再現

```bash
omc src/Modelica/omc-behaviour/initial_condition.mos
omc src/Modelica/omc-behaviour/initial_condition_d.mos
omc src/Modelica/omc-behaviour/flatten.mos
omc src/Modelica/omc-behaviour/solver_defaults.mos
omc src/Modelica/omc-behaviour/msl_400.mos
omc src/Modelica/omc-behaviour/room_control_variants.mos
python3 src/Modelica/omc-behaviour/room_diff.py
```

どれもリポジトリの根から回す。`omc` は同時に 1 つだけ。`solver_defaults.mos` は `LOG_SOLVER` で 1000 行ほど印字する。
