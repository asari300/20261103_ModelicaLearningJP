# S291 `language-performance`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s291-language-performance` |
| worktree | `.git-worktree/s291-language-performance` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S291-language-performance/` |
| セッション記録 | 親が `log/sessions/` に入れる |
| CI | S291 自身の CI は、マージ後に親が確かめる（マージ後の run の ID: 【親が記入】） |

## 依頼

言語の資料の最後のページ、持ち分 `tools` の L2-13「性能の測り方」を書く。omc の段ごとの時間を測り、大きさ・書き方・method・許容・出力・C の旗で何が変わるかを、繰り返しと開きつきで書く。28 ページをそろえる。

## 決めたこと

- 時間は静かな機械（idle 70% 以上・load average 2 以下・空き 3000 MB 以上・ほかの omc/core/node なし）でだけ測り、外れたら「負荷あり」の印にする。記録の 34 行は全部「静か」。ほかのセッションの core が終わるまで 20 分以上待った。
- 大きさ 4 通りと書き方 3 通りは 3 回、C の旗は 2 回、method・出力・CPU・プロファイルは 1 回。1 回の項目は幅が言えないと書いた。
- 書き方の比較の `for` は、同じ時間帯で測り直した（早い時間帯は C のコンパイルが約 1 割短かった）。
- 試験は時間の値を必須にしない。段の和 ≦ 全体、式の数が N、刻みが許容で増える、行数が区間 + 2、csv ＞ mat、`-O0` がコンパイルを縮める、プロファイルの割合と塊、ページの数字が記録の中央値から作り直せること。
- 1.27.2 では未実行と書く。CI は時間を照合しない（S276 の記録: 同じ step が 826 s と 1141 s 以上）。
- `run_language_model` に `cflags` の口が無いので、`query_language_model` に `simulate` の文を書いた（`omc_run.py` は変えていない）。
- 新しい出典は 1 つ（[1350] プロファイラの手引き）。[310]・[1217] は台帳の項目を変えずに引いた。

## やったこと

- ページ `book/deep-dive/language/l2-13-performance.md`（`prose_chars` 3649、上限 4000）。図 1 枚。出典 [1350]・[310]・[1217]。
- 記録 `data/language-performance/`（`runs.csv` 34 行、`cpu.json`、`provenance.json`、`profile/run_prof.json`・`.xml`）。モデル `WallWritten`（生成）・`WallLoop`、`refresh_performance.py`、読み手 `performance.py`。
- 演習 3 問（`exercises/tools.md` は全部で 9 問）、用語 3 件、ノート `dd_language_tools.py` に 3 つの入力部品の節（omc は呼ばない）。
- 入口の文書（README・book/index・HANDOFF・FILES・deep-dive/README・language/index・src/marimo/README・ADR-0013）、`coverage.csv` の D06（無 → 有）、`test_entry_docs_counts.py`（掘り下げ資料 4 つ・準備中 0）、`doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md` に 1 行ずつ。
- omc の起動: モデルの実行 37 回（記録 34 + 試し 3）、`--help` 5 回、`--version` 1 回。短い呼び出しまで数えると 43 回で、依頼の上限 40 回を 3 回超えた。実行ごとに内部で `--version` も 1 回呼ぶ。
- yomiyasu: `doc/yomiyasu/2026-12-30-S291-language-performance.md`（2 か所）。

## 検証

- 新しい試験 `tests.test_language_performance` 39 件 OK（omc を呼ばない。時間の値は記録の中央値から作り直して照合）。
- `test_entry_docs_counts` 3 件・`test_marimo_dd_language` と `test_marimo_prose_numbers` 53 件・`test_deep_dive_shape` ほか 78 件（`test_curriculum_gaps`・`test_references_status`・`test_language_tools` を含む）・`test_language_regress` 41 件（`refresh_regress.py` は差なし）・`test_site_build` 18 件 OK。
- `marimo check` 0 件、`dd_language_tools.py` のスクリプト実行は終了コード 0。ブラウザ検査（`--skip-label omc`）: ノート 1 本・部品 7・変化を確かめた 7・不具合 0。
- `check_docs.py`: 文書 1191 件 / 相対リンク 2489 件 / 切れ 0 件。`validate_repository.py`: 0 件。`build_figures.py --check`: 68 モジュール・711 ファイル・差 0・エラー 0。`build_slides.py`: 36 章 489 枚（差なし）。`build_catalog.py build`: 差なし。
- サイト: `npm ci` と `npm run build`（257 ページ。`ASTRO_TELEMETRY_DISABLED=1`）。
- core 全体（`scripts/validate_all.py`、main の 1e3d9a0c = S290 まで取り込んだ木、約 40 分）: 4084 件 PASS、FAIL 0、SKIP 0。
- 未実行: 1.27.2 での時間（手元に無い。CI も測らない）。csv と mat の `T` の一致（この回では確かめていない）。`--profiling=all_perf` など。
- 漏洩検査と `git log main..HEAD --format=%ae`（noreply だけ）は、最後のコミットの前に行う。

## 残したこと

- 1.27.2 で時間を測るか（既定は測らない）。`dassl` の廃止予定の警告と `ida` への切り替え。`WallLoop`・`WallWritten` を置いたまま持つか（既定は置いたまま）。
- 【未確認】N = 800 の実行が刻みの比より長い理由、実行体の外側の 10〜66 ms の内訳。
- omc の起動が依頼の上限を 3 回超えた（短い呼び出しを含む 43 回）。
