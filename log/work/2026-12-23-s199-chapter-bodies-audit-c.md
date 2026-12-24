# S199 `chapter-bodies-audit-c`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s199-chapter-bodies-audit-c` |
| worktree | `.git-worktree/s199-chapter-bodies-audit-c` |
| Phase | 保守（章の本文の主張の検証） |
| セッション文書 | `doc/sessions/S199-chapter-bodies-audit-c/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

25〜36 章の本文を頭から終わりまで読み、説明の主張（理由・条件・一般化）を再計算・コードの読み・`data/` の記録で独立に確かめる。再現できた誤りは、先に失敗する試験で守ってから最小の変更で直し、写し（演習・図解・ノート・用語集・スライド・図）も揃える。字数が上限以上の章は 1 字も増やさない。01〜12 章は S197、13〜24 章は S198 が同時に受け持つ。

## 決めたこと

- 「実効の半幅」は用語を残し、定義を「振れの半幅の上限」に改めた（実測は外気温で変わるので、上限の語として残すのが写しの直しが最小）。既存の CSV の列名 `effective_half_width_k` は既存の記録なので変えない。
- 字数の相殺は、同じ章の別の行に内容が残る重複文だけを削った。条件・警告・区分の文は削っていない。
- 25 章の「刻みが H」は、上限ちょうど（4000）を守るために落とした（H は式の導出の前の手順で刻みと定義済み）。
- 30 章の「解除の瞬間に積分でたまった出力が一気に効く」は、どの PID を想定するかが決まらないので計算せず、未再現として報告した（章の文は条件つきで弱い）。
- 34 章の公開の事例は、ネットワークを使わないので再確認せず、未再現として報告した。新しい会社・特許・人物は足していない。
- ユーザーと決めたことは無い（すべて既定で進めた）。

## やったこと

- 報告 `doc/audit/2026-12-23-chapter-bodies-c.md`、データ `data/chapter-bodies-2026-12-c/`（4 CSV と README）、生成 `src/Python/figures/chapter_bodies_c_records.py`、試験 `tests/test_chapter_bodies_c.py`（`tests/validation_groups.json` の core に登録）。
- 章の直し: 25・26・28・29・32・33・36 章（12 件）。
- 写し: `book/exercises/28-controls.md`、`book/glossary.md`、`src/marimo/ch25・28・29・36`、図解 `ch25・28・29・36`（`.src.html` を直し `sh scripts/explainers.sh build` で `.html`）、図 `data/cosim-step/cosim_factor.svg`（`fig_cosim_step.py` の `desc`）、`slides/chapters/` の 7 章（`build_slides.py`）。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` の索引の行、yomiyasu の記録 `doc/yomiyasu/2026-12-23-S199-chapter-bodies-c.md`。

## 検証

- 先に落ちる試験: 15 件中 14 件が落ちることを確かめてから章を直した（字数の試験だけが通った）。直した後は 17 件（記録の試験 1 件と写しの試験 1 件を足した）が通る。試験は約 0.5 s。omc・cargo・ネットワークは呼ばない。
- 字数（inventory の「字」、前 → 後）: 25 章 4000 → 4000、26 章 3497 → 3500、28 章 5679 → 5663、29 章 5448 → 5448、32 章 5651 → 5651、33 章 5747 → 5736、36 章 7778 → 7741。27・30・31・34・35 章は変更なし。増えた章（上限以上）0。
- 数値の誤り: 0 件。理由・条件・一般化・言い回しの誤り 12 件（中 3、低〜中 3、低 6）。再現できず直さなかった指摘 0 件。未再現の項目 2 つ（30 章の解除の過ぎ振れ、34 章の公開の事例）。
- 関連する既存の試験（個別に実行）: `test_chapter_exercises_c` 5 件、`test_chapter_fixes_2026_12` 28 件、`test_book_shape` 9 件、`test_marimo_prose_numbers` 6 件はすべて OK。
- 検証の区分: 実行した（手元、Python の玩具の計算）。OpenFOAM・preCICE・Rumoca・FMPy・実機・omc は動かしていない（CI の記録との突き合わせ）。手元の omc は 1.28.0-dev.beta.2 で、章の omc の数値（1.27.2）は手元の実行で判定していない。
- `build_slides.py`: 36 章・489 枚。`build_catalog.py build`: `catalog/` の差 0。
- `validate_all.py`（core 全体。main は b59bf9b のままで merge は不要）: PASS=1402 FAIL=0 SKIP=0。`test_book_figures` 19 件 OK（763 s）。
- `check_docs.py`: スライド OK（S199 を含む）、リンク 文書 779 件・相対リンク 1914 件・切れ 0 件。`validate_repository.py`: 0 エラー。
- `build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と `npm run build`、164 ページ）: `tests/test_site_build.py` 15 件 OK。
- marimo: `src/marimo/ch25・28・29・36` の説明文だけを直した。`py_compile` は通り、`test_marimo_prose_numbers` 6 件は OK。`marimo:check`（`.venv-marimo` の marimo の実行）は手元で未実行（環境が無く、追加の依存を入れない。CI の `marimo` ジョブに回す）。
- 漏洩検査（`git diff main` の追加行。ログイン名・ホスト名・`/home/`・メール・トークン・課金などの語）: 0 件。`git log main..HEAD --format=%ae` は noreply だけ。
- yomiyasu: lint の候補 0 件、diff の意味が変わる恐れ 16 件はすべて意図した事実の訂正と重複の削除（run 1 回、verify 合う）。
- CI: S199 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 28 章の「実効の半幅」の用語（上限の語として残した）と、CSV の列名 `effective_half_width_k`。
- 30 章の解除の過ぎ振れの計算（どの PID を想定するかの決定が要る）。
- 33 章の手計算 C = 992718 は丸めない G = 100.6711 の値（表示の 100.67 では 992707。直していない）。
- 34 章の公開の事例の事実の再確認（一次資料が要る）。
