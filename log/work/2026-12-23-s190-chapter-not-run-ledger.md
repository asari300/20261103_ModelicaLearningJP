# S190 `chapter-not-run-ledger`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s190-chapter-not-run-ledger` |
| worktree | `.git-worktree/s190-chapter-not-run-ledger` |
| Phase | 保守（章の本文と実行の記録の整合） |
| セッション文書 | `doc/sessions/S190-chapter-not-run-ledger/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

36 章の本文が書く実行の区分（「未実行」「実行した」「CI で実行」「記録に無い」「手元で…」「loopback」「合成 fixture」「記録による」）を台帳にし、1 行ずつ CI のログ・`ci.yml`・試験のソースに当てる。古くなった区分と、実行していないのに実行したと書く区分（mock・fixture・loopback の成功を、実 FMU・実 CFD・実機の成功として書くもの）を見つけ、失敗する試験で再現してから最小に直す。

## 決めたこと

- 台帳は `doc/audit/2026-12-23-s190-chapter-run-status-ledger.md`。388 行（今も正しい 373、古い 13、逆向きの誤り 0、確かめられない 2）。区分の語を正規表現で拾ったので、語を使わない言い回しは入っていない。
- 基準の run は 51244138043（main 0e1cb67、15 ジョブすべて success）。最新の run 51253456507 は始めた時点で実行中だった。
- 逆向きの誤りは 0 件。「CI で実行」と書いた試験は、すべて `ci.yml` のジョブの step から呼ばれる（`tests/test_chapter_run_status.py` の `CiClaims`）。
- 古い区分 13 行は、手元で実行した結果で直した。スニペット（03・04・06 章）は手元の omc 1.27.2 と MSL 4.1.0、Rust（29 章）は手元の cargo 1.99.1。22・32 章の「手元で動かしていない」は、21 章（S074）が手元で omc の書き出しと FMPy の照合をしたことと食い違っていたので、「この章では」に絞った。
- 06 章の字数が上限の 3500 に達したので、03・06 章の「説明用で」の目印は戻した（`test_book_excerpts` が段落の目印を要る）。
- `tests/test_ch06_package_structure.py` の `test_the_chapter_marks_unrun_snippets` は、古い言い方（「実行していません」「未実行」）を守っていた。実行した事実に合わせて `test_the_chapter_marks_how_the_snippets_were_run` に直した（弱めたのではなく、事実が変わったことによる。理由は試験のコメントに書いた）。
- 判断待ちの 12 s の帰属は直さない（16 章・`doc/reports/STATUS.md:16`・`src/Modelica/external/README.md:30`）。

## 直した文（前 → 後）

| 章 | 前 → 後 | 先に落ちた試験 |
| --- | --- | --- |
| 02 | 「15 ジョブの結果は S120 の作業記録に書く」→ run 51244138043（2026-12-23）で全部 success | `LatestRun` |
| 03 | `twice`（未実行）→ 手元の omc で `twice(3.0)` は 6.0 | `OmcSnippets` |
| 04 | 3 端子・基準なしは「説明用で未実行」→ 手元の omc で 3 本・21 と 21 で合うが simulate は失敗 | `OmcSnippets` |
| 06 | 「動くか不明」「未実行」→ `Consumer` 100 W、`Variant` 200 W | `OmcSnippets` |
| 22 | 「FMPy を手元の環境に入れていない」→ 「この章の環境に」。21 章の書き出し FMU は手元で FMPy 照合済み | `OtherChaptersAgree` |
| 29 | 「Rust 自体は手元で未実行」→ 手元で 7 件成功（cargo 1.99.1） | `CargoRanHere` |
| 32 | 「`omc` は…手元で動かしていない」→ 手元でも書き出せた（FMU は動かしていない） | `OtherChaptersAgree` |

写し: `book/exercises/22-python-fmu.md:74`、図解 4 枚（ch03・ch04・ch22・ch23 の `.src.html` と `.html`。ch23 の見出しは S189 の見落とし）、`src/marimo/ch06_package_design.py`（`tests/test_marimo_prose_numbers.py` の STALE に 1 行）、`slides/chapters/` の 7 章。

## 字数（前 → 後、上限）

| 章 | 前 | 後 | 上限 |
| --- | --- | --- | --- |
| 02 | 3482 | 3482 | 3500 |
| 03 | 3998 | 3995 | 4000 |
| 04 | 3992 | 3997 | 4000 |
| 06 | 3495 | 3500 | 3500 |
| 22 | 3989 | 3993 | 4000 |
| 29 | 5460 | 5453 | 4000（超えている章。増やしていない） |
| 32 | 5652 | 5651 | 5000（超えている章。増やしていない） |

削った文は無い（言い換えだけ）。

## 検証

- `tests/test_chapter_run_status.py`: 22 件 OK（実行した、手元、約 0.05 秒）。直す前は 21 件中 11 件が落ちた（字数の 1 件は上限の取り方を直したもの）。
- 手元で新しく実行: omc 1.27.2（MSL 4.1.0）で 03・04・06 章のスニペット（`data/chapter-run-status-2026-12/snippets.mos`）。`cargo test --offline`（esp32-modbus）7 件成功、no_std の release ビルド成功。`omc` で ThermalPlant の FMU を書き出し（7.4 s、1,061,038 bytes。FMU は動かしていない）。`test_controls_extended.py` 5 件・`test_controls_learning.py` 2 件 OK。
- 未実行: FMPy・OpenFOAM・preCICE・Rumoca・実機・BACpypes3・XKNX・参照 FMU の取得（指示により入れない・動かさない）。
- CI のログ: run 51244138043 の rust・fmi・protocols・rumoca・buildings・ibpsa-aixlib・openmodelica・precice・openfoam・precice-openfoam を読んだ。旧 run（42466555449 と 44458511976 の buildings）のログを読んだ。そのほかの旧 run は存在と、ジョブ・step の成否だけを確かめた。
- marimo: ch06 を `marimo check` とスクリプト実行（成功）、`marimo_browser_check.py`（ch06、部品 1、不具合 0）。ほかのノートは変えていない。
- 規則に反して 1 回、標準入力で Python を渡す形の呼び出しを書いた（自動モードが止め、実行されていない。以降使っていない）。
- `validate_all.py`（core）: PASS=1228 FAIL=0 SKIP=0（実行した、手元、約 10 分）。1 回目は 3 件が落ちた（`test_ch06_package_structure` の古い言い方を守る試験 1 件と、03・06 章の「説明用」の目印を外した直しによる `test_book_excerpts` 2 件）。目印を戻し、06 章の試験を事実に合わせて直したあとの再実行で通った。
- `check_docs.py`: 文書 751 件、相対リンク 1886 件中の切れ 0 件。`validate_repository.py`: 0 error。`build_figures.py --check`: 46 モジュール、491 ファイル、差 0、エラー 0。`build_slides.py`: 36 章 489 枚。`build_catalog.py build`: `catalog/` に差なし。
- site: `ASTRO_TELEMETRY_DISABLED=1` で `npm ci` と `npm run build`（164 ページ）、`tests/test_site_build.py` 15 件 OK。
- ステージした差分の漏洩検査: 0 件（`git log main..HEAD --format=%ae` は noreply のみ）。
- CI の run ID（マージ後）: S190 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 判断待ち: 16 章・`doc/reports/STATUS.md:16`・`src/Modelica/external/README.md:30` の「12 s（compile 3.4 s、積分 0.12 s）」は run 42466555449 のログ（real 16.301 s、timeCompile 7.62 s、timeSimulation 0.153 s）に無い（既定は直さない）。16 章の「残りの 8.48 s の内訳」はログから確かめられない（【未確認】のまま）。
- 22・29 章のノート（`src/marimo/ch22_fmu_io.py`、`ch29_register_encoding.py`）の「手元での FMPy の実行は未実行」は「この章では」の意味なので直さない。
- 台帳は区分の語を正規表現で拾った 388 行。語を使わない言い回しは入っていない。
- CI が回さない試験は見つからなかった（章が「CI で実行」と書く試験は、すべて ci.yml の step から呼ばれる）。
