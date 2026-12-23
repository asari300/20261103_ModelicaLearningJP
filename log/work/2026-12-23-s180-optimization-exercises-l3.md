# S180 `optimization-exercises-l3`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s180-optimization-exercises-l3` |
| worktree | `.git-worktree/s180-optimization-exercises-l3` |
| Phase | 掘り下げ資料 |
| セッション文書 | `doc/sessions/S180-optimization-exercises-l3/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

最適化・スイープ・同定の掘り下げ資料 L3（12 ページ）に、L1・L2（S174）と同じ型の確かめる問い（解答つき、1 ページ 2〜3 問、全体 26〜34 問）を足す。解答の数字を試験で守り、入口・サイトの試験・入口の文書に L3 を足す。

## 決めたこと

- 32 問（手計算 9・実行 4・解釈 5・選ぶ 10・誤り 11・段 17。全ページに「段」）。
- omc・SciPy・SALib・Optuna・FMPy は呼ばない。ツールが要る実行は「（任意）」の 1 行にとどめ、解答は記録の CSV の値。
- 試験は既存の `tests/test_optimization_exercises.py` に L3 のクラスを足し、値は `tests/opt_ex_l3.py`（L1・L2 の検査は変えない）。
- ページ本文は変えない。食い違いは見つけなかった。
- 問いの数は入口の表に書いた。ユーザーと決めたことは無い（既定で進めた）。

## やったこと

- 新規: `book/deep-dive/optimization/exercises/l3.md`、`tests/opt_ex_l3.py`、`doc/sessions/S180-optimization-exercises-l3/{slides.html,解説書.md}`、`doc/yomiyasu/2026-12-23-S180-optimization-exercises-l3.md`、この記録。
- 変更: `book/deep-dive/optimization/index.md`（L3 行）、`tests/test_optimization_exercises.py`（L3 のクラス）、`tests/test_site_build.py`（L3 を足し、問いの 3 枚）、`book/deep-dive/README.md`（検査の行）、`book/index.md`・`README.md`（問いへの案内）、索引 3 つ（`doc/sessions/README.md`、`doc/yomiyasu/README.md`、`doc/plan/rebuild.md`）。

## 検証

- 実行した（手元）: `scripts/validate_all.py`（core。main の c5c64b7 を取り込んだ状態）: PASS=1093 FAIL=0 SKIP=0（約 602 秒）。
- 実行した（手元）: `scripts/validate_repository.py`: 0 validation error(s)。
- 実行した（手元）: `scripts/build_figures.py --check`: 45 モジュール、482 ファイル、差分 0、誤り 0。
- 実行した（手元）: `.claude/skills/session-docs/check_docs.py`: 文書 704 件、相対リンク 1828 件中の切れ 0 件。
- 実行した（手元）: `mise run site:check`（ビルドと `tests/test_site_build.py`）: 15 件 OK。`book/` を変えたので必須の検査。
- 実行した（手元）: yomiyasu のスキル（run、種類 manual、`--no-record`。verify は未実行。意味が変わる恐れ 3 件は自分で書いたかぎ括弧内の「版」→「バージョン」で意味は同じ）。
- 監査の教訓の適用で、理由・問いの文を 12 件直した（試験が見つけた書き方の直し 9 件は別）。
- 実行しなかった: omc・SciPy・SALib・Optuna・FMPy（試験は呼ばない。記録の CSV を読むだけ）。S178 はまだ main に入っておらず、ページの数字・文言の変更との突き合わせは未実施（`page_has` の試験が見張る）。
- 差分の漏洩検査と manifest の `verify`: 最後のコミットで実施（結果は最終報告に書く）。

- 実行した（手元）: `tests/test_optimization_exercises.py` 12 件 OK（L1・L2 の 6 件と L3 の 6 件。約 3 秒）。
- 解答の数字: 試験が CSV・関数・式から計算し直すもの 126 個。問題の文に与えた数字 187 個（表は FACT で CSV と照合した分を含む）。試験の外は 10 未満の整数など「significant」でない数字。
- 負の確認: 解答の 2.29 を 2.39 に変えると試験が落ちることを確かめ、戻した。
- CI（push 後）: S180 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- `mise install --locked` は bun@latest が lockfile に無く失敗した。`sh scripts/setup.sh` で `.venv` を作った。
