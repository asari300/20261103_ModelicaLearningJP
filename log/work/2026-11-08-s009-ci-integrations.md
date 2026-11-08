# S009 `ci-integrations`

| | |
| --- | --- |
| 日付 | 2026-11-08 |
| ブランチ | `feature/s009-ci-integrations` |
| worktree | `.git-worktree/s009-ci-integrations` |
| 段階 | 再構築 2（言語と CI） |
| セッション文書 | `doc/sessions/S009-ci-integrations/` |
| セッション記録 | コミットしていない（S003 と同じ。ユーザーの判断待ち） |

## 依頼

ユーザーの指示「テストは GitHub Actions」の続き。S004 の移動が main に入ったので、Rust・FMI・SSP・通信の試験を CI に足した。並行して S005（監査の修正）を同じ 1 体のサブエージェントが別 worktree で進めている。

## 決めたこと

- rust ジョブに fmi-feedthrough のモックの試験と実 FMU の `--ignored` の試験。fmi ジョブは `--fmi --ssp`。protocols ジョブは Python 3.12 の `.venv-protocols`。
- 参照 FMU は毎回取得（版と SHA-256 は固定）。キャッシュは足さない。
- browser 群は CI に入れない（手元の render で確かめる）。
- 計画の番号: S009 を CI の拡張に使い、preCICE を S010、yomiyasu を S011〜 に繰り下げた。

## やったこと

- 変更: `.github/workflows/ci.yml`（rust に 3 段、fmi と protocols のジョブ）、`mise.toml`（`rust:test` に fmi-feedthrough、`fmi:test`）、CLAUDE.md の 3 節、`/finish-session`、ADR-0003 の結果、計画、索引。
- 追加: セッション文書、この作業記録。

## 検証

- 手元: core PASS 42 / FAIL 0 / SKIP 0、FMI 9/0/0、SSP 5/0/0、protocols 7/0/0（Python 3.12 の別環境）、fmi-feedthrough のモック 5 件と実 FMU 1 件（`t=1 output=2`）。
- 直前の CI: run 42457391306（S004 のマージ）で core・lang・rust 成功。
- この push の CI: 下に記入。

## 残したこと

- browser 群の CI。
- 参照 FMU のキャッシュ（取得が遅くなったら `actions/cache`）。
