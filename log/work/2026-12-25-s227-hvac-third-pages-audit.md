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

- 実行した（手元 Python）: `tests.test_hvac_bodies_h3` 26 件 OK（直す前は 26 件中 21 件が失敗）。同時に `test_hvac_solar`・`test_hvac_vent`・`test_hvac_heatpump`・`test_hvac_loads`・`test_deep_dive_shape`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status`・`test_omc_version_drift`・`test_hvac_bodies_h2` を回して全部 OK（最後の取り込み後は 187 件 OK）。
- 実行した（手元 Python）: 出典 21 件を `curl -sL` で 1 件 1 回取り直した（全部 HTTP 200）。omc は使っていない。
- core の全群（`validate_all.py`）: 2 回目の取り込み（main 0d425e3）後の本文・試験で 1 回、2074 件、PASS 2074・FAIL 0・SKIP 0（1532 秒。ほかの作業でマシンが混んでいた）。最後の取り込み（main c02c5ae、S228 の `loads.py` と `data/hvac-loads/`）のあとは全群を回しておらず、関連の試験 187 件と `build_figures.py --check` だけ。`fig_hvac_loads.py` で記録を作り直しても git の差分は 0。
- `build_figures.py --check`: 55 モジュール・626 ファイル・差 0・エラー 0（c02c5ae を取り込む前の版）。`fig_hvac_loads.py` の作り直しは差 0。
- `check_docs.py`: 文書 924 件・相対リンク 2046 件・切れ 0 件。`validate_repository.py`: 0 件のエラー。`build_slides.py`: 36 章・489 スライド、差なし。`build_catalog.py build`: 差なし。
- サイト（`npm ci` と `npm run build` 202 ページ、`tests/test_site_build.py` 16 件）: OK。
- ステージした差分の漏洩検査: 追加行 949 行で、ログイン名・ホスト名・メール・トークン・`/home/`・課金・支払・支出上限・payment・spending limit・billing は 0 件。`git log main..HEAD --format=%ae` は noreply だけ。
- セッション記録の `--check`: `log/sessions/` は触っていない（親が行う）。

## 残したこと

- P18「有」は 2 室だけ。3 室以上・ゾーンの分割は扱わない。
- 「L2-4（準備中）」「L3-6（準備中）」は、ページが書かれたらリンクに直す。
- 法の本文（建築物衛生法第四条）は読んでいない【未確認】。
- CI の run ID: 親が記入
- 親の確認（2026-12-25、統合の前）: 直した文の新しい記述を抜き取りで検算した（那覇の南中 29.3 − 16.45 = 12.8 分、雲の係数 0.15 の 0.0225 倍と 2.7 倍、`b` = 0.114 の修正が 0 になる 84.1°、中性面 1.42 m のときの上下 1.23・1.37 Pa、用語集の時定数の上下の限り（Rayleigh 商から成り立つ）。食い違いは無し）。`index.md` の削った行は、リンクつきの同じ行が 26 行に残る。L2-15 で削った文は、表の行と「誤り」の項に残る。core の全体は、S228 の取り込みの後は手元で回していない（CI の core ジョブで確かめる）。
