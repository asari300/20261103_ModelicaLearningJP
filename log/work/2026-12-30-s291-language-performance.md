# S291 `language-performance`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s291-language-performance` |
| worktree | `.git-worktree/s291-language-performance` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S291-language-performance/` |
| セッション記録 | 親が `log/sessions/` に入れる |
| CI | S291 自身の CI は、マージ後に親が確かめる（マージ後の run の ID: S291 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）） |
- 親の確認（2026-12-30、統合の前）: 記録 `runs.csv`（34 行）から、大きさ 4 通りの中央値を親が計算し直した: 全体 0.667 s → 3.91 s（5.86 倍）、C のコンパイルの割合 0.633/0.667 = 94.9 % → 2.914/3.91 = 74.5 %、翻訳の 4 段の和 19.25 ms → 521.2 ms（27.1 倍）、実行 13.74 ms → 458.5 ms（33.4 倍）、刻み 384 → 1038（2.70 倍）、式の数 10 と 800。ワーカーの報告とページの要点（5.9 倍・95 % → 75 %・27 倍・33 倍・2.7 倍）と合う。`tests/test_entry_docs_counts.py`・`tests/test_marimo_dd_language.py`・ADR-0013 の差分を読んだ: 掘り下げ資料 3 → 4、途中の系列 1 → 0 は、ADR-0013 の S249 の追記（「全ページが『あり』になったら、文書の数と一緒に直す」）のとおりで、書いた数と計画の数の比べは「以下」から「等しい」に締まった。ADR の変更は、その追記に結果を 1 文足しただけ。ノート `dd_language_tools.py` は omc を呼ばないまま（`_dd_language.py`・`omc_run.py`・`data_io.py`・`.github/` は変わっていない。CI の必須の照合と omc の回数は変わらない）。記録のフォルダに機械の名前・ユーザー名・家のパスが無いことを確かめた。言語のページのファイルは 28、計画の csv の「準備中」は 0（`language/index.md` に残る「準備中」の 2 か所は、一覧の読み方を説明する前書きの文で、行ではない。今は準備中の行が無いので、文としては古い。直していない）。台帳は 764 件がそのままで [1350] が 1 件。字数は L2-13 3649。親が回した試験: `test_language_performance`・`test_language_tools`・`test_language_regress`・`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_references_status`・`test_curriculum_gaps`・`test_tooling` は 231 件 OK。core の全体はワーカーが main 1e3d9a0c を取り込んだ木で PASS 4084・FAIL 0・SKIP 0。L2-13 の本文の全体、モデル 2 本、method・出力・C の旗・プロファイラの数字、試験 39 件の中身、図は読んでいない。時間の数字は手元の 1 台・omc 1.28.0-dev.beta.2 の値で、1.27.2 では未実行（CI では測らない）。ワーカーの逸脱（omc の起動が 43 回で上限 40 回を 3 回超えた。標準入力の Python を 2 回打ち、1 回は入力待ちで止まって自分の ID で止めた）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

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
