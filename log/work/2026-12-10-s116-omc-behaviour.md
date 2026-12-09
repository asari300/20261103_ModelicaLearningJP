# S116 `omc-behaviour`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s116-omc-behaviour` |
| worktree | `.git-worktree/s116-omc-behaviour` |
| Phase | 本編 第 4 波（所有者の判断の反映） |
| セッション文書 | `doc/sessions/S116-omc-behaviour/` |
| セッション記録 | 親が `log/sessions/` に入れる |

## 依頼

所有者の判断（2026-12-09、「手元の実行結果を根拠にしてよい」）に従い、S115 が一覧にした OpenModelica の挙動の【未確認】（演習 03 の問 4、04・05・07 章）と、S112 の残り 2 件（`RoomControl` の差の原因、`FluidCircuit` の checkModel と CI の照合）を、手元の omc 1.27.2・MSL 4.1.0 で実行して解く。

## 決めたこと

- 実行の記録は `doc/research/omc-behaviour-2026-12-10.md`。実験用の `.mos` と model は `src/Modelica/omc-behaviour/` に置き、教材の `package.mo`・`verify.mos` は変えない。
- CI の記録は直近の成功 run 48304977822（`openmodelica` ジョブ）のログを使った。
- 字数の上限は変えない。置き換えは同じ長さ以下にし、詳しくは記録に任せた。表に逃がしていない（04 章の表の区分の行は、元から実行の区分を書く表）。
- 同じログで解ける隣の【未確認】（10 章の CI の窓、09 章の run ID）も同じ根拠で直した。
- 判断は「次回」に貯めた（6 件）。

## やったこと

- 実行: `.mos` 6 本（初期条件 2、flatten、積分法の既定、MSL 4.0.0、RoomControl の 11 通り）。結論は 6 項目すべて解けた。
- 本文: 演習 03 の答え 4、04 章（表の区分・制約）、05 章（数値例 3・制約）、07 章（数値例 2・制約）、09 章（数値例・実行・制約）、10 章（実行・図の読み方・制約）。
- 図解（`.src.html` と `explainers:build` で作り直した `.html`）: ch03・ch04・ch05・ch09・ch10。marimo: ch04・ch05・ch09・ch10 の同じ行。
- `src/Python/figures/fig_modelica_results.py`: `FluidCircuit` の checkModel 72 を照合に足し、流量の CI の値を 14.62 に。`data/modelica-results/` の `comparison.csv`（16 → 17 項目）と `flow_omc.svg` を作り直し、`tests/test_modelica_results.py` の行数を 17 に。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md` の 1 行。

## 検証

- 実行（手元、omc 1.27.2、MSL 4.1.0。項目 4 の B だけ 4.0.0+maint.om）: 6 項目の `.mos` と `room_diff.py`。数字は `doc/research/omc-behaviour-2026-12-10.md`。
- 字数（`inventory.py`、前 → 後）: 04 章 3998 → 3992（上限 4000）、05 章 5973 → 5936（元から上限超え、増やしていない）、07 章 3500 → 3499、09 章 4999 → 4950（上限 5000）、10 章 3476 → 3490（上限 3500）、03 章は 3998 のまま。
- `unittest`（test_modelica_results・test_book_shape・test_book_figures・test_references_status）39 件 OK、`test_marimo_notebooks`・`test_marimo_common` 20 件 OK。
- `build_slides.py`: 36 章、489 枚。`build_figures.py --check`: 24 モジュール、136 ファイル、差 0、エラー 0。
- `validate_all.py`（core）PASS=321 FAIL=0 SKIP=0。`validate_repository.py` 0 件。
- 実行しなかったもの: `mise run marimo:check`・`explainers:check`・`lang:test`・`fmi:test`・`mise run check` の全体（CI に回す）、`mise install --locked`（lock の都合で失敗。`mise run setup` は成功）。
- 外部への取得は `gh run view` で CI のログを読んだだけ。利用者の名前・メール・プロジェクト名は含めていない。omc の出力のホームのパスは `~` に直して記録した。
- CI の run: s116 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

「次回」（`解説書.md` 5 節）の 6 件。実行しなかったもの: `Examples` の中身（07 章）、階層をまたぐ符号の実例（04 章）、絶対許容誤差の値（05 章）、当時の CI ログ（run 42459071712）の読み直し。
