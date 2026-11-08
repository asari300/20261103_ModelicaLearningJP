# S001 `rebuild-plan`

| | |
| --- | --- |
| 日付 | 2026-11-08 |
| ブランチ | `feature/s001-rebuild-plan` |
| worktree | `.git-worktree/s001-rebuild-plan` |
| Phase | 再構築 0（計画） |
| セッション文書 | `doc/sessions/S001-rebuild-plan/` |
| セッション記録 | （フック未導入。S002 で移植） |

## 依頼

リポジトリの状況を確認し、作業計画を立てる。GlobeMode を参考にディレクトリ構造を再構築する（worktree は `.git-worktree/<セッション名>`、コードは `src`、Python / Rust / Julia / Gleam / Elixir / Zig / Go から使える形）。MuJoCo・OpenFOAM・preCICE・FlowDesigner・Isaac Sim&Lab・ESP32 との連携を再考する。全体監査は Opus/medium の `ponytail-audit`、一般ワーカーは Sonnet/high、スライド・解説の推敲は 1 件ずつ Sonnet/medium の `yomiyasu`。進捗は `doc` に md。Git とセッションのまとめは GlobeMode を参照してから作業用サブエージェントを起動する。

## 決めたこと

- 教材本文は `book/` に改名し、`doc/` を開発文書にする（`doc`/`docs` 混在を避ける）。→ ADR-0001
- `tests/` はルートに残す（pytest の慣例、`validation_groups.json` の変更を最小に）。
- ローカルに `main` が無かったので `fea2a99` に作成。チェックアウト中の紛らわしい `origin/main` ブランチと主 checkout の `README.md` 差分は触らず、ユーザーに報告する。
- 既定のまま進めたこと: S 番号は S001 から。GlobeMode の `doc/assets/slides.css|js` と雛形をそのまま複製した。

## やったこと

- `main` ブランチ作成、worktree `.git-worktree/s001-rebuild-plan` を `feature/s001-rebuild-plan` で作成。
- `CLAUDE.md`、`doc/plan/rebuild.md`、`doc/adr/0001-directory-layout.md`、`doc/sessions/README.md`、`doc/sessions/S001-rebuild-plan/{slides.html,解説書.md}`、`doc/assets/`、`doc/sessions/_template/`、`log/work/_TEMPLATE.md`、`log/review/_TEMPLATE.md` を追加。
- 全体監査を Opus/medium の `ponytail-audit` で起動し、報告を `doc/audit/2026-11-08-ponytail-audit.md` に保存。

## 検証

- コードは変えていない（試験は回していない）。
- `doc/`・`CLAUDE.md`・`log/` の相対リンク切れ: 0 件（自前の grep）。スライドの `style=`: 0 件
- 監査: Must 2 / Should 10 / Nice 2、試験は 1 本も回していない（load 27）
- 漏洩検査: コミット前の `git diff --cached` で 0 件

## 残したこと

- S002 以降は `doc/plan/rebuild.md` の表。main へのマージと push は検査のあと。
- 監査の指摘は S004 で、失敗する試験で再現してから直す。
