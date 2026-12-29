# L1-5 エラーと警告の読み方と最小例への縮小

- 段: L1（もう少し詳しく）
- 前提: [03 文法と方程式](../../chapters/03-language.md)の未知数と方程式の数え方（`03-language.md:76`）と、よくある誤りと切り分け（`03-language.md:151`）。[10 建物の熱と室温制御](../../chapters/10-building-thermal.md)の 1 つの熱容量。[L1-1](l1-1-arrays-for.md)の壊した例（`BrokenMissingEq` が `T[1]` と言う）
- 読む時間: 約 25 分
- ここで分かること:
  - omc の診断の 1 行の構造と、誤りが「読み込み・検査・翻訳と実行」のどの段で出るかの見分け方
  - 診断が名指しする変数・行が原因とは限らないこと。式と変数の数の差から、原因を絞る手順
  - 壊れたモデルを 22 行から 9 行へ縮める手順と、1 つずつ足して壊れる所を見つける手順。版で変わる文面と、変わらない鍵の語

## 診断の 1 行を読む

omc の診断は `[ファイル:行:列-行:列:writable] Error: 文` の形です。位置は誤りを含む式か、名指しした変数の宣言の範囲で、`Error:` か `Warning:` が重さを表します。`Error:` が出ると、初期条件の `Error:`（手元の版）を除き結果は出ません（実行の途中の例外は下）。`Warning:` だけなら結果は出ます（`Grow3` は `Error:` も並びます）。位置のない診断（`Error: Class X not found in scope <top>.`）もあります。この教材の例では `Notification:` は出ませんでした。

壊れ方は、誤りの種類で出る段が違います。段は `loadFile`（読み込み）、`checkModel`（検査）、`simulate`（翻訳・ビルド・実行）の 3 つで、`simulate` は翻訳の失敗も、実行中の停止も同じ段で報告します。同じ室のモデル `Grow1`（式 1・変数 1）に誤りを 1 つずつ入れた結果が次の表です。

| モデル | 入れた誤り | 出た段 | 診断の鍵（1.28.0-dev.beta.2） | 結果 |
| --- | --- | --- | --- | --- |
| BrokenSyntax | 方程式に `:=` | 読み込み | `Parse error: Equations can not contain assignments (':=')` | 出ない |
| BrokenName | `Tou`（宣言なし） | 検査 | `Variable Tou not found in scope BrokenName.` | 出ない |
| BrokenType | Integer に 2.5 | 検査 | `Type mismatch in binding rooms = 2.5, expected subtype of Integer` | 出ない |
| ReduceFull | 室 B の式が無い | 検査は通り、翻訳で停止 | `Too few equations, under-determined system.` | 出ない |
| BrokenAssert | `assert(T < 5, ...)` | 実行 | `The following assertion has been violated at time 2800.000000` | 途中まで |
| WarnStart | `start` だけの値 | 翻訳（警告） | `Warning: The initial conditions are not fully specified.` | 最後まで |

読む順は最初の `Error:` です。`BrokenSyntax` は読み込みの段で構文の誤りを 1 つ言い、そのあとの検査の段で `Class BrokenSyntax not found in scope <top>.` と重ねて言います。名前と型の誤りは、検査が式と変数の数を数える前に止まり、数が読めません。名前は [L2-3](index.md)、初期化の失敗は [L2-9](index.md) で詳しく扱います。

`ReduceFull` のように、検査が「完了した」と言い、式 3 本と変数 4 個の数を出して、翻訳で止まる誤りもあります（検査の `Error:` の行は版で違います。下の表）。仕様はモデルの未知数の数と式の数（`connect` が作る式も含む）が等しいことを求めます [1158]。

## 診断が名指しする変数は、原因とは限らない

`Grow3` は、壁の式が `TB` を含むのに、室 B の式 `der(TB) = …` を書き忘れたモデルです（式 2、変数 3）。omc が名指しするのは `TW` です。`Variable TW does not have any remaining equation to be solved in.` ですが、`TW` には自分の式があります。式を未知数に割り当てる方法は 1 通りではなく、割り当てられずに残る未知数は `TA`・`TB`・`TW` のどれでもありえます（Python の最大マッチングで確かめました）。omc はそのうちの 1 つを名指しします。

原因は次の手順で絞ります。

1. 式と変数の数の差を見る（2 と 3 なら 1 本足りない）。
2. 変数ごとに、現れる式の数を数える。`TA` と `TW` は 2 本、`TB` は 1 本だけです。現れる式がいちばん少なく、`der` を持たない変数を疑います（手がかりです。L2-8 の `SingFew` は当てはまりません）。
3. 最後に足した所を疑う（下の手順）。

`ReduceFull` では、omc は `QA` を名指ししますが、`QA` には式があり、足りないのは `TB` の式でした。

## 最小例へ縮める

診断を読んでも絞れないときは、同じ診断が出る最小のモデルまで縮めます。縮めるたびに、「まだ同じ誤りが出ているか」を、鍵の語（`Too few equations`）と、式と変数の数の差（どの段も 1 本足りない）で確かめます。

| 段 | モデル | 行 | 式・変数 | まだ同じ誤りか |
| --- | --- | --- | --- | --- |
| 0 | ReduceFull（室 2 つ、壁、比例制御のヒーター） | 22 | 3・4 | はい |
| 1 | ReduceHalf（ヒーターと制御を除く） | 14 | 2・3 | はい |
| 2 | ReduceMin（壁と、誰も式を書かない室） | 9 | 1・2 | はい |
| 切る | ReduceCut（室 B を定数にする） | 20 | 3・3 | いいえ（結果が出る） |

段 1・2 は誤りと関係のない部分を捨てる縮め方です。半分に切って誤りが消えた側（`ReduceCut`）は、誤りが切った側（室 B）にあると教えます。誤りが残る側を、さらに半分に切ります。最小例の 9 行は、`TW` の式が `TB` を含み、`TB` に式が無い、という原因そのものです。

縮める代わりに、1 つずつ足す手順もあります。`Grow1`（室 1 つ、式 1・変数 1）、`Grow2`（壁を足す、2・2）はどちらも結果が出ます。`Grow3`（室 B を足す）で初めて 2・3 になります。最後に足した部品が疑う場所です。

## 警告を読み飛ばすと、意味が違う

`WarnStart` は結果が最後まで出ますが、診断が 2 つあります。`Parameter G has no value ... using available start value (start=50) as default value.` は、`G` に値がなく `start` の 50 を値に使ったと、変数名つきで言います。もう 1 つの `The initial conditions are not fully specified.` は、変数名を言いません。`T(start = 3)` に `fixed = true` が無いため、omc が `start` の 3 を初期値に使い、結果の最初の行は `T = 3` でした（厳密解との最大誤差は 3.8e-9）。意図が 0 だったなら、結果は出ても答えが違います。変数を特定するフラグ `-d=initialization` は L3-2 で扱います。診断が 1 つも出ない誤りは [L2-8](index.md) の `ConnForgot` にあります。

実行中に止まる誤りもあります。`assert` の条件が偽になると、その評価は中断されます [1155]。`BrokenAssert` は室温が 5 を超えると止まります。厳密解では 2772.6 s で 5 に達し、結果の最後の行は 2600 s（14 行）でした。診断の 2800 s は 5 に達した後の最初の出力の時刻です。結果が出ても、完走したとは限りません。

## 版で変わる所・変わらない所

引用は、1.27.2 は CI の run 52433045849（main の 5294536、2026-12-29）、1.28.0-dev.beta.2 は手元の実行です。L1-1 の壊した 4 モデルで突き合わせました。

| 項目 | 1.27.2 | 1.28.0-dev.beta.2 |
| --- | --- | --- |
| 数の行 | `Class BrokenMissingEq has 7 equation(s) and 8 variable(s).` | `The model has 7 equation(s) and 8 variables(s).` |
| 検査の文の最後 | 誤りの行が無い | `Error: The model has 1 equation(s) too few.` |
| 失敗の検査の 1 行目 | 無い | `Check of BrokenIndexOverrun failed with 1 error(s).` |
| `BrokenRangeMinus` の文末 | `Integer[N], Integer in component <NO_COMPONENT>.` | `Integer[N], Integer.` |
| `Too few equations, under-determined system. The model has 7 equation(s) and 8 variable(s).` | 同じ | 同じ |
| `Subscript '9' for dimension 1 (size = 8) of T is out of bounds.`（位置 13:5-13:66 も） | 同じ | 同じ |
| `BrokenAssert`（`diag`、run 52452157985）の結果 | 結果は出た（列は `time, T, der(T)`）。14 行で、最後の時刻は 2600 s、最後の T は 4.7795422（手元と行数・時刻が同じ）。ログに `assert` の文は無いが、この記録は結果が出たときの `simulate` の `messages` を出さないので、出したかは分からない | 結果は 2600 s まで（14 行）。文は `simulate` の `messages` にあり、`LANG-DIAG` には出ない |
| `ConnDoubleFix` の診断 | `Found equation without time-dependent variables: right2.T0 = right.T0` と `Found empty set of continuous equations` | 同じ（`structurally singular` の語は 2 つの版とも無い） |
| 式の数が合わない 6 モデル（`Grow3`・`ReduceFull`・`ReduceHalf`・`ReduceMin`・`SingFew`・`SingMany`）の検査 | `completed successfully` と数の行。`Too few`・`Too many` は `simulate` の段で出る | 検査の最後に `Error: The model has 1 equation(s) too few.`（`SingMany` は too many）。`Too few`・`Too many` は `simulate` の段で同じ |

鍵の語（`Too few`・`Too many`・`out of bounds`・`Cannot resolve type`）と、式・変数の数は 2 つの版で同じでした。文全体と、周りの行は同じとは限らないので、試験は鍵の語で照合します。表の下 3 行は、この資料の `diag` のモデルを動かした run 52452157985（main の e4b41bc）の写しです。`assert` を除く壊したモデルの鍵の語は、手元の版と同じでした。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/diag/`](../../../src/Modelica/language-experiments/diag/Grow1.mo)、記録は [`data/language-diag/`](../../../data/language-diag/counts.csv)、1.27.2 の文面の写しは [`data/language-ci-1272/`](../../../data/language-ci-1272/provenance.md) です。手元の omc は 1.28.0-dev.beta.2 で、**新しい 19 のモデルを CI の 1.27.2（run 52452157985）で実行したところ、式と変数の数、壊した例が結果を出さないこと、`Grow1` の厳密解との差、`QA`・`QB` と熱流の値は合いました。`TA`・`TB`・壁の両面の温度は、結果の csv に列が無く、値は読めていません（原因は【未確認】）。** CI はノート `src/marimo/dd_language_diag.py` の omc のセルで、式と変数の数・厳密解との差・「結果が出ない」を照合します。許容は `Tolerance` の 1000 倍（1e-7）です。

```bash
python3 src/Modelica/language-experiments/diag/refresh_language_diag.py
.venv/bin/python -m unittest tests.test_language_diag
```

1 本目は手元の omc で記録を書き直し、2 本目は記録と本文の数字・鍵の語を照合します（omc は動かしません）。

## よくある誤り

- 「診断が名指しした変数に式を足す」: `Grow3` は `TW` を名指ししますが、足りないのは `TB` の式です。式の数の差と、変数ごとの現れる式の数から探します。
- 「あとの `Error:` から直す」: 構文の誤りのあとの `not found` は連鎖です。最初の `Error:` から直します。
- 「警告は無視してよい」: `WarnStart` は結果が出ても、初期値が意図と違うことがあります。
- 「結果のファイルがあれば成功」: `BrokenAssert` は途中の行で終わっています。最後の時刻を見ます。

## もっと深く

- 式の過不足と構造的特異（数は合うのに解けない形）: [L2-8](l2-8-singular-systems.md)
- 配列と `for` の壊れ方: [L1-1](l1-1-arrays-for.md)・[L2-1](l2-1-array-rules.md)
- 初期化の失敗とフラグ: [L2-9](l2-9-init-failures.md)・[L3-2](l3-2-diag-flags.md)
- 確かめる問い: [exercises/diag.md](exercises/diag.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 の診断の文面は、L1-1 の 4 モデルは CI の run 52433045849、`diag` の 19 モデルは run 52452157985 の記録から引いた（`data/language-ci-1272/`）。
- [1158] [Modelica Language Specification 3.6 の第 4 章 Classes, Predefined Types, and Declarations](https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html)（確認日 2026-12-29。4.7 の Balanced Models（局所と大域の釣り合いの定義）の節を読んだ）。
- [1155] [Modelica Language Specification 3.6 の第 8 章 Equations](https://specification.modelica.org/maint/3.6/equations.html)（確認日 2026-12-29。8.3.7 の assert（level が error のとき評価を中断する）の節を読んだ）。
- 最大マッチング（式と未知数の割り当て）は、このページの Python の実装と実験で、出典に結び付けていない。
- 【未確認】OpenModelica の手引きの診断の節。`Notification:` が出る例。位置の末尾の `writable` の意味。1.27.2 の `BrokenAssert` が `assert` の文を出したか。
- 1.27.2 の `BrokenAssert` の結果は 14 行・最後の時刻 2600.0 s・最後の T 4.779542230744856 で、手元と行数・時刻が同じ（CI の run 52487171643 の `openmodelica` ジョブのログ。写しは `data/language-ci-1272/values_run52487171643.csv`、確認日 2026-12-29）。
