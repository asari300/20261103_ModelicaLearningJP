# S186 `chapter-exercises-audit-a`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s186-chapter-exercises-audit-a` |
| worktree | `.git-worktree/s186-chapter-exercises-audit-a` |
| Phase | 本編の演習の独立監査 |
| セッション文書 | `doc/sessions/S186-chapter-exercises-audit-a/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

章 01〜12 の演習（`book/exercises/01.md`〜`10.md`、`11-buildings.md`、`12-ibpsa.md`）77 問を、書き手とは別の読み手として解答を見る前に解き直す。誤りは再現してから最小限に直し、試験と監査報告を残す。章の本文・他章の演習・`src/` は触らない。

## 決めたこと

- 読んで論証しただけの指摘（03 問 5 の単位、ヒントが答に近い 2 問）は直さず「未再現」「判断待ち」にした。
- 11・12 章は、手元のライブラリ（Buildings 12.1.2、IBPSA 3.0.0、AixLib 3.0.1）が CI の固定と違うので、SimpleHouse は再実行せず CI のログ（run 48304977822）と突き合わせた。
- 章の本文の誤りは直さず報告した。ユーザーと決めたことは無い（既定で進めた）。

## やったこと

- 演習: 01・05・07・08・09・10・11-buildings・12-ibpsa の答・問・ヒントを直した（確認済み 16 件）。
- 新規: `tests/test_chapter_exercises_a.py`、`doc/audit/2026-12-23-chapter-exercises-a.md`、`doc/sessions/S186-chapter-exercises-audit-a/`、`doc/yomiyasu/2026-12-23-S186-chapter-exercises-a.md`。
- 登録・索引: `tests/validation_groups.json`、`doc/sessions/README.md`、`doc/plan/rebuild.md`、`doc/yomiyasu/README.md`。

## 検証

- `tests/test_chapter_exercises_a.py`（実行した、手元）: 4 件 OK、約 0.3 秒、SKIP 0。77 解答、数字 162 個を 198 個の計算値と照合、FACT 7 件。直す前の演習（main の 8 ファイル）に当てると 09 問 2・3・5、05 問 6、08 問 6、10 発展、11 発展の照合が落ちる（`--dump` で確認）。
- core 全体 `scripts/validate_all.py`（実行した、手元）: PASS=1168 FAIL=0 SKIP=0（約 10 分）。
- `check_docs.py`: 文書 732 件、相対リンク 1867 件中の切れ 0 件。`validate_repository.py`: 0 validation error(s)。`build_figures.py --check`: 46 モジュール、491 ファイル、差分 0、誤り 0。`build_slides.py`: 36 章、489 スライド、`slides/` の差分なし。`build_catalog.py build`: `catalog/` の差分なし。
- `site:check` と同じ中身（実行した、手元。`npm ci --prefix site` と `npm run build --prefix site` のあと `tests/test_site_build.py`）: 164 ページ、15 件 OK。
- omc 1.27.2（実行した、手元）: 03 問 2・4・5、04 問 3、07 問 6、09（元・両端入れ替え・100 Pa の 3 通り）。11・12 章の SimpleHouse と `PlugFlowPipe` は未実行（手元の Buildings 12.1.2・IBPSA 3.0.0・AixLib 3.0.1 は CI の固定と違う。CI のログの値と突き合わせた）。
- 未実行: 他の CI のジョブ、FMPy・Rumoca・OpenFOAM・preCICE（この範囲に無い）。
- 差分の漏洩検査と manifest の `verify`: 最後のコミットで実施（結果は最終報告に書く）。

## 残したこと

- 章の本文の誤り 3 件（08 章の【未確認】、09 章 87 行の 1.75 乗の文、11 章の表の見出し）。
- 11・12 章の SimpleHouse と `PlugFlowPipe` は未実行。
- CI の run ID: S186 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
