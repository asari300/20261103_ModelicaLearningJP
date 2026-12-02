# S093 `book-wave3-integrate`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s093-book-wave3-integrate` |
| worktree | `.git-worktree/s093-book-wave3-integrate` |
| Phase | 本編 第 3 波（P13・P14、8 章）の波の終わりの統合 |
| セッション文書 | `doc/sessions/S093-book-wave3-integrate/` |
| セッション記録 | 親が `log/sessions/` にコミットする |

## 依頼

第 3 波の統合。出典・用語・【未確認】・判断待ちを集め、`glossary.md`・`references.md`・`sources-book.json` に足す。01 章の章の地図、`test_book_shape.py`、`book/index.md` を 36 章に合わせる。事実の食い違い（02 章、07 章、S087 の記録、他章の題）を記録で確かめて直す。別のワーカーが S094（全体の読み取りレビュー）を進めているので、`log/review/` には触らない。

## 決めたこと

- 出典は**振り直さない**。本文が使う番号のまま 35 件と旧番号 [30]〜[37] を登録した（衝突 0 件）。`references.md` に無い番号は 43 件 → 0 件（確かめ方は検証の節）。同じ文書は [234]＝[161]、[271]＝[131]＝[171] を相互に注記した。
- 用語は 29 件。表記は陰的 Euler → 陰 Euler の 5 か所（26 章）だけを直した。
- 01 章の章の地図は、4 つの表（35 行）。`test_book_shape.py` は 36 章すべてのマーカーと `book/index.md` の検査（章が 1 回ずつ、題は今の H1）に。
- 判断待ちは質問せず、`wave3-open-points.md`（【未確認】36 件、群 a〜m 計 89 件）と `open-points-index.md`（群の合計 254 件、最初に決める 7 つの問い）にまとめた。判断はしていない。
- 外部モデル（Mimo・Qwen・GLM）のレビューは行っていない（保留の指示）。

## やったこと

- 出典: `book/references.md`（「第 3 波の章で足した出典」の節、既存項への注記、導入の段落）、`doc/research/sources-book.json`（35 件 + 再確認 14 件 + [62]・[222] に章、`reachability_s093`）。
- 用語: `book/glossary.md`（29 件）。
- 表記: 26 章の本文・演習、ノート ch26、図解 ch26 のソース。
- 01 章: 章の地図（8 行）、演習 01（問題 5 の数）、図解 ch01 のソースとノート ch01 の「27 章」を「35 章」に。
- 試験: `tests/test_book_shape.py`（36 章のマーカー、目次の検査）。`book/index.md` の 26・27 章の行。
- 食い違い: 02 章 2 か所と図解 ch02、07 章 2 か所、17 章 `:134`、23 章 2 か所、S087 の解説書と `P13-ch24.md` の後日の追記、`P13.md`・`P14.md` の枝のファイルへのリンク。
- 文書: `wave3-open-points.md`、`open-points-index.md`、`doc/plan/book.md`（7 節に第 3 波の表）、`doc/plan/rebuild.md`（0 節・進捗の表）、`doc/sessions/README.md`、本文書、`doc/sessions/S093-book-wave3-integrate/`。
- 生成: `slides/`（1・2・7・17・23・26 章の HTML。枚数は変わらず）、`sh scripts/explainers.sh build`（ch01・ch02・ch26 の 3 枚だけが変わった）。

## 検証

区分は「手元で実行」「HTTP の状態だけ確認」「未実行」。実行の前に CPU の idle を見た（40% 以上）。他のワーカーが動いていて load average は 15 前後だった。

- 手元で実行: `grep -o '\[[0-9]\{1,3\}\]'` 相当（コードブロックを除く）で 36 章・演習の `[n]` を洗い、異なる番号 186 のうち `references.md` に無い番号は 0（登録前は 43）。
- 手元で実行: `build_figures.py --check` は 23 モジュール 120 ファイル、差 0、エラー 0。
- 手元で実行: `build_slides.py` は 36 章 486 枚（変わらず）。`build_catalog.py build` は差なし。
- 手元で実行: `sh scripts/explainers.sh build`。変わった HTML は ch01・ch02・ch26 の 3 枚だけ。
- 手元で実行: `inventory.py` と表の行を足した実測で 36 章を数え直した（`wave3-open-points.md` の群 k）。inventory の数え方で上限を超えるのは 16 章（増減なし）。第 3 波の 8 章は上限の内（最大 26 章の 3,497、23 章の 3,495）。02 章 3,409、07 章 3,499、01 章 4,264。
- 手元で実行: `unittest discover -s tests -p 'test_book*.py'` は 27 件 OK。`unittest tests.test_marimo_notebooks tests.test_check_docs tests.test_repository_validation tests.test_ch02_environment tests.test_ch04_connection_equations tests.test_ch06_package_structure tests.test_ch07_msl_usage tests.test_ch18_fossee tests.test_modelica_model_counts` は 88 件 OK。
- 手元で実行: 変えたノート 2 本（ch01・ch26）の `marimo check` とスクリプト実行（S092 の worktree の `.venv-marimo` を `MARIMO_VENV` で指して使った。この worktree には作っていない）。エラーの出力は無かった。残りの 34 本は変えていないので実行していない（CI の `marimo` ジョブ）。
- HTTP の状態だけ確認: 登録・再確認した 49 URL に GET（2026-12-03）。48 が 200（github.com の blob 5 件は一度 503 で、30 秒待って 200）、Spoken Tutorial の検索 [303] は 403（18 章の記述と同じ）。内容は確かめていない。
- `gh run view` で読んだ: run 46936997489・46937736091・46938193666（2026-12-02T18 時台 UTC、GitHub Actions の障害で遅れた）は、どれも 13 ジョブ中 13 が success。
- 手元で実行: `validate_repository.py` は 0 validation error(s)。`check_docs.py` は文書 414 件・相対リンク 1177 件・切れ 0 件（S093 のスライドも OK）。差分の漏洩検査（ログイン名・メール・トークン・`/home/` の絶対パス）は 0 件。
- 未実行: `mise run check` の全体、`mise run lang:test`、CI、OpenModelica、実機、外部モデルのレビュー。`mise install --locked` は bun・pnpm が lockfile に無く失敗した（無関係）。`mise run setup` は通った。

## 残したこと

- 判断待ち群 a〜m、【未確認】36 件（`wave3-open-points.md`）。3 つの波の入口は `open-points-index.md`。
- 第 4 波（最後の統合）への申し送り: 全体の読み直し、用語集の重複と太字、README・`book/index.md` の説明、8 章の外の旧い題の参照（D02）。
- S092 の CI: run 46940553544（main a86f2e0、S092 まで。36 章の組み直しがそろった時点）は 13 ジョブすべて成功（2026-12-03、親が `gh run view` で、run とジョブごとの状態の両方を確認）
