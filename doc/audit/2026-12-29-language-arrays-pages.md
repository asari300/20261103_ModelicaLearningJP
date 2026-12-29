# 監査: 「Modelica 言語と道具」の最初の 3 ページ（L1-1・L1-2・L2-1）

- セッション: S259（2026-12-29）。監査役は書き手とは別（読んだのは書き手の本文・モデル・記録・試験で、書き手の試験の合格は根拠にしなかった）。
- 対象: `book/deep-dive/language/` の `l1-1-arrays-for.md`・`l1-2-record-enum.md`・`l2-1-array-rules.md`、演習 `exercises/arrays.md`（9 問）、ノート `src/marimo/dd_language_arrays.py`、モデル `src/Modelica/language-experiments/arrays/`、記録 `data/language-arrays/`、`index.md` の 3 行、用語集の項目。
- 確認できた指摘: **7 件**（本文の誤り 3 件（1・3・5）、出典の誤りと抜け 2 件（2・7）、根拠の記述の不正確と古い記述 2 件（4・6））。このほか試験の抜け 3 件、報告のみ 2 件（下の「直さなかったもの」）。
- 実行の区別: 手元の omc 1.28.0-dev.beta.2 は実行した。omc 1.27.2 は手元に無く、CI の run 52441958705（main の 335b9c6、15 ジョブすべて success）のログの写しだけを使った。仕様は 6 節を取得した（上限 8）。

## 確認の範囲

| 見たもの | 件数・方法 | 結果 |
| --- | --- | --- |
| ページと演習の数字 | 誤差の表 5 行・次数 4 つ・演習の 7200 s の誤差と次数・τ 3 つ・木の 10 時間後の温度・0.9 に達する時間・CondLoad の 10000 s の値・t90・演習 1 の dx・G・C | 書き手の `arrays.py` を使わない独立の計算（`data/language-arrays-audit-2026-12/indep_wall.py`: RK4 と別に書いた級数）と全部一致。誤差の最大が 3600 s の行に出る点も一致 |
| 式と変数の数 | 手元の omc で、表にない 9 つの N（3・5・6・7・10・12・20・33・64）を `WallDirect`・`WallFaceFlux` で確かめた | N / N と (2N+1) / (2N+1)。表の 5 つの N と合わせて 14 個の N で一致するので、「どの N でも」は直さなかった |
| 式の増え方 | `instantiateModel` の平坦化（`flatten.mos`、出力の要約は `flatten_omc_1.28.txt`） | CondLoad は変数 +2・式 +2（`gain.p.Q = -gain.Qs` と温度の等式 1 本）、流量の和は 1 本のまま。ページの内訳は正しい。ArrayOps は algorithm の左辺が `y[1..5]` と `dotLoop` で 6、式は合計 12 |
| 仕様の引用 | 23 項目（`data/language-arrays-audit-2026-12/spec_checks.csv`）。取得は arrays・equations・operators-and-expressions・statements-and-algorithm-sections・class-predefined-types-and-declarations・overloaded-operators の 6 件 | 下の指摘 2・3・4・5 を除いて、引用と出典の節が合う |
| モデルと本文 | ページのコード片 5 つが `.mo` の行の前の部分と一致（試験 `test_code_pieces_of_the_pages_are_in_the_model_files`）。診断の鍵の文 12 モデル | 一致 |
| 1.27.2 | 診断の写し（48 モデル・260 行）を `data/language-ci-1272/diag_run52441958705.csv` に置いた | 結果は B の節 |
| 演習 | 9 問の答えの数字 | 全部、独立の計算と合う。直さない |

## 指摘（確認できたもの）

### 1. L2-1 の BrokenIfVarying が「足りない変数 `y`」と書いていた（誤り）

- 場所: `book/deep-dive/language/l2-1-array-rules.md:41`（修正前）。
- 書いてあったこと: 警告は「足りない変数 `y` を挙げます」。
- 事実: 警告は `Variable x does not have any remaining equation to be solved in.` で、足りないのは **`x`**。`y` は同じ警告の `which needs to solve for y`（式 1 が解く先）に出るだけ。手元の omc 1.28.0-dev.beta.2 の再実行（`omc_recheck.json`）と CI の 1.27.2 の写し（`diag_run52441958705.csv` の BrokenIfVarying）で同じ。
- 直し方: 「警告は変数 `x` を名指しし、式 1 が解く先として `y` を挙げます」。
- 試験: `Ci1272Copy.test_the_if_varying_warning_names_x_and_the_page_says_so`（修正前の本文は `足りない変数 `y` を挙げます` を含むので落ちる）。

### 2. L2-1 の「配列の大きさは parameter か constant の式」の出典が違う章（出典の誤り）

- 場所: `l2-1-array-rules.md:13`。
- 書いてあったこと: 末尾が [1154]（配列の章）。
- 事実: この文は仕様の 4.4.2（クラス・型の章）にあり、10 章にはない。出典の台帳では [1158]。
- 直し方: [1158] に移し、出典の節に 4.4.2 を読んだと書いた。
- 試験: `PagesAndModels.test_the_array_size_sentence_cites_the_class_chapter`。

### 3. L2-1 の「添字を 1 つ減らすと、残りは `:`」が仕様の文と合わない（言い回しの誤り）

- 場所: `l2-1-array-rules.md:31`。
- 事実: 仕様 10.5 は、添字の数が次元の数より少ないとき後ろの添字が `:` として扱われる、と書く。「添字を減らす」操作の話ではない。
- 直し方: 「添字の数が次元の数より少ないと、後ろの添字は `:` と読まれます [1154]」。
- 試験: 上と同じ試験の中。

### 4. L1-1 の「仕様の節は読んでいません」（根拠の記述が不正確）

- 場所: `l1-1-arrays-for.md:21`。
- 事実: 11.1.2 は、左辺に異なる変数が N 個ある algorithm の節を、N 次元の 1 本のベクトル方程式として扱うと書く。**配列の要素をどう数えるかは書いていない**。本文の「6 本」は、4.7（record と配列をスカラーに展開して数える）と checkModel の 12 から読んだ数。
- 直し方: 本文は「この読みは数の突き合わせで、仕様の根拠は出典の節です。」とし、出典の [1157] の行に 11.1.2 の範囲と、要素の数え方は仕様に無いことを書いた。
- 試験: `PagesAndModels.test_the_array_size_sentence_cites_the_class_chapter`（出典の節に 11.1.2 があること）。

### 5. L1-1 の出典: RangeProbe がビルドに失敗した原因を「直接添字」と書いていた（誤り）

- 場所: `l1-1-arrays-for.md:117`（修正前）、`book/deep-dive/README.md:53`、`.mo` の説明の文字列（`RangeSizeB`・`RangeProbeOriginal`・`RangeSizeA`・`RangeSubscriptLast`・`RangeSubscriptFirst`）。
- 書いてあったこと: 範囲の式に直接添字を付ける形が原因の候補（原因の式は【未確認】）。
- 事実（CI の run 52441958705 の写し）: 原因は **`size((1:N) .- 1, 1)`**（配列の式に直接 `size` を掛ける）の 1 本。checkModel は通るが、生成された C が宣言の無い `add_alloc_integer_array_scalar` を呼び、clang が `call to undeclared function` で止まる（RangeSizeB・RangeProbeOriginal）。`size(1:N - 1, 1)`・`(1:N - 1)[N - 1]`・`((1:N) .- 1)[1]` を 1 本ずつ書いた RangeSizeA・RangeSubscriptLast・RangeSubscriptFirst は 1.27.2 でも結果が出た。
- 付記（仕様 3.2）: 後置の添字 `[]` は部品参照にだけ付けられ、括弧で囲んだ式には付けられない。`(1:N-1)[N-1]` と `((1:N) .- 1)[1]` は仕様の外の書き方（omc の拡張）。出典の [1156] の行に書いた。
- 直し方: 出典・README・`.mo` の説明を、確定した原因に置き換えた。
- 試験: `Ci1272Copy.test_the_range_build_failure_is_the_size_of_an_array_expression`。

### 6. 3 ページの「CI の 1.27.2 は main に入ったあとの run で確かめます」「1.27.2 の文面は【未確認】」（古い記述）

- 場所（修正前）: `l1-1-arrays-for.md:81,85`、`l1-2-record-enum.md:75,79`、`l2-1-array-rules.md:66,70`。
- 事実: main（335b9c6）の CI run 52441958705 で 1.27.2 の実行が済んだ。
- 直し方: 本文を run 52441958705 の事実に置き換えた（鍵の語は 2 つの版で同じ。L1-5 の表へのリンク）。確認できなかったもの（`kSel`・`y` などの列、原因）だけ【未確認】に残した。
- 試験: `PagesAndModels.test_the_unconfirmed_statements_that_the_ci_run_settled_are_gone`。書き手の試験 3 つ（`test_language_arrays.py`・`test_language_arrays_l12_l21.py`・`test_marimo_dd_language.py`）は、古い文をそのまま要求していたので、事実に置き換えた文を要求する形に直した（弱めてはいない）。

### 7. L1-2 の `m < Material.Wood` に出典が無い（出典の抜け）

- 場所: `l1-2-record-enum.md:30`。
- 事実: 列挙値の順序は仕様 3.5（宣言の順）。
- 直し方: [1156] を付けた（台帳の既存の項目）。

## 書き手の試験の抜け（足した試験）

1. 「どの N でも」を表の 5 つの N だけで確かめていた → 別の 9 つの N（`IndependentNumbers.test_the_counts_agree_with_the_prediction_for_nine_more_n`）。
2. `arrays_live_arrayops` は `if k in last` で、列が無いとき**黙って飛ばして 0 件の失敗で通った** → 列が無ければ落ちる Check を足し、`StrictChecks` が 3 つの列で確かめる。
3. STRICT が、1.27.2 の csv に実際に在った列（`kSum`・SliceProbe の `sCol`・`sTail`・`nRows`・`nCols`・SizeInferred の `b[1..3]`・`total`）まで「在れば見る」にしていた（S258 の対応が広すぎた）。必須に戻し、`SizeInferred b[2]` の期待値 1.6 を足した。試験 `Ci1272Copy.test_every_required_column_of_the_strict_checks_is_in_the_1_27_2_csv` は、必須の列が 1.27.2 の csv に在ることを確かめる（無い列を必須にすると main の CI が赤くなる）。

## 直さなかったもの（報告のみ）

- 記録 `data/language-arrays/l12_values.csv` の `EnumProbe derived m=Wood` は `idx` = 3 なのに `kSel` = 1.4（`k[m]` が Concrete の値）。書き手が原因【未確認】と記録済みで、ページはこの経路を使わない。そのまま。
- 1.27.2 の結果の csv に列が無かった変数（`kSel`・`y`・`col`・`row`・`tail`、SliceEnd の全部）。見え方は「パラメータ（の要素・スライス）にそのまま等しい変数は出ない」だが、原因（別名の除去か、出力の絞りか）は確かめていない。【未確認】のまま。この変数の値は 1.27.2 では確かめられていない。

## B: CI の omc 1.27.2 の事実の反映

- 写し: `data/language-ci-1272/diag_run52441958705.csv`（48 モデル、260 行、列は `model,line,text`）と、同じフォルダの `provenance.md` の節。取り出しの規則は `data/language-arrays-audit-2026-12/extract_ci_1272.py`（ログイン名・ランナーのパス・clang の長いコマンド行を含まない。試験が見る）。
- `data/ci-run-numbers-2026-12/ci_runs.csv` と `ci_jobs.csv` に run 52441958705 の行（15 ジョブ）を足した。
- 1.27.2 と 1.28.0-dev の違い: checkModel は式と変数の数が合わないモデルも `completed successfully` と返し、`Too few equations`・`Too many equations` は実行の段で出る。型の診断（BrokenRangeMinus・BrokenEnumCompare・BrokenSliceSize）の末尾に ` in component <NO_COMPONENT>.` が付く。鍵の語は同じ。
- STRICT の引き締め: 上の試験の抜け 3。`_dd_language.py` の `arrays` の節だけを変え、S256・S257 の持ち分には触れていない。

## 再現

- 独立の計算: `.venv/bin/python data/language-arrays-audit-2026-12/indep_wall.py`（標準ライブラリだけ）。
- 手元の omc の再確認: `data/language-arrays-audit-2026-12/omc_recheck.py`（結果は `omc_recheck.json`）、平坦化は `flatten.mos`。
- 試験: `.venv/bin/python -m unittest tests.test_language_arrays_audit`（25 件、omc・通信なし）。
