# S281 `language-annot-audit`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s281-language-annot-audit` |
| worktree | `.git-worktree/s281-language-annot-audit` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S281-language-annot-audit/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の `annot` の L1-4・L2-5・L3-4 と演習・モデル 25 本・記録・ノートを、書き手とは別に監査する（A）。CI の omc 1.27.2（run 52521479302、main の 7fc973f）で初めて動いた L3-4 の値を、ページ・台帳・写し・ノートに反映する（B）。書き手の試験の合格は根拠にしない。

## 決めたこと

- 数字は、`annot.py` を使わない計算（`data/language-annot-audit-2026-12/indep_numbers.py`。閉じた形・Runge-Kutta・Euler の写像・`.mo` の自前の走査）で、結果の全部の行を測り直した。ページ・演習の数字は、L2-5 の `33.97`（-11966 W を出す値は 33.966）を除いて全部合った。結果は 102 行（100 区間 + 最後の時刻の重なり）。
- 仕様 4・18・19 章と手引き 3 ページを原文で取得した（6 回、すべて HTTP 200、既定の UA）。引用の対応は `spec_checks.csv`（43 行、本文の文言が取得した文書の中にあることを確かめて書いた）。
- 手元の omc（1.28.0-dev.beta.2）で、単位の形（13 形）、検査の原因、`uses` の読み込みの順（5 通り）、`saveModel`、旗、Documentation の API を足した（`omc_probes.py`、約 85 秒、1 回）。
- 旗なしの検査が単位の警告を出す原因は、手元では `checkModel` が内部の旗 `--checkModel` で単位の検査を入れるため。1.27 の手引きの一覧に `--checkModel` は無いので、1.27.2 の原因は【未確認】のまま。
- L3-4 の API の戻り値（`info`・`revisions`・クラスのコメント・名前の一覧・`list` の `DocumentationClass`）を、ノートの必須の照合（40 件）に上げた。run 52521479302 と手元で同じだった量だけで、`infoHeader`（3 つ目）は 1.27.2 のログに無いので見ない。omc の実行は増やしていない。
- 書き手の試験の期待を、事実が変わった所だけ直した（`L3-4（準備中）`、`原因は確かめていません`、`1.27.2 ではこの L3-4 のモデルは未実行です`、API は落ちない、字数の上限 3900・3800 → 4000）。各所に S281 の注を付けた。検査は強くなった（弱めてはいない）。
- 参考文献の番号 [1277]〜[1281] は使っていない（引いた出典は既存の [1212]〜[1219]）。
- 本文の字数は L1-4 3699 → 3914、L2-5 3440 → 3787、L3-4 3277 → 3906（上限 4000）。

## やったこと

- ページ 3 本（L1-4: `uses` の順・`saveModel`・旗・リンク。L2-5: 原因・単位の形の表・丸め。L3-4: 1.27.2 の事実・`infoHeader`・`figures`・MSL の行番号）、ノート `_dd_language.py`（`doc_live_api` を必須の照合に）・`dd_language_units.py`（文面）。
- 記録 `data/language-annot-audit-2026-12/`（独立の計算・手元の omc の実験・仕様の引用・抽出と台帳の道具）、`data/language-ci-1272/diag_run52521479302.csv`（9 ラベル、91 行）と `provenance.md`、`ci_runs.csv` に 1 行・`ci_jobs.csv` に 15 行。
- 監査報告 `doc/audit/2026-12-29-language-annot-pages.md`（指摘 8 件）。
- 新しい試験 `tests/test_language_annot_audit.py`（43 件、`validation_groups.json` に登録）。書き手の試験 2 本の期待の直し。
- セッション文書、索引・計画の各 1 行、yomiyasu の記録。

## 検証

実行した（手元の omc 1.28.0-dev.beta.2）と、CI の写しだけを読んだ（1.27.2。手元に無い）を分ける。

- 新しい試験 43 件と、書き手の `test_language_annot`・`test_language_documentation` を合わせて 151 件が通った。ほか 16 モジュール（`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_fix_propagation_*`・`test_ch07_msl_usage`・`test_curriculum_gaps`・`test_references_status`・`test_cards`・`test_marimo_dd_language`・`test_language_diag`・`_diag_init`・`_events`・`_arrays`・`_names`）を合わせた 19 モジュール 636 件が通り（main の取り込み後も同じ）、`test_hvac_hx`（21 件）は `PYTHONPATH=tests` で通った。
- ノートの STRICT（`dd_language_units.py`、手元の omc、`.venv-marimo`）: 終了コード 0。`marimo check`: 終了コード 0。ブラウザの確認（1 回、omc のボタンも押した）: 部品 4・不具合 0・122 件の量が合った（142 秒）。
- `check_docs.py`: 文書 1146 件・相対リンク 2416 件・切れ 0。`validate_repository.py`: 0 件。`build_figures.py --check`: 差分 0・誤り 0（707 ファイル）。`build_slides.py`・`build_catalog.py`: 変更なし。
- ページの字数: L1-4 3914、L2-5 3787、L3-4 3906（上限 4000）。
- 全 core・サイト・漏洩検査・manifest: 下の「締めの検査」に書いた。
- CI: S281 自身の CI は、マージ後に親が確かめる。run の ID: S281 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-30、統合の前）: 書き手の試験 2 本（`test_language_annot.py`・`test_language_documentation.py`）の差分の全部、`_dd_language.py`・`dd_language_units.py` の差分の全部、L2-5 の足した行を読んだ。**必須に上げた API の照合（8 クラス × 5 = 40 件）を、親が run 52521479302 から取っておいた控えの行と突き合わせた**: 8 クラスとも `info equal True`・`revisions equal True`、`DocumentationClass: True` は `DocPkg`・`DocPkg.UsersGuide`・`DocPkg.UsersGuide.Overview`・`DocPkg.UsersGuide.ReleaseNotes` の 4 つだけ、`Documentation` の名前の一覧とクラスのコメントは記録 `doc.csv` の 8 行と同じ。1.27.2 で通る見込みの照合だけが上がっている。書き手の試験の期待の変更は、古くなった文面、字数の上限（3900・3800 → 4000。系列の上限）、「API はどう返っても落ちない」→「違えば落ちる」（厳しくなった）で、見張りを弱めたものは無い。L2-5 の直し（33.97 → 33.966）は Kp (22 − 33.966) = −11966 と合う。`references.md` と台帳に差分は無い。字数は 3912・3787・3861（ワーカーの報告の 3914・3906 と 2 か所違う。親の数え方 `pc.py` の値。どちらも 4000 以下）。親が回した試験: `test_ci_run_numbers`・`test_language_annot`・`test_language_annot_audit`・`test_language_documentation`・`test_language_diag_init_audit`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_references_status`・`test_deep_dive_shape`・`test_language_data`・`test_language_analysis`・`test_tooling` は 430 件 OK。**core の全体は、ワーカーが main の取り込みの前に 1 回回して FAIL 6（新しい試験が、別の監査の同じ名前のモジュール `indep_numbers.py` を取り違えた。パスで読む形に直した）。直したあとは回していない**（CI に回す）。L1-4・L3-4 の差分、`uses` の 5 通り、単位の 13 形の実験、MSL の `path:line` の 10 か所、監査の試験 43 件の中身は読んでいない。ワーカーの逸脱（中身の無い標準入力の Python 1 回、図の検査を 2 回重ねた）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 取りこぼし・逸脱

- 実行した禁止の形: Python を標準入力から渡す空の heredoc を 1 回、誤って発行した（入力は空で、何も実行されなかった）。
- 同じ重い検査（`build_figures.py --check`）を、前の実行が残っているのを見ずに 2 回重ねて動かした（どちらも正常に終わった）。
- 取得した資料は 6 回（上限）。MSL の `Conventions.mo` が上流の v4.1.0 と同じ行かは、取得の枠が尽きて再確認していない。
- `getErrorString` の 2 回目に 1 回目の行が戻る 1.27.2 の件と、旗なしの検査が警告する 1.27.2 の原因は【未確認】。

## 残したこと

- 単位の形の表・`uses` の読み込みの順・`saveModel`・`infoHeader`・`figures` は 1.27.2 で未実行。
- 仕様 3.6 の 4 章の例（`unit = {"Nm", ...}`）と 19 章の食い違いは、ページの【未確認】に 1 文だけ。上流には連絡していない。

## 締めの検査

- 全 core（`scripts/validate_all.py`、main 取り込みの前、約 30 分）: PASS 3621・FAIL 6・SKIP 0。6 件は新しい試験の `IndependentNumbers`（別の監査の `indep_numbers.py` と名前が重なり、core の 1 プロセスで取り違えた）。パスで読むように直し、`test_language_diag_init_audit` と同じプロセスで 146 件が通ることを確かめた。直したあとの全 core は回し直していない（未実行（時間））。
- main（3d0281e1、S280）を取り込んだあと（`rebuild.md`・`sessions/README.md`・`yomiyasu/README.md` の索引の末尾の衝突は、両方残した）: 上の 19 モジュール 636 件と `test_hvac_hx` 21 件が通った。ノートの STRICT・ブラウザの確認は、取り込みの前の結果（`dd_language_units.py` は main 側で変わっていない。`_dd_language.py` は自動で合わさった）。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と build）: 248 ページ、`tests/test_site_build.py` 18 件が通った。
- ステージした差分の漏洩検査: 該当 0 件（検査の語を書いた抽出スクリプト・試験の正規表現の行を除く）。`git log main..HEAD --format=%ae` は noreply だけ。無視された追跡外のファイルは `data/cache/`・`.venv/`・`site/` の生成物・`__pycache__` だけ。
- 手元の omc の実験は 1 回通した（約 85 秒）。ノートの STRICT は 1 回（omc 1 回）、ブラウザの確認は 1 回。
