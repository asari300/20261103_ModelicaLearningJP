# S273 `language-documentation`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s273-language-documentation` |
| worktree | `.git-worktree/s273-language-documentation` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S273-language-documentation/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ（S266 の続きの持ち分 `annot`）。A: CI の omc 1.27.2（run 52495073518）のログを全部読み、L1-4・L2-5 の「1.27.2 では未実行」と【未確認】を事実に替え、手元と同じ値だった量だけを STRICT に上げる。B: L3-4「Documentation 注釈」を書く。手元の omc は 1.28.0-dev.beta.2、CI は 1.27.2。

## 決めたこと

- STRICT に上げたのは、状態 `T` の関数である `Qloss`・`Q`、旗・ベンダー・uses を付けた室の `T`（旗の室は誤差 0.0939 度、許容 5e-4）。列の有無・既定・警告の文面・警告の回数は記録だけのまま。
- run 52495073518 の台帳の行は S270 が足して main に入ったので、足さなかった（マージで 1 つにした）。写し `diag_run52495073518.csv`（annot の 23 ラベル、190 行）は別のファイルとして置き、`provenance.md` に S270 の節の後ろへ節を足した。
- omc の API を呼ぶため、`omc_run.py` に新しい関数 `query_language_model` を足した（`run_language_model` は変えていない。main の `options=''` と `defaults` の両方が残っている）。
- L3-4 の STRICT は、式と変数の数、`T` の厳密解との差、2 つの部屋の `T` の差、`BrokenDoc` が結果を出さないこと。API の戻り値は 1.27.2 で未実行なので `LANG-DIAG` に出すだけ。
- 新しいノートは足さず、`dd_language_units.py` に節を足した（ノートは 83 本のまま）。
- 出典は [1217]〜[1219] の 3 件、取得は 5 回（予算 6）。[1220]・[1221] は未使用。

## やったこと

- A: 1.27.2 のログ 6272 行を全部読み、`diag_run52495073518.csv` と `provenance.md` の節、L1-4・L2-5 の本文と出典、`_dd_language.py` の STRICT（Qloss・Q・旗の室）、試験 65 件（`CiTranscript` を含む）。
- B: モデル 3 本（`DocRoom`・`DocPkg`・`BrokenDoc`）、記録 `data/language-annot/doc*.csv・json`、`refresh_language_annot_doc.py`、`annot.py` の取り出しの部品、ページ `l3-4-documentation.md`（字数 3277）、演習 3 問（`exercises/annot.md` は 9 問）、ノートの節、試験 `tests/test_language_documentation.py`（43 件）。
- 共有の行: 入口の一覧と数字（書いたページ 15）、台帳 L12 を「有」、用語 2 件、出典 3 件と [1212] の読み直し、セッション・計画・yomiyasu の索引。
- `git merge main`（aa73020d、S270）の衝突 14 件は main 側を取り、自分の行を入れ直した。

## 検証

手元の omc は 1.28.0-dev.beta.2。L3-4 のモデルの 1.27.2 での動きは、main に入ったあとの run で確かめる。

- ノートの STRICT（`MODELICALEARNING_STRICT_OMC=1`、手元）: 終了コード 0。必須の照合 68 件（annot 60・doc 8）・失敗 0、版で変わる形の記録 22 件（annot 14・doc の API 8、常に ok）。記録の照合は annot 71 件・doc 35 件。`marimo check`: 0 件。
- 関連の試験（マージ後）: 555 件 OK（`test_language_annot`・`test_language_documentation`・`test_language_diag*`・`test_marimo_*`・`test_tooling` ほか）。
- ページの字数: L3-4 3277、L1-4 3699、L2-5 3440（上限 4000）。
- ブラウザ（`marimo_browser_check.py`、S266 の worktree の `.venv-browser`・`.venv-marimo` を読むだけで使った）: ノート 1 本、部品 4、変化を確かめた 4、不具合 0。omc のボタンは 140 秒で、90 件の量（必須 68 + 記録 22）を照合し、合わなかったのは 0 件。
- サイト（`npm ci` と build）: 242 ページ、`tests/test_site_build.py` 18 件 OK（最後の merge のあと）。`build_slides`・`build_catalog` の差なし、`validate_repository` 0 件、`build_figures --check` 差 0・誤り 0（707 ファイル）、`check_docs` 切れ 0 件。
- 全 core（`scripts/validate_all.py`）: main の aa73020d まで取り込んだ状態で 3435 件中、PASS 3434・FAIL 1・SKIP 0（1575 秒）。落ちた 1 件は `test_language_functions_audit` の `一部` の件数の範囲（`12\d`）で、main が S272 で `1[2-9]\d` に直していた。その後 main の 6b4dac16（S272・S274・S276・S277）を取り込み、関連の 545 件を回し直して OK。**取り込みのあとの core の全体は回し直していない**（CI に回す）。
- 取り込みのあとのノートの STRICT: 手元で終了コード 0、`marimo check` 0 件。
- S273 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）CI の run ID:
- 親の確認（2026-12-29、統合の前）: L1-4・L2-5 の差分の全部、L3-4 の前半（題材〜書き方の作法）、`omc_run.py` の差分（新しい関数 `query_language_model` の 27 行の追加だけで、`run_language_model` の行は変わっていない）、台帳の [1212] の差分（題と確認の記録の追記だけ）を読んだ。**「1.27.2 は同じ単位の警告の組を 3 回出す」を親の写しで確かめた**: run 52495073518 のログは、ノートの omc のセルが 2 回動いていた頃のもので、`UnitCheckBad` の警告の組は 6 回在る。omc のセルが 1 回だけ動く run 52516679096 では 3 回で、ページの「3 回」は 1 回の実行あたりの数として正しい（写し `diag_run52495073518.csv` も 3 行）。式の綴り `Kp * (Tset - T)` も写しのとおり。字数は 3277・3699・3440。台帳の新規は [1217]〜[1219]。見張りの試験・`tests/marimo_strict.py`・ほかの持ち分のファイルに差分は無い。親が回した試験: `test_ci_run_numbers`・`test_language_annot`・`test_language_documentation`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_references_status`・`test_deep_dive_shape`・`test_language_functions_audit`・`test_language_events_sm`・`test_language_diag_init`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_cards`・`test_tooling` は 406 件 OK。L3-4 の後半（UsersGuide・取り出し・壊した例）、演習、試験 43 件の中身、取り出しの数字（511 文字・83 文字など）は読んでおらず、数え直していない。**core の全体は、ワーカーが main の aa73020d の時点で 1 回回して FAIL 1（main の側の正規表現で、S272 が直した）。main 6b4dac16 を取り込んだあとは回していない**（CI に回す）。L3-4 のモデルは 1.27.2 で未実行。ワーカーの報告のとおり、自動モードに 2 回止められた（ほかの worktree のキャッシュを読むスクリプトの実行、フックを外す指定を付けたコミット。どちらも別の手段で通しておらず、コミットは普通の形でやり直した）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- L3-4 のモデルの 1.27.2 の動き（API の戻り値）は【未確認】。次の run の `LANG-DIAG|Doc…` の行を読む。
- 判断を待つ事項は解説書の「次回」に 1 件 1 行。
