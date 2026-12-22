# L3-7 マスターアルゴリズムと連成の安定

- 段: L3（実装・仕様・ツール別）
- 前提: [25 協調シミュレーションの master](../../chapters/25-cosimulation.md)、[L3-5 FMU Co-Simulation に同梱するソルバー](l3-5-fmu-embedded-solvers.md)、[L2-3 安定領域と A 安定・L 安定](l2-3-stability-regions.md)
- 読む時間: 約 40 分
- ここで分かること:
  - FMI が決めない「つなぐ側」の仕事と、Jacobi 型・Gauss–Seidel 型、入力の保持と外挿による誤差の次数の違い
  - 陽的な連成が発散する境目が、部品のソルバーと入力の扱いで変わること
  - 反復（陰的）連成が状態の巻き戻しを要すること、代数ループの加速、可変の通信刻み

## つなぐ側が決めること

FMI 2.0.5 の 4.1 は、マスター（FMU をつなぐ側）が通信点で出力を集め、入力を求めて配り、次へ進む手順を述べます。いちばん単純な方式は、通信点の間の入力を通信点の値で凍らせます。FMI はマスターの算法を決めず、部品の側の能力（可変の通信刻み、刻みのやり直し、出力の微分、ヤコビアン）を挙げます [175]。

`fmi2DoStep` は通信点 `tc + h` までちょうど積分します。`fmi2Discard` が返ったら刻みを縮めて再試行できますが、やり直しは刻みの始めに `fmi2GetFMUState` で状態を記録したときだけで、`fmi2SetFMUState` で戻します [368]。FMI 3.0.2 は、通信点の代数ループを get・set の並びでは解けず、`fmi3SetFMUState` で戻して `fmi3DoStep` をやり直すと書きます [369]。この教材の FMU は、書き出したものも C 製の熱 FMU も状態を戻せず（`canGetAndSetFMUstate` が false。L3-5）、以下の反復はできません。

## Jacobi 型と Gauss–Seidel 型

総説は、Jacobi 型を「全部品が時刻 t の値を交換し、次の通信点まで独立に進む」方式、Gauss–Seidel 型（逐次、zig-zag）を「順序を決め、後の部品が先の部品の t+H の値を受ける」方式と整理します。後者は入力の補間ができて精度が上がり、並列性が下がります。固定点反復の方式は一般に安定性がよく、Gauss–Seidel 型は順序が適切（質量の大きい部品を先）なら少しよく、ブラックボックスの部品には反復が無難ですが、巻き戻しが要り費用が高くなりえます [540]。

ここからは自作の実験です（FMU ではない標準ライブラリの Python）。25 章の、熱容量 1e6 と 4e6 J/K を G = 100 W/K で結んだ 2 状態の系を、1 状態ずつの 2 つの部品に分けました。部品は 1 刻みの間を厳密に積分するので、誤差は連成だけから出ます（Euler の部品も別に調べます）。

## 通信刻みと外挿

表は、16000 s までの通信点での最大誤差（K）です。「保持」は入力を刻みの始めの値で凍らせ、「1 次外挿」は直前 2 点から直線で延ばします（最初の刻みだけ保持）。「外挿と補間」は、Gauss–Seidel 型で先の部品が外挿、後の部品が先の部品の始めと終わりの値の補間を使います。最後の列は次の節の反復の連成です。

| H（s） | 刻み数 | Jacobi 保持 | Gauss–Seidel 保持 | Jacobi 1 次外挿 | 外挿と補間 | 反復 |
| --- | --- | --- | --- | --- | --- | --- |
| 4000 | 4 | 0.3186 | 0.393 | 0.1976 | 0.1789 | 0.02511 |
| 2000 | 8 | 0.1547 | 0.2022 | 0.05437 | 0.05172 | 0.006272 |
| 1000 | 16 | 0.07626 | 0.1024 | 0.01427 | 0.01392 | 0.001568 |
| 500 | 32 | 0.03788 | 0.05155 | 0.003658 | 0.003612 | 0.0003919 |
| 250 | 64 | 0.01887 | 0.02586 | 0.0009259 | 0.0009201 | 9.798e-5 |
| 傾き（500 s と 250 s） | | 1.00 | 1.00 | 1.98 | 1.97 | 2.00 |

保持は 1 次、外挿と補間は 2 次です。FMI は入力の微分を渡す `fmi2SetRealInputDerivatives` と、出力の微分を読む `fmi2GetRealOutputDerivatives` を用意し、能力は `canInterpolateInputs`・`maxOutputDerivativeOrder` が示します [368]、[132]。L3-5 の表で、書き出した FMU は `true` と 1、C 製は false と 0 です。ソースでは `fmi2DoStep` が入力を 1 階微分で外挿します [927]。preCICE の時間補間は、serial-explicit では 2 番目の参加者だけ（表の「外挿と補間」の形）、parallel-explicit では使えません [544]。

## 陽的連成が発散する境目

部品が安定でも連成は不安定になりえます。表は、結合の強さの尺度 `λH`（λ = G(1/C1 + 1/C2) = 1.25e-4 1/s）の上限です。熱容量の比 C2/C1 を振り、一歩の写像の最大固有値の大きさが 1 を超える所を探しました。

| 方式（列は C2/C1） | 1 | 4 | 16 | 100 |
| --- | --- | --- | --- | --- |
| Jacobi 型、部品は Euler 1 回 | 2.00 | 2.00 | 2.00 | 2.00 |
| Gauss-Seidel 型、部品は Euler 1 回 | 4.00 | 6.25 | 2.29 | 2.04 |
| Jacobi 型、部品は厳密、1 次外挿 | 2.00 | 2.67 | 6.29 | 20 まで限界なし |
| Jacobi 型、部品は厳密、保持 | 20 まで限界なし | 20 まで限界なし | 20 まで限界なし | 20 まで限界なし |
| Gauss-Seidel 型、部品は厳密、保持 | 20 まで限界なし | 20 まで限界なし | 20 まで限界なし | 20 まで限界なし |
| Gauss-Seidel 型、部品は厳密、外挿と補間 | 20 まで限界なし | 20 まで限界なし | 20 まで限界なし | 20 まで限界なし |

- 部品が Euler 1 回の Jacobi 型は、比によらず `λH < 2` です。05 章の陽 Euler の限界と同じです。25 章の値では H < 16000 s で、G が 10 倍なら 1600 s です。
- 部品が Euler の Gauss–Seidel 型の限界は、両部品の `G H/C` を a1・a2 として `|(1 - a1)(1 - a2)| < 1` から出ます。この式の値は表と小数 2 桁で一致しました。順序が効くのは熱容量が近いときで、比が大きいと 2 に戻ります。
- 部品が厳密なら、保持の方式は 20 まで限界が見つかりません。1 次外挿の Jacobi 型には限界があり、精度を上げた分だけ余裕が減ります。

## 反復（陰的）連成と巻き戻し

1 刻みを、収束するまで保存した状態から繰り返します。入力は始めの値と終わりの推定値の間の直線で、終わりの値に依るので、総説が言う、状態をまたぐ代数ループの形になります [540]。

| H（s） | 最大誤差（K） | Jacobi 型の回数（平均 / 最大） | Gauss–Seidel 型の回数（平均 / 最大） |
| --- | --- | --- | --- |
| 4000 | 0.02511 | 10.25 / 11 | 6 / 6 |
| 2000 | 0.006272 | 8 / 8 | 5 / 5 |
| 1000 | 0.001568 | 6.875 / 7 | 4.812 / 5 |
| 500 | 0.0003919 | 6 / 6 | 4 / 4 |
| 250 | 9.798e-5 | 5 / 5 | 4 / 4 |

収束させれば 2 つの型は同じ解で、誤差は傾き 2 です。Gauss–Seidel 型の回数が少ないのは、この線形な系では 1 回の縮み方が 2 つの依存の積（Jacobi 型はその平方根）になるためと考えられます（筆者の整理）。FMU では刻みの前に状態を保存し、反復のたびに戻します。preCICE では `requiresWritingCheckpoint` が時間窓の最初に、`requiresReadingCheckpoint` が収束しなかった反復の後に真になり、同じ入力なら同じ出力になるまで状態を保存する必要があります [542]。

## 代数ループと加速

25 章の `q = G (T1 - Ts)`、`Ts = T2 + Rs q` を `q = 0` から反復し、相対誤差 1e-9 までの回数です（60 回で届かなければ「収束せず」）。

| G·Rs | 単純な固定点 | 一定の緩和（ω = 0.25） | Aitken 型 |
| --- | --- | --- | --- |
| 0.5 | 30 回 | 45 回 | 2 回 |
| 2 | 収束せず | 15 回 | 2 回 |
| 10 | 収束せず | 収束せず | 2 回 |

単純な固定点は G·Rs > 1 で発散し、緩和は `ω < 2/(1 + G·Rs)` が要ります（10 なら 0.18 未満）。Aitken 型は残差から緩和の係数を決める自作の素朴な形で、この 1 変数の線形な問題では 2 回で当たります（一般には限りません）。preCICE の文書は、加速なしの陰的連成は単純な固定点反復で、陽的連成と同じ安定性の問題を持つと書きます。加速には一定の緩和、Aitken、準 Newton の IQN-ILS（Anderson 加速）と IQN-IMVJ（一般化 Broyden）があり、並列では Aitken は勧められません [543]、[541]。OMSimulator の開発版の文書には `--algLoopSolver`（`fixedpoint`・`kinsol`、既定 `kinsol`）があります [546]。

## 可変の通信刻み

刻みを誤差から決めるには見積もりが要ります。総説は、Richardson 外挿が使えるのは部品が巻き戻しと状態の保存・復元を持つときだけで、ほかに入力の外挿の次数の比較、Milne の方法などがあると整理します [540]。ここでは、状態を保存し、H の 1 刻みと H/2 の 2 刻みを比べて採否と次の H を決めました（保持、Gauss–Seidel 型）。

| 局所の許容誤差（K） | 採用 | 棄却 | 評価数 | 最大誤差（K） | 同じ評価数の固定刻みの誤差（K） | 最大の H（s） |
| --- | --- | --- | --- | --- | --- | --- |
| 0.01 | 12 | 0 | 36 | 0.06992 | 0.04586 | 2259 |
| 0.001 | 32 | 0 | 96 | 0.02396 | 0.01726 | 800.1 |
| 0.0001 | 99 | 1 | 300 | 0.007799 | 0.00553 | 275.3 |

1 回の試行が 3 評価です。この滑らかな減衰では、同じ評価数の固定刻みのほうが誤差が小さく、可変の利点は出ませんでした。許容誤差は局所、最大誤差は全体の値です。急な変化のある問題は測っていません。

## 道具の側

SSP は構造の記述で、実行は読む道具の仕事です（24 章。この教材は実行していません）。FMPy 0.3.26 の `simulate_ssp` のソースは、固定の刻みで全部品に `doStep` を呼び、そのあとで接続の値を移します [545]。入力は前の刻みの出力なので Jacobi 型の保持に当たります（筆者の読み）。OMSimulator は、弱結合の系（`oms_system_wc`）で可変刻みのマスターを使い、強結合の系（`oms_system_sc`）は CVODE を使うと文書が書きます [547]。preCICE は直列／並列、陽／陰を選び、時間窓の副刻みは各ソルバーが決めます [541]。

## 数値例（この教材で実行したもの）

表は、手元の標準ライブラリの Python（2026-12-17）の出力です。FMU・FMPy・preCICE・OMSimulator は実行していません。32 章の 0.0127 K と切替のずれの原因は [L3-9](l3-9-borrowing-solvers.md) にあります。

```bash
python3 src/Python/figures/fig_solver_cosim.py      # data/solver-cosim/ の CSV と図を作る（数秒）
python3 -m unittest tests/test_solver_cosim.py
```

![通信刻み H と最大誤差の log10。保持は傾き 1、外挿・補間・反復は傾き 2](../../../data/solver-cosim/coupling_error.svg)

値は [`data/solver-cosim/`](../../../data/solver-cosim/explicit_error.csv) にあります。

## よくある誤り

- 「Gauss–Seidel 型は Jacobi 型より必ず正確」: 保持では逆でした（1000 s で 0.1024 K と 0.07626 K）。確認: 両方を測ります。
- 「外挿すれば安定性も上がる」: Jacobi 型では限界が現れました。確認: `λH` を振ります。
- 「陰的連成は、どの FMU でもできる」: 状態を戻せないものはできません。確認: `canGetAndSetFMUstate`。

## もっと深く

- 前のページ: [L3-6 他の FMU 形式とソルバー](l3-6-other-fmu-types.md)
- 次のページ: [L3-8 他の CAE でのソルバーの役割](l3-8-solver-in-other-cae.md)
- 次: [L3-9](l3-9-borrowing-solvers.md)

## 出典

- 確認日: 2026-12-17。実験は手元で実行（2026-12-17）。
- [132] [FMI 2.0.5 Co-Simulation のスキーマ](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_3_co-simulation_schema.adoc)（確認日 2026-12-17。`canInterpolateInputs`・`maxOutputDerivativeOrder` の能力フラグ。本文を取り直した）。
- [175] [FMI 2.0.5 Co-Simulation の数式](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_1_co-simulation_math.adoc)（確認日 2026-12-17。マスターの手順とマスターが決まらないこと、部品の能力の例。本文を取り直した）。
- [368] [FMI 2.0.5 Co-Simulation の API](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_2_co-simulation_api.adoc)（確認日 2026-12-17。`fmi2DoStep`、`fmi2Discard` とやり直し、入力・出力の微分。本文を取り直した）。
- [369] [FMI 3.0.2 Co-Simulation の API](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_2_co-simulation_api.adoc)（確認日 2026-12-17。代数ループは get・set の並びで解けず、`fmi3SetFMUState` で戻して `fmi3DoStep` をやり直す。本文を取り直した）。
- [540] [Gomes ほか, Co-simulation: State of the Art（arXiv 版 PDF）](https://arxiv.org/pdf/1702.00686)（確認日 2026-12-17。Jacobi 型と Gauss–Seidel 型、安定性、状態をまたぐ代数ループ、Richardson 外挿と巻き戻し。arXiv 版の PDF（157 ページ）を mutool で文字に抽出し、該当節を読んだ。図表は見ていない。該当節を取得（一部））。
- [541] [preCICE 文書: Coupling scheme configuration（141 番と同じ文書）](https://precice.org/docs/configuration/basics/coupling/)（確認日 2026-12-17。直列・並列、陽的・陰的、時間窓、加速なしの陰的連成に利益が無いこと。本文を取得）。
- [542] [preCICE 文書: Step 6 – Implicit coupling](https://precice.org/docs/couple-your-code/step-by-step/implicit-coupling/)（確認日 2026-12-17。チェックポイントの書き込み・読み込み、同じ入力なら同じ出力になる条件。本文を取得）。
- [543] [preCICE 文書: Acceleration configuration](https://precice.org/docs/configuration/basics/acceleration/)（確認日 2026-12-17。加速なしの陰的連成は単純な固定点反復、一定の緩和・Aitken・IQN-ILS・IQN-IMVJ。本文を取得）。
- [544] [preCICE 文書: Waveform iteration for time interpolation of coupling data](https://precice.org/docs/couple-your-code/advanced/waveform/)（確認日 2026-12-17。時間補間が使える連成方式の表（serial-explicit は 2 番目の参加者だけ）。本文を取得）。
- [545] [FMPy v0.3.26 src/fmpy/ssp/simulation.py](https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/ssp/simulation.py)（確認日 2026-12-17。`simulate_ssp` の固定刻みの手順（全部品に doStep、そのあとで接続の値を移す）。本文を取得）。
- [546] [OMSimulator 文書（master）: OMSimulator（コマンドラインのフラグ）](https://openmodelica.org/doc/OMSimulator/master/OMSimulator/UsersGuide/html/OMSimulator.html)（確認日 2026-12-17。`--algLoopSolver`（fixedpoint・kinsol、既定 kinsol）、`--master`、`--maxLoopIteration`。版は v3.0.0.post258-g26336ef の開発版。本文を取得）。
- [547] [OMSimulator 文書（master）: OMSimulatorLib（API）](https://openmodelica.org/doc/OMSimulator/master/OMSimulator/UsersGuide/html/OMSimulatorLib.html)（確認日 2026-12-17。`oms_system_wc` と `oms_system_sc` の許容誤差の使い方（弱結合は可変刻みのマスター、強結合は CVODE）。本文を取得）。
- [927] [OpenModelica v1.27.2 `fmu2_model_interface.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/fmi/export/openmodelica/fmu2_model_interface.c)（確認日 2026-12-23。`fmi2SetRealInputDerivatives`（2149〜2183 行）が 1 階の微分を `input_real_derivative` に保存し（2 階以上は `fmi2Error`）、`fmi2DoStep` の 2300 行・2376 行が `入力 + 微分 × dt` を入力に設定する。本文を取得）。
- 【未確認】総説の ACM 版（51(3)、2018）の本文（読んだのは arXiv 版の PDF）。FMI 2.0.5 の節番号は原文の見出しの並びから数えた。書き出した FMU に入力の微分を渡して動かした結果（ソースの読みだけ。FMU は未実行）。FMPy の `simulate_ssp` と OMSimulator の弱結合のマスターの実行結果。
