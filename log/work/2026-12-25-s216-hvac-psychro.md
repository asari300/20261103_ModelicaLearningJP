# S216 `hvac-psychro`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s216-hvac-psychro` |
| worktree | `.git-worktree/s216-hvac-psychro` |
| Phase | 本編の掘り下げ資料（第 3 の系列「熱流体・設備の物理」の最初の持ち分） |
| セッション文書 | `doc/sessions/S216-hvac-psychro/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

S215 の骨格の持ち分 (a) psychro（湿り空気）の 4 ページ（L1-1・L1-2・L2-1・L3-1）を書く。実験（標準ライブラリの Python、L3-1 は手元の omc）、図 1〜2 枚、「よくある誤り」2〜3 件、演習、出典 [937]〜[954] の範囲、地図の行 L18・P01・P02 を「有」に。熱交換器（S217）とポンプ・ファン（S218）は別の worktree。

## 決めたこと

- 飽和水蒸気圧の基準は MSL `MoistAir` の式（Saul と Wagner、0 ℃ 未満は氷）。L3-1 の omc との照合を同じ式で行うため。基準の式の精度は論文を読んでいないので【未確認】と書いた。
- 湿球温度は断熱飽和の式を二分法で解く。Stull の陽な近似式は、出典（AMS）が 403 で取れず、思い出した係数は最大 3.7 K ずれたので載せなかった（出典 [942] は未取得で、本文に引いていない）。
- 冷却コイルは「入口と装置露点を結ぶ直線」の簡単なモデル（接触係数 0.8〜0.9）。入口が湿っていると直線が飽和線の外に出る（32 ℃・80 % で 105.0 %）ので、範囲を本文に書いた。
- 36 章の一室に潜熱を足す例は、外気 32 ℃・60 %、換気 0.05 kg/s、人 2 人 × 潜熱 50 W。外気 60 % で顕熱 4312 W・潜熱 1061 W・SHR 0.803。外気 30 % では潜熱が負、80 % では室内が 117 %（式の範囲の外）になるので、載せるときに条件を書いた。
- omc の結果は `data/hvac-psychro-omc/` に CSV と `provenance.json`（手元 v1.28.0-dev.beta.2、MSL 4.1.0）で置き、図のモジュールは読むだけ。1.27.2 では未実行と各所に書いた。
- 演習は 12 問。解答の試験は持ち分の試験と分けて `tests/test_hvac_psychro_exercises.py` にした（S215 の 5.1 は試験 1 本の想定。`validation_groups.json` に 2 行足した）。

## やったこと

- 実験 `src/Python/hvac/psychro.py`（標準ライブラリだけ）、図と記録の生成 `src/Python/figures/fig_hvac_psychro.py`（4 図、14 の CSV と README、`CLAIMS`）、omc の入力 `src/Modelica/hvac-experiments/psychro/PsychroProbe.mo` と実行の手順 `refresh_psychro_omc.py`、記録 `data/hvac-psychro/`・`data/hvac-psychro-omc/`。
- ページ 4 枚（`book/deep-dive/hvac/l1-1-psychrometrics.md`・`l1-2-air-processes.md`・`l2-1-moist-air-formulas.md`・`l3-1-moistair-media.md`）と演習 `exercises/psychro.md`。入口の 4 行を「あり」に、「知りたいことから降りる」の 2 行をリンクに、「動かして学ぶ・確かめる問い」に表を足した。
- 出典 [937]〜[941]（`book/references.md`、`doc/research/sources-book.json`）、用語集の 5 項、`coverage.csv` の L18・P01・P02。
- 試験 `tests/test_hvac_psychro.py`（23 件）、`tests/test_hvac_psychro_exercises.py`（5 件）、`tests/validation_groups.json` に 2 行。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md` に各 1 行、yomiyasu の記録 `doc/yomiyasu/2026-12-25-S216-hvac-psychro.md` と索引 1 行。

## 検証

- 地の文の字数（`prose_chars`）: L1-1 2758、L1-2 3051、L2-1 2734、L3-1 3661（範囲 2500〜4000、試験が落とす外側は 2000〜4500）。図は 4 枚、いずれも 40 KB 以下（5984〜8522 バイト）。
- 試験（手元、実行した。main の S217 を取り込んだあと）: `test_hvac_psychro` 23 件、`test_hvac_psychro_exercises` 5 件、`test_hvac_hx`、`test_deep_dive_shape`、`test_curriculum_gaps`、`test_entry_docs_counts`、`test_references_status`、`test_ch07_msl_usage` を合わせて 107 件 OK。
- 演習: 12 問、解答の数字は試験が計算し直す。解答に書かれた有効な数字（小数点・指数を含むか 10 以上の整数。問題文で与えた数を除く）はすべて一致（照合した数字の個数は試験が 40 超を要求）。
- `build_figures.py --check`: 48 モジュール・527 ファイル・差 0・エラー 0。`validate_repository.py`: 0 エラー。`check_docs.py`: スライド OK（S216 を含む）、リンク 文書 877 件・相対リンク 2000 件・切れ 0 件。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci --prefix site --ignore-scripts` → `npm run build --prefix site` → `tests/test_site_build.py`）: 173 ページをビルド、16 件 OK。
- omc（手元、実行した）: v1.28.0-dev.beta.2+cmake、MSL 4.1.0、モデル 5 つ（`SweepT`・`SweepPhi`・`SweepP`・`BasePoint`・`WrongX`）、約 18 秒、警告 0 件。**1.27.2 では未実行**。Python と omc は、飽和水蒸気圧・`X`・`x`・相対湿度・密度・飽和 `x`・露点が相対 1e-11 以下（露点は 5e-10 K 以内）で一致。エンタルピー（乾き空気 1 kg あたり）だけ最大 56.7 J/kg（0.052 %、42 ℃）。差は「乾き空気の項 + 水蒸気の項」に 1e-3 J/kg 以内で分解でき、乾き空気の比熱（MSL の約 1004.3 と Python の 1006）が主。MSL の多項式の係数は読んでいない（【未確認】）。
- core 全体: 下の「core」の欄（PASS=1801 FAIL=0）。
- 取得: 出典 5 件（[937] は本文、[938]〜[941] は一部）を `curl -sL` で 1 URL 1 回。AMS の Stull（[942]）は 403 で未取得、MSL の Examples の URL は 404 で使っていない。
- yomiyasu（3.4.1）: L1-1・L2-1・L3-1 に各 1 回 run と verify。run は `20261225T010322Z-beba16d9`・`20261225T010324Z-0243db2d`・`20261225T010327Z-57f96e33`、すべて `meaning_risk=0`、verify 合致。読点 8 件と文末 1 か所だけ直した。「版」を「バージョン」に替えていない。
- 漏洩検査（`git diff main` の追加行）: ログイン名・メール・トークン・`/home/`・課金・支払・支出上限・payment・spending limit・billing に当たり 0 件。`git log main..HEAD --format=%ae` は noreply のみ。
- CI: S216 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## core

- core 全体（`scripts/validate_all.py`、main の 55b576c（S217 を含む）を `git merge main` で取り込んだあと、手元、実行した）: **PASS=1801 FAIL=0 SKIP=0**（1801 件、717 秒）。ほかの実行は見えなかった。
- `test_ch07_msl_usage`（`src/Modelica/` の `.mo` に `Modelica.` と書けるのは `package.mo` だけ）は、S217 の直し（`hvac-experiments/` の下を除く）で通る。取り込む前は、自分の `PsychroProbe.mo` が当たる 1 件だけが落ちていた（PASS=1779 FAIL=1。想定どおり）。
- 親の決まり（モデルは `.mo` のまま置く）に反して、一度モデルを Python の文字列へ移した。`git revert` で戻した。
- 引用の検出（`test_deep_dive_shape`）は `[937][938]` の 2 つ目を数えない。4 ページに続けて書いた引用は無い（`[937]、[938]` の形）。
- 取り込みで衝突した 9 ファイル（`book/references.md`・`book/glossary.md`・`book/deep-dive/hvac/index.md`・`doc/research/sources-book.json`・`coverage.csv`・`doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md`・`handoff/manifest.json`）は、両方残して解いた。参照の件数の表は 本文 349・一部 42・合計 599（番号のある出典 597 件）に直した。`sources-book.json` は main を土台に [937]〜[941] を足して、JSON として読めることを確かめた。マーカーは 0 件。

## 残したこと

- 所有者の判断待ち（解説書の 6 節。既定つき）: 冷却コイルの直線モデル、外気 80 % の例、エンタルピーの差の原因の係数読み、L2-1 の影響の理由。
- CI の 1.27.2 で omc の記録を回し直す（足していない）。ノート `dd_hvac_psychro.py` は書いていない。
- 拒否された呼び出し 0 件。作業の途中で、空の `chars.py` を bash のヒアドキュメントで作ってしまった（Python を標準入力で渡したのではない）。のちに `Write` で作り直した。
- 作業の途中で S215 の解説書の 5 節と違う点が 4 つあった（試験 2 本、入口の前置き 1 文の書き換え、出典 5 個だけ使用、coverage の錨の語）。解説書 S216 の 5 節に書いた。
