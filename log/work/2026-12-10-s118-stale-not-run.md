# S118 `stale-not-run`

| | |
| --- | --- |
| 日付 | 2026-12-10 |
| ブランチ | `feature/s118-stale-not-run` |
| worktree | `.git-worktree/s118-stale-not-run` |
| Phase | 本編 第 4 波（所有者の判断の反映） |
| セッション文書 | `doc/sessions/S118-stale-not-run/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

CI の `ibpsa-aixlib` ジョブが IBPSA・AixLib・Chemical・PowerSystems・OMChemSim・VirtualFCS の例を実行するようになったので（ClaRa は手元だけ）、本文・図解・ノート・README などに残る「未実行」「CI で回していない」の古い記述を事実に合わせて直す。`catalog/` は変えず、古い項目を提案の表にする。

## 決めたこと

- 事実の根拠は `gh run view`（読み取りだけ）で確かめた run。IBPSA・AixLib は 47007480352、Chemical・PowerSystems は 48304977822、最新の 14/14 成功は 48414584544、6 例は 48416949005 の `ibpsa-aixlib` ジョブ。48416949005 はジョブ単位で書き、run 全体は `precice` が課金側の理由で開始されず failure と書く。
- 16・17 章の比較表の「CI での実行」欄は、カタログではなく `fig_catalog_matrix.py` の固定表 `CI_RUN` から作る。数字は変えず、「S118 時点で未更新」の文にとどめた（依頼の選択肢の前者）。更新は判断待ち。
- `fig_catalog_matrix.py` の 17 章への要求文は、数字を変えずに言い方を直した（元の文は実際の CI と食い違う）。
- 12・13 章は事実と合うので直さない。
- 字数は増やさない。重複する文を削って合わせた。

## やったこと

- 本文: 02・14・16・17・18 章、演習 16・18。
- 図解: ch14・16・17・18 の `.src.html`、ch18 の `.excalidraw` と `-diagram.svg`（1 つの文字列を置換）、`mise run explainers:build` で `.html`。
- ノート: ch12〜18（`# no-mo:` の形は保った）。
- 文書: README の CI の節（74・88・122 行）、`doc/reports/STATUS.md`、`src/Modelica/external/README.md`。
- `src/Python/figures/fig_catalog_matrix.py` の要求文（2 つ）。
- セッション文書、索引、計画。

## 検証

- 実行した（手元）: `.venv/bin/python scripts/build_figures.py --check` は 24 modules・136 files・0 differences・0 errors。
- 実行した（手元）: `unittest` で `test_ch18_fossee`（4）・`test_book_shape`（9）・`test_book_figures`（19）・`test_book_excerpts`（3）・`test_book_commands`（2）・`test_catalog`（4）・`test_marimo_common`（6）・`test_marimo_notebooks`（14）が通った。
- 実行した（手元）: `mise run explainers:build`、`.venv/bin/python scripts/build_slides.py`（36 章 489 枚）。
- 実行した（手元）: `gh run view`・`gh api`（読み取りだけ）で run 47007480352・48304977822・48414584544・48416949005 のジョブと step を確かめた。48416949005 の `ibpsa-aixlib` は step 14〜28 が success、`equations_variables` は (343,343)・(816,816)・(264,264)・(208,208)・(347,347)・(253,253)。`precice` の注釈は「支払いの失敗か支出上限のため開始されなかった」。
- 字数（`inventory.py`）: 02 は 3402 → 3402、14 は 5205 → 5205、16 は 4537 → 4537、17 は 5135 → 5130、18 は 3485 → 3483。12・13 は触っていない。
- core・`validate_repository.py`・`check_docs.py`・manifest: 下の「締めの検査」。
- 未実行: `mise run explainers:check`（Playwright の描画の検査。CI の `browser` ジョブに任せる）、Excalidraw の再描画（外部への通信が要る）、omc の再実行（今回は不要）。CI の結果: S118 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 締めの検査

- 実行した（手元）: `.venv/bin/python scripts/validate_all.py`（core）は `PASS=350 FAIL=0 SKIP=0 EXPECTED_FAIL=0`。
- 実行した（手元）: `.venv/bin/python scripts/validate_repository.py` は 0 validation error(s)。
- 実行した（手元）: `.claude/skills/session-docs/check_docs.py` は 117 件の `: OK`（S118 の `slides.html` を含む）、リンクは文書 493 件・相対リンク 1344 件・切れ 0 件。
- 実行した（手元）: `scripts/build_catalog.py build --check` は終了コード 0、`git diff --cached --stat -- catalog` は空（`catalog/` は変えていない）。
- ステージした差分の漏洩検査: `/home/`・ログイン名・ホスト名・メール・トークンの文字列は 0 件。`git config user.email` は noreply。
- `scripts/handoff.py build --base <最後のコミットの 1 つ前>` → `verify`: 下のコミットの後に結果を書く（最後のコミット）。

## 残したこと

解説書の 6 節（判断待ちを 1 件 1 行）。
