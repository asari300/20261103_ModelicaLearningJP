# L2-7 「推奨されない」の根拠

- 段: L2（アルゴリズムの中身）
- 前提: [L1-5 剛性（stiff）とは](l1-5-stiffness.md)、[L1-6 刻み制御と許容誤差](l1-6-step-control.md)、[L1-7 DAE とイベントの入口](l1-7-dae-events.md)、[L2-4 多段法](l2-4-multistep.md)、[L2-6 DAE の数学](l2-6-dae-math.md)。このページは、それらの実験を引いて並べます
- 読む時間: 約 30 分
- ここで分かること:
  - 「推奨されない」が方法の優劣ではなく、「どんな問題で、何が起きるから」の組であること
  - 根拠を 3 つに分けて読むこと: 公式の助言、教科書の一般論、この教材の実験。それぞれ何が言えて何が言えないか
  - 公式の助言の実例と、逆向きの助言（スイッチの多いモデルでは固定刻み）
  - 問題の性質ごとの早見表

## 組で読む

公式の文書で「この積分法を使うな」と書いたものは、調査した範囲では少数でした。多くは「この性質の問題にはこちら」という形で、陽 Euler も RK45 も、それだけで悪い方法ではありません。以下では、根拠を 3 つの区分に分けて書きます。製品や版の優劣を比べるページではなく、公式が自分の製品について書いた助言を引くだけです。

## 区分 1: 公式の助言（原文を取り直して読んだ）

- OpenModelica 1.27 の手引き: `rungekutta`（置き換えは `-s=gbode -gbm=rungekutta -gbctrl=const`）、`symSolver`、`symSolverSsc`、`qss` は非推奨で、将来の版で削除される。理由は同じページにありません [323]。
- 同じ手引きの「latest」（2.0.0-dev）: 「DASSL is deprecated and will be removed in OpenModelica 2.0.0. Use IDA instead, which uses the same BDF methods.」旗の一覧も `dassl - deprecated, use ida` です [400]、[401]。1.27 では `dassl` が既定でした [310]。同じ BDF 法の IDA への案内で、方法の欠陥を述べた文ではありません。
- 同じ手引きの DASSL の項: 内部の方程式は密な方法で解くので、疎な構造が分かっているなら疎なソルバーのほうがよいかもしれない [323]。
- CVODE: `reltol` を 1e-3 より大きくするのは勧めない。丸め単位に近いほど小さくするのも不可。Adams は非剛性、BDF は剛性向きで、Newton 反復は剛い問題、固定点反復は非剛性の問題向き [361]。
- SciPy: 陽的 RK は非剛性の問題用。RK45 の反復が異様に多い、発散する、失敗するなら剛い可能性が高く、Radau か BDF を使う [309]。MATLAB: ode45 を最初に試し、非剛性ソルバーが遅いなら ode15s を試す [403]。
- 不連続: Wolfram の手引きは、許容誤差を満たそうと刻みが極端に小さくなり、不正確な値で不連続を越えることがあると書きます [366]。Modelica 仕様は、イベントで積分を止めて再開すると定めます [316]。
- 高 index: 付録 B は、直接の数値法は条件が悪くなるので Pantelides の算法を使うべきと書きます [315]。IDA の整合な初期値の計算は index 1 を仮定し [360]、MATLAB の `ode15s` と `ode23t` は index 1 を扱います [403]。
- 固定刻み: Simulink の固定刻みソルバーには誤差制御の仕組みが無く、精度は刻みで決まる [407]。

逆向きの助言もあります。Simulink の手引きは、インバーターのようにスイッチの多いモデルでは、可変刻みソルバーのリセットが多くなって固定刻みのようにふるまうので、固定刻みを勧めます。生成コードに使えるのは固定刻みだけです [402]。これは Simulink の記述で、Modelica のツールに当てはまるかは確かめていません。L1-7 の実験は、イベントを位置づければ高次法の利点が戻ることを示しましたが、位置づけが難しいほど切替が多い場合の費用は測っていません。

## 区分 2: 教科書の一般論

Hairer・Wanner の第 2 巻 [314] と Brenan・Campbell・Petzold の本 [406] は、書誌だけを確認しました。内容は断定せず、「一般にこう言われる」と書きます。Wikipedia は、剛い方程式を Hairer と Wanner の言葉で「陽解法が働かない問題」と紹介します [320]（二次情報）。高 index の DAE に多段法を使ったときの収束の理論は、教科書の話題とされますが、内容は【未確認】です。

## 区分 3: この教材の実験

方法そのものではなく、組の結果です。早見表の最後の列は、実験があるページです。

- 剛い系 × 陽 Euler（L1-5）: 刻み 0.002 s 未満でないと発散します。0.0025 s では 36 歩目に 1e6 を超えました。
- 不連続 × 可変刻みの高次法（L1-7）: `rtol = 1e-3` の実行は最大誤差 0.0143 でした。`rtol = 1e-6` では、評価 223 回（止めて再開は 98 回）です。
- 固定刻み（L1-6）: 同じ最大誤差に要る評価回数は、可変刻みの 1.41 倍から 3.39 倍です。許容誤差は局所誤差の物差しで、増加する解（L1-6）で、`rtol = 1e-6` の 80 s の誤差は `rtol` の 14.6 倍でした。減衰する解（L2-2）では `rtol` 以下でした。
- 高次の BDF × 振動する成分（L2-4）: A(α) 安定の角度が 86.03 度から 17.84 度に狭くなります。
- 密な線形ソルバー × 大きな系（L2-5）: `n = 1000` の LU 分解は、三重対角に比べて約 166833 倍の演算です（式で計算した値）。
- 高 index（L2-6、下の表）: index 3 の振り子を、そのまま後退 Euler で解きました。整合な開始値からは進み、`x`・`vx`・`lam` の誤差は刻みにほぼ比例して減りました（`lam` の誤差は 1.9 倍、1.9 倍、2.0 倍、2.0 倍）。代わりに、Newton 法の行列の条件数が、刻みを半分にするたびに 3.8 倍、3.9 倍、4.0 倍、4.0 倍と悪化しました。開始値が拘束を破ると、`lam` は大きくなりました。整合な値 8.496 との差は、速度の破れで刻みに反比例（刻みを半分にすると約 2.0 倍）、位置の破れで刻みの 2 乗に反比例（約 4.0 倍）でした（L2-6）。「そのまま積分すれば必ず失敗する」は、この実験からは言えません。1 つの問題・1 つの方法の結果で、条件の悪化は式の尺度にもよります（未確認）。

| dt s | 条件数（1 ノルム、第 1 歩） | Newton 反復の合計 | x の誤差 | vx の誤差 | lam の誤差 |
| --- | --- | --- | --- | --- | --- |
| 0.02 | 6.46e+3 | 162 | 0.0497 | 0.00785 | 0.28 |
| 0.01 | 2.47e+4 | 300 | 0.0256 | 0.00564 | 0.148 |
| 0.005 | 9.68e+4 | 597 | 0.013 | 0.00328 | 0.076 |
| 0.0025 | 3.83e+5 | 1187 | 0.00653 | 0.00176 | 0.0385 |
| 0.00125 | 1.52e+6 | 2344 | 0.00328 | 0.000909 | 0.0194 |

## 早見表

区分は、公式（公式の助言）、一般論（教科書の一般論）、実験（この教材の実験）です。

| 問題の性質 | 避ける方法 | 何が起きるか | 根拠の区分 | 読むページ |
| --- | --- | --- | --- | --- |
| 剛い系 | 陽的 RK・Adams 法 | 刻みが安定性で縛られ、超えると発散。歩数が異様に増える | 公式（SciPy・MATLAB・CVODE）、一般論、実験 | L1-5、L2-3 |
| 不連続（イベント） | 位置を探さずに越える高次・可変刻みの法 | 棄却、極端に小さい刻み、大きな誤差 | 公式（Wolfram・仕様）、実験 | L1-7 |
| 誤差の保証が要る計算 | 誤差制御のない固定刻み | 精度が刻み任せ。刻みを変えて比べる必要 | 公式（Simulink）、実験 | L1-6 |
| 許容誤差が緩い | `reltol` を 1e-3 より大きく | 公式は理由を書かない。全体の誤差は、増加する解では許容誤差より大きく積み上がる（14.6 倍）。L2-2 の減衰する解では許容誤差以下 | 公式（CVODE）、実験 | L1-6 |
| 許容誤差が厳しい | `reltol` を丸め単位に近く | 丸め誤差の限界に当たる | 公式（CVODE）、実験 | L1-4、L1-6 |
| 振動する成分 | 3〜5 次の BDF | A 安定でなく、虚軸に近い固有値で不安定になりうる | 公式（CVODE）、実験 | L2-4 |
| 大きく疎な系 | 密な線形ソルバー | LU 分解の演算が急増 | 公式（OpenModelica 手引き）、実験（式） | L2-5 |
| 高 index | index を下げずに積分器へ | 条件が悪化。整合な初期値が要る | 公式（仕様・IDA・MATLAB）、実験 | L2-6 |
| 高 index | 微分した式だけを積分（安定化なし） | 拘束から時間の 2 乗でずれる | 実験 | L2-6 |
| 古い方法の整理 | OpenModelica 1.27 の `rungekutta`・`symSolver`・`symSolverSsc`・`qss` | 将来削除。理由は書かれていない | 公式（理由なし） | [L3-1](l3-1-openmodelica-solvers.md) |
| 版が変わった助言 | OpenModelica latest の DASSL | 2.0.0 で削除。IDA を使う。理由は書かれていない | 公式（理由なし） | [L3-1](l3-1-openmodelica-solvers.md) |
| スイッチが多い（逆向き） | 可変刻み | リセットが多く、固定刻みのようにふるまう | 公式（Simulink） | L1-7 |

12 行の根拠の区分は、公式を含むもの 11 行、実験を含むもの 9 行、一般論を含むもの 1 行、実験だけのもの 1 行です。

3 つの区分は、強さが違います。公式の助言は、その製品・その版についての記述で、理由が書かれないことが多い。教科書の一般論は、広く言えるはずですが、この教材は本文を読んでいません。実験は、この問題・この実装で測った事実で、他の問題へは言い切れません。1 つの行に複数の区分が並ぶときは、互いの穴を埋め合うのではなく、別々に読みます。

## 数値例（この教材で実行したもの）

新しい実験は、後退 Euler の上の表だけです（手元で実行、Python 3.14.7。[`dae.py`](../../../src/Python/solvers/dae.py)、[`index3_backward_euler.csv`](../../../data/solvers/index3_backward_euler.csv)）。ほかの数値は、各ページの実験の出力と同じものを引きました。公式の記述は、2026-12-16 に原文を取得して読んだものです。OpenModelica・Simulink・MATLAB は実行していません。

```bash
python3 src/Python/figures/fig_solvers.py
python3 -m unittest tests/test_solver_experiments.py
```

## よくある誤り

- 「非推奨と書かれた方法は悪い方法」: 1.27 の手引きは理由を書きません [323]。latest の DASSL は同じ BDF 法の IDA への案内です [400]。確認: 同じ文書に理由があるか。
- 「公式に書いていなければ安全」: 陽 Euler を非推奨と書いた公式の文は見つけていませんが、剛い系では L1-5 のとおり発散します。
- 「固定刻みは常に悪い」: Simulink は、スイッチの多いモデルと生成コードで固定刻みを使います [402]。
- 「ある製品の助言は他の製品にも当てはまる」: 助言は、その製品の実装についての記述です。

## もっと深く

- 前のページ: [L2-6 DAE の数学](l2-6-dae-math.md)、[L2-4 多段法](l2-4-multistep.md)
- ツール別: [L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)（非推奨を実際に動かした記録と版の差）
- 選ぶ道筋: [L1-8 ソルバーの選び方（早見）](l1-8-choosing.md)、比較表: [L2-8](l2-8-comparison.md)
- ツール別: [L3-2 ほかのツールのソルバー](l3-2-other-tools.md)、[L3-3 ライブラリのソルバー](l3-3-libraries.md)
- 教科書: [314]、[406]（書誌だけ確認。内容は引いていません）。

## 出典

- 確認日: 2026-12-16。Python 3.14.7 で実行（手元）。
- [400] [OpenModelica 利用者の手引き（latest）: Solving Modelica Models](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html)（確認日 2026-12-16。`auto`、DASSL は非推奨で 2.0.0 で削除、IDA を使う。本文を取得。v2.0.0-dev の版）。
- [401] [OpenModelica 利用者の手引き（latest）: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/simulationflags.html)（確認日 2026-12-16。`dassl - deprecated, use ida`。本文を取得）。
- [402] [Simulink: Choose a Solver](https://www.mathworks.com/help/simulink/ug/choose-a-solver.html)（確認日 2026-12-16。スイッチの多いモデルに固定刻み、生成コードは固定刻みだけ。本文を取得。ページに R2026b の表示）。
- [407] [Simulink: Fixed-Step Solvers in Simulink](https://www.mathworks.com/help/simulink/ug/fixed-step-solvers-in-simulink.html)（確認日 2026-12-16。固定刻みソルバーに誤差制御の仕組みが無い。本文を取得。ページに R2026b の表示）。
- [403] [MATLAB: Choose an ODE Solver](https://www.mathworks.com/help/matlab/math/choose-an-ode-solver.html)（確認日 2026-12-16。ode45 を最初に試す、剛い問題は ode15s、`ode15s`・`ode23t` は index 1。本文を取得。ページに R2026b の表示）。
- [406] [Brenan・Campbell・Petzold『Numerical Solution of Initial-Value Problems in Differential-Algebraic Equations』（SIAM、1995）](https://doi.org/10.1137/1.9781611971224)（確認日 2026-12-16。書誌だけ。本文は読んでいない）。
- [314] [Hairer・Wanner『Solving Ordinary Differential Equations II: Stiff and Differential-Algebraic Problems』（Springer、第 2 改訂版）](https://doi.org/10.1007/978-3-642-05221-7)（確認日 2026-12-16。書誌だけ確認。本文は読んでいない）。
- [309] [SciPy: `ivp.py`（`solve_ivp`、main）](https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/ivp.py)（確認日 2026-12-16。陽的 RK は非剛性、RK45 が失敗すれば Radau か BDF。本文を取得）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-16。`dassl (default)`。本文を取得）。
- [315] [Modelica 仕様 3.6: Appendix B Modelica DAE Representation](https://specification.modelica.org/maint/3.6/modelica-dae-representation.html)（確認日 2026-12-16。直接の数値法の条件、Pantelides の算法。本文を取得）。
- [316] [Modelica 仕様 3.6: Chapter 8 Equations](https://specification.modelica.org/maint/3.6/equations.html)（確認日 2026-12-16。8.5 のイベントで積分を止めて再開。本文を取得）。
- [320] [Stiff equation（Wikipedia）](https://en.wikipedia.org/wiki/Stiff_equation)（確認日 2026-12-16。Hairer と Wanner の言葉として「陽解法が働かない問題」。本文を取得。二次情報）。
- [323] [OpenModelica 利用者の手引き 1.27: Solving Modelica Models](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/solving.html)（確認日 2026-12-16。Deprecated Solvers の 4 つ、DASSL の密な線形ソルバー。本文を取得。版なしの URL）。
- [360] [SUNDIALS v7.9.0: IDA Mathematics Considered（`Mathematics.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Mathematics.rst)（確認日 2026-12-16。整合な初期値の計算は index 1 の半陽系。本文を取得）。
- [361] [SUNDIALS v7.9.0: CVODE Usage（`Usage/index.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Usage/index.rst)（確認日 2026-12-16。`reltol`、`lmm` の勧め、Newton と固定点反復の勧め。本文を取得）。
- [366] [Wolfram: Events and Discontinuities in Differential Equations](https://reference.wolfram.com/language/tutorial/NDSolveWhenEvents.html)（確認日 2026-12-16。不連続で刻みが極端に小さくなる。本文を取得。版は不明）。
- 【未確認】教科書の本文（上記 2 冊）。「推奨されない」と一語で書いた公式の文が他にあるか（探した範囲では、OpenModelica の「deprecated」が主）。Simulink の記述が Modelica のツールにも言えるか。条件数の増え方が式の尺度によるか。DASSL を latest で非推奨にした理由。
