# S224 `hvac-second-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s224-hvac-second-pages-audit` |
| worktree | `.git-worktree/s224-hvac-second-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S224-hvac-second-pages-audit/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が記入） |

## 依頼

S220・S221 が書いた hvac の第 2 バッチ 6 ページ（L1-6・L2-12・L2-13・L1-5・L2-8・L3-4）と演習 18 問を、書き手ではない独立の監査役として読み直す。再現できた誤りは、先に失敗する試験で守ってから最小の変更で直す。持ち越しの L2-3「全速 2 台 3468 W」も確かめる。

## 決めたこと

- 指摘は再計算で再現できたものだけ直す。再現できなかったもの、または数え方の問題（L2-13 の「2 つの極限」）は報告の「直さなかったもの」に残す。
- L2-12 の遅れは位相を長い周期からつないだ値に直し、`src/Python/hvac/envelope.py` に `lag_hours_continued` を足した（既存の関数は変えていない）。位置の図の周期の範囲は 0.7〜220 h にした。
- L3-4 は字数が 4000 に近いので、同じページに残る重複 3 文だけを削った（3984 → 4000 → 3999）。
- `refcycle.py` の関数と `data/hvac-refcycle-omc/` の列・値は変えていない。変えたのは `data/hvac-refcycle/search.csv` の第 1 列のラベル 4 つだけ（「4 群の格子」→「5 × 5 の格子」ほか。本文の表と同じ文字列）。
- 手元の omc は 1.28.0-dev.beta.2。1.27.2 の挙動とは書かない。
- 既定で進めて判断を貯めた件は解説書の「次回」に 5 件。

## やったこと

- `doc/audit/2026-12-25-hvac-second-pages.md`: 報告（誤り 16 件、再実行した omc、出典 18 件、字数、担当外）。
- `tests/test_hvac_bodies_h2.py`（核の群、試験 21 件）と `data/hvac-bodies-audit-2026-12-h2/`（CSV 2 本、`Probe2.mo`、`provenance.json`）。先に 15 件の失敗を確かめ、本文を直して 0 件にした。
- 本文の修正: L1-5・L2-8・L2-12・L2-13・L3-4・L2-3（表の見出しだけ）、`exercises/envelope.md`、`index.md`、`glossary.md`、`references.md`。図と記録: `fig_hvac_envelope.py`・`fig_hvac_refcycle.py` と `data/hvac-envelope/l212_*`・`data/hvac-refcycle/search.csv`。
- yomiyasu の記録 `doc/yomiyasu/2026-12-25-S224-hvac-second-pages-audit.md`、セッション文書、索引（`doc/sessions/README.md`）、計画（`doc/plan/rebuild.md`）の各 1 行。

## 検証

- 実行した（手元 Python）: `tests.test_hvac_bodies_h2` 21 件 OK（直す前は 21 件中 15 件が失敗）。
- 実行した（手元 Python）: `test_hvac_bodies_h2`・`test_hvac_refcycle`・`test_hvac_pumpfan`・`test_hvac_envelope`・`test_deep_dive_shape`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status`・`test_omc_version_drift` 計 160 件（直した最後の版の再実行は下の core に含む）。
- 実行した（手元 omc 1.28.0-dev.beta.2、1 つずつ）: 私の探り `Probe2.mo`（`isentropicEnthalpy` と `dtofpsOnePhase` の直接呼び出し、許容 7 通り、蒸発 0.5 K 刻み 71 点、凝縮 1 K 刻み 46 点）、書き手の `refresh_hvac_refcycle.py`（`data/hvac-refcycle-omc/` の差分 0）。omc 1.27.2 は未実行。
- 出典 18 件を `curl -sL` で取り直した。[996] は doi.org が 403（bot 検査）で、回避せず未確認のまま。
- `check_docs.py`: 文書 902 件・相対リンク 2024 件・切れ 0 件、全デッキ OK。`validate_repository.py`: 0 件のエラー。`build_figures.py --check`: 51 モジュール・568 ファイル・差 0・エラー 0。`build_slides.py`: 36 章・489 スライド、差なし。
- core の全群（`validate_all.py`、main d16deee0 取り込み後の本文・試験で 1 回）: 1957 件、PASS 1957・FAIL 0・SKIP 0（755 秒）。
- サイト（`npm ci` と `npm run build` 188 ページ、`tests/test_site_build.py` 16 件）: OK。
- CI の run ID: S224 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- セッション記録の `--check`: 親が記入
- ステージした差分の漏洩検査: 追加行 923 行で、ログイン名・メール・トークン・`/home/`・ホスト名・課金・支払・支出上限・payment・spending limit・billing は 0 件。`git log main..HEAD --format=%ae` は noreply だけ。

## 残したこと

- omc 1.27.2 での `isentropicEnthalpy` の帯と許容の実験の再実行は未実行。
- L2-13 の「MSL は 2 つの極限」は数え方（MSL は 3 つ）で、直していない。
- [996] の本文は 403 で未取得。
- `index.md` の「39 ページすべてが準備中」の古い文は範囲外で、直していない。
- S220 のセッション文書の 42 %（正しくは 44 %）は当時の記録として残した。
