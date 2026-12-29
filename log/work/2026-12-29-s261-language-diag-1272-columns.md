# S261 `language-diag-1272-columns`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s261-language-diag-1272-columns` |
| worktree | `.git-worktree/s261-language-diag-1272-columns` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S261-language-diag-1272-columns/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。S256 を入れた run 52446793682（main 56f6c20、omc 1.27.2）で `openmodelica` ジョブが落ちた。`dd_language_diag.py` の照合 60 件のうち 5 件が、結果の csv に列が無くて合わなかった。小さく速く直す。

## 決めたこと

- 必須で読む変数は、状態の `T` と、計算を通った `QA`・`QB`・熱流だけ。値がパラメータ 1 つに等しい `TA`・`TB`・`wall.a.T`・`wall.b.T`・`ConnForgot` の `wall.b.T` は、列が在れば値を見る（`DIAG_OPTIONAL_COLUMNS`）。
- 照合の総数は 60 のまま。無い列は、通る記録の `Check` 1 件になる。
- モデルは書き直さない。ページは合った量と読めなかった量だけを書く。run の番号は教材に書かない。`omc_run.py`・`data/language-ci-1272/`・`ci_runs.csv` は触っていない。
- 1.27.2 のログにページの鍵の語が在るかを数えた表は、解説書の 4 節。
- CI の run: S261 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: `_dd_language.py` の差分（`DIAG_OPTIONAL_COLUMNS` の 5 つだけが「在れば見る」になり、`QA`・`QB`・熱流は必須のまま）、L1-5・L2-8・`book/deep-dive/README.md` の変わった行（字数 3824・3103。新しい run の番号は書かれていない）、試験から消えた行（「未実行」を固定していた文言の差し替え）を読んだ。ページの 1.27.2 の文は、親が run 52446793682 のログで見た事実（60 件のうち 55 件が合い、落ちた 5 件は列が無かった）と合う。`BrokenAssert` の「assertion has been violated」と `ConnDoubleFix` の「structurally singular」は 1.27.2 のログに無い（ワーカーの数え。親は数え直していない）。ページは手元の版の文面として引いているので変えず、後の監査に回す。足した試験 3 件の中身は読んでいない。core の全体は手元で回していない（CI に回す）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## やったこと

- 変えた: `src/marimo/_dd_language.py`（`diag_live_steady`、`DIAG_OPTIONAL_COLUMNS`）、`src/marimo/dd_language_diag.py`（1.27.2 の行と脚注）、`tests/test_language_diag.py`（試験 3 件、2 件の文言）、ページ 2 本（1.27.2 の行）、`book/deep-dive/README.md`（落とし穴の 1 行）、S256 の解説書（追記 1 行）。
- 新しく作った: 解説書・スライド・この作業記録・yomiyasu の記録・索引と計画の 1 行ずつ。

## 検証

手元の omc は 1.28.0-dev.beta.2（1.27.2 はこの機械にない）。

- 直す前: 追加した試験 `test_columns_that_the_1272_csv_does_not_have_are_not_required` が、CI と同じ 5 件で落ちた。直したあと通る。
- `test_language_diag` 87 件、`test_language_arrays`・`test_language_arrays_l12_l21`・`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_ci_run_numbers`・`test_references_status`・`test_fix_propagation_notebooks`・`test_curriculum_gaps` を含む 302 件が OK。
- ノートの STRICT（`MODELICALEARNING_STRICT_OMC=1`、手元の 1.28.0-dev）: rc 0。ボタンで 60 件を照合、不一致 0。`tests.marimo_strict` 7 件 OK。`marimo check`: 0 件。
- ブラウザ（`marimo_browser_check.py`）: ノート 1 本、部品 3、変化を確かめた 3、不具合 0。
- `check_docs.py`: 切れ 0 件。`validate_repository.py`: 0 件。`build_figures.py --check`: 64 モジュール、706 ファイル、差 0。サイト（`npm ci` と build、`tests.test_site_build`）: 18 件 OK。
- ページの字数: L1-5 3824、L2-8 3103。
- 通っていない・未実行: 1.27.2 での実行（CI に回す）。core 全体は回していない（CI に回す）。

## 残したこと

- CI で `openmodelica` が通ることの確認（親）。
- `BrokenAssert`・`ConnDoubleFix` の 1.27.2 の文面の扱い（解説書 4 節、判断待ち）。
