# 監査: 「Modelica 言語と道具」の `names` の 2 ページ（L2-3・L2-4）

- セッション: S267（2026-12-29）。監査役は書き手とは別（書き手の試験の合格は根拠にせず、数字・平坦化した式・段・位置・仕様の引用を自分で確かめた）。
- 対象: `book/deep-dive/language/` の `l2-3-name-lookup.md`・`l2-4-inner-outer.md`、演習 `exercises/names.md`、ノート `src/marimo/dd_language_names.py`（共通部 `_dd_language.py` の `names` の節）、モデル `src/Modelica/language-experiments/names/`（15 ファイル）、記録 `data/language-names/`・`data/language-names-fig/`、`src/Python/language/names.py`、用語集 5 項目、台帳の [1170]〜[1172]。
- 確認できた指摘: **5 件**（本文の言いすぎ 2 件（1・2）、本文の根拠の足りなさ 2 件（3・4）、台帳の読んだ範囲 1 件（5））。このほか、直さずに報告する 4 点と、試験の抜け 6 点（下）。
- 実行の区別: 手元の omc 1.28.0-dev.beta.2 は実行した。omc 1.27.2 は手元に無く、CI の run 52470382787（main の a26de6c、15 ジョブすべて success）のログの写しだけを使った。値はこの run のログに無い（下の「版」）。仕様は原文の HTML を 5 節取得した（上限 6。`curl -sL`）。

## 確認の範囲

| 見たもの | 方法 | 結果 |
| --- | --- | --- |
| 数字 | 探索の解釈器（5.3.1 の順を手で書いた。`names.py` を使わない）で 15 の探索モデルの値を出した。部屋のモデルは `expm1` の形の厳密解を、手元の omc の全行と、`inner_profile.csv` の 102 行と比べた（`indep_numbers.py`） | 44 行で問題 0。ページの値（roomA 9.93262053、annex 19.8652411、roomB・EachWall・DeclModifier 9.17915001、ConstrModifier 9.81684361、ZoneOffset 14.8989308）、最大誤差 1.98e-9・3.97e-9、`Nested` の 8/8 はすべて合う。比べる許容は、ページと csv が有効数字 9 桁なので 6e-9（ページ）・1e-7（csv）にした |
| 平坦化した式 | `instantiateModel` を 8 モデルに（`omc_probes.py`） | `annex.room.wall.Tb = annex.site.Tout`、`roomA.wall.Tb = site.Tout`、`zone.site.Tout = 0.0`（`InnerOuterBare`）、`zone.site.Tout = site.Tout + 5.0`（`InnerOuterOffset`）。本文の「近い inner を読む」と「inner outer は新しい宣言」に合う |
| 段と位置 | 壊したモデル 11 本と `NoInner` の `stages` を取り直した（`omc_recheck.py`） | 10 本は検査と実行の段が `Error:`。`BrokenEachOrder` は読み込みの段（文法）。`NoInner` は警告で結果が出る。`BrokenRedeclareType` の位置は 35:5-35:25（`Room` の行）、`BrokenInnerType` は 34、`BrokenConstrainedAccess` は 41（`Use`）、`BrokenFinalRedeclare` は 41:15-41:39（`Use` の置換の行）。「最初のエラーが原因」は `BrokenAmbiguous`・`BrokenQualifiedClash`・`BrokenEachOrder` で確かめた |
| 仕様 | [1170]〜[1172] の 5.3.1・5.3.3・5.4・5.5・7.3.2・7.3.3 と、足した [1222]（6.2・6.3.2・6.4）・[1223]（付録 A.2.5）を取得して読んだ。本文の 26 の文を 1 つずつ照らした（`spec_checks.csv`） | 合う 20、一部合う 5、節が見つからない 1、合わない 0（言いすぎの 2 件は「一部合う」に入れた） |
| 手元の実験 | 仕様に答えの無い 5 点を、別のモデルで確かめた（`probes/`、`omc_probes.json`） | 下の指摘 1・2・3・4 の根拠 |
| CI の写し | run 52470382787 の `openmodelica` のログから `names` の 36 モデルを写した（`data/language-ci-1272/diag_run52470382787.csv`、178 行） | 式と変数の数は手元と同じ。10 本の壊したモデルの鍵の語と位置も同じ。`BrokenFinalRedeclare` は止まらず結果が出た |
| 演習 | 答えの数字と文 | L2-4-1(c) に指摘 1 と同じ言いすぎがあった |

## 指摘（確認できたもの）

### 1. L2-4「`redeclare` したあと、宣言に書いた修飾は消える」（言いすぎ）

- 場所: `l2-4-inner-outer.md:52` と、よくある誤り（68 行）。演習 `exercises/names.md` の L2-4-1(c)、用語集の制約の型の項も同じ。
- 書いてあったこと: 宣言に書いた `G = 80` は替えたあとで消える。残るのは `constrainedby` に書いた修飾だけ。
- 事実: 7.3.2 は、制約の節が無いとき、宣言の修飾が以降の置換に引き継がれると書く（例 `B a(x = 1, y = 2)`）。手元の omc も `constrainedby` を書かない `DeclNoConstr`（`replaceable Plain wall(G = 80)`）で `G = 80` を残した（10000 s の `room.T` は 9.8168436 K。`constrainedby` を書いた `DeclModifier` は 9.17915001 K）。
- 直し: 「`constrainedby` を書いたときは、その修飾だけが残る。書かないときは宣言の修飾が残る」。演習の答えと用語集も揃えた。
- 試験: `ProbesOfTheAudit.test_without_constrainedby_the_modifier_of_the_declaration_stays_after_a_redeclare`。

### 2. L2-4「配列には `each` を付ける」（言いすぎ）

- 場所: `l2-4-inner-outer.md:52`。
- 事実: `each` を付けずに配列の要素を `redeclare` しても、手元の omc は 2 室とも替えた（`EachForms.NoEach` で 2 室とも 9.17915001）。仕様の文法（A.2.5）は `redeclare [ each ] [ final ]` の順で、`each redeclare` と `redeclare final each` は構文エラー（omc も同じ。`FinalEach`）。`redeclare final` は受け付けられ、書き手の【未確認】は確かめられた。
- 直し: 「付けなくても手元の版は 2 室とも替えました」と書き、語順は 1 文で書いた。
- 試験: `test_each_is_not_needed_by_omc_and_the_grammar_order_is_redeclare_each_final`。

### 3. L2-3「これは最後の 2 行が示す」（根拠の足りなさ）

- 場所: `l2-3-name-lookup.md:35` の周辺。
- 事実: 最後の 2 行（`QualifiedBeatsUnqualified`・`LocalBeatsUnqualified`）が示すのは、修飾つき import が `.*` に勝つことと、宣言が `.*` に勝つこと。宣言が修飾つき import に勝つ順は `ImportClash` が示す。
- 直し: 「最後の 2 行と `ImportClash` が示します」。

### 4. L2-3 の同名の import と、【未確認】の残し方（根拠の足りなさ）

- 場所: `l2-3-name-lookup.md:63` の `ImportClash` の段落。
- 事実: 5.3.1 と 13.2.2 に、import とローカルの宣言が同名のときを禁じる文は無い。探索の順で宣言が先に見つかる。同名の import どうしは `.*` どうしなら 5.3.1 が「その名前を探したとき」の誤りとし、修飾つきどうしは 13.2.2 が読まなくても禁じる。omc はどちらも名前を読んだときだけ止める（`ImportsStar`: `.*` の同名と、読まない修飾つきの同名は結果が出た）。
- 直し: 本文の【未確認】を事実の文に直し、omc が仕様より緩い点を 1 文で書いた。出典の節に節番号を書いた。

### 5. 台帳の読んだ範囲（記録の誤り）

- 場所: `doc/research/sources-book.json` の [1170]〜[1172]（`read_level` が `summary`）。
- 事実: 書き手は要約で読んでいた。今回、原文の HTML を取得して該当の節を読んだ。
- 直し: `read_level` を `partial`、`checks` に確認日と節を追記。足した [1222]・[1223] も `partial`。`book/references.md` の〔区分〕と件数の表も揃えた（一部 115 → 120、要旨 210 → 207、合計 761 → 763）。

## 版（omc 1.27.2 と 1.28.0-dev.beta.2）

- 同じだった点: 壊したモデル 10 本の鍵の語・行・列の位置。正しいモデルの式と変数の数。列（`Iy`・`y`・`z`・`yp`・`yc`、部屋のモデルの `room.T` など）。`NoInner` の警告の文。
- 違った点: `BrokenFinalRedeclare` だけ。1.28.0-dev は止め、1.27.2 は止めなかった（検査は診断なしで `completed successfully`、結果が出た）。
- ログから分からないこと: 1.27.2 の値（ログには列の名前だけで値が無い）。値の一致はノートの STRICT が合わなければ落ちる仕組みで run が success だったことからの推論で、ログに値は無い。`BrokenFinalRedeclare` の `room.T`（置換が効けば 9.17915001 K、効かなければ 9.93262053 K）はノートに足した `LANG-DIAG|BrokenFinalRedeclare.Use|room.T last: …` の行が、次の run のログで示す。ページには値を書かない。
- 変えたこと: 版で変わる形の列（`Iy`・`zone.room.T`・`IkShown` など）は、1.27.2 に列があり値が合ったので、必須にした。`BrokenFinalRedeclare` の列は任意のまま。

## 直さずに報告する点

1. 仕様の 6.4 は transitively non-replaceable の型に余分な要素を許さないと書くが、5.4 の注は `inner` が `outer` の一部だけを持ってもよいと書く。omc は余分な要素を持つ `SubtypeInner` を受け付ける。本文はこの形を使っていないので触れていない。
2. 13.2 は encapsulated のクラスから他のパッケージへ行く方法は import だけと書くが、5.3.3 は先頭の点を許す。本文は 5.3.3 に従い omc で確かめた。出典の節に書いた。
3. 5.3.1 の「囲むクラスの参照は定数に限る」という規則は、本文に無い（`names` のモデルは使っていない）。
4. 用語は 06 章が拘束型、このページと用語集が制約の型。用語集の項に「06 章は拘束型と呼ぶ」を足したが、06 章は直していない。

## 試験の抜け（書き手の `tests/test_language_names.py`）と、足した試験

書き手の試験が見ていなかったこと:

1. 版で変わる形の列は、結果が出たら比べる形ではなく、列が無くても落ちない形だった（1.27.2 に列があると分かったので、落ちる形にした）。
2. 平坦化した式を見ていない（どの `site.Tout` を読んだかは、値の一致だけだった）。
3. 壊したモデルの段（読み込み・検査・実行）と、診断の位置が行の範囲まで決まっていない。
4. 手元の実験（宣言の修飾・同名の import・`each`）が無く、本文の言いすぎを見つけられなかった。
5. 1.27.2 の写し（清潔さ・式と変数の数・鍵の語と位置・列）と、run の台帳。
6. 本文の字数の上限と、台帳の読んだ範囲。

足した試験: `tests/test_language_names_audit.py` に **31 件**（独立の数字 3、平坦化した式 5、段と位置 6、手元の実験 4、CI の写し 6、ノート 2、ページと台帳 5）。書き手の試験は 2 件を書き換えた（本文の【未確認】の断定、run の番号を本文に書かない規則を「出典の節にだけ書く」に）。
