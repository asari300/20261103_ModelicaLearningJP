# 監査: 「Modelica 言語と道具」の `annot` の 3 ページ（L1-4・L2-5・L3-4）

- セッション: S281（2026-12-29）。監査役は書き手とは別（書き手の試験の合格は根拠にせず、数字を自分で計算し直し、仕様と手引きを原文で読み直し、手元の omc で組み合わせを足した）。
- 対象: `book/deep-dive/language/` の `l1-4-annotations.md`・`l2-5-units-displayunit.md`・`l3-4-documentation.md`、演習 `exercises/annot.md`（9 問）、モデル `src/Modelica/language-experiments/annot/`（25 本）、記録 `data/language-annot/`、`src/Python/language/annot.py`、ノート `src/marimo/dd_language_units.py` と `_dd_language.py` の annot・doc の節、書き手の試験 `tests/test_language_annot.py`（65）・`tests/test_language_documentation.py`（43）。
- 確認できた指摘: **8 件**（ページの欠け・言いすぎ 5 件（1〜5）、ページの数値の丸め 1 件（6）、ノートの緩い照合 1 件（7）、書き手の試験が古い文面を固定していた 1 件（8））。
- 実行の区別: 手元の omc 1.28.0-dev.beta.2 は実行した（`omc_probes.py`、約 85 秒、8 組）。omc 1.27.2 は手元に無く、CI の run 52521479302（main の 7fc973f、15 ジョブすべて success）のログの写しだけを使った。仕様は 4・18・19 章、手引きは Compiler Flags・Simulation Flags・Scripting API を取得して読んだ（取得 6 回、すべて 200）。MSL は手元の `~/.openmodelica/libraries/` の読み取りだけ。

## 確認の範囲

| 見たもの | 方法 | 結果 |
| --- | --- | --- |
| 数字 | 厳密解を `annot.py` を使わずに書き直した（`indep_numbers.py`: `expm1` の閉じた形、Runge-Kutta、Euler の写像の閉じた形、`.mo` の文字列の自前の走査）。手元の omc の全行（102 行）と比べた | 全部合う。室温の最大誤差 4.77e-9、Euler の旗 0.0939351876 度（4000 s）・`Qloss` 4.6968、`Q` = 1000 の 19.8652、単位の室 294.1018 K・33.9661 K・-11966.11 W・差 260.1357 K、`DocRoom` の `info` 511・`revisions` 83 文字とタグの数、`BrokenDoc` の誤りの位置 14:54 |
| 仕様 | 3.6 の 4・18・19 章を取得して読んだ（`spec_checks.csv` に引用 43 行） | 引用は合う。足りなかった文は指摘 1・4 |
| 手引き | 1.27 の Compiler Flags・Simulation Flags・Scripting API | `getDocumentationAnnotation` の欄名は `revision`（単数）。`--checkModel` は 1.27 の一覧に無い |
| MSL | `UsersGuide/Conventions.mo` の行番号を 10 か所確かめた | `554`・`557`・`103`・`106`・`232`・`233`・`300`・`302`・`579`・`1416`、`package.mo:5` が合う |
| 演習 | 9 問の答えを自分の数字と比べた | 全部合う。直さない |
| 1.27.2 | run 52521479302 の `openmodelica` ジョブのログ（3862 行の `LANG-DIAG`）から 9 ラベルを写した（`data/language-ci-1272/diag_run52521479302.csv`） | API の戻り値は手元と同じ。違う所は `BrokenDoc` の 1 行（下） |

## 手元の omc で足した組み合わせ（1.28.0-dev.beta.2）

| 組み合わせ | 結果 |
| --- | --- |
| 関数の引数に W を K の引数へ（`UFunBad`）、`der(T)` を K の変数へ（`UDerBad`）、熱容量を J と宣言（`UDerCap`）、K の変数を W の式に足す（`UConstK`）、W を `unit = "1"` の変数へ（`UOneBad`） | 旗なしの検査（checkModel）でも警告。旗ありの実行でも警告。結果は出る |
| 数 5 を足す（`UConstLit`）、単位の無いパラメータを足す（`UConstNoUnit`）、K の変数の `exp`（`UExpK`）、K の差を `degC` の変数へ（`UDegC`）、対照 4 本 | 警告なし |
| `uses(3.2.3)` を MSL 4.1.0 の読み込み後に | 変換スクリプトの警告（ページが書いていた形） |
| `uses(3.2.3)` を何も読み込まずに | 警告なし。`Automatically loaded package Modelica 3.2.3` の通知 |
| `uses(9.9.9)` を何も読み込まずに | `Skipped loading package Modelica (9.9.9)` の通知。検査は通る |
| 3.2.3 を先に読み込み `uses(4.1.0)` | `4.1.0 is newer than 3.2.3` の警告 |
| `saveModel` で保存 | `__Acme_tool`・`__Acme_plot` が元の形のまま残る（仕様 18.1 の要求） |
| `--ignoreSimulationFlagsAnnotation=true` | Euler の誤差が 0.094 → 4.8e-9、統計の出力なし |
| `--ignoreCommandLineOptionsAnnotation=true`（`UnitCheckBad`） | 実行の段の警告だけ消える。検査の段の警告は残る |
| `--checkModel=true` だけ／`--unitChecking=false` と `checkModel` | 前者で `instantiateModel` も警告。後者でも `checkModel` は警告 |
| `__OpenModelica_infoHeader` を `Documentation` に | 3 つ目の文字列に入る。名前の一覧に出る |
| `figures`、`<html>` で始まらない `info` | 診断なしで受け取る。`figures` は 3 つ組に入らない。`info` は書いたとおり返る |
| 存在しないクラス | `{"", "", ""}`、`getErrorString()` は空 |

## 指摘（確認できたもの）

### 1. L1-4 の `uses` は、読み込みの順で結果が変わる（欠け）

- 場所: `l1-4-annotations.md` の「旗と uses」（直す前の末尾の 1 文「この実行は、MSL 4.1.0 を先に読み込む手順での結果です」）。
- 事実: 上の表のとおり、読み込みの順で警告が出る・出ない・通知だけ、に分かれる。どれも検査は通り、MSL の部品を使わないので結果は同じ。1.27.2 の警告の文は 4.1.0 を先に読み込む順で同じ（ほかの順は手元だけ）。
- 直し: 5 通りの順を短く並べ、1.27.2 は 1 つの順だけと書いた。
- 試験: `UsesAndVendor`（4 件）。

### 2. L1-4 の「L3-4（準備中）」が 2 か所（古い記述）

- 場所: 直す前の 25 行目と 69 行目。L3-4 は出来ている。
- 直し: `[L3-4](l3-4-documentation.md)` のリンクに。
- 試験: `PagesAfterTheAudit.test_the_stale_words_are_gone`。

### 3. L1-4・L2-5 の「（CI ではこれから動きます）」（古い記述）

- 場所: 両ページの「数値例」の節。
- 事実: 照合を必須に上げたあとの run 52521479302（main 7fc973f）で `openmodelica` ジョブが通った。run の番号は出典の節に書いた。
- 直し: 「必須に上げたあとの CI の run でも通りました」。

### 4. L1-4 のベンダー固有の注記と旗の効き方（欠け）

- 事実: `saveModel` で保存しても `__Acme_*` が元の形で残る（仕様 18.1 の「保存するとき全部の注記を残す」を、手元の omc で確かめた）。`ignoreSimulationFlagsAnnotation` を付けると Euler の誤差 0.094 が 4.8e-9 に戻り、統計の出力が消えた。
- 直し: 各 1 文。
- 試験: `UsesAndVendor.test_the_vendor_annotations_survive_a_save`、`WhyTheCheckWarnsWithoutTheFlag.test_the_two_ignore_flags_do_what_the_guide_says`。

### 5. L2-5 の「原因は確かめていません」と、単位の検査の形（欠け）

- 場所: 「単位の検査: 見つけたもの、見つけないもの」。
- 事実（手元の 1.28.0-dev）: 検査の命令 `checkModel` が内部の旗 `--checkModel` で単位の検査を自分で入れる。`--checkModel=true` だけで `instantiateModel` も警告し、`--unitChecking=false` でも `checkModel` は警告する。注記の `--unitChecking` が足すのは実行の段の警告で、`--ignoreCommandLineOptionsAnnotation` で消える。1.27 の手引きの一覧に `--checkModel` は無いので、1.27.2 の原因は【未確認】。同じ警告の組が 3 回並ぶ件は、CI の 1.27.2 では `getErrorString` の 1 回目が 3 行、2 回目が 6 行（`BrokenDoc` の写し）で、手元は 2 回目が空。原因は【未確認】。
- 足した形の表（上の組み合わせ）: 引数・`der`・K と W・`unit = "1"` は見つけ、数・単位の無い量・`exp`・`degC` は見つけない。1.27.2 は未実行。
- 試験: `UnitForms`（5 件）、`WhyTheCheckWarnsWithoutTheFlag`（6 件）。

### 6. L2-5 の「`Kp (22 - 33.97)` = -11966 W」（数値の丸め）

- 事実: 1000 × (22 - 33.97) は -11970。-11966 は 33.966 から出る値。
- 直し: `33.966` に。
- 試験: `IndependentNumbers.test_the_heater_power_of_the_trap_is_written_with_the_rounded_temperature_that_gives_it`。

### 7. L3-4 が「1.27.2 は未実行」のまま、API の戻り値が必須でない（古い記述と緩い照合）

- 場所: `l3-4-documentation.md` の末尾と出典、`_dd_language.py` の `doc_live_api`、`dd_language_units.py` の注。
- 事実: run 52521479302 で 8 クラスの API の戻り値が動き、`info`・`revisions` の文字数と内容、クラスのコメント、`Documentation` の名前の一覧、`list` の `DocumentationClass`（4 クラス）は手元と同じだった。欄名は手引きで `revision`（単数）。`infoHeader` は 1.27.2 のログに無い。
- 直し（ページ）: 1.27.2 の事実に置き換え、`infoHeader`・`figures`・`{"", "", ""}`・`<html>` で始まらない文字列を手元の事実として書き、MSL の 10 か所に `Conventions.mo:行` を付け、`BrokenDoc` の 1.27.2 の違い（`<TOP>` の行・読み出しの 3・6・2 行）を書いた。【未確認】は `infoHeader` などの 1.27.2 に絞った。
- 直し（ノート）: `doc_live_api` を、起きたことを出すだけから、次の 5 つを必須の照合（8 クラス × 5 = 40 件）に上げた。`info` と `revisions` が `.mo` の文字列と同じ、`list` が `DocumentationClass = true` を出す 4 クラスだけ、クラスのコメントが記録と同じ、`Documentation` の名前の一覧が記録と同じ。理由は、run 52521479302 と手元で同じだった量だけだから。3 つ目の `infoHeader` は見ない。omc の実行は増やしていない。
- 試験: `Ci1272Documentation`（5 件）、`NotebookRequiresTheApiNow`（3 件）、`DocumentationApi`（5 件）。

### 8. 書き手の試験が、古い文面と字数の上限を固定していた（試験の古さ）

- 場所: `tests/test_language_annot.py`（`L3-4（準備中）`・`原因は確かめていません`・上限 3900）、`tests/test_language_documentation.py`（`omc 1.27.2 ではこの L3-4 のモデルは未実行です`・「API は落ちない」・上限 3800）。
- 直し: 事実が変わった所だけ期待を直した（各所に S281 の注）。上限は repo の上限 4000 に揃えた。検査を弱めてはいない（API は「落ちない」から「間違えれば落ちる」へ強くなった）。

## 補足の確認（直さなかったもの）

- 仕様 3.6 の 4 章の例（`unit = {"Nm", ...}`）は 19 章の「`Nm` は書けず `N.m`」と合わない。ページは 19 章に従う。ページには書かず、出典の【未確認】に 1 文だけ足した。
- 依頼の「4.9.5 の単位検査」に当たる節は、読んだ 3.6 の 4 章に見当たらない。単位の整合の検査を求める文は 4・18・19 章に無い。
- `Evaluate` が働くのは `parameter` の宣言だけ（仕様 18.3）。ページに無いが誤りではないので、字数の都合で足さない。
- MSL の `Conventions.mo` が上流の v4.1.0 と同じ行かは、この監査では再確認していない（取得の枠が尽きた）。ページの出典に、行番号は手元のファイルのものと書いた。
- 演習 9 問は直さない。`getErrorString()` の読みの違い（1.27.2 は残る、手元は消える）は、演習に出ていない。

## 書き手の試験の抜け（足した試験 `tests/test_language_annot_audit.py`、43 件）

1. 厳密解を `annot.py` と別の書き方で、結果の全部の行に（最後の時刻が 2 回あること）。
2. 注記が式に触れないときの結果が、最後の桁まで同じこと。`-override` が通る・通らない。
3. 単位の形ごとの検査・実行の警告、検査の原因、2 つの無視の旗。
4. `uses` の読み込みの順、`saveModel`。
5. API の戻り値（3 つ組・`infoHeader`・`figures`・平文・MSL の `UsersGuide`）、`Conventions.mo` の行番号。
6. 1.27.2 の写し（API が手元と同じ、`BrokenDoc` の位置・`<TOP>`・3/6/2 行）、台帳の行、写しの中身に私的な文字が無いこと。
7. ノートが API を必須にしたこと（正しい答えは 40 件通り、誤りはその数だけ落ちる）。
8. ページの字数・古い語の不在・仕様の引用の対応表。

## B: CI の omc 1.27.2 の値の反映

- 写し: `data/language-ci-1272/diag_run52521479302.csv`（9 ラベル、91 行、列は `model,line,text`）と `provenance.md` の節。`ci_runs.csv` に run 52521479302 の行、`ci_jobs.csv` に 15 行。
- 手元と同じ所: `DocRoom`・`DocPkg.Room` は式 2 本・変数 2 個（列 `time, T, der(T), Qloss`）。8 クラスの API の戻り値、クラスのコメント、名前の一覧、`list` の `DocumentationClass`。
- 違う所（不具合とは決めない）:

| 項目 | 手元（1.28.0-dev.beta.2） | CI の 1.27.2 |
| --- | --- | --- |
| `BrokenDoc` の末尾 | `Class BrokenDoc not found in scope <top>.` | さらに `... scope <TOP>.` の行が付く。`Failed to load package BrokenDoc (default) using MODELICAPATH` は同じ |
| `getErrorString` の 2 回目 | 空 | 1 回目の行が戻り、3 行が 6 行 |
| 検査の数の行 | `The model is globally balanced with 2 equation(s) and variable(s).` | `Class DocRoom has 2 equation(s) and 2 variable(s).` |

- 1.27.2 で未確認: `infoHeader`（`__OpenModelica_infoHeader`）、`figures`、`<html>` で始まらない `info`、単位の形の表、`uses` の読み込みの順（4.1.0 を先に読む 1 つを除く）、`saveModel`。
- 字数: L1-4 3699 → 3914、L2-5 3440 → 3787、L3-4 3277 → 3906（`prose_chars`。上限 4000）。

## 再現

- 独立の計算: `.venv/bin/python data/language-annot-audit-2026-12/indep_numbers.py`（標準ライブラリだけ）。
- 手元の omc: `data/language-annot-audit-2026-12/omc_probes.py <作業フォルダ>`（`TMPDIR` はリポジトリの中。omc 1.28.0-dev を確かめてから動く）。
- 写しの取り出し: `extract_ci_1272_doc.py`（入力は `gh run view 52521479302 --log` の保存。ログはコミットしない）。台帳: `add_ci_rows.py`。
- 試験: `.venv/bin/python -m unittest tests.test_language_annot_audit`（43 件、omc・通信なし）。
