# S173 `solver-deep-dive-exercises`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s173-solver-deep-dive-exercises` |
| worktree | `.git-worktree/s173-solver-deep-dive-exercises` |
| Phase | 掘り下げ資料 |
| セッション文書 | `doc/sessions/S173-solver-deep-dive-exercises/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

掘り下げ資料のソルバー L1（11 ページ）と L2（12 ページ）に、確かめる問いを 1 ページ 2〜3 問、全体で 50〜65 問、解答つきで足す。型は `book/deep-dive/README.md` に 1 節で書き、最適化と L3 のセッションが使えるようにする。解答の数字は試験が計算し直す。

## 決めたこと

- 置き場は `book/deep-dive/solvers/exercises/l1.md`・`l2.md`。ページの本文は変えない。
- 解答の数字は、CSV・既存の関数（既定以外の引数）・手計算の式のどれかで裏づけ、`tests/test_solver_exercises.py` が両方向に照合する。
- 既存の関数に引数は足していない。既存の CSV の値と既存の試験の期待値は変えていない（`tests/test_site_build.py` のページ数の期待値だけ、確かめる問いの 2 ページ分を足した）。
- ユーザーと決めたことは無い（依頼のとおり既定で進めた）。

## やったこと

- 新規: `book/deep-dive/solvers/exercises/{l1,l2}.md`、`tests/test_solver_exercises.py`、`doc/sessions/S173-solver-deep-dive-exercises/{slides.html,解説書.md}`、`doc/yomiyasu/2026-12-23-S173-solver-exercises.md`、この作業記録。
- 変更: `book/deep-dive/README.md`（型の節と検査の表に 1 行）、`book/deep-dive/solvers/index.md`（「確かめる問い」の表）、`tests/validation_groups.json`（core に登録）、`tests/test_site_build.py`（ページ数の期待値と、確かめる問いへのリンクの検査）、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`（各 1 行）。

## 検証

- 実行した（手元）: `python3 tests/test_solver_exercises.py` 6 件 OK（約 4 秒）。問い 60 問（L1 31、L2 29）。解答に書いた数字（小数点・指数つき、または 10 以上の整数）のうち、問題の文で与えた数字を除いた 305 個を、試験が関数・式・CSV から計算し直して、書いた桁まで照合する。与えた数字は 136 個で、試験の外。
- 実行した（手元）: `tests/test_deep_dive_shape.py` 11 件 OK。`tests/test_site_build.py` 15 件 OK（`npm ci` と Astro のビルド 160 ページのあと）。
- 実行した（手元）: yomiyasu のスキル（run と verify、種類 manual）。意味が変わる恐れ 0 件。
- 最終の `scripts/validate_all.py`（core、main の S171 を取り込んだ後）: PASS=1058 FAIL=0 SKIP=0（945.7 秒）。1 回目は PASS=1057 FAIL=1 で、`tests/test_book_commands.py` が、解答ファイルの冒頭の実行例（`cd` と `import` が別のコードの囲み）を解決できなかった。1 つの囲みにまとめて直し、全体をやり直した。
- `check_docs.py`: 文書 674 件、リンク 1779 件中の切れ 0 件
- `scripts/validate_repository.py`: 0 validation error(s)
- `scripts/build_figures.py --check`: 44 modules, 471 files, 0 differences, 0 errors（main を取り込む前に実行。取り込んだ S171 は図に触れていない）
- manifest の `verify`: 最後のコミットで実施
- CI（push 後）: S173 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- セッション記録の `--check`: 親が行う。
- 差分の漏洩検査（`/home/`・ログイン名・メール・トークン）: 追加行 0 件（`git log main..HEAD --format=%ae` は noreply のみ）

## 残したこと

- 試験の外の数字: 問題の文で与えた 136 個と、解答に書いた 10 未満の整数（歩数・回数・次数）。
- `mise install --locked` は、全体の pnpm・bun の固定で失敗した。`sh scripts/setup.sh` で `.venv` を作った。
- L3 と最適化の問いは別のセッション。
