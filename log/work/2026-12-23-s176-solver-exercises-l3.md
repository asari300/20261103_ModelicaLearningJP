# S176 `solver-exercises-l3`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s176-solver-exercises-l3` |
| worktree | `.git-worktree/s176-solver-exercises-l3` |
| Phase | 掘り下げ資料 |
| セッション文書 | `doc/sessions/S176-solver-exercises-l3/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

ソルバーの掘り下げ資料 L3（12 ページ）に、L1・L2 と同じ型の確かめる問い（解答つき、1 ページ 2〜3 問、全体 26〜34 問）を足す。解答の数字を試験で守る。

## 決めたこと

- 31 問（手計算 13・実行 5・解釈 4・選ぶ 8・誤り 13・段 16。全ページに「段」）。新しい種類「選ぶ」を型の README に足した。
- omc・Rumoca・FMPy は呼ばない。ツールが要る実行は「（任意）」の 1 行にとどめ、解答は記録の CSV の値。
- 試験は新しいファイル `tests/test_solver_exercises_l3.py`（L1・L2 の試験は変えない）。
- ページ本文は変えない。食い違い 2 件（L3-6 の 77 行目）は解説書の「次回」に位置と再現方法を書いた。
- 問いの数は入口の文書に書かない（pointer の 1 行だけ）。ユーザーと決めたことは無い（既定で進めた）。

## やったこと

- 新規: `book/deep-dive/solvers/exercises/l3.md`、`tests/test_solver_exercises_l3.py`、`doc/sessions/S176-solver-exercises-l3/{slides.html,解説書.md}`、`doc/yomiyasu/2026-12-23-S176-solver-exercises-l3.md`、この記録。
- 変更: `book/deep-dive/solvers/index.md`（L3 行）、`book/deep-dive/README.md`（選ぶの種類と検査の行）、`book/index.md`・`README.md`（問いへの 1 行）、`tests/validation_groups.json`、索引 3 つ（`doc/sessions/README.md`、`doc/yomiyasu/README.md`、`doc/plan/rebuild.md`）。

## 検証

- 実行した（手元）: `tests/test_solver_exercises_l3.py` 6 件 OK（約 1.4〜3.7 秒）。
- 実行した（手元）: `scripts/validate_all.py`（core。main の 9bfe440 を取り込んだ状態）: PASS=1080 FAIL=0 SKIP=0。
- 実行した（手元）: `scripts/validate_repository.py`: 0 validation error(s)。
- 実行した（手元）: yomiyasu のスキル（run、種類 manual、`--no-record` のため verify は未実行。意味が変わる恐れ 0 件）。
- 監査の 8 点の適用で約 11 件を直した（詳細は解説書の 5 節）。
- 実行しなかった: omc・Rumoca・FMPy（試験は呼ばない。記録の CSV を読むだけ）。
- 実行した（手元）: `.claude/skills/session-docs/check_docs.py`: 文書 691 件、相対リンク 1804 件中の切れ 0 件。
- 実行した（手元）: `scripts/build_figures.py --check`: 45 モジュール、482 ファイル、差分 0、誤り 0。
- 実行した（手元）: `mise run site:check`（`npm ci` とビルド、`tests/test_site_build.py`）: 15 件 OK。`book/` を変えたので必須の検査。
- 差分の漏洩検査（`/home/`・ログイン名・メール・トークン）と、manifest の `verify`: 最後のコミットで実施（結果は最終報告に書く）。
- CI（push 後）: S176 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- L3-6 の 77 行目の食い違い 2 件（約 1.09 s は 1.08 s、許容誤差 1e-8 で 106 回は最大刻み 100 s の行）。直していない。
- `mise install --locked` は bun@latest が lockfile に無く失敗した。`sh scripts/setup.sh` で `.venv` を作った。
