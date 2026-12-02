# S102 `ch02-core-wording`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s102-ch02-core-wording` |
| worktree | `.git-worktree/s102-ch02-core-wording` |
| Phase | 本編 第 4 波（S097 の L1 の続き） |
| セッション文書 | `doc/sessions/S102-ch02-core-wording/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

S097 の L1（02 章の「`mise run check` は CI の `core` と同じ」は誤り）の続き。S099 が `:26` と `mise.toml` の説明だけを直し、02 章に残った「手元のタスクは CI のジョブと同じ検査」の言い方を、`mise.toml` と `ci.yml` の突き合わせに合わせて直す。数値例 2 の数（6・1・3・3）と字数の上限（3,500）は守る。

## 決めたこと

- 13 ジョブと手元のタスクの対応は解説書 2 節の表。同じ: `lang`・`fmi`（`fmi:test` は `rust` の実 FMU 2 step も回す）・`browser`・`marimo`。一部: `core`（4 step のうち 3）、`rust`（5 step のうち 3）。対応なし: 残り 7（`openmodelica` の最後の step は STRICT つきで `marimo:check` と範囲が違う）。
- 言い方は「対応するタスクがある（検査の範囲が同じとは限らない）」。6・1・3・3 の分け方は変えない。
- 字数は増やさない（3405 → 3402）。足した分は、重なった文の削除で合わせた。
- `mise.toml:34` の `rust:test` の説明は触らない約束なので、解説書の「次回」に残した。

## やったこと

- `book/chapters/02-environment.md`、`book/exercises/02.md`、`book/figures/explainers/ch02-environment-split.src.html`（と `.html`・SVG・`.excalidraw`）、`src/marimo/ch02_environment_split.py`、`src/Python/examples/env_inventory.py`（コメント）、`README.md`（`mise run check` の行）。
- `tests/test_ch02_environment.py` に `test_check_and_rust_test_are_only_part_of_their_ci_jobs` を足し、表の行名の照合を新しい名前に直した。
- 旧い試験で、本文を「5 step の 2 つ」「6 step のうち 2」に変えると 16 件 OK（通ってしまう）。新しい試験では落ちた。本文を戻すと 17 件 OK。
- `log/review/2026-12-03-s097-book-review-a.md` の末尾に 1 行、`doc/sessions/README.md` と `doc/plan/rebuild.md` に S102 の行。

## 検証

- `tests.test_ch02_environment`: 17 件 OK（足した 1 件を含む）。
- `inventory.py` の 02 章: 3402 字（上限 3500、前 3405）。
- `build_slides.py`: 36 章・486 枚。02 章は 14 枚のまま。
- `build_catalog.py build`: 差分なし。`build_figures.py --check`: 差 0・エラー 0。
- `validate_repository.py`: 0 errors。
- `check_docs.py`: 切れ 0 件（文書 434 件、相対リンク 1222 件）。
- `scripts/validate_all.py`: `CORE: PASS=253 FAIL=0 SKIP=0 EXPECTED_FAIL=0`、終了コード 0。
- `sh scripts/marimo_check.sh`: 終了コード 0（全ノートを実行、`tests.marimo_strict` 2 件 OK）。
- `sh scripts/explainers.sh build`: 変わった HTML は ch02 の 1 本。Chromium（`--disable-gpu`）でライト 390 とダーク 1280 の全体を目で見た。
- `mise run check` の全体、FMI・SSP・protocols・lang・browser の任意群は回していない（未実行）。
- セッション記録の `--check`・漏洩検査: 親が行う。
- CI の結果: run 46964056635（main e9b2722、S099 まで）は 13 ジョブすべて成功、core は PASS=252 FAIL=0 SKIP=0（2026-12-03、親が `gh run view` とログで確認）

## 残したこと

- `mise.toml:34` の `rust:test` の説明「CI の rust ジョブと同じ」は実際は 5 step のうち 3。触っていない。
