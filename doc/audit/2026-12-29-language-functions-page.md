# 監査: 「Modelica 言語と道具」の `arrays` の L2-2「関数の規則」

- セッション: S271（2026-12-29）。監査役は書き手とは別（書き手の試験の合格は根拠にせず、数字を別の厳密解で数え直し、本文の主張を仕様の原文と手元の omc の実験で確かめた）。
- 対象: `book/deep-dive/language/l2-2-functions.md`、演習 `exercises/arrays.md` の L2-2（問 3・答 3）、モデル `src/Modelica/language-experiments/arrays/` の `Fn*`・`BrokenFn*`・`WarnFnImpure`（25 本）、記録 `data/language-arrays/l22_*`、`_dd_language.py` の L2-2 の節、書き手の試験 `tests/test_language_arrays_l22.py`（45 件）。
- 確認できた指摘: **5 件**（本文の【未確認】を事実に変えたもの 3 件（1〜3）、根拠の足りなさ 1 件（4）、書き方の誤解を呼ぶ点 1 件（5））。このほか、直さずに報告する点 6 つ（下）と、書き手の試験の抜け 7 点。
- 実行の区別: 手元の omc 1.28.0-dev.beta.2 は実行した（モデル 25 本の再実行と、足した実験 4 つのモデル群）。omc 1.27.2 は手元に無く、CI の run 52475830341・52487171643（どちらも main。後者は 15 ジョブ成功）のログの写しだけを使った。仕様は原文の HTML を 3 章分取得した（12 章・3 章・11 章。上限 6。`curl -sL`）。

## 確認の範囲

| 見たもの | 方法 | 結果 |
| --- | --- | --- |
| 数字 | 書き手の `arrays.py` を使わず、別に書いた厳密解（`indep_fn.py`。一次系の閉じた式、折れ線の入力の区間ごとの解）で 17 モデルの omc の結果の全部の行を測り直した | 独立の 68 行のうち、ページ・演習が書く数字はすべて合う（壁の G 1.631・5.091、時定数 12262・3929・13440・3360、最大誤差 1.1e-10 ほか、`psat` 3 つ、ベクトル化 4.2e-10、補間 8.1e-10、導関数の表の 5 つの Q、`FnRecordCopy` の 0.47 K）。比べた許容は有効数字 2 桁（ページの丸め） |
| 式と変数の数 | `checkModel` を 17 モデルに | 手計算の予測（`l22_counts.csv`）と全部同じ |
| 仕様 | 12 章（12.2・12.3・12.4.1・12.4.3〜12.4.6・12.6・12.7・12.7.1・12.8）、3 章（3.6.7・3.7.2・3.8.4・演算子 3.21）、11 章（11.1・11.2.1）を原文で読み、本文の 23 の文を 1 つずつ照らした（`spec_checks.csv`） | 合う 18、一部合う 1、節が見つからない 1、仕様より手元の omc が緩い 2、仕様に手元の omc が従わない 1 |
| 手元の実験 | 事象の数・record の書き換えの形 8 つ（パラメータと変数）・導関数の作られ方（生成された C）・`smoothOrder`・ベクトル化の大きさ・式と変数の数（`omc_probes.py`、`probes/`） | 下の指摘 1〜4 と、直さずに報告する点の根拠 |
| CI の写し | run 52487171643 の `openmodelica` のログから L2-2 の 25 モデルを写した（`data/language-ci-1272/diag_run52487171643.csv`、107 行） | 前の写し（run 52475830341）との差は `FnHoldExt` の `rows:` の 1 行だけ |

## 指摘（確認できたもの）

### 1. `time` が関数で禁じられる根拠（【未確認】→ 事実）

- 場所: `l2-2-functions.md:35`（修正前は【未確認】と書いていた）。
- 事実: 12.2 の禁止の一覧（`der`・`initial`・`terminal`・`sample`・`pre`・`edge`・`change`・`reinit`・`delay`・`cardinality`・`inStream`・`actualStream`・`when` 文）に `time` は無い。一方、3.6.7 は `time` を「すべてのモデルとブロックで使える組み込み変数」と定め、関数は含まない。関数での使用を禁じる文は 12 章・3 章の読んだ節に見つからない。
- 直し: 「3.6.7 が `time` を使える場所をモデルとブロックと書く [1237]。禁止の一覧に `time` は無く、禁じる文は見つかりませんでした」。出典 [1237] を足した。
- 試験: `SpecChecks.test_time_is_decided_by_chapter_3_and_the_unconfirmed_note_is_gone_from_the_body`。

### 2. 「関数の中の `if` や比較は事象を作らない」を、数えた値に（読んだだけ → 測った）

- 場所: `l2-2-functions.md:35`。
- 事実: `LOG_STATS` の事象の数。関数に `if`（`time` と状態への条件）を入れると 0 回。同じ `if` をモデルに書くと、`time` への条件で時刻の事象 2 回、状態への条件で状態の事象 1 回。**`GenerateEvents = true` を付けた関数も 0 回**で、仕様 12.8 の「通常どおり事象を作る」に手元の omc は従わない。
- 直し: 本文に測った回数と、`GenerateEvents` を付けても 0 回を書いた。
- 試験: `Probes.test_if_inside_a_function_makes_no_event_and_the_same_if_in_the_model_does`、`test_generate_events_true_does_not_make_events_in_this_version_although_the_specification_says_it_does`。

### 3. record の 1 要素の書き換えが効かない形（原因【未確認】→ 形の表と仕様の読み）

- 場所: `l2-2-functions.md:41`、よくある誤り（99 行）。
- 事実: 8 つの書き方を、パラメータの record と、`d` が時間で変わる変数の record の両方で動かした（結果は同じ）。**出力 `half` に全体を代入してから 1 要素を変える形は、どれも効かない**（`half := lay; half.d := lay.d / 2`、`output Layer half = lay` のあとの代入、`half := lay; half.d := half.d / 2`、さらに別の要素への代入を足した形）。全要素を 1 つずつ代入する形、局所変数 `tmp` で変えてから `half := tmp` と渡す形、生成関数の形は効く。先に `d` を変えて後で全体を代入する形は、仕様でも `d` が上書きされるので 14（効かないのが正しい）。11.2.1 は式の値を component-reference の指す変数に格納すると書くので、`half := lay; half.d := …` は G = 28 になるはずで、手元の omc の 14 は仕様の読みと食い違う。
- 手元の omc の側の手がかり: 効かない形ではバックエンドの最初の式の表示の時点で、すでに `thin.d = conc.d`（関数の呼び出しが消えている）。効く形のうち `B`・`D` は呼び出しが残り、`E` は `thin.d = 0.5 * conc.d` と展開される。**どの段で落ちたかは未確認で、omc の不具合と決めてはいない**。
- 直し: 本文は「仕様の読みでは 28 のはずで食い違い」と、効く形・効かない形を書き、出典の節に表を置いた。よくある誤りは「生成関数か局所変数で作ります」に。
- 試験: `Probes.test_the_record_copy_forms_that_work_and_that_do_not`、`test_the_page_table_of_the_record_forms_is_the_probe`、`test_the_first_dump_of_the_back_end_already_has_no_call_for_the_failing_form`。

### 4. 「omc が微分した」の中身（根拠の足りなさ）

- 場所: `l2-2-functions.md:68`、演習の答 3。
- 事実: 生成された C を読むと、`FnHoldSmooth` は関数が展開され、導関数は式 `2.18e-4 cos(7.27e-5 time)` として作られた（関数の呼び出しは残らない）。`FnHoldRamp`・`FnHoldExtDer` は書いた導関数（`ramp_der`・`erfC_der`）を呼ぶ。`FnHoldNoDer`・`FnHoldInterp` と、`smoothOrder = 1` を付けた同じ ramp は、omc が作った `$DER$` の関数を呼ぶ。`external` の erf は `smoothOrder = 2` を付けても止まる（12.7 は `smoothOrder` を Modelica で書いた関数に勧めるので、仕様とは矛盾しない）。
- 直し: 本文に「`smoothOrder = 2` を付けた `external` の erf も止めました」を足し（元は「この実験は `smoothOrder` を書いていません」）、出典の節に作られ方を書いた。
- 試験: `Probes.test_how_the_differentiated_function_was_made`。

### 5. 飽和水蒸気圧の係数の出どころ（誤解を呼ぶ書き方）

- 場所: `l2-2-functions.md:45`。
- 事実: 「係数は hvac の L2-1 の組」とあったが、名前つきの呼び出しは a = 17.27・b = 237.7（Tetens の組）に p0 = 611.2 Pa（Sonntag の 6.112 hPa）を組み合わせた値で、位置の呼び出しの p0 = 600 はどの表にも無い。
- 直し: 「a・b は hvac の L2-1 の 2 組、p0 = 600 は仮の値。式の精度は主題外」。数字は変えていない。

## 直さずに報告する点

1. `FnUnset`（出力が全経路で代入されない関数）は、手元の omc が診断なしで通す。12.4.4 は未初期化の変数を使う・返すのは誤りとし、静的に調べることを勧める（recommended）。本文は触れず、記録とノートにだけある。
2. ベクトル化で大きさの違う 2 つの配列（`add({1,2,3}, {10,20})`）を、手元の omc は検査も翻訳も通し、`{11, 22, 3}` を出す。12.4.6 の 4 番目の手順では不正な呼び出し。出典の節に 1 行書いた。
3. 純粋な関数から `impure` の関数を呼ぶと、仕様は呼べる場所を列挙する（12.3）が、手元の omc は警告だけで通す（本文は「警告 1 つで結果は出ました」と、そのとおりに書いている）。
4. `FnHoldExt` の 1.27.2 の `Q` は、ログの値では `|Q|` が C × 4 / 3600 = 111.111 W に等しい（4 は `T` の 18〜22 K の幅、3600 s は erf の引数の尺度）という式の形しか読めない。何個の値を取るか・符号が変わる時刻・`C der(T)` との差はログに無い。ノートが次の run から `FnHoldExt|Q rows:`・`Q samples`・`max |C der(T) - Q|` の行を出す。同じ 111.111 は `FnHoldRamp` の傾きの区間の `Q` でもあるが、偶然の一致と見て、1.27.2 が導関数を取り違えた説明にはしていない。
5. 手元の omc のコマンドラインの設定（`-d=noinlineFunctions`、`--preOptModules-=normalInlineFunction`、`--postOptModules-=lateInlineFunction`、`--frontendInline=true`）を足しても、`half := lay; half.d := …` の結果は変わらなかった（作業用の実行で、記録には残していない。バックエンドの最初の式の表示ですでに `thin.d = conc.d` なので、上の段の問題と読める。未確認）。
6. 本文を 3998 → 3980 字に収めるため、地の文 1 文（ベクトル化と配列・record を返す関数は結果が出たときだけ値を見る）と、診断の文面 2 つ（`BrokenFnInput`・`BrokenFnEq` の本文の引用。表に `BrokenFnSlot` を足して、どれも表にある）を削った。意味は表と「数値例」の節に残る。

## 試験の抜け（書き手の `tests/test_language_arrays_l22.py`）と、足した試験

書き手の試験が見ていなかったこと:

1. 本文の主張のうち、仕様を読んだだけの 3 点（事象、`time`、record の書き換え）を実験で確かめていない。
2. record の書き換えは結果の値（G = 14）を固定するだけで、どの書き方なら効くかを見ていない。
3. 導関数がどう作られたか（展開・書いた導関数・omc の生成）を見ていない（「結果が出た」と「Q が厳密」だけ）。
4. 厳密解は `arrays.py` のものを RK4 と比べる形で、別の書き方の厳密解（区間ごとの解）で omc の全部の行を測り直していない。
5. 式と変数の数は記録の値を予測と比べるだけで、今の omc で数え直していない。
6. 1.27.2 の `FnHoldExt` の `Q` の値の形（最小・最大・厳密解の範囲）と、演習の数字（27857 s、1.3547 倍など）。
7. `smoothOrder`・ベクトル化の大きさの違い・ノートの新しい `LANG-DIAG` の行。

足した試験: `tests/test_language_functions_audit.py` に **32 件**（独立の数字 8、手元の実験 9、仕様 4、CI の写し 4、ノート 4、ページと記録 3）。書き手の試験は 2 件を書き換えた（run の番号の集合に 52487171643 を足す、`time` の【未確認】の断定を事実の文に）。検査を弱めてはいない。
