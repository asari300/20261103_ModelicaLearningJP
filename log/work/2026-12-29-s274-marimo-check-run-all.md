# S274 `marimo-check-run-all`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s274-marimo-check-run-all` |
| worktree | `.git-worktree/s274-marimo-check-run-all` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S274-marimo-check-run-all/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

`scripts/marimo_check.sh` を、1 本のノートが落ちても残りを全部回してから失敗する形に直す。先に失敗する試験を書く。

## 決めたこと

- 失敗はその場で `failed <ファイル> (終了コード)`、最後に `FAILED: <名前> (終了コード)` を 1 行ずつ。1 つでも在れば終了コード 1。`marimo check` と `tests.marimo_strict` の失敗も同じ扱い。
- `set -e` を外し、`set -u` は残した。`mise run marimo:check` は `sh scripts/marimo_check.sh` を呼ぶだけなので、`mise.toml` は変えない。
- `src/marimo/README.md`・`book/deep-dive/README.md` に「最初に落ちたノートで止まる」「名前を順の最後にする」に当たる記述は無かったので、直していない。

## やったこと

- `tests/test_marimo_check_runs_all.py`（5 件。代役の marimo・python と一時の木。`tests/validation_groups.json` の core に登録）、`scripts/marimo_check.sh`。

## 検証

- 直す前の試験: 5 件中 4 件が失敗（全部通る 1 件だけが通った）。直した後: 5 件が通った。
- 手元の実行（omc なし、marimo 0.26.0）: `MARIMO_VENV=… sh scripts/marimo_check.sh` は終了コード 0、288 秒、`ran` 83 行、`failed` 0 行、`tests.marimo_strict` は 7 件が通った。
- 追加の検査の件数は下の「締めの検査」。
- CI: run の ID: 【親が記入】
