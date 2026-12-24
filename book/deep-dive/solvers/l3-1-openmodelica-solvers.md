# L3-1 OpenModelica のソルバー

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-6 刻み制御と許容誤差](l1-6-step-control.md)、[L1-7 DAE とイベントの入口](l1-7-dae-events.md)。omc の実行の経験（05 章）
- 読む時間: 約 40 分
- ここで分かること:
  - `-s` の 10 個の値と既定。同じモデルを方法だけ替えたときの歩数・評価回数・誤差
  - 非推奨の 4 つを動かした挙動と、許容誤差を振った結果（10 章の記録と一致）
  - `-jacobian`・`-noRootFinding`・`-cvode*` の効き方と、最新版との差

## 手引きが挙げる 10 個の値

OpenModelica 1.27.2 の `-s` の値は 10 個です。手引きの一覧 [310] と、実行体のソースの配列 `SOLVER_METHOD_NAME` [330] が一致します。性質は手引き [323] から抜きました。

| 値 | 手引きの説明（1.27） | 手引きの扱い |
| --- | --- | --- |
| `dassl` | BDF 法、陰的、密行列、次数 1〜5、刻み適応。DASPK2.0 を f2c で C にしたもの（手引き。1.27.2 のソースは DDASKR を呼ぶ。L3-3） | 既定 |
| `ida` | SUNDIALS の IDA。BDF 法、疎・密（既定は疎）、次数 1〜5 | |
| `cvode` | SUNDIALS の CVODE。BDF 法か Adams-Moulton 法、密、次数 1〜12（BDF は 5 まで） | |
| `gbode` | 汎用の Runge-Kutta 法。陽・陰、次数 1〜14。既定は ESDIRK4 の単刻み | |
| `euler` | 陽 Euler 法、固定刻み、1 次 | |
| `rungekutta` | 古典的な RK4、陽、固定刻み | 非推奨 |
| `symSolver` | 記号的な inline 法。コンパイル旗 `--symSolver` が要る | 非推奨 |
| `symSolverSsc` | 記号的な陰 Euler 法に刻み制御。同じく `--symSolver` が要る | 非推奨 |
| `qss` | QSS 法（実験的） | 非推奨 |
| `optimization` | 動的最適化の専用 | |

手引きは、DASSL を既定にする理由を「陰的・高次・多段で、広い範囲のモデルで安定」とし、線形方程式は密行列で解くと書きます [323]。既定の許容誤差は書かれていません（「Specifies solver tolerance」だけ [310]）。手元の 1.27.2 では、指定なしの実行が `dassl`、1e-6、500 区間でした（S116）。`dassl.c` は `rtol = tolerance`、`atol = tolerance * max(|nominal|, 1e-32)` を設定します [362]。

## 同じモデルを方法だけ替えて動かす

次の 3 モデルを、手元の omc 1.27.2・MSL 4.1.0 で `-s` だけ替えて動かしました（2026-12-16、許容誤差 1e-6、500 区間）。RC は 05 章の回路、Stiff2 は固有値 -1 と -1000 の 2 状態の線形系（L1-5 とは別の系）、RoomControl は 10 章のサーモスタット（86400 s）です。最大誤差は、出力点での厳密解との差の最大です。

RC（歩数、f の評価回数、最大誤差 V）:

| 方法 | 歩数 | f 評価 | 最大誤差 |
| --- | --- | --- | --- |
| dassl | 72 | 90 | 2.719e-06 |
| ida | 73 | 90 | 2.719e-06 |
| cvode | 507 | 511 | 8.957e-07 |
| gbode | 33 | 198 | 2.074e-07 |
| euler | 500 | 500 | 0.001847 |
| rungekutta（非推奨） | 500 | 2500 | 3.091e-11 |

Stiff2（最大誤差は a と b の大きい方）:

| 方法 | 歩数 | f 評価 | 最大誤差 |
| --- | --- | --- | --- |
| dassl | 160 | 202 | 1.899e-06 |
| ida | 161 | 202 | 1.899e-06 |
| cvode | 581 | 607 | 5.523e-07 |
| gbode | 73 | 414 | 1.607e-07 |
| euler | 500 | 500 | inf |
| rungekutta（非推奨） | 500 | 2500 | inf |

RoomControl（最大誤差 K、最後の列は切替の回数）:

| 方法 | 歩数 | f 評価 | 最大誤差 | 切替 |
| --- | --- | --- | --- | --- |
| dassl | 2021 | 2329 | 0.0122 | 127 |
| ida | 2150 | 2405 | 0.01219 | 127 |
| cvode | 1552 | 3075 | 0.04011 | 127 |
| gbode | 713 | 5107 | 1.555e-05 | 127 |
| euler | 99212 | 99212 | 0.9992 | 128 |
| rungekutta（非推奨） | 98237 | 491185 | 0.04945 | 127 |

読み取れることは次のとおりです。

- RC の `dassl` の 2.719e-06 は、CI の記録（2.7e-6、S012）と一致します。
- `cvode` の歩数は出力の区間数に追随し（下の表）、`dassl` は不変です。`cvode_solver.c` は区間ごとに `CVodeSetStopTime` で終点を決めて呼ぶので、1 区間に 1 歩以上かかると読めます [371]。DDASSL は `INFO(4)` が 0 なら出力点を越えて積分し補間すると書きます [311]。`dassl.c` は INFO(3) を 1 にして 1 歩ごとに戻します[362]。
- Stiff2 の `euler` は、刻み 0.01 s が安定の限界 2/1000 s を超えて、`b` が nan になりました。実行体は、それでも「The simulation finished successfully」と表示します。5000 区間（刻み 0.001 s）では安定ですが、最大誤差は 0.3682 です。
- RoomControl は、差の主因が切替の位置と読めます。`gbode` の 1.555e-05 は `dassl` の 0.0122 より約 3 桁小さく、`euler` は切替が 128 回で最大誤差が 0.9992 K です。`euler` の 99212 歩は数え方の重複です。実際の積分は 757 回（500 区間と状態イベント 257 回）で、統計が状態イベントのたびに累計をもう一度足していました（表、[932]、[933]）。

出力の区間数を替えたときの歩数と最大誤差（50・500・5000 区間）:

| 項目 | 50 | 500 | 5000 |
| --- | --- | --- | --- |
| RC・dassl の歩数 | 72 | 72 | 72 |
| RC・cvode の歩数 | 89 | 507 | 5004 |
| RC・euler の歩数 | 50 | 500 | 5000 |
| Stiff2・euler の最大誤差 | 6.056e+99 | inf | 0.3682 |
| Stiff2・rungekutta の最大誤差 | inf | inf | 0.007128 |
| Stiff2・dassl の最大誤差 | 1.899e-06 | 1.899e-06 | 2.962e-06 |

| RoomControl の方法 | 区間数 | 積分の回数（「call solver from」の行） | 状態イベント | 統計の歩数 | 状態イベントの時点までの回数の合計 + 積分の回数 |
| --- | --- | --- | --- | --- | --- |
| euler | 50 | 313 | 263 | 41595 | 41595 |
| euler | 500 | 757 | 257 | 99212 | 99212 |
| euler | 5000 | 5255 | 255 | 686671 | 686671 |
| rungekutta | 50 | 297 | 247 | 37073 | 37073 |
| rungekutta | 500 | 755 | 255 | 98237 | 98237 |
| rungekutta | 5000 | 5255 | 255 | 687231 | 687231 |

## 推奨されない方法を動かす

1.27 の手引きは、`rungekutta`・`symSolver`・`symSolverSsc`・`qss` を「将来の版で削除する」非推奨とし、`rungekutta` の置き換えに `-s=gbode -gbm=rungekutta -gbctrl=const` を挙げますが、理由は書きません [323]。実行体は起動時に「is deprecated and will be removed」と警告します。

| 方法 | RC | Stiff2 | RoomControl |
| --- | --- | --- | --- |
| `rungekutta` | 動いた（歩数 500、最大誤差 3.091e-11） | 「成功」と出たが、値が nan | 動いた（歩数 98237、最大誤差 0.04945） |
| `symSolver`（`--symSolver` なし） | 止まった（時刻 0.01 で Integrator failed） | 止まった（時刻 0.01 で Integrator failed） | 止まった（時刻 172.8 で Integrator failed） |
| `symSolver`（`--symSolver=impEuler`） | 動いた（歩数 500、最大誤差 0.001832） | 動いた（歩数 500、最大誤差 0.09091） | （実行していない） |
| `symSolverSsc`（`--symSolver` なし） | 「成功」と出たが、値が不正（最大誤差 0.9933） | 「成功」と出たが、値が不正（最大誤差 0.991） | 「成功」と出たが、値が不正（最大誤差 293.6） |
| `symSolverSsc`（`--symSolver=impEuler`） | 動いた（歩数 844、最大誤差 0.0002911） | 動いた（歩数 2068、最大誤差 0.0002604） | （実行していない） |
| `qss` | 動いたが、終了時刻を超えて 5.01 s まで進み、最大誤差 4.972e-05 | 動いたが、終了時刻を超えて 5.01 s まで進み、最大誤差 0.0001023 | 動いたが、終了時刻を超えて 86506.85 s まで進み、最大誤差 15.48 |
| `optimization` | 止まった（assert。最適化の目的関数がない） | 止まった（assert。最適化の目的関数がない） | 止まった（assert。最適化の目的関数がない） |
| `auto`（最新版の既定） | 受理されない（unrecognized option） | 受理されない（unrecognized option） | 受理されない（unrecognized option） |

`optimization` と `auto` は非推奨の一覧にありませんが、比べるために入れました。

根拠は分けて読みます。公式の助言は、非推奨の一覧と置き換えの案までです。Stiff2 の `rungekutta` が nan になるのは、誤差制御のない固定刻みの陽的な方法を剛い系に使った一般論どおりで、公式の記述ではありません。`--symSolver` なしの `symSolverSsc` が「成功」と表示して不正な値を返すのは、手引きに書かれていない挙動です。

## 許容誤差を振る

`dassl` で `-tolerance` を 1e-3 から 1e-10 まで振った結果です。

| tolerance | RC 歩数 | RC 最大誤差 | Stiff2 歩数 | Stiff2 最大誤差 | RoomControl 歩数 | RoomControl 最大誤差 |
| --- | --- | --- | --- | --- | --- | --- |
| 1e-3 | 33 | 0.001087 | 59 | 0.001401 | 2017 | 0.01092 |
| 1e-4 | 39 | 9.439e-05 | 82 | 0.0002519 | 1945 | 0.02466 |
| 1e-6 | 72 | 2.719e-06 | 160 | 1.899e-06 | 2021 | 0.0122 |
| 1e-8 | 122 | 4.069e-08 | 302 | 4.207e-08 | 3352 | 0.0007213 |
| 1e-10 | 229 | 8.673e-10 | 547 | 1.168e-09 | 5027 | 5.205e-06 |

RC と Stiff2 は、表の許容誤差を 100 分の 1 ずつ下げると、歩数が 1.7〜2 倍、最大誤差が 35〜130 分の 1 になります。RoomControl の表の最大誤差は、S112 の記録（10 章）と全桁で一致しました。1e-3 の 0.01092 は 1e-4 の 0.02466 より小さく、切替のずれが積み上がる問題では、最大誤差が許容誤差に単調に従いません。

| tolerance | dassl | ida | cvode | gbode |
| --- | --- | --- | --- | --- |
| 1e-4 | 0.02466 | 0.02465 | 0.4879 | 0.001542 |
| 1e-6 | 0.0122 | 0.01219 | 0.04011 | 1.555e-05 |
| 1e-8 | 0.0007213 | 0.0007213 | 6.348e-05 | 5.453e-07 |
| 1e-10 | 5.205e-06 | 5.205e-06 | 4.053e-06 | 7.459e-08 |

`dassl` と `ida` は同じ BDF 法で、最大誤差もほぼ同じです。`cvode` は表の 1e-4・1e-6 で大きく、1e-8・1e-10 で `dassl` より小さくなります。`gbode` は、表の 4 行とも最小でした。

## ソルバーに関わる旗

`-jacobian` の値は 6 つで、選べない値を渡すと、実行体は値の一覧を出して止まります。

| 実行 | 旗 | 結果 | 注 |
| --- | --- | --- | --- |
| Stiff2・dassl | （なし） | 歩数 160、f 評価 202、最大誤差 1.899e-06 |  |
| Stiff2・dassl | `-jacobian=coloredNumerical` | 歩数 160、f 評価 202、最大誤差 1.899e-06 |  |
| Stiff2・dassl | `-jacobian=internalNumerical` | 歩数 160、f 評価 258、最大誤差 1.899e-06 |  |
| Stiff2・dassl | `-jacobian=numerical` | 歩数 160、f 評価 202、最大誤差 1.899e-06 |  |
| Stiff2・dassl | `-jacobian=coloredSymbolical` | 歩数 160、f 評価 202、最大誤差 1.899e-06 | 警告を出して数値ヤコビアンに切り替えた |
| Stiff2・dassl | `-jacobian=symbolical` | 歩数 160、f 評価 202、最大誤差 1.899e-06 | 警告を出して数値ヤコビアンに切り替えた |
| Stiff2・dassl | `-jacobian=nonsense` | 受理されない | 値を受理せず、選べる値を列挙して終了 |
| Stiff2・dassl（symjac） | `-jacobian=coloredSymbolical` | 歩数 160、f 評価 202、最大誤差 1.899e-06 |  |
| Stiff2・dassl（symjac） | `-jacobian=symbolical` | 歩数 160、f 評価 202、最大誤差 1.899e-06 |  |
| Stiff2・cvode | （なし） | 歩数 581、f 評価 607、最大誤差 5.523e-07 |  |
| Stiff2・cvode | `-cvodeLinearMultistepMethod=CV_ADAMS` | 歩数 581、f 評価 607、最大誤差 5.523e-07 | LOG_SOLVER が印字した方法は CV_BDF |
| Stiff2・cvode | `-cvodeLinearMultistepMethod=CV_BDF` | 歩数 9419、f 評価 9677、最大誤差 2.37e-05 | LOG_SOLVER が印字した方法は CV_ADAMS |
| Stiff2・cvode | `-cvodeNonlinearSolverIteration=CV_ITER_FIXED_POINT` | 歩数 581、f 評価 607、最大誤差 5.523e-07 | LOG_SOLVER が印字した方法は CV_BDF |
| Stiff2・cvode | `-cvodeNonlinearSolverIteration=CV_ITER_NEWTON` | 歩数 6760、f 評価 7272、最大誤差 0.00011 | LOG_SOLVER が印字した方法は CV_BDF、警告（BDF と固定点反復の組は勧めない） |
| RoomControl・dassl | （なし） | 歩数 2021、f 評価 2329、最大誤差 0.0122 |  |
| RoomControl・dassl | `-noRootFinding` | 歩数 3277、f 評価 3642、最大誤差 0.03754 |  |
| RoomControl・ida | `-noRootFinding` | 歩数 3533、f 評価 3849、最大誤差 0.03754 |  |
| RoomControl・gbode | `-gbm=rungekutta -gbctrl=const` | 歩数 755、f 評価 3775、最大誤差 1.527e-05 |  |

- `-jacobian` を渡したのは `dassl` だけです。既定の `coloredNumerical`（L2-5）と `numerical` は、Stiff2 では数えた f の回数が同じで、`internalNumerical`（DASSL 内部の差分）は 258 回です（差の 56 は 28 回 × 2 状態、数え方の違いと読めます）。`coloredSymbolical` と `symbolical` は、`--generateDynamicJacobian=symbolic` なしのコンパイルでは警告を出して数値に切り替わります。
- `-noRootFinding` は、DASSL・IDA の内部の根探索を止めます。RoomControl は、歩数が 2021 から 3277 に増え、最大誤差が 0.0122 から 0.03754 になりました。
- この教材の 1.27.2 の実行では、`-cvodeLinearMultistepMethod=CV_ADAMS` で選ばれた方法が BDF、`CV_BDF` で Adams-Moulton でした（`-lv=LOG_SOLVER` の印字で確認）。v1.27.2 の `cvode_solver.c` の 363・367 行の `strcmp` の条件と、読みが合います [371]。`-cvodeNonlinearSolverIteration=CV_ITER_NEWTON` では、警告が BDF と固定点反復の組を挙げ、歩数が 581 から 6760 になりました。手引きは既定を BDF と Newton 反復とします [323]。1.28.0-dev.beta.2 では旗が指定どおりでした。
- `-ls` と `-nls` は、手引き [310] の列挙だけを見ました（未実行）。

## 最新版（v2.0.0-dev）と、古い版

最新の手引き（v2.0.0-dev）では、`-s` の既定が `auto` で、状態のないモデルは陽 Euler、`--daeMode` なら IDA、それ以外は CVODE を選びます。DASSL は非推奨で、2.0.0 で削除され、IDA を使うよう書かれています [47]。1.22 の手引きの `-s` には `heun`・`impeuler`・`trapezoid` などがあり [376]、1.27.2 にはありません。

## 数値例（この教材で実行したもの）

表は、モデルを `buildModel` し、実行体を旗を替えて動かした結果です。統計と最大誤差を [`data/solver-om/`](../../../data/solver-om/methods.csv) に置きました。

```bash
python3 src/Modelica/solver-experiments/refresh_solver_om.py   # omc が要る。FMPy の入った環境で回すと、L3-5 の FMU の部分も更新する
python3 src/Python/figures/fig_solver_om.py                     # CSV から図と照合の表（comparison.csv）を作る。omc は要らない
python3 -m unittest tests/test_solver_om_results.py
```

![dassl・cvode・gbode の Stiff2 での許容誤差と f 評価回数の関係](../../../data/solver-om/tolerance_work_precision.svg)

縦軸は最大誤差、横軸は f の評価回数（log10）です。図で誤差 1e-5〜1e-8 を比べると評価回数は `dassl` が最少、`gbode` が 1.1〜2.1 倍、`cvode` が 1.8〜3.4 倍です。

## よくある誤り

- 「成功と表示されたから、結果は正しい」: Stiff2 の `euler` は nan を返しました。確認: 結果の最後の行が有限か、`dassl` と比べます。
- 「`tolerance` を 100 分の 1 にすれば、誤差も 100 分の 1」: RoomControl の `dassl` では、比が一定になりません。確認: 2〜3 通り振ります。
- 「旗の値は名前どおりに効く」: `-cvodeLinearMultistepMethod` は、1.27.2 の実行で指定と逆の方法が選ばれました。確認: `-lv=LOG_SOLVER` で見ます。

## もっと深く

- 前のページ: [L2-5 陰解法の中身](l2-5-implicit-newton.md)、[L2-4 多段法](l2-4-multistep.md)
- 次のページ: [L3-5 FMU Co-Simulation に同梱するソルバー](l3-5-fmu-embedded-solvers.md)
- 別のツール: [L3-4 Rumoca のソルバー](l3-4-rumoca-solvers.md)
- [L2-7](l2-7-not-recommended.md) [L3-2](l3-2-other-tools.md)

## 出典

- 確認日: 2026-12-16。omc 1.27.2 は手元で実行（2026-12-16）。
- [47] [OpenModelica 利用者の手引き（latest）: Simulation](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html)（確認日 2026-12-16。`auto` が既定、DASSL は非推奨。本文を取得）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-16。`-s` の値、`-tolerance`、`-jacobian`・`-ls`。本文を取得）。
- [323] [OpenModelica 利用者の手引き 1.27: Solving](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/solving.html)（確認日 2026-12-16。方法の性質、非推奨の一覧、CVODE の既定。本文を取得）。
- [330] [OpenModelica v1.27.2: `simulation_options.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/util/simulation_options.c)（確認日 2026-12-16。`-s` の値の配列。本文を取得）。
- [311] [netlib: `ddassl.f`](https://www.netlib.org/ode/ddassl.f)（確認日 2026-12-17。`INFO(4)`、出力点を越えて積分し補間する。本文を取得）。
- [362] [OpenModelica v1.27.2: `dassl.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/dassl.c)（確認日 2026-12-16。`rtol`・`atol`。2026-12-23 に再読: `info[2] = 1`（236〜238 行、コメントは「1 歩ごとに戻る」）、DDASKR の呼び出し（648 行）。本文を取得）。
- [371] [OpenModelica v1.27.2: `cvode_solver.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/cvode_solver.c)（確認日 2026-12-16。`-cvodeLinearMultistepMethod` の条件の 363・367 行、許容誤差の 573・577 行、区間ごとの `CVodeSetStopTime` の 920〜922 行。本文を取得）。
- [376] [OpenModelica 利用者の手引き 1.22: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.22/simulationflags.html)（確認日 2026-12-16。`-s` の値に `heun`・`impeuler`・`trapezoid` があること。本文を取得）。
- 【未確認】`-cvode*` の挙動（1.27.2 は指定と逆の方法が選ばれる）の、1.28 の正式版での確認（1.28.0-dev.beta.2 では指定どおり）。`-ls`・`-nls` の実行時の効果。DDASKR が出力点を越えて積分するか（DDASKR の文書は 404 で未取得）。手元の omc の結果の、CI での再現（CI にまだ足していない）。
- [932] [OpenModelica v1.27.2: `perform_simulation.c.inc`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/perform_simulation.c.inc)（確認日 2026-12-23。`saveIntegratorStats`（368〜374 行）は、状態イベントの直後に `solverStatsTmp` を `solverStats` へ足す。主ループの「call solver from」が積分 1 回。本文を取得）。
- [933] [OpenModelica v1.27.2: `solver_main.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/solver_main.c)（確認日 2026-12-23。表の数字は `data/open-causes-2026-12/euler_steps.csv`。`euler_ex_step`（772〜795 行）は `solverStatsTmp.nStepsTaken` を 1 ずつ増やす。`solverStatsTmp` を 0 に戻すのは `resetSolverStats` の 193 行（初期化）だけ。本文を取得）。
