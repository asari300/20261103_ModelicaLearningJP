# S150 `marimo-solver-deep-dive`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s150-marimo-solver-deep-dive` |
| worktree | `.git-worktree/s150-marimo-solver-deep-dive` |
| Phase | 教材（marimo） |
| セッション文書 | `doc/sessions/S150-marimo-solver-deep-dive/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

所有者の指示（2026-12-02）「小さな章ごとに marimo にスライド・解説・`.mo` の実行スクリプトをまとめた `.py` を `src/marimo` に作る」と、2026-12-16 の「ソルバーの掘り下げ資料は、まず外観、必要に応じて能動的に」を受けて、`book/deep-dive/solvers/` の L1・L2（と L3-6・L3-7）の実験を、学習者が値を動かして確かめられるノートにする。候補 6 本。既存の `src/Python/solvers/` の関数だけで作る。依存・CI の定義・サイトは変えない。

## 決めたこと

- 6 本すべて作った。外した候補は無い。外したのは L3 の omc・Rumoca・FMPy が要る実験（実行体が要る）で、events ノートは `me_events.csv` の記録を読んで、Python の計算が同じ値（127 回・137.6 s・124 回）を再現することを示すだけ。
- 計算は共有の部品 `src/marimo/_dd_solver.py`（marimo を import しない）に束ねた。ノートはセル以外の関数を持たない（試験で見る）。
- `thermostat_switches`（サーモスタットの切替を格子の終わりで探す約 15 行）だけは、部品に新しく書いた。S147 の `tests/test_solver_audit.py` の `detect` と同じ手順で、`src/Python/solvers/` には無い（その挙動に触れない指示）。
- `scripts/marimo_check.sh` の glob に `src/marimo/dd_*.py` を足した（CI の `marimo` ジョブは `ci.yml` を変えず、このスクリプトを回すので波及しない）。`tests/marimo_strict.py` の字下げの検査も `dd_*.py` を見る。
- ページへの案内: 余裕のある L1-3・L1-4・L1-5・L1-6 の「もっと深く」に 1 行（最大 3992 字）。L1-7・L2-2・L2-3・L3-6・L3-7・L3-9 は 3982〜3996 字で足せないので、`index.md` に「動かして学ぶ」の表を足した（表は字数に数えない。index は 683 字）。
- サイトには載せない（ADR-0008・0009）。`site/` は触っていない。

## やったこと

- 新規: `src/marimo/_dd_solver.py`、`src/marimo/dd_solver_{explicit_implicit,order,step_control,stability,events,cosim}.py`、`tests/test_marimo_dd_solver.py`（18 件）、`doc/sessions/S150-marimo-solver-deep-dive/{slides.html,解説書.md}`、この作業記録。
- 変更: `scripts/marimo_check.sh`、`tests/marimo_strict.py`（glob）、`tests/validation_groups.json`（core に 1 行）、`src/marimo/README.md`（一覧と検査の表）、`book/deep-dive/solvers/{index,l1-3-explicit-implicit,l1-4-order-accuracy,l1-5-stiffness,l1-6-step-control}.md`、`doc/sessions/README.md`・`doc/plan/rebuild.md`（各 1 行）。
- 触っていない: `book/chapters/`、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`site/`、`book/deep-dive/optimization/`、`data/`、`src/Python/solvers/`、`requirements-marimo.txt`。

## 検証

数字で書く。

- 実行した（手元）: `mise run marimo:check` は `marimo check` が 42 本で終了コード 0、42 本すべて `ran`、`tests.marimo_strict` 3 件 OK。スクリプト本体の所要時間は前（`dd_*` なし、36 本）56.9 秒、後（42 本）68.3 秒。うち `tests.marimo_strict` は 14.6 秒から 19.6 秒。CI の `marimo` ジョブは約 1 分（`timeout-minutes` 10）で、依存の取得を含めて +11 秒ほど。
- 実行した（手元）: 各ノートをスクリプトとして実行した時間は 0.9〜2.3 秒（order 2.3、stability 1.4、cosim 1.0、step_control 1.0、events 0.9、explicit_implicit 0.9）。ボタンは step_control の 1 か所（`control.compare`、約 0.1 秒）。
- 実行した（手元）: `tests.test_marimo_dd_solver` 18 件 OK。既定の値と格子の値の照合: `limit_scan.csv` 7 行、`two_mode.csv` 7 行、`order_slopes.csv` 11 行 × 3 方法の誤差と傾き、`adaptive_tolerance.csv` 3 行・`adaptive_trace.csv` の全行・`adaptive_late_step.csv` 4 行・`fixed_vs_adaptive.csv` 4 行、`stability_limits.csv` 6 行・`stability_stepper.csv` 8 行、`heater_fixed.csv` 9 行・`ball_bounce.csv` 5 行・`missed_crossings.csv` 4 行・`me_events.csv`（RoomControl の Euler の 1 s と 10 s）、`explicit_error.csv` 5 行 × 4 方式・`implicit_iterations.csv` 5 行 × 2 方式・`stability_limits.csv`（cosim）24 行。すべて文字列で一致。
- 実行した（手元）: `tests.test_marimo_notebooks`・`tests.test_solver_audit`・`tests.test_deep_dive_shape` を含む 56 件が OK（`tests.test_marimo_dd_solver` を足した時点）。
- 実行した（手元）: `scripts/validate_all.py`（core）は PASS=751 FAIL=0 SKIP=0（246 秒。main は 733 件前後で、この branch の新しい試験は 18 件）。
- 実行した（手元）: `scripts/build_figures.py --check` は 38 モジュール・362 ファイル・差分 0・誤り 0。`python3 scripts/build_slides.py`（`.venv`）は 36 章 489 スライド、差分なし。
- 実行した（手元）: `check_docs.py` は S150 のスライド OK、リンクは文書 597 件・相対リンク 1571 件・切れ 0。`validate_repository.py` は 0 errors。
- 実行した（手元）: `mise run site:check` は 14 件 OK（サイトは変えていない。`book/deep-dive/` の 5 ページを変えた後の確認）。
- 未実行: `marimo run` / `marimo edit` でブラウザから開いての描画（S101 が同じ型のノートで確かめた範囲。このセッションの 6 本は未確認）。スライダーの再計算は marimo の反応で、手元ではスクリプトとしての全セルの実行とセルの出力の確認（`app.run()` の出力を読む）まで。
- CI の結果: S150 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 解説書の「次回」に判断待ち 3 件（既定つき）。
- 最適化の資料のノートは未着手。
