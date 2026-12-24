# L1-9 初期化（整合初期値）

- 段: L1（もう少し詳しく）
- 前提: [L1-2 Modelica のモデルとソルバーの受け取る形](l1-2-model-to-solver.md)、[L1-7 DAE とイベントの入口](l1-7-dae-events.md)。微分の初歩と、1 変数の Newton 法
- 読む時間: 約 25 分
- ここで分かること:
  - 初期化が、状態・導関数・代数変数を未知数にした代数方程式を解く問題で、式の数と未知数の数をそろえる必要があること
  - `start`・`fixed`・`initial equation` の意味と、OpenModelica が足りない・多すぎる初期条件にどう反応したか（実行した結果）
  - DAE の整合な初期値の求め方と、整合でない初期値が最初の 1 歩に残す誤差
  - 非線形の初期化で素の Newton 法が失敗する理由と、減衰・ホモトピーの働き

## 初期化は 1 つの方程式を解く問題

ODE なら、状態の初期値を与えれば足ります（[05 章](../../chapters/05-numerics.md)）。Modelica は、定常状態から始める、出力が決まった値から始める、のような条件も書けます。そこで、シミュレーションの前に初期化という計算が入ります。Modelica 仕様は、初期化の間、導関数 `der` と `pre` の変数も未知の代数変数として扱うと書きます [316]。

状態が `n` 個、出力が `m` 個の ODE の初期化では、未知数は状態・導関数・出力で `2n + m` 個です。動的な方程式は `n + m` 個なので、初期条件として `n` 個の式が要ります [316]。次の表は、仕様の例と、同じ数え方の例です。

| モデル | 状態 n | 出力 m | 未知数 2n+m | 動的な式 n+m | 要る初期条件 n |
| --- | --- | --- | --- | --- | --- |
| 定常状態の制御器（仕様 8.6 の例） | 1 | 0 | 2 | 1 | 1 |
| 2 状態と 1 出力（仕様 8.6.1 の例） | 2 | 1 | 5 | 3 | 2 |
| 3 状態と 2 出力 | 3 | 2 | 8 | 5 | 3 |

DAE では、高 index のために状態の数が `n` より減るので、足す式は高々 `n` 個です [316]。

## start・fixed・initial equation

初期条件の書き方は 3 つです [316]。

- `initial equation` の節に、時刻 0 だけの代数方程式を書く。定常状態なら `der(y) = 0`。
- `fixed = true` の変数の `start` が、`y = start` の式になる。`fixed` の既定は、`parameter` で `true`、ほかは `false`。
- `fixed = false` の変数の `start` は、反復で解くときの初期推定の値にとどまる。

仕様は、ツールが初期条件を自動で足したり減らしたりしてよいと書きます。固定されていない `start` を固定として扱ってよく、整合する初期条件を取り除いてよい、ただし診断を出す、という条件です [316]。反復が失敗したら、推定値が足りずに既定値で済ませた変数を報告することを、仕様は勧めています [316]。

## OpenModelica で確かめる

OpenModelica 1.27.2 で、1 状態や 2 状態の小さなモデルを build し、実行しました（手元）。

| モデル | build の警告 | 初期化 | 時刻 0 の値 |
| --- | --- | --- | --- |
| `Steady` | なし | 成功 | y=0.5、der(y)=0 |
| `NoInit` | 初期条件が足りない | 成功 | y=3、der(y)=-5 |
| `Over` | 初期条件が多すぎる、コンパイル時に整合を判定できない | 失敗（矛盾） | 結果なし |
| `Over` の `start` を 0.5 に（`OverConsistent`。1.28.0-dev.beta.2 で実行） | 初期条件が多すぎる | 成功 | y=0.5 |
| `Under` | 初期条件が足りない | 成功 | a=1、b=1、der(a)=0、der(b)=-2 |
| `Dae` | なし | 成功 | x=1、der(x)=-1、z=0 |
| `Heater`（開始値 3 通り、`-nls` 4 通り） | なし | 12／12 通りが成功 | T=4.98904 |

`NoInit` は初期条件がなく、警告のうえで `start` の 3 が採用されました（`der(y)` は -5 で定常ではない）。`Over` は、`fixed = true` の `start` と `der(y) = 0` が両立せず、実行体が矛盾を報告して結果を出しませんでした。`Dae` は、`z` の `start` が 0.5 でも、時刻 0 の値は `x + z = 1` を満たす 0 でした。

## DAE の整合な初期値

05 章の DAE `x' = -x + z`、`0 = x + z - 1` で、`x(0) = 1` とします。`z` は代数方程式から `0` と決まり、`x'` は `-1` です。決まり方は、`x` を与えて `z` を解き、そのあと `x'` を出す順です。SUNDIALS の IDA の `IDACalcIC` は、semi-explicit な index 1 の系で、微分成分 `y_d` を与えると代数成分 `y_a` と `ẏ_d` を Newton 反復で計算します。それ以外の系では、整合な値を自分で渡すことになり、失敗の危険があります [360]、[780]。

整合でない `z0` を渡すと、最初の 1 歩に何が残るでしょうか。陽的 Euler は `z0` をそのまま使い、後退 Euler は新しい点の代数方程式を解き直すので、`z0` を使いません。

| h s | z0 | 陽的 Euler の x | 後退 Euler の x | 厳密 x | 陽的の誤差 | 後退の誤差 |
| --- | --- | --- | --- | --- | --- | --- |
| 0.1 | 0 | 0.9 | 0.9167 | 0.9094 | 0.00937 | 0.0073 |
| 0.1 | 0.5 | 0.95 | 0.9167 | 0.9094 | 0.0406 | 0.0073 |
| 0.1 | 1 | 1 | 0.9167 | 0.9094 | 0.0906 | 0.0073 |
| 0.01 | 0 | 0.99 | 0.9902 | 0.9901 | 9.93e-5 | 9.67e-5 |
| 0.01 | 0.5 | 0.995 | 0.9902 | 0.9901 | 0.0049 | 9.67e-5 |
| 0.01 | 1 | 1 | 0.9902 | 0.9901 | 0.0099 | 9.67e-5 |

`z0 = 1` で刻みが 0.01 s のとき、陽的 Euler の誤差は 0.0099 で、整合な `z0 = 0` の 9.93e-5 の約 100 倍です。整合な `z0` の場合との差は `h*(z0 - z)` で、`z0` のずれに比例し、刻みには 1 次でしか縮みません（整合な場合の誤差は 2 次で縮みます）。後退 Euler の誤差は `z0` に依りません。ただし、これは 1 歩だけの話です。DASSL や IDA のように導関数も予測に使う方法は、整合でない `ẏ` に敏感で、index 3 の振り子で乗数が壊れる例は [L2-6](l2-6-dae-math.md) にあります。

## 非線形の初期化が失敗する

非線形の初期化は、Newton 法で解きます。例は、飽和する暖房のある部屋の定常状態です。

```text
0 = -K*(T - T_env) + Q*tanh(G*(T_set - T)),   K=1, T_env=0, Q=10, G=50, T_set=5
```

右辺は `T` の単調減少で、根は 1 つ（T = 4.98904）です。`tanh` の平らな部分では、傾きがほぼ `-K` なので、Newton の 1 歩が「残差の分」だけ動きます。`T = 0` では残差が 10 で、10 に飛び、10 では残差が -20 なので -10 に飛び、-10 では 20 で 10 に戻る、というふうに往復します。

| 開始値 | 素の Newton | 減衰つき | ホモトピー 10 歩 | ホモトピー 30 歩 |
| --- | --- | --- | --- | --- |
| -30 | 収束せず | 7 回 | 50 回 | 115 回 |
| -10 | 収束せず | 6 回 | 49 回 | 114 回 |
| 0 | 収束せず | 5 回 | 49 回 | 114 回 |
| 5 | 4 回 | 4 回 | 48 回 | 113 回 |
| 10 | 収束せず | 6 回 | 49 回 | 114 回 |
| 30 | 収束せず | 7 回 | 50 回 | 115 回 |
| 収束した開始値（13 個中） | 1 | 13 | 13 | 13 |

開始値は -30 から 30 まで 5 刻みの 13 個です。素の Newton は、根のすぐ近くの 5 だけで収束しました。減衰つきは、歩を半分にしながら `|残差|` が減る長さまで縮めます。13 個すべてが 10 回以内で収束しました。ホモトピーは、利得 `G` を 0.1 から 50 まで等比で 10 歩・30 歩に分け、前の解から次を解きます。仕様の `homotopy(actual, simplified)` は、解く途中で `λ*actual + (1-λ)*simplified`（`λ` は 0 から 1）を返してよい演算子です [782]。ホモトピーも 13 個すべてで収束しましたが、反復は 48〜115 回で、10 歩のときで減衰つきの 4.9〜12 倍かかりました。減衰つきより得になる問題は作っていません。

OpenModelica では、`-iim`（初期化の方法。既定 `symbolic`）、`-ils`（ホモトピーの歩数。既定 3）、`-nls=homotopy`（減衰 Newton が失敗したら不動点法と Newton のホモトピーを試す）があります [310]。コンパイル時の `--homotopyApproach` の既定は `equidistantGlobal` です [322]。上の `Heater` は、`-nls=newton`（試作の実装）でも、開始値が -30 や 30 でも、12 通りすべて「ホモトピーなしで」初期化できました。ログ（`LOG_NLS`）では、omc の Newton は減衰つき（歩を縮める）です。既定の `mixed` は、開始値 0 で Newton が 101 回で収束せず、Hybrd に切り替えて解きました。-30 と 30 は Newton のままで 11 回と 33 回です。上の素の Newton とは別物で、結果はこの 1 問です（`omc_init_nls.csv`）。

## 数値例（この教材で実行したもの）

表の 1 つ目から 3 つ目（数え方・DAE の最初の 1 歩・開始値）は、Python の標準ライブラリだけの実験です（手元で実行、Python 3.14.7）。実装は [`init_cons.py`](../../../src/Python/solvers/init_cons.py)、結果は [`init_basin.csv`](../../../data/solver-extra-a/init_basin.csv)、[`init_first_step.csv`](../../../data/solver-extra-a/init_first_step.csv) です。OpenModelica の表は、1.27.2 で実行した結果（手元、CI ではない）で、モデルは [`InitExperiments.mo`](../../../src/Modelica/solver-experiments/InitExperiments.mo)、結果は [`omc_init.csv`](../../../data/solver-extra-a/omc_init.csv)、非線形系のログは [`omc_init_nls.csv`](../../../data/solver-extra-a/omc_init_nls.csv)、再実行は `refresh_solver_extra_a.py` です。

```bash
python3 src/Python/figures/fig_solver_extra_a.py
python3 -m unittest tests/test_solver_extra_a.py
python3 src/Modelica/solver-experiments/refresh_solver_extra_a.py   # omc が要る。試験は呼ばない
```

## よくある誤り

- 「`start` を書けば初期値になる」: `fixed = false` の `start` は初期推定で、値が採用される保証ではありません。確認: `fixed = true` を書くか、`initial equation` を書く。
- 「初期条件は多いほど安全」: 多くても食い違わなければ実行されますが、食い違うと初期化が失敗します（`Over`）。確認: 未知数の数 `2n + m` と式の数を数え、食い違いを見る。
- 「整合でない初期値は、ソルバーが直す」: 直すのは IDA の `IDACalcIC` のような専用の機能だけで、対象も限られます [360]。
- 「初期化が収束しないのは、モデルが悪いから」: 開始値が悪いだけのことがあります。確認: 開始値を変える、減衰やホモトピーのある設定にする。

## もっと深く

- 前のページ: [L1-8 ソルバーの選び方（早見）](l1-8-choosing.md)
- [L2-6 DAE の数学](l2-6-dae-math.md)（index と整合な初期値）、[L2-5 陰解法の中身](l2-5-implicit-newton.md)（Newton 法）
- ツール別: [L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)
- `-lv=LOG_INIT` ほかのログの詳しい読み方と、`-iim=none` の動作は、まだ扱っていません。

## 出典

- 確認日: 2026-12-17。Python 3.14.7 と OpenModelica 1.27.2 で実行（手元）。
- 本文の監査（S201、2026-12-24）: `OverConsistent` の行は `data/deep-dive-bodies-2026-12-s1/` の `omc_over.csv`（手元の omc 1.28.0-dev.beta.2。教材と CI の 1.27.2 ではなく、版によらない原則だけを根拠にした）。
- 原因の切り分け（S194、2026-12-23）: 手元の再計算と omc 1.28.0-dev.beta.2 の実行。結果の表・条件・棄却した説明は `data/open-causes-2026-12b/`（README.md）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-17。`-iim`・`-ils`・`-nls` の説明。本文を取得）。
- [316] [Modelica 仕様 3.6: Chapter 8 Equations](https://specification.modelica.org/maint/3.6/equations.html)（確認日 2026-12-17。8.6 の初期化、`fixed` の既定、8.6.1 の式の数。本文を取得）。
- [322] [OpenModelica 利用者の手引き 1.27: Compiler Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omchelptext.html)（確認日 2026-12-17。`--homotopyApproach` の既定。本文を取得）。
- [360] [SUNDIALS v7.9.0: IDA Mathematics Considered（`Mathematics.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Mathematics.rst)（確認日 2026-12-17。整合な初期条件の計算の対象と方法。本文を取得）。
- [780] [SUNDIALS v7.9.0: IDA Usage（`Usage/index.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Usage/index.rst)（確認日 2026-12-17。`IDACalcIC` の 2 つの方式。本文を取得）。
- [782] [Modelica 仕様 3.6: Operators and Expressions](https://specification.modelica.org/maint/3.6/operators-and-expressions.html)（確認日 2026-12-17。`homotopy` 演算子。本文を取得）。
- 【未確認】omc 1.27.2 での `Heater` 以外の非線形の初期化。1.28.0-dev.beta.2 では 3 モデル・8 開始値・5 つの `-nls` の 120 通りで 119 通りが成功（`-nls=newton` が `Jacobian` の零の開始値だけ失敗。omc 1.28.0-dev.beta.2）。omc の Newton の減衰の細部（ログの `lambda` の更新則。ソースは読んでいない）。Pantelides の算法と整合な初期値の関係（[L2-6](l2-6-dae-math.md)）。
