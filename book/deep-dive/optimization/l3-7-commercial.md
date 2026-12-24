# L3-7 商用ツールの対応表

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-1](l1-1-sweep-and-doe.md)、[L1-4](l1-4-search-methods.md)、[L1-5](l1-5-gradient-methods.md)、[L2-1](l2-1-least-squares-qr-svd.md)。Modelica か Simulink のツールを 1 つ使った経験
- 読む時間: 約 30 分
- ここで分かること:
  - Dymola・Modelon（OPTIMICA Compiler Toolkit と Modelon Impact）・MATLAB / Simulink・Wolfram System Modeler の公式の公開文書が挙げる、掃引・感度・較正・最適化の機能の名前と算法の名前
  - それらが、この教材のどのページの方法に当たるか。当たらない部分
  - 公式の文書が取れなかったもの、機能の名前が見つからなかったもの

## 先に断ること

このページは、各ツールの公式のドメインにある、ログイン無しで読める公開文書が書いていることだけを並べます。商用ツールは 1 つも実行していません（すべて未実行）。この教材で動かしたのは OpenModelica で、掃引・感度・動的最適化は [L3-1](l3-1-omc-override-sweep.md)・[L3-3](l3-3-omc-forward-sensitivity.md)・[L3-4](l3-4-omc-optimize.md) にあります。このページに、商用ツールの実験の数字はありません。

文書は `curl -sL` で本文を取得し、表の語句を grep で確かめました（確認日は出典の節）。PDF は文字の抽出で読み、図は見ていません。その印は（一部）です。版の表示がある文書は版を書き、無いものは「版は不明」と書きます。価格・優劣・推奨は書きません。文書に項目がないときは「記述なし」で、機能がないという意味ではありません。表の元は [`commercial.csv`](../../../data/optimization-tools-libs/commercial.csv) です。

## Dymola

公式の文書は 3ds.com の 3 つです。User Manual Volume 2（2020x、2019 年 9 月）[478]、製品の紹介のページ（版は不明）[744]、Dymola 2018 向けの解析の文書 [477] です。[477] には掃引・最適化・較正の語がありませんでした（図は見ていません）。Volume 2 の設計最適化の章は、旧実装の記述を削除済みで、新しいライブラリの手引きは「ライブラリの中にある」と書くだけです [478]。その手引きは取得していないので、最適化の算法の名前は【未確認】です。

掃引は、スクリプトか Python からも呼べると製品の紹介は書きます [744]。L1-1 の格子の掃引と同じ形で、結果の見せ方（軌跡か終点、2 つなら曲面）まで機能に含まれています [744]。

| 機能の名前 | 公式の記述 | 出典 |
| --- | --- | --- |
| `sweepParameter`・`sweepTwoParameters`・`sweepManyParameters` | 1・2・多数のパラメータの掃引（Design.Experimentation）。2019 年の GUI は、変数をドラッグして指定する。全関数が既定で全コアに並列 | [478]（一部）・[744]（本文） |
| `perturbParameters` | 公称値のまわりに摂動を与えたときの応答 | [478]（一部） |
| `MonteCarloAnalysis` | 不確かなパラメータに `randomNormal` などの分布（平均・標準偏差）を与え、観測する変数の分布を出す | [478]（一部） |
| `Design.Calibration.calibrate` | 較正と検証の主関数。脚注に、最適化の方法は「正則化つきの最小二乗」で、冗長な調整パラメータで止まらないため、とある | [478]（一部） |
| `checkCalibrationSensitivity`・`staticCalibrate`・`calibrateSteadyState` | 調整パラメータを較正できるかの検査、静的な較正、定常の較正 | [478]（一部） |
| 設計最適化 | 旧 Design.Optimization（Optimization 1.0）と、新しい Optimization 2.x のライブラリがある。複数の基準・複数のケースでパラメータを調整する | [478]（一部）・[744]（本文） |

## Modelon（OCT と Modelon Impact）

OCT は Modelon Impact の計算エンジンです。Help Center v10.27.0 の文書です。最適化の算法は 2 つで、勾配を使う選点法と、導関数を使わない Nelder–Mead 法です。公式は、DAE で不連続が無ければ前者、モデルが大きくパラメータが少なく不連続があれば後者、と使い分けを書きます [745]。L1-4 の「勾配が信頼できないときは値の比較だけで進む」と同じ考え方です。

| 機能の名前 | 公式の記述 | 出典 |
| --- | --- | --- |
| 動的最適化（`LocalDAECollocationAlg`） | 既定の算法。直接選点法で、CasADi が導関数、IPOPT が非線形計画。DAE で不連続が無いときに使う。`n_e` 50、`n_cp` 3、`discr` は LGR（Radau）が既定 | [745]（本文） |
| 導関数を使わない較正 | FMU を使い、Nelder–Mead 法に頼る。大規模で、パラメータが少なく、不連続や混合の要素があるときに使う。他のツールの FMU にも使える | [745]（本文） |
| Calibration ライブラリ（Modelon Impact） | 実装は Nelder–Mead 法だけ。beta 版で、時間依存の較正は未対応（最後の点だけを比べる） | [746]（本文） |
| パラメータ掃引（Modelon Impact） | Value・Range・Choices を選ぶ。全組合せが実行され、数が急に増える | [747]（本文） |

## MATLAB / Simulink

R2026b の表示がある文書です。Simulink Design Optimization は、要件を制約つきの最小化に変換し、モデルを繰り返しシミュレーションして、パラメータを動かします [749]。算法は `Method` で選び、勾配を使うもの（`fmincon`・`lsqnonlin`）と使わないもの（`fminsearch`・`patternsearch`）に分かれます [750]。

| 機能の名前 | 公式の記述 | 出典 |
| --- | --- | --- |
| Simulink Design Optimization | Parameter Estimator・Response Optimizer・Sensitivity Analyzer。Monte Carlo と実験計画で設計空間を調べる | [748]（本文） |
| パラメータ推定の最適化法 | 4 つ。Nonlinear Least Squares（`lsqnonlin`。残差のベクトルが要り、時間軸が固定）、Gradient Descent（`fmincon`）、Simplex Search（`fminsearch`。Nelder–Mead 法）、Pattern Search（`patternsearch`） | [759]（本文） |
| `sdo.optimize` の `Method` | `fmincon`（最適化の既定）、`lsqnonlin`（パラメータ推定の既定）、`fminsearch`、`patternsearch`、`paretosearch`、`surrogateopt` | [750]（本文） |
| 勾配の作り方 | 数値の摂動。刻みは eps の 3 乗根 × max(x の絶対値, x_typical/10)。積分の許容誤差に合わせて大きい、と書く | [749]（本文） |
| `sdo.sample` | 格子は既定で全組合せ（exhaustive）。`lhs` でラテン超方格 | [751]（本文） |
| Optimization Toolbox | `fminsearch`・`fminunc`・`fmincon`・`lsqnonlin`・`lsqcurvefit`・`linprog`・`quadprog`。`fmincon` は最小二乗・線形・二次の計画には勧めない | [752]（本文） |
| Global Optimization Toolbox | `GlobalSearch`・`MultiStart`・`patternsearch`・`surrogateopt`・`ga`・`particleswarm` | [753]（本文） |
| `gamultiobj` | 制御つきエリート戦略の遺伝的アルゴリズム。NSGA-II の変種 | [754]（本文） |

## Wolfram System Modeler

Wolfram 言語の関数で、System Modeler のモデルを扱います。専用の「較正」の機能は、読んだ文書に見つかりませんでした。感度と当てはめの関数（`FindFit`・`NMinimize`）を組み合わせる例が、感度の文書にあります [756]。

| 機能の名前 | 公式の記述 | 出典 |
| --- | --- | --- |
| `SystemModelParametricSimulate` | パラメータを引数にして応答を出す。2018 年（11.3）導入、2022 年（13.2）更新。例に、`NMaximize` で最適な投擲の値を探すものがある | [755]（本文） |
| `SystemModelSimulateSensitivity` | パラメータへの感度。`Method -> {"Sensitivity" -> "WSM"}` は、状態の感度を CVODES で計算する。`FindFit` の差分の勾配と比べる例がある | [756]（本文） |
| `NMinimize` | `NelderMead`・`DifferentialEvolution`・`SimulatedAnnealing`・`RandomSearch`。`RandomSearch` は複数のランダムな初期点の最良の局所最小 | [757]（本文） |
| `FindFit` | `LevenbergMarquardt`・`Newton`・`QuasiNewton`・`ConjugateGradient`・`PrincipalAxis`・`NMinimize` | [758]（本文） |

## この教材の方法との対応

次の表は、方法の名前と系統の対応です。同じ入力から同じ数字が出るかは確かめていません。名前が似ていても、中身が同じとは限りません（`gamultiobj` が NSGA-II の変種であるように）。公式の文書が算法の名前まで書いているものだけを、算法の列に使いました。名前を書かない機能（Dymola の設計最適化、Modelon Impact の掃引の並べ方）は、機能の名前までです。

| この教材 | 当たる機能の名前 | 注意 |
| --- | --- | --- |
| [L1-1](l1-1-sweep-and-doe.md) 格子の掃引 | Dymola の `sweepParameter` 系、Modelon Impact のパラメータ掃引、`sdo.sample` の exhaustive、`SystemModelParametricSimulate` | どれも全組合せで、点の数は積で増える |
| [L1-1](l1-1-sweep-and-doe.md) ラテン超方格 | `sdo.sample` の `lhs` | ほかの 3 つの文書に記述なし |
| [L1-2](l1-2-sensitivity.md)・[L2-3](l2-3-adjoint.md) 感度 | `perturbParameters`、`SystemModelSimulateSensitivity`（CVODES）、Sensitivity Analyzer | `perturbParameters` が差分かは読んだ文書にない。CVODES は前進感度。Morris・Sobol に当たる名前は読んだ文書にない |
| [L1-3](l1-3-identification.md)・[L2-1](l2-1-least-squares-qr-svd.md) 同定 | `calibrate`（正則化つき最小二乗）、`lsqnonlin`、`FindFit`、Modelon の Calibration | `calibrate` の脚注は [L2-1](l2-1-least-squares-qr-svd.md) のティホノフ正則化と同じ系統。Modelon は Nelder–Mead 法 |
| [L1-4](l1-4-search-methods.md) Nelder–Mead 法 | `fminsearch`、導関数を使わない較正、`NMinimize` の `NelderMead` | 停止基準は読んでいない |
| [L1-5](l1-5-gradient-methods.md) 差分の勾配 | `fmincon` の数値の摂動 | 刻みが eps の 3 乗根という型は、[L1-2](l1-2-sensitivity.md) の中心差分の目安と同じ |
| [L1-6](l1-6-global-methods.md) 大域的な方法 | `GlobalSearch`・`MultiStart`・`patternsearch`・`ga`、`NMinimize` の `DifferentialEvolution` と `RandomSearch` | `RandomSearch` は多スタートに当たる |
| [L1-7](l1-7-pareto-front.md)・[L2-8](l2-8-nsga2.md) 多目的 | `paretosearch`、`gamultiobj` | `gamultiobj` は NSGA-II の変種で、そのものではない |
| [L1-8](l1-8-monte-carlo.md) Monte Carlo | `MonteCarloAnalysis`、Design Optimization の Monte Carlo | 乱数の種の記述は読んでいない |
| [L2-2](l2-2-kkt-sqp-interior-point.md) 制約つき | `fmincon`、IPOPT | `fmincon` の算法の名前は読んでいない |
| [L2-7](l2-7-shooting.md)・[L3-4](l3-4-omc-optimize.md) 選点法 | OCT の直接選点法（LGR） | [L3-4](l3-4-omc-optimize.md) の OpenModelica も選点法と Ipopt |
| [L2-6](l2-6-gp-bo.md) ベイズ最適化 | `surrogateopt`（代理モデル） | ガウス過程の方法かは読んでいない |

## 入れなかったもの

- MapleSim: 取得した設定の文書と製品の紹介のページに、掃引・最適化・較正の機能の名前が見つかりませんでした。表に入れません。別のページ（Maple のヘルプなど）は [L3-10](l3-10-commercial-more.md) が読みました。
- SimulationX・Amesim: S136 で公式の公開文書が取れませんでした。その後 [L3-10](l3-10-commercial-more.md) が Amesim の公開ページを読みました。SimulationX は 403 で未取得のままです。
- Dymola の Optimization 2.x の手引き: ライブラリの中にあり、公開の文書を取得できていません。

## 数値例（この教材で実行したもの）

新しい実験はありません。表の機能の名前は公式の文書の語で、未実行です。表の元の `data/optimization-tools-libs/commercial.csv` と、ページの表は照合します。

```bash
python3 -m unittest tests/test_optimization_tools_tables.py   # 表の行と出典・CSV の一致（通信しない）
```

## よくある誤り

- 「`calibrate` は Gauss–Newton 法」: 脚注は「正則化つきの最小二乗」とだけ書きます [478]。算法の名前は確かめていません。
- 「Modelon の較正は勾配を使う」: Calibration ライブラリは Nelder–Mead 法だけです [746]。勾配を使うのは動的最適化（IPOPT）です [745]。
- 「`gamultiobj` は NSGA-II」: 文書は「NSGA-II の変種」と書きます [754]。L2-8 の自作と同じ結果が出るとは言えません。
- 「`sdo.optimize` は常に `fmincon`」: 最適化は `fmincon`、パラメータ推定は `lsqnonlin` が既定です [750]。

## もっと深く

- 関連: [L3-6 SciPy・SALib・pyDOE・Optuna の対応表](l3-6-py-libs.md)、[L3-4 OpenModelica の動的最適化](l3-4-omc-optimize.md)、[ソルバーの L3-2](../solvers/l3-2-other-tools.md)（ソルバーの名前）、[L3-10](l3-10-commercial-more.md)（Amesim・MapleSim の追加分）
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-17。商用ツールは実行していない。
- [477] [Dymola: Analyzing numeric integration（3ds.com）](https://www.3ds.com/fileadmin/PRODUCTS/CATIA/DYMOLA/PDF/Dymola-analyzing-numeric-integration.pdf)（確認日 2026-12-17。Dymola 2018 向け。掃引・最適化・較正の語を探したが無かった。PDF の文字抽出、図は見ていない）。
- [478] [Dymola User Manual Volume 2（3ds.com）](https://www.3ds.com/fileadmin/PRODUCTS/CATIA/DYMOLA/PDF/Dymola-user-manual-volume-2.pdf)（確認日 2026-12-17。2020x。Model Experimentation・Model Calibration・Design Optimization の節を読んだ。PDF の文字抽出、図は見ていない）。
- [744] [Dymola Model Design Tools（3ds.com）](https://www.3ds.com/products/catia/dymola/model-design-tools)（確認日 2026-12-17。製品の紹介で、手引きではない。版は不明。本文を取得）。
- [745] [Modelon Help Center: OPTIMICA Compiler Toolkit](https://help.modelon.com/latest/reference/oct/)（確認日 2026-12-17。Help Center v10.27.0。本文を取得）。
- [746] [Modelon Help Center: Calibration](https://help.modelon.com/latest/library_documentation/users_guide/calibration/general_information/)（確認日 2026-12-17。本文を取得）。
- [747] [Modelon Help Center: Parameter sweeps](https://help.modelon.com/latest/articles/how_to_parameter_sweep/)（確認日 2026-12-17。本文を取得）。
- [748] [MathWorks: Get Started with Simulink Design Optimization](https://www.mathworks.com/help/sldo/getting-started-with-simulink-design-optimization.html)（確認日 2026-12-17。R2026b。本文を取得）。
- [749] [MathWorks: How the Optimization Algorithm Formulates Minimization Problems](https://www.mathworks.com/help/sldo/ug/how-the-optimization-algorithm-formulates-minimization-problems.html)（確認日 2026-12-17。R2026b。本文を取得）。
- [750] [MathWorks: sdo.OptimizeOptions](https://www.mathworks.com/help/sldo/ref/sdo.optimizeoptions.html)（確認日 2026-12-17。R2026b。本文を取得）。
- [751] [MathWorks: sdo.sample](https://www.mathworks.com/help/sldo/ref/sdo.sample.html)（確認日 2026-12-17。R2026b。本文を取得）。
- [752] [MathWorks: Optimization Decision Table](https://www.mathworks.com/help/optim/ug/optimization-decision-table.html)（確認日 2026-12-17。R2026b。本文を取得）。
- [753] [MathWorks: Table for Choosing a Solver](https://www.mathworks.com/help/gads/table-for-choosing-a-solver.html)（確認日 2026-12-17。R2026b。本文を取得）。
- [754] [MathWorks: gamultiobj](https://www.mathworks.com/help/gads/gamultiobj.html)（確認日 2026-12-17。R2026b。本文を取得）。
- [755] [Wolfram: SystemModelParametricSimulate](https://reference.wolfram.com/language/ref/SystemModelParametricSimulate.html)（確認日 2026-12-17。本文を取得）。
- [756] [Wolfram: SystemModelSimulateSensitivity](https://reference.wolfram.com/language/ref/SystemModelSimulateSensitivity.html)（確認日 2026-12-17。本文を取得）。
- [757] [Wolfram: NMinimize](https://reference.wolfram.com/language/ref/NMinimize.html)（確認日 2026-12-17。本文を取得）。
- [758] [Wolfram: FindFit](https://reference.wolfram.com/language/ref/FindFit.html)（確認日 2026-12-17。本文を取得）。
- [759] [MathWorks: How the Software Formulates Parameter Estimation as an Optimization Problem](https://www.mathworks.com/help/sldo/ug/optimization-problem-formulation-for-parameter-estimation.html)（確認日 2026-12-17。R2026b。本文を取得）。
- 【未確認】商用ツールの実行結果（未実行）。Dymola の Optimization 2.x の算法。`calibrate` の算法の名前。`fmincon` の算法の名前（`sdo.optimize` の既定の設定）。Modelon の IPOPT の版。Wolfram の `SystemModelSimulateSensitivity` の別の Method。SimulationX・Amesim の公式文書。
