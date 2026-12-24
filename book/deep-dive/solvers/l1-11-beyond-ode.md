# L1-11 ODE の外の方程式（偏微分・確率・遅延）をソルバーはどう扱うか

- 段: L1（もう少し詳しく）
- 前提: [L1-4 次数と精度](l1-4-order-accuracy.md)、[L1-5 剛性とは](l1-5-stiffness.md)
- 読む時間: 約 25 分
- ここで分かること:
  - 偏微分方程式（PDE）を空間で刻むと、大きく剛い ODE になること（線の方法）。剛さが格子の間隔の 2 乗に反比例して増える数え方
  - 確率微分方程式（SDE）の Euler–Maruyama 法の収束が、雑音が状態に比例するとき、強い意味で 0.5 次、弱い意味で 1 次になること
  - 遅延微分方程式（DDE）が区間ごとの解法（method of steps）で解け、微分の不連続が先へ運ばれること。Modelica の `delay`

## ODE から外れる 3 つの方程式

この教材のソルバーは `y' = f(t, y)` を前提にしてきました。実際のモデルには、3 つの外れ方があります。**PDE**（空間にも広がる）、**SDE**（確率的な雑音が入る）、**DDE**（過去の値が右辺に入る）です。ここは見取り図です。PDE の線の方法と DDE の区間ごとの解法は ODE の積分器の上に作られ、SDE の Euler–Maruyama 法は Euler 法の式に雑音を足したものなので、前のページの知識が使えます。ただし SDE は収束の意味が変わります。

## PDE: 線の方法

空間を `m` 個の点に刻み、時間だけを連続のまま残す方法を、線の方法（method of lines）と呼びます [802]。熱方程式 `u_t = u_xx`（`0 < x < 1`、両端 0）を点の間隔 `dx = 1/(m+1)` で刻むと、`m` 本の ODE になります。右辺の行列は三重対角で、固有値は -(4/dx²) sin²(mπ / (2(m+1))) です。最も負の固有値の大きさは `dx` を半分にすると約 4 倍です。

陽的 Euler の安定の限界は `h ≤ 2/|λ|` です（L1-5）。格子を細かくするほど、剛くなり、限界の刻みが小さくなります。下の表は `t = 0.1` までの陽的 Euler（限界の 0.9 倍の刻み）の歩数と演算（`f` は `3m`）と、後退 Euler 10 歩（三重対角の分解を 1 回、解を 1 歩ごとに `3m-2`）の厳密解との最大誤差です。

| m | 最大の固有値の大きさ | 陽的の刻みの限界 | 陽的の歩数 | 陽的の演算 | 後退 Euler の最大誤差 | 後退 Euler の演算 |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | 474.2 | 0.00422 | 27 | 810 | 0.0196 | 298 |
| 20 | 1754 | 0.00114 | 98 | 5880 | 0.018 | 618 |
| 40 | 6714 | 0.000298 | 374 | 44880 | 0.0176 | 1258 |
| 80 | 2.623e+4 | 7.62e-5 | 1458 | 349920 | 0.0175 | 2538 |

![線の方法の最大誤差などの図](../../../data/solver-extra-b/heat_mol.svg)

陽的 Euler の演算は、`m` が 2 倍で約 8 倍（歩数が 4 倍、1 歩の費用が 2 倍）です。後退 Euler は、`m` に比例しました。限界の 1.5 倍の刻みでは、初期値に格子の粗さ（交互に ±1e-3）を足すと、どの `m` でも発散しました（試験）。足さない滑らかな初期値では、`m = 10` は 0.1 s までに発散しません（歩数が 16 と少なく、丸め誤差から育つ不安定な成分が育ちきらない）。後退 Euler の最大誤差がほぼ変わらないのは、時間の刻みを 10 歩に固定したためと考えられます。PDE では、安定のために時間の刻みを格子に合わせるか、陰的法を使うかの選択になります [802]。

## SDE: Euler–Maruyama 法

`dX = μX dt + σX dW`（幾何ブラウン運動。`W` は、ランダムに揺れる経路）を、Euler–Maruyama 法 `X_{n+1} = X_n + μX_n h + σX_n ΔW`（`ΔW` は平均 0・分散 `h` の正規乱数）で解きます。経路ごとの誤差の平均（強収束）は `h` の 0.5 乗に、平均値の誤差（弱収束）は `h` の 1 乗に比例します [799]、[800]。SciML の文書も、`EM` を強い意味で 0.5 次と書いています [793]。ODE の Euler 法と同じ式に見えても、誤差が 1 桁小さくなるのに、刻みを 100 分の 1 にする必要があります。これは雑音が `X` に比例する（乗法雑音）この例の話で、`σ` が `X` に依らない定数（加法雑音）なら、強収束も 1 次です（同じ実験で傾き 1.0〜1.1）。

`μ = σ = 0.5`、`t = 1`、2000 経路、乱数の種は 20261217 です。厳密解は同じブラウン運動の経路上で `exp((μ-σ²/2)T + σW_T)` です。弱収束の誤差は、数値解の平均が `(1+μh)^N` と決まるので、標本なしで求めます。

| N | 強収束の誤差 | 傾き | 弱収束の誤差 | 傾き |
| --- | --- | --- | --- | --- |
| 4 | 0.129 | - | 0.0469 | - |
| 8 | 0.0861 | 0.58 | 0.0246 | 0.93 |
| 16 | 0.0598 | 0.53 | 0.0126 | 0.97 |
| 32 | 0.0422 | 0.50 | 0.00636 | 0.98 |
| 64 | 0.0299 | 0.50 | 0.0032 | 0.99 |
| 128 | 0.021 | 0.51 | 0.00161 | 1.00 |
| 256 | 0.015 | 0.49 | 0.000804 | 1.00 |

傾きは、`N` を 2 倍にしたときの誤差の比の `log2` です。強収束は 0.5 に、弱収束は 1 に近づきます。強収束は標本の誤差を含むので、数字は固定の種での値です。

Modelica には、雑音のブロックが標準ライブラリにあります。`Blocks.Noise` の帯域制限白色雑音は、`when sample(startTime, samplePeriod)` で乱数を引き、次の標本まで一定です [818]。つまり確率の部分はイベントで離散化され、積分器には SDE ではなく、区分的に一定の入力を持つ ODE に見えます。

## DDE: 区間ごとの解法

`y'(t) = -2y(t-1)`、`t ≤ 0` で `y = 1` を考えます。`0 ≤ t ≤ 1` では、右辺が既知の `y(t-1) = 1` なので、`y' = -2` を積分して `y = 1 - 2t` です。次の区間はその結果を使って積分します。これが区間ごとの解法（method of steps）で、厳密解が区間ごとの多項式になります [801]。

初期の `y'` は左で 0、右で -2 と跳びます。`t = 1` では、`y''` が 0 から 4 に跳びます。不連続は 1 区間ごとに 1 階高い微分へ運ばれ、滑らかになっていきます。DDE 用の積分器では、不連続の点の扱いが中心の論点です [801]、[803]。

Euler 法（遅延の 1 区間を `n` 歩に刻む）の `t = 6` での誤差を、厳密解（Fraction の多項式）と比べました。

| n | t = 6 の誤差 | 最大誤差 | 傾き |
| --- | --- | --- | --- |
| 10 | 1.36 | 1.36 | - |
| 20 | 0.66 | 0.66 | 1.05 |
| 40 | 0.324 | 0.324 | 1.03 |
| 80 | 0.16 | 0.16 | 1.02 |
| 160 | 0.0796 | 0.0796 | 1.01 |

傾きは 1 で、ODE の Euler 法と同じ 1 次です。遅延を無視して `y' = -2y` を解くと、別の挙動になります。

| 量 | 値 |
| --- | --- |
| 遅延を無視した y' = -2y の t = 6 の値 | 6.14e-6 |
| 遅延ありの厳密な t = 6 の値 | -0.778 |
| y' の t = 0 の左右の値 | 0 と -2 |
| y'' の t = 1 の左右の値 | 0 と 4 |

Modelica は、組み込みの `delay(expr, delayTime, delayMax)` を持ちます。`delayMax` は履歴の保存量の上限で、可変刻みでは、積分器の刻みが最小の遅延で制限されます [782]。SciML の `MethodOfSteps` は、ODE の積分器を内側に包み、剛い問題には Rosenbrock などを選べます [795]。

## 数値例（この教材で実行したもの）

標準ライブラリだけの Python の出力です（手元で実行、約 3 s）。実装は [`beyond_ode.py`](../../../src/Python/solvers/beyond_ode.py)、結果は [`data/solver-extra-b/`](../../../data/solver-extra-b/README.md) の `heat_mol.csv`・`sde_errors.csv`・`dde.csv` です。SDE の数字は種と経路数を決めた 1 回の値で、別の種では数字が変わります（傾きは同じ）。

```bash
python3 src/Python/figures/fig_solver_extra_b.py
python3 -m unittest tests/test_solver_extra_b.py
```

## よくある誤り

- 「SDE も、刻みを細かくすれば ODE と同じ次数で収束する」: Euler–Maruyama の強収束は、雑音が状態に比例する例では 0.5 次です（雑音が一定なら 1 次）。確認: 刻みを 4 分の 1 にして、誤差が半分になるかを見る。
- 「遅延は、無視しても近似になる」: この例では無視すると 6e-6 に減るだけですが、遅延ありの解は符号を変えながら大きくなります（t = 5・7・9・11 で -2.6・3.86・-5.5・7.49）。確認: 遅延を 0 にした解と比べる。
- 「PDE の剛さは、物理の時定数だけで決まる」: 格子の細かさでも増えます。確認: 格子を 2 倍にして、最大の固有値の大きさを見る。
- 「`delay` の `delayMax` は、あとで足せばよい」: 履歴の保存量に効きます（刻みの上限と `delayMax` の関係は【未確認】）。確認: 仕様の演算子の項を読む。

## もっと深く

- 動かして学ぶ: `src/marimo/dd_solver_beyond_ode.py`（[開き方](../../../src/marimo/README.md)）
- [L1-5 剛性とは](l1-5-stiffness.md)、[L2-11 Radau IIA・Rosenbrock・IMEX](l2-11-radau-ros-imex.md)（剛い系の方法）、[L1-10 クロックとサンプル系](l1-10-clocks.md)
- 次のページ（L3）: [L3-11 並列・GPU・大規模系](l3-11-parallel-gpu.md)
- まだ扱っていません: SDE の高次の方法（Milstein など）と確率積分の定義（Itô と Stratonovich）、PDE の空間離散化の選び方（有限体積・有限要素）、移流の数値拡散、状態に依存する遅延、中立型 DDE、CFD との連成（L3-8 の入口まで）。

## 出典

- 確認日: 2026-12-17。Python 3.14.7 で実行（手元）。
- 本文の監査（S201、2026-12-24）: 加法雑音の傾きは `data/deep-dive-bodies-2026-12-s1/` の `em_additive.csv`（10 種）、後退 Euler の時間の歩数は `be_time_steps.csv`、遅延ありの解は `beyond_ode.dde_exact`。`delayMax` の文は本文 77 行の記述（[782]）に合わせた。`delayMax` と刻みの上限の関係は、仕様の原文を取り直していないので【未確認】（S207）。
- [782] [Modelica 仕様 3.6: Operators and Expressions](https://specification.modelica.org/maint/3.6/operators-and-expressions.html)（確認日 2026-12-17。`delay` の項（3.7.4.1）。本文を取得）。
- [793] [SciML DiffEqDocs: SDE Solvers（`sde_solve.md`）](https://raw.githubusercontent.com/SciML/DiffEqDocs.jl/master/docs/src/solvers/sde_solve.md)（確認日 2026-12-17。`EM` は強い意味で 0.5 次。解法の一覧を読んだ。master の版）。
- [795] [SciML DiffEqDocs: DDE Solvers（`dde_solve.md`）](https://raw.githubusercontent.com/SciML/DiffEqDocs.jl/master/docs/src/solvers/dde_solve.md)（確認日 2026-12-17。`MethodOfSteps` の説明。冒頭の表と推奨の節を読んだ。master の版）。
- [799] [Higham「An Algorithmic Introduction to Numerical Simulation of Stochastic Differential Equations」（SIAM Review 43(3), 2001）](https://doi.org/10.1137/S0036144500378302)（確認日 2026-12-17。Crossref の API で確かめた書誌だけ。本文は読んでいない）。
- [800] [Kloeden・Platen『Numerical Solution of Stochastic Differential Equations』（Springer、1992）](https://doi.org/10.1007/978-3-662-12616-5)（確認日 2026-12-17。Crossref の API で確かめた書誌だけ。本文は読んでいない）。
- [801] [Bellen・Zennaro『Numerical Methods for Delay Differential Equations』（Oxford University Press、2003）](https://doi.org/10.1093/acprof:oso/9780198506546.001.0001)（確認日 2026-12-17。Crossref の API で確かめた書誌だけ。本文は読んでいない）。
- [802] [Hundsdorfer・Verwer『Numerical Solution of Time-Dependent Advection-Diffusion-Reaction Equations』（Springer、2003）](https://doi.org/10.1007/978-3-662-09017-6)（確認日 2026-12-17。Crossref の API で確かめた書誌だけ。本文は読んでいない）。
- [803] [Shampine・Thompson「Solving DDEs in Matlab」（Appl. Numer. Math. 37(4), 2001）](https://doi.org/10.1016/S0168-9274%2800%2900055-6)（確認日 2026-12-17。Crossref の API で確かめた書誌だけ。本文は読んでいない）。
- [818] [Modelica Standard Library 4.1.0: `Modelica/Blocks/Noise.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Noise.mo)（確認日 2026-12-17。`BandLimitedWhiteNoise` の `when sample(...)`。その部分を読んだ）。
- 【未確認】[799]〜[803] の本文（収束次数の定義、不連続の扱い、線の方法の安定の議論は、実験の傾きと SciML の文書で確かめた範囲の記述で、教科書の本文とは照合していない）。Modelica 仕様の他の章に PDE の記述がないこと（取得した 2 章には見つからなかった）。
