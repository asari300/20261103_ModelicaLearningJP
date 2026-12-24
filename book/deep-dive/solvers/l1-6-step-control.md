# L1-6 刻み制御と許容誤差

- 段: L1（もう少し詳しく）
- 前提: [L1-4 次数と精度](l1-4-order-accuracy.md)、[05 ODE・DAEと数値計算](../../chapters/05-numerics.md)（許容誤差の節）。可変刻みの 1 歩の採用・棄却の規則は [L2-2](l2-2-dormand-prince.md) にあり、ここでは「見積もりが許容誤差以下になるように刻みを変える」とだけ読みます
- 読む時間: 約 25 分
- ここで分かること:
  - 固定刻みと可変刻みの違いと、同じ精度に要る `f` の評価回数での比べ方
  - `rtol` と `atol` がそれぞれ何の物差しか。`atol` が大きすぎると、小さな値が正しく解かれないこと
  - `tolerance` は 1 歩の局所誤差の物差しで、全体の誤差の保証ではないこと（走る長さに比例して誤差が増える実験）
  - OpenModelica の `tolerance` 1e-6 が `rtol` と `atol` にどう入るか。10 章の記録

## 固定刻みと可変刻み

固定刻みは、刻み `dt` を先に決め、全部の歩で同じ値を使います。精度は L1-4 のとおり `dt` の `p` 乗で決まりますが、問題のどこで細かい刻みが要るかを、走らせる前に知っている必要があります。可変刻みは、1 歩ごとに誤差を見積もり、許容誤差を超えれば刻みを縮めてやり直し、余裕があれば伸ばします。

2 つを、同じ方法（Dormand–Prince 5(4)）で比べました。問題は L2-2 と同じ `y' = -λ*(y - cos t) - sin t` で、`λ = 5` と `λ = 50` です。可変刻みの実行の最大誤差を先に決め、それ以下の誤差になる最小の固定刻みの歩数を、1.25 倍ずつ増やした歩数のリストから探しました。費用は `f` の評価回数で、どちらも 1 歩 6 回と最初の 1 回です（FSAL。[L2-2](l2-2-dormand-prince.md)）。

| λ | rtol | 可変刻みの歩数（採用 + 棄却） | 可変の f 評価 | 可変の最大誤差 | 固定刻みの歩数 | 固定の f 評価 | 固定の最大誤差 | 固定 / 可変 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | 1e-3 | 18 + 2 | 121 | 0.000519 | 31 | 187 | 0.000121 | 1.55 |
| 5 | 1e-6 | 62 + 4 | 397 | 2.96e-7 | 93 | 559 | 2.35e-7 | 1.41 |
| 50 | 1e-3 | 87 + 5 | 553 | 0.000917 | 227 | 1363 | 0.000838 | 2.46 |
| 50 | 1e-6 | 250 + 6 | 1537 | 3.85e-7 | 867 | 5203 | 3.23e-7 | 3.39 |

固定刻みの評価回数は、可変刻みの 1.41 倍から 3.39 倍でした。`λ` が大きいほど差が開きます。速い変化は最初の短い間だけで、可変刻みはそのあと刻みを伸ばせるのに、固定刻みは最初に合わせた小ささを最後まで使うからです。

![λ = 50 の問題で、f の評価回数に対する最大誤差。固定刻みの赤の破線に比べ、可変刻みの青の実線は同じ評価回数で誤差が小さい](../../../data/solvers/work_precision.svg)

ただし、固定刻みには、歩数と評価回数が走らせる前に決まるという利点があります（実時間の計算など）。この実験は、その利点を数えていません。

## rtol と atol

見積もった 1 歩の誤差は、`atol + rtol*|y|` と比べられます（SciPy の説明 [309]、CVODE の重み `W_i = 1/(rtol*|y_i| + atol_i)` [359]）。`rtol` は「正しい桁数」の物差しで、`atol` は `|y|` が小さく、桁数で測っても意味がないときの下限です。`y` が 0 に近づくと `rtol*|y|` も 0 に近づき、`rtol` だけでは、細かい刻みを要求しすぎることがあります。CVODE の手引きも、`y` が 0 に減っていく成分では相対誤差だけの制御は意味がなく費用が大きいので、`atol` をその成分の「ノイズの大きさ」に合わせるよう書きます [361]。

逆に `atol` が大きすぎると、小さな値が見えなくなります。`y' = -y`、`y(0)=1` を `t=20` まで、`rtol = 1e-6` で解きました。厳密解は `t=20` で 2.06e-9 まで減ります。

| atol | 採用した歩数 | 終わりの y | 厳密な値 | 相対誤差 |
| --- | --- | --- | --- | --- |
| 1e-6 | 27 | 1.4e-7 | 2.06e-9 | 67.1 |
| 1e-9 | 53 | 2.12e-9 | 2.06e-9 | 0.0278 |
| 1e-12 | 77 | 2.06e-9 | 2.06e-9 | 8.91e-5 |
| 1e-15 | 87 | 2.06e-9 | 2.06e-9 | 5.44e-6 |

SciPy の既定は `rtol = 1e-3`、`atol = 1e-6` です [309]。`atol = 1e-6` では、終わりの値が厳密解の約 68 倍になりました（相対誤差 67.1）。`y` が 1e-6 を下回ると、`atol` の許す絶対誤差が `y` 自身より大きくなるからです（終わりの 1.4e-7 はこの範囲）。`atol` を `rtol` × 終わりの `y`（2e-15）以下にすると、誤差は `rtol` の数倍に近づきます（1e-9 は 0.0278、1e-12 は 89 倍、1e-15 は 5.4 倍）。歩数は 27 から 87 に増え、`atol` を 0 にしても 87 歩です。`atol` は、状態の大きさ（Modelica の `nominal`）に合わせて決めるものです。

## tolerance は局所誤差の物差し

許容誤差は 1 歩ごとの誤差を抑えるもので、全体の誤差は、その 1 歩ごとの誤差の積み重ねです。CVODE の手引きは、許容誤差を欲しい精度の 0.01 倍にするのが目安で（全体で 0.01 % が欲しければ `reltol = 1e-6`）、許容誤差を変える実験を勧めています [361]。

これを実験で確かめました。`y' = y`（誤差が増幅される増加解）、`y(0)=1` を、`rtol` だけを決めて（`atol` は `rtol` の 1000 分の 1）、走る長さを変えます。

| rtol | 走る長さ s | 採用した歩数 | 終わりの相対誤差 | 誤差 / rtol |
| --- | --- | --- | --- | --- |
| 1e-6 | 5 | 21 | 8.71e-7 | 0.871 |
| 1e-6 | 10 | 41 | 1.8e-6 | 1.8 |
| 1e-6 | 20 | 80 | 3.61e-6 | 3.61 |
| 1e-6 | 40 | 159 | 7.27e-6 | 7.27 |
| 1e-6 | 80 | 317 | 1.46e-5 | 14.6 |
| 0.001 | 20 | 16 | 0.00128 | 1.28 |
| 1e-9 | 20 | 332 | 3.97e-9 | 3.97 |

`rtol = 1e-6` のとき、終わりの誤差は走る長さ（つまり歩数）にほぼ比例して増え、80 s では `rtol` の 14.6 倍になりました。1 歩の局所誤差は許容誤差以下でも、積み上がった全体の誤差は許容誤差と同じ大きさとは限りません。減衰する解 `y' = -y`（`atol` は 0）でも相対誤差は走る長さに比例し、80 s で `rtol` の 21.6 倍でした。

## OpenModelica の tolerance

OpenModelica の実行体は `-tolerance` を受け取ります。v1.27.2 の `dassl.c` は、全部の状態に `rtol = tolerance`、`atol = tolerance * max(|nominal|, 1e-32)` を設定します [362]。既定の `tolerance` は 1e-6 です（05 章・10 章の手元の実行の記録。手引きは「Specifies solver tolerance」とだけ書きます [310]）。`nominal` が 1 の状態では、`atol` も 1e-6 になります。

10 章の `RoomControl`（86400 s、切替 127 回）で、`tolerance` だけを変えた手元の実行（omc 1.27.2、2026-12-09・10、S112）の厳密解との最大誤差は、次のとおりでした。

| tolerance | 最大誤差 K |
| --- | --- |
| 1e-4 | 0.02466 |
| 1e-6 | 0.0122 |
| 1e-8 | 0.0007213 |
| 1e-10 | 5.205e-06 |

許容誤差を 100 分の 1 にしても、最大誤差が 100 分の 1 になるとは限りません（表の隣り合う行の比は 2.0, 16.9, 138.6 で、一定でない）。この問題の差は、積分の誤差で温度がしきい値に毎回少し早く着き、切替が 127 回で積み上がって約 8 s ずれたことから来ました（原因の切り分けは記録の 5 節）。比較として、同じモデルを 1 s 刻みの固定刻み RK4 で解いた実行は 1.707e-05 K（86912 行）でした。

## 数値例（この教材で実行したもの）

この資料の表と図は、Python の標準ライブラリだけで書いた実験の出力です（手元で実行、Python 3.14.7）。実装は [`control.py`](../../../src/Python/solvers/control.py) で、可変刻みは L2-2 の [`adaptive.py`](../../../src/Python/solvers/adaptive.py)、固定刻みは [`rk.py`](../../../src/Python/solvers/rk.py) を使います。結果は [`fixed_vs_adaptive.csv`](../../../data/solvers/fixed_vs_adaptive.csv)、[`work_precision.csv`](../../../data/solvers/work_precision.csv)、[`atol_effect.csv`](../../../data/solvers/atol_effect.csv)、[`global_error.csv`](../../../data/solvers/global_error.csv) です。

```bash
python3 src/Python/figures/fig_solvers.py
python3 -m unittest tests/test_solver_experiments.py
```

OpenModelica の表は 10 章と `doc/research/omc-behaviour-2026-12-10.md` の記録の引用で、この資料のために実行していません（未実行）。

## よくある誤り

- 「`tolerance = 1e-6` なら、結果の誤差は 1e-6」: 局所誤差の物差しです。上の表では、`rtol = 1e-6` で 80 s 走ると誤差は 1.46e-5 でした。確認: 走る長さや許容誤差を変えて、同じ時刻の値を比べます。
- 「`atol` は小さいほどよい」: 小さすぎると、0 に近い成分に細かい刻みを要求し、費用が増えます（上の表で 27 歩が 87 歩）。
- 「可変刻みは、いつも固定刻みより速い」: この実験は評価回数だけの比較です。次の L1-7 のように、不連続があると可変刻みの刻み制御が働きにくくなります。

## もっと深く

- 動かして学ぶ: `src/marimo/dd_solver_step_control.py`（[開き方](../../../src/marimo/README.md)）
- 前のページ: [L1-4 次数と精度](l1-4-order-accuracy.md)
- 次のページ: [L1-7 DAE とイベントの入口](l1-7-dae-events.md)（不連続で刻み制御が崩れる実験）
- 誤差ノルムの式と採用・棄却の規則: [L2-2 Dormand–Prince 5(4) と埋め込み対](l2-2-dormand-prince.md)
- 多段法の刻みと次数の制御: [L2-4 多段法（BDF と Adams）](l2-4-multistep.md)
- 次のページ: [L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)（`-s`・`-tolerance` ほかの旗。手元の omc の実行）
- PI 制御など、刻み制御の理論は、まだ扱っていません。

## 出典

- 確認日: 2026-12-16。Python 3.14.7 で実行（手元）。
- 本文の監査（S201、2026-12-24）: `atol` を 0 にした行と、減衰する解の積み上がりは `data/deep-dive-bodies-2026-12-s1/` の `atol_scan.csv`・`decay_growth.csv`（手元で実行、標準ライブラリだけ）。
- [309] [SciPy: `ivp.py`（`solve_ivp`、main）](https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/ivp.py)（確認日 2026-12-16。`rtol` と `atol` の説明、既定値 1e-3 と 1e-6。本文を取得）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-16。`-tolerance`「Specifies solver tolerance」。本文を取得）。
- [359] [SUNDIALS v7.9.0: CVODE Mathematics Considered（`Mathematics.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Mathematics.rst)（確認日 2026-12-16。誤差の重み `W_i`。本文を取得）。
- [361] [SUNDIALS v7.9.0: CVODE Usage（`Usage/index.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Usage/index.rst)（確認日 2026-12-16。許容誤差の一般的な助言（`reltol` は 1e-3 より大きくしない、`abstol` はノイズの大きさ、欲しい精度の 0.01 倍）。本文を取得）。
- [362] [OpenModelica v1.27.2: `dassl.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/dassl.c)（確認日 2026-12-16。`rtol`・`atol` の設定、最大次数の範囲 1〜5、`DDASKR` の呼び出し。本文を取得）。
- 【未確認】MATLAB・Simulink の許容誤差の既定の記述（この資料では引いていません）。PI 制御などの刻み制御の理論。OpenModelica 1.27.2 の `tolerance` 既定値が 1e-6 であることの手引き上の根拠（実行の記録は 05 章と `omc-behaviour-2026-12-10.md`）。10 章の表の再実行（今回は omc を回していません）。
