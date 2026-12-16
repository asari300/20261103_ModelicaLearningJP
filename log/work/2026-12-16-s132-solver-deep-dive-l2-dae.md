# S132 `solver-deep-dive-l2-dae`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s132-solver-deep-dive-l2-dae` |
| worktree | `.git-worktree/s132-solver-deep-dive-l2-dae` |
| Phase | ソルバーの教材（S128 の続き） |
| セッション文書 | `doc/sessions/S132-solver-deep-dive-l2-dae/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が `/finish-session` でコピー） |

## 依頼

親から S132 としてワーカー（Sonnet）に渡された。`book/deep-dive/solvers/` に L2-6（DAE の数学）と L2-7（「推奨されない」の根拠）を足す。実験は標準ライブラリだけ。出典は [400]〜[419] の範囲。omc は実行しない。マージと push は親。

## 決めたこと

- Pantelides の算法は「この教材の実装」と書く（原論文 [325] は書誌だけ）。dummy derivative・Baumgarte・教科書は書誌だけの出典として、内容を断定しない。
- L2-7 は D1 の既定どおり 3 区分。公式の記述は 2026-12-16 に `curl -sL` で原文を取り直して文言を確かめた（OpenModelica 1.27 と latest、CVODE v7.9.0、SciPy、Simulink の 2 ページ、MATLAB、Wolfram、Modelica 仕様 3.6 の付録 B と 8 章、IDA）。
- 後退 Euler の実験は「失敗する」と決めつけず、測れたことだけを書いた（整合な開始値からは 1 次で収束。条件数と、不整合な開始値の `lam` が悪化）。
- ドリフトの区間は 0〜10・10〜20・20〜40 s の最大。80 s まで走らせると dt = 0.1 s の安定化なしがオーバーフローするので、40 s で止めた。

## やったこと

- ページ 2: `l2-6-dae-math.md`（3994 字）、`l2-7-not-recommended.md`（3593 字）。`index.md` の 2 行を「あり」に、「知りたいことから降りる」の表に 2 行を足した。既存 7 ページ（L1-2・L1-5・L1-7・L2-2〜L2-5）の「もっと深く」だけにリンクを足した。
- コード: `src/Python/solvers/dae.py`（新）。`src/Python/figures/fig_solvers.py` は、import・CHAPTERS・`build` の部のリスト・`CLAIMS` の 1 行のほかは、末尾にまとめて足した（`dae_part`、行の関数、`dae_claims`、`quote_claims`）。`data/solvers/` に CSV 5・SVG 1。既存の CSV・SVG は不変。
- 試験: `tests/test_solver_experiments.py` に 1 クラス（7 件）を末尾に足し、「数字が変わると見つかる」の試験の結合対象を、固定の名前の列から `l[123]-*.md` の glob に替えた（S131 のページも自動で入る）。
- 出典: [400]〜[407] の 8 件（本文 5、要旨 3）を `book/references.md` と `doc/research/sources-book.json` に足し、件数の表を本文 134 → 139、要旨 96 → 99、合計 249 → 257、番号のある出典 247 → 255 に。用語集に 3 項（Pantelides の算法・dummy derivative・Baumgarte 安定化）。

## 検証

数字で書く（手元で実行。2026-12-16、Python 3.14.7）。

- 構造の解析: 05 章の例 式 2・変数 3・割り当てなし 0・自由度 1・最大の微分回数 0・index 1。並列コンデンサ 5・6・1・1・1・2。振り子 9・11・4・2・2・3（E5 を 2 回、E1・E2 を 1 回微分）。
- 拘束のずれ（`max |x^2 + y^2 - L^2|`、安定化なし、20〜40 s）: dt 0.1 → 0.282、0.05 → 0.0169、0.025 → 0.00106、0.0125 → 6.65e-5。刻みを半分にすると 16.7・15.9・16.0 倍。区間が 2 倍で 4.0・4.0 倍（dt = 0.05）。Baumgarte（a = b = 5）は 3.33e-4（dt = 0.1）から 6.56e-8（dt = 0.0125）で、3 つの区間にほぼ同じ。安定化なしの 846.5〜1013.9 倍小さい。
- index 3 の後退 Euler（1 s、dt 0.02〜0.00125）: 条件数 6.46e+3 → 1.52e+6（半分ごとに 3.8・3.9・4.0・4.0 倍）。x・vx・lam の誤差は刻みにほぼ比例（lam は 1.9・1.9・2.0・2.0 倍）。第 1 歩の lam（dt = 0.0025 → 0.00125）: 整合な開始値 8.496、速度の破れ 108.6 → 208.6（1.9 倍）、位置の破れ -1190 → -4785（4.0 倍）。
- `build_figures.py --check`: 26 modules, 202 files, 0 differences, 0 errors（新しい 6 ファイルを含む。既存 196 は不変）。
- `tests/test_solver_experiments.py`・`tests/test_deep_dive_shape.py`・`tests/test_references_status.py`: 85 件 OK（新しい 7 件を含む）。
- 字数（`tests/test_deep_dive_shape.py` の数え方）: L2-6 3994、L2-7 3593。
- `python3 -I .claude/skills/session-docs/check_docs.py`: 切れ 0 件。
- `.venv/bin/python scripts/build_slides.py`: 36 章 489 スライド、追跡ファイルの差分なし。
- `scripts/validate_repository.py`: 0 validation errors。`scripts/validate_all.py`（core）: PASS=462 FAIL=0 SKIP=0。`mise run site:check`: 未実行（サイトは変えていない。node_modules なし）。handoff: manifest の再生成と verify はコミットの最後に実行。
- CI の結果: S132 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## main の取り込みと MathWorks の出典の確認

- `git merge main`（f50a5b9、S129 を含む）。衝突は `book/references.md`・`doc/research/sources-book.json`・`handoff/manifest.json` の 3 つ。3 つとも main の側を土台にし、references は S132 の節（[400]〜[407]）を戻して件数の表（本文 138 → 143、要旨 107 → 110、合計 265 → 273、番号のある出典 263 → 271）・範囲の行・欠番の行（[396]〜[399]・[408] 以降）を直し、sources-book.json は id で 8 件を足し、manifest は最後に作り直した。用語集・`doc/sessions/README.md`・`doc/plan/rebuild.md`・`tests/*` は自動で両方が残った（S 番号の重複なし）。
- MathWorks の [402]・[403]・[407]: 2026-12-16 に `curl -sL` で再取得し、HTTP 200・本文の HTML（68912・94834・63489 バイト。`isLoggedIn: false`、release R2026b）で、Access Denied の文言は 0 件だった。引用した文言（「A fixed-step solver is recommended for a model that contains several switches, like an inverter power system」「you can use only a fixed-step solver」「None of these solvers have an error control mechanism」「ode45 should be the first solver you try」「ode15s and ode23t solvers can solve index-1 DAEs」「is called the differential index」）が空白をそろえた本文にあることを照合した。回避の操作はしていない。取得状態は「本文」のまま。
- 検査（merge 後）: `validate_all.py --site` の core 487 件 PASS・FAIL 0・SKIP 0、site 14 件 PASS、`mise run site:check` 14 件 OK（101 ページをビルド。`deep-dive/solvers/` は index と 14 ページ）、`test_references_status`・`test_deep_dive_shape`・`test_solver_experiments`・`test_optimization_experiments` 138 件 OK、`build_figures.py --check` 216 files・差 0、check_docs 切れ 0 件、`validate_repository.py` 0 errors、`build_slides.py` 差分なし。

## 残したこと

- 実行していない: omc・OpenModelica・IDA・Simulink・MATLAB。CI。
- 【未確認】: Pantelides の原論文の手順、dummy derivative の選び方の詳細、Baumgarte の原論文の式、教科書の本文、条件数の増え方が式の尺度によるか、DASSL を latest で非推奨にした理由。
- 書いていない: dummy derivative の実行、Σ 法、Hessenberg 形、index の収束理論。
- 次の順の提案と判断待ちは解説書の「次回」。
