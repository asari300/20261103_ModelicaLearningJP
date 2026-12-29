# 監査: 「Modelica 言語と道具」の `diag` の 2 ページ（L1-5・L2-8）

- セッション: S262（2026-12-29）。監査役は書き手とは別（書き手の試験の合格は根拠にせず、数字・対応表・段・仕様の引用を自分で数え直した）。
- 対象: `book/deep-dive/language/` の `l1-5-read-diagnostics.md`・`l2-8-singular-systems.md`、演習 `exercises/diag.md`（6 問）、ノート `src/marimo/dd_language_diag.py`、モデル `src/Modelica/language-experiments/diag/`（19 本）、記録 `data/language-diag/`、`src/Python/language/diag.py`、`index.md` の行、用語集の項目。
- 確認できた指摘: **9 件**（本文の誤り・言いすぎ 4 件（1・2・3・5）、版の記述 2 件（4・6）、実装の食い違い 1 件（7）、読み手の疑問への補足 1 件（8）、記録の読み違い 1 件（9））。このほか試験の抜け 6 点（下）。
- 実行の区別: 手元の omc 1.28.0-dev.beta.2 は実行した。omc 1.27.2 は手元に無く、CI の run 52452157985（main の e4b41bc、15 ジョブすべて success）のログの写しだけを使った。仕様は 3 節を取得した（上限 6）。

## 確認の範囲

| 見たもの | 方法 | 結果 |
| --- | --- | --- |
| 数字 | 厳密解を `diag.py` を使わず `expm1` の形で書き、手元の omc の全行（`Grow1`・`WarnStart`・`BrokenAssert`）と比べた（`indep_numbers.py`）。`SingFixed` は Fraction のガウスの消去、`ConnOk` は式の値 | `Grow1` の最大誤差 4.774e-9（全 102 行。時刻は 101 通りで 1 つ重なる）、`WarnStart` 3.802e-9（初期値 3。0 から始めた解とは 3.0 離れる）、`BrokenAssert` 1.645e-9。5 に達する時刻 2772.589 s、最後の行 2600 s（14 行）、2800 s の室温 5.0341。`SingFixed`・`ConnOk` の値は完全に一致。直さない |
| 最大マッチング | 平坦化した式（`instantiateModel`。`flatten.mos`）から対応表を作り、総当たり（`indep_matching.py`）で最大マッチングと「割り当てられない候補」を数え直した（12 モデル。`der(x)` を `x` と読む読みと、状態は既知で `der(x)` が未知数の読みの 2 つ） | 式・変数・マッチングは書き手の `counts.csv` と全部一致。`Grow3` の候補は `TA`・`TB`・`TW`、`SingMany` の余る式は E3・E4・E5、`SingSquare` は `QB` と E3〜E5（最大マッチング 3）、`ConnDoubleFix` は 10 本中 9 本 |
| 段 | `run_language_model` の `stages` を 19 モデルで取り直した（`omc_recheck.py`） | 表の「出た段」と一致。ただし `BrokenAssert` はどの段にも診断が無く、`assert` の文は `simulate` の `messages` にある（指摘 9） |
| 仕様 | [1155] の 8.3.7、[1158] の 4.7、[1160] の 9.2 と 9.3.1 を取得して読んだ（`spec_checks.csv`） | 引用は合う。9.3.1 と 4.7 の例は、指摘 5 とページの 1 文の根拠になった |
| 演習 | 6 問の答え | 数字は合う。L2-8-1 の「omc は足りない・多いと言わない」は未確認だった（指摘の補足で確かめた） |
| 行の数 | 縮小の表の 22・14・9・20 行 | 独立に数えて一致 |

## 指摘（確認できたもの）

### 1. L1-5 の「位置は誤りを含む式の範囲」（誤り）

- 場所: `l1-5-read-diagnostics.md:13`。
- 書いてあったこと: 位置は誤りを含む式の範囲。
- 事実: `Grow3`（14:3-14:68）・`ReduceFull`（18:3-18:39）・`SingFew`（10:3-10:41）の `Variable … does not have any remaining equation` と、`WarnStart`（5:3-5:108）の警告の位置は、式でなく**名指しした変数の宣言**の行。式の行を指すのは `BrokenName`・`SingMany` など。
- 直し: 「誤りを含む式か、名指しした変数の宣言の範囲」。
- 試験: `DiagnosticsAndVersions.test_the_position_of_a_diagnostic_is_an_expression_or_the_declaration_of_the_named_variable`。

### 2. L1-5 の「`Warning:` は結果が出ます」（言いすぎ）

- 場所: 同 13 行。
- 事実: `Grow3`・`ReduceFull`・`SingFew`・`SingMany` の名指しの行は `Warning:` で始まるが、同じ段に `Error:` が並び、結果は出ない。
- 直し: 「`Warning:` だけなら結果は出ます（`Grow3` は `Error:` も並びます）」。
- 試験: `test_a_warning_line_next_to_an_error_gives_no_result_and_a_warning_alone_does`。

### 3. 「現れる式がいちばん少なく `der` を持たない変数を疑う」の反例（一般化）

- 場所: `l1-5-read-diagnostics.md:37`、`l2-8-singular-systems.md:58`。
- 事実: `Grow3`・`ReduceFull`・`ReduceHalf`・`ReduceMin` では `TB` を指す。`SingFew` では `QA`・`QB`（各 1 本）を指し、足りない式の `TB`（2 本）を指さない。最大マッチングの候補は `QA`・`QB`・`TB` の 3 つで、数え方だけでは決まらない。omc は `TB` を名指しした。
- 直し: L1-5 は「手がかりです。L2-8 の `SingFew` は当てはまりません」。L2-8 は候補 3 つと、消した式（`TB = Tset`）で決めることを書いた。
- 試験: `FlattenedMatching.test_the_fewest_appearances_rule_fails_on_sing_few`。

### 4. L1-5 の「検査が … 数だけ出して」（版）

- 場所: `l1-5-read-diagnostics.md:28`。
- 事実: 1.27.2 の checkModel は `completed successfully` と数の行だけ（式の数が合わない 6 モデルとも）。1.28.0-dev は最後に `Error: The model has 1 equation(s) too few.`（`SingMany` は too many）も出す。`Too few`・`Too many` は 2 つの版とも `simulate` の段。
- 直し: 「数を出して」とし、`Error:` の行は版で違うと書いた。版の表に 6 モデルの行を足した（表は字数に数えない）。
- 試験: `test_the_check_of_the_new_version_adds_an_error_line_and_1_27_2_does_not`。

### 5. L2-8 の「つなぎ忘れで『足りない』と言われる形は、作れませんでした」（条件の欠け）

- 場所: `l2-8-singular-systems.md:72`。
- 事実: 仕様 9.3.1 はコネクタの `flow` の数がそれ以外の変数の数と等しいことを求める。この条件を守るコネクタなら、未接続の `flow` の 0 の式が部品の期待する数を満たすので、式の数は変わらない。`flow` の無いコネクタ（仕様の違反。omc は `Connector p is not balanced` と警告）で `connect` を忘れると、`The model has 2 equation(s) and 3 variables(s)` と `Too few equations, under-determined system.` になる（`probes/FlowlessForgot.mo`、手元の omc）。つないだ版（`FlowlessOk`）は 3・3 で動く。
- 直し: 「釣り合いを守るかぎり、作れませんでした。`flow` の無いコネクタなら作れ、…（監査の実験）」。9.3.1 を出典に足した。
- 試験: `test_a_connector_without_flow_can_be_forgotten_to_a_too_few_message`。

### 6. L2-8 の `ConnDoubleFix` の説明と、`structurally singular` の語（不完全・版）

- 場所: `l2-8-singular-systems.md:72`。
- 事実: 接続集合は 3 つの端（`wall.b`・`right`・`right2`）で、`flow` の変数は 3 つ。ページは `flow` の側（和の式 1 本で 2 つを決められない）だけを書いたが、診断が言う `right2.T0 = right.T0` は**温度の側**（等式 2 本と温度源の式 2 本が 3 つの温度を決め、1 本余る）。最大マッチングで割り当てられない未知数は `right.p.Q`・`right2.p.Q`、割り当てられない式は温度の 4 本のどれか。温度源を同じ 0 度にしても同じ診断で止まる（構造の問題）。診断に `structurally singular` の語は**どちらの版にも無い**（`SingSquare` は両方に在る）。S261 の記録は「1.27.2 では行が 0」と読めるが、手元の 1.28.0-dev でも 0 で、版の違いではない。
- 直し: 説明を両側にし、同じ温度でも止まること、語が出ないことを書いた。L1-5 の版の表に「`ConnDoubleFix` は同じ」の行。
- 試験: `test_conn_double_fix_has_the_same_diagnostic_in_both_versions_and_no_structurally_singular`、`FlattenedMatching.test_the_surplus_of_conn_double_fix_is_on_the_temperature_side`。

### 7. `diag.py` の `ConnDoubleFix` の手書きの式が、omc の平坦化した式と違う（実装）

- 場所: `src/Python/language/diag.py:101-106`（`CONN_EQS`）。
- 事実: 手書きは `right.T = right2.T`（鎖）、omc は `wall.b.T = right2.p.T` と `wall.b.T = right.p.T`（星）。式・変数・最大マッチングの数は同じ（書き手の試験はこの数だけを見ていた）が、ノートの表の「余る式の候補」が 3 本（omc の平坦化では 4 本）。
- 直し: 星の形に 1 行直した。
- 試験: `test_the_writers_candidates_agree_with_the_exhaustive_search_on_the_flattened_models`（直す前は (2, 3) != (2, 4) で落ちた）。

### 8. L1-5 の「診断の時刻 2800 s」が説明されていなかった（補足）

- 事実: `assert` は出力の点で評価される。出力の間隔を 50・100・200・500・1000・2500 s に変えると、最後の行は 5 に達した時刻（2772.589 s）を間隔で切り下げた点（2750・2700・2600・2500・2000・2500 s）、診断の時刻は次の点（2800・2800・2800・3000・3000・5000 s）。演習の `assert_row_before` の式と一致する。
- 直し: 「診断の 2800 s は、5 に達した後の最初の出力の時刻です」を 1 文足した。
- 試験: `IndependentNumbers.test_the_last_row_is_the_grid_point_below_the_crossing_for_other_intervals_too`。

### 9. S261 の記録「ログに `The following assertion has been violated` が無い」の読み（記録の読み違い）

- 事実: `say` は結果が出たモデルの `simulate` の `messages` を出さない。手元の 1.28.0-dev で同じ記録を取っても、この文は `LANG-DIAG` の行に出ない（`omc_recheck.json` で、`BrokenAssert` はどの段も空、文は `sim_messages` にある）。ログに無いことは、1.27.2 が出さなかった証拠にならない。分かるのは、結果が出たこと（列は `time, T, der(T)`）と、ノートの照合（最後の時刻が StopTime より前、`T < 5`）が通ったことだけ。
- 直し: ページの版の表に、そのとおり書き、「出したかは分からない」とした。ノートの `diag` の節（`_dd_language.py:615`）が、結果の行数・最後の時刻・最後の `T` を `LANG-DIAG|BrokenAssert|rows: …` の行に出す（照合の件数は 60 のまま。手元で 60 件・失敗 0 を確かめた）。次の run のログで読める。
- 試験: `test_the_assertion_text_is_not_in_the_log_even_for_the_new_version`。

## 補足の確認（直さなかったもの）

- `Grow3` の候補 `TA`・`TB`・`TW`: omc の自身の表示（`Equation 1 … needs to solve for TA`、`Equation 2 … for TB`、残るのが `TW`）と、`der(x)` を `x` と読む読みが合う。状態を既知とする読みでは候補は `TB`・`der(TW)`。式を足して確かめた（`Grow3Plus*`）: `TB` の式を足すと動き、`TA = 5`・`TW = 5` を足すと翻訳は通るが、`fixed = true` の初期値と重なって初期化で止まる。「構造としてありうる」は正しい。ページは直さない。
- 「`Error:` が出ると結果は出ません」: 19 モデルで反例なし（`BrokenAssert` は `Error:` を出さず、`LOG_ASSERT` で途中まで）。括弧書き「実行の途中の例外は下」と、表の「途中まで」、「よくある誤り」で足りている。
- 「つなぎ忘れは診断も出ません」: `ConnForgot` はどの段も診断なし（1.28.0-dev）。1.27.2 の写しも `Check … completed successfully` と数の行だけ。
- `SingSquare` の「`Tset = Tset` が残る、と読めます」: 診断の語と矛盾せず、「読めます」と弱めてあるので、そのまま。
- 仕様: 8.3.7 は、`level = error` で現在の評価を中断し、別の評価で続けてよいとする。「止まります」は omc の観察として書かれている。4.7 は、局所の釣り合いを非 partial のクラスに求め、大域の釣り合いをその保証として述べる。ページの文と合う。「k - 1 本」という数は仕様の文字列にはなく、9.2 の `a1 = a2 = … = an` の等式の数（例の 3 つの端 → 2 本）。
- 親からの連絡（S260 の run 52459529997 の事実。`final` の部品の `redeclare` は 1.27.2 では誤りにならず、検査も実行も通った）との突き合わせ: L1-5 の「`Error:` が出ると結果は出ません」は `Error:` が出たときの文で、`diag` の 19 本は 1.27.2 でも手元の版でも誤りとして止まる（run 52452157985 の写し）。「壊れ方は、誤りの種類で出る段が違います」も、表のモデルの話。誤りを止めるかが版で違う例は、`diag` のモデルには無い。ページは直さない（言い切りの範囲は表のモデルに限られる）。
- 演習 L2-8-1 の「omc は『足りない』『多い』と言わない」: 手元の omc で確かめた（検査は釣り合いと言い、翻訳で `structurally singular`）。答えに 1 文足した。

## 書き手の試験の抜け（足した試験 `tests/test_language_diag_audit.py`、28 件）

1. 厳密解を `diag.py` と別の書き方で、全行に（`IndependentNumbers`）。出力の間隔を変えた `assert` の最後の行。
2. 対応表を `.mo` でなく平坦化した式から、総当たりで（`FlattenedMatching`）。手書きの `connect` の式の候補の数。
3. 「現れる式がいちばん少ない」手順の反例。
4. 診断の位置が指すもの、`Warning:` と `Error:` の並び、段の表の全モデル、検査の文の版による違い、`BrokenAssert` の文がログに出ない仕組み、`ConnDoubleFix` の文が 2 つの版で同じこと。
5. `flow` の無いコネクタ、演習 L2-8-1 の omc の挙動。
6. 1.27.2 の写しの清潔さ（ログイン名・ランナーのパス・jenkins のパス・clang の行）、式と変数の数、必須の列（`Grow1`・`BrokenAssert`・`WarnStart`・`SingFixed` の `QA`・`QB`・`ConnOk`・`ConnForgot` の熱流）が 1.27.2 の csv に在ること、「在れば見る」の列が無いこと、run の台帳。

## B: CI の omc 1.27.2 の文面の反映

- 写し: `data/language-ci-1272/diag_run52452157985.csv`（19 モデル、129 行、列は `model,line,text`）と、同じフォルダの `provenance.md` の節。取り出しの道具は `data/language-diag-audit-2026-12/extract_ci_1272.py`（S259 の道具を読んで、`diag` の 19 モデルと、`[/var/lib/jenkins/...:writable]` を `<OMC-SRC>` に置く規則を足した）。
- `data/ci-run-numbers-2026-12/ci_runs.csv` と `ci_jobs.csv` に run 52452157985 の行（15 ジョブ）。
- ページに足したこと: `ConnDoubleFix` と `BrokenAssert` と式の数が合わない 6 モデルの、1.27.2 の文面（L1-5 の版の表）。`ConnDoubleFix` は 2 つの版で同じ。`BrokenAssert` は 1.27.2 が文を出したかが分からない。
- 字数: L1-5 3824 → 3996、L2-8 3103 → 3702（`prose_chars`。上限 4000）。

## 再現

- 独立の計算: `.venv/bin/python data/language-diag-audit-2026-12/indep_numbers.py`、`indep_matching.py`（標準ライブラリだけ）。
- 手元の omc: `omc_recheck.py`（19 モデル）、`omc_probes.py`（`assert` の間隔、`flow` の無いコネクタ、`ConnDoubleFix` の同じ温度、演習の系、`Grow3` に式を足す）、平坦化は `omc data/language-diag-audit-2026-12/flatten.mos`。`TMPDIR` はリポジトリの中に向ける。
- 試験: `.venv/bin/python -m unittest tests.test_language_diag_audit`（28 件、omc・通信なし）。
