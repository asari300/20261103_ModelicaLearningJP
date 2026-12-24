# L3-3 OpenModelica の前進感度

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-2 感度解析の入口](l1-2-sensitivity.md)、[L3-1 OpenModelica の `-override` 掃引](l3-1-omc-override-sweep.md)、[33 検証・推定・感度・不確かさ](../../chapters/33-validation.md)の感度（閉形式）
- 読む時間: 約 25 分
- ここで分かること:
  - 手引きが書く前進感度の手順（ビルドの旗 `--calculateSensitivities`、実行の旗 `-s=ida -idaSensitivity`、結果の `$Sensitivities`）を、1.27.2 で動かした結果
  - IDA の感度と、`-override` を 2 回使う中心差分の感度を、33 章の閉形式と比べた数字（許容誤差と刻みの関係）
  - 動かなかった組み合わせ（`dassl`、ビルドの旗なし、csv 形式）と、感度が付くパラメータの範囲

## 手引きが書く手順（公式の記述）

1.27 の手引きは、パラメータの感度を、SUNDIALS の IDA による前進感度で求めると書きます [500]。コンパイラの旗 `--calculateSensitivities` を付けて、`simulate(モデル, method="ida", simflags="-idaSensitivity")` で動かすと、結果ファイルの `$Sensitivities` に、最上位の Real 型パラメータすべての、すべての状態への感度が入ります。旗の説明にも、モデルを `--calculateSensitivities` でコンパイルしたときだけ `-idaSensitivity` が効くとあります [310]。

旧い文書 [331]（2019 年で更新が止まったリポジトリ。API で確認）は、感度の機能に「very short preliminary」の注記を付けていました。1.27.2 の手引きの感度の節に、その注記はありません。注記が残るのは Optimica の節です [501]。latest（開発版）の同じ節 [505] も、手順は同じでした。以下は 1.27.2 の手引き [500] に従います。

## 実験: 33 章の 1R1C

[`Room1R1C`](../../../src/Modelica/optimization-experiments/OptimizationExperiments.mo) は、33 章の `C·dT/dt = G(Tout − T) + Q`（`C = 1e6`、`G = 100`、`Tout = 5`、`Q = 1500`、`T(0) = 5`）です。`t = 10000 s`（`t = tau`）の `T` の、`G`・`C` への感度を求めます。閉形式は 33 章と L1-2 にあり、規格化した `S_G = G·dT/dG = -3.963617 K`、`S_C = C·dT/dC = -5.518192 K` です。omc の `$Sensitivities` は規格化していない微分なので、`G` や `C` を掛けて比べます。

手順は 3 つです。`--calculateSensitivities` を付けてビルドする。実行体を `-s=ida -idaSensitivity` で動かす。結果の mat ファイルから `$Sensitivities.G.T` などを読む。mat は MAT v4 形式で、標準ライブラリの `struct` だけで読めます（読み方は [`refresh_optimization_om.py`](../../../src/Modelica/optimization-experiments/refresh_optimization_om.py)）。実行した（手元、omc 1.27.2、2026-12-16）。

IDA の感度と閉形式の相対誤差を、積分の許容誤差ごとに並べます（`-tolerance`）。

| 許容誤差 | S_G（K） | 相対誤差 | S_C（K） | 相対誤差 |
| --- | --- | --- | --- | --- |
| 1e-6 | -3.963537 | 2.02e-05 | -5.518287 | 1.72e-05 |
| 1e-8 | -3.963618 | 2.47e-07 | -5.518194 | 5.03e-07 |
| 1e-10 | -3.963617 | 3.32e-09 | -5.518175 | 2.95e-06 |

既定の 1e-6 では、相対誤差は 2e-5 の桁です。許容誤差を 1e-10 にすると、`G` は 3.3e-9 まで下がります。`C` は 1e-8 の 5.0e-7 のほうが、1e-10 の 2.95e-6 より小さく、許容誤差を厳しくしても単調には良くなりませんでした。原因は切り分けていません。1.27.2 の `ida_solver.c` は、感度を誤差の判定に入れ（`IDASetSensErrCon` を TRUE、許容誤差は状態と同じ値）、感度の残差を差分商で作ります（564〜576 行 [857]）。感度の誤差が、状態の許容誤差と同じ桁で決まるとは限らない、という結果です。

## 差分による感度（`-override` を 2 回）

同じ値を、L1-2 の中心差分で出します。`G(1+h)` と `G(1−h)` で、`-override` を 2 回使って `T(10000)` を 2 回求めます（[L3-1](l3-1-omc-override-sweep.md)）。再コンパイルは要りません。ソルバーは `-s=ida` で、感度の計算と同じにしました。閉形式との相対誤差です。

| h | G（許容誤差 1e-6） | G（1e-10） | C（1e-6） | C（1e-10） |
| --- | --- | --- | --- | --- |
| 0.1 | 7.26e-04 | 7.19e-04 | 1.65e-03 | 1.65e-03 |
| 0.01 | 1.73e-04 | 7.23e-06 | 2.27e-05 | 1.67e-05 |
| 0.001 | 1.08e-05 | 1.01e-07 | 6.22e-06 | 1.66e-07 |
| 0.0001 | 1.09e-05 | 1.28e-09 | 6.05e-06 | 1.47e-09 |
| 1e-05 | 1.09e-05 | 5.35e-10 | 6.05e-06 | 1.07e-10 |
| 1e-06 | 1.08e-05 | 1.27e-09 | 6.05e-06 | 5.09e-10 |
| 1e-08 | 1.07e-05 | 5.52e-08 | 6.42e-06 | 3.67e-08 |

![相対の刻みと中心差分の誤差（両対数）。許容誤差 1e-6 では刻みを小さくしても 1e-5 付近で下げ止まり、1e-10 では h = 1e-5 付近で最小になって、小さくするとまた悪くなる](../../../data/optimization-om/fd_error_vs_step.svg)

L1-2 は、閉形式の関数に差分を当てて、最良の刻みを 3.2e-06、そのときの誤差を 2.2e-12 としました。omc の数値解に当てると、結果が変わります。

- 許容誤差が 1e-6 のとき、誤差は `h` が 1e-3 以下で 1e-5 の桁に下げ止まり、`h` を小さくしても下がりません（`G` で 1.1e-5、`C` で 6e-6 の桁）。積分の誤差が差分に乗っています。IDA の感度の誤差（2.0e-5、1.7e-5）と同じ桁です。
- 許容誤差が 1e-10 のとき、最良は `h = 1e-5` で、誤差は `G` が約 5e-10、`C` が約 1e-10 でした。`h` を 1e-8 にすると、`G` は 5.5e-8 に悪化します。
- 実務の指針: 下げ止まりの床は積分の許容誤差で決まるので、許容誤差を先に締めます。`h` を小さくしすぎると丸めで悪化します（1e-10 の `G` の 1e-8 は、見積もり 8e-8）。

回数は、差分が、パラメータ 1 つにつき 2 回の実行です。IDA の感度は、1 回の実行で `G`・`C`・`Q`・`TOut` の 4 つがそろいます。実行の時間の差は測っていません。

## 動かなかった組み合わせ

表は、実行して確かめた結果です。

| 指定 | 結果 |
| --- | --- |
| `-s=dassl -idaSensitivity` | 動いた。結果には `$Sensitivities` の変数があるが、値はすべて 0 |
| `-s=ida`（`-idaSensitivity` なし） | 動いた。結果に `$Sensitivities` の変数はない |
| `-s=ida -idaSensitivity -outputFormat=csv` | 動いた。csv の列は 3 個（`time`・`T`・`der(T)`）で、感度の列は 0 個 |
| `--calculateSensitivities` なしでビルドして `-s=ida -idaSensitivity` | 止まった（終了コード 255）。`IDASensInit: One of the function inputs is illegal` と出て、結果ファイルは時間変化の表を持たない不完全なものになる |
| 手引きの Lotka-Volterra（パラメータ `mu1`・`mu2`・`lambda1`・`lambda2`、状態 `x`・`y`） | 動いた。感度の変数は 8 個（4 パラメータ × 2 状態）で、8 個が 0 でない値 |
| `OverrideProbe`（`a`・`b = 3a`・`e`・`g = 2e`・`f`・`n`・`useA`）で感度が付いたパラメータ | `a`、`g` だけ |

- `-s=dassl` に `-idaSensitivity` を付けると、エラーなしで走り、`$Sensitivities` の変数も作られますが、値はすべて 0 です。感度を使うときは `-s=ida` を忘れないでください。
- `--calculateSensitivities` なしでビルドすると、実行体が止まり、結果ファイルも使えません。
- 感度が付くパラメータは、`a` と `g` だけでした。従属する `b = 3a` は、`a` の感度の中に入ります（`y_b` の `a` への感度は 3）。`e`（`Evaluate`）、`f`（`final`）、`n`（Integer）、`useA`（Boolean）にも付きませんでした。[L3-1](l3-1-omc-override-sweep.md) で `-override` を受け付けたのも `a` と `g` だけで、同じ区切りです。ただし omc 1.28.0-dev.beta.2 では `g` の感度の値はすべて 0 で、1.27.2 は【未確認】です。
- csv 形式の結果には、感度が出ません。mat 形式にしてください。

手引きの Lotka-Volterra は、そのまま動きました。階層のあるモデルでどこまで動くかは、実行していません。

## 数値例（この教材で実行したもの）

実行した（手元、omc 1.27.2、MSL 4.1.0、2026-12-16）。結果は [`sens_ida.csv`](../../../data/optimization-om/sens_ida.csv)、[`sens_fd.csv`](../../../data/optimization-om/sens_fd.csv)、[`sens_traps.csv`](../../../data/optimization-om/sens_traps.csv) です。

```bash
python3 src/Modelica/optimization-experiments/refresh_optimization_om.py
python3 src/Python/figures/fig_optimization_om.py
python3 -m unittest tests/test_optimization_om_results.py
```

試験は omc を呼ばず、CSV で、IDA の感度が閉形式と一致すること（許容誤差 1e-10 で 1e-8 以内）、`dassl` の感度が 0 であること、差分の誤差が許容誤差の桁で下げ止まることを確かめます。

## よくある誤り

- `-s=dassl` に感度の旗を付けて、感度が 0 なので効かないパラメータだと読む: 確認: `-s=ida` にして、値が 0 でないこと
- 規格化していない感度を、単位の違うパラメータ同士で比べる: 確認: `p·dT/dp` にそろえる
- 刻みを小さくすれば差分の誤差も下がり続けると考える: 床は積分の許容誤差で決まる。確認: 刻みを変えて、誤差が下げ止まる位置を見る
- 感度の変数を csv 形式の結果に探す: 確認: mat 形式にする

## もっと深く

- 前のページ: [L1-2 感度解析の入口](l1-2-sensitivity.md)（差分の刻みと閉形式）
- 関連: [L3-1](l3-1-omc-override-sweep.md)（`-override` の限界）、[L3-4](l3-4-omc-optimize.md)（動的最適化）
- 次の段: [L2-3 前進感度と随伴法](l2-3-adjoint.md)
- [L3-5](l3-5-om-tools.md)（OMSens も紹介します）
- ソルバーの資料: [OpenModelica のソルバー](../solvers/l3-1-openmodelica-solvers.md)（`-s=ida`）
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-16。omc 1.27.2、MSL 4.1.0、Python 3.14.7 で実行（手元）。
- [500] [OpenModelica 利用者の手引き 1.27: Parameter Sensitivities](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/parametersensitivity.html)（確認日 2026-12-16。`--calculateSensitivities`、`-idaSensitivity`、`$Sensitivities`、最上位の Real 型パラメータ。「v1.27.2 documentation」と題す。本文を取得）。
- [501] [OpenModelica 利用者の手引き 1.27: Optimization](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/optimization.html)（確認日 2026-12-16。Optimica の節の「very short preliminary」の注記。本文を取得）。
- [857] [OpenModelica v1.27.2 `ida_solver.c`（GitHub）](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/ida_solver.c)（確認日 2026-12-23。564〜576 行: `IDASensInit`（同時）、`IDASetSensDQMethod`（中心でなく前進の差分商）、`IDASensEEtolerances`、`IDASetSensErrCon(TRUE)`。関係する部分だけ読んだ）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-16。`-idaSensitivity` の説明。本文を取得）。
- [505] [OpenModelica 利用者の手引き（latest）: Parameter Sensitivities](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/parametersensitivity.html)（確認日 2026-12-16。v2.0.0-dev の開発版。1.27 との差は、例の最後に図を描く命令が足してあるだけ。本文を取得して diff）。
- [331] [OpenModelica User's Guide: Parameter Sensitivities（`parametersensitivity.rst`、OpenModelica-doc）](https://raw.githubusercontent.com/OpenModelica/OpenModelica-doc/master/UsersGuide/source/parametersensitivity.rst)（確認日 2026-12-16。旧い文書。リポジトリは archive 済みで最後の push は 2019-06-17。API で確認）。
- 【未確認】`C` の感度の誤差が許容誤差と単調でない原因（誤差の判定に感度が入ることは `ida_solver.c` で確かめた、2026-12-23）。階層のあるモデル・イベントのあるモデルでの感度。随伴法の有無。
