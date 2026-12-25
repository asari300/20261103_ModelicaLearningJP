# S246 `hvac-entry-docs`

| | |
| --- | --- |
| 日付 | 2026-12-26 |
| ブランチ | `feature/s246-hvac-entry-docs` |
| worktree | `.git-worktree/s246-hvac-entry-docs` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S246-hvac-entry-docs/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。掘り下げ資料の 3 つ目 `book/deep-dive/hvac/`（39 ページ）がすべて書かれて監査を通ったことを、骨格の時点の書き方のままの入口の文書（README・HANDOFF・FILES・STATUS・`book/index.md`・`book/deep-dive/README.md`・計画・ADR-0011 の「結果」）に、実物を数えた数字で反映し、数を守る試験を足す。Astro のサイトに hvac のページが入っていて入口から辿れることを確かめ、足りなければ足す。サイトを公開せず、依存を足さず、`CLAUDE.md`・`.claude/`・`.github/`・`catalog/`・hvac のページの本文・`index.md`・`src/marimo/`・`doc/plan/hvac-deep-dive.csv`・marimo の本数の数字は触らない。マージと push は親。

## 決めたこと

- 数字は全部、実物を数えた（下の表）。日付つきの記録（STATUS の S171 の追記、計画の S215 の行）は書き換えず、S246 の追記を足した。
- 「監査済み」は「書き手と別のワーカーが、失敗する試験か再計算で再現してから直す監査を 9 回行った。確認済みの指摘は 191 件（未対応 1 件）」と 1 文で書いた。S243 の整合の点検は監査の報告ではないので 9 回に数えない（試験は `*-hvac-*-pages.md` の 9 本を数える）。
- omc の結果に触れる所（README の 3 か所、HANDOFF の 2 か所、FILES の 2 か所、STATUS、`book/index.md`、計画、ADR）に「手元の 1.28.0-dev.beta.2、1.27.2 では未実行」を書いた。omc は動かしていない。
- サイトは `site/src/` を変えない。`deepdive` の collection の glob が `**/*.md` を読むので hvac は最初から入っていた。
- ADR-0011 の状態は変えず、「結果」に完了の段落を足した。章の本文は、この系列の作業のなかで 4 ファイル・12 行の語が直されている（git の差）ので、「章は変えていない」とは書かなかった。

## 数えた数字

| 何を | 値 | どう数えたか |
| --- | --- | --- |
| ページ | 39（L1 9・L2 18・L3 12） | `book/deep-dive/hvac/l[123]-*.md` のファイル数。計画の CSV の行数と同じ |
| 演習のファイル | 16 | `book/deep-dive/hvac/exercises/*.md` |
| 演習の問い | 117 | 16 ファイルの `### 問 ` の行（12・6・9・9・6・9・9・6・9・6・6・6・6・6・6・6） |
| 監査の報告 | 9 | `doc/audit/*-hvac-*-pages.md`（S219・S224・S227・S229・S234・S236・S239・S240・S242）。9 回で 39 ページすべてを 1 度ずつ（9+6+5+5+4+4+2+2+2） |
| 確認済みの指摘 | 191 | 9 本の「確認済みの指摘」の表の行数（18・16・15・25・23・20・19・26・29）。うち「未対応」と書いたのは 1 件（S239 の 16 番、L3-7 の PI の係数）。重さが「情報」の行を 4 件含む |
| 掘り下げ資料 | 3 | `book/deep-dive/*/index.md` |
| ページが引く図 | 61 | ページの `![](….svg)` の数。重複を除いても 61 |
| ページが引く出典 | 160 | ページの `[NNN]`（3〜4 桁）の重複を除いた数。番号は [362]〜[1150] |
| 実験のモジュール | 16 | `src/Python/hvac/*.py`（`__init__` を除く） |
| omc の記録 | 10 | `data/hvac-*-omc/provenance.json`。10 本とも `omc` は v1.28.0-dev.beta.2、1.27.2 は未実行（`not_run_in` か同じ意味の欄） |
| hvac の試験ファイル | 27（試験の関数 724） | `tests/test_hvac_*.py`（監査ごとの `test_hvac_bodies_h1`〜`h9` の 9 本を含む） |
| サイトのページ | 220（hvac は 56） | `site/dist` の `index.html`。hvac は入口 1・ページ 39・演習 16。ビルドの前後で 220 のまま |

## やったこと

- 入口の文書: `README.md`（English summary、「直接読む」の 3 行、`book/` の表、検証の表に「実行した（手元）」の行、進捗の 1 行）、`HANDOFF.md`（現在地、ADR の一覧に 0011・0012、残作業の 7）、`FILES.md`（掘り下げ資料 3 つ、`src/Python/hvac/`、監査）、`doc/reports/STATUS.md`（S246 の追記）、`book/index.md`、`book/deep-dive/README.md`（話題の数、監査、試験の行）、`site/README.md`、`doc/plan/rebuild.md`（S246 の項と進捗の行）、`doc/plan/book.md`（1 行）、`doc/adr/0011-hvac-deep-dive-series.md`（結果）。
- 試験: `tests/test_entry_docs_counts.py`（hvac のページ・演習のファイルと問い・監査・指摘・掘り下げ資料 3 つの数。古い文書では最初の 16 件が落ちた）、`tests/test_site_build.py`（39 ページ・演習 16 本・56 ページと、3 ページの表・図・コードの数）。
- セッション文書、yomiyasu の記録（`doc/yomiyasu/2026-12-26-S246-hvac-entry-docs.md`）、索引 2 つ。

## 検証

- `tests/test_entry_docs_counts.py`: 3 件 OK。直す前の文書で、足した・書き換えた 16 件の数の文が「数字の文が見つからない」で落ちた（その後に site/README の 1 件を足して 17 件）。
- `tests/test_site_build.py`: 17 件 OK（足した 1 件を含む）。サイトのビルド（`npm ci --ignore-scripts`、`npm run build`、`ASTRO_TELEMETRY_DISABLED=1`）は 220 ページ、hvac の 56 ページ。L1-1・L2-7・L3-9 の表（2・3・7）・図（1・2・2）・コードブロック（2・1・1）は Markdown と同じ数で、図の `src` は `dist` に実在した。
- `test_deep_dive_shape`・`test_curriculum_gaps`・`test_hvac_series_consistency`・`test_entry_docs_counts`（64 件）: OK。
- `check_docs.py`（main の取り込み後）: 文書 1000 件・相対リンク 2182 件・切れ 0 件、全デッキ OK。`validate_repository.py`: 0 件のエラー。`build_slides.py`: 36 章・489 枚、差なし。`build_figures.py --check`: 62 モジュール・702 ファイル・差 0・エラー 0。
- core の全体（`validate_all.py`）: 1 回目（main 3073cdc の上）は PASS 2492・FAIL 1・SKIP 0。落ちたのは `test_chapter_fixes_2026_12` の「16 章が引く `STATUS.md:16`」で、STATUS に足した S246 の段落が行番号をずらしたため。段落を S171 の行の末尾に移して直した（行を増やさない）。main の b8b7323（S244）を取り込んだ後の 2 回目: PASS 2526・FAIL 0・SKIP 0（約 1000 秒）。
- yomiyasu: run 1 回と verify（5 か所、見直し候補 3 件 → 0 件）。
- ステージした差分の漏洩検査: コミットごとに、ステージした差分の絶対パス・ログイン名・ホスト名・お金に関わる語を grep して 0 件（`git log main..HEAD --format=%ae` は noreply のみ）。
- 実行した（手元）: Python の数え（`count_hvac.py` ほか。標準ライブラリだけ）、サイトのビルド、試験。omc・ブラウザは動かしていない。
- CI の run ID: S246 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: 入口の文書（`README.md`・`book/index.md`・ADR-0011 の「結果」・`site/README.md`）に足した文を読んだ。数は検算した（ページ 9 + 18 + 12 = 39、指摘 18 + 16 + 15 + 25 + 23 + 20 + 19 + 26 + 29 = 191）。「1.27.2 では未実行」の但し書きは、実行の結果に触れる所の全部に在る。`site/src/`・依存の定義・hvac のページ・`CLAUDE.md` は変わっていない。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。この記録のあとに main に入ったもの（文書の数字には入っていない）: 第 1 バッチのノートの地の文の監査（S245）。ノートの第 3 バッチ（S247）は作業中で、入ると本数が 75 → 78 になる。

- main の取り込み: b8b7323（S244）を `git merge main`。衝突は README・HANDOFF・STATUS の本数の行（本数は main の 75・39、hvac の記述は自分のもの）と、計画・セッション索引・yomiyasu 索引の末尾（両方残した）。取り込み後に、足した試験・サイトの試験（17 件）・`check_docs`・`validate_repository`・`build_slides` を回し直した。

## 残したこと

- 判断の待ちは解説書の「次回」に 1 件 1 行で書いた（`CLAUDE.md` の §2 の表、計画の CSV、ソルバー・最適化の入口から hvac への導線、omc の記録を 1.27.2 で取り直すか）。
- marimo のノートの本数は S244 の数字（75・39・13）を取り込みで受け、S246 は書き換えていない。
- 手順の逸脱: 拒否された呼び出しは 0 件。
