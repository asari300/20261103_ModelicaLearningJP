# S219 `hvac-first-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s219-hvac-first-pages-audit` |
| worktree | `.git-worktree/s219-hvac-first-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S219-hvac-first-pages-audit/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が記入） |

## 依頼

S216〜S218 が書いた `book/deep-dive/hvac/` の最初の 9 ページと演習 27 問を、書き手ではない独立の監査役として読み直す。再現できた誤りは、先に失敗する試験で守ってから最小の変更で直す。

## 決めたこと

- 指摘は再計算で再現できたものだけ直す。再現できなかったものは報告の「低い指摘」に残す。
- 字数が上限に近い L1-3（3951）と L2-2（3968）は、同じページに残る内容の重複だけを削った。削った文と残る行は報告の表に書いた。
- 手元の omc は 1.28.0-dev.beta.2。1.27.2 の挙動とは書かない。
- 既定で進めて判断を貯めた件は解説書の「次回」に 4 件。

## やったこと

- `doc/audit/2026-12-25-hvac-first-pages.md`: 報告（誤り 18 件、再実行した omc、出典 17 件、字数、担当外）。
- `tests/test_hvac_bodies_h1.py`（核の群、試験 23 件）と `data/hvac-bodies-audit-2026-12/`（CSV 11 本と `provenance.json`）。先に 9 件の失敗を確かめ、本文を直して 0 件にした。
- 本文の修正: L1-2・L1-3・L2-1・L2-2・L2-3・L3-1・L3-2 と `exercises/psychro.md`。
- yomiyasu の記録 `doc/yomiyasu/2026-12-25-S219-hvac-first-pages-audit.md`。
- セッション文書、索引（`doc/sessions/README.md`）、計画（`doc/plan/rebuild.md`）の各 1 行。

## 検証

- 実行した（手元 Python）: `tests.test_hvac_bodies_h1` 23 件 OK（直す前は 23 件中 9 件が失敗）。`test_hvac_*`・`test_deep_dive_shape`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status`・`test_omc_version_drift` 計 142 件のうち、字数の確認 1 件を直して全件 OK。
- 実行した（手元 omc 1.28.0-dev.beta.2、1 つずつ）: `refresh_psychro_omc.py`・`refresh_hvac_hx.py`・`refresh_hvac_pumpfan.py` の 3 つが記録と一致（`messages.txt` の一時ディレクトリ名は元に戻した）。omc 1.27.2 は未実行。
- 出典 17 件は HTTP 200。[959] の記述（#8）と [971] の反対向きの助言（#15）を本文に反映した。
- `check_docs.py`: デッキ 全件 OK / リンク 文書 885 件・相対リンク 2008 件中の切れ 0 件。
- core の全群（`validate_all.py`）・site:check・`validate_repository.py`・`build_figures.py --check`・handoff の結果は締めで追記する。
- CI の run ID: 【親が記入】
- セッション記録の `--check`: 親が記入
- ステージした差分の漏洩検査: 締めで追記する。

## 残したこと

- omc 1.27.2 での再実行は未実行。
- 09 章 87 行の「約 1.95」（局所は 1.939）は 09 章が範囲外のため直していない。
- L2-3 の「全速 2 台 3468 W」は監査側で再現できていない（書き手の試験が守る値）。
