# S229 `hvac-fourth-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s229-hvac-fourth-pages-audit` |
| worktree | `.git-worktree/s229-hvac-fourth-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S229-hvac-fourth-pages-audit/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が記入） |

## 依頼

S225・S226 が書いた hvac の第 4 バッチ 5 ページ（L2-9・L2-10・L2-4・L2-5・L3-3）と演習 15 問を、書き手ではない独立の監査役として読み直す。再現できた誤りは、先に失敗する試験で守ってから最小の変更で直す。古い「準備中」の 2 行（L1-4・L3-2）を直し、出典 [1027] をタグに固定する。

## 決めたこと

- 指摘は再計算で再現できたものだけ直す。再現できなかったもの（L3-3 の `saturationPressure` の失敗は本文に無い）は報告に残す。
- 本文の行数は変えず、既存の行の中で直した（`coverage.csv` と `data/omc-version-drift-2026-12/impact.csv` が行番号を引く）。字数は 5 ページとも 4000 以下（L2-4 は 3996）。
- 手順の逸脱: 2 つの「準備中」の行は試験より先に直した。ほかの本文の直しも、試験を書き上げる前に当てた。直す前の本文は複製に保存し、環境変数 `H4_BEFORE_DIR` で複製に対して試験を回し、21 件の失敗を確かめた。
- 図の生成側 `fig_hvac_network.py` の `vs_worst_ideal` を 3 桁から 4 桁にした（本文の「0.005 以内」は最大 0.005127 を丸めた値で、「以内」は偽）。値・CSV は変わらない。
- 手元の omc は 1.28.0-dev.beta.2。1.27.2 の挙動とは書かない。
- coverage の P28 は直さず報告（「浅」にすると `test_curriculum_gaps` と入口の件数に波及する）。
- 判断の待ちは解説書の「次回」に 4 件。

## やったこと

- `doc/audit/2026-12-25-hvac-fourth-pages.md`: 報告（確認済みの指摘 25 件、再実行した omc、出典の確認、字数、担当外）。
- `tests/test_hvac_bodies_h4.py`（核の群、`test_hvac_network.py` の次、23 件）と `data/hvac-bodies-audit-2026-12-h4/`（CSV 9 本、`H4Loops.mo`、`run_h4_omc.py`、`build_h4_records.py`、`provenance.json`）。
- 本文の修正: L2-9・L2-10・L2-4・L2-5・L3-3、`exercises/heatpump.md`・`exercises/network.md`、L1-4・L3-2（「準備中」の行）、`book/references.md` と `doc/research/sources-book.json`（[1027] をタグ v26.2.0 に）、`src/Python/hvac/heatpump.py` の docstring（コメントだけ）。
- yomiyasu の記録 `doc/yomiyasu/2026-12-25-S229-hvac-fourth-pages-audit.md`（1 文）、セッション文書、索引（`doc/sessions/README.md`）、計画（`doc/plan/rebuild.md`）、yomiyasu の索引の各 1 行。

## 検証

__VERIFY__

## 残したこと

- omc 1.27.2 での閉じた回路の 3 つの対照の再実行は未実行。
- coverage の P28 を「浅」にするかは判断待ち。
- 担当外の古い「準備中」8 件（L1-5・L2-8・L2-2・L2-3・L1-2・L3-1・L1-6・L2-13）は直していない（L2-16 の行は取り込んだ main で直っていた）。
- L2-4 のゲインの結果に「（逐次、2 つの小さな輪）」を付ける案は、字数の余裕が 4 字で足していない。
