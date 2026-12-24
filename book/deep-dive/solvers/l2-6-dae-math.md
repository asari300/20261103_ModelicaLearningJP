# L2-6 DAE の数学

- 段: L2（アルゴリズムの中身）
- 前提: [L1-2 Modelica のモデルとソルバーの受け取る形](l1-2-model-to-solver.md)（付録 B の形）、[L1-7 DAE とイベントの入口](l1-7-dae-events.md)（代数ループ、拘束）、[L2-4 多段法（BDF と Adams）](l2-4-multistep.md)。連立方程式の解き方と、偏微分の初歩
- 読む時間: 約 35 分
- ここで分かること:
  - index が「微分を何回すれば ODE になるか」であること。index 1 と高 index の違い
  - どの式を微分するかを、式と変数のつながり（二部グラフのマッチング）から決める方法。振り子での結果
  - 微分した式だけを積分すると拘束からずれること。ずれと刻み・時間・Baumgarte 安定化の関係
  - 整合な初期値が要る理由。仕様 3.6 の付録 B が書くこと・書かないこと

## index は微分の回数

DAE の（微分）index は、DAE を ODE `x' = f(x, t)` にするまでに式を時間で微分する回数の最小値です。MATLAB の手引きも同じ定義を書きます [403]。

- 05 章の `der(x) = -x + z; 0 = x + z - 1` は index 1 です。`z` を解くだけで済み、1 回微分すれば `z'` が出て ODE になります。
- 並列コンデンサ（L1-2）は、`0 = v1 - v2` を 1 回微分すると `der(v1) = i/(C1+C2)` が出ます（L1-2）。全未知数の導関数を決めるには、もう 1 回微分するので、index 2 です（下の表の最大の微分回数 1 に 1 を足した値）。
- 振り子（下の 5 本）は、拘束 `x^2 + y^2 = L^2` を 2 回微分すると `lam` を状態から決める代数式が出て、さらに 1 回微分すると `lam` の ODE になります（手計算）。index 3 です。

高 index では、拘束が状態どうしの関係になります。付録 B は、直接の数値法は刻みを小さくすると条件が悪くなり、刻み 0 で特異になると書きます [315]。

## どの式を微分するか: Pantelides の算法（この教材の実装）

原論文 [325] は書誌だけを確認しました。以下はこの教材の実装（[`dae.py`](../../../src/Python/solvers/dae.py)）の手順で、原論文の内容としては書きません。式ごとに「どの変数が出るか」だけを見ます。導関数は別の変数で、`x'` と `x` が両方あれば `x` は既知とし、最高階の変数だけを未知とします。

1. 式を未知の変数に 1 対 1 で割り当てます（マッチング）。割り当て済みの式を別の変数へ付け替えながら、空きを探します。
2. 空きに行き着けない式があれば、探索で辿った式をすべて微分します。辿った変数の導関数を足して割り当てを移し、微分した式から 1 をやり直します。
3. 全部の式が割り当てられたら止めます。最大の微分回数に 1 を足したものが、この実装の index です。

```text
E1: der(x) = vx            E2: der(y) = vy
E3: der(vx) = -lam*x       E4: der(vy) = -lam*y - g
E5: 0 = x^2 + y^2 - L^2
```

E5 の `x`・`y` は導関数を持つので既知で、割り当てる未知がありません。E5 を微分した E5' は `x'`・`y'` を含みますが、どちらも E1・E2 に取られ、E1・E2 に他の未知はありません。そこで E5'・E1・E2 を微分して `x''`・`y''` を足すと、E5'' が E1'・E3 を経由して割り当てられます。コードの結果です。

| 例 | 式の数（微分後） | 変数の数 | 割り当てのない式 | 自由度 | 最大の微分回数 | index |
| --- | --- | --- | --- | --- | --- | --- |
| 05 章の例 | 2 | 3 | 0 | 1 | 0 | 1 |
| 並列コンデンサ | 5 | 6 | 1 | 1 | 1 | 2 |
| 直交座標の振り子 | 9 | 11 | 4 | 2 | 2 | 3 |

| 振り子の式（`'` は微分した回数） | 微分した回数 | 割り当てられた変数 |
| --- | --- | --- |
| E1 | 0 | - |
| E2 | 0 | - |
| E3 | 0 | lam |
| E4 | 0 | vy' |
| E5 | 0 | - |
| E5' | 1 | - |
| E1' | 1 | vx' |
| E2' | 1 | y'' |
| E5'' | 2 | x'' |

割り当てのない 4 式（E1・E2・E5・E5'）は、既知の量どうしを結ぶ拘束です。自由度は変数の数から式の数を引いた 11 - 9 = 2 で、振り子の角度と角速度に当たります。割り当ては一通りではありません。

## 状態を選び直す: dummy derivative

微分した式を足すと index は下がりますが、変数（導関数）も増えます。Mattsson と Söderlind の方法は、足した式 1 本ごとに導関数 1 つを新しい代数変数（dummy derivative）に置き換え、index 1 以下で過剰決定でない系にします [404]。

振り子は、E5' から `x*vx + y*vy = 0` が出ます。`(x, vx)` を状態に選べば、`y = -sqrt(L^2 - x^2)`、`vy = -x*vx/y` が代数的に決まります。真下付近でも `y` は 0 から離れているので安全です。`y` を状態にすると、真下の `x = 0` で `vx = -y*vy/x` が 0 で割る形になります。向く変数は運動の途中で変わります。OpenModelica の `--indexReductionMethod` の既定は `dynamicStateSelection` という名前です [322]（中身は読んでいません）。仕様も、高 index では一部の状態変数を非状態に再定義すると書きます [316]。この教材では実行していません。

## 整合な初期値

DAE の初期値は、拘束と、それを微分した式のすべてを満たす必要があります（振り子なら E5 と E5'）。IDA の手引きは `F(t0, y0, y0') = 0` を満たす対を要求し、index 1 の半陽系には整合な値を計算する機能があり、それ以外は利用者が整合な値を渡すと書きます [360]。仕様 8.6 も、index 低減で式と未知数が増え、初期化の式の数をそろえるとします [316]。

index 3 の振り子を、そのまま後退 Euler で解き（Newton 法で 5 つの未知数を同時に解く）、第 1 歩で求まる `lam` を測りました。整合な開始値では 8.496（整合な値の式 `(vx^2 + vy^2 - g*y)/(x^2 + y^2)` の値）のままですが、拘束を破る開始値では刻みを半分にするたびに大きくなります。

| 開始値 | dt = 0.01 s | 0.005 s | 0.0025 s | 0.00125 s |
| --- | --- | --- | --- | --- |
| 整合な開始値 | 8.497 | 8.496 | 8.496 | 8.496 |
| 速度が x vx + y vy = 0 を破る | 33.57 | 58.58 | 108.6 | 208.6 |
| 位置が x^2 + y^2 = L^2 を破る | -66.43 | -291.1 | -1190 | -4785 |

最後の 2 刻みの比は、速度の破れで 1.9 倍、位置の破れで 4.0 倍で、`1/h` と `1/h^2` に近い増え方です。1 歩で拘束を満たすために速度や位置が飛び、その分が `lam` に出ると読めます（切り分けはしていません）。

## index を下げた式だけを積分すると: 拘束のドリフト

E5 を 2 回微分した式で `lam` を決め、4 状態の ODE にして固定刻み RK4 で解きます。長さ 1 m、30 度から静かに放し、40 s 進めて `g = x^2 + y^2 - L^2` の大きさを区間ごとの最大で測りました。元の拘束は式に入っていません。

Baumgarte 安定化 [405] は、`g'' = 0` を `g'' + 2a*g' + b^2*g = 0` に替え、`g` がばねとダンパーのように 0 へ戻るようにします。`a = b = 5` を使いました。

| dt s | 歩数 | 安定化なし 0〜10 s | 10〜20 s | 20〜40 s | 安定化あり 0〜10 s | 10〜20 s | 20〜40 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.1 | 400 | 0.0159 | 0.0652 | 0.282 | 0.000345 | 0.000334 | 0.000333 |
| 0.05 | 800 | 0.00104 | 0.0042 | 0.0169 | 1.95e-5 | 1.85e-5 | 1.85e-5 |
| 0.025 | 1600 | 6.62e-5 | 0.000265 | 0.00106 | 1.15e-6 | 1.08e-6 | 1.08e-6 |
| 0.0125 | 3200 | 4.15e-6 | 1.66e-5 | 6.65e-5 | 6.96e-8 | 6.56e-8 | 6.56e-8 |

![index 1 の形の振り子の拘束の残差。赤の実線（安定化なし）は時間とともに増え、青の破線（Baumgarte）は 2e-5 付近にとどまる](../../../data/solvers/constraint_drift.svg)

- 安定化なしの最大値は、刻みを半分にすると 1/16 になり（20〜40 s の列で 16.7 倍、15.9 倍、16.0 倍）、RK4 の 4 次と合います。
- 時間は、区間が 2 倍になるたびに約 4 倍です（dt = 0.05 s で 4.0 倍、4.0 倍）。ずれは時間の 2 乗で増えています。dt = 0.1 s では 40 s で 0.282（`L^2 = 1` の 28 %）に達しました。
- 安定化ありは区間を通じてほぼ一定で、安定化なしの 20〜40 s の値より 846.5 倍から 1013.9 倍小さくなりました。0 にはなりません。毎歩の誤差と、`g` を戻す力が釣り合う大きさと読めます。

## 仕様 3.6 の付録 B が書くこと

付録 B は、機械系は index 2・3 になりやすいこと、Pantelides の算法で式を微分すべきこと、index 低減後は陽的 RK も使えることを書きます [315]。算法の手順、dummy derivative、状態選択の語は本文になく（L1-2 が直読済み）、手順はツールの領分です。

## 数値例（この教材で実行したもの）

表と図は、標準ライブラリだけの Python の実験の出力です（手元で実行、Python 3.14.7）。実装は [`dae.py`](../../../src/Python/solvers/dae.py)、結果は [`pantelides_summary.csv`](../../../data/solvers/pantelides_summary.csv)、[`pantelides_structure.csv`](../../../data/solvers/pantelides_structure.csv)、[`constraint_drift.csv`](../../../data/solvers/constraint_drift.csv)、[`index3_backward_euler.csv`](../../../data/solvers/index3_backward_euler.csv)、[`index3_inconsistent_start.csv`](../../../data/solvers/index3_inconsistent_start.csv) です。

```bash
python3 src/Python/figures/fig_solvers.py
python3 -m unittest tests/test_solver_experiments.py
```

OpenModelica・IDA は未実行です。

## よくある誤り

- 「index 3 のモデルは、ソルバーを替えれば解ける」: 付録 B は、先に index を下げることを求めます [315]。後退 Euler は、整合な開始値なら進みましたが、条件が悪くなります（L2-7）。
- 「微分した式を積分すれば拘束も守られる」: 守られません。
- 「Pantelides の算法は、状態も選ぶ」: 微分する式を決めるだけです。状態は別に選びます。

## もっと深く

- 前のページ: [L2-5 陰解法の中身](l2-5-implicit-newton.md)、[L1-7 DAE とイベントの入口](l1-7-dae-events.md)
- 次のページ: [L2-7 「推奨されない」の根拠](l2-7-not-recommended.md)（高 index をそのまま積分する場合の位置づけ）
- 教科書: Hairer・Wanner の第 2 巻 [314]、Brenan・Campbell・Petzold の本 [406]（書誌だけ確認。内容は引いていません）。
- Σ 法、Hessenberg 形、収束の理論、投影法は、まだ扱っていません。

## 出典

- 確認日: 2026-12-16。Python 3.14.7 で実行（手元）。
- [403] [MATLAB: Choose an ODE Solver](https://www.mathworks.com/help/matlab/math/choose-an-ode-solver.html)（確認日 2026-12-16。微分 index の定義文、`ode15s`・`ode23t` は index 1。本文を取得）。
- [404] [Mattsson・Söderlind「Index Reduction in Differential-Algebraic Equations Using Dummy Derivatives」（SIAM J. Sci. Comput. 14(3), 1993）](https://doi.org/10.1137/0914043)（確認日 2026-12-16。書誌と Crossref の要旨だけ。本文は読んでいない）。
- [405] [Baumgarte「Stabilization of constraints and integrals of motion in dynamical systems」（Comput. Methods Appl. Mech. Eng. 1(1), 1972）](https://doi.org/10.1016/0045-7825%2872%2990018-7)（確認日 2026-12-16。書誌だけ。本文は読んでいない）。
- [406] [Brenan・Campbell・Petzold『Numerical Solution of Initial-Value Problems in Differential-Algebraic Equations』（SIAM、1995）](https://doi.org/10.1137/1.9781611971224)（確認日 2026-12-16。書誌だけ。本文は読んでいない）。
- [314] [Hairer・Wanner『Solving Ordinary Differential Equations II: Stiff and Differential-Algebraic Problems』（Springer、第 2 改訂版）](https://doi.org/10.1007/978-3-642-05221-7)（確認日 2026-12-16。書誌だけ確認。本文は読んでいない）。
- [315] [Modelica 仕様 3.6: Appendix B Modelica DAE Representation](https://specification.modelica.org/maint/3.6/modelica-dae-representation.html)（確認日 2026-12-16。index 2・3、直接の数値法の条件、Pantelides の算法、index 低減後の陽的 RK。本文を取得）。
- [316] [Modelica 仕様 3.6: Chapter 8 Equations](https://specification.modelica.org/maint/3.6/equations.html)（確認日 2026-12-16。8.3.6 の高 index での状態の再定義、8.6 の初期化。本文を取得）。
- [322] [OpenModelica 利用者の手引き 1.27: OpenModelica Compiler Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omchelptext.html)（確認日 2026-12-16。`--indexReductionMethod` の既定。本文を取得。版なしの URL）。
- [325] [Pantelides「The Consistent Initialization of Differential-Algebraic Systems」（SIAM J. Sci. Stat. Comput. 9(2), 1988）](https://doi.org/10.1137/0909014)（確認日 2026-12-16。書誌だけ確認。本文は読んでいない）。
- [360] [SUNDIALS v7.9.0: IDA Mathematics Considered（`Mathematics.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Mathematics.rst)（確認日 2026-12-16。初期条件の節。index 1 の半陽系の整合な初期値の計算、それ以外は利用者が渡す。本文を取得）。
- 【未確認】Pantelides の算法の原論文の手順（この教材の実装との異同）。dummy derivative の選び方の詳細。Baumgarte の原論文の式と、パラメータの選び方の指針。高 index の DAE への BDF の収束の理論（教科書は未読）。条件数の増え方（刻みの 2 乗に反比例）が、式の並べ方と尺度によるかどうか。
