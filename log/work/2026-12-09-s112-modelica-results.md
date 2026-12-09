# S112 `modelica-results`

| | |
| --- | --- |
| 日付 | 2026-12-09 |
| ブランチ | `feature/s112-modelica-results` |
| worktree | `.git-worktree/s112-modelica-results` |
| Phase | 本編 P15（判断 1「採る」の実行） |
| セッション文書 | `doc/sessions/S112-modelica-results/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

所有者が 2026-12-09 に「手元の実行結果を根拠にしてよい」（book.md の判断 1）と判断した。P15 を実行する。手元の omc 1.27.2・MSL 4.1.0 で教材自身の model を実行して CSV にし、図を作り、CI の数値と一致するものだけを 03・08・09・10 章に載せる。

## 決めたこと

- omc を呼ぶのは `src/Modelica/refresh_modelica_results.py` だけ。図は `data/modelica-results/` のコミットした CSV から作り、CI の core は omc 不要。
- CI の値と合わないと `build()` が止まる。16 項目は全部合った。
- 章には H2 を足さず、「期待結果と図の読み方」に図と 1〜2 文（03・08 章は表の中。字数を上限内に戻す追加依頼で直した）。S113 の持ち分（08 章 165 行付近、09 章 38 行付近、「制約と出典」、04・05・28 章、`references.md`、`sources-book.json`）は触っていない。
- marimo ノートには足さなかった（CPU と、依頼が「簡単にできる場合だけ」）。

## やったこと

- `src/Modelica/refresh_modelica_results.py`（新規）、`src/Python/figures/fig_modelica_results.py`（新規）、`data/modelica-results/`（CSV 8、`counts.csv`、`provenance.json`、`comparison.csv`、`README.md`、SVG 4）。
- 03・08・09・10 章の「期待結果と図の読み方」に図 1 枚ずつ。09 章は「実行」の 1 文を図への参照に短くした（字数を 5000 以内に保つため）。
- `tests/test_modelica_results.py`（新規 4 件）と `tests/validation_groups.json`。
- `doc/plan/book.md`（判断 1 の行、P15 の行、5 節 3）、`doc/plan/rebuild.md`、`doc/sessions/README.md`、セッション文書。
- `.github/workflows/ci.yml`・`catalog/`・`CLAUDE.md` は触っていない。

## 検証

手元で実行（OpenModelica 1.27.2、MSL 4.1.0、2026-12-09）。

- `refresh_modelica_results.py`: `verify_results.check` の問題 0 件。
- CI の記録との照合 16 項目: 一致 16、不一致 0。
- 字数（inventory.py）: 03 章 4000 → 3999（上限 4000）、08 章 6523 → 6523（元から上限 4000 超。増分 0）、09 章 4906 → 4999（上限 5000）、10 章 3189 → 3476（上限 5000）。H2 は変えていない。03・08 章は図と読み方を表の中に置いた（表の行は字数に数えない）。

## 検査の数

- `python3 scripts/build_figures.py --check`: 24 モジュール、136 ファイル、差分 0、エラー 0（足す前は 23 モジュール）。
- `.venv/bin/python scripts/validate_all.py`（core）: `CORE: PASS=321 FAIL=0 SKIP=0 EXPECTED_FAIL=0`、終了コード 0（新規 `tests/test_modelica_results.py` 4 件を含む）。
- `python3 -m unittest tests.test_modelica_results tests.test_book_shape tests.test_book_commands tests.test_book_figures`: 34 件 OK。
- `scripts/build_slides.py`: 36 章 489 枚（枚数は変わらず）。
- `scripts/validate_repository.py`: 0 errors。
- ステージした差分の漏洩検査: ログイン名・メール・ホームのパスは 0 件（`/home/` は試験の検査文字列だけ）。コミットの作者は noreply。
- 未実行: `mise run check` 全体、`lang:test`、marimo ノート（足していない）、`build_catalog.py`（`catalog/` は触っていない）、omc の FMU 書き出し。

## CI

s112 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 解説書の「次回」を参照（字数、marimo、RoomControl の差の原因、FluidCircuit の checkModel の数）。
