# S164 `solver-new-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s164-solver-new-pages-audit` |
| worktree | `.git-worktree/s164-solver-new-pages-audit` |
| Phase | P6 |
| セッション文書 | `doc/sessions/S164-solver-new-pages-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

S156・S159 で足したソルバーの掘り下げ 10 ページ（L1-9、L1-10、L1-11、L2-9、L2-10、L2-11、L2-12、L3-10、L3-11、L3-12）を、書き手とは別の読み手として監査し、誤りを直す。観点は S147 と同じ（数字、説明の正しさ、結論の一般化、出典、形と案内、初学者の読みやすさ）。

## 決めたこと

- 読んで論証しただけの指摘は、試験か再計算で再現してから直した（既定どおり）。
- L2-11 の最安の表は、歩数の候補を 7 % 刻みの 91 通りにして作り直した。倍々の候補は `DOUBLING_STEPS` に残し、順位が入れ替わることを試験で固定した。
- L1-9 の omc の理由は、手元の omc 1.27.2 のログで確かめ、`omc_init_nls.csv` に残した。持ち分に書かれていない `refresh_solver_extra_a.py` を足したのは、`omc_init.csv` を作る同じスクリプトだったため（既定: 残す。判断待ちとして解説書に書いた）。
- 書誌だけの出典（出版社が 403）は回避せず、書誌だけのまま。
- yomiyasu は走らせていない。文は監査で必要な箇所だけを直した（記録は作らない）。

## やったこと

- 監査報告 `doc/audit/2026-12-17-solver-new-pages.md`（15 件。高 2、中 6、低 6、残 1。直したのは 11 件）。
- ページ: L1-8（案内 1 か所）、L1-9、L1-10、L1-11、L2-11、L2-12、L3-2。L2-9、L2-10、L3-10、L3-11、L3-12 は誤りがなく、変更なし。
- データ・コード: `data/solver-extra-b/rri_cheapest.csv`（16 行）、`data/solver-extra-a/omc_init_nls.csv`（新規 12 行）、`stiff_rri.py`（`SEARCH_STEPS`）、`clocked.py`（`adaptive_run` に `kp`）、`fig_solver_extra_a.py`（新しい CSV の複製）、`refresh_solver_extra_a.py`。
- 試験: `tests/test_solver_audit.py` に 14 件、`tests/test_solver_extra_b.py` の 1 件を直した。
- セッション文書、索引（`doc/sessions/README.md`）、計画（`doc/plan/rebuild.md`）に 1 行ずつ。

## 検証

- 実行（手元、2026-12-17）: Python 3.14.7、OpenModelica 1.27.2（一時フォルダで build。試験は呼ばない）。
- 出典 40 件（[780]〜[819]）: URL 22 件はすべて HTTP 200（`curl -sL` のみ）。DOI 18 件は Crossref の題名・年・筆頭著者が一致。出版社のページ 12 件は 403（回避せず）。
- 再現の実験（手元）: L1-10 のゲイン 1 の歩数（連続 98、`Ts = 1` s 113）、割り切らない刻みの誤差、L2-11 の 60 桁の再計算と 7 % 刻みの探索、L2-10 の論理値の LU、omc のログ（12 通り）。
- 字数（地の文、修正後）: L1-9 3999、L1-10 3530、L1-11 3096、L2-9 3499、L2-10 3714、L2-11 4000、L2-12 3915、L3-10 3109、L3-11 3187、L3-12 3117、L1-8 3936、L3-2 3619。すべて 4000 以下。
- 試験（手元）: `test_solver_audit` 28 件、`test_solver_extra_a`・`test_solver_extra_b`・`test_deep_dive_shape` を合わせた 77 件 OK（31 秒）。
- core（`validate_all.py`、main 9aa755d を取り込んだ状態、取り込みは Already up to date）: PASS 960 / FAIL 0 / SKIP 0。
- `build_figures.py --check`: 44 モジュール 471 ファイル、差 0、誤り 0。`build_slides.py`: 36 章 489 スライド。`validate_repository.py`: 0 error。`check_docs.py`: 文書 647・相対リンク 1690・切れ 0 件。`mise run site:check`: 15 件 OK。
- 未実行: omc の CI、CVODES の前進感度の演算の実測、書誌だけの出典の本文（出版社の 403）。
- ステージした差分の漏洩検査: ホームのパス・メール・トークン・ログイン名の 0 件（コミット前に確認）。作者メールは noreply のみ。
- CI: S164 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- L3-8 の HIL の案内、L2-9 の「N 次」の用語、IMEX 自身の安定限界は直していない（監査報告の 12〜14）。
- オーナー判断待ち 5 件は解説書の「次回」。
