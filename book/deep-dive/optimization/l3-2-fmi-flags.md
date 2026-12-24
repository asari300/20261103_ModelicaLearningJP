# L3-2 FMI の能力フラグと最適化

- 段: L3（実装・仕様・ツール別）
- 前提: [20 FMI](../../chapters/20-fmi.md)、[L3-1 OpenModelica の `-override` 掃引](l3-1-omc-override-sweep.md)、[L1-9 多ステップの MPC](l1-9-multistep-mpc.md)
- 読む時間: 約 30 分
- ここで分かること:
  - 掃引・感度・射撃・MPC が FMU に求める 4 つの機能（パラメータの変更、状態の保存と復元、方向微分、複数インスタンス）と、仕様が宣言のフラグで何を保証するか
  - omc 1.27.2 が書き出す FMU（CS と ME）と、この教材の C 製の熱 FMU に、そのフラグが何と書かれ、呼ぶと何が起きたか
  - FMU を作り直さずにパラメータを掃引する 4 つの手順と、1 点の時間の桁
  - フラグが true でも動かなかった呼び出しと、そのとき残る道（差分と再実行）

## 最適化が FMU に求めること

掃引・感度・射撃法・MPC は、同じ FMU を何度も動かします。その側から見ると、FMU に求めることは 4 つです。

- **パラメータを実行ごとに変えられるか。** FMI 2.0.5 は、`variability` が `fixed` の変数は `fmi2ExitInitializationMode` の後に値が変わらず、`tunable` は通信点で変えられると定めます [172]。CS の状態表で `fmi2SetReal` を通信点の間に許すのは、入力と `tunable` のパラメータだけです [368]。
- **状態を保存して戻せるか。** `fmi2GetFMUstate` と `fmi2SetFMUstate` は、`canGetAndSetFMUstate` が明示的に `true` のときだけサポートされます。仕様自身が用途に、非線形 MPC（初期化後の状態から、最適化器が提案する入力で多数のシミュレーションをやり直す）を挙げます [161]。FMI 3.0.2 の綴りは `canGetAndSetFMUState` です [660]。
- **方向微分を返せるか。** `fmi2GetDirectionalDerivative` は `providesDirectionalDerivative` が `true` のときの機能で、微分する相手（known）は「その時点で値が変わる Real の入力」です。固定のパラメータは入りません [161]。FMI 3.0.2 は随伴微分 `fmi3GetAdjointDerivative`（フラグは `providesAdjointDerivatives`）を足し、パラメータ推定を用途に挙げます [660]、[661]。
- **同じプロセスに複数インスタンスを作れるか。** `canBeInstantiatedOnlyOncePerProcess` が `false` なら、何回でもインスタンス化できます [161]。

## この教材の FMU の宣言（実行した）

`ThermalPlant`（1R1C）を omc 1.27.2 で CS と ME に書き出し、C 製の熱 FMU（`src/C/thermal-fmu`）と並べて、`modelDescription.xml` を読みました。

| FMU | `canGetAndSetFMUstate` | `providesDirectionalDerivative` | `canBeInstantiatedOnlyOncePerProcess` | `C`・`G` の `variability` |
| --- | --- | --- | --- | --- |
| omc の CS | false | false | false | fixed |
| omc の ME | false | false | false | fixed |
| omc の CS（`-d=fmuExperimental`） | true | true | false | fixed |
| omc の ME（`-d=fmuExperimental`） | true | false | false | fixed |
| C 製の熱 FMU（CS） | （なし。既定は false） | （なし。既定は false） | （なし。既定は false） | fixed |

omc の既定は、状態も方向微分も `false` です。`omc --help=debug` は `fmuExperimental` を「FMI 書き出しの実験的な機能を足す旗（`canGetSetFMUState`・`canSerializeFMUstate` など）」と説明し、テンプレートでも CS の 3 つのフラグ [662]、ME の状態の 2 つのフラグ [663] が、この旗で `true` になります。ME の方向微分はヤコビアンがあるときだけ `true` で、この FMU では `false` でした [663]。`tunable` のパラメータを持つ FMU は手元になく、`tunable` の実行は未実行です。

## パラメータを変える時点

`G` を 20 に設定する時点を 4 通りに変え、設定が受理されるかと、その後 100 s の実行で効いたかを調べました（Euler の再計算と一致するかで判定）。

| FMU | G を設定する時点 | `fmi2SetReal` | 20 を設定した後の実行 |
| --- | --- | --- | --- |
| omc の CS | インスタンス化の直後（初期化の前） | 受理 | 最初から 20 で動いた |
| omc の CS | 初期化モードの中 | 受理 | 最初から 20 で動いた |
| omc の CS | 初期化の後、最初の刻みの前 | 受理 | 最初から 20 で動いた |
| omc の CS | 3 刻み進めた後 | 受理 | 次の刻みから 20 で動いた |
| C 製の熱 FMU（CS） | インスタンス化の直後（初期化の前） | 受理 | 最初から 20 で動いた |
| C 製の熱 FMU（CS） | 初期化モードの中 | 受理 | 最初から 20 で動いた |
| C 製の熱 FMU（CS） | 初期化の後、最初の刻みの前 | fmi2Error | 10 のまま（効かない） |
| C 製の熱 FMU（CS） | 3 刻み進めた後 | fmi2Error | 10 のまま（効かない） |

C 製は、`fixed` を初期化の後に変えると `fmi2Error` を返し、仕様のとおりです。omc の FMU は `fixed` の `G` を初期化の後でも受け付けて、効かせました。仕様の表が許すのは `tunable` だけなので [368]、この挙動に頼らず、掃引では初期化の前に設定します。不具合とは断定しません。

## FMU を作り直さずに掃引する

L3-1 の `-override` は、プロセスを起動して実行体を動かす掃引でした。FMU では、書き出しは 1 回で、点ごとの作業は設定と実行です。`G` を 5・10・20・40・80 と振り、600 s の温度を 5 つの手順で出して、点ごとに新しいインスタンスを作る手順との差を見ました。

| 手順 | 点 | omc の CS | C 製（CS） |
| --- | --- | --- | --- |
| 点ごとに新しいインスタンス（基準） | 5 | 一致（最大差 0 K） | 一致（最大差 0 K） |
| 1 つのインスタンスを `fmi2Reset` | 5 | 一致（最大差 0 K） | 一致（最大差 0 K） |
| `simulate_fmu` の `start_values` | 5 | 一致（最大差 0 K） | 一致（最大差 0 K） |
| 3 つの別プロセス | 5 | 一致（最大差 0 K） | 一致（最大差 0 K） |
| 同じプロセスの 2 インスタンスを交互に（G = 10・40） | 2 | 一致（最大差 0 K） | 一致（最大差 0 K） |

どの手順も同じ値で、`canBeInstantiatedOnlyOncePerProcess` が `false` の FMU は 1 つのプロセスに 2 つ置けました。1 点の時間は、手元の一例で、新しいインスタンスが 2 ms の桁、`fmi2Reset` の使い回しが 0.4 ms の桁、`simulate_fmu` が展開し直す分を含めて 5〜12 ms の桁でした（60 刻み。値は変わるので CSV に入れていません）。L3-1 の 0.02 s の桁より 1〜2 桁短いのは、1 プロセスの中で完結するからです。別プロセスは起動が支配して 0.1 s の桁でした。

## 状態を戻す: 予測のやり直し

MPC の予測を、600 s までの履歴（60 刻み）から、5 つの入力の候補（0〜1000 W）で 6 刻み先まで評価します。状態を戻せない FMU は、候補ごとに履歴を流し直します。

| 方法 | `fmi2DoStep` の回数 | 5 候補の終端温度 | 最良の候補 |
| --- | --- | --- | --- |
| 候補ごとに履歴を最初から流し直す（omc の CS） | 330 | （基準） | 500 W |
| 候補ごとに履歴を最初から流し直す（C 製） | 330 | 比べない（更新式が違う） | 500 W |
| 状態を 1 回取り、候補ごとに戻す（omc の CS、`-d=fmuExperimental`） | 72 | 壊れた（1 候補目の終端が 2.65e+07 K に発散し、2 候補目で `fmi2DoStep` が fmi2Error） | （出なかった） |
| 同上、戻した後に C・G・T0 を `fmi2SetReal` で入れ直す | 90 | 流し直しの 5 値と一致 | 500 W |

回数は、流し直しが「候補数 × (履歴 + 予測区間)」、状態を戻す形が「履歴 + 候補数 × 予測区間」です。戻せれば 330 が 90 になります。ただし omc 1.27.2 では、そのまま戻すと動きませんでした。戻した直後にパラメータが 1e-300 未満の値に化けたからです（次の表）。パラメータを入れ直すと、流し直しと同じ値になりました。`fmi2GetFMUstate` はパラメータを実行時の値でなく、開始値の属性から写す書き方に見えます [372]。読んだだけで、原因は確定していません。

## 方向微分と、差分による感度

| FMU | `fmi2GetDirectionalDerivative` | `fmi2GetFMUstate` | `fmi2SetFMUstate` の後 |
| --- | --- | --- | --- |
| omc の CS | fmi2Error（「Function not implemented」） | fmi2OK | 戻した直後に C と G が 1e-300 未満になった。次の `fmi2DoStep` は fmi2Error |
| omc の ME | fmi2Error（「Function not implemented」） | fmi2OK | 戻した直後に C と G が 1e-300 未満になった |
| omc の CS（`-d=fmuExperimental`） | fmi2Error（「Function not implemented」） | fmi2OK | 戻した直後に C と G が 1e-300 未満になった。次の `fmi2DoStep` は fmi2Error |
| omc の ME（`-d=fmuExperimental`） | fmi2Error（「Function not implemented」） | fmi2OK | 戻した直後に C と G が 1e-300 未満になった |
| C 製の熱 FMU（CS） | fmi2Error | fmi2Error | （保存できないので試せない） |

宣言が `false` の omc の FMU でも `fmi2GetFMUstate` は `fmi2OK` を返しました。仕様は `true` のときだけサポートと言うので、返ったことは使ってよい根拠になりません。方向微分は、宣言が `true` の CS でも、書き出した FMU の方向微分の関数は未実装で、実行体が「Function not implemented」と答えて `fmi2Error` でした [372]（`--generateDynamicJacobian=symbolic` を足しても同じ。omc 1.28.0-dev.beta.2 の 4 モデルの FMU 8 本は、この指定の有無によらず宣言は false で、同じ未実装の文言を持つ。呼んではいません）。随伴微分は FMI 3.0 の機能で、omc 1.27.2 は FMI 3.0 を書き出せず（[ソルバーの L3-6](../solvers/l3-6-other-fmu-types.md) の記録）、未実行です。

残る道は、L1-2 の差分です。C 製の熱 FMU に、`G` の中心差分を 2 回の実行で行いました。100 s の温度の `dT/dG` の閉形式 -1.3212056 との相対誤差です。

| 相対の刻み h | 中心差分の dT/dG | 相対誤差 |
| --- | --- | --- |
| 0.1 | -1.3221553 | 7.188e-04 |
| 0.001 | -1.3212057 | 7.186e-08 |
| 1e-05 | -1.3212056 | 1.273e-10 |
| 1e-07 | -1.3212056 | 5.181e-10 |
| 1e-09 | -1.3212031 | 1.915e-06 |

パラメータ 1 つにつき FMU の実行が 2 回です。この FMU は更新が厳密で雑音がないので、誤差は刻みの小ささと丸めで決まります（L1-2）。

## 数値例（この教材で実行したもの）

手元の omc 1.27.2 と FMPy 0.3.26（2026-12-17）で、FMU を一時フォルダに書き出して動かしました。FMPy は、リポジトリの外の一時の venv に入れています（requirements は変えていません）。

```bash
<FMPy を入れた python> src/Modelica/optimization-experiments/refresh_optimization_fmi.py   # omc と cc が要る
python3 src/Python/figures/fig_optimization_fmi.py                                          # CSV から照合と表の行を作る
python3 -m unittest tests/test_optimization_fmi_results.py
```

結果は [`data/optimization-fmi/`](../../../data/optimization-fmi/README.md) にあります。試験は omc も FMPy も呼びません。

## よくある誤り

- 「フラグが `true` なら動く」: omc の CS は `providesDirectionalDerivative` が `true` でも `fmi2Error` でした。確認: 掃引の前に 1 回呼んで、戻りを見る
- 「`fmi2GetFMUstate` が `fmi2OK` を返したから、戻せる」: 宣言が `false` の FMU でも `fmi2OK` で、戻すとパラメータが壊れました。確認: 戻した後に `getReal` で値を読み、1 刻み進める
- 「`fixed` のパラメータは、受理されれば掃引に使える」: omc は受理しましたが、仕様の許す範囲ではありません。確認: 初期化の前に設定する

## もっと深く

- 前のページ: [L3-1](l3-1-omc-override-sweep.md)（`-override`）、[L2-3](l2-3-adjoint.md)（随伴法）、[L2-7](l2-7-shooting.md)（射撃法）
- 続き: [L3-11](l3-11-ad-fmi3.md)（`tunable`・随伴微分の仕様）
- FMU の中のソルバーと能力フラグの全体: [ソルバーの L3-5](../solvers/l3-5-fmu-embedded-solvers.md)、ME の FMU は [L3-6](../solvers/l3-6-other-fmu-types.md)
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-17。omc 1.27.2 と FMPy 0.3.26 は手元で実行（2026-12-17）。
- [161] [FMI 2.0.5 共通 API（2_1_common_api.adoc）](https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/2_1_common_api.adoc)（確認日 2026-12-02。2026-12-17 に取り直して再確認。FMU 状態の節と用途、方向微分の known、`canBeInstantiatedOnlyOncePerProcess`）。
- [172] [FMI 2.0.5 共通スキーマ（2_2_common_schema.adoc）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_2_common_schema.adoc)（確認日 2026-12-02。2026-12-17 に取り直して再確認。`variability` の `fixed`・`tunable`）。
- [368] [FMI 2.0.5 Co-Simulation API（4_2_co-simulation_api.adoc）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_2_co-simulation_api.adoc)（確認日 2026-12-16。2026-12-17 に取り直して再確認。`fmi2SetReal` を許す条件の表）。
- [372] [OpenModelica v1.27.2: `fmu2_model_interface.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/fmi/export/openmodelica/fmu2_model_interface.c)（確認日 2026-12-16。2026-12-17 に取り直して再確認。`fmi2GetFMUstate`・`fmi2GetDirectionalDerivative` の実装）。
- [660] [FMI 3.0.2 共通スキーマ（2_4_common_schema.adoc）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/2_4_common_schema.adoc)（確認日 2026-12-17。`canGetAndSetFMUState`・`providesDirectionalDerivatives`・`providesAdjointDerivatives`・`tunable`。本文を取得）。
- [661] [FMI 3.0.2 共通の仕組み（2_2_common_mechanisms.adoc）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/2_2_common_mechanisms.adoc)（確認日 2026-12-17。FMU 状態の用途（非線形 MPC）、随伴微分の用途。本文を取得）。
- [662] [OpenModelica v1.27.2: `CodegenFMU2.tpl`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/Compiler/Template/CodegenFMU2.tpl)（確認日 2026-12-17。CS のフラグを `FMU_EXPERIMENTAL` で `true` にする。本文を取得）。
- [663] [OpenModelica v1.27.2: `CodegenFMUCommon.tpl`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/Compiler/Template/CodegenFMUCommon.tpl)（確認日 2026-12-17。ME のフラグ。本文を取得）。
- 【未確認】`tunable` のパラメータの実際の挙動。FMI 3.0 の FMU と随伴微分の呼び出し。`fmi2SetFMUstate` の後にパラメータが壊れる原因（ソースは読んだだけ）。方向微分が返る omc のモデルの有無。プロセス数を増やしたときの並列の伸び。
