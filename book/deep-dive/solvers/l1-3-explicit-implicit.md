# L1-3 陽解法と陰解法

- 段: L1（もう少し詳しく）
- 前提: [05 ODE・DAEと数値計算](../../chapters/05-numerics.md)（陽 Euler の更新式と、1 歩の倍率 `1+λ*dt`）。高校の数学と、微分の初歩
- 読む時間: 約 20 分
- ここで分かること:
  - 陽解法と陰解法の違いが、更新式の右辺に「次の値」があるかどうかであること
  - 刻みを大きくしたとき、両者の 1 歩の倍率がどう分かれるか（表と図）
  - 陰解法が 1 歩ごとに方程式を解く理由と、その解き方（Newton 法）の入口
  - 陰解法がいつも得ではないこと

## 2 つの更新式

05 章の陽 Euler は、いまの値 `x` から次の値を作ります。

```text
x_next = x + dt * f(x)
```

右辺に `x_next` がないので、式のとおりに計算するだけで次の値が出ます。これが陽解法（explicit method）です。

陰 Euler（implicit Euler）は、変化率を「次の値」で測ります。

```text
x_next = x + dt * f(x_next)
```

`x_next` が両辺に現れるので、式を書き写しただけでは値が出ません。1 歩ごとに、`x_next` についての方程式を解く必要があります。これが陰解法（implicit method）です。陰の字は、答えが式の中に隠れているという意味です。

`f` が一次式なら、方程式は手で解けます。05 章の `der(x)=-1000*x` では `x_next=x+dt*(-1000*x_next)` を `x_next` について整理して `x_next=x/(1+1000*dt)` になります。これが 05 章の陰 Euler の倍率です。

`f` が非線形だと、手では解けないのがふつうです。例として `der(x)=-x^3`、`x(0)=1` を陰 Euler で解きます。1 歩の方程式は `x_next + dt*x_next^3 = x` で、`x_next` の 3 次式です。この解き方の代表が Newton 法です。推定値 `y` で式の左辺と右辺の差 `g(y)=y+dt*y^3-x` を測り、`g` の傾き `1+3*dt*y^2` で割った分だけ `y` を直す、という操作を繰り返します。`y` は前の値 `x` から始めます。

刻み 0.5 s で 10 歩（t = 5 s）進めたところ、各歩の反復回数は 5, 5, 5, 5, 4, 4, 4, 4, 4, 4 回でした（差が 1e-12 を下回るまで）。変数が 1 つなので傾きは数値 1 つですが、変数が多いモデルでは傾きが行列（ヤコビアン）になり、1 歩の費用が大きく変わります。その中身は [L2-5](l2-5-implicit-newton.md) で扱います。

## 刻みを大きくしたときの違い

試験方程式 `der(x)=λ*x`（λ < 0）で比べます。`z=λ*dt` と置くと、1 歩で `x` に掛かる倍率は `z` だけで決まります。05 章の「安定の限界 `dt<2/|λ|`」は、`z` で書くと `-2<z<0` です。

- 厳密解の倍率: `exp(z)`
- 陽 Euler の倍率: `1+z`
- 陰 Euler の倍率: `1/(1-z)`

| z = λ·dt | 厳密 exp(z) | 陽 Euler 1+z | 陰 Euler 1/(1-z) |
| --- | --- | --- | --- |
| -0.5 | 0.607 | 0.5 | 0.667 |
| -1 | 0.368 | 0 | 0.5 |
| -2 | 0.135 | -1 | 0.333 |
| -3 | 0.0498 | -2 | 0.25 |
| -10 | 4.54e-5 | -9 | 0.0909 |

![1 歩の倍率と z。青の厳密解は 0 に向かって減る。赤の破線（陽 Euler の絶対値）は z = -2 で 1 を横切って増え、緑の点線（陰 Euler）は 1 未満のまま減る](../../../data/solvers/amplification.svg)

横軸は `z=λ*dt`（右へ行くほど刻みが小さい）、縦軸は 1 歩の倍率の大きさです。1 を超えると、その計算では値が 1 歩ごとに大きくなります。

表と図から次の 3 点が読めます。

- 陽 Euler は `-2<z<0` でだけ倍率の大きさが 1 未満です。`z=-1` で倍率は 0 になり、`z=-2` を過ぎると符号を変えながら増えます（`z=-10` で -9 倍）。
- 陰 Euler の倍率は、`z` がどんなに小さい（刻みが大きい）負の数でも 0 と 1 の間にあります。刻みを大きくしても発散しません。
- 安定は正確という意味ではありません。`z=-10` の厳密な倍率は 4.54e-5 ですが、陰 Euler は 0.0909 で、減るのが遅すぎます。刻みを大きくすると、すぐ消えるはずの成分が、ゆっくり消える成分として扱われます。陰解法でも、刻みは精度から決める必要があります。

陰 Euler の誤差の次数も、この倍率から分かります。`1/(1-z)=1+z+z^2+...` を、厳密な `exp(z)=1+z+z^2/2+...` と比べると、`z` の 1 次の項までしか合いません。したがって陰 Euler も陽 Euler と同じ 1 次の方法です。次数の測り方は [L1-4](l1-4-order-accuracy.md) で扱います。

## どちらを使うか

陰解法は 1 歩が重くなります。陽 Euler は `f` を 1 回呼ぶだけですが、陰 Euler は方程式を反復で解きます。刻みが精度で決まる問題（剛くない問題）では、陽解法のほうが安く済みます。刻みが安定性だけで決まる問題（剛い問題。[L1-5](l1-5-stiffness.md)）では、陰解法が大きな刻みを使えるぶん得になります。

公式の助言にも同じ考え方が見えます。SciPy の `solve_ivp` の説明（ソースの docstring）は、迷ったらまず陽的な RK45 を試し、反復が異様に多い、発散する、失敗するときは問題が剛い可能性が高いので、陰的な Radau か BDF を使うよう書いています [309]。

実在のソルバーの例を 1 つ挙げます。OpenModelica 1.27 の手引きは、`-s` の既定を dassl とし、その説明を「BDF method - implicit (dense solver), variable step size control, adaptive order 1-5」と書きます [310]。DASSL のソースの冒頭も、次数 1 から 5 の後退差分公式（BDF）を使うと説明しています [311]。05 章の記録でも、手元の omc 1.27.2 は既定で dassl を使い、許容誤差は 1e-6 でした。開発版（latest、v2.0.0-dev）の手引きは、既定が `auto` に変わり、DASSL は非推奨と書きます [47]。同じ名前の積分法でも、版で既定が違います。

## 数値例（この教材で実行したもの）

この節の数値は、Python の標準ライブラリだけで書いた実験の出力です（手元で実行、Python 3.14.7）。コードは [`src/Python/solvers/experiments.py`](../../../src/Python/solvers/experiments.py)、出力は [`data/solvers/`](../../../data/solvers/amplification.csv) にあります。上の表の値は `amplification.csv` と同じ計算です。

`der(x)=-x^3` の陰 Euler（刻み 0.5 s、10 歩）は、t = 5 s で 0.324 でした。同じ刻みの陽 Euler は 0.267、厳密解 `1/sqrt(1+2t)` は 0.302 です。陽は小さいほうへ、陰は大きいほうへ外れます。どちらも 1 次の誤差で、符号が逆になっています。各歩の値は [`implicit_newton.csv`](../../../data/solvers/implicit_newton.csv) です。

```bash
python3 src/Python/figures/fig_solvers.py
python3 -m unittest tests/test_solver_experiments.py
```

1 本目は `data/solvers/` を作り直します。2 本目は、この節の数値がコードの出力と一致することを確かめます。実行したのは手元の Python だけで、OpenModelica は今回回していません。

## よくある誤り

- 「陰解法は精度も高い」: 安定と精度は別です。上の `z=-10` の行のように、安定でも倍率が厳密解からずれます。陰 Euler の次数は 1 のままです。
- 「陰解法は方程式を解かなくてよい」: 逆です。1 歩ごとに方程式を解きます。反復が収束しなければ、その歩は失敗として刻みを縮めるなどの処理が要ります（処理の中身は [L2-5](l2-5-implicit-newton.md)）。
- 「陽解法は古く、使われない」: SciPy の助言でも、剛くない問題の最初の選択は陽的な RK45 です [309]。
- 陰 Euler の式で、右辺の `x_next` を前の値で置き換えて計算する: それは陽 Euler です。値が合わなければ、更新式の右辺に `x_next` が残っているかを見ます。

## もっと深く

- 動かして学ぶ: `src/marimo/dd_solver_explicit_implicit.py`（[開き方](../../../src/marimo/README.md)）
- 次数の測り方: [L1-4 次数と精度](l1-4-order-accuracy.md)
- 剛さと刻みの関係: [L1-5 剛性とは](l1-5-stiffness.md)
- 安定領域の厳密な言い方: [L2-3 安定領域と A 安定・L 安定](l2-3-stability-regions.md)（「刻みによらず安定」が A 安定）
- [L2-5 陰解法の中身: Newton・Jacobian・線形ソルバー](l2-5-implicit-newton.md)

## 出典

- 確認日: 2026-12-16。Python 3.14.7 で実行（手元）。
- [309] [SciPy: solve_ivp の実装（`scipy/integrate/_ivp/ivp.py`、main）](https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/ivp.py)（確認日 2026-12-16。`method` の説明: 陽的 RK は剛くない問題に、陰的 Radau・BDF は剛い問題に。迷ったら RK45 を試し、異様に反復が多い・発散・失敗なら Radau か BDF。本文を取得）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-16。`-s` の説明に「dassl (default) - BDF method - implicit (dense solver), variable step size control, adaptive order 1-5, event location」。本文を取得）。
- [311] [netlib: `ddassl.f`](https://www.netlib.org/ode/ddassl.f)（確認日 2026-12-16。冒頭の説明「DDASSL uses the backward differentiation formulas of orders one through five」。ファイルを取得して該当行を読んだ）。
- [47] [Simulation（OpenModelica 利用者の手引き、latest）](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html)（05 章の出典。確認日 2026-12-03。latest の既定が `auto`、DASSL が非推奨であること。05 章は本文を取得と記録）。
- 手元の omc 1.27.2 の既定（dassl、許容誤差 1e-6）は [`doc/research/omc-behaviour-2026-12-10.md`](../../../doc/research/omc-behaviour-2026-12-10.md) と 05 章の制約の記録（2026-12-10）。
- 【未確認】DASSL の原版と OpenModelica が呼ぶ DDASKR（根探索つきの後継）の違いのうち、README に書かれていない詳細（書かれた範囲は L3-3）。ライセンス。教科書（Hairer・Wanner ほか）の本文は読んでいない。
