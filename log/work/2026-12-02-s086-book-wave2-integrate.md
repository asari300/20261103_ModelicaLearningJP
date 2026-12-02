# S086 `book-wave2-integrate`

| | |
| --- | --- |
| 日付 | 2026-12-02 |
| ブランチ | `feature/s086-book-wave2-integrate` |
| worktree | `.git-worktree/s086-book-wave2-integrate` |
| Phase | 本編 第 2 波（P8〜P12、17 章）の波の終わりの統合 |
| セッション文書 | `doc/sessions/S086-book-wave2-integrate/` |
| セッション記録 | 親が `log/sessions/` にコミットする |

## 依頼

第 2 波の統合。出典・用語・【未確認】・判断待ちを集め、`glossary.md`・`references.md`・`sources-book.json` に足す。01 章の章の地図、`test_book_shape.py` の一覧、`book/index.md` を 17 章に合わせる。事実の食い違い（README、03 章、25 章、`P9.md`）を記録で確かめて直す。S084（26 章）・S085（23 章）は別のワーカーが作業中なので、その章とファイルには触らない。

## 決めたこと

- 出典は**振り直さない**。本文が使う番号のまま 84 件を登録した（衝突 0 件）。同じ文書を別の番号で引く 16 組は、`references.md` と `sources-book.json` の各項に相互に注記した。[219] は演習 07 に番号を足し、17 章の旧番号 [23]〜[27] は `references.md` に載せた。
- 用語は 69 件。表記は多数派に合わせた最小の直し（陽 Euler 35 か所、熱コンダクタンス 1 か所、協調シミュレーション 2 か所）。
- 01 章の章の地図は、4 つの表（27 行）に分けた。`book/index.md` へのリンクだけにはしなかった（初級の 02・03・04・07 章に図解とノートが付き、地図に無いと 01 章の説明と演習 01 が成り立たないため）。
- 判断待ちは質問せず、`doc/plan/book-handoff/wave2-open-points.md` に群 a〜m（既定つき）でまとめた。判断はしていない。
- 外部モデル（Mimo・Qwen・GLM）のレビューは行っていない（保留の指示）。
- 依頼の「16 章」は、挙げた章番号が 17 章分（29 章を含む）。17 章として扱った。

## やったこと

- 出典: `book/references.md`（「第 2 波の章で足した出典」の節に空き番号・同じ文書・84 件）、`doc/research/sources-book.json`（84 件 + 既存番号の再確認 14 件 + 番号なし 2 件、`reachability_s086`）、`book/exercises/07.md`（[219]）。
- 用語: `book/glossary.md`（69 件、「ME / CS」と「stream 量」に各 1 文）。
- 表記: 20・21 章、演習 20・21・16、ノート ch20・ch21、図解 ch20・ch21（ソースと Excalidraw）、`book/index.md`、`src/marimo/README.md`。
- 01 章: 章の地図（4 つの表）、演習 01（問題 5 の答え）、図解 ch01・ノート ch01 の「組み直した章」の記述。
- 試験: `tests/test_book_shape.py` の一覧を 13 章から 28 章に（足すだけ）。
- 食い違い: 03 章 2 か所とノート・図解 ch03、25 章 1 か所、README 3 か所、`P9.md`、`book/index.md`（20・21 章の重複）。
- 文書: `wave2-open-points.md`、`doc/plan/book.md`（7 節に第 2 波の表）、`doc/plan/rebuild.md`（0 節・進捗の表）、`doc/sessions/README.md`、本文書、`doc/sessions/S086-book-wave2-integrate/`。
- 生成: `slides/`（36 章。H1 の変更のナビと索引）、`mise run explainers:build`（ch01・ch03・ch20・ch21 の 4 枚だけが変わった）。

## 検証

区分は「手元で実行」「HTTP の状態だけ確認」「未実行」。実行の前に CPU の idle を見た（40% 以上）。

- 手元で実行: `build_figures.py --check` は 16 モジュール 92 ファイル、差 0、エラー 0。
- 手元で実行: `build_slides.py` は 36 章 467 枚（変わらず）。`build_catalog.py build` は差なし（`catalog/` は変わらない）。
- 手元で実行: `mise run explainers:build`。変わった HTML は ch01・ch03・ch20・ch21 の 4 枚だけ。
- 手元で実行: `validate_repository.py` は 0 validation error(s)。
- 手元で実行: `unittest tests.test_book_figures tests.test_book_shape tests.test_marimo_notebooks tests.test_check_docs tests.test_book_commands tests.test_repository_validation tests.test_ch02_environment tests.test_ch04_connection_equations tests.test_ch06_package_structure tests.test_ch07_msl_usage tests.test_modelica_model_counts` は 110 件 OK。
- 手元で実行: `.venv-marimo`（`uv venv -p 3.12`）を作り、`marimo check src/marimo/ch*.py` と、変えたノート 4 本（ch01・ch03・ch20・ch21）のスクリプト実行。4 本とも `ran`。残りの 24 本は変えていないので実行していない（CI の `marimo` ジョブ）。
- HTTP の状態だけ確認: `references.md` に載せた第 2 波の 97 URL に GET（2026-12-03）。すべて 200（github.com の blob 14 件は一度 503 で、30 秒待って 200）。内容は確かめていない。KNX の仕様書の PDF（404）は開き直していない。
- `gh run view` で読んだ: run 46904892717（main 09010c1）と run 46907461132（main e217ff0）は、どちらも 13 ジョブ中 13 が success（README の記述の根拠）。
- 手元で実行: `check_docs.py` は文書 371 件・相対リンク 1047 件・切れ 0 件。S086 のスライドも OK。
- 未実行: `mise run check` の全体、`mise run lang:test`、CI、OpenModelica、実機、外部モデルのレビュー。

## 残したこと

- 判断待ち群 a〜m、【未確認】42 件（`wave2-open-points.md`）。判断を求める順は、MSL の版（群 j、64 行）、字数の上限（群 k、16 章が超過、07・20 章の表）、カタログ（群 d）。
- 07 章 `:154` の「23 の内訳」を 04 章へのリンクに直す（U12）。
- S083 の CI: run 46907461132（main e217ff0）。結果: run 46907461132（main e217ff0、S083 まで）は 13 ジョブすべて成功（2026-12-02、親が `gh run view` で確認）
- 第 3 波の統合役へ: 01 章の地図に 23・26 章を足し、`test_book_shape.py` の一覧に足す。`book/index.md` の旧い題（18・19・24・27・34・35 章）。
- `mise install --locked` は pnpm と bun が lockfile に無く失敗した（無関係）。`mise run setup` は通った。
