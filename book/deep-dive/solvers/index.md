# ソルバーの掘り下げ資料（入口）

ソルバー（微分方程式を数値で解くプログラム）の中身を、大学入学レベルの外観から少しずつ掘り下げる資料の入口です。外観は [05 ODE・DAEと数値計算](../../chapters/05-numerics.md)（段 L0）にあります。この資料は、その先を知りたくなったときに、必要なページだけ降りて読むためのものです。上から順に読む必要はありません。各ページの冒頭に、前提と「ここで分かること」を書いています。

資料の位置づけとページの型は [掘り下げ資料とは](../README.md) にあります。

ほかの掘り下げ資料: 機器と建物の式は [熱流体・設備の物理](../hvac/index.md)、Modelica の書き方と診断の読み方は [Modelica 言語と道具](../language/index.md)（計画中。書いたページだけが読めます）にあります。

## 知りたいことから降りる

| 知りたいこと | 読むページ |
| --- | --- |
| 自分のモデルに、どの方法を選ぶか。うまくいかない症状から、原因をたどるには | [L1-8 ソルバーの選び方（早見）](l1-8-choosing.md) |
| 刻みを大きくすると、値が符号を変えながら増えるのはなぜか | [L1-3 陽解法と陰解法](l1-3-explicit-implicit.md)、[L1-5 剛性とは](l1-5-stiffness.md) |
| ソルバーまわりの言葉（次数・剛性・index・安定）の意味。モデルから結果までの流れ | [L1-1 用語と全体の地図](l1-1-glossary-map.md) |
| ODE・DAE の式と Modelica のモデルの関係。モデルは、どんな形でソルバーに渡るか。仕様は何を決めているか | [L1-2 Modelica のモデルとソルバーの受け取る形](l1-2-model-to-solver.md) |
| 陽解法と陰解法は何が違うか | [L1-3 陽解法と陰解法](l1-3-explicit-implicit.md) |
| 「n 次の方法」とは何か。次数はどう測るか | [L1-4 次数と精度](l1-4-order-accuracy.md) |
| 刻みを小さくすれば、いくらでも正確になるか | [L1-4 次数と精度](l1-4-order-accuracy.md)（丸め誤差の節） |
| 剛性（stiff）とは何か。見分けるにはどうするか | [L1-5 剛性とは](l1-5-stiffness.md) |
| ルンゲ＝クッタ法・Butcher 表とは。同じ次数で何が違うか | [L2-1 ルンゲ＝クッタ法と Butcher 表](l2-1-runge-kutta-butcher.md) |
| ode45・RK45 の中身（Dormand–Prince、誤差の見積もり、採用と棄却） | [L2-2 Dormand–Prince 5(4) と埋め込み対](l2-2-dormand-prince.md) |
| 安定領域、A 安定・L 安定とは。陽的な方法はなぜ剛い問題に向かないか | [L2-3 安定領域と A 安定・L 安定](l2-3-stability-regions.md) |
| 許容誤差（tolerance）を変えると何が変わるか | [L1-6 刻み制御と許容誤差](l1-6-step-control.md)、[L2-2](l2-2-dormand-prince.md)（実験の節） |
| 方法ごとの特性（陽・陰、次数、安定領域、費用）を 1 枚で比べたい。同じ方法が道具ごとにどの名前か | [L2-8 比較表](l2-8-comparison.md) |
| DASSL・CVODE・RK45 は何が違うか | [L2-2](l2-2-dormand-prince.md)（RK45）、[L2-4 多段法](l2-4-multistep.md)（BDF と Adams、次数）、[L2-8 比較表](l2-8-comparison.md) |
| 不連続（イベント）や代数ループがあると、ソルバーに何が起きるか | [L1-7 DAE とイベントの入口](l1-7-dae-events.md) |
| index とは何か。Pantelides の算法。振り子の拘束がずれていくのはなぜか | [L2-6 DAE の数学](l2-6-dae-math.md) |
| 推奨されないソルバーとその理由。公式の助言と、この教材の実験の対応 | [L2-7 「推奨されない」の根拠](l2-7-not-recommended.md) |
| 陰解法は 1 歩の中で何を解いているか。Newton 法・Jacobian とは | [L2-5 陰解法の中身](l2-5-implicit-newton.md) |
| OpenModelica の `-s` に何を指定できるか | [L3-1](l3-1-openmodelica-solvers.md) |
| FMU（Co-Simulation）に同梱できる積分法は何か。FMU の中のソルバーは誰が決めるか | [L3-5](l3-5-fmu-embedded-solvers.md) |
| Rumoca では何を選べるか | [L3-4](l3-4-rumoca-solvers.md) |
| Dymola・Wolfram・Modelon・MapleSim・Simulink は、どんなソルバーを挙げているか（公式の公開文書だけ。未実行） | [L3-2](l3-2-other-tools.md) |
| SUNDIALS・SciPy・Julia・Fortran のコードは、いまのツールのどこにあるか | [L3-3](l3-3-libraries.md) |
| ME の FMU では誰が積分し、イベントを探すか。SE とは | [L3-6](l3-6-other-fmu-types.md) |
| FMU をつなぐ側は何をするか。連成の刻みを大きくすると、どんな条件で発散するか。状態を戻せない FMU でできないこと | [L3-7](l3-7-master-algorithm.md) |
| CFD・構造・回路・建物のエネルギー計算で、「ソルバー」は何を指すか。OpenFOAM の `ddtSchemes` と `solvers` | [L3-8](l3-8-solver-in-other-cae.md) |
| ソルバーの許容誤差や刻みは、最適化の勾配に何をするか。感度（前進・随伴）はソルバーのどこで出るか。FMU の能力フラグは最適化に何を許すか | [最適化の資料](../optimization/index.md)（[L1-4 数値雑音](../optimization/l1-4-search-methods.md)、[L2-3 前進感度と随伴法](../optimization/l2-3-adjoint.md)、[L3-3 OpenModelica の前進感度](../optimization/l3-3-omc-forward-sensitivity.md)、[L3-2 FMI の能力フラグ](../optimization/l3-2-fmi-flags.md)） |
| 自分のモデルの式を、ほかの道具の積分器に解かせるには。preCICE はソルバーを貸すか。借りた積分器でイベントを見落とすのはなぜか | [L3-9](l3-9-borrowing-solvers.md) |
| 初期化に失敗する・警告が出る。`start`・`fixed`・`initial equation` の意味。整合でない初期値は最初の 1 歩に何を残すか | [L1-9 初期化（整合初期値）](l1-9-initialization.md) |
| サンプル周期の制御器で行き過ぎ量が増え、発散するのはなぜか。`sample` と `Clock` の違い。ソルバーはティックをどう扱うか | [L1-10 離散時間とクロック](l1-10-clocks.md) |
| 出力の間隔を細かくすると、計算は増えるか。連続拡張・密出力とは。イベントの時刻を補間で求めると、なぜ精度が上がるか | [L2-9 連続拡張と密出力](l2-9-dense-output.md) |
| 疎行列の fill-in と並べ替え。GMRES と前処理は、反復の回数をどう変えるか。直接法と反復法の使い分け | [L2-10 疎行列と Krylov 法](l2-10-sparse-krylov.md) |
| 実時間・HIL で、なぜ固定刻みか。固定刻みでの陽解法と陰解法の 1 歩の費用と、Newton 反復の固定 | [L3-10 実時間・HIL と固定刻み](l3-10-fixed-realtime.md) |
| 剛い問題で、BDF 以外の方法（Radau IIA・Rosenbrock・IMEX）は何を変えるか。次数が下がる現象。許容誤差で安い方法は変わるか | [L2-11 Radau IIA・Rosenbrock・IMEX](l2-11-radau-ros-imex.md) |
| 偏微分方程式・確率微分方程式・遅延微分方程式は、ソルバーにどう渡るか。格子を細かくすると、なぜ剛くなるか | [L1-11 ODE の外の方程式](l1-11-beyond-ode.md) |
| パラメータへの感度を積分器で同時に求めると、何が増えるか。誤差の判定に感度を入れるか | [L2-12 感度方程式を積分器に足すと](l2-12-sensitivity.md)（導出と随伴は[最適化の L2-3](../optimization/l2-3-adjoint.md)） |
| コアや GPU を増やすと、積分は速くなるか。並列にできる部分としにくい部分。多数のモデルを回す方法 | [L3-11 並列・GPU・大規模系](l3-11-parallel-gpu.md) |
| SimulationX・Amesim・Scilab/Xcos・JModelica 系は、どんなソルバーを挙げているか（公式の公開文書だけ。未実行） | [L3-12 追加のツール](l3-12-more-tools.md) |

## 段とページの一覧

段は、読み手の前提で分けています。L1 は微積分の初歩、L2 は線形代数と微積分、L3 は L1 とツールの経験です。35 ページがそろっています。「状態」の列は、書いたページを「あり」とします。

### L1 もう少し詳しく（11 ページ）

| ページ | 題 | 内容 | 状態 |
| --- | --- | --- | --- |
| L1-1 | [用語と全体の地図](l1-1-glossary-map.md) | ソルバーの言葉の対訳と、モデルから結果までの流れ | あり |
| L1-2 | [Modelica のモデルとソルバーの受け取る形](l1-2-model-to-solver.md) | 方程式が `der(x)=f(x,t)` か `F(t,y,y')=0` になるまで | あり |
| L1-3 | [陽解法と陰解法](l1-3-explicit-implicit.md) | 「いまの値で次を決める」と「次の値を含む式を解く」。刻みを大きくしたときの違い | あり |
| L1-4 | [次数と精度](l1-4-order-accuracy.md) | n 次とは何か。刻みを半分にして誤差の傾きを測る。丸め誤差の限界 | あり |
| L1-5 | [剛性（stiff）とは](l1-5-stiffness.md) | 安定性が刻みを縛る。固有値 -1 と -1000 の系。見分け方 | あり |
| L1-6 | [刻み制御と許容誤差](l1-6-step-control.md) | 固定刻みと可変刻み。`tolerance` は局所誤差の物差し | あり |
| L1-7 | [DAE とイベントの入口](l1-7-dae-events.md) | 代数ループ、拘束、`when` とゼロ交差 | あり |
| L1-8 | [ソルバーの選び方（早見）](l1-8-choosing.md) | 問いの順（イベント、剛さ、DAE、精度と速さ、実時間、FMU、連成）の流れ図と、症状から引く表 | あり |
| L1-9 | [初期化（整合初期値）](l1-9-initialization.md) | 未知数と式の数、`start`・`fixed`、DAE の整合な初期値、素の Newton・減衰・ホモトピー | あり |
| L1-10 | [離散時間とクロック](l1-10-clocks.md) | サンプル周期の制御器の安定、`sample` と `Clock`、ティックと刻みの合わせ方 | あり |
| L1-11 | [ODE の外の方程式](l1-11-beyond-ode.md) | 線の方法（偏微分）、Euler–Maruyama（確率）、区間ごとの解法（遅延）。収束の次数と剛さ | あり |

### L2 アルゴリズムの中身（12 ページ）

| ページ | 題 | 内容 | 状態 |
| --- | --- | --- | --- |
| L2-1 | [ルンゲ＝クッタ法と Butcher 表](l2-1-runge-kutta-butcher.md) | 段・重み・次数条件。Euler・Heun・RK4 | あり |
| L2-2 | [Dormand–Prince 5(4) と埋め込み対](l2-2-dormand-prince.md) | 7 段・FSAL・誤差見積もり・刻み制御 | あり |
| L2-3 | [安定領域と A 安定・L 安定](l2-3-stability-regions.md) | 試験方程式、安定になる `z` の範囲、陽的 RK が A 安定になれない理由 | あり |
| L2-4 | [多段法（BDF と Adams）](l2-4-multistep.md) | DASSL・IDA・CVODE の次数と刻みの選び方 | あり |
| L2-5 | [陰解法の中身: Newton・Jacobian・線形ソルバー](l2-5-implicit-newton.md) | 非線形方程式の反復、Jacobian、密・疎・Krylov | あり |
| L2-6 | [DAE の数学](l2-6-dae-math.md) | index、Pantelides の算法、整合な初期値、拘束のドリフト | あり |
| L2-7 | [「推奨されない」の根拠](l2-7-not-recommended.md) | 公式の助言・教科書の一般論・実験の 3 区分。早見表 | あり |
| L2-8 | [特性・アルゴリズム・実装の比較表](l2-8-comparison.md) | 方法を行、特性を列にした表、道具ごとの名前の対応、同じ問題の数字の横並び | あり |
| L2-9 | [連続拡張と密出力](l2-9-dense-output.md) | Dormand–Prince の 4 次の補間、出力点の計算量、イベント時刻の補間 | あり |
| L2-10 | [疎行列と Krylov 法](l2-10-sparse-krylov.md) | fill-in と並べ替え、GMRES と ILU(0)、KLU・SPGMR、直接法と反復法 | あり |
| L2-11 | [Radau IIA・Rosenbrock・IMEX](l2-11-radau-ros-imex.md) | 次数と次数低下、1 歩の費用、許容誤差ごとの安い方法、IMEX Euler、`gbode` の実行結果 | あり |
| L2-12 | [感度方程式を積分器に足すと](l2-12-sensitivity.md) | 感度の式の載せ方、同時・段階的な修正、誤差の判定、パラメータ数と費用 | あり |

### L3 実装・仕様・ツール別（12 ページ）

| ページ | 題 | 内容 | 状態 |
| --- | --- | --- | --- |
| L3-1 | [OpenModelica のソルバー](l3-1-openmodelica-solvers.md) | `-s` の値、既定、`-jacobian`・`-ls`、非推奨、版の差 | あり |
| L3-2 | [ほかのツールのソルバー](l3-2-other-tools.md) | Dymola・Wolfram・Modelon・MapleSim・Simulink の公式の言い方だけを並べる | あり |
| L3-3 | [ライブラリのソルバー](l3-3-libraries.md) | SUNDIALS、SciPy、Julia、ODEPACK などの Fortran と、自作の実装との対応 | あり |
| L3-4 | [Rumoca のソルバー](l3-4-rumoca-solvers.md) | `auto`・`bdf`・`rk-like`、`--dt` の意味、許容誤差、イベントと DAE | あり |
| L3-5 | [FMU Co-Simulation に同梱するソルバー](l3-5-fmu-embedded-solvers.md) | FMU の中の積分法、能力フラグ | あり |
| L3-6 | [他の FMU 形式とソルバー](l3-6-other-fmu-types.md) | ME は取り込み側が積分、FMI 3.0 の CS の追加、SE とスケジューラ | あり |
| L3-7 | [マスターアルゴリズムと連成の安定](l3-7-master-algorithm.md) | Jacobi と Gauss-Seidel、外挿、陽的連成の安定の境目、反復と巻き戻し、代数ループの加速、可変の通信刻み | あり |
| L3-8 | [他の CAE でのソルバーの役割](l3-8-solver-in-other-cae.md) | Modelica・CFD・構造の動解析・回路・建物のエネルギー計算で「ソルバー」が指すものを 1 枚の表に | あり |
| L3-9 | [外部のソルバーを借りる](l3-9-borrowing-solvers.md) | 5 つの経路（ME の FMU、右辺関数、CS の FMU、連成ライブラリ、ツールの設定）と、借りた積分器のイベントの見落とし | あり |
| L3-10 | [実時間・HIL と固定刻み](l3-10-fixed-realtime.md) | 最悪の 1 歩、固定刻みの陽解法・陰解法と Newton 反復の固定、クロックつきの積分法、`-rt` | あり |
| L3-11 | [並列・GPU・大規模系](l3-11-parallel-gpu.md) | 仕事量と最長の鎖、アンサンブル、SUNDIALS・OpenModelica・SciML・SimulationX の並列と GPU（GPU は未実行） | あり |
| L3-12 | [追加のツール](l3-12-more-tools.md) | SimulationX・Amesim・Scilab/Xcos・JModelica 系の公式の言い方だけを並べる（未実行） | あり |

## 動かして学ぶ

値を動かして確かめるノート（marimo）です。起動の仕方は [`src/marimo/README.md`](../../../src/marimo/README.md) にあります。サイトには載せません。

| 主題 | 対応ページ | ノート |
| --- | --- | --- |
| 刻みを大きくしたときの陽解法と陰解法 | [L1-3](l1-3-explicit-implicit.md)・[L1-5](l1-5-stiffness.md) | `src/marimo/dd_solver_explicit_implicit.py` |
| 次数と、刻みと誤差の傾き | [L1-4](l1-4-order-accuracy.md)・[L2-1](l2-1-runge-kutta-butcher.md) | `src/marimo/dd_solver_order.py` |
| 許容誤差と、刻みの採用・棄却 | [L1-6](l1-6-step-control.md)・[L2-2](l2-2-dormand-prince.md) | `src/marimo/dd_solver_step_control.py` |
| 安定領域と、自分の `λ*dt` の点 | [L2-3](l2-3-stability-regions.md) | `src/marimo/dd_solver_stability.py` |
| 切替（イベント）の見つけ方と、遅れの積み上がり | [L1-7](l1-7-dae-events.md)・[L3-6](l3-6-other-fmu-types.md)・[L3-9](l3-9-borrowing-solvers.md) | `src/marimo/dd_solver_events.py` |
| 連成の通信刻み、つなぎ方、発散の境目 | [L3-7](l3-7-master-algorithm.md) | `src/marimo/dd_solver_cosim.py` |
| 初期化の開始値と、減衰・ホモトピーの収束 | [L1-9](l1-9-initialization.md) | `src/marimo/dd_solver_init.py` |
| サンプル周期・ゲイン・刻みとティック、歩数の罠 | [L1-10](l1-10-clocks.md) | `src/marimo/dd_solver_clock.py` |
| 線の方法の格子、Euler–Maruyama の種、遅延 | [L1-11](l1-11-beyond-ode.md) | `src/marimo/dd_solver_beyond_ode.py` |
| 出力点の数と評価回数、イベント時刻の誤差 | [L2-9](l2-9-dense-output.md) | `src/marimo/dd_solver_dense_output.py` |
| 剛さと次数低下、目標ごとの最安の方法 | [L2-11](l2-11-radau-ros-imex.md) | `src/marimo/dd_solver_stiff_methods.py` |
| 疎行列の並べ替え・前処理、並列の上限 | [L2-10](l2-10-sparse-krylov.md)・[L3-11](l3-11-parallel-gpu.md) | `src/marimo/dd_solver_scale.py` |

## 確かめる問い

読んだあとに、手を動かして確かめる問いです。1 ページに 2〜3 問、解答つきで、解答の数字は試験が計算し直して照合します。型は [掘り下げ資料とは](../README.md) にあります。

| 段 | ファイル | 種類 | 問いの数 |
| --- | --- | --- | --- |
| L1（11 ページ） | [exercises/l1.md](exercises/l1.md) | 手計算・実行・解釈・誤り・段 | 31 |
| L2（12 ページ） | [exercises/l2.md](exercises/l2.md) | 手計算・実行・解釈・誤り・段 | 29 |
| L3（12 ページ） | [exercises/l3.md](exercises/l3.md) | 手計算・実行・解釈・選ぶ・誤り・段 | 31 |

## この資料の数値

数値例は、この教材で実行した実験の出力です。コードは [`src/Python/solvers/`](../../../src/Python/solvers/rk.py)、結果は [`data/solvers/`](../../../data/solvers/order_slopes.csv) にあり、標準ライブラリだけの Python で動きます。公式の記述（手引き・ソース・文書）は、出典の番号と確認日をつけて、実行した結果と分けて書きます。確かめていないことは【未確認】と書きます。
