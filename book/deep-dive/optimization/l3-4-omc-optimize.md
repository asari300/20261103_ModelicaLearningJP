# L3-4 OpenModelica の動的最適化（`optimize`）

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-9 多ステップの MPC](l1-9-multistep-mpc.md)、[L1-5 勾配を使う最適化](l1-5-gradient-methods.md)。Modelica のモデルの書き方
- 読む時間: 約 30 分
- ここで分かること:
  - OpenModelica 1.27.2 の動的最適化（Optimica の `optimization` クラスと、注釈の形）の手順と、Ipopt が同梱されて動いたこと
  - 手引きの回分反応器を、手引きの形で動かしたとき、目的の式が効いていないように見えた結果（実行した）
  - 注釈の形で動かした結果が、同じ離散化を自作の Python で解いた最適解と一致したこと
  - `-g=Optimica` なしで起きること（S131 の assert の理由）

## 手引きが書くこと（公式の記述）

1.27 の手引きは、組み込みの動的最適化を 2 つの書き方で説明します [501]。1 つは、**注釈の形**です。入力に `input` を付けて `min`・`max` で範囲を与え、目的を `annotation(isMayer=true)`（終端の値）か `isLagrange=true`（積分）で書きます。手引きはこれを使いやすい方法とし、終端の制約も扱えるので、Optimica の形より強力と書きます。もう 1 つが **Optimica の形**で、`optimization クラス名(objective=...)` と書きます。こちらは「currently partially supported」で、節の冒頭に「very short preliminary description」とあります。

どちらも、どの時刻の値も変数にして、全体を 1 回の非線形計画として解く**選点法**です（L1-9 の multiple shooting・選点法と同じ系統）。離散化は Radau IIA で、`optimizerNP` が 1 なら 1 次（暗黙 Euler と同じ）、3 なら 5 次です。1 次のときは、区間の右端の値だけを評価するので、時刻 0 の入力は結果に影響しません [501]。`-g=Optimica` は、Optimica の構文を使わない注釈の形にも必要です。Ipopt（内点法のソルバー [504]）は、手引きの実行例のログに「This program contains Ipopt」と出る同梱のライブラリです。latest（v2.0.0-dev）の手引きは、静的な最適化を OMSens や OMPython に案内する文に変わっています [503]（取得状態: 本文。開発版）。

## この教材の実行

別に何も入れず、手元の omc 1.27.2 に同梱の Ipopt で動かしました。ログに出る版は Ipopt 3.14.19、線形ソルバーは MUMPS 5.8.1 です。手順は 3 つです。

```text
setCommandLineOptions("-g=Optimica");        // loadFile の前。旗なしでは optimization クラスを読めない
loadFile("OptimalControl.mo");
buildModel(OptimalControl.BatchReactorMayer, method="optimization", stopTime=1, numberOfIntervals=16, tolerance=1e-8);
```

実行体は、`-s=optimization -optimizerNP=1 -lv=LOG_IPOPT` で動かします。旗なしで `OptimalControl.mo` を読むと、`Missing token: SEMICOLON` で読み込みが失敗しました（戻り値は false）。Optimica なしでビルドした実行体に `-s=optimization` を付けると、「The model was not compiled with -g=Optimica and the corresponding goal function」と出て assert で止まります。S131 が見た「目的関数がない assert」の理由は、これでした。

## 結果: 手引きの形は、目的が効かなかった

対象は 2 つです。1 つは、手引きの回分反応器（`x1' = -(u + u²/2)x1`、`x2' = u·x1`、`0 ≤ u ≤ 5`、`x2(1)` を最大にする）。もう 1 つは、1 状態の部屋（`C·T' = (Tout − T)/R + 0.6 + q`、`R = C = 3`、24 時間、`J = ∫((T−21)² + 0.002 q²)dt` を最小にする、`0 ≤ q ≤ 6`）です。部屋は 36 章に近い形ですが、内部発熱を一定にし、外気を滑らかな正弦にしました。区間は反応器が 16、部屋が 96 です。

| 対象 | 目的の書き方 | optimizerNP | Ipopt の反復 | Ipopt の目的関数 | x2(1) または J |
| --- | --- | --- | --- | --- | --- |
| 回分反応器 | `optimization` クラスの `objective=-x2` | 3 | 8 | 0.0000e+00 | 0.5086 |
| 回分反応器 | `optimization` クラスの `objective=-x2` | 1 | 6 | 0.0000e+00 | 0.4835 |
| 回分反応器 | `optimization` クラスの `objective=x2`（符号が逆） | 3 | 8 | 0.0000e+00 | 0.5086 |
| 回分反応器 | `optimization` クラスの `objective=x2`（符号が逆） | 1 | 6 | 0.0000e+00 | 0.4835 |
| 回分反応器 | `isMayer` の注釈（`cost = -x2`） | 3 | 10 | -5.7353e-01 | 0.5735 |
| 回分反応器 | `isMayer` の注釈（`cost = -x2`） | 1 | 9 | -5.5785e-01 | 0.5578 |
| 1 状態の部屋 | `optimization` クラスの `objective=J`（積分を状態に） | 1 | 9 | 0.0000e+00 | 426.65 |
| 1 状態の部屋 | `isLagrange` の注釈 | 1 | 12 | 1.4319e+01 | 14.3191 |
| 1 状態の部屋 | `isLagrange` の注釈 | 3 | 13 | 1.4732e+01 | 14.7323 |

手引きの Optimica の形（`objective=-x2`）は、動きました。Ipopt は「Optimal Solution Found」で終わります。ただし、目的関数の値は 0 のままで、`x2(1)` は 0.4835（`optimizerNP=1`）でした。同じ離散化で、`u = 1` を一定にした `x2(1)` は 0.5077（連続の閉形式では 0.5179）なので、動いた結果は、単純な一定値にも負けています。部屋の `objective=J` も、`q` が範囲の中点 3 kW のままでした。

この教材が固定する 1.27.2 では、`objective=` の式が問題に入っていないように見えます。Optimica の形の結果を、最適解として使わないでください。1.28.0-dev.beta.2 では -0.5578 で、`isMayer` の形と同じです（版の違いと読めます。1.27.2 での再実行は未）。

## 結果: 注釈の形は、自作の解と一致した

注釈の形（`isMayer`・`isLagrange`）は、目的関数の値が入り、`q` や `u` が動きました。同じ離散化（暗黙 Euler、区間の右端の入力）の問題を、標準ライブラリだけの Python で解きました。反応器は射影勾配法、部屋は加速つき射影勾配法（FISTA の流儀）です。

| 比較の対象 | 値 |
| --- | --- |
| 回分反応器: u = 1 を一定（暗黙 Euler、16 区間）の x2(1) | 0.5077 |
| 回分反応器: u = 1 を一定（連続の閉形式）の x2(1) | 0.5179 |
| 回分反応器: 自作の射影勾配法で求めた最大の x2(1)（暗黙 Euler、16 区間） | 0.5578488381 |
| 部屋: q = 1 kW を一定の J（暗黙 Euler、96 区間） | 1626.49 |
| 部屋: q = 6 kW を一定の J | 208.78 |
| 部屋: 自作の加速つき射影勾配法で求めた最小の J | 14.31912 |
| 部屋: omc の q（`optimizerNP=1`）を同じ離散化で評価し直した J | 14.31912 |

反応器の `x2(1)` は、omc が 0.5578488381、自作の最大も 0.5578488381 で、10 桁一致しました。部屋は、Ipopt の目的関数が 14.3191、自作が 14.31912 で、`q` の 96 点の最大差は 1e-6 kW でした。`q` は、はじめの 8 時間ほどは上限の 6 kW で、外気が上がる昼（14 時）に 3.4 kW まで下がり、夕方からまた上がります。

![部屋の暖房 q。omc の optimize（optimizerNP=1）と、同じ問題を Python で解いた結果が重なる](../../../data/optimization-om/optimize_room_q.svg)

`optimizerNP=3` にすると、値が変わります（反応器 0.5735、部屋 14.7323）。離散化の次数が違うからです。区間を 4 倍にすると、np=1 の部屋は 14.32 から 14.63 へ動き、np=3 は 14.732 のままです。np=1 は np=3 の値へ近づく向きで、連続の真の値は解析で求めていません。反応器は、`u` が最後の区間で上限 5 に届きます。

## L1-9 との関係

L1-9 は single shooting で、変数は暖房だけでした。omc は、状態もすべての点の変数にした 1 つの問題を、Ipopt（注釈の形の反復は 9〜13 回）で解きます。24 時間の最適を 1 回で出す点が違います。L1-9 は毎刻み解き直す MPC です。両者の数字は、問題が違うので並べません。

## 数値例（この教材で実行したもの）

実行した（手元、omc 1.27.2、MSL 4.1.0、Ipopt 3.14.19、2026-12-16）。結果は [`opt_runs.csv`](../../../data/optimization-om/opt_runs.csv)、[`opt_reference.csv`](../../../data/optimization-om/opt_reference.csv)、[`opt_room_q.csv`](../../../data/optimization-om/opt_room_q.csv)、[`opt_batch_u.csv`](../../../data/optimization-om/opt_batch_u.csv) です。モデルは [`OptimalControl.mo`](../../../src/Modelica/optimization-experiments/OptimalControl.mo)。

```bash
python3 src/Modelica/optimization-experiments/refresh_optimization_om.py
python3 src/Python/figures/fig_optimization_om.py
python3 -m unittest tests/test_optimization_om_results.py
```

試験は omc を呼ばず、CSV で、注釈の形が自作の最適解と一致すること、Optimica の形が一定の `u = 1` に負け、符号を逆にしても同じになること、`-g=Optimica` なしの assert を確かめます。1 回の最適化は、ビルドを含めて 1 s ほど、Ipopt の本体は 0.01 s の桁でした（手元の一例）。

## よくある誤り

- 「Optimal Solution Found」を、目的が最小になった証拠と読む: 目的関数の値が 0 のときにも出た。確認: 目的関数の値と、別の一定値や自作の解との比較
- `-g=Optimica` を付けずに読み込み、ビルドする: 読めない、または assert で止まる。確認: `setCommandLineOptions` の戻り値と、`loadFile` の前の順序
- 離散化の違いを無視して、数字を比べる: `optimizerNP` と区間の数で値が変わる。確認: 同じ離散化で比べる
- 実設備にそのまま入れる: 離散化と予報を前提にした計算。確認: 本番の前に、実行の制約と安全の確認を別に行う

## もっと深く

- 前のページ: [L1-9 多ステップの MPC](l1-9-multistep-mpc.md)
- 関連: [L1-4](l1-4-search-methods.md)・[L1-5](l1-5-gradient-methods.md)（手引きの記述だけを書いた最適化）、[L3-3](l3-3-omc-forward-sensitivity.md)
- 次の段: [L2-2 KKT 条件と逐次二次計画法・内点法](l2-2-kkt-sqp-interior-point.md)（Ipopt の内点法の考え方）
- 次の段: [L2-7 単一射撃・多重射撃・直接選点法](l2-7-shooting.md)
- 商用の最適化: [L3-7](l3-7-commercial.md)
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-16。omc 1.27.2、MSL 4.1.0、Python 3.14.7 で実行（手元）。
- 原因の切り分け（S194、2026-12-23）: 手元の再計算と omc 1.28.0-dev.beta.2 の実行。結果の表・条件・棄却した説明は `data/open-causes-2026-12b/`（README.md）。
- [501] [OpenModelica 利用者の手引き 1.27: Optimization](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/optimization.html)（確認日 2026-12-16。注釈の形、Optimica の形、Radau IIA、`optimizerNP`、Ipopt のログ。本文を取得。「v1.27.2 documentation」と題す）。
- [503] [OpenModelica 利用者の手引き（latest）: Optimization](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/optimization.html)（確認日 2026-12-16。v2.0.0-dev の開発版。静的最適化の案内の変更。本文を取得）。
- [504] [Wächter・Biegler（2006）On the implementation of an interior-point filter line-search algorithm for large-scale nonlinear programming（Mathematical Programming 106）](https://doi.org/10.1007/s10107-004-0559-y)（確認日 2026-12-16。Ipopt の原論文。Crossref で題名・著者・誌名を確かめた書誌のみ。本文は読んでいない）。
- 【未確認】`objective=` が 1.27.2 で効かなかった原因（版の違いと読めるが、1.27.2 での再実行は未）。`objective=-x2(finalTime)` の形は 1.28.0-dev.beta.2 でも「Expected x2 to be a function」で読めない。区間 4 倍で np=3 が動かない理由の理論の裏づけ。実行（omc 1.27.2、2026-12-23、`data/unknowns-2026-12/np_refine.csv`）: 部屋 96・192・384 区間は np=1 が 14.319・14.527・14.630、np=3 が 14.732・14.732・14.732。反応器 16・32・64 区間は np=1 が 0.5578・0.5654・0.5694、np=3 が 0.5735・0.5735・0.5735。連続の真の値は解析で求めていない（収束の向きだけの判断）。Ipopt の内部（内点法の考え方は L2-2、Ipopt の実装は読んでいない）。他の版の omc での挙動。
