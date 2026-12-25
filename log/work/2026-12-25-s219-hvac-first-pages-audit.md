# S219 `hvac-first-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s219-hvac-first-pages-audit` |
| worktree | `.git-worktree/s219-hvac-first-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S219-hvac-first-pages-audit/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が記入） |
- 親が直した（2026-12-25、統合の前）: L2-2 の監査の直しに 2 点。(1) 「（この範囲では ε はむしろ下がり、75 % で 0.547）」は、75 % が「76.9 % を超える範囲」の外で、0.547 は UA が流量に従う場合の値（UA 一定は 0.573。`data/hvac-hx/l22_part_load.csv`）なので、「（ε はむしろ下がり、従う場合は 75 % で 0.547）」にした。(2) 式の段落と ε の表の間の空行が消えていたので戻した。関連の試験 174 件（`test_hvac_*` 127、`test_deep_dive_shape` 16、`test_curriculum_gaps` 21、`test_entry_docs_counts` 3、`test_references_status` 7）と `build_figures.py --check`（差 0）は OK。core の全体は main の取り込みのあと手元では未実行（CPU）で、CI の core ジョブで確かめる。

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
- core の全群（`validate_all.py`、main 36f8e7d 上の本文・試験で 1 回）: 1852 件、PASS 1851・FAIL 1・SKIP 0（2492 秒）。FAIL は `test_hvac_psychro_exercises` の L2-1-2 の答に私が書いた出典番号 941 と範囲の数字（解答の数字は計算で確かめる規則）。答から数字を外し、L3-1-3 の答の 32.2 と MSL の比熱は同じ試験が再計算する値に足して直した（試験は強めただけ）。
- main a7a4a2d（S220）を取り込んだあとは core の全体を回し直していない（未実行（CPU）。機械の idle が長く 40% 未満。親が CI で確かめる）。代わりに、関連の 190 件（`test_hvac_*`・`test_deep_dive_shape`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status`・`test_omc_version_drift`）が OK。
- `validate_repository.py`: 0 件のエラー。`check_docs.py`: 文書 890 件・相対リンク 2012 件・切れ 0 件。`build_figures.py --check`（main 取り込み後）: 50 モジュール・554 ファイル・差 0・エラー 0。サイト（`npm run build` 181 ページ、`tests/test_site_build.py` 16 件）OK。handoff の manifest は最後のコミットで作り直し、verify を通した。
- CI の run ID: S219 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- セッション記録の `--check`: 親が記入
- ステージした差分の漏洩検査: 追加行に個人の識別子・認証情報・絶対パス・支払いに関する語は 0 件。`git log main..HEAD --format=%ae` は noreply だけ。

## 残したこと

- omc 1.27.2 での再実行は未実行。
- 09 章 87 行の「約 1.95」（局所は 1.939）は 09 章が範囲外のため直していない。
- L2-3 の「全速 2 台 3468 W」は監査側で再現できていない（書き手の試験が守る値）。
