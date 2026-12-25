# 最適化・スイープ・同定の掘り下げ資料（入口）

モデルを繰り返し動かして、**調べる**（掃引・実験計画・感度・不確かさ）、**合わせる**（パラメータ推定・同定）、**決める**（最適化・制御）ための資料の入口です。大学入学レベルの外観は章にあり、この資料は、その先を知りたくなったときに、必要なページだけ降りて読むためのものです。上から順に読む必要はありません。各ページの冒頭に、前提と「ここで分かること」を書いています。

資料の位置づけと、段（L0〜L3）・ページの型は [掘り下げ資料とは](../README.md) にあります。ここでの段の割り当ては、その README の定義にそろえています（後の「段の読み替え」）。

ほかの掘り下げ資料: 機器と建物の式は [熱流体・設備の物理](../hvac/index.md)、Modelica の書き方と診断の読み方は [Modelica 言語と道具](../language/index.md)（計画中。書いたページだけが読めます）にあります。

## 知りたいことから降りる

| 知りたいこと | 読むページ |
| --- | --- |
| パラメータを 2 つ以上動かす（スイープ）と、何回計算することになるか | [L1-1 パラメータスイープと実験計画](l1-1-sweep-and-doe.md) |
| 計算が失敗した点は、どう記録するか | [L1-1](l1-1-sweep-and-doe.md)（失敗した実行の節） |
| 格子をやめて、少ない点で広く調べる（実験計画）には | [L1-1](l1-1-sweep-and-doe.md)（ラテン超方格の節） |
| 微分の刻みはいくつにするか。小さいほど良いか | [L1-2 感度解析の入口](l1-2-sensitivity.md) |
| どのパラメータが効くか。5 つのうち後回しにできるのは | [L1-2](l1-2-sensitivity.md)（Morris の節） |
| 測定からモデルのパラメータを求めるには | [L1-3 パラメータ推定（同定）の入口](l1-3-identification.md) |
| 窓を短くすると、なぜ推定が決まらなくなるか | [L1-3](l1-3-identification.md)（条件数の節） |
| 当てはまりが良いのに、予測が外れるのはなぜか | [L1-3](l1-3-identification.md)（過適合の節） |
| 最適化の方法は、何をどう選ぶか。導関数を使わない探索は | [L1-4 最適化の方法の地図](l1-4-search-methods.md) |
| 変数の単位が桁違いだと、なぜ遅いか | [L1-4](l1-4-search-methods.md)（Nelder–Mead 法の節） |
| 微分を差分で作るとき、積分の許容誤差と刻みの関係は | [L1-4](l1-4-search-methods.md)（数値雑音の節） |
| 勾配を使う方法（最急降下・ニュートン法・BFGS）は、何回で収束するか | [L1-5 勾配を使う最適化](l1-5-gradient-methods.md) |
| 制約の乗数は何を表すか。罰則法・SQP・内点法はどう違うか | [L2-2 KKT 条件と逐次二次計画法・内点法](l2-2-kkt-sqp-interior-point.md) |
| 正規方程式は、どこで精度を失うか。同定できない向きはどう見つけるか | [L2-1 最小二乗の QR 分解と特異値分解](l2-1-least-squares-qr-svd.md) |
| 谷が複数あるとき、最適を見つけたと言えるか | [L1-6 大域的な方法](l1-6-global-methods.md) |
| 電力量と快適性のように両立しない目的（多目的）は、どう選ぶか。重み λ で取れない設計はあるか | [L1-7 重み付き和とパレート前線](l1-7-pareto-front.md) |
| 計算が失敗した点を、探索の目的関数にどう入れるか | [L1-7](l1-7-pareto-front.md)（失敗した実行の節） |
| 入力の不確かさは、どう調べるか。33 章の 1000 回の繰り返しは何か。標本数と誤差の関係は | [L1-8 モンテカルロ法と不確かさ](l1-8-monte-carlo.md) |
| 先を何刻み見る MPC にするか。評価回数はどう増えるか | [L1-9 多ステップの MPC](l1-9-multistep-mpc.md) |
| 感度を微分方程式で出すには。パラメータが 100 個あるとき、勾配は何回の計算で出るか | [L2-3 前進感度と随伴法](l2-3-adjoint.md) |
| 出力のばらつきを、どのパラメータがどれだけ担うか。標本数はいくつ要るか | [L2-4 Sobol 指数の分散分解](l2-4-sobol.md) |
| 単一射撃と選点法は何が違うか。不安定な系で単一射撃が困るのはなぜか | [L2-7 単一射撃・多重射撃・直接選点法](l2-7-shooting.md) |
| 重いモデルを安い近似（応答曲面）で置き換えるには。どこで外れるか | [L1-10 応答曲面とサロゲートの入口](l1-10-surrogate.md) |
| 計算のコストと再現性。並列にすると何が割れるか。結果が再現するかの確かめ方は | [L1-11 計算コストと再現性](l1-11-cost-reproducibility.md) |
| パラメータを 1 つの値でなく分布で求めるには。観測の雑音を事後分布の幅にするには | [L2-5 ベイズ推定と事後分布](l2-5-bayes.md) |
| 評価が高価なとき、次の点を賢く選ぶには（ベイズ最適化・ガウス過程） | [L2-6 ベイズ最適化とガウス過程](l2-6-gp-bo.md) |
| 設計を 1 つでなく、前線ごと進化計算で求めるには（NSGA-II） | [L2-8 多目的最適化（NSGA-II）](l2-8-nsga2.md) |
| FMU は感度・随伴・状態の保存に対応しているか。掃引で FMU を使い回せるか | [L3-2 FMI の能力フラグと最適化](l3-2-fmi-flags.md) |
| OMPython・OMSens・OMSysIdent・OMOptim は、いま使えるか | [L3-5 OMPython・OMSens・OMSysIdent・OMOptim の現状](l3-5-om-tools.md) |
| SciPy・SALib・pyDOE・Optuna の何が、自作のどれに当たるか | [L3-6 SciPy・SALib・pyDOE・Optuna・pymoo（この版で実行して確かめた）](l3-6-py-libs.md) |
| 同じ問題を自作とライブラリで解くと、解・評価回数・種ごとの幅はどう違うか | [L3-15 自作とライブラリの比較](l3-15-libs-run.md) |
| Dymola・Modelon OCT・MATLAB・Wolfram に、同じ機能はあるか（名前だけ） | [L3-7 商用ツールの対応表](l3-7-commercial.md) |
| 建物の制御の評価（BOPTEST の KPI）と、GenOpt のアルゴリズムは | [L3-8 BOPTEST と GenOpt](l3-8-boptest-genopt.md) |
| 制約つきの問題に解があるか。どの制約が効いているか。違反の許容と、制約の単位は | [L2-9 制約の実務](l2-9-constraints.md) |
| 停止基準は何を見るか。目的関数の単位を変えると、なぜ止まらないか。初期値はいくつ試すか | [L1-12 停止基準・目的関数の単位・初期値](l1-12-stop-scale-start.md) |
| 当てはまったあと、残差・信頼区間・時間順の交差検証で何を確かめるか | [L1-13 同定の妥当性確認](l1-13-validate-fit.md) |
| 同定に使う入力（暖房の出力）は、どう設計するか | [L2-10 最適実験計画](l2-10-experiment-design.md) |
| 不確かな断熱のもとで、設計をどう決めるか（期待値・最悪の場合・確率制約） | [L2-11 不確かさのもとでの最適化](l2-11-uncertain-opt.md) |
| 最適化器の評価を並列に出せるか。1 回が短いと、なぜ遅くなるか | [L3-9 最適化器の並列評価](l3-9-parallel.md) |
| 暖房や機器の入切（0 か 1）を最適にするには。緩和を丸めてよいか | [L2-12 混合整数最適化](l2-12-mixed-integer.md) |
| 雑音のある温度から、測れない熱取得と状態をどう推定するか | [L2-13 状態推定](l2-13-state-estimation.md) |
| 粗いモデルで候補を絞ってよいか。強化学習は MPC とどう違うか | [L1-14 多忠実度と強化学習](l1-14-multifidelity-rl.md) |
| サーモスタットのような切り替えがあると、なぜ勾配が 0 になるか。部品の中のパラメータに感度は出るか | [L1-15 イベントのある目的関数と階層モデルの感度](l1-15-noise-events.md) |
| Amesim・MapleSim・SimulationX には、最適化の機能があるか（公開ページの範囲） | [L3-10 商用ツールの補遺](l3-10-commercial-more.md) |
| 自動微分は随伴法と何が同じか。FMI 3.0 の随伴微分と `tunable` は | [L3-11 自動微分と FMI 3.0](l3-11-ad-fmi3.md) |
| ソルバーの許容誤差や刻みが、最適化や感度に何を起こすか | [ソルバーの資料](../solvers/index.md)（[L1-4 の数値雑音](l1-4-search-methods.md)、[L3-3 の感度の許容誤差](l3-3-omc-forward-sensitivity.md)） |
| OpenModelica で掃引・感度・最適化をするには | [L3-1](l3-1-omc-override-sweep.md)（`-override` の掃引）、[L3-3](l3-3-omc-forward-sensitivity.md)（前進感度）、[L3-4](l3-4-omc-optimize.md)（動的最適化）。手元の omc 1.27.2 で実行（一部は 1.28.0-dev。版は各ページ） |

## 3 つの動詞の地図

| 動詞 | 問い | 話題（T 番号は下の地図） | 章にあるもの | この資料 |
| --- | --- | --- | --- | --- |
| 調べる | 値を変えると結果はどうなるか。何が効くか。結果はどれだけ不確かか | T01 掃引、T02 実験計画、T03 局所感度、T04 大域的感度、T13 不確かさ | 33・36 章 | [L1-1](l1-1-sweep-and-doe.md)、[L1-2](l1-2-sensitivity.md)、[L1-8](l1-8-monte-carlo.md)、[L2-3](l2-3-adjoint.md)、[L2-4](l2-4-sobol.md)、[L3-1](l3-1-omc-override-sweep.md)、[L3-3](l3-3-omc-forward-sensitivity.md)、[L3-2](l3-2-fmi-flags.md)、[L1-15](l1-15-noise-events.md)、[L3-11](l3-11-ad-fmi3.md) |
| 合わせる | 測定にモデルを合わせるには。合っているとは何か | T05 同定、T06 ベイズ推定、T15 検証と妥当性確認 | 33 章 | [L1-3](l1-3-identification.md)、[L1-13](l1-13-validate-fit.md)、[L2-1](l2-1-least-squares-qr-svd.md)、[L2-5](l2-5-bayes.md)、[L2-10](l2-10-experiment-design.md)、[L2-13](l2-13-state-estimation.md)、[L3-5](l3-5-om-tools.md) |
| 決める | どの値にするのが最良か。時間の関数として決めるには | T07〜T12 最適化・多目的・動的最適化・MPC、T14 サロゲート | 28・36 章 | [L1-4](l1-4-search-methods.md)、[L1-5](l1-5-gradient-methods.md)、[L1-6](l1-6-global-methods.md)、[L1-7](l1-7-pareto-front.md)、[L1-9](l1-9-multistep-mpc.md)、[L1-10](l1-10-surrogate.md)、[L1-12](l1-12-stop-scale-start.md)、[L2-2](l2-2-kkt-sqp-interior-point.md)、[L2-6](l2-6-gp-bo.md)、[L2-7](l2-7-shooting.md)、[L2-8](l2-8-nsga2.md)、[L2-9](l2-9-constraints.md)、[L2-11](l2-11-uncertain-opt.md)、[L2-12](l2-12-mixed-integer.md)、[L1-14](l1-14-multifidelity-rl.md)、[L3-4](l3-4-omc-optimize.md) |
| 土台 | 全体の費用と再現性 | T16 計算コスト、T17 再現性 | 16 章 | [L1-1](l1-1-sweep-and-doe.md)、[L1-11](l1-11-cost-reproducibility.md)、[L3-6](l3-6-py-libs.md)、[L3-7](l3-7-commercial.md)、[L3-8](l3-8-boptest-genopt.md)、[L3-9](l3-9-parallel.md)、[L3-10](l3-10-commercial-more.md)、[L3-15](l3-15-libs-run.md) |

どの動詞も、モデルを何度も動かします。回数が増えれば総時間が `N_runs × t_run`（16 章）で伸びるので、どの話題でも「何回動かすか」を数えます。

## 今の章が持っているもの

S122 の調査（`doc/research/optimization-sweep-2026-12-16.md`）が、章と演習の本文・コードを読んで確かめた結果です。章は変えていません。

| 章 | 実際に教えていること | 実際の計算 | この資料での続き |
| --- | --- | --- | --- |
| [36 統合](../../chapters/36-integrated-hvac.md) | R を 1 から 6 K/kW まで動かし、3 方式の電力量と逸脱を比べる。`J = p·E + λ·S2` を λ = 0・1・3・10 で比べる。順位が入れ替わる λ を解く | 掃引は 1 変数。「最適」は 3 方式から J 最小を選ぶ表で、探索はしない | [L1-1](l1-1-sweep-and-doe.md)（2 変数の格子）、[L1-4](l1-4-search-methods.md)（探索）、[L1-7](l1-7-pareto-front.md)（パレート前線） |
| [33 検証・推定](../../chapters/33-validation.md) | 利得の誤差の伝播、1R1C の同定、感度、保存則の残差 | 実際には種を決めて 1000 回繰り返しており、本文は「モンテカルロ法」という語を使っていない（出典の注にだけ 1 回出る）。同定は `tau` を黄金分割で探す 3 パラメータの当てはめ | [L1-2](l1-2-sensitivity.md)（感度の続き）、[L1-3](l1-3-identification.md)（同定の続き）、[L1-8](l1-8-monte-carlo.md) |
| [28 制御](../../chapters/28-controls.md) | PID・オンオフ・1 ステップ MPC | `mpc` は候補 0 と 1 の全探索で、コードの説明文が「制約つき最適化器ではない」と書く | [L1-9](l1-9-multistep-mpc.md)（多ステップ） |
| [22 Python と FMU](../../chapters/22-python-fmu.md) | R = 1・2・3 と不正値 -1 の `parameter_sweep.py` | 失敗を CSV の行に残す 1 変数の掃引 | [L1-1](l1-1-sweep-and-doe.md)（格子へ） |
| [05 数値計算](../../chapters/05-numerics.md) | 刻み `dt` の掃引で誤差と次数を表にする | 刻みの掃引。許容誤差の掃引はない | [ソルバーの資料](../solvers/index.md) |
| [16 ライブラリ比較](../../chapters/16-library-comparison.md) | `N_runs × t_run`。`t_run` の記録は 3 件（条件が違う。ここでは SimpleHouse の 12 s） | 式だけ | [L1-1](l1-1-sweep-and-doe.md)（回数の見積もり）、[L1-11](l1-11-cost-reproducibility.md) |

「最適」の語は 16・17・19 章にもありますが、最適化の方法を教えてはいません。

## 17 の話題の地図

各話題の L0（外観）を 1 行で書きます。L0 は章にあるか、この入口にある 1 行です（新しいページは作りません）。

| 番号 | 話題 | L0（外観） | 読む場所 |
| --- | --- | --- | --- |
| T01 | パラメータスイープ | パラメータを 1 つずつ変えて何度も動かし、結果の変わり方を見る。回数は値の数の積で増える | [L1-1](l1-1-sweep-and-doe.md) |
| T02 | 実験計画法 | 全部の組合せを試せないとき、少ない点で空間を偏りなく覆う配置（要因計画・ラテン超方格・Sobol 列） | [L1-1](l1-1-sweep-and-doe.md) |
| T03 | 局所感度解析 | パラメータを少し変えたときの出力の変化（偏微分）。単位をそろえて比べる | [L1-2](l1-2-sensitivity.md)、[L2-3](l2-3-adjoint.md) |
| T04 | 大域的感度解析 | 全範囲を動かして、出力のばらつきをどのパラメータが担うかを見る | [L1-2](l1-2-sensitivity.md)（Morris）、[L2-4](l2-4-sobol.md)（Sobol） |
| T05 | パラメータ推定・同定 | 測定とモデルの差（残差）の二乗和を最小にする。識別できるか、別のデータでも合うかを確かめる | [L1-3](l1-3-identification.md)、[L2-1](l2-1-least-squares-qr-svd.md)、[L2-10](l2-10-experiment-design.md)（入力の設計） |
| T06 | ベイズ推定 | パラメータを 1 つの値でなく、もっともらしさの分布で表す。事後分布と Metropolis 法の自作まで | [L2-5](l2-5-bayes.md) |
| T07 | 勾配を使う最適化 | 谷を下る。傾きと曲がりを使うと速い。制約つきは SQP・内点法 | [L1-5](l1-5-gradient-methods.md)、[L2-2](l2-2-kkt-sqp-interior-point.md) |
| T08 | 導関数を使わない方法 | 勾配が信頼できないとき、値の比較だけで進む（Nelder–Mead） | [L1-4](l1-4-search-methods.md) |
| T09 | 大域的な方法 | 谷が複数あるとき、多スタートや集団で探す。乱数の種を決める | [L1-6](l1-6-global-methods.md) |
| T10 | ベイズ最適化 | 評価が高価なとき、これまでの結果から次の点を賢く選ぶ | [L2-6](l2-6-gp-bo.md) |
| T11 | 多目的・制約・離散 | 両立しない目的は重み付き和かパレート前線。制約は罰則か領域の制限 | [L1-7](l1-7-pareto-front.md)、[L2-9](l2-9-constraints.md)（制約の実務）、[L2-12](l2-12-mixed-integer.md)（離散の変数） |
| T12 | 動的最適化・MPC | 時間の関数を最適化する。MPC は毎回解き直す制御 | [L1-9](l1-9-multistep-mpc.md)（28・36 章は 1 ステップ）、[L2-7](l2-7-shooting.md) |
| T13 | 不確かさの定量化 | 入力の不確かさを乱数で何度も振り、出力の分布を見る（モンテカルロ法） | [L1-8](l1-8-monte-carlo.md)、[L2-11](l2-11-uncertain-opt.md)（不確かさのもとの最適化） |
| T14 | サロゲートモデル | 重いモデルの代わりに、少数の結果から軽い近似を作る。使える範囲に注意 | [L1-10](l1-10-surrogate.md) |
| T15 | 検証と妥当性確認 | 式を正しく解いたかと、実物に合うかは別 | 33 章、[L1-3](l1-3-identification.md)（分割）、[L1-13](l1-13-validate-fit.md)（残差・区間・交差検証） |
| T16 | 計算コスト・並列 | 総時間は回数 × 1 回の時間。並列は壁時計を割るが計算量は減らない | [L1-1](l1-1-sweep-and-doe.md)、[L1-11](l1-11-cost-reproducibility.md)、[L3-9](l3-9-parallel.md)（最適化器の並列） |
| T17 | 再現性 | 乱数は種と条件を残し、結果を版と一緒に保存する | [L1-1](l1-1-sweep-and-doe.md)、[L1-11](l1-11-cost-reproducibility.md) |

## 段とページの一覧

### 段の読み替え

S122 の調査の構成案は、各話題に外観・中身を追う・実装と仕様と道具・原論文と厳密な数学の 4 段を置いていました。掘り下げ資料の README の定義に合わせて、次のように割り直しています。

| 調査の段 | README の段 | この資料での扱い |
| --- | --- | --- |
| L0 外観（大学入学レベル） | L0（章） | 新しいページは作らない。章（33・36・28・05・16）と、この入口の地図の 1 行 |
| L1 中身を追う（導出・手計算・実験） | L1 もう少し詳しく | L1-1〜L1-15 |
| L3 発展（導出・原論文） | L2 アルゴリズムの中身 | L2-1〜L2-13 |
| L2 実装・仕様・道具 | L3 実装・仕様・ツール別 | L3-1〜L3-11・L3-15（L3-12〜L3-14 は欠番） |

### L1 もう少し詳しく（15 ページ。全部あり）

| ページ | 題 | 内容 | 状態 |
| --- | --- | --- | --- |
| L1-1 | [パラメータスイープと実験計画](l1-1-sweep-and-doe.md) | 格子・組合せの爆発・失敗した実行・ラテン超方格・乱数の種 | あり |
| L1-2 | [感度解析の入口](l1-2-sensitivity.md) | 有限差分の刻みと丸め誤差、Morris の要素効果 | あり |
| L1-3 | [パラメータ推定（同定）の入口](l1-3-identification.md) | ガウス・ニュートン法、条件数と識別可能性、検証データの分割と過適合 | あり |
| L1-4 | [最適化の方法の地図](l1-4-search-methods.md) | 目的関数・制約、黄金分割と Nelder–Mead 法、スケーリング、目的関数の数値雑音 | あり |
| L1-5 | [勾配を使う最適化](l1-5-gradient-methods.md) | 最急降下・ニュートン法・BFGS、直線探索、差分の勾配と停止基準、最小二乗向けの Levenberg–Marquardt 法（制約は名前だけ） | あり |
| L1-6 | [大域的な方法](l1-6-global-methods.md) | 多スタート・差分進化の 1 世代、評価の予算と成功率、種と失敗の再現（焼きなましは名前だけ。SciPy の `dual_annealing` の実行は [L3-15](l3-15-libs-run.md)） | あり |
| L1-7 | [重み付き和とパレート前線](l1-7-pareto-front.md) | 36 章の λ をパレート前線に。支配の判定、重み付き和で取れない点、罰則、失敗した実行の返し方 | あり |
| L1-8 | [モンテカルロ法と不確かさ](l1-8-monte-carlo.md) | 33 章の 1000 回に名前を付ける。回数と精度（`1/√N`）、入力の分布の仮定、1 次近似との比較 | あり |
| L1-9 | [多ステップの MPC](l1-9-multistep-mpc.md) | 予測区間と後退する区間、2^N の爆発、連続の暖房の single shooting、予測区間ごとの評価回数（multiple shooting・選点法は名前まで） | あり |
| L1-10 | [応答曲面とサロゲートの入口](l1-10-surrogate.md) | 2 次の応答曲面（正規方程式）、検証点の誤差、範囲外で外れる例、1 点除外の交差検証（ガウス過程・ニューラルネットは名前まで） | あり |
| L1-11 | [計算コストと再現性](l1-11-cost-reproducibility.md) | 方法ごとの `N_runs`、並列の壁時計、1 行の記録とハッシュ、再現を壊す落とし穴 | あり |
| L1-12 | [停止基準・目的関数の単位・初期値](l1-12-stop-scale-start.md) | 勾配・刻み・目的関数の変化の 3 つの基準が止まる位置、単位を変えると絶対許容が止まらなくなること、49 通りの初期値の成功率 | あり |
| L1-13 | [同定の妥当性確認](l1-13-validate-fit.md) | 残差の自己相関とダービン・ワトソン統計量、信頼区間の被覆、時間順のブロックと交互の交差検証 | あり |
| L1-14 | [多忠実度と強化学習](l1-14-multifidelity-rl.md) | 粗い刻みの順位と絞りの損失、2 段の探索が得になる費用比、表の Q 学習と動的計画法・MPC の比較（外観だけ） | あり |
| L1-15 | [イベントのある目的関数と階層モデルの感度](l1-15-noise-events.md) | サーモスタットの階段と勾配 0、切り替えの時刻を求めても残る段差、OpenModelica の前進感度が部品の中とイベントの後で欠けること | あり |

### L2 アルゴリズムの中身（13 ページ。全部あり）

| ページ | 題 | 内容 | 状態 |
| --- | --- | --- | --- |
| L2-1 | [最小二乗の QR 分解と特異値分解](l2-1-least-squares-qr-svd.md) | 正規方程式の条件数の悪さ（多項式の次数 9 まで）、Householder 法の QR と Jacobi 法の特異値分解、ランク落ちと同定できない向き、ティホノフ正則化 | あり |
| L2-2 | [KKT 条件と逐次二次計画法・内点法](l2-2-kkt-sqp-interior-point.md) | KKT の 4 条件と乗数の意味（差分と照合）、罰則法・拡大ラグランジュ法・SQP・対数障壁、[L3-4](l3-4-omc-optimize.md) の部屋と Ipopt の実行との対応 | あり |
| L2-3 | [前進感度と随伴法](l2-3-adjoint.md) | 感度方程式を手で導き、差分・閉形式・IDA と比較。パラメータ数 N と、モデルを通す回数（差分・前進は N に比例、随伴は一定）。離散の随伴と連続の随伴の勾配の差 | あり |
| L2-4 | [Sobol 指数の分散分解](l2-4-sobol.md) | 1 次指数・全効果指数、Saltelli の標本と推定式、Ishigami 関数で標本数と誤差、36 章の部屋、Morris との使い分け | あり |
| L2-5 | [ベイズ推定と事後分布](l2-5-bayes.md) | 最尤と MAP（ティホノフ）、線形ガウスの事後分布、Metropolis 法の自作（受理率・有効標本数・R̂）、同定できない向きの尾根、信用区間の被覆 | あり |
| L2-6 | [ベイズ最適化とガウス過程](l2-6-gp-bo.md) | ガウス過程回帰（Cholesky）、期待改善量と信頼上限、部屋と Rastrigin で乱択・Nelder–Mead 法・差分進化と比較、長さの尺度と変数の数 | あり |
| L2-7 | [単一射撃・多重射撃・直接選点法](l2-7-shooting.md) | [L3-4](l3-4-omc-optimize.md) の部屋で 3 つを自作。変数・制約・非零の割合、Ipopt の解との一致、不安定な系で単一射撃が桁を失う例 | あり |
| L2-8 | [多目的最適化（NSGA-II）](l2-8-nsga2.md) | 非優越ソート・混雑距離・SBX の自作、ハイパーボリュームの世代推移、重み付き和・ε 制約法との比較（評価回数 1200） | あり |
| L2-9 | [制約の実務](l2-9-constraints.md) | 罰則法が実行不能な問題に返す点の見分け方、有効集合を推測して直す手順（部屋の 192 個の境界）、余裕と乗数、制約の単位と違反の許容 | あり |
| L2-10 | [最適実験計画](l2-10-experiment-design.md) | フィッシャー情報と D 最適、同じ熱量での入力の比較（標準偏差 0.66 % → 0.25 %）、上限・パルスの長さ、予測と当てはめの一致 | あり |
| L2-11 | [不確かさのもとでの最適化](l2-11-uncertain-opt.md) | 暖房の上限を断熱の不確かさのもとで決める。公称・標本平均・最悪の場合・確率制約の比較、標本の数と設計の揺れ | あり |
| L2-12 | [混合整数最適化](l2-12-mixed-integer.md) | 暖房の入切を分枝限定法で決める。緩和の下限、丸めの失敗、全探索との照合、節点の数と分岐の規則、断熱の条件 | あり |
| L2-13 | [状態推定](l2-13-state-estimation.md) | 未測定の熱取得つきのカルマンフィルタ、到着コストつき移動区間推定との一致、拡張カルマンフィルタで G を逐次推定（外観だけ） | あり |

### L3 実装・仕様・ツール別（12 ページ）

L3-12〜L3-14 は欠番です。並行して書いた 2 つの作業が番号を重ねないよう、後のページに L3-15 を振ったためで、該当のページはありません（ソルバーの資料の L3-12 は別の資料です）。

| ページ | 題 | 内容 | 状態 |
| --- | --- | --- | --- |
| L3-1 | [OpenModelica の `-override` 掃引](l3-1-omc-override-sweep.md) | `-override` と `-overrideFile`、変えられない指定（変えられるパラメータに従属するもの・`final`・`Evaluate`・配列の大きさ）、[L1-1](l1-1-sweep-and-doe.md) の格子の再現、1 回の時間 | あり |
| L3-2 | [FMI の能力フラグと最適化](l3-2-fmi-flags.md) | 方向微分・随伴微分・FMU 状態・`fixed` と `tunable`・1 プロセス 1 回、omc と C 製 FMU の宣言と呼び出しの結果、動かなかった呼び出し | あり |
| L3-3 | [OpenModelica の前進感度](l3-3-omc-forward-sensitivity.md) | `--calculateSensitivities`・IDA・`$Sensitivities`、33 章の閉形式と差分との比較、動かなかった組み合わせ | あり |
| L3-4 | [OpenModelica の動的最適化](l3-4-omc-optimize.md) | `-g=Optimica`・`optimize`・同梱の Ipopt、手引きの形で目的が効かなかった結果（1.27.2。1.28.0-dev では効いた）と、注釈の形の自作の解との一致 | あり |
| L3-5 | [OMPython・OMSens・OMSysIdent・OMOptim の現状](l3-5-om-tools.md) | 手引きの記述、リポジトリの状態（日付）、手元の配布物にあるか。入れず動かしていない | あり |
| L3-6 | [SciPy・SALib・pyDOE・Optuna・pymoo（この版で実行して確かめた）](l3-6-py-libs.md) | 版・容量・入れ方、公式の記述と実際の既定値の突き合わせ、文書と食い違った点、自作との対応。使い捨ての venv で実行（手元） | あり |
| L3-7 | [商用ツールの対応表](l3-7-commercial.md) | Dymola・Modelon OCT・MATLAB / Simulink Design Optimization・Wolfram の機能の名前。公式の記述の範囲 | あり |
| L3-8 | [BOPTEST と GenOpt](l3-8-boptest-genopt.md) | テストケース・KPI・API と 36 章の評価量の対応、GenOpt のアルゴリズムと L1 の方法の対応。未実行 | あり |
| L3-9 | [最適化器の並列評価](l3-9-parallel.md) | 世代並列の差分進化（池の結果が `map` と一致）、1 回の評価の長さと並列の倍率の手元の実測、バッチのベイズ最適化。FMU の並列は未実行 | あり |
| L3-10 | [商用ツールの補遺](l3-10-commercial-more.md) | Amesim・MapleSim・Dymola の追加分の、公開ページが書くこと。SimulationX は未取得。実行なし | あり |
| L3-11 | [自動微分と FMI 3.0](l3-11-ad-fmi3.md) | 二重数の勾配と随伴法・差分の比較、FMI 3.0 の方向微分・随伴微分・`tunable` の仕様、omc が書き出す variability と FMI 3.0 の拒否。FMU の実行は未実行 | あり |
| L3-15 | [自作とライブラリの比較](l3-15-libs-run.md) | 同定・差分進化・Sobol と Morris・TPE とベイズ最適化・NSGA-II・ラテン超方格を、自作とライブラリで同じ問題・同じ種の整数で解いた数字と、種ごとの幅。手元で実行 | あり |

## 網羅性の点検

S122 は、話題の地図の 17 件に無いが、スペシャリストに要る話題を 15 件挙げました。どのページで扱ったかの現状です。「名前だけ」は、この表にだけ書いてあり、どのページにも書いていない話題です。

| 話題 | 扱うページ |
| --- | --- |
| 目的関数の数値雑音（許容誤差・事象・不連続） | [L1-4](l1-4-search-methods.md) で 1 変数の実験。事象は [L1-15](l1-15-noise-events.md)（サーモスタットの階段。確率的な雑音と平滑化は名前だけ） |
| 失敗した実行の扱い | [L1-1](l1-1-sweep-and-doe.md)（記録）。目的関数への入れ方は [L1-7](l1-7-pareto-front.md) |
| 目的関数の設計と正規化（スケーリング） | [L1-4](l1-4-search-methods.md)（変数）、[L1-12](l1-12-stop-scale-start.md)（目的関数の単位と停止基準） |
| 励起と実験の設計（同定に使う入力信号） | [L2-10](l2-10-experiment-design.md)（1R1C の入力の比較。最適計画の理論は名前だけ） |
| 状態推定（観測器・カルマンフィルタ） | [L2-13](l2-13-state-estimation.md)（外観。無香料・粒子フィルタ、制約つき MHE は名前だけ） |
| モデルの選択と複雑さ（AIC・BIC） | [L1-3](l1-3-identification.md) の過適合と [L1-10](l1-10-surrogate.md) の検証点が近い。AIC・BIC は名前だけ |
| 停止基準と収束の診断 | [L1-5](l1-5-gradient-methods.md)、[L1-12](l1-12-stop-scale-start.md) |
| ロバスト最適化・確率的最適化 | [L2-11](l2-11-uncertain-opt.md)（標本平均・最悪の場合・確率制約。確率的勾配法・2 段階の計画は名前だけ） |
| 時系列の検証（時間順の分割・欠測） | [L1-3](l1-3-identification.md)（時間順の分割）、[L1-13](l1-13-validate-fit.md)（時間順のブロックの交差検証。欠測は名前だけ） |
| 多忠実度 | [L1-14](l1-14-multifidelity-rl.md)（外観。補正・適応選択は名前だけ） |
| 結果の可視化（散布図行列・並行座標） | [L1-11](l1-11-cost-reproducibility.md) には書いていない。名前だけ |
| ワークフローの管理 | [L1-11](l1-11-cost-reproducibility.md)（1 行の記録とハッシュまで。管理の道具は名前だけ） |
| ハードウェア（並列・GPU）と計算の予算 | [L1-11](l1-11-cost-reproducibility.md)（並列と予算の見積もり）、[L3-9](l3-9-parallel.md)（最適化器の並列の実測。FMU の並列と GPU は未実行・名前だけ） |
| 自動微分 | [L2-3](l2-3-adjoint.md)（1 段落）、[L3-11](l3-11-ad-fmi3.md)（二重数の前進モード。後退モード・ライブラリは名前だけ） |
| 倫理・安全（最適化の結果をそのまま実設備に入れない） | 各ページの「よくある誤り」。専用の記述は無く、名前だけ |

## 2 つの部屋と、評価回数の数え方

ページの数値は、次の 2 つの問題にまとまります。ページをまたいで値を比べないでください。

| 問題 | 条件 | 使うページ |
| --- | --- | --- |
| 36 章の部屋 | 1 ステップ MPC と R = 3 K/kW など、36 章のコード。目的関数は `J = p·E + λ·S2`（円） | [L1-1](l1-1-sweep-and-doe.md)、[L1-7](l1-7-pareto-front.md)、[L1-9](l1-9-multistep-mpc.md)、[L1-10](l1-10-surrogate.md)、[L2-6](l2-6-gp-bo.md)、[L2-8](l2-8-nsga2.md) |
| [L3-4](l3-4-omc-optimize.md) の部屋 | 1 状態、`R = C = 3`、96 区間、`0 ≤ q ≤ 6`、`J = ∫((T−21)² + 0.002q²)dt`。最小は 14.3191 | [L2-2](l2-2-kkt-sqp-interior-point.md)、[L2-3](l2-3-adjoint.md)、[L2-7](l2-7-shooting.md)、[L3-4](l3-4-omc-optimize.md) |

評価回数の数え方も、ページで違います。[L1-4](l1-4-search-methods.md) は、目的関数 1 回の評価をモデル 1 回の計算とします。[L1-5](l1-5-gradient-methods.md) は、目的関数と勾配の評価を分けます。[L1-9](l1-9-multistep-mpc.md) の「勾配の評価」は前向きと後ろ向き 1 回ずつで、[L2-3](l2-3-adjoint.md) の「モデルを通す回数」は 1 刻みの計算を通した回数です。回数を比べるときは、同じ数え方のものだけを比べます。

## 保守が止まっている道具の注意

最適化・同定の道具には、いま新しい仕事に使うには注意が要るものがあります。2026-12-16 に GitHub の API と README で確かめた事実です。

| 道具 | 確かめたこと | 出典 |
| --- | --- | --- |
| OMOptim | README が「もう保守されていない。1.28 の後に OpenModelica から削除された。1.28 が OMOptim をビルドできる最後の版」と書き、リポジトリは archive 済み | [333] |
| OMSysIdent | FMU のパラメータ推定。最後の push は 2021-10-14（archive ではない）。README は 2020-10-07 の時点を最後に書く | [334] |
| ModestPy | README が「時間の都合で、もう積極的には開発されていない。最後にうまく動いたのは Ubuntu 18.04」と書く。最後の push は 2022-06-22 | [335] |
| scikit-optimize | archive 済み。最後の push は 2024-02-23 | [336] |
| GenOpt | 最後の push は 2016-10-17（archive ではない） | [337] |

「更新が無い」は、動かないことの証明ではありません。この教材では、scikit-optimize だけ [L3-15](l3-15-libs-run.md) で使い捨ての venv に入れて実行し（0.10.2、4 つの種）、動きました。ほかの 4 つは実行していません。手引き・リポジトリ・配布物の確認は [L3-5](l3-5-om-tools.md)（動かしてはいません）。

## 動かして学ぶ

値を動かして確かめるノート（marimo）です。起動の仕方は [`src/marimo/README.md`](../../../src/marimo/README.md) にあります。サイトには載せません。乱数を使う実験は、種を変えると結果が変わることを、ノートの中で見せます。

| 主題 | 対応ページ | ノート |
| --- | --- | --- |
| 点の数と配り方（格子・無作為・ラテン超方格）、失敗した点、回数の爆発 | [L1-1](l1-1-sweep-and-doe.md) | `src/marimo/dd_optimization_sweep.py` |
| 差分の刻みの谷、Morris の種、パラメータ数と勾配の費用 | [L1-2](l1-2-sensitivity.md)・[L2-3](l2-3-adjoint.md) | `src/marimo/dd_optimization_sensitivity.py` |
| 観測の窓と雑音、条件数と区間、正規方程式と QR | [L1-3](l1-3-identification.md)・[L2-1](l2-1-least-squares-qr-svd.md)・[L2-5](l2-5-bayes.md) | `src/marimo/dd_optimization_identify.py` |
| 探索法と初期点、局所解に捕まる例 | [L1-4](l1-4-search-methods.md)・[L1-5](l1-5-gradient-methods.md)・[L1-6](l1-6-global-methods.md) | `src/marimo/dd_optimization_search.py` |
| 重み λ・ε 制約・罰則、重みで取れない点、失敗の返し方 | [L1-7](l1-7-pareto-front.md)・[L2-8](l2-8-nsga2.md) | `src/marimo/dd_optimization_pareto.py` |
| 予測区間 N、全探索との費用、不安定な系の射撃法 | [L1-9](l1-9-multistep-mpc.md)・[L2-7](l2-7-shooting.md) | `src/marimo/dd_optimization_mpc.py` |
| 罰則・障壁の経路と条件数、乗数と感度の一致 | [L2-2](l2-2-kkt-sqp-interior-point.md) | `src/marimo/dd_optimization_constrained.py` |
| 停止基準の許容、目的関数の単位、初期値の地図 | [L1-12](l1-12-stop-scale-start.md) | `src/marimo/dd_optimization_stop_start.py` |
| 構造の誤りの警告と区間の被覆、正規性の検定と点数、時間順の交差検証 | [L1-13](l1-13-validate-fit.md) | `src/marimo/dd_optimization_validate.py` |
| 実行不能の見分け方、有効な制約と乗数、緩和と分枝限定の節点 | [L2-9](l2-9-constraints.md)・[L2-12](l2-12-mixed-integer.md) | `src/marimo/dd_optimization_feasible_integer.py` |
| 入力の設計と予測した標準偏差、周期とパルス、予測と当てはめ | [L2-10](l2-10-experiment-design.md) | `src/marimo/dd_optimization_experiment_design.py` |
| 4 つの決め方の上限、設計用の標本の取り直しで散る守る率 | [L2-11](l2-11-uncertain-opt.md) | `src/marimo/dd_optimization_robust.py` |
| 過程雑音の調整、移動区間推定とフィルタの一致の条件、EKF の報告 | [L2-13](l2-13-state-estimation.md) | `src/marimo/dd_optimization_estimation.py` |
| 階段と差分の幅、自動微分が返す経路の微分、差分と自動微分の誤差 | [L1-15](l1-15-noise-events.md)・[L3-11](l3-11-ad-fmi3.md) | `src/marimo/dd_optimization_events.py` |

ノートにしていないページは、表の「対応ページ」に無い L1-8・L1-10・L1-11・L2-4・L2-6・L3-1〜L3-8（専用のノートが無い。ほかのノートが文中で触れるページはある）と、L3-9（並列の実測）、L3-10（商用ツールの表）、L3-15（ライブラリの実行。依存が要る）、L1-14（強化学習の学習は 1 万日で重い）、L3-12〜L3-14（欠番）です。

## 確かめる問い

読んだあとに、手を動かして確かめる問いです。1 ページに 2〜3 問、解答つきで、解答の数字は試験が計算し直して照合します。型は [掘り下げ資料とは](../README.md) にあります。

| 段 | ファイル | 種類 | 問いの数 |
| --- | --- | --- | --- |
| L1（15 ページ） | [exercises/l1.md](exercises/l1.md) | 手計算・実行・解釈・誤り・段 | 39 |
| L2（13 ページ） | [exercises/l2.md](exercises/l2.md) | 手計算・実行・解釈・誤り・段 | 31 |
| L3（12 ページ） | [exercises/l3.md](exercises/l3.md) | 手計算・実行・解釈・選ぶ・誤り・段 | 32 |

## この資料の数値

数値例は、この教材で実行した実験の出力です。コードは [`src/Python/optimization/`](../../../src/Python/optimization/doe.py)、結果は [`data/optimization/`](../../../data/optimization/grid_sweep.csv) 、L2 の [`data/optimization-l2/`](../../../data/optimization-l2/README.md)（L2-1・L2-2）、[`data/optimization-l2b/`](../../../data/optimization-l2b/README.md)（L2-3・L2-4・L2-7）、[`data/optimization-l2c/`](../../../data/optimization-l2c/README.md)（L2-5・L2-6・L2-8）、[`data/optimization-extra-a/`](../../../data/optimization-extra-a/README.md)（L2-9・L1-12・L1-13・L3-9・L2-10・L2-11）、[`data/optimization-extra-b/`](../../../data/optimization-extra-b/README.md)（L2-12・L2-13・L1-14・L1-15・L3-10・L3-11）にあり、標準ライブラリだけの Python で動きます（SciPy・SALib・Optuna などは、L3-6・L3-15 で使い捨ての venv に入れて手元で実行しました。結果は [`data/optimization-libs-run/`](../../../data/optimization-libs-run/README.md)）。部屋と制御は 36 章、1R1C と合成データは 33 章のコードをそのまま呼びます。公式の記述（手引き・ソース）は、出典の番号と確認日をつけて、実行した結果と分けて書きます。OpenModelica の `-override`・前進感度・`optimize` は、L3-1・L3-3・L3-4 で手元の omc 1.27.2 で実行しました（一部は 1.28.0-dev。版は各ページ。コードは [`src/Modelica/optimization-experiments/`](../../../src/Modelica/optimization-experiments/refresh_optimization_om.py)、結果は [`data/optimization-om/`](../../../data/optimization-om/provenance.json)）。FMU の能力フラグの実行は [`data/optimization-fmi/`](../../../data/optimization-fmi/README.md)（L3-2）、道具のリポジトリの状態は [`data/optimization-tools/`](../../../data/optimization-tools/README.md)（L3-5・L3-8）にあります。L1-15 と L3-11 の OpenModelica の実行（階層・イベントの感度、variability）は [`src/Modelica/optimization-experiments/refresh_optimization_extra_b.py`](../../../src/Modelica/optimization-experiments/refresh_optimization_extra_b.py) で手元の omc 1.27.2 から書いた結果です（FMU は実行していません）。商用ツールは実行せず、名前と、公式の記述の範囲だけを書き、優劣は書きません。確かめていないことは【未確認】と書きます。

## 出典

- 確認日: 2026-12-16。
- [333] [OMOptim README（GitHub）](https://raw.githubusercontent.com/OpenModelica/OMOptim/master/README.md)（確認日 2026-12-16。保守終了・削除・archive。`curl` で原文と GitHub の API を取得）。
- [334] [OMSysIdent README（GitHub）](https://raw.githubusercontent.com/OpenModelica/OMSysIdent/master/README.MD)（確認日 2026-12-16。Ceres、2020-10-07 の記述。最後の push は API）。
- [335] [ModestPy（GitHub）](https://github.com/sdu-cfei/modest-py)（確認日 2026-12-16。README の「no longer actively developed」。最後の push は API）。
- [336] [scikit-optimize（GitHub）](https://github.com/scikit-optimize/scikit-optimize)（確認日 2026-12-16。API の `archived` と最後の push だけを確認）。
- [337] [GenOpt（GitHub）](https://github.com/lbl-srg/GenOpt)（確認日 2026-12-16。API の最後の push だけを確認）。
- 【未確認】上の 5 つの道具が今も動くか。商用ツールの機能の本文。L3-4 の `objective=` が効かなかった原因。
