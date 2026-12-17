# S165 `optimization-new-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s165-optimization-new-pages-audit` |
| worktree | `.git-worktree/s165-optimization-new-pages-audit` |
| Phase | P6 |
| セッション文書 | `doc/sessions/S165-optimization-new-pages-audit/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

S157・S160・S163 が足した最適化の掘り下げ資料の新しい 13 ページと書き直し 1 ページ（L1-12〜L1-15、L2-9〜L2-13、L3-9〜L3-11、L3-15、L3-6 の書き直し、L2-4 の訂正）を、S149 と同じ観点・同じ厳しさで、書き手と別の目で監査し、誤りを直す。読んで論証しただけの指摘は、失敗する試験か再計算で再現してから直す。L1-15 の omc の主張に結論を出す。FMU は実行しない。

## 決めたこと

- 再現は標準ライブラリだけの再計算（`src/Python/optimization/` の関数と CSV）。omc は手元の 1.27.2 を一時フォルダで動かし、試験からは呼ばない。ユーザーと決めたことではなく、依頼の範囲内の既定。
- CLAIMS・CSV・libs-run の数字は変えない（表の行の文字列も変えない）。説明の文だけ直す。
- 上流の候補は `doc/reports/` に 7 件目として足し、送らない。
- 新しい出典は [857] だけ（`ida_solver.c`、関係する部分だけ読んだので「一部」）。
- 自動モードの分類器が、`claims.json` を読む 1 回の Python の呼び出しを拒否した。回避せず、`grep` と読み取りの道具に替えた。FMU は実行していない。

## やったこと

- 監査報告: `doc/audit/2026-12-17-optimization-new-pages.md`（27 件。高 7・中 14・低 6）。
- ページ（15）: L1-12・L1-13・L1-14・L1-15・L2-4・L2-9・L2-10・L2-11・L2-13・L3-6・L3-7・L3-9・L3-10・L3-11・L3-15、入口 `index.md`。
- 試験: `tests/test_optimization_new_pages_audit.py`（新規、23 件、`tests/validation_groups.json` に登録）。`tests/test_optimization_libs_run.py` の 1 文字列を直した。
- 出典: `book/references.md`・`doc/research/sources-book.json` に [857]。用語集に 6 項目。
- `doc/reports/2026-12-17-upstream-candidates.md` に候補 7。
- セッション文書、`doc/yomiyasu/2026-12-17-S165-optimization-new-pages-audit.md`、索引 2 行（`doc/sessions/README.md`・`doc/plan/rebuild.md`）、`doc/yomiyasu/README.md` 1 行。

## 検証

- 実行した（手元、Python 3.14.7、omc 1.27.2 は一時フォルダで再測定のみ）:
  - 新しい試験 `test_optimization_new_pages_audit` 23 件 OK（約 12 秒）。
  - `test_optimization_audit` 28 件・`test_optimization_extra_a` 34 件・`test_optimization_extra_b` 28 件・`test_optimization_libs_run` 16 件 OK。
  - `build_figures.py --check`: 44 モジュール 470 ファイル、差 0、誤り 0（204 秒）。
  - `validate_repository.py`: 0 error。`build_slides.py`: 36 章 489 スライド。
- 字数（地の文、前 → 後、上限 4000）: L1-15 3514 → 3808、L2-13 2763 → 3102、L1-14 2922 → 3365、L1-13 3026 → 3189、L1-12 3298 → 3313、L2-9 3130 → 3170、L2-10 3117 → 3314、L2-11 2963 → 3163、L3-9 3338 → 3419、L3-11 3924 → 3941、L3-15 3641 → 3939、L3-6 3698 → 3758、L2-4 3797 → 3836。ほかは変えていない。最大は L1-5 の 3999。
- 出典: 40 URL を `curl -sL` で 1 回ずつ GET（200 が 28、202 が 1、403 が 11）、22 DOI を Crossref と照合し 22 件一致。回避の取得はしていない。
- core（`validate_all.py`、main 9aa755d と同じ。`git merge main` は Already up to date）: PASS 969 / FAIL 0 / SKIP 0（479 秒）。1 回目は PASS 968 / FAIL 1（`test_references_status` の件数の表。[857] の分を足していなかった）で、表を直して再実行した。`check_docs.py`: 文書 649・切れ 0 件（作業記録を足した後）。 main（7a506ab、S164 を含む）を取り込んだ後（手元）: core PASS 983 / FAIL 0 / SKIP 0、`build_figures.py --check` 44 モジュール 471 ファイル 差 0・誤り 0、`validate_repository.py` 0 error、`check_docs.py` 文書 653・切れ 0 件、`build_slides.py` 36 章 489 スライド、`site:check` 15 件 OK。取り込みで `doc/sessions/README.md`・`doc/plan/rebuild.md` の末尾の行が衝突し、両方残した。
- `site:check`: 15 件 OK（13 秒）
- ステージした差分の漏洩検査: 0 件（`/home/`・メール・トークン・ログイン名。作者メールは noreply のみ）
- CI: S165 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 未実行: FMU、FMI 3.0 の随伴微分（仕様とソースを読んだだけ）、CI、`libs-run` の再実行（実行の記録なので数字を変えない）。
- 未取得: 書誌だけの出典 11 件の本文（403）、SimulationX（403）。
- オーナー判断待ち 4 件は解説書の「次回」。
- S164（ソルバーのページの監査）が並行している。共有ファイル（`book/glossary.md`・`book/references.md`・`doc/reports/2026-12-17-upstream-candidates.md`・`tests/validation_groups.json`・`index.md`）の自分の行だけを変えたので、統合で衝突したら両方残す。
