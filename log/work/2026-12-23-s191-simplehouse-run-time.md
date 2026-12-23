# S191 `simplehouse-run-time`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s191-simplehouse-run-time` |
| worktree | `.git-worktree/s191-simplehouse-run-time` |
| Phase | 保守（章の本文と実行の記録の整合） |
| セッション文書 | `doc/sessions/S191-simplehouse-run-time/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

16 章の計算例の土台「SimpleHouse は 12 秒（コンパイル 3.4 s、積分 0.12 s）、run 42466555449」が、その run のログ（real 16.301 s、timeCompile 7.62 s、timeSimulation 0.153 s）と合わない（S190 が発見）。出どころを突き止め、数字か run の番号を、写っている場所すべてで、失敗する試験で再現してから直す。

## 決めたこと

- 結論は (a)。12 s・3.4 s・0.12 s は run 42465933711（S025 の最初の run。`buildings` ジョブの物理の検査は落ちたが omc の step は成功）のログの `real 0m12.122s`・`timeCompile = 3.377955074`・`timeSimulation = 0.123761542` を丸めた値。S025 の作業記録は、2 回目の試行で全部成功した run 42466555449 のものとして書いた。数字はそのまま、引く run を直した。GitHub の step の所要時間（12 s）も同じ値だが、`t_run` の定義（読み込み・コンパイル・積分を含む全体）に合うのは `time` の real。
- 8.48 s（12 − 3.52）は丸めた 12 s からの引き算。ログの real と omc の欄からは、omc の欄 3.52 s（3.4 + 0.12）、omc のそのほかの処理 1.64 s、omc の合計 5.14 s、omc の外 6.98 s（real 12.12 − 5.14）。6.98 s の中身（起動、読み込み、checkModel）は記録に無く【未確認】のまま。
- run ごとの揺れ: 6 つの run の real は 11.7〜21.6 s（中央値 16.5 s）。12 s は下端。50 通りは 10〜18 分、1 時間の予算は 166〜306 回。16 章に 1 行。見積もりの桁（10 分前後）と結論は変えていない。`t_run` の既定は 12 s のまま（判断待ち）。
- 手元で omc は回していない（手元の Buildings は 12.1.2 で CI の v12.1.0 と違う。CI の値の代わりにしない）。

## やったこと

- 新規: `data/simplehouse-run-time-2026-12/`（`ci_simplehouse_times.csv` 6 行、`provenance.md`）、`tests/test_simplehouse_run_time.py`（12 件）、セッション文書、`doc/yomiyasu/2026-12-23-S191-simplehouse-run-time.md`。
- 直した場所（run の番号 42466555449 → 42465933711 を 12 s・3.4 s・0.12 s の文で）: `book/chapters/16-library-comparison.md:43`、`src/Modelica/external/README.md:30`、`doc/reports/STATUS.md:16`、`README.md:109`、`src/Python/figures/fig_catalog_matrix.py`（`RUN`・`RECORDED`）、`src/marimo/ch16_library_selection_matrix.py`（2 行）、図解 `ch16-library-selection-matrix.src.html`（2 行。`.html` は再生成）。8.48 s の内訳と揺れは 16 章（49 行、末尾の【未確認】）、演習 16 の問題 3 と解答、図のモジュールの `budget_values`・`CLAIMS`、ノート、図解に反映。`slides/chapters/16-library-comparison.html` は `build_slides.py` で再生成。`tests/test_chapter_exercises_b.py` の `16-3` は、再計算の元（`budget_values` の `omc_other`・`outside`、CSV から）を直した。
- 直さなかった日付つきの記録: `doc/plan/rebuild.md` の S025 の行、`doc/plan/book-handoff/`、`doc/research/`、`doc/audit/2026-12-23-s190-*`、`log/work/2026-11-08-s025-*`、`doc/sessions/S025-*`（当時の記録）。
- 字数: 16 章 4537 → 4518（上限 4000 を超えている章。増やさない）。削った重複: 「結果の区分は、算術は手元で実行、`t_run` は CI の記録からの転記」（43 行と 120 行に残る）、「`t_run` に使わない」「残りは 1 回測ってから見積もる」（31・132・145 行に残る）、制約と出典の「表の CI 欄が数えるのは…」（23 行に統合）、126 行の「（欄は未更新）」（23・143 行に残る）。

## 検証

- 先に失敗する試験: `tests/test_simplehouse_run_time.py` は直す前に 12 件中 6 件が落ちた（run の引用 3、内訳 1、揺れ 1、旧い 8.48 s 1）。直した後は 12 件成功。
- 読んだログ: 3 run（42465933711、42466173046、42473292270。`gh run view --log`、各 1 回）。残り 3 run の値は S190 の CSV の写し。読まなかった run（42466407409 ほか 4 つ）は step の所要時間 15〜19 s だけ見た。
- 手元（`.venv`、Python 3.14）: `test_simplehouse_run_time` 12 件、`test_chapter_fixes_2026_12`・`test_chapter_exercises_b`・`test_chapter_run_status` 55 件、`test_marimo_prose_numbers`・`test_book_figures` 25 件、すべて成功。`build_figures.py --check` は 46 モジュール 491 ファイル、差 0。
- `mise run site:check` 相当（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` → `npm run build` → `tests/test_site_build.py`）: 164 ページ、15 件成功。
- `marimo:check` 相当（`.venv-marimo`、Python 3.12）: `marimo check` 成功、62 ノートを実行（ch16・ch17 を含む）、`tests.marimo_strict` 7 件成功。`marimo_browser_check.py`（ch16・ch17、omc のボタンは押さない）: ノート 2 本、部品 6、変化を確かめた 6、不具合 0。
- core 全体（`scripts/validate_all.py`）: PASS 1240 / FAIL 0 / SKIP 0。`check_docs.py`: リンク 1892 件中の切れ 0 件。`validate_repository.py`: 0 errors。`build_catalog.py build`: `catalog/` に差なし。`build_figures.py --check`: 差 0、エラー 0。`build_slides.py`: 36 章 489 枚。
- ステージした差分の漏洩検査（`/home/`・ログイン名・メール・トークン）: 0 件。
- 未実行: 手元の omc（CI の値の代わりにならないため）、`explainers:check`（描画の検査。図解は `render.mjs --no-check` で作り直し）、fmi・ssp・protocols・lang・browser 群（今回の範囲外）。
- CI: S191 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- `t_run` を 12 s（下端）から中央値 16.5 s に替えるか（既定は 12 s のまま）。
- omc の外の 6.98 s の内訳は、CI の step に計時を足さないと分からない。
- `doc/plan/rebuild.md` の S025 の行などの日付つきの記録は、run の番号が古いまま（当時の記録）。
