# S210 `entry-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-24 |
| ブランチ | `feature/s210-entry-pages-audit` |
| worktree | `.git-worktree/s210-entry-pages-audit` |
| Phase | 保守（入口・参照ページの主張の検証） |
| セッション文書 | `doc/sessions/S210-entry-pages-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

章 36 と掘り下げ 77 ページに 2026-12-23・24 に入った 160 件の直しの後、用語集・目次・掘り下げの入口 3 本・ブラウザの入口・付録 A の 4 ページ（合わせて約 10 万字）を、独立の立場で頭から読む。写しが古くなっていないか、条件（必ず・常に・だけ）が落ちていないかを、引いたページの現行の文・再計算・記録と突き合わせ、再現したものは先に落ちる試験を書いてから最小の変更で直す。

## 決めたこと

- 用語集の側だけを直し、章・資料には触れない（ページ側の誤りは見つからなかった）。
- 用語集の 1 項目の長さは倍にしない。条件の語を足す程度にとどめた。
- 最適化の入口の「ノートにしていないページ」は、表に行が無い 17 ページを含めて書き直した。
- `optimizerNP` の「既定の 3」は、引いたページに既定の記述が無いので直さず、未再現（一次資料が要る）にした。
- ユーザーと決めたことは無い（すべて既定で進めた）。

## やったこと

- 用語集 11 項目（陰 Euler・1 ステップ MPC・通信刻み・局所誤差・零安定・簡易 Newton 法・乱数の種・識別可能性・離散の随伴・方向微分・到着コスト）、`book/index.md`、`book/deep-dive/solvers/index.md`、`book/deep-dive/optimization/index.md`（3 か所）、`book/appendix/notebooks/omnotebook.md`（1 か所）を直した。
- 報告 `doc/audit/2026-12-24-entry-pages.md`、試験 `tests/test_entry_pages_audit.py`（core 群に登録）。
- セッション文書、索引 3 本の行、yomiyasu の記録 `doc/yomiyasu/2026-12-24-S210-entry-pages-audit.md`。

## 検証

- 先に落ちる試験: `tests/test_entry_pages_audit.py` 17 件のうち、直す前の `book/`（`git archive HEAD book`）に当てて 15 件が落ちた。直した後は 17 件すべて通る（約 0.03 s。omc・ネットワークは呼ばない）。
- 関連する既存の試験（`test_omc_version_drift` 16・`test_notebook_appendix` 22・`test_entry_docs_counts` 3・`test_deep_dive_shape` 11・`test_chapter_bodies_a` 30・`_b` 30・`_c` 17・`test_deep_dive_bodies_o2` 19・`_s1` 25・`test_optimization_new_pages_audit` 23・`test_browser_entry` 5・`test_book_shape` 9）: 通った（計 210 件）。
- 字数（`prose_chars`、前 → 後）: `omnotebook.md` 3987 → 3991（上限 4000）。ほかの付録 3 ページは触っていない（index 2749、jupyter 3874、marimo 2606）。
- omc: 手元は `v1.28.0-dev.beta.2+cmake`（教材と CI は 1.27.2）。`omc --help=optimizerNP` を 1 回呼び、説明が出ないことだけを見た。結論には使っていない。
- 最後の検査（HEAD `f88a15e`、main 4497c1d を含めた状態）: `validate_all.py`（core 全体）PASS=1682 FAIL=0 SKIP=0（1531.9 s の試験、全体 25 分 35 秒）。途中の回（S208 まで取り込んだ状態）は PASS=1671 FAIL=0 SKIP=0、その前の回（S210 の直しの直後）は PASS=1654 FAIL=0 SKIP=0。最後の 1 回は、ほかの作業者の core が動いていないことを確かめてから回した。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci --ignore-scripts` と `npm run build`、164 ページ。最後の merge のあとも再ビルド）と `tests/test_site_build.py`・`test_omc_version_drift.py`・`test_entry_pages_audit.py` を合わせて 48 件 OK。
- `build_slides.py`: 36 章・489 枚、差 0。`build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。`build_catalog.py build`: `catalog/` の差 0。`validate_repository.py`: 0 エラー。`check_docs.py`: スライド OK（S210 を含む）、リンク 文書 844 件・相対リンク 1966 件・切れ 0 件（最後の merge のあと）。
- `git status --porcelain --ignored` の `!!` に、試験が読むデータ（`.txt`・`.csv`・`.md`・`.json`）は無い（`.venv/`・`.yomiyasu/`・`site/.astro/`・`site/dist/`・`__pycache__` だけ）。
- 検証の区分: 実行した（手元、Python の標準ライブラリだけ。omc は 1.28.0-dev で `--help` を 1 回）。FMU・実機・CI は動かしていない。
- 漏洩検査（ステージした差分の追加行。ログイン名・ホスト名・`/home/`・メール・トークン・課金・支払・支出上限・payment・spending limit・billing）: 0 件（検索語を書いたこの行そのものを除く）。`git log main..HEAD --format=%ae` は noreply だけ。
- CI: S210 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- `src/marimo/README.md:104` の「ノートにしていないページ」の言い切り（`src/` は範囲の外。`book/deep-dive/optimization/index.md:247` と同じ直しが要る。既定: 親が直す）。
- `optimizerNP` の「既定の 3」（一次資料が要る。既定: 今のまま）。
- OMNotebook の `.onb` の本数（245 本、空白 2 本）は 1.27.2 の配布でしか再現できない（既定: 今のまま）。
- S208・S209 が直した文（L2-5 の 76 %・93 分の 1 の括弧、L2-9 の山の原因、L3-10 の発散しない最小の歩数と落ち着く限界、L3-9 の 492 回、L3-1 の誤差 1e-5〜1e-8 と `-jacobian`）の写しを、用語集・目次・入口 3 ページ・付録・ブラウザの入口で grep した。古い形の写しは 0 件（直さなかった）。
- 作業中の規則違反: なし。拒否された呼び出し: なし。利用上限で作業が一度止まり、親の連絡で再開した（終わった作業はやり直していない）。
