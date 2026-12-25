# S234 `hvac-fifth-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s234-hvac-fifth-pages-audit` |
| worktree | `.git-worktree/s234-hvac-fifth-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S234-hvac-fifth-pages-audit/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が記入） |
- 親の確認（2026-12-25、統合の前）: 直した文の新しい数字を抜き取りで検算した（同時使用率 9841 ÷ 11213 = 0.878 と逆数 1.14、不足 5〜9 時間 ÷ 3650 時間 = 0.14〜0.25 %、8760 時間の 1 % = 88 時間、定格 19.7 kW × 0.37 = 7.3 kW。食い違いは無し）。担当の外の L2-13 の言い直し（字数のため）は差分を読み、`T_m` が 17 行で定義済みであること、固定値 3 の単位が 8・56 行に残ることを確かめた。

## 依頼

S228・S231 が書いた hvac の第 5 バッチ 4 ページ（L1-9・L2-17・L2-18・L3-12）と演習 12 問を、書き手ではない独立の監査役として読み直す。再現できた誤りは、先に失敗する試験で守ってから最小の変更で直す。古い「準備中」の行、ブランチの URL で引いた出典 5 件、拡張アメダスの【未確認】も直す。有料の規格と国内の算定プログラムの式・係数は読まず・写さず・実装しない。

## 決めたこと

- 指摘は再計算か e-Gov の応答で再現できたものだけ直す。再現しなかったもの（L1-6 の膜抵抗 0.13、L2-18 の「1.5e-6」の範囲、`Fanger` の「式は読まず」）は報告に残す。
- 手順は守った（直す前の複製を保存、試験を足して失敗を確かめ、試験だけをコミット、そのあとで本文を直した）。逸脱はない。
- 本文の行数は変えなかった（`coverage.csv` が行番号を引く）。例外は L1-8 の出典に [1080] を 1 行足したこと（形の試験が本文の引用と出典の一致を求める。その行を引く記録はない）。
- 走査の方位の範囲を -165〜180° にした（`fig_hvac_loads.py`、`tests/test_hvac_loads.py`）。-180° と 180° は同じ北向き。図・CSV は変わらない。S228 の記録は当時のまま残した。
- L2-2・L2-13 は字数が 4000 に近いので、補足の括弧と単位を削って収めた（報告に開示）。
- omc は動かしていない。
- 判断の待ちは解説書の「次回」に 4 件。

## やったこと

- `doc/audit/2026-12-25-hvac-fifth-pages.md`: 報告（確認済みの指摘 23 件、確かめて誤りが無かったもの、出典の確認、字数）。
- `tests/test_hvac_bodies_h5.py`（核の群、`test_hvac_bodies_h4.py` の次、34 件）と `data/hvac-bodies-audit-2026-12-h5/`（CSV 9 本、`build_h5_records.py`、`check_law_excerpt.py`、`provenance.json`、`before_run.txt`）。
- 本文の修正: L1-9・L2-17・L2-18・L3-12、`exercises/loads.md`・`exercises/comfort.md`、`book/glossary.md`、`data/curriculum-gaps-2026-12/coverage.csv`（P17・V11 の「深さ」）、L1-8（拡張アメダス）、「準備中」の行（L1-5・L2-8・L2-2・L2-3・L1-2・L3-1・L1-6・L2-13）、`book/references.md` と `doc/research/sources-book.json`（[1051]〜[1055] をタグ v26.2.0 に、[1080] の確認）。
- yomiyasu の記録 `doc/yomiyasu/2026-12-25-S234-hvac-fifth-pages-audit.md`（短い主題の読点 3 か所）、セッション文書、索引（`doc/sessions/README.md`）、計画（`doc/plan/rebuild.md`）、yomiyasu の索引の各 1 行。

## 検証

- 実行した（手元 Python）: `tests.test_hvac_bodies_h5` 34 件 OK（約 2 秒）。直す前の複製（`H5_BEFORE_DIR`）では 34 件中 25 件が失敗（`before_run.txt`）。本文を直す前の現状では 26 件が失敗していた。
- 実行した（手元 Python）: `test_hvac_loads`・`test_hvac_comfort`・`test_deep_dive_shape`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status`・`test_omc_version_drift` は OK（main の S230・S232 を取り込んだあとでも `test_hvac_bodies_h5`・`test_deep_dive_shape`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status`・`test_omc_version_drift` の 97 件 OK）。
- 実行した（手元、e-Gov の応答）: 法令の言い換え 8 文を一字一句で照合（`law_check.csv`）。法は `427AC0000000053_20260731_508AC0000000075`、省令は `428M60000C00001_20260401_506M60000C00002`。
- 出典: [1051]〜[1056]・[1075]〜[1085] を `curl -sL` で 1 URL 1 回取得して確かめた。[1077] は HTTP 403 で未取得（回避していない）。[989]・[1017] は対象外で再取得していない。
- core の全群（`validate_all.py`、main 3348644 を取り込んだ最終版で 1 回）: 2246 件、PASS 2246・FAIL 0・SKIP 0（1077 秒）。1 回目の実行は 2246 件で 1 件失敗（S227 の `tests/test_hvac_bodies_h3.py` が L1-8 の旧い文言「有償かどうかは【未確認】」を固定していた。新しい文言に直した。有料のデータという主張が無いことの検査はそのまま）
- `check_docs.py`: 文書 950 件・相対リンク 2075 件・切れ 0 件、全デッキ OK（最後の再実行は 最終版で OK）。`validate_repository.py`: 0 件のエラー。`build_figures.py --check`: 58 モジュール・658 ファイル・差 0・エラー 0。`build_slides.py`・`build_catalog.py build`: 差 0。
- サイト（`site:check`）: `npm ci` と `npm run build`（211 ページ）のあと `tests/test_site_build.py` 16 件 OK
- CI の run ID: S234 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- セッション記録の `--check`: 親が記入
- ステージした差分の漏洩検査: 追加行について、ログイン名・メール・トークン・`/home/`・ホスト名・課金・支払・支出上限・payment・spending limit・billing は 0 件。`git log main..HEAD --format=%ae` は noreply だけ（マニフェストを作り直した後の最終の差分でも再確認する）

## 残したこと

- coverage の V11 を「浅」にするかは判断待ち。
- L1-6 の膜抵抗 0.13 と [1082] の 1/0.11 の違いを注にするかは判断待ち。
- `law_excerpt.txt` の第 3 部（[1017]）と [989]・[1077] は未照合。
- omc の再実行は無い（このセッションは omc を使っていない）。
