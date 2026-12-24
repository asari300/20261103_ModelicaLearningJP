# S203 `solver-l2-bodies-audit`

| | |
| --- | --- |
| 日付 | 2026-12-24 |
| ブランチ | `feature/s203-solver-l2-bodies-audit` |
| worktree | `.git-worktree/s203-solver-l2-bodies-audit` |
| Phase | 保守（本文の主張の検証） |
| セッション文書 | `doc/sessions/S203-solver-l2-bodies-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

`book/deep-dive/solvers/l2-1-*.md` から `l2-12-*.md` の 12 ページの本文の説明（理由・条件・「ほど」「いつも」）を、別の問題・別の許容誤差・間の点で独立に監査する。読んだだけの指摘は先に失敗する試験で再現してから直し、報告を `doc/audit/2026-12-24-solver-l2-bodies.md` に書く。ページの字数は 4000 字以内（`prose_chars`）。

## 決めたこと

- 直す前に、再計算の記録（`data/deep-dive-bodies-2026-12-s2/`）と試験（`tests/test_deep_dive_bodies_s2.py`、21 件）を先に書き、直す前のページに当てると 20 件が落ちることを見てから直した。
- 字数が上限の近いページは、同じ内容が別の行に残る重複だけを削って相殺した（報告の §5）。条件・警告・実行の状況の文は削っていない。
- L2-6 の index は、本文の数え方（最大の微分回数 + 1、`pantelides_summary.csv`）に合わせて例の説明をそろえた。教科書の定義との対応は未確認（解説書の「次回」）。
- L2-5 の Krylov の CVODE の記述（出典 [367] を含む）は L2-10 に同じ内容が残るので、L2-5 から外した（既定: 戻さない）。
- 手元の omc は呼んでいない（Python だけ）。教材と CI の 1.27.2 の警告は弱めていない。L2-11 の gbode の比較は 1.28.0-dev の記録で、ページもそう書いている。

## やったこと

- 直したページ: L2-1〜L2-12 と `exercises/l2.md`（解答 4 か所）。
- 試験 `tests/test_deep_dive_bodies_s2.py`（core、0.3 秒、SKIP 0）を `tests/validation_groups.json` に登録。
- 記録 `data/deep-dive-bodies-2026-12-s2/`（CSV 12 本と `provenance.md`）と、その生成 `src/Python/figures/deep_dive_bodies_s2_records.py`（約 7 秒）。
- 文書: `doc/audit/2026-12-24-solver-l2-bodies.md`、`doc/yomiyasu/2026-12-24-S203-solver-l2-bodies.md`、`doc/sessions/S203-solver-l2-bodies-audit/`、索引 3 か所（`doc/sessions/README.md`、`doc/plan/rebuild.md`、`doc/yomiyasu/README.md`）。

## 検証

- 新しい試験: 21 件 OK（直す前のページには 20 件が落ちる。落ちなかった 1 件は字数）。
- 関連する既存の試験を個別に実行して OK: `test_deep_dive_shape` 11、`test_solver_experiments` 67、`test_solver_extra_a` 18、`test_solver_extra_b` 20、`test_solver_summary` 13、`test_solver_exercises` 6。
- 字数（`prose_chars`、前 → 後）: L2-1 3996 → 3983、L2-2 3999 → 3998、L2-3 3996 → 3998、L2-4 3980 → 3991、L2-5 3940 → 3999、L2-6 3994 → 4000、L2-7 3804 → 3842、L2-8 3563 → 3738、L2-9 3583 → 3679、L2-10 3987 → 3962、L2-11 4000 → 3994、L2-12 3915 → 3995。すべて 4000 以内。
- 検証の区分: 実行した（手元、標準ライブラリの Python と `src/Python/solvers/`）。omc・実 FMU・実機は動かしていない。
- 閉じの検査: `validate_all.py`（core 全体、マージ後）1 回目 PASS=1529 FAIL=3 SKIP=0。落ちた 3 件は既存の試験が直す前の文字列を固定していた分（`test_solver_audit` の L2-8 の表の文、`test_open_causes_2026_12b` の L2-11 の「ほか 4 問題も 1.28.0-dev で同じ向き」2 件）で、ページ側を合わせて（試験は弱めず）個別に再実行して OK。核全体の 2 回目は回していない。`check_docs.py` スライド OK・リンク 文書 804 件・相対リンク 1934 件・切れ 0。`validate_repository.py` 0 エラー。`build_figures.py --check` 46 モジュール・491 ファイル・差 0・エラー 0。`build_catalog.py build` 差 0（`catalog/`）。`build_slides.py` は章を変えていないので未実行。site: `npm ci` と `ASTRO_TELEMETRY_DISABLED=1 npm run build`（164 ページ）、`tests/test_site_build.py` 15 件 OK（`mise run site:check` は `mise install --locked` が失敗する環境のため使っていない）。marimo: ノートは変えていない（`marimo:check` は不要）。漏洩検査: 差分にログイン名・メール・トークン・`/home/`・ホスト名・課金語は 0 件、`git log main..HEAD --format=%ae` は noreply だけ。追跡の確認: `git status --porcelain --ignored` に試験が読む無視ファイルは無い。`data/deep-dive-bodies-2026-12-s2/` の 13 ファイルはすべて追跡済み。
- CI の run: S203 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 解説書の「次回」: L2-6 の index の対応、L2-9 の止める側の費用が単調でない原因、marimo の step_control の「張りつく」の `rtol`（L1-6 の持ち分）、L2-5 から外した [367]。
