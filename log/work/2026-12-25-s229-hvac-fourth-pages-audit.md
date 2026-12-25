# S229 `hvac-fourth-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s229-hvac-fourth-pages-audit` |
| worktree | `.git-worktree/s229-hvac-fourth-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S229-hvac-fourth-pages-audit/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が記入） |
- 親の確認（2026-12-25、統合の前）: 直した文の新しい記述を抜き取りで検算した（NPSHA の 5.5・10.0・-4.1 m と速度ヘッド 2.6 m、自然循環の 559 Pa、弁権限 0.54・0.22、Hardy Cross の同時の比の積 0.311 × 0.404 と 0.689 × 0.600、ポンプ曲線の源の +21 % と指数 1.90 での +22 %、演習の 1.31 倍・0.89 倍、L2-10 の 21 %・16 %。食い違いは無し）。寒く乾いた気候の COP の時間平均 4.22 と、温和で湿った気候の季節の COP 4.22 が同じ数字なのは、`data/hvac-heatpump/three.csv` で別の値（4.2189 と 4.2166）と確かめた。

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

- 実行した（手元 Python）: `tests.test_hvac_bodies_h4` 24 件 OK。直す前の複製（`H4_BEFORE_DIR`）では 24 件中 23 件が失敗（通るのは字数の上限の 1 件）。最初の試験の骨格では 22 件中 21 件が失敗していた。
- 実行した（手元 Python）: `test_hvac_heatpump`（30 件、約 115 秒）、`test_hvac_network`（27 件）、`test_hvac_loads`、`test_hvac_bodies_h3`、`test_deep_dive_shape`、`test_curriculum_gaps`、`test_entry_docs_counts`、`test_references_status`、`test_omc_version_drift` は OK。
- 実行した（手元 omc v1.28.0-dev.beta.2、1 つずつ）: `refresh_hvac_network.py`（`data/hvac-network-omc/` の差分 0）、`run_h4_omc.py`（基準 2 か所の輪、断熱の輪の既定の初期化、`SteadyStateInitial`）。omc 1.27.2 は未実行。
- 出典: [1027]・[1028]・[1039]〜[1050] を `curl -sL` で 1 URL 1 回取得して確かめた（[1027] はタグ v26.2.0 も）。回避した 403 は無い。
- core の全群（`validate_all.py`、main b877a01d 取り込み後の最終版で 1 回）: 2126 件、PASS 2126・FAIL 0・SKIP 0（929.5 秒）。1 つ前の取り込み後の実行は 2099 件で 1 件失敗（L2-17 の [1027] が `references.md` と違う URL。直した）。
- `check_docs.py`: 文書 929 件・相対リンク 2050 件・切れ 0 件、全デッキ OK。`validate_repository.py`: 0 件のエラー。`build_figures.py --check`: 56 モジュール・640 ファイル・差 0・エラー 0（`hvac-loads` の差もなし。`heatpump.py` は docstring のコメント 1 行だけで、値は変えていない）。
- サイト（`mise run site:check`、`tests/test_site_build.py` 16 件）: OK。
- CI の run ID: S229 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- セッション記録の `--check`: 親が記入
- ステージした差分の漏洩検査: 追加行約 1060 行で、ログイン名・メール・トークン・`/home/`・ホスト名・課金・支払・支出上限・payment・spending limit・billing は 0 件。`git log main..HEAD --format=%ae` は noreply だけ（マニフェストを作り直した後の最終の差分でも再確認した）。

## 残したこと

- omc 1.27.2 での閉じた回路の 3 つの対照の再実行は未実行。
- coverage の P28 を「浅」にするかは判断待ち。
- 担当外の古い「準備中」8 件（L1-5・L2-8・L2-2・L2-3・L1-2・L3-1・L1-6・L2-13）は直していない（L2-16 の行は取り込んだ main で直っていた）。
- L2-4 のゲインの結果に「（逐次、2 つの小さな輪）」を付ける案は、字数の余裕が 4 字で足していない。
