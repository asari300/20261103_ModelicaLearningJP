# S211 `fix-propagation-notebooks`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s211-fix-propagation-notebooks` |
| worktree | `.git-worktree/s211-fix-propagation-notebooks` |
| Phase | 保守（本文の直しの写しの検証） |
| セッション文書 | `doc/sessions/S211-fix-propagation-notebooks/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

2026-12-23・24 に章 25 本と掘り下げ 77 ページへ入れた約 190 件の直しが、`src/marimo/` のノート 67 本と章の図解 36 本（`.excalidraw`・`-diagram.svg` の文字を含む）に、古い言い方のまま残っていないかを独立に調べる。ページの側が怪しいときは直さず報告する。途中で親から `src/marimo/README.md` の写し 1 件（最適化の「ノートにしていないページ」）が持ち分に足された。

## 決めたこと

- 写しは、直す前のページの文（言い換えを含む）、今のページと食い違う文、ノート自身の計算と食い違う文。ページとノートのどちらが合うかは、ページの文でなく再計算（`data/fix-propagation-notebooks-2026-12/`）で決めてから直した。
- 先に落ちる試験（`tests/test_fix_propagation_notebooks.py`）を書き、3 項目が失敗することを確かめてから直した。README の追加分も、2 項目が失敗することを確かめてから直した。
- 直したのはノート 9 本 13 か所、図解 6 本（HTML 5、Excalidraw 1。SVG は `scripts/render_excalidraw.py` で書き出し直し）、README 2 か所。条件が見出しに無いだけで、隣に条件が書いてあるもの 3 件は直さなかった。
- ユーザーと決めたことは無く、すべて既定で進めた。ページ（章・掘り下げ・演習・用語集・入口）は触っていない。

## やったこと

- `src/Python/figures/fix_propagation_notebooks_records.py`（標準ライブラリと既存の関数だけ）と、記録 `data/fix-propagation-notebooks-2026-12/`（CSV 8 本）。
- ノート: `ch05_euler_stability.py`・`ch10_room_control.py`・`ch13_aixlib_order_and_uses.py`・`ch15_heat_pump_cop.py`・`ch36_capstone_sweep.py`・`dd_solver_clock.py`・`dd_solver_cosim.py`・`dd_solver_init.py`・`dd_solver_order.py`。
- 図解: `ch09`・`ch15`・`ch22`・`ch28`・`ch36` の `.src.html` と `.html`、`ch25-cosim-master.excalidraw` と `-diagram.svg`。
- `src/marimo/README.md`: 最適化の「ノートにしていないページ」を入口 `book/deep-dive/optimization/index.md`（main の 9e9d18f）と同じ 17 ページの形に、ch29 の「本物」を「自作」に。
- 報告 `doc/audit/2026-12-25-fix-propagation-notebooks.md`、yomiyasu の記録 `doc/yomiyasu/2026-12-25-S211-fix-propagation-notebooks.md`、セッション文書、索引 3 つ。

## 検証

- `tests/test_fix_propagation_notebooks.py`: 13 項目。直す前に 3 項目、README の追加分で 2 項目が失敗し、直したあと OK。`tests.test_entry_docs_counts` も OK。
- `marimo check` 9 本: 0 件。スクリプト実行 9 本: 終了コード 0（`.venv-marimo` は S207 の worktree のものを借りた。新しくは作っていない）。
- `scripts/marimo_browser_check.py --skip-label omc`（9 本）: 部品 28、変化を確かめた 26、押さなかった 2、不具合 0。
- `sh scripts/explainers.sh build`: 36 本を作り直し、変わったのは 5 本。`explainers:check`: 終了コード 0（変えた 5 本は描画の検査も問題なし。変えていない 6 本は負荷で screenshot が 30 秒を超え、描画の検査だけが skipped）。
- `scripts/render_excalidraw.py`: `ch25-cosim-master.excalidraw` を書き出し直し（S207 の `.venv-browser`）。
- `build_slides.py`: 36 章・489 枚、差分なし。`build_catalog.py build`: カタログの差分なし。`validate_repository.py`: 0 件。`build_figures.py --check`: 46 モジュール・491 ファイル、差 0。
- `check_docs.py`: スライド OK、リンク 文書 843 件 / 相対リンク 1965 件 / 切れ 0 件（親の連絡の前の数。最後に取り直す）。
- 手元の omc は 1.28.0-dev.beta.2（教材と CI は 1.27.2）。この監査では omc を呼んでいない。
- core 全体（`validate_all.py`）: 1 回目（main の 9e9d18f を入れたあと）は PASS 1694・FAIL 1・SKIP 0（1160 秒）。失敗は `test_marimo_prose_numbers` が `dd_solver_order.py` の「20 回」をページ・CSV・ALLOW のどれにも見つけられなかったもの。文を「RK4 は Euler の 2 倍の評価回数で逆になる」に直し、`marimo check`・スクリプト実行・ブラウザの検査を `dd_solver_order.py` だけ取り直した（不具合 0）。2 回目（直した後、最後のコミットの前）: PASS 1695・FAIL 0・SKIP 0（1028 秒）。site:build と test_site_build は OK（rc 0）
- CI: S211 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 章 5 の 5/dt の文（章・演習 5）に上限の注記が無い。書き手の判断（ノートは足した）。
- 章 16 の表の VCLib の CI 欄が「未実行」で、章 15・17 の「読み込みに失敗」と揃っていない（カタログは変えていない）。
- 章 11 の見出しに「同じ dT なら」が無い（ノート・図解・章 13 の学習目標。隣に dT = 10 K がある）。
- 直しの無い章のノート 11 本は、語の検索だけで全文は読んでいない。
