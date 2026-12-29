# S269 `language-functions-1272-ext`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s269-language-functions-1272-ext` |
| worktree | `.git-worktree/s269-language-functions-1272-ext` |
| Phase | 本編の掘り下げ資料（修正） |
| セッション文書 | `doc/sessions/S269-language-functions-1272-ext/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ（`brief-s269.md`）。S263 を入れた CI の run 52475830341（main の fa31e77、omc 1.27.2）で、`openmodelica` ジョブが 190 件中 1 件の不一致で落ちた（`core` は PASS 3130）。`FnHoldExt`（`derivative` の無い `external "C"` の `erf`）を 1.27.2 は止めず、`Q` が厳密解から最大 112.259 W ずれた結果を出した。小さく・速く直す。

## 決めたこと

- 手元の版が止めるモデル（`FnHoldExt`）は、ほかの版で結果が出ても値を必須にしない。`LANG-DIAG|FnHoldExt|rows: …` に `T`・`Q` の最大誤差と `Q` の最大・最小（と厳密解の最大・最小）を出し、照合は落とさない記録にする（常に通る `Check` の値は CI のログに出ない）。
- 同じ形のほかのモデルを 1 つずつ見直した（表は解説書）。`FnRecordCopy`・`FnUnset`・`WarnFnImpure`・壊した 8 本は元から値を見ず、結果の有無だけなので変えなかった。`FnRecordCopy` は 1.27.2 のログに値が無く、どの値と比べて通ったかは無い（比べていない）。
- 112 W を教材に書くので、run の番号を書き、台帳（`ci_runs.csv`・`ci_jobs.csv`）に足し、1.27.2 の診断の写し `data/language-ci-1272/diag_run52475830341.csv`（25 モデル）と出どころ（`provenance.md`）を置いた。
- 1.27.2 でも壊した 8 本は全部止まり、`WarnFnImpure` は手元と同じ警告だった。ページで「警告が出なかった」と書きかけたのを、写しを読み直して直した（試験が落ちた）。
- ページの本文は 3999 字（上限 4000）。詳しい事実は出典の節に置いた。
- CI の run: S269 自身の CI は、マージ後に親が確かめる。S269 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: ページ・用語集・演習の差分の全部と、`_dd_language.py` の差分を読んだ。厳密解の `Q` の最大は C × 2 × (2/√π) / 3600 = 1e5 × 4 / (1.77245 × 3600) = 62.7 W で、ページの「約 63 W」と合う。112.259 W は、親が取っておいた run 52475830341 の `openmodelica` ジョブの `AssertionError` の行の値と同じ。ページが引く 1.27.2 の文面（`more than one algorithm section`、`Slot Tc already filled in a function call in component .`、`Pure function ... contains a call to impure function`）と列は、親のログ（1404 行）に在る。`FnHoldExt` の照合は「結果が出なければメモ、出たら `LANG-DIAG` に値を出してメモ」で、落とす枝が無いことを差分で確かめた。親が回した試験: `test_ci_run_numbers`・`test_language_arrays_l22`・`test_language_arrays`・`test_language_arrays_l12_l21`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_deep_dive_shape` は 213 件 OK。台帳は変わっていない。字数は 3998。写しの csv にランナーのパスは無い。試験 45 件の中身、解説書の表、抽出のスクリプトは読んでいない。core の全体はワーカーが回していない（CI に回す）。**この直しは 1.27.2 で未実行**で、統合の run で初めて動く。同じ run で、S265 が必須に戻した `events` の離散の列も初めて 1.27.2 で動く（前の run は `arrays` で止まり、`events` まで進まなかった）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## やったこと

- 先に失敗する試験を書き（2 件落ちた）、`_dd_language.py` に `L22_LOCAL_STOP` と `_l22_observe_hold` を足した。`tests/test_language_arrays_l22.py` は 37 → 45 件（1.27.2 の写しとページの主張の試験を含む）。
- 変えた: ページ `l2-2-functions.md`、演習 L2-2-3 の答、用語集、`dd_language_arrays.py` の地の文 1 か所、`book/deep-dive/README.md` の落とし穴 1 行、S263 の解説書に追記。
- 新しく作った: `data/language-ci-1272/diag_run52475830341.csv`・`provenance.md` の節、`src/Modelica/language-experiments/arrays/extract_ci_1272_l22.py`、`doc/yomiyasu/2026-12-29-S269-*.md`。
- S263 の残り: 壊した 8 本・`FnUnset`・`WarnFnImpure` の許容を 1e-10 に変えたあとの記録を作り直した（`refresh_arrays_l22.py`、rc 0）。`data/language-arrays/` の差は 0（バイト一致）。

## 検証

手元の omc は 1.28.0-dev.beta.2。この修正の 1.27.2 での動きは、main に入ったあとの run で確かめる。

- 試験: 関連する 18 モジュール（`test_language_arrays_l22`・`test_language_arrays`・`test_language_arrays_l12_l21`・`test_language_arrays_audit`・`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_ci_run_numbers`・`test_references_status`・`test_book_commands`・`test_language_diag`・`test_language_diag_audit`・`test_language_events`・`test_language_names`・`test_fix_propagation_notebooks`・`test_fix_propagation_exercises`・`test_curriculum_gaps`）で 523 件 OK（最後の merge のあと）。
- ノートの STRICT（`MODELICALEARNING_STRICT_OMC=1`）: 手元で 4 分 38 秒、終了コード 0。`marimo check` 0 件。
- ブラウザ（`marimo_browser_check.py`、S263 の worktree の `.venv-browser`・`.venv-marimo` を読むだけで使った）: ノート 1 本、部品 12、変化を確かめた 12、不具合 0（ボタンは押して、193 件の量・不一致 0）。
- サイト: `npm run build` 235 ページ、`test_site_build` 18 件 OK。
- `validate_repository` 0 件、`check_docs`（切れ 0 件）、`build_figures --check`（差 0）、`build_slides`・`build_catalog`（差なし）。
- core の全体は回していない（CI に回す）。fmi・ssp・protocols・lang の任意群は未実行。
- 照合の総数: 手元の 1.28.0-dev は変わらない（`FnHoldExt` は結果が出ず、メモ 1 件のまま）。1.27.2 は、`FnHoldExt` の T・Q の 2 件がメモ 1 件に変わり、190 → 189 件。

## 残したこと

- 次の run の `LANG-DIAG|FnHoldExt|rows: …` から、1.27.2 が `Q` をどう作ったか（【未確認】）を読む（親）。
