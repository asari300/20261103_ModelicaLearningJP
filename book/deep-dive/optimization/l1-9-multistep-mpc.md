# L1-9 多ステップの MPC

- 段: L1（もう少し詳しく）
- 前提: [28 制御](../../chapters/28-controls.md) の `mpc`、[36 統合](../../chapters/36-integrated-hvac.md) の 1 ステップ MPC、[L1-5 勾配を使う最適化](l1-5-gradient-methods.md)。微積分の初歩
- 読む時間: 約 30 分
- ここで分かること:
  - 予測区間・後退する区間の考え方と、先を N 刻み見ると候補が 2^N に爆発すること
  - 暖房を連続の値にして、勾配で解く形（single shooting）で書くと、変数が N 個の最適化になること
  - 36 章の部屋で予測区間を 1・2・4・8・16 刻みにしたときの、結果と評価回数の変化。結果の改善は早く頭打ちになり、評価回数は増え続けたこと
  - multiple shooting と選点法は、何を変える方法か（名前と OpenModelica の記述まで）

## 28 章と 36 章の MPC

28 章の `mpc` は、操作量 0 と 1 の 2 候補を全部試して、1 刻み先の誤差が小さい方を選びます。コードの説明文は「制約つき最適化器ではない」と書いています。36 章の MPC は暖房 `Q` を 0〜6 kW の連続値にし、`(T_next - 21)² + 0.002 Q²` を最小にする 1 刻み先の問題で、閉形式 `Q = g(21 - free)/(g² + 0.002)` で解けました。どちらも、1 刻みしか先を見ません。

## 予測区間と、後退する区間

先を N 刻み見る MPC は、毎刻み次を繰り返します。

1. いまの室温を測る。
2. 先の N 刻みの暖房 `q₀ … q_{N-1}` を、評価の合計が最小になるように決める（N が**予測区間**）。
3. 最初の `q₀` だけを実際に出す。
4. 次の刻みで、新しい測定から 1 に戻る。

解く区間が時間とともに前へずれるので、**後退する区間**（receding horizon）と呼びます [423]。操作量を自由に動かす**制御区間**を予測区間より短くして、残りを一定に置く形もありますが、ここでは同じ長さにします。外気と内部発熱の予報は完全に当たると仮定し、24 時間を超える分は 24 時間の繰り返しで置きます。

## 組合せの爆発

暖房を「0 か 6 kW」に限って全部試すと、N 刻みで `2^N` 通りです。N = 8 で 256、16 で 65536、24 で 16777216 通りになり、毎刻み解き直すので 96 倍です。3 段階にすれば `3^N` です。連続の値にすると、候補を数えずに済む代わりに、N 個の変数の最適化になります。

## 連続の暖房と single shooting

変数は `q₀ … q_{N-1}` だけにします。温度は変数にせず、いまの室温から室のモデルを前向きに計算して出します（**single shooting**。撃ち出して、結果を見る形）。評価は `J(q) = Σ (T_{k+1} - 21)² + w q_k²`（`w = 0.002` が 36 章）で、暖房は 0 以上 6 kW 以下です。勾配は、各 `q_k` がそれ以降の温度に与える影響を、前向きの計算 1 回と後ろ向きの 1 回で出します。

解き方は、L1-5 の勾配法に、範囲への切り詰め（射影）と慣性の項を足したものです（加速つき射影勾配法、FISTA の流儀 [424]。実装は自作）。刻みは曲がりの上限から決め、前回の計画を 1 刻みずらして初期値にし、1 反復の動きが `1e-5` kW を下回ったら止めます。N = 1 の結果は、36 章の MPC と同じです（下の表の 38.21 kWh・14.10 K h）。

## 実験: 予測区間を伸ばす

R = 3 K/kW（時定数 RC = 9 h = 36 刻み）の 24 時間です。部屋は 36 章の `hvac_capstone.simulate` で、PID の位置に計画器を差し替えて動かします。

| N | 電力量 kWh | 逸脱 K h | S2 K² h | 勾配の評価（1 回の解） | 勾配の評価（1 日） | 全探索の候補数 2^N |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 38.21 | 14.10 | 19.94 | 2.0 | 192 | 2 |
| 2 | 38.45 | 12.94 | 19.80 | 10.6 | 1020 | 4 |
| 4 | 38.50 | 12.70 | 19.79 | 43.2 | 4150 | 16 |
| 8 | 38.51 | 12.69 | 19.79 | 110.1 | 10568 | 256 |
| 16 | 38.56 | 12.75 | 19.80 | 246.3 | 23647 | 65536 |

![予測区間 N と、1 回の解の評価回数（常用対数）。全探索は N とともに直線で増え、勾配法は緩やかに増える](../../../data/optimization/horizon_evals.svg)

- 逸脱は N = 1 の 14.10 から、N = 4 で 12.70、N = 8 で 12.69 に下がり、N = 16 では 12.75 に戻りました。N = 4（1 時間先）で、ほぼ頭打ちです。電力量は 38.21 から 38.56 へ少し増えます。S2 は N = 4 以降ほとんど変わりません。16 刻みで戻る原因は切り分けていません。
- 評価回数は N とともに増え、8 から 16 で 110.1 から 246.3 回です。2^N の増え方（256 倍）よりはるかに緩やかです。
- R = 2 K/kW は、6 kW の上限に張り付いた条件です（36 章）。電力量は N = 1 の 47.86 が N = 4 で 48.00、逸脱は 62.14 が 61.56 で止まり、N = 8 と 16 も同じです。先を見ても、容量が足りない所で差は出ません。

暖房を 0 か 6 kW に限った全探索の結果です（同じ評価 J、R = 3）。

| N | 電力量 kWh | 逸脱 K h | S2 K² h | 1 回の解の候補数 | 1 日の候補数 |
| --- | --- | --- | --- | --- | --- |
| 1 | 38.50 | 14.46 | 20.11 | 2 | 192 |
| 2 | 38.50 | 14.34 | 20.06 | 4 | 384 |
| 4 | 38.50 | 14.35 | 20.06 | 16 | 1536 |
| 8 | 38.50 | 14.35 | 20.06 | 256 | 24576 |
| 16 | 未実行 | 未実行 | 未実行 | 65536 | 6291456 |
| 24 | 未実行 | 未実行 | 未実行 | 16777216 | 1610612736 |

N = 8 では、全探索の 24576 回の前進計算と、勾配法の 10568 回（1 回に前向き 1 回と後ろ向き 1 回）が同じくらいで、N = 16 では 6291456 回と 23647 回です。ただし、0 か 6 kW に限った結果は、逸脱が連続値より大きく（14.35 と 12.69）、全探索は実行していません（N = 16・24 は数えただけ）。

## multiple shooting と選点法

single shooting は、変数が暖房だけで少ない代わりに、先の温度が前の暖房すべてに依存します。**multiple shooting** は区間を分け、各区間の初期の状態も変数にして、区間のつなぎ目の一致を拘束にします [422]（[L2-7](l2-7-shooting.md)）。**選点法**（collocation）は、状態も各点の変数にして、微分方程式を区間の点での条件にします。

OpenModelica の手引きは、組み込みの動的最適化を、Optimica（「currently partially supported」）と選点法で、1 回の実行で解くと書きます。`-g=Optimica` のあと `optimize(...)` を呼び、手引きの例は `numberOfIntervals=16` です [501]。組み込み関数の `optimize` の引数の既定の `numberOfIntervals` は 500 です [425]。実行した結果は [L3-4](l3-4-omc-optimize.md) です。

## 数値例（この教材で実行したもの）

表と図は、Python の標準ライブラリだけの出力です（手元で実行、Python 3.14.7）。部屋・電力量・逸脱は 36 章の `hvac_capstone.simulate` と `fig_capstone_sweep.run` の戻り値で、計画器は [`horizon.py`](../../../src/Python/optimization/horizon.py) です。結果は [`horizon_closed_loop.csv`](../../../data/optimization/horizon_closed_loop.csv) にあります。時間は計らず（実行のたびに変わるため）、評価の回数で比べました。

```bash
python3 src/Python/figures/fig_optimization.py
python3 src/Python/optimization/horizon.py
python3 -m unittest tests/test_optimization_experiments_2.py
```

試験は、N = 1 の計画が 36 章の閉形式と一致すること、N = 1 の 1 日の結果が 36 章の MPC（`data/capstone-sweep/r_sweep.csv`）と同じこと、勾配が差分と合うこと、暖房が 0〜6 kW に収まること、全探索の候補数が `2^N` であることを確かめます。OpenModelica の `optimize` は L3-4 で実行しました。

## よくある誤り

- 先を長く見るほど良いと考える: 逸脱は N = 4 で頭打ちになり、N = 16 は評価が 246.3 回で結果は 12.75 だった。確認: N を変えて、結果と評価回数を並べる
- 予報が当たる前提を忘れる: 外気と内部発熱を正確に知っている仮定を置いた。確認: 予報に誤差を入れた実験（この教材では未実施）
- 評価回数を数えずに「速い」と言う: 実測の時間は機械で変わる。確認: 目的関数の評価・勾配の評価の回数
- 36 章の MPC と 28 章の `mpc` を同じものとする: 28 章は 0/1 の全探索、36 章は連続の 1 ステップ。確認: 候補の数と、目的の式
- 連続にすれば 0 と 6 の間の値を使えると考える: 実機が段階運転なら、整数の最適化になる。確認: 機器の運転の段数

## もっと深く

- 動かして学ぶ: `src/marimo/dd_optimization_mpc.py`（[開き方](../../../src/marimo/README.md)）
- 前のページ: [L1-8 モンテカルロ法と不確かさ](l1-8-monte-carlo.md)
- 次のページ: [L1-10 応答曲面とサロゲートの入口](l1-10-surrogate.md)
- 関連: [L1-7](l1-7-pareto-front.md)（重み `w` を設計変数にする）、[L1-5](l1-5-gradient-methods.md)
- 次の段: [L2-2 KKT 条件と逐次二次計画法・内点法](l2-2-kkt-sqp-interior-point.md)（入力の上限の乗数）
- 次の段: [L2-7 単一射撃・多重射撃・直接選点法](l2-7-shooting.md)
- 続き: [L2-12](l2-12-mixed-integer.md)（入切を整数にする）、[L1-14](l1-14-multifidelity-rl.md)（強化学習との関係）
- 実行して確かめた: [L3-4 OpenModelica の動的最適化](l3-4-omc-optimize.md)
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-16。Python 3.14.7 で実行（手元）。
- [501] [OpenModelica 利用者の手引き 1.27: Optimization](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/optimization.html)（確認日 2026-12-16。Optimica「currently partially supported」、選点法、1 回の実行、`optimize(..., numberOfIntervals=16, ...)`。本文を取得。旧い文書 [332] の差し替え）。
- [422] [Bock・Plitt（1984）A Multiple Shooting Algorithm for Direct Solution of Optimal Control Problems（IFAC Proceedings Volumes 17）](https://doi.org/10.1016/S1474-6670%2817%2961205-9)（確認日 2026-12-16。書誌だけ Crossref の API で確認。本文は読んでいない）。
- [423] [Mayne（2014）Model predictive control: Recent developments and future promise（Automatica 50）](https://doi.org/10.1016/j.automatica.2014.10.128)（確認日 2026-12-16。書誌だけ Crossref の API で確認。本文は読んでいない。MPC の概観として挙げた）。
- [424] [Beck・Teboulle（2009）A Fast Iterative Shrinkage-Thresholding Algorithm for Linear Inverse Problems（SIAM Journal on Imaging Sciences 2）](https://doi.org/10.1137/080716542)（確認日 2026-12-16。書誌だけ Crossref の API で確認。本文は読んでいない。慣性の項つきの勾配法の名前の出どころで、ここの実装は自作）。
- [425] [OpenModelica v1.27.2 `ModelicaBuiltin.mo`（`optimize` の定義）](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/Compiler/FrontEnd/ModelicaBuiltin.mo)（確認日 2026-12-16。`optimize` の引数と既定値（`numberOfIntervals = 500`、`method = "optimization"`）。`curl` で原文を取得）。
- 【未確認】[422]〜[424] の本文。予報に誤差があるときの結果。16 刻みで結果が戻る原因。
