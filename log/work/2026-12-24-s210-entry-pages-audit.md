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
