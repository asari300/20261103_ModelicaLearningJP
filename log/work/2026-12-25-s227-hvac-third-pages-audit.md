# S227 `hvac-third-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s227-hvac-third-pages-audit` |
| worktree | `.git-worktree/s227-hvac-third-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S227-hvac-third-pages-audit/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md` |

## 依頼

S222・S223 が書いた hvac の第 3 バッチ 5 ページ（L1-7・L1-8・L2-14・L2-15・L2-16）と演習 15 問を、書き手ではない独立の監査役として読み直す。再現できた誤りは、先に失敗する試験で守ってから最小の変更で直す。

## 決めたこと

- 指摘は書き手のコードを使わない再計算で再現できたものだけ直す。再現できなかったものは 0 件。
- 表の数字は変えず、条件・範囲・理由を足した。数字そのものが違ったのは L2-14 の `b` の当てはめの 2 つ（0.32 → 0.34、0.21 → 0.25）。
- `solar.py`・`vent.py` の関数と `data/hvac-{solar,vent}/` の記録は変えていない。図の生成側 `fig_hvac_solar.py` に `cross_all`・`b_fit_85`・`err_b85` を足し、`iam_fit` を 0.1° 刻みにした。
- L2-15 は字数が 4000 に近いので、同じページに残る重複 5 か所だけを削った（3947 → 3997）。
- omc は使っていない（5 ページとも標準ライブラリの Python）。
- 既定で進めて判断を貯めた件は解説書の「次回」に 4 件。

## やったこと

- `doc/audit/2026-12-25-hvac-third-pages.md`: 報告（確認 15 件、出典 21 件、字数、担当外）。
- `tests/test_hvac_bodies_h3.py`（核の群、試験 26 件）と `data/hvac-bodies-audit-2026-12-h3/`。先に 21 件の失敗を確かめ、直して 0 件にした。
- 本文の修正: L1-7・L1-8・L2-14・L2-15・L2-16、`exercises/solar.md`・`exercises/vent.md`、`index.md`、`glossary.md`。図の生成側: `fig_hvac_solar.py`。`tests/test_hvac_solar.py` は答 L1-7-3 の再計算に 2 値を足した。
- yomiyasu の記録、セッション文書、索引（`doc/sessions/README.md`）、計画（`doc/plan/rebuild.md`）の各 1 行。

## 検証

- 検査の結果は締めの検査のあとに書く（下の「締めの検査」）。

## 残したこと

- P18「有」は 2 室だけ。3 室以上・ゾーンの分割は扱わない。
- 「L2-4（準備中）」「L3-6（準備中）」は、ページが書かれたらリンクに直す。
- 法の本文（建築物衛生法第四条）は読んでいない【未確認】。
- CI の run ID: 親が記入
