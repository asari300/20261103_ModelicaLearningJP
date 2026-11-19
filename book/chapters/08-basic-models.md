# RC・ばね質点・熱容量を比べる

## 目標と前提
50分。03〜05章を踏まえて三つの物理系の状態、保存則、初期値を読み解きます。モデル例は[package.mo](../../src/Modelica/ModelicaLearningJP/package.mo)です。

## RC回路
`C*der(v)=(V-v)/R` でCはF、RはΩ、vとVはVです。初期電圧0 V、R=C=1、V=1 Vなら `1-exp(-t)` に従います。

## ばね質点
`der(x)=v`、`m*der(v)=-k*x-d*v`。質量m [kg]、変位x [m]、速度v [m/s]、ばね定数k [N/m]、減衰d [N s/m]です。減衰により機械エネルギーは減ります。

## 集中熱容量
`C*der(T)=G*(TOut-T)`。C [J/K]、G [W/K]、TとTOut [K]です。外気と温度差があれば熱が流れ、一定外気なら温度は外気へ近づきます。

```mermaid
flowchart LR
  E[電気: 電圧] --> D[蓄積と散逸]
  M[機械: 位置と速度] --> D
  H[熱: 温度] --> D
```

蓄積と散逸という共通の観点を示しますが、各物理量の単位や状態の数は同じではありません。

## 初期条件と比較
RCの電圧0 V、ばね変位1 mと速度0 m/s、熱容量の温度283.15 Kが初期値です。予測に初期値を入れると、グラフの出発点を先に決められます。

## 実行
`python3 src/Python/examples/basics.py` でRC数値解と解析解を比較します。[Python実装](../../src/Python/examples/basics.py)は標準ライブラリのみです。CSV列は時刻、数値解、解析解です。

## 期待結果と限界
t=0で0 V、5秒で約0.993 V、RC最大誤差約0.00371 Vです。ばねと熱も `python3 -c 'from examples.python.basics import compare_spring_and_heat; print(compare_spring_and_heat())'` で独立したEuler法と解析解を比較できます。ただしこのPythonは独立のEuler法で、Modelicaの数値出力は得られません。Modelica例の実行はCIの `openmodelica` ジョブ（S012）で確かめ、部品版と式版の最大差などの結果は下の「三系の解析解・エネルギー収支」に書いています。

## エラーと演習
単位が合わない場合は各項をSI単位で書き直します。[演習08](../exercises/08.md)で熱の時定数を求めます。

## 版と出典
確認日 2026-11-05 UTC。Python 3.12.3でRC比較を実行、ModelicaはCI（OpenModelica 1.27.2、2026-11-08、S012）で実行済み。[1] [Modelica Language Specification 3.6](https://specification.modelica.org/maint/3.6/)。

### 三系の解析解・エネルギー収支
ばねの固有角振動数を `w=sqrt(1-0.05^2)` [rad/s] とすると、初期x=1 m、v=0の解は `x=exp(-0.05*t)*(cos(w*t)+0.05/w*sin(w*t))` [m]。熱は `T=293.15-10*exp(-t/100)` [K]。`python3 -c 'from examples.python.basics import compare_spring_and_heat; print(compare_spring_and_heat())'` の既定刻み0.002 sでは最大差はそれぞれ約0.00742 m、0.0000368 K（各区間20 s、600 s）でした。

ばねのエネルギー `E=(m*v^2+k*x^2)/2` [J] は `dE/dt=-d*v^2` [W]。熱は `C*(T-T0)=∫G*(TOut-T)dt` [J]。`python3 -c 'from examples.python.basics import energy_balance_errors; print(energy_balance_errors(0.002))'` は20秒区間の積分収支残差を出します。実行済Pythonではばね約0.00876 J、熱約2.56e-9 J。Euler法の離散化誤差でばね収支は厳密ゼロではなく、熱の小さな残差は同じ離散更新を両辺で使うため独立な正しさの証明ではありません。

MSL部品版の `capacitor.v`、`mass.s`、`capacity.T` を式版 `v`、`x`、`T` と同時刻・同初期値で比較する手順は[check.mos](../../src/Modelica/ModelicaLearningJP/check.mos)を実行後、結果を可視化して行います。スクリプト自体は比較判定を行いませんが、CIの `src/Modelica/verify_results.py`（S012）が同じ時刻・初期値で比べ、部品版と式版の最大差はRC 0、ばね 6.11e-16、熱 3.99e-4 Kでした。
