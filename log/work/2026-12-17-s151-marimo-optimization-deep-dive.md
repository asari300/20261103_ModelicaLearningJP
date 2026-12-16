# S151 `marimo-optimization-deep-dive`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s151-marimo-optimization-deep-dive` |
| worktree | `.git-worktree/s151-marimo-optimization-deep-dive` |
| Phase | 教材（marimo） |
| セッション文書 | `doc/sessions/S151-marimo-optimization-deep-dive/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

S150 のソルバーのノートと同じ型で、`book/deep-dive/optimization/` の実験をノートにする。名前は `src/marimo/dd_optimization_<主題>.py`。計算は `src/Python/optimization/` を呼ぶだけで、依存・CI の定義・サイトは変えない。乱数を使う主題は、種を既定に固定し、種を変えると結果が変わることをノートの中で見せ、Python の版で列が変わる計算は CSV との照合を assert にしない。あわせて 2 つの宿題（S150 のサーモスタットの検出の移動、S146 の MathWorks のページの取り直し）。

## 決めたこと

- 7 本すべて作った（sweep・sensitivity・identify・search・pareto・mpc・constrained）。外した候補は無い。NSGA-II の再計算（約 25 秒）・Sobol 指数・ベイズ最適化・OpenModelica の実験は、重いか実行体が要るのでノートにしない（NSGA-II の前線は CSV を読んで重ねる）。
- 乱数: `random()` だけの計算は CSV と一致を assert。shuffle・choice・sample・randrange を使う計算（ラテン超方格・Morris・差分進化）は、性質だけを assert し、一致した数を表示する（CSV は 3.14.7、CI の `marimo` は 3.12）。
- ページへの案内: L1-6・L1-7・L1-9・L2-3・L2-7・L2-8 の「もっと深く」に 1 行（最大 3931 字）。ほかは `index.md` の表。
- 宿題 1: `thermostat_switch_times(h)` を `src/Python/solvers/events.py` に足し、`tests/test_solver_audit.py` の `detect` と `_dd_solver.thermostat_switches` が呼ぶ。
- 宿題 2: [748] のページ（HTTP 200）にあったリンク `ug/optimization-problem-formulation-for-parameter-estimation.html` を、そのまま 1 回取得（HTTP 200、題は `<title>` と `<h1>` に出る）。User-Agent は付けず、403 の回避もしていない。本文の最適化法の表（Nonlinear Least Squares の `lsqnonlin`・Gradient Descent の `fmincon`・Simplex Search の `fminsearch`・Pattern Search の `patternsearch`）を [759] として登録した。

## やったこと

- 新規: `src/marimo/_dd_optimization.py`、`src/marimo/dd_optimization_{sweep,sensitivity,identify,search,pareto,mpc,constrained}.py`、`tests/test_marimo_dd_optimization.py`（30 件）、`doc/sessions/S151-marimo-optimization-deep-dive/{slides.html,解説書.md}`、この作業記録。
- 変更: `src/Python/solvers/events.py`（関数の追加。既存の関数は変えていない）、`tests/test_solver_audit.py`・`src/marimo/_dd_solver.py`（呼び出しに替えた）、`tests/validation_groups.json`（core に 1 行）、`src/marimo/README.md`、`book/deep-dive/optimization/{index,l1-6-global-methods,l1-7-pareto-front,l1-9-multistep-mpc,l2-3-adjoint,l2-7-shooting,l2-8-nsga2,l3-7-commercial}.md`、`book/references.md`、`doc/research/sources-book.json`、`data/optimization-tools-libs/commercial.csv`、`tests/test_optimization_tools_tables.py`、`doc/sessions/README.md`・`doc/plan/rebuild.md`（各 1 行）。
- 触っていない: `book/chapters/`、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`site/`、`scripts/marimo_check.sh`（`dd_*.py` を既に回す）、`mise.toml`、`requirements-marimo.txt`、`src/Python/optimization/`、`book/deep-dive/solvers/`。

ページの字数（`prose_chars`、変更前から後）:

| ページ | 前 | 後 |
| --- | --- | --- |
| L1-6 | 3336 | 3420 |
| L1-7 | 3847 | 3931 |
| L1-9 | 3672 | 3753 |
| L2-3 | 3709 | 3798 |
| L2-7 | 3464 | 3545 |
| L2-8 | 3718 | 3802 |
| L3-7 | 2819 | 2688 |

出典の件数（`book/references.md`）: `本文` 288 から 289、合計 476 から 477、番号のある出典 474 から 475、欠番の末尾は [759] 以降から [760] 以降。

## 検証

数字で書く。

- 実行した（手元）: `mise run marimo:check` は 49 本（既存 36 + `dd_solver_*` 6 + `dd_optimization_*` 7）で `marimo check` が終了コード 0、49 本すべて `ran`、`tests.marimo_strict` 3 件 OK。`scripts/marimo_check.sh` の所要時間は前（42 本）約 62 秒、後（49 本）68.4 秒（+6 秒）。CI の `marimo` ジョブの `timeout-minutes` は 10 分。
- 実行した（手元）: 7 本のスクリプトとしての実行は 0.9〜2.6 秒（mpc 2.6、search 1.6、sweep 1.1、pareto 1.1、constrained 1.0、identify 0.9、sensitivity 0.9）。ボタンは sweep（200 個の種の誤差、1.4 秒）・identify（多項式の条件数、3.8 秒）・search（成功率の表）・constrained（部屋の障壁法、2 秒）。
- 実行した（手元）: `tests.test_marimo_dd_optimization` 30 件 OK（`.venv`、Python 3.14.7）。同じ試験を `.venv-marimo`（3.12.14）でも 30 件 OK。3.12 でのラテン超方格の一致は 32 / 32、Morris は 5 / 5（ノートの「一致した数」の表示。assert にしていない）。
- 実行した（手元）: `tests.test_optimization_tools_tables`・`tests.test_references_status`・`tests.test_optimization_audit`・`tests.test_deep_dive_shape` を含む 55 件・69 件が OK。`tests.test_solver_audit`・`tests.test_marimo_dd_solver`・`tests.test_solver_experiments` の 98 件 OK（宿題 1 の後）。
- 実行した（手元）: `scripts/build_figures.py --check` は 38 モジュール・362 ファイル・差分 0・誤り 0（`events.py` の変更の後）。
- core（`scripts/validate_all.py`）・`check_docs.py`・`validate_repository.py`・`build_slides.py`・`site:check` の結果は、下の「締めの検査」に書く。
- 未実行（手元）: `marimo edit` / `marimo run` でブラウザから開いての描画と操作。スクリプトとしての全セルの実行（セルが例外を出すと終了コードが 0 でないことは、壊したコピーで確かめた）までで、スライダーの操作は未確認。
- 未実行: CI の `marimo` ジョブ（3.12）。マージ後に親が確かめる。
- 公式の記述: [759] の最適化法 4 つは MathWorks の R2026b の文書の表の記述で、MATLAB・Simulink は実行していない。

## 締めの検査

- 実行した（手元）: `scripts/validate_all.py`（core）は PASS=809 FAIL=0 SKIP=0（約 205 秒。新しい試験は `test_marimo_dd_optimization` の 30 件）。
- 実行した（手元）: `check_docs.py` は S151 のスライド OK、リンクは文書 605 件・相対リンク 1607 件・切れ 0。`validate_repository.py` は 0 errors。`build_catalog.py build` は差分なし。`build_slides.py` は 36 章 489 スライド、差分なし。
- 実行した（手元）: `mise run site:check` は 14 件 OK（サイトは変えていない）。
- 漏洩検査: ステージした差分に `/home/`・ログイン名・メール・トークンが無いこと、`git log main..HEAD --format=%ae` が noreply だけであることは、コミットの前に確かめた（結果は報告に書く）。

- CI の結果: S151 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 解説書の「次回」に判断待ち 3 件（既定つき）。
- ブラウザでの操作の確認は未着手。L1-8・L1-10・L2-4・L2-6 のノートも未着手。
