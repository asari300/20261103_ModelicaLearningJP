# S109 `chapter-source-status`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s109-chapter-source-status` |
| worktree | `.git-worktree/s109-chapter-source-status` |
| Phase | 本編 第 4 波（所有者の判断の反映） |
| セッション文書 | `doc/sessions/S109-chapter-source-status/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

S106 が `book/references.md` の全 193 項に付けた取得状態の区分と、各章の「制約と出典」の記述を食い違わないようにそろえる。主軸の章（05・08・09・10・28・33・36）が引く `要旨` 17 件と `未取得` 4 件を配布元から取り直し、読めるものは本文まで読む。2・7・12・13 章は S107・S108 の持ち分なので触らない。

## 決めたこと

- 取得した本文に、章がその出典で引く主張が実際にあるときだけ区分を上げる。無い・言い方が違う主張は、区分を上げず、本文も直さず、報告に回す（既定）。
- HTML の全文を読んだものは `本文`。式が画像（[41]）・PDF の文字の抽出だけで図表を見ていないもの（PDF 2 件）・概要とリリースノートだけを読んだもの（[53]）は `一部`。
- [51]（5・8 章の「式と方程式の定義」）は、区分・URL・番号に触らない。定義は同じ版の第 8 章のページ（[181] の URL）にあると確かめ、報告だけにした（既定）。
- 試験は、`s109_fetch` を `s106_fetch` と同じ形で要求する。「記録が弱いのに `本文`」の検査は、`s109_fetch` のある項だけ除いた（緩めてはいない。取得の記録があるときだけ）。
- 字数は編集した章すべてで増やさない（確認日の「UTC」を落とす、語を短くする）。

## やったこと

- 章 13 本の「制約と出典」: 21 章（[130]〜[134]）、09 章（[53]〜[56]）、11 章（[1]・[85]）、14 章（[57]〜[59]）、03・04・06・10 章（[51] の状態）、05・08 章（[44]〜[51]ほか）、28 章（[38]〜[40]、PDF）、33 章（[41]〜[43]、PDF）、36 章（[1]・[9]・[15]）。主張・数値・出典の番号は変えていない。
- `book/references.md`: 20 項の〔区分、確認日；注〕と件数の表。
- `doc/research/sources-book.json`: 取得した項に `s109_fetch`・`read_level`・`checked_on`・`checks` の追記。
- `tests/test_references_status.py`: `s109_fetch` の検査。
- `doc/research/source-status-2026-12-03.md` に 7 節（S109 の追記）。`doc/sessions/S109-chapter-source-status/`、`doc/sessions/README.md`・`doc/plan/rebuild.md` に各 1 行。`slides/chapters/` は `build_slides.py` の再生成（13 章分）。

## 検証

- 外部への取得: 24 件（上限 30）。`curl`（User-Agent は `curl/8.5.0`）、同じサイトへは 2 秒あけた。PDF の文字は既存の `mutool draw -F txt`。403 は [54] の 1 件（深追いせず）。
- 区分の件数（全体）: 本文 92・一部 10・要旨 86・未取得 1・不明 4（合計 193）。主軸の章が引く 23 件: 本文 17・一部 4・要旨 1・未取得 1。
- 章の記述と一覧の区分の突き合わせ（スクラッチのスクリプト、2・7・12・13 章を除く 32 章の `- [n]` の行）: 食い違い 0 件（直した後）。
- 字数（`inventory.py`）: 全体 164181 → 164099。増えた章は無い。
- `tests.test_references_status`: 7 件 OK。
- `scripts/build_slides.py`: 36 章 / 486 枚（前と同じ）。
- `scripts/validate_repository.py`: 0 errors。`check_docs.py`: 切れ 0 件。`scripts/build_figures.py --check`: 差 0・エラー 0。
- `scripts/validate_all.py`: `CORE: PASS=276 FAIL=0 SKIP=0 EXPECTED_FAIL=0`、終了コード 0。
- 回していない: `mise run check` の全体、任意群（FMI・SSP・protocols・lang・browser）。図解 3 枚の `.src.html` の作り直し（`mise run explainers:build`、未実行）。
- CI の結果: S109 自身の CI は、マージ後に親が確かめる

## 残したこと

- 判断待ちは `doc/sessions/S109-chapter-source-status/解説書.md` の「次回」。
- 図解 3 枚（`ch05-euler-stability`・`ch08-spring-heat-balance`・`ch33-identification`）の「要約モデル経由」の行は、章と食い違ったまま。
