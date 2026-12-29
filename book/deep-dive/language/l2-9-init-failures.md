# L2-9 初期化の失敗を読む

- 段: L2（規則と、壊れ方・直し方）
- 前提: [ソルバー L1-9](../solvers/l1-9-initialization.md)の `start`・`fixed`・`initial equation` と、初期化の式の数 `2n + m`。[L1-5](l1-5-read-diagnostics.md)の診断の読み方
- 読む時間: 約 30 分
- ここで分かること:
  - 初期条件の数（与えた条件 − 状態の数）の符号と、omc の警告の語（`not fully specified`・`over specified`・`inconsistent`）から、足りない・冗長・矛盾を見分ける方法
  - `start` が使われる場合と使われない場合。`fixed = true` を代数変数に付けた誤り。非線形の初期の式で `start` が解を選ぶことと、解が無いときの失敗
  - 初期化が失敗したログを読む順序と、足す条件の選び方

## 初期条件は数えられる

初期化は、`der` も未知数にした代数方程式を解く問題です。状態が n 個の ODE は、未知数が 2n + m 個、動的な式が n + m 個なので、初期条件が n 個要ります [316]。理論は L1-9 にあるので、ここでは数え方だけを決めます。**与えた条件の数は、`fixed = true` を付けた連続の変数の数と、`initial equation` の式の数の和**です。仕様は、`fixed = true` の `start` が `v = start` という式になり、`fixed = false` の `start` は反復の初期推定にとどまる、と書きます [316]。与えた条件から状態の数を引いた差が負なら足りず、正なら多すぎます。小さな熱のモデルで、差を作り分けました。

| 例 | 差 | 診断（1.28.0-dev.beta.2） | 結果 |
| --- | --- | --- | --- |
| `InitFew` | -1 | `not fully specified` | 出る。`TW` は `start` の 8 |
| `InitFew`（`TW(fixed=true)`） | 0 | なし | 出る。値は同じ |
| `InitOver` | +1 | `over specified`・`inconsistent` | 出ない |
| `InitOver`（`T(start=10)`） | +1 | `over specified` | 出る。T は 10 のまま |
| `InitOver`（`T(fixed=false)`） | 0 | なし | 出る。T は 10 のまま |
| `InitAlg` | +1 | `over specified`・`inconsistent` | 出ない |
| `InitAlg`（`Qh(fixed=false)`） | 0 | なし | 出る。`Qh` の最初の行は 2000 |
| `InitStart` | 0 | なし | 出る。T の最初の行は 0 |
| `InitStart`（`T(fixed=true)`） | +1 | `over specified`・`inconsistent` | 出ない |
| `InitNonlin` | 0 | なし | 出る。T は 299.3147 |
| `InitNonlin`（`Q=-1000`） | 0 | 診断は空。実行で `non-linear system` の失敗 | 出ない |

検査（`checkModel`）はどの例も通り、式と変数の数も合います。初期条件は数えないからです。差を言うのは翻訳の警告です。

## 足りない: start が使われる

`InitFew` は室 `TA` と壁 `TW` の 2 状態で、`TA` だけに `fixed = true` を付けました（差は -1）。警告は `The initial conditions are not fully specified.` の 1 行で、変数名がありません。結果は出て、`TW` の最初の行は `start` の 8 でした。`-d=initialization` を付けると、`Assuming fixed start value for the following 1 variables:` に `TW` が挙がります。仕様は、固定されていない `start` を、診断を出して固定として扱ってよいとします [316]。意図した値なら `fixed = true` を足します。値は変わらず、警告が消え、意図がモデルに残ります。意図が別なら `start` を直します。

## 多い: 冗長と矛盾

`InitOver` は `T(start = 0, fixed = true)` に `initial equation der(T) = 0` を足しました（差は +1）。定常の式は T = 10 を求めるので、2 つは食い違います。翻訳は `The initial conditions are over specified.` と言い、実行の `LOG_INIT` が `The initialization problem is inconsistent due to the following equation: 0 != -10 = $START.T - T` と言って、結果は出ません。-10 は、`start` の 0 と、定常から決まる T = 10 の差です。`start = 10` に直すと、`over specified` の警告は残りますが、結果は出て、T は 10 のまま動きません。多すぎても矛盾しなければ走るので、冗長か矛盾かは `inconsistent` の行で見分けます。直し方は片方を外すことです。定常から始めたいなら `fixed = false` にします。警告は消え、T の最初の行は 10 でした。

## 非線形の初期の式: start が解を選ぶ

`InitNonlin` は、放射と対流で熱を失う室です。`initial equation der(T) = 0` は T の 4 次式 f(T) = 0 で、実数の解が 2 つあります（299.3147 K と -324.9332 K）。`start = 300` は 299.3147、`start = -300` は -324.9332 でした。負の温度は物理になりません。`start` は、解を選ぶ道具です。ヒーターを -1000 W に変えると、f の最大値が -107.3 で、実数の解がありません。診断は空で、実行が `Solving non-linear system 3 failed at time=0.` と `simulation terminated by an assertion at initialization` で止まります。`-lv=LOG_NLS` を付けると、反復が 4418 回で `Solution status: FAILED`、最後の T は -107.7（f が最大になる所の近く）でした。解が無いので、`start` を変えても直りません。式（物理）を直します。

## 代数変数に fixed = true を付けた

`InitAlg` は比例ヒーターで、`Qh = Kp (Tset - T)` の代数変数 `Qh` に `fixed = true`（`start = 0`）を付けました（差は +1）。仕様は、連続の Real 変数なら状態でなくても `v = start` を足すと書きます [316]。T = 0 のとき `Qh` は 2000 W のはずが、0 を求められ、矛盾します。診断は `0 != -20 = $START.T - T` と、`T` の式を名指しします。足した条件は `Qh` のものなので、名指しされた変数は原因とは限りません（L1-5）。`fixed = true` を外すと、`Qh` の最初の行は式が決めた 2000、`der(T)` は 0.01 で、結果は厳密解と合います。

## initial equation は start に勝つ

`InitStart` は `T(start = 3)` と `initial equation T = 0` を書きました（差は 0）。診断は出ず、T の最初の行は 0 で、3 は使われません。`fixed = false` の `start` は初期推定だからです [316]。診断が無いので、3 から始まったと思い込みがちです。`fixed = true` を足すと 3 と 0 が矛盾し、`0 != 3 = T` で結果が出ません。

## 失敗のログを読む順

1. 検査は通る。式と変数の数は合う。
2. 翻訳の警告で差の符号を読む。`not fully specified` は足りない、`over specified` は多い。
3. 結果が出なければ、実行の `messages` の `LOG_INIT | error`（食い違う式）か `LOG_ASSERT`（非線形が解けない）を読む。
4. 食い違う式が名指す変数は候補にすぎない。条件の数を数え直し、足した条件を 1 つずつ外して確かめる。

旗は [L3-2](l3-2-diag-flags.md) で扱います。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/diag/`](../../../src/Modelica/language-experiments/diag/InitFew.mo) の `Init*.mo`（5 本）、記録は [`data/language-diag/`](../../../data/language-diag/init_cases.csv)（`init_cases.csv`・`init_values.csv`・`init_diag.json`・`provenance_s270.json`）です。手元の omc は 1.28.0-dev.beta.2、method は `dassl`、許容は `Tolerance`（1e-10）の 1000 倍です。結果の全部の行を厳密解と比べた最大誤差は、`InitFew` が 6.8e-9、`InitAlg`（`Qh(fixed=false)`）が 6.2e-9、`InitStart` が 4.8e-9 でした。**この 5 本は CI の 1.27.2 で未実行**です（main に入ったあとの run で確かめます）。CI のノートは、診断が出ない形（`InitFew` の `fixed=true`・`InitOver` の `fixed=false`・`InitAlg` の `Qh(fixed=false)`・`InitStart`・`InitNonlin`）だけ値を照合し、止める・警告する形は、結果が出たときの値を `LANG-DIAG` に出すだけです。

```bash
python3 src/Modelica/language-experiments/diag/refresh_language_diag_init.py
.venv/bin/python -m unittest tests.test_language_diag_init
```

## よくある誤り

- 「`start` を書けば初期値になる」: `initial equation` が決めた変数の `start` は推測値です。`InitStart` は 0 から始まります。
- 「警告が出ても結果が出れば、意図どおり」: `InitFew` は `TW` に 8 が使われました。意図と合うか、最初の行を見ます。
- 「`fixed = true` は付けるほど安全」: 代数変数に付けると、式と矛盾します（`InitAlg`）。
- 「診断が名指した変数の条件を外す」: `InitAlg` の `T` は正しく、外すのは `Qh` の条件です。

## もっと深く

- 初期化の理論・Newton 法とホモトピー: [ソルバー L1-9](../solvers/l1-9-initialization.md)
- 診断のフラグと版ごとの文面: [L3-2](l3-2-diag-flags.md)
- 式の過不足（連続の式）: [L2-8](l2-8-singular-systems.md)
- 確かめる問い: [exercises/diag.md](exercises/diag.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 では、この 5 本は未実行。
- [316] [Modelica 仕様 3.6 の第 8 章 Equations](https://specification.modelica.org/maint/3.6/equations.html)（確認日 2026-12-29。8.6 の初期化（`fixed = true` の `start` が `v = start` の式になる、`fixed = false` の `start` は初期推定、固定されていない `start` を診断つきで固定にしてよい）と 8.6.1 の式の数を、本文を取得して読んだ）。
- 【未確認】`0 != -10 = $START.T - T` の式の内部の意味（`$START` は、`start` の値を表す名前に見える。ソースは読んでいない）。1.27.2 の文面。`over specified` の警告で `redundant` な式を除く規則。
