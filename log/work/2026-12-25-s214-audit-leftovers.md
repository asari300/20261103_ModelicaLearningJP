# S214 `audit-leftovers`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s214-audit-leftovers` |
| worktree | `.git-worktree/s214-audit-leftovers` |
| Phase | 保守（監査の残りの再確認） |
| セッション文書 | `doc/sessions/S214-audit-leftovers/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

2026-12-23〜25 の監査（約 220 件の直し）が、担当の外・字数・判断待ちで直さなかった不一致を、1 件ずつ現在の本文で読み直す。05 章の「5/dt 回積み上がる」、16 章の VCLib の CI 欄、最適化 L2-11 の括弧、演習 L1-13-1 の近似式、S211 の 3 件、S209 の 2 件、ソルバー L3-5 と L2-2、最適化 L1-14 の J をそろえた MPC の再計算、S211 が検索しかしなかったノート 16 本、16 本の報告の残りの節。新しい主題は足さない。

## 決めたこと

- 現在の文を読み、正しい側を記録（`data/`）か一次の記述で決め、直す前に落ちる試験を書いてから最小の直しを入れた。
- 字数が上限の章・ページは 1 字も増やさず、同じページ内の重複だけを削った。削った文と残る行は報告 §2 に書いた。条件・警告・実行の状態・版の文は削っていない。
- L1-14 の本文は変えない（本文に J をそろえた比較の数値が無い）。記録と試験だけ足した。
- ユーザーと決めたことは無い。すべて既定で進めた（判断待ちは解説書の「次回」）。

## やったこと

- 本文: `book/chapters/05-numerics.md`・`16-library-comparison.md`、最適化 `l2-11`・`l3-1`・`l3-3`、ソルバー `l2-2`・`l3-5`、演習 `book/exercises/05.md` と最適化 `exercises/l1.md`・`l2.md`。
- ノートと図解: `src/marimo/ch11_pipe_heat_transport.py`・`ch16_library_selection_matrix.py`・`dd_optimization_feasible_integer.py`、`ch11-pipe-heat-transport`・`ch33-identification` の `.src.html` と `.html`。
- 記録: `src/Python/figures/audit_leftovers_records.py`、`data/audit-leftovers-2026-12/mpc_j_matched.csv`。
- 試験: `tests/test_audit_leftovers.py`（29 件、core、`tests/validation_groups.json` に登録）。
- 報告 `doc/audit/2026-12-25-audit-leftovers.md`、セッション文書、索引（`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`）、yomiyasu の記録。

## 検証

- `tests/test_audit_leftovers.py`: 29 件。直す前に 15 件が失敗（ノートと図解を直したあと 2 件、図解の `.html` を再生成して 0 件）。直した後 OK（約 0.1 秒）。
- 関連の試験（手元、Python 3.14.7）: 522 件のうち 4 件が落ち（L3-5 の行数・空行、L3-3 の語、`impact.csv` の行）、すべて直して再実行し OK。
- marimo（`.venv-marimo` は別の worktree のものを借りた。新しくは作っていない）: `marimo check` 3 本 0 件、スクリプト実行 3 本 終了コード 0、`marimo_browser_check.py --skip-label omc` 部品 21・変化を確かめた 21・押さなかった 0・不具合 0。
- 図解: `render.mjs` で 2 本を作り直し。`explainers:check` と同じ手順の照合（ch11・ch33）は `cmp` で一致、描画の検査は screenshot の 30 秒の上限で完了せず（未完了）。
- `build_slides.py`: 36 章・489 枚、差分は 05・16 章の 2 ページ（コミット済み）。`build_catalog.py build`: カタログの差分 0。`validate_repository.py`: 0 件。`build_figures.py --check`: 46 モジュール・491 ファイル、差分 0。`check_docs.py`: スライド OK、リンク 文書 858 件 / 相対リンク 1978 件 / 切れ 0 件。
- サイト: `npm ci` と `npm run build`（`ASTRO_TELEMETRY_DISABLED=1`）164 ページ、`tests/test_site_build.py` 15 件 OK。
- 字数: 05 章 5932 → 5931、16 章 4518 → 4514、L2-11 3312 → 3345、L3-1 4000 → 3997、L3-3 3998 → 3989、L3-5 3999 → 3997、L2-2 3998 → 3990。
- omc・FMU・ライブラリは動かしていない（手元の omc は 1.28.0-dev.beta.2、教材と CI は 1.27.2）。
- yomiyasu（3.4.1）: run `20261224T223221Z-ffc5ad04`、verify 合致。読点 3 件を外した。「版」を「バージョン」に替えていない。
- core 全体（`scripts/validate_all.py`）: main に S213 が入ったので、`git merge main`（87c5f35。衝突 5 か所、5 つのうち 4 つは両側を残し、manifest は main のものを取って作り直した）のあとに回し直した。マージ後の 1 回: PASS=1744 FAIL=0 SKIP=0 EXPECTED_FAIL=0（Ran 1744 tests in 1733.7s、約 29 分）。マージ前に 1 回: PASS=1726 FAIL=0 SKIP=0（約 12.5 分）。どちらもほかのワーカーの `validate_all.py` が終わるのを待ち、idle 40% 以上・available 2000 MB 以上を確かめて 1 回ずつ回した。
- マージ後の再生成: `build_slides.py`（36 章・489 枚、差分 0）、`build_catalog.py build`（差分 0）、`validate_repository.py`（0 件）、`build_figures.py --check`（差分 0）、`check_docs.py`（リンク 文書 883 件 / 相対リンク 2001 件 / 切れ 0 件）。
- 漏洩検査（マージ後の `git diff main..HEAD` の追加行 717 行）: ログイン名・ホスト名・ホームの絶対パス・メール・トークン・料金や支払いに当たる語は、すべて 0 件。`git log main..HEAD --format=%ae` は noreply だけ。`git status --porcelain --ignored` の無視されたものは `__pycache__`・`.venv`・`node_modules`・`site/dist`・`.yomiyasu/` だけ。
- manifest: `scripts/handoff.py build --base "$(git rev-parse HEAD)"` と `verify`（最後のコミット）。
- CI: S214 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- L1-14 の本文に数値を入れるか（既定: 入れない）。16 章の字数の相殺に、つなぎの語の削りを含めた（既定: そのまま）。
- 1.27.2 の omc での再現は【未確認】のまま。U1（`optimizerNP` の既定値）・U2（OMNotebook の件数）・カタログの VCLib の欄は、一次資料・カタログが要るので扱っていない。
