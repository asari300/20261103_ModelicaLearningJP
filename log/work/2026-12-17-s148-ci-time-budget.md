# S148 `ci-time-budget`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s148-ci-time-budget` |
| worktree | `.git-worktree/s148-ci-time-budget` |
| Phase | 運用（CI） |
| セッション文書 | `doc/sessions/S148-ci-time-budget/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

core の試験が増えて、CI の `browser` ジョブが `timeout-minutes: 15` で打ち切られた回（run 49831632657）があった。`fmi`・`protocols`・`browser` が core を回し直す重複を除き、各ジョブの所要時間と余裕を数字で把握し、余裕の小さいジョブだけ手当てする。試験の中身・件数は減らさない。

## 決めたこと

- `scripts/validate_all.py` に `--no-core` を足した。既定の挙動は変えない。旗だけで任意群の旗が無いと終了コード 2 で止める。
- CI の `fmi`・`protocols`・`browser` が `--no-core` を付ける。`mise.toml` のタスクは変えない（手元は core も回す）。
- `timeout-minutes` は変えない（余裕が 2 倍に満たないジョブが無い。外部の遅さは再実行で対処）。
- 網羅の試験を `tests/test_ci_workflow.py` に足した。`tests/validation_groups.json` は変えていない。
- core の遅い試験は、`test_solver_experiments.PagesMatchTheOutput` の 2 件だけ「クラスで 1 回」にした。

## やったこと

- 変更: `scripts/validate_all.py`、`.github/workflows/ci.yml`（3 step と注記）、`tests/test_ci_workflow.py`（試験 4 件）、`tests/test_repro_capstone.py`（試験 1 件）、`tests/test_solver_experiments.py`（クラスで 1 回）、`CLAUDE.md` の 3 節の CI の記述（1 文）。
- 新規: `doc/sessions/S148-ci-time-budget/{slides.html,解説書.md}`、この作業記録。`doc/sessions/README.md`・`doc/plan/rebuild.md` に各 1 行。
- 触っていない: `book/`、`catalog/`、`.claude/`、`site/`、`data/`、`src/` の計算のコード、`tests/validation_groups.json`、`mise.toml`。02 章は `ci.yml` のジョブ数・step 数（名前だけ変えた）が同じなので、波及なし（`tests/test_ch02_environment.py` が通る）。

## 検証

- 実行した（手元）: `.venv/bin/python scripts/validate_all.py` 相当（`validate_all.sh`）は core 711 件 PASS=711 FAIL=0 SKIP=0（222.9 秒。main は 706 件で、この branch は試験を 5 件足した）。
- 実行した（手元）: `validate_all.py --no-core --site`（`mise run site:build` の後）は `CORE: NOT RUN`、SITE 14 件 PASS、終了コード 0。`--no-core` だけは終了コード 2。
- 実行した（手元）: `tests.test_ci_workflow` と `tests.test_ch02_environment` は 59 件 OK（網羅の試験 4 件を含む）、`tests.test_repro_capstone` は 5 件 OK。
- 実行した（手元）: `mise run site:check` は 14 件 OK。`python3 .claude/hooks/test_save_session_log.py` は OK。
- 実行した（手元）: `python3 scripts/build_slides.py` は 36 章 489 スライド（差分なし）。`check_docs.py` は S148 のスライド OK、リンクは文書 586 件・相対リンク 1533 件・切れ 0。`validate_repository.py` は 0 errors。
- 実行した（手元）: `scripts/build_figures.py --check` は 38 モジュール、362 ファイル、差分 0、誤り 0（69 秒）。
- 計測（手元、1 回）: core の遅い試験の上位 15 件と、図のモジュールごとの組み立て時間は解説書の第 6 節。`test_solver_experiments.PagesMatchTheOutput` の 2 件は合計 10.6 秒から 5.6 秒。
- 計測（GitHub Actions の記録、読み取りだけ）: 2026-12-16 の main の成功した run 18 本から、全 15 ジョブの中央値・最大・余裕（解説書の第 2 節）。
- 未実行（CI）: 変更後の `fmi`・`protocols`・`browser` ジョブ。FMPy・BACpypes3・Chromium は手元に無く、`--no-core` の挙動は `--site` と偽の群（`test_repro_capstone`）で確かめた。
- ステージした差分の漏洩検査: ログイン名・メール・ホスト名・トークン・`/home/` の追加行 0 件（コミットの前に `git diff --cached` を検索）。コミットの作者メールは noreply。

## 残したこと

- 解説書の「次回」に判断待ち 3 件（既定つき）。
- CI の結果: S148 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
