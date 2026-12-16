# L3-5 FMU Co-Simulation に同梱するソルバー

- 段: L3（実装・仕様・ツール別）
- 前提: [20 FMI](../../chapters/20-fmi.md)・[21 ModelicaからFMUを書き出す](../../chapters/21-fmu-export.md)、[L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)
- 読む時間: 約 40 分
- ここで分かること:
  - FMU の中の積分法は FMI の仕様の外にあり、仕様が決めるのは通信点までの積分と能力の宣言だけであること
  - 1.27.2 の FMU の積分法（Euler、CVODE）を、通信刻みを振って比べた結果と、21 章の【未確認】（CVODE の許容誤差）の答え
  - 書き出した FMU の能力フラグと同梱物。C 製の熱 FMU の方法

## 積分法は仕様の外にある

Co-Simulation（CS）の FMU は、モデルと時間を進めるソルバーを一緒に持ち、Model Exchange（ME）は導関数だけを出して積分を取り込む側に任せます [130]。FMI 2.0.5 の 4.2.2 は、`fmi2DoStep` が通信点 `tc + h` までちょうど積分することを求め、「どう着くかは自由」と書きます [368]。4.1.1 は、通信点の間を各スレーブが「適切なソルバー」で積分するとだけ述べます [175]。ソルバーの種類・刻み制御・許容誤差は、仕様の要求ではありません。

FMI 3.0.2 の 1.2.4 の機能表で、「Solver Included」は CS が Possibly です [176]。固定刻みの内部ソルバーは通信点に着けないことがあり、`lastSuccessfulTime` がずれてよい、と 4.2.1 は例示します [369]。4.4 は `fixedInternalStepSize` を足し、その整数倍を通信刻みにするよう勧めます [370]。通信刻みと内部刻みは別のものです。

## OpenModelica 1.27.2 が書き出す FMU

教材の `ThermalPlant`（`C*der(T) = G*(TEnv - T) + Q`、C = 1000 J/K、G = 10 W/K、Q = 500 W、T0 = TEnv = 293.15 K。解析解あり）を、手元の omc で `buildModelFMU(..., fmuType="cs")` で書き出しました。

- 既定は Forward Euler で、同梱の `fmi2DoStep` は `tNext` までを通信刻みの Euler 1 回で進めます（`fmu2_model_interface.c` の 2337〜2341 行 [372]）。
- `--fmiFlags=s:cvode` で書き出すと CVODE です。`CVodeSetStopTime` で通信点に止め、可変刻みで通信点まで積分します。内部の状態は通信点をまたいで持ち越し、イベントの後だけ再初期化します（同梱の `cvode_solver_fmi_step`）。
- C 製の熱 FMU（`src/C/thermal-fmu/`）は、保持した入力に対する厳密な指数の更新を 1 回行い、積分器を持ちません（`thermal.c` の 23 行）。

3 つの FMU と、許容誤差 1e-10 で書き出した CVODE 版を、FMPy 0.3.26 で 600 s 動かし、通信刻みごとに解析解との最大差（K）を測りました（`output_interval` が通信刻みです [377]）。

| 通信刻み s | Euler（既定） | CVODE | CVODE（許容誤差 1e-10 で書き出し） | C 製（指数の更新） |
| --- | --- | --- | --- | --- |
| 30 | 3.178 | 0.001609 | 2.76e-07 | 0 |
| 10 | 0.9601 | 0.0005793 | 3.423e-07 | 5.684e-14 |
| 3 | 0.2794 | 0.0002734 | 5.724e-08 | 1.705e-13 |
| 1 | 0.09235 | 0.0005306 | 1.348e-07 | 3.979e-13 |
| 0.3 | 0.02763 | 4.301e-05 | 3.271e-08 | 5.684e-13 |
| 0.1 | 0.009201 | 7.854e-06 | 4.485e-08 | 6.821e-13 |

- Euler は通信刻みに比例します（10 s で 0.9601 K、1 s で 0.09235 K）。この 2 点は CI の記録（0.96 K、0.0924 K、run 42459071712）と一致します。
- CVODE は単調に下がりません。10 s の 5.793e-4 K は CI の記録（5.79e-4 K、run 42459651986）と一致しますが、3 s の 2.734e-4 K より 1 s の 5.306e-4 K が大きくなります。内部の刻みは許容誤差で決まり、通信刻みは止まる点を決めるだけなので、と見られます（推定。内部の刻みの数は測っていません）。
- C 製は、通信刻みに依らず最大 6.821e-13 K（丸め誤差）です。入力が一定の間は `T_next = T + (T_eq - T)(1 - exp(-G h/C))` が厳密だからです。入力が変わると、保持による 1 次の誤差が入ります（[32 章](../../chapters/32-integration.md)）。

## CVODE の許容誤差（21 章の【未確認】）

21 章は、CVODE 版の許容誤差を【未確認】としていました。書き出した FMU から読めます。

- `DefaultExperiment` は `tolerance="1e-6"`、`stepSize="0.002"` です。`ThermalPlant.mo` に `experiment` の注釈がないので、omc の既定値です。
- 同梱の `_init_fmu.c` に `simulationInfo->tolerance = 1e-6;` があり、`cvode_solver.c` は相対許容誤差にこの値を、絶対許容誤差に `tolerance * max(|nominal|, 1e-32)` を渡します（573〜577 行 [371]）。
- `fmi2SetupExperiment` の `tolerance` 引数は、ゼロ交差の許容誤差（874 行 [372]）にだけ使われ、CVODE に届きません。FMPy の `relative_tolerance` を替えても結果は変わりませんでした。

| FMU | 許容誤差の与え方 | 10 s での最大差 K |
| --- | --- | --- |
| ThermalPlantCVODE | fmi2SetupExperiment tolerance = 0.001 | 0.0005793 |
| ThermalPlantCVODE | fmi2SetupExperiment tolerance = 1e-06 | 0.0005793 |
| ThermalPlantCVODE | fmi2SetupExperiment tolerance = 1e-10 | 0.0005793 |
| ThermalPlantTightCVODE | experiment(Tolerance=1e-10) at export | 3.423e-07 |

つまり、CVODE の許容誤差は、書き出すときの `experiment(Tolerance=...)` で決まり、書き出した後は FMI の呼び出しでも `_flags.json` でも変えられません（1.27.2）。`_flags.json` は `s` の 1 つの鍵にだけ働きます（`fmu_read_flags.c` の 133 行 [373]）。5.793e-4 K は、1e-6 に T の大きさ（約 300 K）を掛けた値と同じ桁です（推定）。

## 能力フラグを読む

`CoSimulation` 要素の属性を、FMI 2.0.5 の 4.3.1 の 9 個の能力フラグ [132] に沿って並べました。書かれない属性は、仕様の既定（boolean は false、unsignedInt は 0）です。

| 能力フラグ | Euler（既定） | CVODE | C 製 |
| --- | --- | --- | --- |
| `canHandleVariableCommunicationStepSize` | true | true | true |
| `canInterpolateInputs` | true | true | （なし。既定 false） |
| `maxOutputDerivativeOrder` | 1 | 1 | （なし。既定 0） |
| `canRunAsynchronuously` | false | false | （なし。既定 false） |
| `canBeInstantiatedOnlyOncePerProcess` | false | false | （なし。既定 false） |
| `canNotUseMemoryManagementFunctions` | false | false | （なし。既定 false） |
| `canGetAndSetFMUstate` | false | false | （なし。既定 false） |
| `canSerializeFMUstate` | false | false | （なし。既定 false） |
| `providesDirectionalDerivative` | false | false | （なし。既定 false） |

- Euler と CVODE の FMU は、宣言が同じです。
- `canGetAndSetFMUstate="false"` なので、`fmi2Discard` の後に状態を戻して刻みを縮めるやり直し（4.2.2 [368]）は、この FMU ではできません。陰的な連成や可変刻みのマスターは使えません（L3-7、準備中）。C 製の FMU も `fmi2GetFMUstate`・`fmi2SetFMUstate` が `fmi2Error` を返します（`thermal.c` の 37・38 行）。
- `canInterpolateInputs="true"`、`maxOutputDerivativeOrder="1"` は、入力の時間微分を受け取る宣言です。今回は渡していません。

FMI 3.0.2 の 4.4 は、`fixedInternalStepSize`・`providesIntermediateUpdate`・`hasEventMode` などを足し、`canInterpolateInputs` と `canRunAsynchronuously` を持ちません [370]。状態の保存は、共通の能力フラグ（2.4.2）の `canGetAndSetFMUState` です（綴りが変わりました）[176]。

## 積分法を切り替える

CVODE の FMU は `resources/ThermalPlantCVODE_flags.json`（`{"s": "cvode"}`）を持ちます。ZIP の中身を書き換えて動かしました。

| FMU | `_flags.json` | 結果 |
| --- | --- | --- |
| ThermalPlantCVODE | `{"s":"euler"}` | 動いた、最大差 0.9601 K |
| ThermalPlant | `{"s":"cvode"}` | 動かなかった（fmi2DoStep が fmi2Fatal） |

CVODE の FMU を `euler` に替えると、Euler の FMU と同じ 0.9601 K になり、再コンパイルは要りません。Euler の FMU に `cvode` を書くと、CVODE のソースも SUNDIALS も持たないので、`fmi2DoStep` が「FMU not compiled with SUNDIALS but solver CVODE selected」で `fmi2Fatal` を返します（2353 行 [372]）。

## 同梱物とライセンス

| 項目 | Euler（既定） | CVODE |
| --- | --- | --- |
| `sources/` の C ソースの数（`SourceFiles`） | 113 | 115（`cvode_solver.c`・`sundials_error.c` が加わる） |
| `sundials_config.h` の `SUNDIALS_VERSION` | なし | 5.4.0 |
| `binaries/linux64/` | `ThermalPlant.so` | `ThermalPlantCVODE.so`、`libsundials_cvode.so.5.4.0`、`libsundials_nvecserial.so.5.4.0`（と `.so.5`） |

SUNDIALS のライセンスは BSD-3-Clause です（v7.9.0 と v5.4.0 の `LICENSE` の冒頭 [374]・[375]）。書き出した FMU の中に、`LICENSE` や NOTICE のファイルは見つかりませんでした（展開して `find` で探しました）。OpenModelica 本体のライセンスが FMU の再配布にどう及ぶかは、調べていません（法的な判断ではありません）。

## 数値例（この教材で実行したもの）

表は、手元の omc 1.27.2 と FMPy 0.3.26（2026-12-16）で、FMU を一時フォルダに書き出して動かした結果です。FMU はコミットしません。

```bash
python3 src/Modelica/solver-experiments/refresh_solver_om.py   # omc と FMPy が要る（requirements-fmi.txt）
python3 src/Python/figures/fig_solver_om.py                     # CSV から図と照合の表を作る
python3 -m unittest tests/test_solver_om_results.py
```

![ThermalPlant の 4 つの FMU の最大差と通信刻み（log10）](../../../data/solver-om/fmu_error_vs_step.svg)

図は、通信刻みと最大差の log10 です。Euler は傾き 1 の直線、CVODE は単調でなく、C 製は丸め誤差の水準です。結果は [`data/solver-om/`](../../../data/solver-om/fmu_error.csv) です。

## よくある誤り

- 「FMPy の `relative_tolerance` で、FMU の許容誤差が決まる」: この CVODE は無視します。確認: 1e-3 と 1e-10 で最大差が変わるか見ます。
- 「通信刻みを小さくすれば、CVODE の FMU は必ず正確になる」: 3 s から 1 s で最大差が増えました。確認: 3〜4 通り振って表にします。
- 「能力フラグが `true` なら、その機能が使える」: `canInterpolateInputs="true"` でも、入力の微分を渡す側の実装が要ります（今回は渡していません）。確認: 渡した場合と渡さない場合を比べます。

## もっと深く

- 前のページ: [L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)、[L2-4 多段法](l2-4-multistep.md)
- 準備中: L3-6「他の FMU 形式での利用」、L3-7「マスターアルゴリズムと連成の安定」

## 出典

- 確認日: 2026-12-16。omc 1.27.2 と FMPy 0.3.26 は手元で実行（2026-12-16）。
- [130] [FMI 2.0.5 概要（`1___overview.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/1___overview.adoc)（確認日 2026-12-03。CS の FMU がソルバーを持つこと。本文を取得）。
- [132] [FMI 2.0.5 Co-Simulation のスキーマ（`4_3_co-simulation_schema.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_3_co-simulation_schema.adoc)（確認日 2026-12-03。4.3.1 の能力フラグ 9 個。本文を取得）。
- [175] [FMI 2.0.5 Co-Simulation の数式（`4_1_co-simulation_math.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_1_co-simulation_math.adoc)（確認日 2026-12-02。4.1.1・4.1.2。本文を取得）。
- [176] [FMI 3.0.2](https://fmi-standard.org/docs/3.0.2/)（確認日 2026-12-16。1.2.4 の機能表、2.4.2 の能力フラグ。本文を取得）。
- [368] [FMI 2.0.5 Co-Simulation の API（`4_2_co-simulation_api.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_2_co-simulation_api.adoc)（確認日 2026-12-16。`fmi2DoStep`、やり直し。本文を取得）。
- [369] [FMI 3.0.2 Co-Simulation の API（`4_2_co-simulation_api.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_2_co-simulation_api.adoc)（確認日 2026-12-16。`lastSuccessfulTime`。本文を取得）。
- [370] [FMI 3.0.2 Co-Simulation のスキーマ（`4_4_co-simulation_schema.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_4_co-simulation_schema.adoc)（確認日 2026-12-16。`fixedInternalStepSize` ほか。本文を取得）。
- [371] [OpenModelica v1.27.2: `cvode_solver.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/cvode_solver.c)（確認日 2026-12-16。許容誤差の設定、`cvode_solver_fmi_step`。本文を取得）。
- [372] [OpenModelica v1.27.2: `fmu2_model_interface.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/fmi/export/openmodelica/fmu2_model_interface.c)（確認日 2026-12-16。`fmi2DoStep` の Euler・CVODE、`fmi2SetupExperiment`。本文を取得）。
- [373] [OpenModelica v1.27.2: `fmu_read_flags.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/fmi/export/openmodelica/fmu_read_flags.c)（確認日 2026-12-16。`_flags.json` が `s` だけに働くこと。本文を取得）。
- [374] [SUNDIALS v7.9.0: `LICENSE`](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/LICENSE)（確認日 2026-12-16。BSD 3-Clause。本文を取得）。
- [375] [SUNDIALS v5.4.0: `LICENSE`](https://raw.githubusercontent.com/LLNL/sundials/v5.4.0/LICENSE)（確認日 2026-12-16。BSD 3-Clause。FMU が同梱する版。本文を取得）。
- [377] [FMPy v0.3.26: `simulation.py`](https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/simulation.py)（確認日 2026-12-16。CS の通信刻みが `output_interval`、`relative_tolerance` が `fmi2SetupExperiment` へ。本文を取得）。
- 【未確認】FMI 2.0.5 の節番号（4.1.1・4.1.2・4.2.2・4.3.1）は、原文の見出しの並びから数えました。公式 HTML の目次では確かめていません。T の `nominal` の値。OpenModelica の FMU の再配布へのライセンスの及び方。FMU が Windows・macOS の場合の同梱物（Linux の FMU だけを見ました）。入力の微分を渡したときの `canInterpolateInputs` の効果。32 章の CVODE 版 0.0127 K の原因。
