# S243 `hvac-series-consistency`

| | |
| --- | --- |
| 日付 | 2026-12-26 |
| ブランチ | `feature/s243-hvac-series-consistency` |
| worktree | `.git-worktree/s243-hvac-series-consistency` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S243-hvac-series-consistency/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。`book/deep-dive/hvac/` の 39 ページを 1 つの資料として読み、ページをまたぐ食い違いだけを 7 項目（別のページの数字を引く文、表記のゆれ、入口、リンクの往復、用語集、coverage の行の場所、実行の記録の書き方）で点検して直す。数えてから、先に失敗する試験で守り、最小の変更で直す。ページの中の説明は見ない。omc は動かさない。`l3-8-plant-assembly.md`・`l3-9-chiller-cooling-tower.md`・`exercises/plant.md` は S242 が main に入るまで触らない。マージと push は親。途中でコンテキストが尽きて要約から続けた。

## 決めたこと

- 数字の食い違いは 0 件だった。引かれた側の数字は変えず、引く側の直しも L3-11 の「供給」→「送水」だけにした。
- 表記は、同じものに 2 つの名前があるときだけ揃えた（`°C`→`℃`、「omc 1.28.0-dev.beta.2」、「CI は v12.1.0」）。供給と送水、絶対湿度と湿度比、SOC と充電率などは、意味が違うか用語集が両方を認めているので揃えなかった。
- 往復リンクは、字数（4000）に余裕があるページに 6 本だけ足した。残る 26 組は報告に理由つきで書き、試験は `KNOWN_ONE_WAY` で固定した。
- 実行の記録（`provenance.json`）は書き換えない。L3-3 の「Buildings 12.1.2」の主張を、記録とスクリプトに合わせて 2 か所外した。
- `index.md` の「前提」の列は各ページ冒頭の行を正とし、`doc/plan/hvac-deep-dive.csv` は計画当時の記録として直さない。
- main に S241 が入った後の取り込みで、`index.md` の衝突は main の版を土台に自分の 1 文を当て直した。試験は、marimo のノートの「準備中」の文も例外にした。

## やったこと

- 試験 `tests/test_hvac_series_consistency.py`（24 件、`tests/validation_groups.json` の core に登録）、記録 `data/hvac-series-consistency-2026-12/`（`collect.py`・`stale_tokens.py`・`csv_vs_index.py` と、直す前 `before/`・直した後の CSV）。
- 本文の直し: 温度の単位 51 か所、omc と CI の版の書き方 17 行、L3-11 の 1 文とラベル、L3-10 のラベル、L3-3 の 2 か所、往復リンク 6 本、`index.md`（冒頭・前提 29 行・L3-9 の題）。
- 用語集の「作用温度」の統合、coverage の 5 行。
- 既存の試験の期待の文字列 5 か所（`test_hvac_heatpump`・`loads`・`refcycle`・`bodies_h6`・`bodies_h7`）を新しい書き方に合わせた。
- 監査報告 `doc/audit/2026-12-26-hvac-series-consistency.md`、セッション文書、yomiyasu の記録、各索引に 1 行。
- 手順の逸脱: 自分の `validate_all.py` を 2 回起動し、1 回目は main の S241 取り込みのため途中で自分のプロセスだけ止めた（結果は取っていない）。自動の判定に拒否された呼び出しは 0 件。

## 検証

- 自分の試験 `tests/test_hvac_series_consistency.py`: 24 件 OK（約 0.2 秒）。直す前の本文では 72 件が失敗した。`SERIES_BEFORE_DIR` に直す前の複製を置いても同じ。
- 関連の試験（`test_deep_dive_shape`・`test_marimo_dd_hvac`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status`・`test_hvac_plant`・`test_hvac_bodies_h9`）: OK。`test_entry_docs_counts` と `test_deep_dive_shape` は、index の「全部で 39 ページを計画」の文と L3-9 の題を直したあとで通った（最初の直しで 2 件失敗し、直した）。
- core の全体（S241・S242 の取り込み後、`validate_all.py`、自分だけが動かして 978 秒）: PASS 2493・FAIL 0・SKIP 0。
- `check_docs.py`: 文書 992 件・相対リンク 2148 件・切れ 0 件、全デッキ OK。`validate_repository.py`: 0 件のエラー。`build_figures.py --check`（S241 取り込み後）: 62 モジュール・702 ファイル・差 0・エラー 0。`build_slides.py`: 36 章・489 枚、差なし。
- サイト（`npm ci --ignore-scripts` と `npm run build`、220 ページ）OK、`tests/test_site_build.py` 16 件 OK。
- 地の文の字数（`prose_chars`）は全ページ 4000 以下（最大 3998）。変えたページ: L1-2 3371→3415、L1-6 3543→3603、L1-7 3829→3873、L2-8 2657→2711、L2-10 3945→3995、L2-14 3405→3451、L3-10 3989→3992、L3-11 3998→3988、L3-7 3999→3988、L3-9 3980、L3-8 3616、L1-1 2758→2812。
- 取り込み: main の S241（3b8023d）と S242（587c050）を `git merge main`。衝突は `index.md`（S241 の表は main、S243 の直しは当て直し。S242 の L3-9 の内容は main）、`coverage.csv`（P13 は main の `:90`、P14 は自分の `:14`）、`validation_groups.json`（h9 の次に自分の試験）、索引 3 つ（両方残した）。
- ステージした差分の漏洩検査: 各コミットの前に、ステージした差分から絶対パス・ログイン名・ホスト名を grep して 0 件（お金に関わる語の検査も 0 件）。
- CI の run ID: S243 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: ページ・演習・用語集・coverage の差分を語の単位で読んだ。変わったのは、単位の表記（`°C` → `℃`）、版の書き方、リンクの題と足した 6 本、L3-11 の「供給」→「送水」、L3-8 の「夏の設計日」→「夏の日」（L1-9 の表の呼び名）、L3-3 の実行の行の「Buildings 12.1.2」（配管網のモデルは Buildings を 1 つも使っておらず、記録にも無い。`ExpansionVessel` を読んだ記述は残っている）、L1-1 のノートへの行、用語集の「作用温度」の 2 項の統合だけで、数値と説明の文は変わっていない。ブランチの全コミットにログイン名・ホスト名が無いこと、出典台帳が main と同じ（710 件）ことを確かめた。

## 残したこと

- `PlantExperiments.mo` の cp（4180）と本文の式の cp（4184）の食い違いは S242 の範囲外で、直していない。
- 判断の待ち（7 件）は解説書の「次回」に 1 件 1 行で書いた。
- 手順の逸脱の追記: `validate_all.py` は 3 回起動し、2 回は途中で main が進んだので自分のプロセスだけ止めた。3 回目が上の結果。
