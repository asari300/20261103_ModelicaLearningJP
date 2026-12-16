# S129 `optimization-deep-dive-2`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s129-optimization-deep-dive-2` |
| worktree | `.git-worktree/s129-optimization-deep-dive-2` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S129-optimization-deep-dive-2/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

最適化の掘り下げ資料（S127 が入口と L1-1〜L1-4 を作った。27 ページ中 4 ページ）に、L1-5 勾配を使う最適化、L1-6 大域的な方法、L1-8 モンテカルロ法と不確かさ、L1-11 計算コストと再現性を足す。標準ライブラリだけの実験、数値は `data/optimization/` の出力から、字数は 2500〜4000 字、出典は [380]〜[399]。CI の結果: S129 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 決めたこと

- 変数は `ln G`・`ln C`（L1-4 のスケーリング）。勾配は 33 章の閉形式の感度から `-2 Jᵀr`。差分の勾配は BFGS に当て、評価を差分の分も含めて数える（既定のまま進めた）。
- 谷が複数ある例は Rastrigin 関数（33 章の `SSE(G, C)` は谷が 1 つなので、20 回の多スタートが同じ解に着くことだけ載せた）。部屋のモデルではないとページに書いた。
- 差分進化の `F = 0.5`・`CR = 0.9` は調整しない。個体数だけ 20 と 50 を比べた。5 変数は 40 試行（計算時間のため）。
- モンテカルロは 33 章の `estimate_gain` を呼び、引く順（温度差、次に電力）を 33 章と同じにして、種 34・1000 回で 33 章の数字に一致させた。厳密な標準偏差は式で出した（`E[dT²] E[1/P²] / 4 − E[g]²`）。
- 実測の時間（並列の池）は `data/` にもページの照合にも入れず、「この機械で約…」と 2 回測った範囲で書いた。
- 既存ページの本文は変えず、「もっと深く」の節にリンクだけを足した（L1-1・L1-2・L1-3・L1-4）。OpenModelica・商用ツールは実行していない。

## やったこと

- 実験: `src/Python/optimization/{gradient,globalopt,montecarlo,cost}.py`、図のモジュール `fig_optimization.py` に 4 つの部（gradient_part・global_part・monte_carlo_part・cost_part）、`data/optimization/` に CSV 11・SVG 3（既存の 23 ファイルはバイト不変）。
- ページ: `book/deep-dive/optimization/{l1-5-gradient-methods,l1-6-global-methods,l1-8-monte-carlo,l1-11-cost-reproducibility}.md`、入口 `index.md`（4 行を あり に、表のリンク）、既存 4 ページの「もっと深く」。
- 試験: `tests/test_optimization_experiments.py` に 25 件（勾配 7・大域 6・モンテカルロ 5・コストと再現 7）、`tests/test_deep_dive_shape.py` のページ一覧。
- 文書: `book/glossary.md`（11 項）、`book/references.md`・`doc/research/sources-book.json`（[380]〜[395]、件数の表と欠番の行）、セッション文書、索引、計画。
- 変えていない: `book/chapters/`、`site/`、`book/deep-dive/README.md`、`book/deep-dive/solvers/`、`src/Python/solvers/`、`CLAUDE.md`、`.github/`、`catalog/`。

## 検証

実行した（手元、Python 3.14.7、CPU idle 85% 以上で実行）。

- `tests/test_optimization_experiments.py`: 53 件 OK（約 54 秒。S127 の 28 件 + 25 件）。
- `tests/test_deep_dive_shape.py`・`tests/test_references_status.py`: 18 件 OK。
- `scripts/build_figures.py --check`: 26 モジュール、188 ファイル、差 0、誤り 0（このうち最適化は CSV 11・SVG 3 を追加）。
- `scripts/validate_repository.py`: 誤り 0。`build_slides.py`（.venv）: 36 章 489 スライド、差分なし。`build_catalog.py build`: 差分なし。
- `check_docs.py`: 文書 526 件・相対リンク 1415 件・切れ 0 件。
- 字数（ページ、コード・表・見出し・出典を除く、試験と同じ数え方）: L1-5 3570、L1-6 3248、L1-8 3217、L1-11 3684。既存ページは L1-1 3862 → 3896、L1-2 3888 → 3934、L1-3 3829 → 3850、L1-4 4111 → 4149（「もっと深く」のリンク行。L1-4 は元から 4000 を超えている）。
- 実験の実行時間: `fig_optimization.py` が約 25 秒（5 変数の差分進化と多スタートが大半）。
- 章の字数: `book/chapters/` は変えていない。

未実行: OpenModelica の `-override`・感度・`optimize`、商用ツール、実 FMU・実測データでの同定、marimo ノート、GitHub Actions（親がマージ後に確認）。

## 残したこと

- L1-7・L1-9・L1-10、L2 の 8 ページ、L3 の 8 ページ（順番の提案は解説書の「次回」）。
- 出典の件数の表と欠番の行、用語集の末尾は、並行の S128・S126 と同じ場所なので、親が統合でそろえ直す。
