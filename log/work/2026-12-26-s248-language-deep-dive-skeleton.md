# S248 `language-deep-dive-skeleton`

| | |
| --- | --- |
| 日付 | 2026-12-26 |
| ブランチ | `feature/s248-language-deep-dive-skeleton` |
| worktree | `.git-worktree/s248-language-deep-dive-skeleton` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S248-language-deep-dive-skeleton/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。掘り下げ資料の第 4 の系列「Modelica 言語と道具」（`book/deep-dive/language/`）の骨格だけを、S215（hvac の骨格）の作り方のとおりに作る。ページの計画、全ページ「準備中」の入口、ADR-0013、`book/deep-dive/README.md` の決まりの節、型の試験、入口の文書の 1 行ずつ、ソルバー・最適化の入口からの導線。ページの本文は書かない。hvac の 30 セッションで分かったこと（CI の 1.27.2 で回す形、診断の文面は版で違う、書き手の試験の抜けの型、ノートはページと同じセッションで）を決まりに入れる。

## 決めたこと

- ページは 28（L1 7・L2 13・L3 8）。監査の見積もり 23 から +5。coverage の言語の「無」「浅」25 行（hvac が埋めた L18・L19 を除く）と D02・D06 を全部ページに割り付けた結果で、内訳は B01 +1・B03 +1・B04 -1・B05 +1・B06 +1・B10 +2（試験が差を固定する）。
- 重複を作らない: 事象の挙動・初期化・Rumoca の構造的特異・FMI の旗・外部関数の借用（solvers・optimization）、湿り空気・R134a・気象・流れの正則化・公称値（hvac）は、入口の「既に書いたページ」から降りる。B04 の媒体は構造と選び方の 1 ページだけ。
- 持ち分は 8 つ（3〜5 ページずつ）。最初のバッチ案は `arrays`（B01）・`diag`（B06）・`names`（B02・B04）。
- coverage.csv の「計画」に `lang:L1-1` の形（hvac の L1-1 と区別する接頭辞）で 27 行に書いた。状態は変えていない。
- 掘り下げ資料の数は「3 つ（書いたページのあるもの）」と「計画中 1 つ」を分けて数える（試験の `dd_sets`・`dd_planned`）。「全部で 3 つ」の文は嘘にならない。
- CI の 1.27.2 で回す形: `openmodelica` ジョブの step を読んだ。`verify.mos`（ログの `completed successfully` を 8 件と数える）と `msl-examples.mos`（3 つが固定）は足せない。`marimo_check.sh` が `src/marimo/dd_*.py` を glob で拾い、STRICT で omc のセルを回すので、ノートなら `.github/` を変えずに 1.27.2 で回せる。共有の部品 `src/marimo/_dd_language.py` は最初のバッチの前に別に足す（S247 が `src/marimo/` を触っているので骨格では作らない）。専用の step 案は ADR-0013 の判断待ち。
- 出典は目次だけ 3 件（[1151]〜[1153]、要旨）。章の本文は読んでいない。『Modelica by Example』は取得していない【未確認】。
- OMEdit の GUI は手元で確かめない。L3-7 は「読むだけ」の計画（判断待ち）。

## やったこと

- 新しく作った: `doc/plan/language-deep-dive.csv`、`book/deep-dive/language/index.md`、`doc/adr/0013-language-deep-dive-series.md`、`doc/sessions/S248-language-deep-dive-skeleton/`、`doc/yomiyasu/2026-12-26-S248-language-deep-dive-skeleton.md`、この記録。
- 変えた: `book/deep-dive/README.md`（段の読み替えの節、決まりの節、検査の表）、`book/deep-dive/solvers/index.md`・`optimization/index.md`（hvac と language への導線を 1 行ずつ）、`README.md`・`book/index.md`・`HANDOFF.md`・`FILES.md`（4 つ目の系列を 1 行ずつ）、`data/curriculum-gaps-2026-12/coverage.csv`（「計画」の列 27 行）、`book/references.md`・`doc/research/sources-book.json`（[1151]〜[1153]、件数の表）、`scripts/build_slides.py`・`slides/index.html`（章の外の一覧に 1 行）、`doc/plan/rebuild.md`・`doc/plan/book.md`・索引 2 つ。
- 試験: `tests/test_deep_dive_shape.py`（`LanguageSeries` 7 件。計画の形、見積もりとの差、持ち分、前提のページと章の行の実在、coverage の計画、入口の一覧、書いたページの試験の有無、目次と README と ADR）、`tests/test_curriculum_gaps.py`（language を除外、`lang:` の読み分け）、`tests/test_entry_docs_counts.py`（計画中の系列の数 13 文）、`tests/test_site_build.py`（入口 1 件、ソルバーのページ数から `/language/` を除く）。

## 検証

- 実行した（手元）: Python の試験、`validate_repository.py`、`check_docs.py`、`build_figures.py --check`、`build_slides.py`、サイトのビルド。omc は動かしていない（`omc --version` が `v1.28.0-dev.beta.2+cmake` と確かめただけ）。ブラウザも動かしていない。
- 先に失敗することを確かめた: `LanguageSeries` を書いた時点で、入口・目次・ADR・README が無く 2 件が落ち（入口の読み込みで ERROR 1、目次の導線で FAIL 1）、計画の形の 6 件は通った。入口を書いたあと全部通った。
- `test_deep_dive_shape`・`test_entry_docs_counts`・`test_curriculum_gaps`・`test_references_status`: 55 件 OK（最初に落ちた 3 件は、`book/index.md` の文に「名前の解決」を書いたことと、`HvacPlan` が language の `lang:` を数えたこと。文を直し、試験を hvac だけに限った）。
- `check_docs.py`: 文書 1009 件・相対リンク 2198 件・切れ 0 件、スライド OK。`validate_repository.py`: 0 件のエラー。`build_figures.py --check`: 62 モジュール・702 ファイル・差 0・エラー 0。`build_slides.py`: 36 章・489 枚、`slides/index.html` だけが変わる。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci --ignore-scripts`、`npm run build`）: 221 ページ（220 + 入口 1。language は入口の 1 ページ）、`tests/test_site_build.py` 18 件 OK（足した 1 件を含む）。
- core の全体（`validate_all.py`、手元、1108 秒）: 1 回目は PASS 2595・FAIL 1・SKIP 0。落ちたのは `test_omc_version_drift.Impact.test_every_listed_line_still_has_its_match` で、ソルバー・最適化の入口に足した段落（2 行）が、`optimization/index.md:176` を指す一覧の行をずらしたため。行を足さず、位置づけの段落の末尾に 1 文を続ける形に直した。直したあと、`test_omc_version_drift`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_curriculum_gaps`・`test_references_status`（71 件）は OK、サイトの試験 18 件 OK、`validate_repository.py` 0 件、`check_docs.py` 切れ 0 件。core の全体は 2 回目を回していない（直した行以外の変更は無い）。
- 漏洩検査: コミットごとに、ステージした差分の絶対パス・ログイン名・ホスト名・お金に関わる語を grep して 0 件（`mermaid` の語は図の囲みだけ）。`git log main..HEAD --format=%ae` は noreply のみ。
- 権限の拒否: 1 回。解説書の記録の作成と同じコマンドの末尾に、標準入力で渡す Python の呼び出し（中身の無いもの）を誤って入れ、自動の判定に拒否された。実行されず、別の手段で通していない（記録は Write で書き直した）。
- 外部の取得: 3 回（仕様 3.6 の目次、OpenModelica User's Guide の開発版と 1.27 の目次）。すべて HTTP 200。403 なし。User-Agent は既定。
- yomiyasu: run 1 回と verify（入口の全文、候補 13 → 6）。
- CI の run ID: S248 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: ADR-0013（状態は「採用（既定で進めた。所有者の確認待ち）」）、入口の冒頭、計画の CSV の 28 行（L1 7・L2 13・L3 8、持ち分 8 つ）、入口の文書に足した行を読んだ。章・hvac のページ・`src/marimo/`・`.github/`・依存の定義は変わっていない。出典台帳は `sources` に [1151]〜[1153] の 3 件が足され（710 → 713）、ほかの一覧は main と同じ。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。core の全体は、ワーカーの 1 回目が FAIL 1（導線の行で行番号がずれた）で、直したあとは関連の試験だけを回している。全体は CI で確かめる。

## 残したこと

- 共有の部品 `src/marimo/_dd_language.py` と、`tests/test_entry_docs_counts.py` のノートの数え方への `dd_language_*`（最初のノートのとき）。
- ページの本文・演習・ノートは 0。診断の文面は、CI の 1.27.2 のログから取る（最初の `diag` のページのあと）。
- 判断待ち 7 件は解説書の「次回」と ADR-0013 の「結果」。
