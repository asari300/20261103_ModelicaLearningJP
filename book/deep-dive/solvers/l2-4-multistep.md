# L2-4 多段法（BDF と Adams）

- 段: L2（アルゴリズムの中身）
- 前提: [L2-3 安定領域と A 安定・L 安定](l2-3-stability-regions.md)、[L1-4 次数と精度](l1-4-order-accuracy.md)、[L1-6 刻み制御と許容誤差](l1-6-step-control.md)。多項式の補間と、複素数の絶対値
- 読む時間: 約 35 分
- ここで分かること:
  - 多段法が、過去の何歩かの値を使って次の値を作ること。起動の問題と、なぜ最初は次数 1 から始めるか
  - BDF1〜6 の係数を後退差分から分数で導き、「多項式に対して正確」という検算で次数を確かめる方法
  - BDF7 以上が零安定にならないこと、BDF の安定領域の形（A 安定は 1・2 次だけ、3〜6 次は A(α) 安定）を自分の計算で確かめる方法
  - DASSL・IDA・CVODE が何次まで使うか（公式の記述）と、Adams 法の位置づけ

## 1 段法との違い

Runge–Kutta 法（L2-1）は、1 歩ごとに `f` を何度か評価し、前の歩の値だけから次を作ります（1 段法）。多段法は、`f` の評価を 1 歩に 1 回に抑え、かわりに過去の `y_n, y_{n-1}, …` と `f_n, f_{n-1}, …` を使います。最初の数歩は過去の値がないので、起動の工夫が要ります。

## BDF の係数を導く

BDF（後退微分公式）は、`y_{n+1}, y_n, …, y_{n+1-k}` を通る `k` 次の補間多項式の `t_{n+1}` での傾きを、`f(t_{n+1}, y_{n+1})` に等しいとおきます。後退差分 `∇y_{n+1} = y_{n+1} - y_n` で書くと、次の形です [363]。

```text
sum_{j=1..k} (1/j) * ∇^j y_{n+1} = h * f(t_{n+1}, y_{n+1})
```

`∇^j` を展開し、`y_{n+1}` の係数が 1 になるよう割ると、`sum_i α_i y_{n+1-i} = β*h*f_{n+1}` の形の係数が分数で得られます。

| k | α0, α1, …, αk | β | 次数（多項式で検算） | 他の根の最大 \|ζ\| |
| --- | --- | --- | --- | --- |
| 1 | 1, -1 | 1 | 1 | 0.0000 |
| 2 | 1, -4/3, 1/3 | 2/3 | 2 | 0.3333 |
| 3 | 1, -18/11, 9/11, -2/11 | 6/11 | 3 | 0.4264 |
| 4 | 1, -48/25, 36/25, -16/25, 3/25 | 12/25 | 4 | 0.5609 |
| 5 | 1, -300/137, 300/137, -200/137, 75/137, -12/137 | 60/137 | 5 | 0.7087 |
| 6 | 1, -120/49, 150/49, -400/147, 75/49, -24/49, 10/147 | 20/49 | 6 | 0.8634 |
| 7 | 1, -980/363, 490/121, -4900/1089, 1225/363, -196/121, 490/1089, -20/363 | 140/363 | 7 | 1.0222 |

`k=1` は後退 Euler、`k=2` は `y_{n+1} - 4/3*y_n + 1/3*y_{n-1} = 2/3*h*f_{n+1}` です。次数は、`y = t^m` を式に入れて確かめました（`h = 1`、節点は `t = 0, -1, …, -k`）。`m = 0, …, k` で式がちょうど 0 になり（分数の厳密な計算）、`m = k + 1` で 0 にならない（`k=3` なら `-36/11`）ので、次数は `k` です。

## 零安定: 7 次は使えない

表の最後の列は、特性多項式 `ρ(ζ) = sum_i α_i ζ^(k-i)` の根のうち、必ずある根 `ζ = 1` 以外の最大の絶対値です（Durand–Kerner 法で計算）。`k=1〜6` では 1 未満で、`k=7` で 1.0222 と 1 を超えます。1 を超える根があると、刻みを小さくしても誤差が増えるので、BDF7 は使えません。Wikipedia も、6 を超える BDF は零安定でないと書きます [363]。

## 安定領域の形

試験方程式 `y' = λy` に BDF を当てると、`z = hλ` の安定の境目は `z(θ) = sum_{j=1..k} (1/j) * (1 - e^(-iθ))^j`（`θ` は 0 から `2π`）の曲線になります。領域は、この曲線の外側です。曲線の左右の端と、A(α) 安定の角度 α（負の実軸から測って、曲線に入らない最大の角度）を計算しました。

| k | A(α) の角度（度） | 軌跡の左端 Re z | 軌跡の右端 Re z |
| --- | --- | --- | --- |
| 1 | A 安定 | 0 | 2.0 |
| 2 | A 安定 | 0 | 4.0 |
| 3 | 86.03 | -0.083 | 6.7 |
| 4 | 73.35 | -0.667 | 10.7 |
| 5 | 51.84 | -2.327 | 17.1 |
| 6 | 17.84 | -6.075 | 27.7 |

![BDF1 から BDF6 の安定領域の境目。領域は各閉曲線の外側。次数が上がると曲線が右へ大きく広がる](../../../data/solvers/bdf_regions.svg)

![BDF3 から BDF6 の境目のうち、左半平面に入った部分の拡大。左端は BDF3 で -0.083、BDF6 で -6.08](../../../data/solvers/bdf_regions_left.svg)

BDF1・2 の曲線は左半平面に入らないので、A 安定です。BDF3〜6 の曲線は左半平面に食い込み、その内側は `Re z` が負でも不安定です。食い込みの深さは、BDF3 で -0.083、BDF6 で -6.075 まで増えます。A(α) の α は、BDF3 で 86.03 度、BDF4 で 73.35 度、BDF5 で 51.84 度、BDF6 で 17.84 度です。

この結果は SUNDIALS の説明と合います。CVODE の手引きは、BDF の 1・2 次が A 安定、3〜5 次は A 安定でなく、不安定な領域は虚軸の近くにあり次数とともに大きくなると書きます [359]。A 安定は 2 次までという Dahlquist の第 2 の壁は、Wikipedia に載っています [364]（証明は読んでいません）。

α を、特性多項式の根でも確かめました。`|z| = 2`、負の実軸から 45・70・80 度の方向の `z` で、最大の根の絶対値です。1 を超えると不安定です。

| k | 45 度 | 70 度 | 80 度 |
| --- | --- | --- | --- |
| 1 | 0.357 | 0.396 | 0.419 |
| 2 | 0.509 | 0.626 | 0.688 |
| 3 | 0.648 | 0.804 | 0.889 |
| 4 | 0.796 | 0.969 | 1.067 |
| 5 | 0.955 | 1.133 | 1.237 |
| 6 | 1.122 | 1.301 | 1.406 |

表は α と合っています。BDF3（α = 86.03）は 80 度でも安定、BDF4（73.35）は 80 度で不安定、BDF5（51.84）は 70 度で不安定、BDF6（17.84）は 45 度で不安定です。一方、負の実軸の上（`z = -0.1, -1, -10, -1000, -1000000`）では、BDF1〜6 のすべてで最大の根は 1 未満（最大 0.932）でした。

## 起動と次数

`k` 次の BDF は `k` 個の過去の値を要ります。`y' = 1 - y`、`y(0) = 0` を 5 s まで、刻みを半分にして（最小 `dt = 1/32` s）誤差を測りました。「正確な起動」は、最初の `k-1` 歩の値を厳密解から取ります。「次数を上げながら起動」は `y(0)` だけを使い、第 1 歩に BDF1、第 2 歩に BDF2、…と、次数を 1 つずつ上げます。

| k | 誤差（正確な起動） | 観測した次数 | 誤差（次数を上げながら起動） | 観測した次数 |
| --- | --- | --- | --- | --- |
| 1 | 0.00567 | 0.98 | 0.00567 | 0.98 |
| 2 | 0.000117 | 1.97 | 0.000625 | 1.83 |
| 3 | 2.69e-6 | 2.94 | 0.000599 | 1.88 |
| 4 | 6.63e-8 | 3.92 | 0.000599 | 1.88 |
| 5 | 1.7e-9 | 4.89 | 0.000599 | 1.88 |
| 6 | 4.47e-11 | 5.88 | 0.000599 | 1.88 |

正確な起動なら、観測した次数（刻みを半分にした最後の 2 回の比）は `k` に近づきます。次数を上げながら起動すると、第 1 歩の BDF1 の誤差が全体に残り、`k` によらず約 2 次になります。DASSL・IDA・CVODE は、次数 1 から始めて、最初の歩で刻みを倍にしながら次数を上げます [360]、[311]、[359]。刻みを変えると係数が変わるので、先頭の係数を固定する形（fixed-leading-coefficient 形）を使います [359]、[360]。この実験は固定刻みです。

## Adams 法

Adams 法は、`f` の補間多項式を `[t_n, t_{n+1}]` で積分します。陽的な Adams–Bashforth（AB）は `f_n, f_{n-1}, …` だけ、陰的な Adams–Moulton（AM）は `f_{n+1}` も使います [364]。重みはラグランジュ補間多項式の厳密な積分で、実軸の限界は、境目の曲線が負の実軸と交わる点（`ζ = -1`）です。

| 方法 | 重み（f_{n+1}, f_n, … の順。AB は f_n から） | 実軸の限界 |
| --- | --- | --- |
| AB1（陽 Euler） | 1 | -2.0000 |
| AB2 | 3/2, -1/2 | -1.0000 |
| AB3 | 23/12, -4/3, 5/12 | -0.5455 |
| AB4 | 55/24, -59/24, 37/24, -3/8 | -0.3000 |
| AM1（後退 Euler） | 1 | - |
| AM2（台形則） | 1/2, 1/2 | - |
| AM3 | 5/12, 2/3, -1/12 | -6.0000 |
| AM4 | 3/8, 19/24, -5/24, 1/24 | -3.0000 |

Adams 法の安定領域は有限で、次数が上がると実軸の限界が小さくなります（AB は 2 から 0.3）。AM1・AM2 は A 安定で、限界がありません。非剛性には Adams、剛性には BDF、という使い分けです。CVODE は、Adams–Moulton を 1〜12 次、BDF を 1〜5 次として、前者を非剛性向き、後者を剛性向きとします [359]。

## DASSL・IDA・CVODE の次数（公式の記述）

- DASSL: 後退微分公式の 1〜5 次です [311]。
- IDA: 可変次数・可変係数の BDF で、次数は 1 から 5 です。最初は次数 1 から始めます [360]。
- CVODE: BDF が 1〜5 次（剛性向き）、Adams–Moulton が 1〜12 次です。BDF の 3〜5 次の不安定には、STALD という検出の仕組みで次数を下げます [359]。
- OpenModelica 1.27: `dassl` と `ida` は「adaptive order 1-5」、`cvode` は「adaptive order 1-12」と説明され、`dassl.c` は最大次数を 1〜5 に制限します [310]、[362]。
- SciPy `BDF`: 最大次数 5 です [365]。

## 数値例（この教材で実行したもの）

表と図は、Python の標準ライブラリだけの実験の出力です（手元で実行、Python 3.14.7）。実装は [`multistep.py`](../../../src/Python/solvers/multistep.py)（係数は分数、根は Durand–Kerner 法）、結果は [`bdf_coefficients.csv`](../../../data/solvers/bdf_coefficients.csv)、[`bdf_stability.csv`](../../../data/solvers/bdf_stability.csv)、[`bdf_probe.csv`](../../../data/solvers/bdf_probe.csv)、[`bdf_orders.csv`](../../../data/solvers/bdf_orders.csv)、[`adams.csv`](../../../data/solvers/adams.csv) です。

```bash
python3 src/Python/figures/fig_solvers.py
python3 -m unittest tests/test_solver_experiments.py
```

OpenModelica・DASSL・SUNDIALS は実行していません。

## よくある誤り

- 「高次の BDF ほど安定」: 次数が上がると精度は上がりますが、α は小さくなり、虚軸に近い固有値（振動する成分）は大きな刻みで不安定になりえます。
- 「BDF は何次でも作れる」: 7 次の式は書けますが使えません（零安定でない）。
- 「多段法は最初から次数 `k` で動く」: 最初は次数 1 から始めます。上の実験では、起動の誤差が全体の次数を約 2 に落としました。

## もっと深く

- 前のページ: [L2-3 安定領域と A 安定・L 安定](l2-3-stability-regions.md)
- 次のページ: [L2-5 陰解法の中身](l2-5-implicit-newton.md)（Newton 法・Jacobian・線形ソルバー）
- [L2-7 「推奨されない」の根拠](l2-7-not-recommended.md)
- ツール別: [L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)
- 教科書: Hairer・Wanner の第 2 巻 [314]（書誌だけ確認。内容は引いていません）。
- 可変刻みの係数の導出と NDF は、まだ扱っていません。

## 出典

- 確認日: 2026-12-16。Python 3.14.7 で実行（手元）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-16。`-s` の dassl・ida・cvode の説明と次数、`-maxIntegrationOrder`。本文を取得）。
- [311] [netlib: `ddassl.f`](https://www.netlib.org/ode/ddassl.f)（確認日 2026-12-16。「orders one through five」、最大次数の範囲 1〜5、最初の次数 1 と刻みの倍増、固定先頭係数の形。本文を取得）。
- [314] [Hairer・Wanner『Solving Ordinary Differential Equations II: Stiff and Differential-Algebraic Problems』（Springer、第 2 改訂版）](https://doi.org/10.1007/978-3-642-05221-7)（確認日 2026-12-16。書誌だけ確認。本文は読んでいない）。
- [359] [SUNDIALS v7.9.0: CVODE Mathematics Considered（`Mathematics.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Mathematics.rst)（確認日 2026-12-16。Adams–Moulton 1〜12 次、BDF 1〜5 次、固定先頭係数の形、次数 1 から開始、BDF の A 安定は 1・2 次、STALD。本文を取得）。
- [360] [SUNDIALS v7.9.0: IDA Mathematics Considered（`Mathematics.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Mathematics.rst)（確認日 2026-12-16。可変次数・可変係数の BDF、次数 1〜5、最初の数歩で刻みを倍にして次数を上げる。本文を取得）。
- [362] [OpenModelica v1.27.2: `dassl.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/dassl.c)（確認日 2026-12-16。最大次数 1〜5 の範囲の検査。本文を取得）。
- [363] [Backward differentiation formula（Wikipedia）](https://en.wikipedia.org/wiki/Backward_differentiation_formula)（確認日 2026-12-16。BDF の定義、後退差分の形、`s > 6` は零安定でない、の記述。本文を取得。二次情報）。
- [364] [Linear multistep method（Wikipedia）](https://en.wikipedia.org/wiki/Linear_multistep_method)（確認日 2026-12-16。Adams–Bashforth・Adams–Moulton・BDF の 3 族、Dahlquist の 2 つの壁。本文を取得。二次情報）。
- [365] [SciPy: `bdf.py`（`BDF`、main）](https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/bdf.py)（確認日 2026-12-16。`MAX_ORDER = 5`、次数 1〜5 の可変次数の記述。本文を取得）。
- 【未確認】Dahlquist の壁の原論文と証明。BDF の安定領域の形の教科書の記述（SUNDIALS の説明と Wikipedia の記述との照合にとどめました）。Gear の原典。固定係数のまま刻みを変えたときの次数低下の実験。CVODE の STALD の中身。
