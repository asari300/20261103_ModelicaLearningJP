# L2-11 Radau IIA・Rosenbrock・IMEX（BDF 以外の剛い系の方法）

- 段: L2（アルゴリズムの中身）
- 前提: [L2-3 安定領域と A 安定・L 安定](l2-3-stability-regions.md)、[L2-5 陰解法の中身](l2-5-implicit-newton.md)、[L1-5 剛性とは](l1-5-stiffness.md)
- 読む時間: 約 40 分
- ここで分かること:
  - Radau IIA（完全陰的 RK）、Rosenbrock（線形陰的 RK）、IMEX（右辺を剛い部分と剛くない部分に分ける）が、陰的 Euler と何を変えた方法か。1 歩の費用の中身
  - 剛い問題で次数が下がる現象（次数低下）。同じ表から、傾きが Radau では段次数に近いこと（ROS2 は別）
  - 許容誤差が緩いと Rosenbrock、厳しいと Radau が安くなる傾向。OpenModelica の `gbode` の実行結果（手元）

## 3 つの方法

L2-4 の BDF は過去の値を使う多段法です。この 3 つは 1 歩法で、1 歩の中で複数の段を使います。

**Radau IIA** は完全陰的な Runge–Kutta 法です。`s` 段で、次数は `2s-1`（2 段で 3 次、3 段で 5 次）。段の値 `s*n` 個を、1 つの非線形方程式として Newton 法で解きます。最終段が 1 歩の終わりの点なので、`R(z)` は `z` が大きいと 0 に近づきます（実験 1）。SciPy の `Radau` は 5 次の Radau IIA で、誤差は 3 次の埋め込み式で見積もります [309]。実装では `A` を固有分解し、`s*n` 元の系を `n` 元の実数 1 つと複素 1 つの LU に分けます [792]。

**Rosenbrock 法**は Newton 反復をやめた陰的 RK です。各段で、`I - γhJ` の線形方程式を 1 回だけ解きます [796]。この教材の ROS2 は `γ = 1 + 1/√2` として（係数は [921] と一致。式は [797]）、`(I - γhJ)k1 = f(y)`、`(I - γhJ)k2 = f(y + hk1) - 2k1`、`y_new = y + 1.5hk1 + 0.5hk2` です。ヤコビアンの評価 1 回、LU 1 回、解 2 回、`f` 2 回で、反復がなく、1 歩の費用が一定です。

**IMEX** は `y' = f_I(y) + f_E(y)` と分け、剛い `f_I` だけを陰的に、剛くない `f_E` を陽的に扱います。ARKODE の文書は、陰的に解くのは `f^I` の成分だけと説明します [469]。IMEX の RK 法は [798]（書誌のみ）。この教材は IMEX Euler（`(I - hA)y_new = y + h f_E(y)`）だけを試します。

## 実験 1: 次数と次数低下

Prothero–Robinson 型の `y' = λ(y - t^6) + 6t^5`（厳密解は `t^6`）を、`t = 1` まで固定刻みで解きました。「傾き」は、刻み数を倍にしたときの誤差の比の `log2` で、最後の 2 点から求めます。`λ = -1` は剛くない場合（8・16・32 歩）、`λ = -1e6` は剛い場合（5・10・20・40 歩）です。最後の列は、`z = hλ = -1e6` で試験方程式を 1 歩進めた値 `R(z)` です。

| 方法 | 傾き（剛くない） | 傾き（剛い） | z = -1e6 の R(z) |
| --- | --- | --- | --- |
| 後退 Euler | 1.01 | 0.95 | 1e-6 |
| ROS2 | 1.76 | 1.90 | 8.28e-7 |
| Radau IIA 2 段 | 3.00 | 1.96 | -2e-6 |
| Radau IIA 3 段 | 5.00 | 2.97 | 3e-6 |
| 台形則 | - | - | -1 |

剛い場合（λ = -1e6）の `t = 1` での最大誤差です。

| 方法 | 5 歩 | 10 歩 | 20 歩 | 40 歩 |
| --- | --- | --- | --- | --- |
| 後退 Euler | 2.31e-6 | 1.31e-6 | 7.02e-7 | 3.63e-7 |
| ROS2 | 0.244 | 0.0808 | 0.0232 | 0.0062 |
| Radau IIA 2 段 | 4.13e-7 | 1.17e-7 | 3.13e-8 | 8.07e-9 |
| Radau IIA 3 段 | 3e-8 | 4.1e-9 | 5.4e-10 | 6.89e-11 |

![剛い場合（λ = -1e6）の最大誤差と刻み数（両対数）。後退 Euler は傾き 1、ROS2 と Radau IIA 2 段は約 2、3 段は約 3](../../../data/solver-extra-b/rri_stiff.svg)

剛くない場合は、次数が表の期待どおり（1・2・3・5。ROS2 は刻みが粗く 1.76）です。剛い場合は、Radau IIA 2 段が 3 → 2、3 段が 5 → 3 に下がりました。これが次数低下です。試験は、2 段・3 段の Radau IIA の段次数を、段の係数から 2・3 と数えます（次数は 3・5）。剛い場合の傾きが段次数に近いことは、この問題での観察です。ROS2 には当てはめません（段次数 1 に対し 1.90）。後退 Euler と Radau は、λ を 10 倍にすると誤差が約 10 分の 1 になり（Radau 2 段・5 歩で λ = -1e5、-1e6、-1e7 に 4.13e-6、4.13e-7、4.12e-8）、誤差は `h^段次数/|λ|` に比例します。ROS2 は λ によらず 0.244 です。`|hλ|` が小さいと傾きは元の次数へ戻ります（λ = -100 の Radau 3 段で 4.89）。理由の議論は教科書にあります [314] が、本文を読んでいません【未確認】。`R(-1e6)` は、後退 Euler・ROS2・Radau でほぼ 0、台形則は -1 です。L 安定は剛い成分を消し、台形則は符号を変えて残します。

## 実験 2: 非線形の鎖での費用

L2-5 の鎖（`n = 10`、`c = 200`、`κ = 50`、`t = 0.5`。固有値は -16 から -800 ほど）を、固定刻み 10 歩で進めました。Newton は、歩の初めのヤコビアンと LU を使い回し、残差が 1e-12 を切るまで回します。演算は、L2-5 と同じ数え方（`f` は `3n`、密な LU は `(n^3-n)/3`、解は `n^2`）です。Radau は `3n` 元の密な行列で数えるので、手の込んだ実装（前節の分解）よりは高く見積もっています。

| 方法 | 最大誤差 | f の回数 | ヤコビアン | LU | 解 | 演算 | 最大の Newton 反復 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 後退 Euler | 4.43e-5 | 92 | 10 | 10 | 82 | 14260 | 31 |
| ROS2 | 1.15e-5 | 20 | 10 | 10 | 20 | 5900 | 0 |
| Radau IIA 2 段 | 6.82e-8 | 136 | 10 | 10 | 58 | 53880 | 26 |
| Radau IIA 3 段 | 1.97e-9 | 195 | 10 | 10 | 55 | 145250 | 23 |

後退 Euler と Radau の Newton 反復は、最悪 31 回・26 回・23 回でした。次の表は目標の誤差に届く最小の歩数（候補は 3 から 3000 の 91 通り。7 % ずつ増やした整数）と、そのときの演算です。

| 目標の誤差 | 後退 Euler | ROS2 | Radau IIA 2 段 | Radau IIA 3 段 |
| --- | --- | --- | --- | --- |
| 0.0001 | 8 歩 / 13540 | 5 歩 / 2950 | 4 歩 / 43080 | 4 歩 / 96710 |
| 1e-6 | 48 歩 / 38730 | 26 歩 / 15340 | 6 歩 / 43000 | 5 歩 / 100840 |
| 1e-8 | 1986 歩 / 1092350 | 261 歩 / 153990 | 21 歩 / 93460 | 8 歩 / 123130 |
| 1e-10 | 届かない | 2603 歩 / 1535770 | 101 歩 / 380060 | 20 歩 / 254860 |

緩い目標では ROS2 が安く、1e-8 では Radau IIA 2 段、1e-10 では 3 段が最安です。後退 Euler は 1e-10 に 3000 歩でも届きません。倍々の候補（3、5、10、…）では 1e-8 の最安が 3 段に見えました。順位は候補の粗さで入れ替わります。表はこの問題と数え方での結果です。

## 実験 3: IMEX Euler

`n = 40`、`c = 400` の鎖を、`t = 0.2` まで進めました。拡散の部分（三重対角、固有値は -1600 ほど）を陰的に、立方の項 `-κu³` を陽的に扱います。陽的 Euler の安定の限界は `2/|λmax|`、約 0.00125 です。表は最大誤差で、行列は一度だけ分解しています。立方の項の評価も `f` 全体の費用に数え、IMEX にはやや不利です。

| 方法 | 20 歩 | 40 歩 | 80 歩 | 160 歩 | 320 歩 |
| --- | --- | --- | --- | --- | --- |
| 陽的 Euler | 不安定 | 不安定 | 不安定 | 0.0139 | 0.000139 |
| IMEX Euler | 0.00176 | 0.00091 | 0.000464 | 0.000235 | 0.000118 |
| 後退 Euler（Newton） | 0.00237 | 0.00116 | 0.000571 | 0.000283 | 0.000141 |

| 方法 | 20 歩 | 40 歩 | 80 歩 | 160 歩 | 320 歩 |
| --- | --- | --- | --- | --- | --- |
| 陽的 Euler | - | - | - | 19200 | 38400 |
| IMEX Euler | 4838 | 9598 | 19118 | 38158 | 76238 |
| 後退 Euler（Newton） | 21992 | 37980 | 67744 | 126956 | 246012 |

IMEX Euler は陽的 Euler の限界の 8 倍の刻み（20 歩）でも安定でした。誤差は後退 Euler と同じ桁で、演算は 3.2〜4.6 倍少なく済みました。

## 道具での現れ方

OpenModelica の `gbode` は、`-gbm` に `radauIIA2`〜`radauIIA7`（次数 3〜13、L 安定）などを選べ、既定は `esdirk4` です [310]、[323]。Rosenbrock と IMEX は、1.27.2 の `-gbm` の一覧と実行にありません [926]。SciPy は `Radau` [309]、Julia の SciML は `RadauIIA3/5/9`・`Rosenbrock23`・`Rodas5P`・`KenCarp4`（IMEX の分割つき）を挙げます [794]。SUNDIALS の ARKODE は IMEX を扱います [469]。Assimulo は Hairer の `Radau5`・`Rodas` を使えます [475]。

手元の omc で、同じ鎖（許容誤差 1e-6、出力 50 区間）を動かした結果です。誤差は RK4（刻み 1e-4）の `u[5]` との差です。

| 方法 | 歩数 | f の回数 | ヤコビアンの評価 | 基準との差 |
| --- | --- | --- | --- | --- |
| dassl | 147 | 178 | 20 | 1.3e-8 |
| cvode | 150 | 171 | 3 | 8.7e-10 |
| gbode・impl_euler | 3701 | 4506 | 2 | 1.7e-7 |
| gbode・sdirk2 | 366 | 911 | 2 | 8e-8 |
| gbode・esdirk4 | 64 | 527 | 5 | 1.3e-8 |
| gbode・radauIIA2 | 286 | 793 | 3 | 4e-8 |
| gbode・radauIIA3 | 74 | 339 | 5 | 1.9e-9 |

次数 1 の `impl_euler` は 3701 歩、次数 4 の `esdirk4` は 64 歩、次数 5 の `radauIIA3` は 74 歩でした。`f` の回数は、この問題では dassl・cvode の 178・171 が最少です。

## 数値例（この教材で実行したもの）

標準ライブラリだけの Python の出力です（手元で実行、Python 3.14.7）。実装は [`stiff_rri.py`](../../../src/Python/solvers/stiff_rri.py)、結果は [`data/solver-extra-b/`](../../../data/solver-extra-b/README.md) の `rri_*.csv`・`imex.csv` です。omc の表は `omc_stiff.csv`（手元の omc 1.27.2。試験は読むだけ）です。

```bash
python3 src/Python/figures/fig_solver_extra_b.py
python3 -m unittest tests/test_solver_extra_b.py
python3 src/Modelica/solver-experiments/refresh_solver_extra_b.py   # omc が要る。試験は呼ばない
```

試験は、Radau IIA の次数と段次数、各方法の次数の傾き、`R(-1e6)`、Newton の収束、表の数値の一致を確かめます。商用ツール・SciPy・Julia の実行はしていません。

## よくある誤り

- 「陰的 RK なら、剛い問題でも設計どおりの次数が出る」: 次数低下で下がります。確認: 剛い設定で刻みを半分にして、誤差の傾きを見る。
- 「Rosenbrock 法は、Newton 反復がないので常に速い」: 精度を上げると歩数が増えます（実験 2、1e-8 以降）。確認: 目標の誤差ごとに費用を比べる。
- 「IMEX は、陽的な部分も安定になる」: 陽的に扱った部分には、陽的 Euler の限界が残ります。確認: `f_E` だけの固有値で `h` を見積もる。
- 「`radauIIA3` は、いつも `esdirk4` より速い」: この鎖では歩数は近く、`f` の回数は少なく済みました。ほか 4 問題も同じ向きです。

## もっと深く

- 前のページ: [L2-10 疎行列と Krylov 法](l2-10-sparse-krylov.md)
- [L2-4 多段法](l2-4-multistep.md)、[L2-1 ルンゲ＝クッタ法と Butcher 表](l2-1-runge-kutta-butcher.md)、[L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)
- 次のページ: [L2-12 感度方程式を積分器に足すと何が増えるか](l2-12-sensitivity.md)
- 剛性の判定法、Rosenbrock-W 法（ヤコビアンが近似でもよい方法）、IMEX の高次の表、`gbode` の 2 段階（bi-rate）は、まだ扱っていません。

## 出典

- 確認日: 2026-12-17。Python 3.14.7 と OpenModelica 1.27.2 で実行（手元）。
- 原因の切り分け（S194、2026-12-23）: 手元の再計算と omc 1.28.0-dev.beta.2 の実行。結果の表・条件・棄却した説明は `data/open-causes-2026-12b/`（README.md）。
- [309] [SciPy `solve_ivp` の実装（`ivp.py`）](https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/ivp.py)（確認日 2026-12-17。`Radau` の説明。本文を取得）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-17。`-gbm` の一覧。本文を取得）。
- [314] [Hairer・Wanner『Solving Ordinary Differential Equations II』（Springer、1996）](https://doi.org/10.1007/978-3-642-05221-7)（確認日 2026-12-17。Crossref の API で題名・著者・出版社・年を確かめた書誌だけ。本文は読んでいない）。
- [323] [OpenModelica 利用者の手引き 1.27: Solving Modelica Models](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/solving.html)（確認日 2026-12-17。GBODE の説明、既定の `esdirk4`。本文を取得）。
- [469] [SUNDIALS v7.9.0: ARKODE Introduction（`Introduction.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/arkode/guide/source/Introduction.rst)（確認日 2026-12-17。ImEx の分割。本文を取得）。
- [475] [Assimulo の README](https://raw.githubusercontent.com/modelon-community/Assimulo/master/README.md)（確認日 2026-12-17。Radau5・Rodas・Dopri5。本文を取得）。
- [792] [SciPy `radau.py`](https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/radau.py)（確認日 2026-12-17。係数 `A` の固有分解、実数 1 つと複素 1 つの LU。冒頭の説明とその部分を読んだ。main の版）。
- [794] [SciML DiffEqDocs: ODE Solvers（`ode_solve.md`）](https://raw.githubusercontent.com/SciML/DiffEqDocs.jl/master/docs/src/solvers/ode_solve.md)（確認日 2026-12-17。RadauIIA・Rosenbrock・KenCarp の一覧。表と剛い問題の節を読んだ。master の版）。
- [796] [Rosenbrock「Some general implicit processes for the numerical solution of differential equations」（The Computer Journal 5(4), 1963）](https://doi.org/10.1093/comjnl/5.4.329)（確認日 2026-12-17。Crossref の API で確かめた書誌だけ。本文は読んでいない）。
- [921] [OrdinaryDiffEq.jl `OrdinaryDiffEqRosenbrockTableaus/src/rosenbrock_tableaus.jl`（コミット 325eb20e）](https://raw.githubusercontent.com/SciML/OrdinaryDiffEq.jl/325eb20e932902b0e9e88e719704d1fcd0feb303/lib/OrdinaryDiffEqRosenbrockTableaus/src/rosenbrock_tableaus.jl)（確認日 2026-12-23。`ROS2RodasTableau`（621〜633 行）の `gamma`・`A`・`C`・`b`。変換した形で一致。同じコミットの `algorithms.jl` 197〜200 行は ROS2 を「2 次・L 安定・2 段」とし Verwer ほか 1999 を引く。本文を取得）。
- [926] [OpenModelica v1.27.2 `simulation_options.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/util/simulation_options.c)（確認日 2026-12-23。`GB_METHOD_NAME`（1062〜1113 行）に `dopri45`・`radauIIA2〜7`・`esdirk*` などの名前があり、Rosenbrock・IMEX の名前はない。実行で `-gbm=rosenbrock|ros2|imex` は「Unknown flag value」。本文を取得）。
- [797] [Verwer ほか「A Second-Order Rosenbrock Method Applied to Photochemical Dispersion Problems」（SIAM J. Sci. Comput. 20(4), 1999）](https://doi.org/10.1137/S1064827597326651)（確認日 2026-12-17。Crossref の API で確かめた書誌だけ。式は [921] の実装の係数と一致し、次数 2 と `R(-1e6)` がほぼ 0 であることを確かめた）。
- [798] [Ascher・Ruuth・Spiteri「Implicit-explicit Runge-Kutta methods for time-dependent partial differential equations」（Appl. Numer. Math. 25(2-3), 1997）](https://doi.org/10.1016/S0168-9274%2897%2900056-1)（確認日 2026-12-17。Crossref の API で確かめた書誌だけ。本文は読んでいない）。
- 【未確認】次数低下の理論（段次数との関係の証明）。Verwer ほか [797] の本文との字面の照合（書誌のみ取得。係数は Julia の実装と一致し、次数 2・L 安定は自前で検算した。`data/unknowns-2026-12/ros2_check.csv`）。商用ツールの Radau の実装。
