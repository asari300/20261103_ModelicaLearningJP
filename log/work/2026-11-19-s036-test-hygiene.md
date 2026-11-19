# S036 `test-hygiene`

| | |
| --- | --- |
| 日付 | 2026-11-19 |
| ブランチ | `feature/s036-test-hygiene` |
| worktree | `.git-worktree/s036-test-hygiene` |
| Phase | 保守 |
| セッション文書 | `doc/sessions/S036-test-hygiene/` |
| セッション記録 | 統合役が扱う |

## 依頼

監査（2026-11-19）の指摘 11・12 を、再現してから直す。

## 決めたこと

- `dir=ROOT` は 5 か所とも理由が無かった（test_handoff.py の 2 か所は git init のみ。test_tooling.py の 3 か所は出力先・TESTS_DIR・VENV_DIR を絶対パスで渡す）。残した箇所は無い。
- 再発防止は、`tests/*.py` の `dir=ROOT` を数える試験にした。
- 空白入りのリンク先は、切れとして報告する。

## やったこと

- `tests/test_handoff.py`・`tests/test_tooling.py`: `TemporaryDirectory(dir=ROOT)` を既定の一時ディレクトリに。
- `tests/test_tooling.py`: scratch 検査の試験を追加。
- `.claude/skills/session-docs/check_docs.py`: `MD_SPACED` を足し、空白入りのリンク先を報告。
- `tests/test_check_docs.py`（新規 4 件）と `tests/validation_groups.json` の 1 行。
- 他の持ち分（S032・S033）に `dir=ROOT` は無かった。

## 検証

- 直す前に落ちた: scratch 検査（`test_handoff.py`・`test_tooling.py` を挙げた）、空白入りリンク（終了コード 0）。
- 直した後: `unittest tests.test_tooling tests.test_handoff tests.test_check_docs` 12 件 OK。
- `check_docs.py`（実物）: 文書 137 件 / 相対リンク 365 件中の切れ 0 件。
- `validate_repository.py`: エラー 0 件。
- `mise run check`・`lang:test` は回していない（統合役）。
- セッション記録の `--check`・漏洩検査: 統合役。

## 残したこと

- `check_docs.py` は `book/` のリンクを見ない。
- 索引・計画・manifest は統合役が書く。
