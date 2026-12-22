# L3-6 他の FMU 形式とソルバー

- 段: L3（実装・仕様・ツール別）
- 前提: [20 FMI](../../chapters/20-fmi.md)、[L3-5 FMU Co-Simulation に同梱するソルバー](l3-5-fmu-embedded-solvers.md)、[L1-7 DAE とイベントの入口](l1-7-dae-events.md)
- 読む時間: 約 40 分
- ここで分かること:
  - Model Exchange（ME）で、積分を受け持つ取り込み側がすることと、それを FMPy の CVode と Euler で動かした結果
  - FMI 3.0 の Co-Simulation（CS）の追加（早い戻り、イベントモード、途中の更新）と、Scheduled Execution（SE）でソルバーが主役でない理由
  - 動かせなかったもの（FMI 3.0 の書き出し、SE の FMU）

## ME では取り込み側がソルバー

FMI 3.0.2 の概要は、ME が ODE を取り込み側のソルバーに見せ、その積分アルゴリズムが時間を進め、状態を設定し、イベントを扱うと書きます [452]。機能表では、「Solver Included」が ME で ✗、CS と SE で Possibly です。

取り込み側の仕事は、FMI 2.0.5 の ME の API [174] から次のように読めます。

- 状態と導関数を受け渡す。導関数と事象指標の取得は `fmi2Discard` を返すことがあり、そのときは刻みを縮めて試し直す。
- 公称値から許容誤差を作る。例に、`0.01 * tolerance * x_nominal[i]` があります。事象指標は FMU の側で 1 のオーダーに尺度をそろえる、とされています。
- 刻みが終わるたびに `fmi2CompletedIntegratorStep` を呼ぶ（FMU が不要と宣言したときを除く）。BDF のように積分器があとで状態を直すときは、その前に状態を設定します。
- 時間イベントは `nextEventTime`、状態イベント（事象指標の符号の変化）は反復や補間で探す。FMU の関数は探してくれません [174]、[450]。

FMI 3.0.2 は、混在系の ODE ソルバーに、不連続を厳密に見つけてイベントモードに入り、再開することを求めます [453]。`fmi3SetTime` で戻れるのは、直前の `fmi3CompletedIntegratorStep` と最後の `fmi3EnterEventMode` までです [451]。`fmi3EnterEventMode` は、時刻が `nextEventTime` に着いたとき、事象指標が変わったとき、`fmi3CompletedIntegratorStep` が `enterEventMode` を返したときなどに呼びます [451]。

## FMPy で ME を動かす（この教材の実行）

OpenModelica 1.27.2 が書き出した ME の FMU を、FMPy 0.3.26 で動かしました。FMPy の ME のソルバーは `CVode` と `Euler` の 2 つで、ほかの名前は「Unknown solver」です [377]。`CVode` は SUNDIALS の CVODE（BDF、密行列）で、公称値に応じた絶対許容誤差、最大刻みを区間の 1/50、事象指標の根の探索、イベントでの再初期化を持ちます [377]、[457]。同梱の SUNDIALS は 5.3.0 でした。`Euler` は、次の通信点（出力点か入力の変化点）まで前進 Euler を 1 回行うだけで、`step_size` は `output_interval` の整除の検査にだけ効きます。

ThermalPlant の ME で、Euler の最大誤差は S131 の CS の Euler と同じ値でした。

| 刻み・出力間隔 s | ME + FMPy の Euler | CS の Euler の FMU |
| --- | --- | --- |
| 30 | 3.178 | 3.178 |
| 10 | 0.9601 | 0.9601 |
| 3 | 0.2794 | 0.2794 |
| 1 | 0.09235 | 0.09235 |
| 0.3 | 0.02763 | 0.02763 |
| 0.1 | 0.009201 | 0.009201 |

`step_size` を出力間隔より小さくしても、`relative_tolerance` を替えても、Euler の結果は変わりませんでした。

| Euler の設定（出力間隔 10 s） | 最大誤差 K |
| --- | --- |
| step_size 1 s、output_interval 10 s | 0.9601 |
| step_size 0.1 s、output_interval 10 s | 0.9601 |
| relative_tolerance 1e-3 | 0.9601 |
| relative_tolerance 1e-10 | 0.9601 |

CVode は、ME では `relative_tolerance` に従います。L3-5 の CS の CVODE の FMU は、取り込み側の許容誤差を無視しました。

| relative_tolerance | ME + FMPy の CVode | CS の CVODE の FMU |
| --- | --- | --- |
| 0.001 | 0.128 | 0.0005793 |
| 0.0001 | 0.07166 | （測っていない） |
| 1e-05 | 0.002996 | （測っていない） |
| 1e-06 | 0.001483 | 0.0005793 |
| 1e-08 | 7.595e-06 | （測っていない） |
| 1e-10 | 1.676e-07 | 0.0005793 |

| 出力間隔 s | ME + FMPy の CVode（FMU の既定の許容誤差） | CS の CVODE の FMU |
| --- | --- | --- |
| 30 | 0.001483 | 0.001609 |
| 10 | 0.001483 | 0.0005793 |
| 1 | 0.001446 | 0.0005306 |

## イベントは誰が探すか

跳ね返るボール（反発係数 0.8、最初の衝突は t = 1.5334140413 s）を、ME の FMU として動かしました。衝突の直後の行の時刻の誤差と、速度の誤差を表にします。Euler は、イベントを刻みの終わりでしか気づけません。誤差は刻みに比例して下がります。CVode は根を探すので、許容誤差で誤差が下がります。

| 方法 | 出力間隔 s | relative_tolerance | 時刻の誤差 s | 速度の誤差 |
| --- | --- | --- | --- | --- |
| CVode | 0.1 | （既定） | 1.802e-06 | 1.414e-05 |
| CVode | 0.1 | 1e-08 | 1.965e-08 | 1.542e-07 |
| Euler | 0.1 | （既定） | 0.06659 | 0.5226 |
| Euler | 0.01 | （既定） | 0.006586 | 0.05169 |
| Euler | 0.001 | （既定） | 0.000586 | 0.004599 |

10 章のサーモスタット（RoomControl、86400 s、切替は厳密に 127 回）では、うまくいきませんでした。出力間隔 60 s の CVode は 68 回で、許容誤差を 1e-8 にすると 106 回でした。Euler は出力間隔 10 s で 124 回、1 s で 127 回でしたが、切替時刻の最大の誤差は 137.6 s でした。Euler は切替を刻みの終わりでしか見つけず、遅れは最初の切替で約 0.77 s、以後は切替 1 回ごとに約 1.09 s ずつ増え（126 回）、127 回目で 137.6 s になるためです。68 回は、FMPy 0.3.26 の再初期化の欠如が原因です（[L3-9](l3-9-borrowing-solvers.md)）。1e-8 の 106 回は、再初期化を足して解き直しておらず、原因は未確認です。L3-9 の最大刻み 100 s の 106 回とは別の行です。

| 方法 | 出力間隔 s | relative_tolerance | 見つけた切替 / 厳密 | 切替時刻の誤差の最大 s |
| --- | --- | --- | --- | --- |
| CVode | 60 | （既定） | 68 / 127 | （個数が違うので比べない） |
| CVode | 60 | 1e-08 | 106 / 127 | （個数が違うので比べない） |
| Euler | 10 | （既定） | 124 / 127 | （個数が違うので比べない） |
| Euler | 1 | （既定） | 127 / 127 | 137.6 |

書き出した ME の FMU の宣言です。`canGetAndSetFMUstate` が false なので、状態を戻す試し直しはできません。

| FMU | 事象指標の数 | `completedIntegratorStepNotNeeded` | `canGetAndSetFMUstate` | `providesDirectionalDerivative` |
| --- | --- | --- | --- | --- |
| ThermalPlant の ME | 0 | false | false | false |
| RoomControl の ME | 2 | false | false | false |

## FMI 3.0 の CS の追加

CS の FMU は、通信点の間を中のソルバーで積分します（L3-5）。FMI 3.0.2 は、通信点の間の変化がすべて連続だと仮定します。入力が不連続に変わるときは、取り込み側がイベントを知らせます。イベントモードがない CS では、その検出はヒューリスティクスになります [458]。

FMI 3.0.2 の CS が足したものです [369]、[370]。

- 早い戻り（`earlyReturn`）。インスタンス化で `earlyReturnAllowed` にしたときだけ、FMU は通信区間の途中で戻れます。
- イベントモード。`eventHandlingNeeded` が真なら、取り込み側がイベントモードに入ります。クロックを持つ FMU は `hasEventMode` が真でなければなりません。
- 途中の更新。`fmi3IntermediateUpdateCallback` を、`providesIntermediateUpdate` の FMU が呼びます。能力フラグは `providesIntermediateUpdate` と `mightReturnEarlyFromDoStep` などです。

FMI 2.0.5 の `fmi2DoStep` は、通信点までちょうど積分する関数で、途中で戻る仕組みを持ちません [368]。OpenModelica 1.27.2 は FMI 3.0 を書き出せず、「Unknown FMU version 3.0. Only version 1.0 & 2.0 are supported.」で止まりました。これらは未実行です。

## Scheduled Execution はスケジューラが主役

概要は、SE が外へ出すのは ODE ソルバーでなく、制御器にあるスケジューリングのアルゴリズムだと書きます [452]。機能表では、SE の「Solver Included」が Possibly、「Scheduler included」が ✗、事象指標が ✗、早い戻りが ✗ です。

時間を進めるのは取り込み側のスケジューラで、`fmi3ActivateModelPartition` に `activationTime` を渡して区画を動かします。呼び出しの時刻は、同じクロックで単調増加でなければなりません [455]。同じ時刻に複数のクロックが刻むときの順は、クロックの `priority` で決まり、先取り（preemption）をスケジューラが支える場合のロックの手順があります [454]。スキーマの `ScheduledExecution` 要素は、共通の能力フラグのほかに属性を持ちません [456]。SE の FMU は作っておらず未実行です。

## 数値例（この教材で実行したもの）

表は、手元の OpenModelica 1.27.2 と FMPy 0.3.26（2026-12-16）で、FMU を一時フォルダに書き出して動かした結果です。CS の列は S131 の記録（`data/solver-om/`）です。

```bash
python3 src/Modelica/solver-experiments/refresh_solver_fmu_types.py   # omc と FMPy が要る（requirements-fmi.txt）
python3 src/Python/figures/fig_solver_fmu_types.py                    # CSV から図と照合の表を作る
python3 -m unittest tests/test_solver_rumoca_fmu_types_results.py
```

![ME と CS の CVode の許容誤差と最大誤差（log10）](../../../data/solver-fmu-types/tolerance_me_vs_cs.svg)

ME の線は下がり、CS の線は水平です。値は [`data/solver-fmu-types/`](../../../data/solver-fmu-types/me_error.csv) にあります。

## よくある誤り

- 「FMU の許容誤差は、取り込み側の `relative_tolerance` で決まる」: ME の FMU では取り込み側の積分器が使いますが、CS の FMU では FMU の中の積分器次第です。確認: 同じ設定を ME と CS で振ります。
- 「Euler の `step_size` を小さくすれば、ME の結果は良くなる」: FMPy の Euler は通信点ごとに 1 回進むので、出力間隔が決めます。確認: `step_size` だけ 2 通りで比べます。
- 「ME ならイベントは FMU が探してくれる」: 探すのは取り込み側です。確認: 事象指標のある FMU を Euler と CVode で動かし、イベントの時刻を比べます。

## もっと深く

- 前のページ: [L3-5 FMU Co-Simulation に同梱するソルバー](l3-5-fmu-embedded-solvers.md)、[L3-4 Rumoca のソルバー](l3-4-rumoca-solvers.md)
- 次のページ: [L3-7 マスターアルゴリズムと連成の安定](l3-7-master-algorithm.md)

## 出典

- 確認日: 2026-12-16。omc 1.27.2 と FMPy 0.3.26 は手元で実行（2026-12-16）。
- [174] [FMI 2.0.5 Model Exchange の API（`3_2_model_exchange_api.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/3_2_model_exchange_api.adoc)（確認日 2026-12-16。`fmi2CompletedIntegratorStep`、`fmi2Discard`、公称値、事象指標の尺度。本文を取得）。
- [368] [FMI 2.0.5 Co-Simulation の API（`4_2_co-simulation_api.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_2_co-simulation_api.adoc)（確認日 2026-12-16。`fmi2DoStep`。本文を取得）。
- [369] [FMI 3.0.2 Co-Simulation の API（`4_2_co-simulation_api.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_2_co-simulation_api.adoc)（確認日 2026-12-16。`earlyReturn`、`eventHandlingNeeded`、`lastSuccessfulTime`。本文を取得）。
- [370] [FMI 3.0.2 Co-Simulation のスキーマ（`4_4_co-simulation_schema.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_4_co-simulation_schema.adoc)（確認日 2026-12-16。`hasEventMode`、`providesIntermediateUpdate` ほか。本文を取得）。
- [377] [FMPy v0.3.26: `simulation.py`](https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/simulation.py)（確認日 2026-12-16。ME の `CVode` と `Euler`。本文を取得）。
- [450] [FMI 2.0.5 Model Exchange の数式（`3_1_model_exchange_math.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/3_1_model_exchange_math.adoc)（確認日 2026-12-16。時間・状態・刻みのイベント。本文を取得）。
- [451] [FMI 3.0.2 Model Exchange の API（`3_2_model_exchange_api.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/3_2_model_exchange_api.adoc)（確認日 2026-12-16。`fmi3SetTime`、`fmi3EnterEventMode`。本文を取得）。
- [452] [FMI 3.0.2 概要（`1___overview.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/1___overview.adoc)（確認日 2026-12-16。インターフェースの機能表。本文を取得）。
- [453] [FMI 3.0.2 Model Exchange の数式（`3_1_model_exchange_math.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/3_1_model_exchange_math.adoc)（確認日 2026-12-16。混在系の ODE ソルバーの要件。本文を取得）。
- [454] [FMI 3.0.2 Scheduled Execution の数式（`5_1_scheduled_execution_math.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/5_1_scheduled_execution_math.adoc)（確認日 2026-12-16。`priority`、先取り。本文を取得）。
- [455] [FMI 3.0.2 Scheduled Execution の API（`5_2_scheduled_execution_api.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/5_2_scheduled_execution_api.adoc)（確認日 2026-12-16。`fmi3ActivateModelPartition`。本文を取得）。
- [456] [FMI 3.0.2 Scheduled Execution のスキーマ（`5_4_scheduled_execution_schema.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/5_4_scheduled_execution_schema.adoc)（確認日 2026-12-16。`ScheduledExecution` 要素。本文を取得）。
- [457] [FMPy v0.3.26: `sundials/__init__.py`](https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/sundials/__init__.py)（確認日 2026-12-16。CVODE の結び付け。本文を取得）。
- [458] [FMI 3.0.2 Co-Simulation の数式（`4_1_co-simulation_math.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_1_co-simulation_math.adoc)（確認日 2026-12-16。通信点の間の連続性。本文を取得）。
- 【未確認】FMI 3.0.2 の ME のスキーマ（`3_3_model_exchange_schema.adoc`）は 404 で、`needsCompletedIntegratorStep` などの能力フラグは API の文章から読みました。FMI 3.0 の FMU を動かした結果。SE の FMU の実行。節番号は adoc の見出しの並びから数えました。
