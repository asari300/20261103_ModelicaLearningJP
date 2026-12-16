# S145 `solver-deep-dive-guide-comparison`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s145-solver-deep-dive-guide-comparison` |
| worktree | `.git-worktree/s145-solver-deep-dive-guide-comparison` |
| Phase | ソルバーの教材（最後の 2 ページ） |
| セッション文書 | `doc/sessions/S145-solver-deep-dive-guide-comparison/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

ソルバーの掘り下げ資料の最後の 2 ページ（L1-8 ソルバーの選び方の早見、L2-8 方法の特性の比較表）を書き、25 ページをそろえる。どちらもほかの 23 ページの数字と結論を並べ直すページで、新しい主張・新しい実験・新しい出典を足さない。23 ページを CSV と突き合わせ、食い違いを報告する。

## 決めたこと

- 横並びの数字は、既存の CSV を読むだけの図のモジュール `src/Python/figures/fig_solver_summary.py` が `data/solver-summary/summary.csv`（51 行）に集める。再計算しない。ページの表の行は CLAIMS で照合する。
- 条件（許容誤差・刻み・出力点・道具の版）を列に書き、順位をつけない。剛い系は別の系が 2 種類あり、その旨を書いた。
- 出典は新しい番号を足さず、既存の番号を再利用した（L1-8 は 10 件、L2-8 は 31 件）。`references.md`・`sources-book.json` は変えていない。
- 既定で進めた判断（所有者の判断待ち）は解説書の「次回」に 1 件 1 行で書いた。

## やったこと

- 新規: `book/deep-dive/solvers/l1-8-choosing.md`（地の文 3435 字）、`l2-8-comparison.md`（3356 字）、`src/Python/figures/fig_solver_summary.py`、`data/solver-summary/{summary.csv,README.md}`、`tests/test_solver_summary.py`（`tests/validation_groups.json` に登録）、`doc/sessions/S145-solver-deep-dive-guide-comparison/{slides.html,解説書.md}`。
- 変更: `book/deep-dive/solvers/index.md`（2 行を「あり」、入口の表に 2 行、説明文）、L3-1（3 か所。4007 から 4003 字）、L1-1・L1-4・L2-7（古い「予定」「準備中」。字数は増やしていない）、`doc/plan/rebuild.md`・`doc/sessions/README.md` に各 1 行。

## 検証

- 実行した（手元）: `python3 scripts/build_figures.py --check` は 35 モジュール、322 ファイル、差分 0、誤り 0。
- 実行した（手元）: `tests/test_solver_summary.py` と `tests/test_deep_dive_shape.py` は 24 件 OK。
- 実行した（手元）: `.venv/bin/python scripts/validate_all.py`（core）は PASS=653 FAIL=0 SKIP=0（178 秒）。
- 実行した（手元）: `scripts/build_slides.py` は 36 章 489 スライド（差分なし）。
- 実行した（手元）: `check_docs.py` のスライドは OK（S145 を含む）。リンクの検査は締めのコミットのあとの結果を下に書く。
- 残る「準備中」: `grep -rn 準備中 book/deep-dive/solvers/` は 0 件。
- 字数（`tests/test_deep_dive_shape.py` と同じ数え方）: L1-8 は 3435、L2-8 は 3356。L3-1 は 4007 から 4003、L1-4 は 3226 から 3223、L1-1 は 2766 のまま、L2-7 は 3689 から 3743（上限 4000 以内）。
- 未実行: omc・Rumoca・FMPy・商用ツール（このセッションでは新しい実行をしていない）。mermaid の描画（ブラウザ）は確かめていない。
- CI の結果: S145 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 食い違い 6 件のうち、`dassl` の元のコード（手引きは DASPK2.0、ソースは DDASKR）と、切替時刻の誤差 137.6 s が 2 つの別の実行で同じ値になる件は、直していない（解説書の第 6 節）。
- 密出力の列は、SciPy の RK45 のほかは「未扱い」。
- Radau IIA・Rosenbrock の類は未実装・未実行で、出典の記述だけを並べた。
