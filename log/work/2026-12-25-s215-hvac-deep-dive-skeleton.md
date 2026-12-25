# S215 `hvac-deep-dive-skeleton`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s215-hvac-deep-dive-skeleton` |
| worktree | `.git-worktree/s215-hvac-deep-dive-skeleton` |
| Phase | 本編の掘り下げ資料（第 3 の系列の骨格） |
| セッション文書 | `doc/sessions/S215-hvac-deep-dive-skeleton/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

S213 の監査が挙げた欠けた主題のうち、教材の軸である建築設備・熱流体・冷凍空調の物理（A01〜A17）を、掘り下げ資料の第 3 の系列 `book/deep-dive/hvac/` に置く。**骨格だけ**（ページは 1 枚も書かない）。このあと 3 体が並列でページを書けるよう、入口・一覧・形の決まり・試験・サイトへの組み込み・持ち分を固める。

## 決めたこと

- 所有者の確認はまだ。2026-12-17 の「ページにする」と同じ扱いを既定にし、ADR-0011 の状態は「採用（既定で進めた。所有者の確認待ち）」。
- 章は増やさず（36 章のまま）、`doc/plan/book.md`・章・既存 2 系列・`CLAUDE.md` は変えない。新しい依存は入れない（標準ライブラリの Python、物性は MSL 4.1.0 同梱）。
- ページは 39（L1 9・L2 18・L3 12）。A01〜A17 の見積もり 38 に、B04 の湿り空気に要る部分を L3-1 として 1 ページ足した。計画の正本は `doc/plan/hvac-deep-dive.csv`。
- 最初のバッチは 3 つの持ち分（psychro 4 ページ・hx 2 ページ・pumpfan 3 ページ）。ファイル名・実験のモジュール・図と記録のフォルダ・試験・出典の番号（937〜978）を固定した。omc の記録は `data/hvac-<持ち分>-omc/` に分ける。既存の `data/hvac/`（36 章の記録）と混ぜない。
- `tests/test_curriculum_gaps.py` は、`book/deep-dive/hvac/` と、hvac を引く用語集の行を除いて「本文に無い」を見る形に直した。coverage.csv に `監査時の状態`（有 28・浅 42・無 41 を保つ）と `計画` の列を足した。計画のページが全部「あり」になった行は、状態を「有」にしないと落ちる。
- 入口の一覧の「前提」の列に章へのリンクを付けない。`index_errors` が行の中の `.md` リンクをページへのリンクと読むため。
- サイトの実装は変えない（`deepdive` の collection の glob が読む）。

## やったこと

- ADR-0011、入口 `book/deep-dive/hvac/index.md`、計画 `doc/plan/hvac-deep-dive.csv`。
- `book/deep-dive/README.md`（3 つ目の話題と、この系列に特有の決まり）、`book/index.md`、`README.md`、`site/README.md`、`scripts/build_slides.py`（章の外の案内に 1 行）、`slides/index.html`（再生成）。
- 試験: `tests/test_deep_dive_shape.py`（`HvacSeries` 5 件、目次の検査）、`tests/test_curriculum_gaps.py`（計画の列に合わせて直し、`HvacPlan` 2 件を足した）、`tests/test_entry_docs_counts.py`（計画の件数の文 7 か所）、`tests/test_site_build.py`（熱流体の入口 1 件、ソルバーの数え方に `/hvac/` を除く 1 行）。
- `data/curriculum-gaps-2026-12/coverage.csv`（列を 2 つ足し、33 行に計画を入れた）。
- セッション文書（スライド・解説書。解説書の 5 節が「ページを書く人へ」）、`doc/plan/rebuild.md` に 2 行、`doc/sessions/README.md`・`doc/yomiyasu/README.md` に各 1 行、yomiyasu の記録。

## 検証

- 試験（手元、実行した）: `test_deep_dive_shape` 16 件、`test_curriculum_gaps` 21 件、`test_entry_docs_counts` 3 件、いずれも OK（約 1 秒）。ページが 1 枚ある状態の模擬（偽のページと入口の行を足した）で、実験の試験が無いことだけが落ちることを確かめ、元に戻した。
- `build_slides.py`: 差は `slides/index.html` の 1 行（入口の案内）。`build_catalog.py build`: `catalog/` の差 0。`validate_repository.py`: 0 エラー。`build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。`check_docs.py`: スライド OK（S215 を含む）、リンク 文書 863 件・相対リンク 1986 件・切れ 0 件。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`mise run site:check` と同じ中身を直接: `npm ci --prefix site --ignore-scripts` → `npm run build --prefix site` → `tests/test_site_build.py`）: 165 ページをビルド、16 件 OK。
- core 全体（`scripts/validate_all.py`）: **未実行（CPU）**。main は動いておらず（`git merge main` は Already up to date）、最後の直しのあとに回そうとしたが、同じ機械で別のワーカーが core を回していて、その終了後も CPU の idle が 40% 未満のまま、60 秒おきに 15 回見ても下がらなかった（load average 17〜22）。1 回始めたが、別のワーカーの core と重なっていたので、自分の PID だけを止めて取りやめた。代わりに、足した・直した 3 つの試験（上）、サイトの 16 件、生成・検査（`build_figures.py --check` の 46 モジュール、`validate_repository.py`、`check_docs.py`）は実行した。core 全体は `main` への push の `core` ジョブ（CI）で確かめる。
- 親が実行した（2026-12-25、main 2c8b1a9（S214）を取り込んだ ca3cf24）: core 全体 PASS=1752 FAIL=0 SKIP=0。
- 差分（main...HEAD、1305 行）の漏洩検査: ログイン名・ホスト名・`/home/`・メール・トークン・課金や支払い・支出上限・payment・spending limit・billing の語に当たり 0 件。`git log main..HEAD --format=%ae` は noreply のみ。`git status --porcelain --ignored` の無視は `.venv/`・`.yomiyasu/`・各 `__pycache__/`・`site/` の生成物（`dist/`・`node_modules/`・`.astro/`）だけで、`doc/plan/hvac-deep-dive.csv` と `data/curriculum-gaps-2026-12/coverage.csv` は追跡されている。
- yomiyasu（3.4.1）: 入口と ADR に各 1 回。入口は run `20261224T225931Z-380e8c14`、ADR は run `20261224T225950Z-676c71d9`、どちらも verify 合致。読点・値の太字・文末だけ直した。「版」を「バージョン」に替えていない。
- omc・FMPy・外部のライブラリ・ネットワークは使っていない。ページがないので、実験は実行していない（未実行）。
- CI: S215 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 所有者の判断待ち（解説書の 6 節。既定つき）: 系列を作ること、`CLAUDE.md` の構成の表への追記、章から入口への導線、A15 の動作確認、A14 の規格の式、B04 の残り。
- 最初のバッチ 9 ページは未着手（骨格のみ）。既存 2 系列の入口から書いたページへの導線は、ページができてから。
- 出典は新しく取っていない（ページを書くときに取る）。
- 拒否された呼び出し 1 件: 作業の途中で、誤って空の `python3 - <<'EOF'`（標準入力の Python）を、別のコマンドの先頭に付けて送り、自動の判定に拒否された。通し直しはしていない（同じ直しを `Edit` で行った）。
