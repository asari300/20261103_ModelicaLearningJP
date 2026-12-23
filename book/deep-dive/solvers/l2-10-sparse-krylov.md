# L2-10 疎行列と Krylov 法（大きな系の線形ソルバー）

- 段: L2（アルゴリズムの中身）
- 前提: [L2-5 陰解法の中身: Newton・Jacobian・線形ソルバー](l2-5-implicit-newton.md)。連立 1 次方程式の消去法と、グラフ（点と辺）の初歩
- 読む時間: 約 35 分
- ここで分かること:
  - 疎な行列の LU 分解で、非零が増える現象（fill-in）と、並べ替えで減らせること。自然な順・逆 Cuthill–McKee・最小次数の比較
  - Krylov 法（GMRES）が行列を作らず `A*v` だけで解くことと、反復の回数が前処理でどう変わるか
  - 直接法と反復法の使い分けの目安と、SUNDIALS・OpenModelica が選べる線形ソルバー（公式の記述）

## 密から疎へ

L2-5 は、陰解法の費用の大半が `I - γJ` の LU 分解だと示しました。三重対角なら分解が 1998 回で、密なら 3 億回を超えます。しかし 1 次元の鎖は特別です。建物や機器の 2 次元・3 次元の熱の離散化は、1 行に非零が 5 個から 7 個ほどの疎な行列になります。疎な行列を密として扱えば、記憶も演算も無駄です。かといって、疎なら何でも安く解けるわけでもありません。

## 例の行列

`m × m` の格子の熱伝導の Newton 行列を使います。`n = m^2` 個の未知数で、行列は `A = I + s*L` です。`L` は 5 点の差分（対角が 4、上下左右が -1）、`s` は `γ*c` に当たる正の数で、L2-5 の `I - γJ`（`J = -c*L`）と同じ形です。`A` は対称で対角が優勢なので、ピボット選択なしで消去でき、非零の増え方は消去の順番だけで決まります。

## fill-in と並べ替え

消去で頂点を 1 つ消すと、その頂点の隣どうしが互いにつながります。つながった分が新しい非零（fill-in）です。順番を変えると、増える量が変わります。次の 3 つを、グラフの上の記号的な消去（数値は使わない）で数えました。

- 自然な順: 格子の行ごと。帯幅が `m` の帯行列になる。
- 逆 Cuthill–McKee（RCM）: 幅優先で並べ、逆にする。帯を狭める方法 [790]。
- 最小次数: 隣の数が最も少ない頂点から消す、貪欲な方法（この教材の実装）。

表は `非零(L+U) / 分解の乗加算` です。密は、同じ `n` で LU を全部蓄えた場合です。

| m | n | A の非零 | 密 | 自然な順 | RCM | 最小次数 |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | 100 | 460 | 10000 / 333300 | 1918 / 9678 | 1510 / 6270 | 1212 / 4496 |
| 20 | 400 | 1920 | 160000 / 21333200 | 15638 / 157358 | 11420 / 90440 | 7058 / 45662 |
| 40 | 1600 | 7840 | 2560000 / 1365332800 | 126478 / 2538718 | 88440 / 1364480 | 41408 / 529944 |

![未知数 n に対する L+U の非零の数。自然な順（赤の実線）が最も多く、RCM（橙の破線）、最小次数（青の実線）の順に少なく、密の n の 2 乗（緑の点線）よりずっと下にある](../../../data/solver-extra-a/sparse_fill.svg)

`n = 1600` で、最小次数は自然な順の 3.1 分の 1 の非零、4.8 分の 1 の演算で済みました。密に比べると非零は 62 分の 1、演算は 2576 分の 1 です。`A` の非零（7840）に対して、最小次数の `L+U` は 5.3 倍に増えています。疎でも、fill-in の分は蓄えが要ります。

実際のライブラリは、順番を自分で選びます。SUNDIALS の KLU 向けのモジュールは、KLU の記号的な分解で、ブロック三角形への並べ替えと、fill-in を減らす並べ替え（AMD・COLAMD・CHOLAMD・自然な順・利用者が与える順）を計算し、既定は COLAMD です [783]。分解は記号的な部分と数値の部分に分かれ、同じ非零の配置の系列では、ピボットを使い回す再分解（refactor）が使えると書かれています [783]。KLU の原論文は回路シミュレーション向けの直接法です [789]。上の 3 つの順は KLU の順ではなく、傾向を見るためのものです。

## Krylov 法（GMRES）

Krylov 法は、行列を分解せず、`A*v` の積だけで解きます。GMRES は、`b, A*b, A^2*b, ...` が張る部分空間の中で、残差が最小になる解を選びます [787]。必要なのは `A*v` なので、ヤコビアンを作らなくても、`f` の差商で `J*v` を作れます（L2-5）。

反復のたびに基底ベクトルを 1 本ずつ増やし、直交化します。反復が `k` 回なら、記憶が `k*n`、直交化の演算が `k^2*n` ほどになるので、`k` を一定の数で打ち切って再始動します。SUNDIALS の `SUNLinSol_SPGMR` は、基底の本数 `maxl` と再始動の回数を設定でき、前処理は左・右・両側を選べます [784]。

前処理は、`A` に似て逆が安い行列 `M` を使い、`A*M^-1` を解く工夫です。ここでは、右前処理の GMRES を、残差が右辺の 1e-8 倍になるまで回しました。前処理は、なし・Jacobi（対角の逆）・ILU(0)（`A` の非零の配置だけで作る不完全 LU）です。まず `m = 20`（`n = 400`）で `s` を変えます。

| s | 前処理なし | Jacobi | ILU(0) |
| --- | --- | --- | --- |
| 0.1 | 9 | 9 | 4 |
| 1 | 23 | 23 | 9 |
| 10 | 41 | 41 | 16 |
| 100 | 52 | 52 | 19 |

`s` は刻みを大きくすると増えます。反復の回数も増えます。ILU(0) は、反復を前処理なしの 0.37〜0.44 倍にしました。Jacobi が前処理なしと同じ回数なのは、この行列の対角がすべて同じ値だからで、対角を揃えても何も変わりません。対角が行ごとに大きく違う実際の系では、Jacobi は効きえます。次に、`s = 10` のまま格子を細かくします。

| m | n | 前処理なし | ILU(0) |
| --- | --- | --- | --- |
| 10 | 100 | 29 | 12 |
| 20 | 400 | 41 | 16 |
| 30 | 900 | 49 | 19 |

格子を細かくすると、反復の回数も増えます。ILU(0) があっても増え方は同じ向きです。CVODE の手引きは、大きな剛い系では Krylov 法が望ましく、前処理がほぼ必須とも書いています [367]。この実験は、その前半（前処理が反復を減らす）の数字の例です。

## 直接法と反復法の使い分け

直接法は、構造が同じ間は記号的な分解を 1 回で済ませ、数値だけを何度も再分解できます [783]。解の精度は予測しやすい反面、fill-in の量が格子の次元と並べ替えに左右されます。反復法は、行列を持たず、前処理の質に回数が左右されます。一般には、1・2 次元の中規模までは直接法、3 次元の大規模では反復法が選ばれやすいとされます（一般論 [788]。自然順の帯 Cholesky と CG の演算数は、1 次元で 1/3000（Cholesky）、2 次元の n = 4096 で並び、3 次元の n = 216 で CG が 1/2.6）。

OpenModelica の実行体には、線形ソルバーの旗があります。`-ls` は `default`（LAPACK で、うまくいかなければ全ピボット選択の LU）・`lapack`・`klu`・`umfpack`・`lis`（反復法）・`totalpivot` で、疎なソルバーを使う最小の大きさ `-lssMinSize` の既定が 1000、最大の密度 `-lssMaxDensity` の既定が 0.2 です [310]。これらはモデルの代数方程式の線形系にだけ働きます。200 状態の ODE（代数方程式なし）では、`-ls` を `lapack`・`klu`・`totalpivot`・`lis` に替えても、歩数 252・`f` 302 回・ヤコビアン 40 回のままでした。40 未知数の線形系では、既定で選ばれたのは Klu で、上の「LAPACK」と違います。`-ls=umfpack` はこの omc では実行できません（omc 1.28.0-dev.beta.2）。

## 数値例（この教材で実行したもの）

この節の表と図は、Python の標準ライブラリだけで書いた実験の出力です（手元で実行、Python 3.14.7）。実装は [`sparse_krylov.py`](../../../src/Python/solvers/sparse_krylov.py)、結果は [`sparse_fill.csv`](../../../data/solver-extra-a/sparse_fill.csv)、[`sparse_gmres.csv`](../../../data/solver-extra-a/sparse_gmres.csv) です。GMRES は再始動なしの素朴な実装で、反復の最後に実際の残差が記録と一致することを試験で確かめます。

```bash
python3 src/Python/figures/fig_solver_extra_a.py
python3 -m unittest tests/test_solver_extra_a.py
```

試験は、fill-in の数え方（5 点の格子の小さな例を手で数えた値）、3 つの順の大小関係、GMRES の実際の残差、ILU(0) の反復の削減、表の数値の一致を確かめます。KLU・SuperLU・SUNDIALS・OpenModelica の実行はしていません。

## よくある誤り

- 「疎行列なら、必ず速く解ける」: 消去で fill-in が出ます。自然な順の `n = 1600` は、最小次数の 3.1 倍の非零が出ました。順番が要ります。
- 「Krylov 法は、前処理なしでも収束する」: 収束はしますが、`s = 100` で 52 回かかりました。系が剛くなるほど、前処理の有無の差が開きます。
- 「Jacobi はいつも前処理になる」: 対角が一定の行列では効きません（表）。確認: 前処理を入れて回数が変わるかを見る。
- 「反復の回数は、格子の細かさに依らない」: この実験では、前処理ありでも増えました。

## もっと深く

- 動かして学ぶ: `src/marimo/dd_solver_scale.py`（[開き方](../../../src/marimo/README.md)）
- 前のページ: [L2-9 連続拡張と密出力](l2-9-dense-output.md)
- [L2-5 陰解法の中身](l2-5-implicit-newton.md)、[L1-5 剛性（stiff）とは](l1-5-stiffness.md)
- ツール別: [L3-3 ライブラリのソルバー](l3-3-libraries.md)、[L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)
- 教科書: Saad の反復法の本 [788]、Davis の疎な直接法の本 [791]（どちらも書誌だけ確認。内容は引いていません）。
- 前処理の作り方（ILU の充填の水準、多重格子）、入れ子の分割による並べ替え、`SUNLinSol_SuperLUMT`、GPU は、まだ扱っていません。

## 出典

- 確認日: 2026-12-17。Python 3.14.7 で実行（手元）。
- 原因の切り分け（S194、2026-12-23）: 手元の再計算と omc 1.28.0-dev.beta.2 の実行。結果の表・条件・棄却した説明は `data/open-causes-2026-12b/`（README.md）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-17。`-ls`・`-lssMinSize`・`-lssMaxDensity` の説明。本文を取得）。
- [367] [SUNDIALS v7.9.0: CVODE Introduction（`Introduction.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Introduction.rst)（確認日 2026-12-16。大きな剛い系では Krylov 法が望ましく、前処理がほぼ必須。本文を取得）。
- [783] [SUNDIALS v7.9.0: SUNLinSol_KLU（`SUNLinSol_KLU.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/shared/sunlinsol/SUNLinSol_KLU.rst)（確認日 2026-12-17。KLU の並べ替え、既定の COLAMD、記号的な分解と数値の分解、再分解。本文を取得）。
- [784] [SUNDIALS v7.9.0: SUNLinSol_SPGMR（`SUNLinSol_SPGMR.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/shared/sunlinsol/SUNLinSol_SPGMR.rst)（確認日 2026-12-17。基底の本数と再始動、前処理の種類。本文を取得）。
- [787] [Saad・Schultz「GMRES: A Generalized Minimal Residual Algorithm for Solving Nonsymmetric Linear Systems」（SIAM J. Sci. Stat. Comput. 7(3), 1986）](https://doi.org/10.1137/0907058)（確認日 2026-12-17。Crossref の API で題名・著者・誌名・年・ページを確かめた書誌だけ。本文は読んでいない）。
- [788] [Saad『Iterative Methods for Sparse Linear Systems』（SIAM、第 2 版）](https://doi.org/10.1137/1.9780898718003)（確認日 2026-12-17。書誌だけ確認。本文は読んでいない）。
- [789] [Davis・Palamadai Natarajan「Algorithm 907: KLU, A Direct Sparse Solver for Circuit Simulation Problems」（ACM Trans. Math. Softw. 37(3), 2010）](https://doi.org/10.1145/1824801.1824814)（確認日 2026-12-17。Crossref の API で題名・著者・誌名・年を確かめた書誌だけ。本文は読んでいない）。
- [790] [Cuthill・McKee「Reducing the bandwidth of sparse symmetric matrices」（1969 年の国内会議の論文集）](https://doi.org/10.1145/800195.805928)（確認日 2026-12-17。Crossref の API で題名・著者・年・ページを確かめた書誌だけ。本文は読んでいない）。
- [791] [Davis『Direct Methods for Sparse Linear Systems』（SIAM、2006）](https://doi.org/10.1137/1.9780898718881)（確認日 2026-12-17。書誌だけ確認。本文は読んでいない）。
- 【未確認】GMRES の原論文の本文（「残差が最小」の定義の厳密な形）。KLU の原論文の内容。RCM が帯を狭める根拠（書誌だけ）。`-lssMinSize` などが `dassl` の Newton 行列に及ぶか。「1・2 次元は直接法、3 次元は反復法」の一般論（[788] の本文）。
