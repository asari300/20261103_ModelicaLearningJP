# S108 `msl-examples-run`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s108-msl-examples-run` |
| worktree | `.git-worktree/s108-msl-examples-run` |
| Phase | 本編 第 4 波の後始末（群 j、U10） |
| セッション文書 | `doc/sessions/S108-msl-examples-run/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

所有者の判断（2026-12-03）「扱うライブラリを増やす」「実行してよい」。MSL 4.1.0 の `Examples` から 3 つを CI で検査・実行し、07 章に実行結果を載せる。実装ワーカーとして 1 人で行った。マージと push は親。

## 決めたこと

- 例は `TwoMasses`（`HeatCapacity`）・`Oscillator`（`SpringMass`）・`Resistor`（`RC`）。外した例の理由は解説書の 2 節。
- CI は `openmodelica` ジョブの中に step を 1 つ（S107 がジョブを足しているため新しいジョブは作らない）。
- 出典は足さず、本文に「手元の MSL 4.1.0 の `.mo` を読んだ（URL の出典は未登録）」と書いた。判断待ちとして解説書の「次回」に残した。
- notebook は `no-mo` のまま、実態に合わせた文言だけ直した。

## やったこと

- 新規: `src/Modelica/msl-examples.mos`、`src/Modelica/verify_msl_examples.py`、`tests/test_modelica_verify_msl_examples.py`（`tests/validation_groups.json` に登録）。
- `.github/workflows/ci.yml`: `openmodelica` ジョブに step を 1 つ（FMU の受け渡しの後、marimo の step の前）。
- 07 章の本文（数値例 3、実行、期待結果の表、制約と出典）、演習 07（問題 6）、図解（`.src.html`・生成 HTML・Excalidraw と SVG）、notebook の文言、生成物 `slides/chapters/07-msl.html`。
- 07 章の「制約と出典」の取得状態: 確認日に 2026-12-03 の分（[55][56] の本文の取得と数値例 3 の実行）を足し、[10] が他章では要旨、この章は全文であることを書いた。それ以外は `references.md` の区分（[55][56] は本文、[210]〜[218] は本文）と食い違わない。
- 文書: S108 のスライドと解説書、この記録、索引と進捗の行。
- 触っていない: `book/references.md`、`doc/research/`、`doc/plan/book-handoff/`、`catalog/`、`doc/adr/`、`log/sessions/`、`.claude/`、`CLAUDE.md`、07 章以外の章、`ci.yml` の `openmodelica` 以外のジョブ。

## 検証

- 手元で実行（OpenModelica 1.27.2、2026-12-03）: `checkModel` は 20/20・50/50・28/28、`simulate` は 3 つとも成功（.mos 全体で約 6 秒）、`verify_msl_examples.py` は終了コード 0（全項目が許容幅内）。
- 試験: `tests.test_modelica_verify_msl_examples`・`test_ch07_msl_usage`・`test_ci_workflow`・`test_marimo_notebooks`・`test_book_shape`・`test_book_figures` で 85 件 OK。
- `inventory.py` の字数: 07 章 3493 → 3500（上限 3500）。演習の問数 6 → 7。
- `sh scripts/explainers.sh build` は回さず、変えた 07 章だけを `render.mjs` で再生成した。ライト 390 の全体を下までスクロールして撮り、目で見た（崩れなし）。
- `build_figures.py --check`: 23 モジュール、差 0・エラー 0。`build_slides.py`: 36 章・487 枚。`build_catalog.py build`: カタログに差分なし。
- `validate_repository.py`: 0 errors。`check_docs.py`: 切れ 0 件（文書 455 件、相対リンク 1264 件）。`scripts/validate_all.py`: `CORE: PASS=279 FAIL=0 SKIP=0 EXPECTED_FAIL=0`、終了コード 0。`sh scripts/marimo_check.sh`（Python 3.12 の `.venv-marimo`）: 終了コード 0、`tests.marimo_strict` 3 件 OK。manifest は最後のコミット。
- `mise run check` の全体、cargo、`fmi:test` は回していない（未実行。CI に任せる）。
- CI の結果: run 47003345153（main 43c9775、S105 まで）は 13 ジョブすべて成功（2026-12-03、親が `gh run view` で確認）。S108 自身の CI は、マージ後に親が確かめる

## 残したこと

- 解説書の「次回」の判断待ち 4 件。
- Excalidraw の SVG は、描画を回さず同じ字を差し替えた（`esm.sh` と Chromium が要るため）。
