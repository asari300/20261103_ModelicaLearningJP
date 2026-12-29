# 監査: 「Modelica 言語と道具」の `events` の 2 ページ（L1-3・L2-7）

- セッション: S265（2026-12-29）。監査役は書き手とは別（書き手の試験の合格は根拠にせず、数字・事象の数・仕様の引用・「止まらない」の主張を自分で取り直した）。
- 対象: `book/deep-dive/language/` の `l1-3-discrete-events.md`・`l2-7-smooth-noevent.md`、演習 `exercises/events.md`（6 問）、ノート `src/marimo/dd_language_events.py`、モデル `src/Modelica/language-experiments/events/`（18 本）、記録 `data/language-events/`、`src/Python/language/language_events.py`
- 確認できた指摘: **11 件**（本文の言いすぎ・誤り 7 件（1・2・4・6・7・8・9）、記録が無かった主張の取り直し 1 件（5）、説明の補足 2 件（3・10）、他の文書の食い違い 1 件（11））と、B の反映に伴う直し（下）。このほか書き手の試験の抜け 5 点（下）。
- 実行の区別: 手元の omc 1.28.0-dev.beta.2 は実行した。omc 1.27.2 は手元に無く、CI の run 52464546783（main の 5520a69。結論は **failure**。落ちたのは `openmodelica` ジョブの 1 件で、`names` のノートの `BrokenFinalRedeclare.Use`。`events` のノートは最後まで動いて全部の照合が通った）のログの写しだけを使った。仕様は 3 か所（[1155]・[1156]・[310]）を取得した（上限 6）。
- 仕様に当たった主張: L1-3 が 10 件、L2-7 が 9 件（`data/language-events-audit-2026-12/spec_checks.csv` の 19 行。判定は合う 15（うち 1 件は出典の節番号を直した）、言い足りない・言いすぎ 4）。数字と事象の数は下の表。

## 確認の範囲

| 見たもの | 方法 | 結果 |
| --- | --- | --- |
| 数字 | 切替の時刻・周期・デューティを `log` の式で、室温と積算時間の厳密解を区間ごとの指数で、滑らかな段を 5 点ガウス・ルジャンドルの畳み込みで、ランプの平衡を二分法で書き（`indep_numbers.py`、書き手の `language_events.py` を使わない）、手元の omc の全行と比べた | 本文・演習の数は全部合う。最大誤差は室温 2.14e-8・積算時間 3.3e-5（4 つの帯の全行）。入切 7・31 倍・13 倍・n × 幅 21〜22・滑らかな段の差 8.7e-6〜2.2e-3（比 4.00002〜4.0011）・平衡 4.0909 と 4.0628・演習の 1426.70 s・4.1667・0.1667・`E` 1190276.19 も合う |
| 事象の数 | `-lv=LOG_EVENTS` で数えた（`omc_probes.py`） | 15 回は、最初の 1 回（1426.70 s、`T < Tlow`）と、7 回の入切の時刻ごとに同じ時刻の事象が 2 回（指摘 3） |
| 版の違い | 手元の統計と、1.27.2 のログの `stats:` の行を並べた | 11 モデルは同じ。違うのは `StepTimeIf`（指摘 7）、`StepTimeNoEvent`（324 刻み・22 棄却。手元は 318・21）、`StepTimeSmooth`（344・18。手元は 342・18） |
| 記録が無かった主張 | 帯の無い切替 `NoBand` を動かした（`omc_noband.py`。子のプロセスを自分の組で起動し、30 秒で止める。ログの大きさに上限） | 指摘 5 |
| 仕様 | [1155] の 8.3.5・8.3.5.1〜8.3.5.4・8.3.6・8.5、[1156] の 3.7.1・3.7.2・3.7.5・3.8.4・3.3、[310] の `-mei`・`-noEventEmit`・`-lv` を取得して読んだ（`spec_checks.csv`） | 引用の多くは合う。合わなかった・言い足りなかったのは指摘 1・2・4・7・8 |
| 段・診断 | 壊した 4 本の `stages`・診断の文を 1.28.0-dev で取り直し、1.27.2 の文と比べた | 本文の文は合う。版の違いは `C*der(T)` の空白と、`BrokenTwoWhens` の検査の最後の行（本文の版の表に足した） |
| 演習 | 6 問の答え | 数字は合う。L2-7-3 の「固定刻みでは、同じ書き方は誤差になります」は記録が無かった（指摘 9 で表を足した） |

## 指摘（確認できたもの）

### 1. L1-3 の「条件の `start` の値にそろえる」（仕様の読みの言いすぎ）

- 場所: `l1-3-discrete-events.md:58`（直す前）。
- 書いてあったこと: 仕様は内部の Boolean の最初の値を条件の `start` の値にそろえるので、開始時に条件が真でも `when` は働かない。
- 事実: 仕様 8.3.5.1 の式は `Boolean b(start = x.start > 2)`、つまり**変数の `start` 属性**で条件を評価する。omc は**実際の初期値**で `pre` を決める。`T(start = 10)` に初期方程式 `T = 0` を足した `ThermoStartMismatch` は、`start` 属性で読めば条件 `T < Tlow`（10 < 3）は偽で、初期値で読めば真。omc は働かず（事象 0、`T` は 0 のまま）、`T(start = 10)` に `T = 10` を足した `ThermoStartMismatchOn` では 15 回の事象。`edge` で受ける形（`IfEdge(lowStart = true)`）は `ThermoNoInit` と同じ動き。
- 直し: 「条件を `start` 属性で評価した値」と書き、`ThermoNoInit` は `start` 属性と初期値が同じ形であること、違う形では仕様の式の読みと omc が食い違ったことを足した。
- 試験: `WhatTheSentencesSay.test_the_start_condition_is_the_actual_initial_value_not_the_start_attribute`。

### 2. L1-3 の「`when` と `if`・`pre` は同じ」（形が違う）

- 場所: `l1-3-discrete-events.md:27-33`（直す前）。
- 書いてあったこと: 仕様は `when` を、条件を `edge` で受ける if 式に `pre` を組み合わせた式と同じと言う。この書き方を `if` と `pre` で書いたのが `ThermoIfPre`。
- 事実: `ThermoIfPre` は `edge` で受けず、条件が真の間は常に代入する形（レベル）。仕様の形（`edge` で受ける）は `ThermoNoInit` と同じで、開始時に真だと働かない。`ThermoIfPre` は最初から加熱する。2 つが全行で同じなのは、`ThermoWhen` に `when initial()` があるため。
- 直し: `ThermoIfPre` が `edge` で受けない形であること、`edge` で受けると `ThermoNoInit` と同じ動きになることを書いた。
- 試験: `WhatTheSentencesSay.test_the_if_pre_form_of_the_page_is_not_the_edge_form_of_the_specification`。

### 3. L1-3 の「15 = 2 × 7 + 1」の中身（補足）

- 場所: `l1-3-discrete-events.md:33`（直す前）。
- 書いてあったこと: 関係式 `T < Tlow` と `T > Thigh` が 1 回の入切ごとに 2 度変わり、最初の上昇で 1 度変わるので 2 × 7 + 1。
- 事実: `-lv=LOG_EVENTS` では、最初の上昇（1426.70 s、`[2] T < Tlow`）が 1 回、7 回の入切の時刻ごとに入切を決めた関係式（`[1] T > Thigh` が 4 回の入切、`[2] T < Tlow` が 3 回の入切）の事象が**同じ時刻に 2 回**。「入切 1 回につき 2 回」は合うが、「2 つの関係式が変わる」ではない。2 回出る理由は読んでいない。
- 直し: `LOG_EVENTS` で見た中身に書き換え、「2 回出る理由は読んでいません」と書いた。用語集の「事象の数」の行（`book/glossary.md:500`）と、ノートの文も同じに直した。
- 試験: `WhatTheSentencesSay.test_15_events_are_one_first_event_and_two_at_each_of_the_seven_switching_times`。

### 4. L1-3 の「1 つの変数に使える `when` は 1 つ」（reinit の範囲）

- 場所: `l1-3-discrete-events.md:41`、`book/glossary.md:499`（直す前）。
- 書いてあったこと: 1 つの変数に使える `when` は 1 つ。
- 事実: 仕様 8.3.6 は「`reinit` は 1 つの **when 方程式**でだけ使える。同じ when 方程式の複数の `when`・`elsewhen` の節に書くのは許される」。omc は 2 つの `when` に同じ変数の `reinit` を書いても誤りにしない（`ReinitTwoWhens` は検査も実行も通り、診断なし。`ReinitElsewhen` と同じ結果）。
- 直し: 「`reinit` を書けるのは 1 つの `when` 方程式（`elsewhen` の枝は数えない）。2 つの `when` に書いても omc は誤りにしませんでした」。用語集も同じ。
- 試験: `WhatTheSentencesSay.test_reinit_in_two_whens_is_accepted_by_omc_and_the_specification_allows_only_one_when_equation`。

### 5. L1-3 の「帯が無いと止まらない」（記録が無かった主張の取り直し）

- 場所: `l1-3-discrete-events.md:54`（直す前）。
- 書いてあったこと: 帯の無い `if T < Ts` 型を 3000 s まで動かしたところ、150 s 待っても終わらず止めた。記録は取っていない。
- 事実: 取り直した。`heater = T < Ts`（`NoBand`、`probes/NoBand.mo`）は、室温が `Ts` に着く 2043.30249579 s（= 4000 ln(10/6)）で、`Chattering detected around time 2043.30249579..2043.30249581 (100 state events in a row …)`、`The zero-crossing was: T < Ts`。30 秒の上限で止めた（結果ファイルは 0 バイト）。`-lv=LOG_EVENTS` を付けると 16 秒で事象が 1,961,985 回、時刻は 2043.30249579 から 2043.30282546 まで（0.0003 s）しか進まず、ログが 200 MB の上限に着いた。
- 直し: 数字を書いて、「ログ付きの 16 s で事象は約 196 万回、時刻は 0.0003 s しか進みません」とした。1.27.2 では動かしていない（【未確認】に書いた）。
- 試験: `WhatTheSentencesSay.test_the_no_band_thermostat_does_not_finish`（記録 `omc_noband.json`）。

### 6. L1-3 の `BrokenLoop`「結果は 600 s の行までしか出ませんでした」（言いすぎ）

- 場所: `l1-3-discrete-events.md:61`（直す前）。
- 書いてあったこと: 20 回の事象の反復で止め、結果は 600 s の行までしか出なかった。
- 事実: 行は 9 つ（0・100・…・400・421.44 が 3 行・600）。421.44 s（= 4000 ln(10/9)）で式が解を持たなくなり、**600 s の行は式を満たさない**（`heater` が 1 のまま `T` が 1.39）。`Simulation terminated due to too many, i.e. 20, event iterations` が `simulate` のメッセージにある。統計の行は無い（1.27.2 のログも同じ）。
- 直し: 「矛盾が始まる 421.44 s より先は、600 s の行も式を満たしません」を足した。1.27.2 の最後の行は次の run で読めるよう、ノートが `LANG-DIAG|BrokenLoop|rows: …` を出すようにした。
- 試験: `WhatTheSentencesSay.test_broken_loop_stops_with_the_event_iteration_limit_and_the_last_row_breaks_the_equations`。

### 7. L2-7 の「`time < t1` は時間事象になります」（実装の質の問題・版）

- 場所: `l2-7-smooth-noevent.md:13`（直す前）。
- 書いてあったこと: 条件が時刻だけで決まる `time < t1` は、根を探す必要のない時間事象になる [1155]。
- 事実: 仕様 8.5 は「`time >= 離散式`・`time < 離散式` が時間事象を起こすのは**実装の質の問題**」とする。omc 1.28.0-dev の `StepTimeIf` は時間事象 1・状態事象 0（`LOG_EVENTS` に `time event at time=6000`）。**CI の 1.27.2 の統計の行は状態事象 1・時間事象 0**（刻み 316・棄却 4 は同じ）。
- 直し: 「時間事象にできます。仕様は実装の質の問題とし、1.28.0-dev は時間事象 1、1.27.2 の統計は状態事象 1・時間事象 0」。版の表に `StepTimeIf` の行を足した。
- 試験: `WhatTheSentencesSay.test_the_step_time_if_event_kind_differs_between_the_versions`、`CiCopy.test_the_statistics_of_1_27_2_are_those_of_the_page_table`。

### 8. L2-7 の出典の「3.7.3 の sqrt の例」（引用の誤り）

- 場所: `l2-7-smooth-noevent.md:73`（直す前）。
- 事実: `der(h) = if noEvent(h > 0) then -c*sqrt(h) else 0` の例は 3.3（Evaluation Order）にあり、8.5 も範囲外の評価を避ける目的で `noEvent` を挙げる。3.7.3 は初等関数の表で、この例は無い。
- 直し: 「3.3 の sqrt の例」。
- 試験: `PagesAndSpec.test_the_sqrt_example_is_cited_from_3_3_not_3_7_3`。

### 9. L2-7 と演習 L2-7-3 の「`noEvent` は壊れない」「固定刻みでは誤差になる」（範囲）

- 場所: `l2-7-smooth-noevent.md:41・45`、`exercises/events.md:47・73`（直す前）。
- 書いてあったこと: 不連続な式に `noEvent` を付けても許容 1e-10 の可変刻みでは壊れない。固定刻みなら誤差になる（数の記録なし）。
- 事実（`omc_probes.json`。最大誤差は全行）: `StepTimeIf`／`StepTimeNoEvent`。`dassl` 許容 1e-10 は 3.2e-9／4.2e-9、1e-6 は 1.1e-5／1.0e-5、1e-3 は 9.1e-3／3.4e-2、0.1 は 0.13／1.05。`euler` は 6000 s が出力の格子に載る 120 区間で 4.6e-2／4.6e-2、載らない 83 区間で 6.8e-2／0.24。`rungekutta` は 3.5e-10／1.1e-4（83 区間は 3.2e-10／3.5e-5）。折れ点だけで連続な `RampIf`／`RampNoEvent`: 可変刻みは同じ大きさ（1.0e-9／2.3e-9、1e-3 で 3.4e-3／3.0e-3）、`euler` は同じ（5.1e-2）、**`rungekutta` は 3.1e-9 と 1.1e-6**（`noEvent` が連続な折れ点でも固定刻みの精度を落とす）。
- 直し: 範囲を本文に書き、2 つの表（2 つの版の統計、許容・刻みを変えた最大誤差）を足した。「付けてよい: 連続な式」の項に、固定刻みの RK4 では連続な折れ点でも誤差が増えることを足した。演習の答えは L2-7 の表を指す形にした（演習の本文の数は増やさない）。
- 試験: `WhatTheSentencesSay.test_the_noevent_range_table_of_l2_7_is_the_recorded_one`。

### 10. `ThermoCount` の警告が本文に無い（補足）

- 事実: `ThermoCount` は実行の段で `Warning: The initial conditions are not fully specified.`（`heater` に `start` が無い）を 2 つの版で出す。`heater(start = false, fixed = true)` を足した `ThermoCountFixed` は警告が消え、`nOn` は 3 のまま（omc は開始時に条件が真の `when` を働かせない）。
- 直し: 版の表に行を足した。
- 試験: `WhatTheSentencesSay.test_the_count_warning_is_in_both_versions_and_the_page_says_so`。

### 11. 用語集とノートの文言の食い違い（他の文書）

- 場所: `book/glossary.md:499・500`、`src/marimo/dd_language_events.py:38・164・171・196`（直す前）。
- 事実: 用語集の「事象の数」の説明（関係式が変わるたびに 1 回）は指摘 3 と、「`reinit` を書ける `when` は 1 つ」は指摘 4 と食い違う。ノートの「それまでは未実行」と「列が在れば見る」は、B の反映（1.27.2 を動かした）で事実と食い違う。
- 直し: すべて同じ事実に揃えた。

## 補足の確認（直さなかったもの）

1. `ThermoWhen` と `ThermoIfPre`・`ThermoStartOn` は全行で同じ（差 0。統計も同じ）。
2. 最初の上昇の事象は 1426.70 s（= 4000 ln(10/7)）で、演習 L2-7-1 の 1426.70 s と同じ式。
3. `smooth(0, …)` だけの `RampSmooth0` は事象 0、`RampIf` は 1。`noEvent` を併用していない（`RampSmooth0.mo` の式に `noEvent` が無い）。
4. 仕様の `when` の中の式の形、入れ子の禁止（8.3.5.2・8.3.5.3）、二重の `when` の禁止（8.3.5.4）、`pre`・`edge`・`change`・`initial()`（3.7.5）、`abs`・`sign`（3.7.1）、`noEvent`・`smooth`（3.7.5）、`-mei` の既定値 20 は本文のとおり。
5. 1.27.2 のログに在った壊した 3 本の診断の鍵の語は 1.28.0-dev と同じ。違うのは `C * der(T)` の空白と、`BrokenTwoWhens` の検査が `completed successfully` と数だけ（1.28.0-dev は最後に `Error: The model has 1 equation(s) too many.` を足す）こと。どちらも結果は出ない。
6. `StepTimeSmooth` の `h` を 25・50・200・400 にした分と、帯 4.4〜4.6・4.45〜4.55 は 1.27.2 で動かしていない（CI のノートが動かすのは `h = 100` と帯 3〜6・4〜5 だけ）。

## 書き手の試験の抜け（足した試験 `tests/test_language_events_audit.py`、31 件）

1. 切替の時刻・デューティ・入切の数 n・事象の数 2n+1 を、独立の閉じた式で全行と比べていない（書き手は `language_events.py` の同じ式を使う）。
2. 「15 = 2 × 7 + 1」の中身を `LOG_EVENTS` で見ていない。
3. `when` の開始時の扱いが `start` 属性と初期値で食い違うこと、`edge` の形、`reinit` を 2 つの `when` に書く形を動かしていない。
4. `noEvent`・`smooth` の主張が、許容誤差と刻みの範囲を変えて動かした記録に当たっていない。`StepTimeIf` の事象の種類が版で違うことも拾えていない。
5. 1.27.2 の csv に必須の列が在ること（無ければ main の `openmodelica` ジョブが赤くなる）、run の台帳、ページが run の結論を正しく書くこと。書き手の試験 2 件（「`1.27.2 では未実行` を含むこと」「必須でない列」）は、B の反映に合わせて直した。

## B: CI の omc 1.27.2 の反映

- 写し: `data/language-ci-1272/diag_run52464546783.csv`（`events` の 18 モデル、帯を変えた 1 ラベルを含む 19 ラベル、105 行、列は `model,line,text`）と、同じフォルダの `provenance.md` の節。取り出しの道具は `data/language-events-audit-2026-12/extract_ci_1272.py`（S262 の道具を読んで、`events` のモデルだけを通す形にした）。
- run の事実: main の 5520a69。結論は **failure**。落ちたのは `openmodelica` ジョブの `names` のノートの 1 件（`BrokenFinalRedeclare.Use`）だけで、`events` のノートは先に動いて通った。`core` は成功。`ci_runs.csv` に 1 行（`failure,15,openmodelica:failure;precice:skipped`）、`ci_jobs.csv` に 15 行。
- 版の同じ・違う: 統計は 11 モデルで手元の 1.28.0-dev と同じ。違いは `StepTimeIf` の事象の種類、`StepTimeNoEvent`・`StepTimeSmooth` の刻みと棄却、`C * der(T)` の空白、`BrokenTwoWhens` の検査の最後の行。
- 離散の変数の列: `heater`（`ThermoWhen`・`ThermoIfPre`・`ThermoStartOn`・`ThermoNoInit`・`BrokenLoop`）、`nOn`・`nSwitch`（`ThermoCount`）、`nReset`（`ThermoReinit`）は 1.27.2 の csv に在り、値も合った（STRICT の許容 0 の照合が通った）。このため `_dd_language.py` の `events` の節で、4 つの変数を「在れば見る」から必須に戻した。他の列（`E`・`T`・`onTime`・`P`・`x`）はもともと必須で、CI の csv に在る。
- 締めた検査: `CiCopy.test_every_required_column_of_the_strict_checks_is_in_the_1_27_2_csv`（16 ラベルの列）、`test_the_strict_events_section_has_no_optional_discrete_column_any_more`。
- 見えていない値（次の run で読む）: 通った照合の値はログに出ない（`require` は落ちたものだけを並べる）。`ThermoNoInit` の行数・最後の時刻・`T` の最大と、`BrokenLoop` の行数・最後の時刻・`T` を、ノートが `LANG-DIAG|…` の行に出すようにした。
- 字数: L1-3 3467 → 3997、L2-7 2874 → 3423（`prose_chars`。上限 4000。本文の文は削っていない）。

## 再現

- 独立の計算: `.venv/bin/python data/language-events-audit-2026-12/indep_numbers.py`（標準ライブラリだけ。`indep_numbers.csv` を書く）。
- 手元の omc: `omc_recheck.py`（25 通り。`-lv=LOG_STATS`）、`omc_probes.py`（`start` 属性・`reinit`・`LOG_EVENTS`・許容と刻みを変えた表）、`omc_noband.py`（`NoBand`。時間・ログの大きさに上限）。`TMPDIR` はリポジトリの中に向ける。
- 試験: `.venv/bin/python -m unittest tests.test_language_events_audit`（31 件、omc・通信なし）。
