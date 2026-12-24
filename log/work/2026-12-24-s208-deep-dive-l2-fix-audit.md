# S208 `deep-dive-l2-fix-audit`

| | |
| --- | --- |
| 日付 | 2026-12-24 |
| ブランチ | `feature/s208-deep-dive-l2-fix-audit` |
| worktree | `.git-worktree/s208-deep-dive-l2-fix-audit` |
| Phase | 保守（S203・S204 が掘り下げ L2 に入れた直し 48 件の独立の監査） |
| セッション文書 | `doc/sessions/S208-deep-dive-l2-fix-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

S203（ソルバー L2、12 ページ、25 件）と S204（最適化 L2、13 ページ、23 件）の直し 48 件を、別の種（10 以上）・別の許容誤差・細かい格子・別の右辺で独立に確かめる。過剰な直し、原因の言い過ぎ、文字列だけを見る試験、ページと写しのずれを調べる。確認した誤りは先に失敗する試験で再現してから最小に直す。S205 が報告だけにした `cosim.stability_limit` の取りこぼしと、ソルバー L2-8 の MapleSim の並べ方も直す。

## 決めたこと

- 手元の omc は 1.28.0-dev.beta.2、教材と CI は 1.27.2。この回は omc を動かしていない。omc の値は既存の記録を読み合わせただけで、1.27.2 の注意は弱めていない（既定で進めた）。
- 一次資料は取り直さない。ページ・演習の値に影響しない範囲で `stability_limit` の走査を細かくした（位置の 3 % 刻み、0.05 から開始、結果をキャッシュ）。署名と返り値は変えていない。
- 字数は 4000 以内。4000 だったページ（ソルバー L2-6、最適化 L2-2・L2-6）は変えていない。削ったのは、同じページに残る重複だけ（監査報告 5 節に残る行を書いた）。
- 「別のページへ移した」文は、ソルバー L2-10 の `J*v` だけ戻した。
- 48 件のうち、独立に再計算しなかった 10 件は「確かめられなかった」と分類した。
- 直す途中で、L2-4 の「A(α) の α は…度」の文を重複として削ったところ、`fig_solvers.py` の CLAIMS（`73.35 度`・`51.84 度`）が本文に要ると `build_figures.py --check` が見つけた。戻して、同じページの FAQ の重複文を代わりに削った。

## やったこと

- 監査報告 `doc/audit/2026-12-24-deep-dive-l2-fix-audit.md`（48 件の分類、直した指摘 10 件）。
- 記録 `data/deep-dive-l2-fix-audit-2026-12/`（CSV 13、`README.md`、`provenance.md`）と作る `src/Python/figures/deep_dive_l2_fix_audit_records.py`。試験 `tests/test_deep_dive_l2_fix_audit.py`（17 件、`tests/validation_groups.json` の core に登録）。
- コード: `src/Python/solvers/cosim.py`（`stability_limit`）、`src/Python/solvers/bodies_s3.py`（S205 の CSV の列名）と `data/deep-dive-bodies-2026-12-s3/`（比 5.9・6 の 2 値）。
- ページ: ソルバー L2-4・5・8・9・10・12、`exercises/l2.md`、最適化 L2-7・L2-13、`book/references.md`（[367] の付記）。
- セッション文書、本記録、索引の行（`doc/sessions/README.md`、`doc/plan/rebuild.md`、`doc/yomiyasu/README.md`）、yomiyasu の記録。

## 検証

- 新しい試験 17 件（`tests.test_deep_dive_l2_fix_audit`、約 8 秒）。ページを直す前は 16 件中 9 件が落ち、直した後は 17 件とも通る。cosim の 3 件はコードの直しの前に落ちた。
- 隣接の試験 84 件（上の 17 件、`test_deep_dive_bodies_s2`・`o2`・`shape`、`test_omc_version_drift`）OK。`test_solver_cosim`・`test_solver_exercises_l3`・`test_marimo_dd_solver`・`test_solver_summary`・`test_deep_dive_bodies_s3` も通った（cosim の直しのあと）。
- `validate_all.py`（core 全体）: PASS=1654 FAIL=0 SKIP=0（1797 s。main の 2870257（S207 を含む）をマージした 11b79d9 の状態で、最後の直しとマージのあとに 1 つだけ回した。1 回目は main の d1cc1a8 をマージした状態で PASS=1635 FAIL=0 SKIP=0。ほかの `validate_all` が回っていないことを cwd まで見て確かめた）
- 字数（`prose_chars`、前→後）: ソルバー L2-4 3991→3992、L2-5 3999→4000、L2-8 3738→3817、L2-9 3679→3775、L2-10 3962→3991、L2-12 3995→3993、最適化 L2-7 3686→3764、L2-13 3339→3387。
- `check_docs.py`（`.claude/skills/session-docs/`）: スライド OK、リンク 文書 828 件・相対リンク 1954 件・切れ 0 件。`validate_repository.py`: 0 エラー。`build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0（直す途中でエラー 2 を見つけて直した）。`build_catalog.py build`: `catalog/` に差なし。`build_slides.py` は章を変えていないので回していない。
- サイト: `mise run site:check`（`ASTRO_TELEMETRY_DISABLED=1`）が成功、`tests.test_site_build` 15 件 OK。
- marimo のノートは変えていない（ページの文を写すノートに、直した文の写しが無いことを grep で確かめた）ので、marimo の検査は回していない。
- omc・FMPy・Rumoca・SUNDIALS・SciPy・通信は動かしていない（実行していない）。Python の対照実験は標準ライブラリと既存の `src/Python` だけ（実行した）。
- 手元の CPU は実行の前に idle 40 % 以上・使える RAM 2000 MB 以上を確かめた（待ちを入れた）。core の全体は 1 つだけ回した。
- yomiyasu（3.4.1）: run `20261224T050644Z-2e47106b`、verify 合致。言い回しは直していない。
- 漏洩検査（ログイン名・メール・トークン・`/home/`・ホスト名・課金語）: ステージした差分で 0 件。作者のメールは noreply だけ。
- 作業中の逸脱: `mise install --locked` が失敗したので（bun@latest が lock に無い）、`sh scripts/setup.sh` で `.venv` を作った。最初の 3 回の実行（cosim の窓の走査、リッジと MHE の最初の実行、試験の実行）で、idle が 40 % 未満のまま実行した（以後は待つスクリプトを通した）。利用上限で止まり、再開した。
- CI: S208 自身の CI は、マージ後にS208 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 再計算しなかった 10 件（記録を読んだだけ）。
- ソルバー L2-2 の試行 10 の説明は、位置の効果に許容誤差の尺度の変化も混じる（字数に空きが無く未記載）。
- `stability_limit` は位置の 3 % より狭い窓を飛ばす（`shortcut:` の注記）。
- 判断が要る事項は `doc/sessions/S208-deep-dive-l2-fix-audit/解説書.md` の「次回」。
