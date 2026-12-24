# L3-11 並列・GPU・大規模系（ソルバーは何を並列にできるか）

- 段: L3（ツール別）
- 前提: [L2-5 陰解法の中身](l2-5-implicit-newton.md)、[L2-10 疎行列と Krylov 法](l2-10-sparse-krylov.md)、[L3-3 外部のライブラリ](l3-3-libraries.md)
- 読む時間: 約 30 分
- ここで分かること:
  - 積分の 1 歩を、仕事量と「最長の鎖」で数え、並列にしやすい部分（右辺の評価）としにくい部分（三重対角の解）を分ける方法。コアを増やしても頭打ちになる理由
  - 多数の独立な計算（パラメータ掃引、アンサンブル）が並列にしやすいこと。手元で実測した 1 回の記録の読み方
  - SUNDIALS・OpenModelica・Julia の SciML・SimulationX が、並列と GPU をどこに置いているか（文書の記述）

## 並列にできるもの

積分の並列には、3 つの層があります。

1. **歩と歩の間。** 次の歩は前の歩の結果が要るので、時間方向は逐次です。時間を並列にする提案に Parareal があります [809]（書誌のみ確認）。
2. **1 歩の中。** 右辺 `f` の評価（成分ごとに独立）、ヤコビアンの列ごとの評価、ベクトルの演算は並列にできます。一方、LU 分解と前進・後退代入は、ふつうの実装では前の結果に次が依存します。
3. **計算全体。** 別々のパラメータや初期値での多数の計算は、互いに依存しません。

## 仕事量と最長の鎖（work・span）

1 歩を部品に分け、各部品の仕事量 `W`（演算の数。L2-5 と同じ数え方）と、無限のコアがあっても逐次になる最長の鎖 `S` を数えます。`P` 個のコアでの時間は `S + (W-S)/P` 以下（通信なし・メモリの制限なしの理想の割り当て）で、加速は `W / (S + (W-S)/P)`、`P` を増やしても `W/S` を超えません。Amdahl の議論と同じ形です [808]。

鎖の `n = 1000`（三重対角）で、陽的 Euler の 1 歩（`f` の評価だけ。`W = 3n`、`S = 3`）と、線形陰的 Euler の 1 歩（`f`・三重対角の分解・解。分解と解の部品は鎖で、その `S` は `W` に等しい）を数えます。仕事量の数え方は L2-5 の実装の演算数と合わせました（試験）。

| 方法 | 仕事量 W | 最長の鎖 S | 逐次の割合 | 限界 W/S | P = 1 | P = 2 | P = 4 | P = 8 | P = 64 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 陽的 Euler の 1 歩 | 3000 | 3 | 0.001 | 1000 | 1.00 | 2.00 | 3.99 | 7.94 | 60.21 |
| 線形陰的 Euler の 1 歩（Newton 1 回） | 7996 | 4999 | 0.625 | 1.6 | 1.00 | 1.23 | 1.39 | 1.49 | 1.58 |

陽的 Euler は、64 コアでもほぼ線形に伸びます。線形陰的 Euler は、64 コアでも 1.58 倍で、限界の 1.6 倍に近づきます。この結果は、三重対角の連鎖を並列にしない前提です。三重対角を並列にする方法（循環簡約など）や、行列の構造を使う別の方法には、この表は当てはまりません。陽的 Euler の `f` の評価も、実際には、通信とスレッドの起動の費用がかかります。

## 多数の独立な計算

`M` 個の独立な計算を `P` 個のコアに割ると、`ceil(M/P)` の周回で終わります（均等な計算時間を仮定）。加速は `M / ceil(M/P)` です。

| M | P = 1 | P = 2 | P = 4 | P = 8 | P = 64 |
| --- | --- | --- | --- | --- | --- |
| 10 | 1.00 | 2.00 | 3.33 | 5.00 | 10.00 |
| 16 | 1.00 | 2.00 | 4.00 | 8.00 | 16.00 |

`M` が `P` で割り切れないと、周回の端数が無駄になります。計算の長さがそろわない（剛さが場所ごとに違う）と、さらに悪くなります。

## 手元で測った 1 回の記録

同じ鎖（`n = 10`）の RK4（刻み 1e-4、`t = 0.5`）を、`κ` を 16 通りに変えて 16 回、`multiprocessing` のプロセス数 1・2・4 で動かしました（3 回のうち最短）。この数字は手元の 1 台での 1 回の記録で、試験では固定していません。比較の対象にもしません。

| プロセス数 | 秒 | 1 プロセスに対する比 |
| --- | --- | --- |
| 1 | 1.33 | 1.00 |
| 2 | 0.803 | 1.66 |
| 4 | 0.503 | 2.65 |

理想は 2 倍と 4 倍で、実測は 1.66 倍と 2.65 倍でした。差の理由を別の測定で調べました（手元の一例）。別の仕事（16 本、1 本が約 0.31 s、全体 1.6〜5.0 s）の測定では、プロセスの起動は 0.01〜0.10 s で小さく見えます。表の仕事は 1 本が約 0.083 s で、4 並列の理想との差が 0.17 s なので、同じ起動は差の 6〜60 % にあたり、小さいとは言えません。16 本の仕事は 4 で割り切れます。ほかのプロセスは、測る前は動いていませんでしたが、測定中の負荷は記録しておらず、影響を除けていません。1 つの仕事の時間は 4 並列で直列の 1.36 倍に伸び、負荷を記録して 4 回測り直すと 1.1〜1.4 倍でした（負荷の重さとの関係は見えませんでした）。論理 CPU を 1 コアに 1 つ・2 つにしても差は 4.5 % で、伸びの原因は未解明です。

## 道具での現れ方

**SUNDIALS。** ベクトルの演算を、`N_Vector` という抽象にまとめています。実装は、逐次・MPI・OpenMP・Pthreads・Hypre・PETSc・GPU などです [367]。ソルバーの側は変えずに、ベクトルの実装を差し替えられます。`NVECTOR_CUDA` は、ベクトルの演算を NVIDIA の GPU で動かし、CUDA に慣れた利用者向けで、CUDA のコンパイラが要ります [810]。

**OpenModelica。** `-jacobianThreads` は、`dassl` または `ida` のヤコビアン評価のスレッド数です（既定 1）[310]。`--parmodauto` は、独立な方程式の系を並列にする実験的な機能で、Linux だけです [322]。実行時の `-parmodNumThreads` は、その機能でコンパイルしたときだけ効きます [310]。手元の omc 1.28.0-dev.beta.2 の実行体は `-jacobianThreads` を「invalid command line option」で受け付けず、速さは確かめられませんでした（`--parmodauto` は未実行）。

**Julia（SciML）。** GPU の使い方を 2 つに分けて書いています。大きな ODE で `f` の費用が高く構造が決まっている場合は `CuArray` を `u0` にします。小さい ODE を多数の `u0`・`p` で解く場合は、`EnsembleGPUArray` と `EnsembleGPUKernel` を使います [807]。前者がこのページの「1 歩の中」、後者が「計算全体」に当たります。

**SimulationX。** CVODE の `bParJac` で、ヤコビアンの並列計算を選べます。費用の高いモデルで多数の状態があるときに計算時間が減り、小さなモデルではスレッド管理とデータのコピーの費用で遅くなる可能性があると書いています [815]。

GPU は、この教材では実行していません。上の記述は文書の内容です。

## 数値例（この教材で実行したもの）

標準ライブラリだけの Python です（手元で実行、仕事量の表は約 0.1 s）。実装は [`parallel_cost.py`](../../../src/Python/solvers/parallel_cost.py)、結果は [`data/solver-extra-b/`](../../../data/solver-extra-b/README.md) の `parallel_counts.csv` です。実測の記録は `parallel_measured.json` と `provenance.json`（手元で 1 回、2026-12-17）で、試験は読まず、再現は `refresh_solver_extra_b.py` です。GPU と OpenModelica の並列のフラグは、実行していません。

```bash
python3 src/Python/figures/fig_solver_extra_b.py
python3 -m unittest tests/test_solver_extra_b.py
python3 src/Modelica/solver-experiments/refresh_solver_extra_b.py   # 実測の記録を作り直す。試験は呼ばない
```

## よくある誤り

- 「コアを 2 倍にすれば、2 倍速くなる」: 逐次の部分が残ると頭打ちです。確認: 仕事量 `W` と鎖 `S` を数えて `W/S` を見る。
- 「陰解法の計算は、GPU で簡単に速くなる」: 分解と解が鎖になりやすく、この表では 1.6 倍が限界でした。確認: 線形ソルバーの並列化の記述（Krylov 法は行列とベクトルの積に寄せられる、L2-10）を読む。
- 「実測の秒の比は、他の機械でも同じ」: 1 台・1 回の記録です。確認: 自分の機械で、プロセス数を変えて測る。
- 「パラメータ掃引は、並列にすれば常に台数倍」: 周回の端数や、計算の長さの不ぞろいで下がります。確認: `ceil(M/P)` と、各計算の長さの分布を見る。

## もっと深く

- 動かして学ぶ: `src/marimo/dd_solver_scale.py`（[開き方](../../../src/marimo/README.md)）
- 前のページ: [L3-10 固定刻みと実時間](l3-10-fixed-realtime.md)
- 次のページ: [L3-12 追加のツール](l3-12-more-tools.md)
- [L2-10 疎行列と Krylov 法](l2-10-sparse-krylov.md)（Krylov 法は行列とベクトルの積で書ける）、[L3-9 自分のモデルの式をほかの積分器へ](l3-9-borrowing-solvers.md)
- 最適化側: [L1-1 掃引と実験計画](../optimization/l1-1-sweep-and-doe.md)（多数の計算を回す側の話）
- まだ扱っていません: GPU の実測、MPI による領域分割、Parareal の実装、三重対角を並列にする方法、メモリの帯域の限界（roofline）、FMU の並列実行（L3-7 の主アルゴリズムの外）。

## 出典

- 確認日: 2026-12-17。Python 3.14.7 で実行（手元）。
- 原因の切り分け（S194、2026-12-23）: 手元の再計算と omc 1.28.0-dev.beta.2 の実行。結果の表・条件・棄却した説明は `data/open-causes-2026-12b/`（README.md）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-17。`-jacobianThreads`・`-parmodNumThreads`。本文を取得）。
- [322] [OpenModelica 利用者の手引き 1.27: Compiler Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omchelptext.html)（確認日 2026-12-17。`--parmodauto`。本文を取得）。
- [367] [SUNDIALS v7.9.0 CVODE Introduction（`Introduction.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Introduction.rst)（確認日 2026-12-17。`N_Vector` の実装の一覧。本文を取得）。
- [807] [SciML DiffEqGPU.jl の README](https://raw.githubusercontent.com/SciML/DiffEqGPU.jl/master/README.md)（確認日 2026-12-17。GPU の 2 つの使い方、対応する GPU。冒頭の 2 節を読んだ。master の版）。
- [808] [Amdahl「Validity of the single processor approach to achieving large scale computing capabilities」（AFIPS '67 Spring）](https://doi.org/10.1145/1465482.1465560)（確認日 2026-12-17。Crossref の API で確かめた書誌だけ。本文は読んでいない）。
- [809] [Lions・Maday・Turinici「Résolution d'EDP par un schéma en temps «pararéel »」（Comptes Rendus de l'Académie des Sciences, Série I 332(7), 2001）](https://doi.org/10.1016/S0764-4442%2800%2901793-6)（確認日 2026-12-17。Crossref の API で確かめた書誌だけ。本文は読んでいない）。
- [810] [SUNDIALS v7.9.0: NVECTOR_CUDA（`NVector_CUDA.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/shared/nvectors/NVector_CUDA.rst)（確認日 2026-12-17。GPU 上のベクトルの演算。冒頭の説明を読んだ）。
- [815] [SimulationX 4.0: CVODE](http://doc.simulationx.com/4.0/1033/Content/06_Computations/CVODE.htm)（確認日 2026-12-17。`bParJac`。本文を取得。ESI ITI の公式の文書で、版は 4.0）。
- 【未確認】[808][809] の本文。OpenModelica の並列のフラグで実際に速くなるか。SUNDIALS の GPU 実装の性能。SimulationX の最新版での `bParJac` の記述（取得したのは 4.0 の文書）。
