# S198 `chapter-bodies-audit-b`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s198-chapter-bodies-audit-b` |
| worktree | `.git-worktree/s198-chapter-bodies-audit-b` |
| Phase | 保守（章の本文の監査） |
| セッション文書 | `doc/sessions/S198-chapter-bodies-audit-b/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

13〜24 章の本文を 1 章ずつ独立に読み、説明の理由・条件・一般化・「よくある誤り」・まとめ・制約と出典を確かめる。再現できた誤りは先に失敗する試験で守って最小限に直し、再現できないものは「未再現（一次資料が要る）」にして直さない。新しい取得はしない。カタログは直さない。S197（01〜12 章）と S199（25〜36 章）が並行する。

## 決めたこと

- 読んだだけの指摘は、再計算か試験で再現してから「確認済み」にした（Jacobi 法の時定数、厳密解、カタログの集計、Rust の順序の入れ替えの実験）。
- 23 章の「順序の試験は無い」は、作業用のコピーで 2 通りに書き換えて cargo の試験を回して確かめた。リポジトリの Rust は書き換えていない。
- S190 の台帳（`ci_claims.csv`）の引用 `VCLib と VCLibPy は実行していない` は 15 章に残した（既存のデータは触らない）。VCLib が読み込みに失敗した事実を括弧で足した。
- 字数: 上限を超える章（13・14・15・16・17）は直す前より増やさず、上限内の章は上限を超えない。重複した文を削って収めた（削った文と残っている行は報告書と解説書に記した）。
- `fig_fossee_map.py` の `RESOURCES` と `data/fossee-map/`、カタログ、演習 13 の問いの前提は、既存の記録・所有者の判断として直さず、次回に残した。

## やったこと

- 報告 `doc/audit/2026-12-23-chapter-bodies-b.md`。確認済み 11（中 2、低 9）、未再現 4、数字の誤り 0。
- 試験 `tests/test_chapter_bodies_b.py`（30 件、`tests/validation_groups.json` の core に登録）、データ `data/chapter-bodies-2026-12-b/`（順序の入れ替えの実験の記録と来歴）。
- 章: 13・14・15・18・21・22・23・24。用語集の `parameter`、演習 15 の答 5、ノート ch13・ch15・ch23、図解 ch23・ch24（`.src.html` を直して再生成）。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` の索引の行、yomiyasu の記録。

## 検証

- 新しい試験 `tests.test_chapter_bodies_b` 30 件 OK（約 0.1 s）。直す前の HEAD に当てると 13 件が落ちた。
- 関連する既存の試験（手元）: `test_chapter_fixes_2026_12` 28 件 OK、`test_chapter_exercises_b` 5 件 OK、`test_chapter_run_status` 22 件 OK、`test_ch18_fossee` 4 件 OK、`test_book_shape` 9 件 OK、`test_marimo_prose_numbers` 6 件 OK、`test_simplehouse_run_time` 12 件 OK、`test_book_figures` 19 件 OK（約 680 s）。
- 字（直す前 → 後、上限）: 13 章 6444→6392（5000）、14 章 5205→5196（5000）、15 章 5031→5017（5000）、16・17 章は同じ、18 章 3483→3494（3500）、21 章 3998→4000（4000）、22 章 3993→4000（4000）、23 章 3491→3495（3500。S189 の天井 3495）、ほかは同じ。
- Rust の入れ替えの実験（手元、cargo 1.99.1、作業用のコピー）: 書き換えなし 7 件成功・1 件 ignore、M1 で 1 件落ち、M2 で 4 件落ち。
- `parameter_sweep.py` を手元で実行し 4 行（3 ok、1 error）を確認。
- 未実行: omc・FMPy・実 FMU・AixLib・ClaRa・VCLib・Rumoca、仕様・出典の新しい取得。
- 締めの検査（章の変更をコミットした 3767cd7 に main を合わせた状態。main は b59bf9b のままで、`git merge main` は Already up to date）:
  - `validate_all.py` の core 全体を 1 回: PASS 1415・FAIL 0・SKIP 0・EXPECTED_FAIL 0（1303.7 s）。
  - `check_docs.py`: スライド OK、リンク 文書 779 件・相対リンク 1913 件・切れ 0 件。`validate_repository.py`: 0 エラー。
  - `build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。`build_slides.py`: 36 章・489 枚（再生成した章 8 本をコミット済み）。`build_catalog.py build`: `catalog/` の差 0。
  - `mise run site:check`（`ASTRO_TELEMETRY_DISABLED=1`）: `tests/test_site_build.py` 15 件 OK。
  - marimo: `.venv-marimo` が無いので、ほかの worktree の `.venv-marimo` を使い（新しくは入れていない）、`marimo check src/marimo/ch*.py src/marimo/dd_*.py` は指摘なし。変えた ch13・ch15・ch23 をスクリプトとして実行して終了コード 0（STRICT の omc は使っていない）。
  - 差分の漏洩検査（ログイン名・メール・トークン・`/home/`・ホスト名・課金などの語）: 0 件。`git log main..HEAD --format=%ae` は noreply のみ。
  - `handoff.py build --base <HEAD>` → `verify`: 2338 ファイル OK（最後のコミットに入れた）。
  - 昨夜（2026-12-23）の認証の期限切れで中断し、2026-12-24 朝に再開した。終わった検査は上のログで確認し、やり直していない。
- CI の run: S198 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 未再現 4（13 章の 79 ℃の因果、13 章の試験ページの数、19 章の年・版の表、22 章の set→get の規則）。一次資料の取得が要る。
- 判断待ち: `fig_fossee_map.py` の「03・04・19」と CSV（既定は直さない）、演習 13 の問いの前提の強さ（既定は直さない）、カタログの VCLib の欄（既定は触らない）。
- 手元の omc は 1.28.0-dev.beta.2。20・21 章などは 1.27.2 の記述で、差は `doc/reports/2026-12-23-omc-1.28-drift.md` にある。
