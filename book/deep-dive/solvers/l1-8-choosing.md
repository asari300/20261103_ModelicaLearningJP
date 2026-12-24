# L1-8 ソルバーの選び方（早見）

- 段: L1（もう少し詳しく）
- 前提: [L1-1](l1-1-glossary-map.md) の用語。ほかのページは、図と表の「読むページ」から降りられます
- 読む時間: 約 25 分
- ここで分かること:
  - 自分のモデルの性質を、イベント、剛さ、DAE と index、精度と速さ、実時間、FMU、連成の順に問い、読むページをたどる 1 つの流れ
  - 症状（刻みが極端に小さい、成功と出るのに値がおかしい、許容誤差を詰めても誤差が減らない、切替の回数が合わない、道具を変えたら結果が変わった）から、疑う原因と読むページを引く表
  - OpenModelica 1.27.2 で最初に比べる旗と、その根拠が公式の助言ではなく、この教材の実行であること

## このページの使い方

このページは、ソルバーを 1 つに決めるものではありません。公式の文書が書いていることと、この教材の実験でこうだったことを、問いの順に並べて、読むページへ案内します。根拠は、表の「区分」の列で「公」（公式の文書の記述）と「実」（この教材の実験・実行）に分けます。「最良」と言い切れる根拠は、どちらにもありません。避ける理由は [L2-7](l2-7-not-recommended.md) に、方法ごとの特性の比較は [L2-8](l2-8-comparison.md) にあります。ここでは繰り返さず、選ぶ道筋だけを書きます。略語は、ME・CS が FMU の 2 方式（[20 章](../../chapters/20-fmi.md)）、BDF・RK・Dormand–Prince が方法の名前（[L2-8](l2-8-comparison.md)）です。

## 判断の流れ

```mermaid
flowchart TD
  S[自分のモデル] --> Q1{切替や不連続はあるか}
  Q1 -->|ある| E1[切替の時刻を探して積分を止める L1-7 L3-9]
  Q1 -->|ない| Q2
  E1 --> Q2{剛いか}
  Q2 -->|剛い| I[陰的な方法 BDF や陰的 RK L1-5 L2-3 L2-5]
  Q2 -->|剛くない| X[陽的な RK から始める L2-1 L2-2]
  Q2 -->|分からない| T[陽的な方法で試し 発散と歩数を見る L1-5]
  I --> Q3{代数方程式はあるか}
  X --> Q3
  T --> Q3
  Q3 -->|index 1 まで| D1[残差形の DAE の積分器 L1-2 L2-6]
  Q3 -->|index 2 以上| D2[先に index を下げる L2-6]
  Q3 -->|ない| Q4
  D1 --> Q4
  D2 --> Q4
  Q4{精度と速さのどちらか} -->|精度| A1[許容誤差を変えて比べる L1-6]
  Q4 -->|速さ| A2[次数と段の費用を見る L1-4 L2-8]
  A1 --> Q5
  A2 --> Q5
  Q5{実時間か固定刻みが要るか} -->|要る| F1[固定刻みで刻みを変えて比べる L1-6 L2-7]
  Q5 -->|要らない| Q6
  F1 --> Q6
  Q6{FMU で渡すか} -->|CS| C1[中のソルバーは作る側が決める L3-5]
  Q6 -->|ME| C2[取り込む側が積分しイベントを探す L3-6 L3-9]
  Q6 -->|渡さない| Q7
  C1 --> Q7
  C2 --> Q7
  Q7{ほかのモデルと連成するか} -->|する| M1[連成の刻みと安定を見る L3-7]
  Q7 -->|しない| Z[ツールの旗を見る L3-1 L3-4]
  M1 --> Z
```

図の問いの順に、根拠を書きます。問いは重なります。剛くて切替もあるモデルは、両方の枝を通ります。

**イベントはあるか。** `when` や `if` で条件が切り替わるモデルは、積分を止めて切替の時刻を探します。仕様は、イベントでは積分を止め、処理して再開すると定めます [316]。切替が歩の中に落ちるままの RK4 は、刻みを細かくしても誤差が 0.004465、0.0004408、0.003012 と上下し、歩を切ると 4.811e-08 まで下がりました（L1-7）。

**剛いか。** SciPy は、まず陽的な RK45 を試し、反復が異様に多い、発散する、失敗するなら剛い可能性が高いので、Radau か BDF を使うよう書きます [309]。MATLAB も、`ode45` を最初に試し、遅ければ `ode15s` を試すと書きます [403]。CVODE は、Adams を非剛性向き、BDF を剛性向きとします [361]。この教材の 2 蓄熱体の系（固有値 -1 と -1000）では、前進 Euler は刻み 0.0025 s で発散し、後退 Euler は刻み 0.02 s でも最大誤差 0.001824 で進みました（L1-5）。

**DAE か。index は。** 簡単に解けない形で代数方程式が混ざると、右辺の評価ごとに Newton 反復が入ります（L1-7）。仕様の付録 B は、index が高いとき Pantelides の算法で index を下げることを求め、下げたあとなら陽的な RK も使えると書きます [315]。IDA の整合な初期値の計算は、index 1 の系が対象です [360]。index 3 の振り子を下げずに後退 Euler へ渡すと、行列の条件数は刻みを半分にするごとに約 4 倍に悪化しました（L2-6、L2-7）。

**精度と速さのどちらか。** 可変刻みは、同じ最大誤差に要る `f` の評価回数が、固定刻みの 1/1.41 から 1/3.39 でした（L1-6）。次数が高いと評価回数が減る例もあります。誤差 1e-3 V 以下に要る評価は、Euler が 1280 回、RK4 が 40 回です（L1-4）。ただし許容誤差は局所の物差しで、`rtol` 1e-6 で 80 s 走ると誤差は `rtol` の 14.6 倍でした。CVODE の手引きは、許容誤差を欲しい精度の 0.01 倍にするよう勧めます [361]。

**実時間か、固定刻みが要るか。** 固定刻みは、歩数が走る前に決まります（L1-6）。Simulink の手引きは、スイッチの多いモデルに固定刻みを勧め、生成したコードに使えるのは固定刻みだけと書きます [402]。固定刻みのソルバーに誤差制御はなく、精度は刻みで決まります [407]。omc の `euler` は RoomControl で 99212 歩（統計の値。実際の積分は 757 回で、差は数え方の重複）、最大誤差は 0.9992 K でした（L3-1）。

**FMU で渡すか。** CS の FMU の中のソルバーは、FMI の仕様の外にあります。OpenModelica 1.27.2 の CVODE の FMU は、取り込み側の許容誤差を無視しました（L3-5）。ME の FMU は、取り込む側の積分器が積分とイベントの探索をします。切替の回数が合わないときは、積分器を初期化し直しているかを疑います（L3-6、L3-9）。

**連成するか。** 部品が安定でも、陽的な連成は不安定になります。Jacobi 型で部品が Euler 1 回のとき、`λH` が 2 を超えると不安定でした（L3-7）。状態を戻せない FMU は、反復による連成ができません（L3-5）。

## 症状から引く表

症状から、疑う原因と読むページを引きます。1 つの症状に原因が複数あるので、数字は代表の 1 つです。

| 症状 | 疑う原因 | この教材の数字（出どころ） | 読むページ | 区分 |
| --- | --- | --- | --- | --- |
| 刻みが極端に小さくなる、歩数が異様に多い | 剛い系に陽的な方法、不連続の上の可変刻み、`atol` が小さすぎる | 前進 Euler は刻み 0.0025 s で 36 歩目に発散（`solvers/two_mode.csv`）。SciPy の助言 [309] | [L1-5](l1-5-stiffness.md)、[L1-7](l1-7-dae-events.md)、[L1-6](l1-6-step-control.md) | 実・公 |
| 成功と表示されるのに値がおかしい | 安定でない刻み、必要な旗の欠け | omc の Stiff2 の `euler` は「成功」で最大誤差 inf（`solver-om/methods.csv`） | [L3-1](l3-1-openmodelica-solvers.md)、[L1-5](l1-5-stiffness.md) | 実 |
| 許容誤差を詰めても誤差が減らない（FMU） | 許容誤差が中のソルバーに届かない | 許容誤差 1e-3 でも 1e-10 でも 0.0005793 K（`solver-om/fmu_tolerance.csv`） | [L3-5](l3-5-fmu-embedded-solvers.md)、[L3-6](l3-6-other-fmu-types.md) | 実 |
| 許容誤差を詰めても誤差が減らない（切替のあるモデル） | 局所の物差し、切替のずれの積み上がり | RoomControl の dassl は 1e-3 で 0.01092、1e-4 で 0.02466（`solver-om/tolerance.csv`） | [L1-6](l1-6-step-control.md)、[L3-1](l3-1-openmodelica-solvers.md) | 実 |
| 刻みを小さくしても下げ止まる | 丸め誤差 | RK4 の最大誤差が 3.44e-15 から 2.44e-15（刻みを半分に。`solvers/order_slopes.csv`） | [L1-4](l1-4-order-accuracy.md) | 実 |
| 切替の回数が合わない | イベントを探す側がいない、1 歩に零点が複数、初期化し直さない | FMPy 0.3.26 の CVode は 68 / 127。毎回初期化し直す包みで 127（`solver-borrow/cvode_events.csv`） | [L3-9](l3-9-borrowing-solvers.md)、[L3-6](l3-6-other-fmu-types.md)、[L1-7](l1-7-dae-events.md) | 実 |
| 道具を変えたら結果が変わった | 許容誤差の既定・意味・実装の違い | 同じ `tolerance` 1e-6 の RoomControl で、dassl は 0.0122 K、gbode は 1.555e-05 K（`solver-om/methods.csv`） | [L3-1](l3-1-openmodelica-solvers.md)、[L3-2](l3-2-other-tools.md)、[L3-4](l3-4-rumoca-solvers.md) | 実・公 |
| 拘束がずれる、初期化に失敗する | 微分した式だけの積分、整合でない初期値 | 刻み 0.1 s で拘束のずれが 0.01594（0〜10 s）から 0.2816（20〜40 s）（`solvers/constraint_drift.csv`） | [L2-6](l2-6-dae-math.md)、[L1-9](l1-9-initialization.md) | 実 |
| 大きな系で遅い | 密な線形ソルバー | n = 1000 の LU 分解は三重対角の約 166833 倍の演算（[L2-5](l2-5-implicit-newton.md) の式の値） | [L2-5](l2-5-implicit-newton.md) | 実（式） |
| 連成の刻みを大きくすると発散する | 陽的連成の安定の境目 | Jacobi 型、部品は Euler 1 回で `λH` の上限 2.0000（`solver-cosim/stability_limits.csv`） | [L3-7](l3-7-master-algorithm.md) | 実 |

## OpenModelica 1.27.2 で最初に比べる旗

手引き（公）は、`-s` の既定を `dassl` とし、理由を「陰的・高次・多段で、広い範囲のモデルで安定」と書くだけで、モデルごとの選び方は書きません [323]。latest の手引きは、既定を `auto` に変え、DASSL を非推奨とします [47]。以下は公式の助言ではなく、この教材の 3 モデル（RC、Stiff2、RoomControl）の実行（L3-1。手元の omc 1.27.2、2026-12-16）に基づく手順です。結果が疑わしいときは、同じモデルを次の 3 通りで動かして並べます。

```bash
./Model -s=dassl -tolerance=1e-6    # 既定
./Model -s=dassl -tolerance=1e-8    # 許容誤差を 100 分の 1
./Model -s=gbode -tolerance=1e-6    # 汎用の RK
```

| 実行 | RC（f 評価、最大誤差 V） | Stiff2（f 評価、最大誤差） | RoomControl（f 評価、最大誤差 K） |
| --- | --- | --- | --- |
| `-s=dassl -tolerance=1e-6` | 90、2.719e-06 | 202、1.899e-06 | 2329、0.0122 |
| `-s=dassl -tolerance=1e-8` | 142、4.069e-08 | 364、4.207e-08 | 3998、0.0007213 |
| `-s=gbode -tolerance=1e-6` | 198、2.074e-07 | 414、1.607e-07 | 5107、1.555e-05 |

3 つの結果が近ければ、この 3 モデルでは結果が積分法に左右されにくいと読めます。離れたら、上の流れの切替と剛さを疑います。同じ `tolerance` 1e-6 では、`dassl`・`ida`・`cvode`・`gbode` のうち `gbode` の最大誤差が 3 モデルとも最小で、評価回数は `dassl` の約 2 倍でした。許容誤差の意味が方法ごとに違うので、`dassl` を 1e-8 にすると、RC と Stiff2 は評価が少なく最大誤差も小さくなり、RoomControl は `gbode` のほうが最大誤差が小さいままです。順位は問題と許容誤差で入れ替わります（RoomControl の 1e-3 では `dassl` の 0.01092 が `gbode` の 0.01541 より小さい）。公式が `gbode` を勧めているわけではありません。omc 1.28.0-dev.beta.2 では、ほかの 5 モデルでも `gbode`（既定の `esdirk4`）の最大差は `dassl` より小さく、`f` は 2.2〜4.3 倍でした。

## 数値例（この教材で実行したもの）

このページのための新しい実行はありません。表と本文の数字は、L1-4〜L1-7、L2-5〜L2-7、L3-1〜L3-9 の実験と実行の CSV を読んだもので、出どころは表の列に書きました。OpenModelica の数字は手元の omc 1.27.2・MSL 4.1.0（2026-12-16）の実行で、CI ではありません。実行しなかったものは、商用ツールと、SciPy・SUNDIALS を直接呼ぶ実行です。

```bash
python3 -m unittest tests/test_solver_summary.py
```

試験は、症状の表と上の比較表の数字が CSV と一致することと、「読むページ」の行き先があることを確かめます。

## よくある誤り

- 「図を上から順に、当てはまる 1 つを選べばよい」: 条件は重なります。確認: 剛さとイベントの両方の枝を読みます。
- 「表の数字で、方法の優劣が決まる」: 数字は 1 つの問題・1 つの道具・1 つの許容誤差での値です。確認: 許容誤差を 2〜3 通り振って並べます（L3-1）。
- 「既定のソルバーが最良」: 手引きが書くのは既定の理由だけで、latest では既定が変わりました [47]。
- 「成功と表示されたから正しい」: 成功の表示と値の正しさは別です。確認: 結果の最後の行が有限か、切替の数が厳密と合うかを見ます。

## もっと深く

- 避ける理由: [L2-7 「推奨されない」の根拠](l2-7-not-recommended.md)
- 方法ごとの特性: [L2-8 特性・アルゴリズム・実装の比較表](l2-8-comparison.md)
- 道具ごとの旗: [L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)、[L3-4 Rumoca のソルバー](l3-4-rumoca-solvers.md)
- ほかのツール: [L3-2](l3-2-other-tools.md)。他の CAE のソルバー: [L3-8](l3-8-solver-in-other-cae.md)。外部のソルバーを借りる: [L3-9](l3-9-borrowing-solvers.md)
- 初期化・クロック・密出力・疎行列と Krylov 法・実時間と固定刻み: [L1-9](l1-9-initialization.md)、[L1-10](l1-10-clocks.md)、[L2-9](l2-9-dense-output.md)、[L2-10](l2-10-sparse-krylov.md)、[L3-10](l3-10-fixed-realtime.md)
- Radau 系・追加のツール: [L2-11](l2-11-radau-ros-imex.md)、[L3-12](l3-12-more-tools.md)
- 全体の入口: [ソルバーの掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-17。このページは原文を取り直していません。各行の確認日は、引いた先のページが原文を読んだ日です。
- 本文の監査（S201、2026-12-24）: 5 モデルの `gbode` は `data/open-causes-2026-12b/gbode_other_models.csv` の `esdirk4` の行（`radauIIA2`・`dopri45` には `dassl` より最大差が大きいモデルがある）。
- 原因の切り分け（S194、2026-12-23）: 手元の再計算と omc 1.28.0-dev.beta.2 の実行。結果の表・条件・棄却した説明は `data/open-causes-2026-12b/`（README.md）。
- [47] [Simulation](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html)（確認日 2026-12-16。latest（v2.0.0-dev）の既定 `auto` と DASSL の非推奨）
- [309] [SciPy `solve_ivp` の実装](https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/ivp.py)（確認日 2026-12-17。RK45 を最初に試し、剛ければ Radau か BDF）
- [315] [Modelica 仕様 3.6: Appendix B Modelica DAE Representation](https://specification.modelica.org/maint/3.6/modelica-dae-representation.html)（確認日 2026-12-16。index 低減後は陽的な RK も使えること）
- [316] [Modelica 仕様 3.6: Chapter 8 Equations](https://specification.modelica.org/maint/3.6/equations.html)（確認日 2026-12-16。8.5 のイベント（積分を止め、処理し、再開））
- [323] [OpenModelica 利用者の手引き 1.27: Solving Modelica Models](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/solving.html)（確認日 2026-12-17。`-s` の既定 `dassl` の理由）
- [360] [SUNDIALS v7.9.0 IDA Mathematics Considered](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Mathematics.rst)（確認日 2026-12-17。IDA の整合な初期値の計算は index 1）
- [361] [SUNDIALS v7.9.0 CVODE Usage](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Usage/index.rst)（確認日 2026-12-17。CVODE の助言（Adams・BDF、許容誤差の目安））
- [402] [Simulink: Choose a Solver](https://www.mathworks.com/help/simulink/ug/choose-a-solver.html)（確認日 2026-12-17。Simulink の固定刻み・生成コードの助言）
- [403] [MATLAB: Choose an ODE Solver](https://www.mathworks.com/help/matlab/math/choose-an-ode-solver.html)（確認日 2026-12-17。ode45 を最初に試すこと）
- [407] [Simulink: Fixed-Step Solvers in Simulink](https://www.mathworks.com/help/simulink/ug/fixed-step-solvers-in-simulink.html)（確認日 2026-12-17。固定刻みソルバーには誤差制御がないこと）
- 【未確認】商用ツールの選び方の助言（L3-2 は文書の記述だけ）。omc 1.27.2 での、ここで挙げた 3 モデル以外の `gbode` と `dassl` の優劣（1.28.0-dev では 5 モデルで確かめた）。最新版（v2.0.0-dev）の `auto` が選ぶ方法の実行。
