# S184 `page-fixes-round2`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s184-page-fixes-round2` |
| worktree | `.git-worktree/s184-page-fixes-round2` |
| Phase | 掘り下げ資料 |
| セッション文書 | `doc/sessions/S184-page-fixes-round2/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

確かめる問い 193 問の独立の監査（S175・S179・S181・S182）が見つけたページ本文の食い違い 8 件に、途中で 9 件目（L1-12 の「SciPy は未実行」）が足された。先に失敗する試験で再現してから直す。再現できなければ直さず、見張りの試験だけ足す。直した文を引く問い・試験・ノートへの波及も確かめる。

## 決めたこと

- 9 件とも、再計算で食い違いを確かめた。「誤りでなかった」ものは無い。ただし 2 件は、元の数字を再現できなかった（252 W、0.4〜0.5 倍など）ので、条件を書く・範囲の出し方を書く形にした。
- 指示の数字と食い違った所: σ = 0.115 で計算した値は 187.6 % と 88.3 % ではなく 187.0 % と 88.0 %（再計算）。L2-5 の種 10 通りの順位の反転は、監査の 2000 歩の簡易版では種 145 だけ等方 0.4 が最大だが、ページと同じ 10000 歩では 10 通りとも線形近似の形が最大。本文には 10000 歩の結果を書いた。
- 字数の上限（4000）に近いページ（L1-3 3984、L2-1 3999、L2-5 3999、L3-4 3997、L1-5 3995）は、足した文と同じ分だけ、重複や言い直しを削った。削ったのは「反復の回数だけで方法を比べると、費用を見誤ります」（同じ内容が「よくある誤り」にある）、乱数の書き方の 1 文（数値例の節）、「約 40 行で」、L3-4 の「（実行した、2026-12-16）」と「確かめるために、」。意味のある説明は削っていない。
- ノートに写った言い方は無かった。9 件目は S183 が直済み。STALE の表に 6 件足した（再発の見張り）。
- ユーザーと決めたことは無い（既定で進めた）。

## やったこと

- 新規: `tests/test_page_fixes_2026_12b.py`（20 件）、`data/page-fixes-2026-12b/`（`mh_ess_seeds.csv` 50 行、`provenance.json`、`README.md`）、`doc/sessions/S184-page-fixes-round2/`、`doc/yomiyasu/2026-12-23-S184-page-fixes-round2.md`。
- ページ（`book/deep-dive/optimization/`）: l2-13・l1-3・l2-1・l2-5・l3-10・l3-9・l3-4・l1-5・l1-12。
- 問い: `exercises/l2.md`（L2-13-3 の問と答）、`exercises/l3.md`（L3-9 の答の最後の文）、`book/deep-dive/solvers/exercises/l3.md`（「バージョン」3 か所 → 「版」）。
- 試験: `tests/test_solver_exercises_l3.py`（「バージョン」が無いこと 1 行）、`tests/test_optimization_new_pages_audit.py`（252 W → 254 W の文字列）、`tests/test_marimo_prose_numbers.py`（STALE に 6 行）、`tests/validation_groups.json`（登録）。
- 索引: `doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`。
- 触っていない: `book/chapters/`・`book/exercises/`・`src/marimo/`・`catalog/`・`.github/`・`.claude/`・`CLAUDE.md`・`mise.toml`・`log/sessions/`・既存の `data/`。

## 検証

- 先に落とした試験（実行した、手元）: `tests/test_page_fixes_2026_12b.py` を、ページを直す前に回して、8 項目のページの試験と問いの表記の試験が落ちることを確かめた（先頭の数字の試験は、再計算が先に通る）。9 件目（L1-12）の試験は、指示が途中で足されたので、ページを直したあとに足した（直す前に落とす実行はしていない。旧文は `assertNotIn` で見張る）。直したあとは 20 件 OK（約 3 秒、SKIP 0）。
- 再計算（実行した、手元、標準ライブラリだけ）: L2-13 の最大 253.5・222.8・107.6 W。σ = 0.115 は 187.01 % と 87.97 %、σ = 0.2/√3 は 187.78 % と 88.05 %。L2-5 は種 142〜151 の 10 本（約 1.6 秒 / 種）。L3-9 は seeds 10 と 50。L1-5 は `fd_bfgs(…, 1e-10)` の最後の勾配 1.86e-5。
- 波及の試験（実行した、手元）: `test_marimo_prose_numbers`・`test_optimization_audit`・`test_optimization_new_pages_audit`（252 W の文字列だけ更新）・`test_solver_audit`・`test_optimization_exercises`（FACT 含む）・`test_solver_exercises`・`test_solver_exercises_l3`・`test_deep_dive_shape`・`test_page_fixes_2026_12`: 全部 OK（先の 130 件の実行で FAIL は 252 W の 1 件だけ）。
- 字数（`prose_chars`、前 → 後）: l2-13 3190 → 3249、l1-3 3976 → 3984、l2-1 3996 → 3999、l2-5 3989 → 3999、l3-10 2906 → 3016、l3-9 3419 → 3618、l3-4 4000 → 3997、l1-5 3999 → 3995、l1-12 3680 → 3786。
- `mise run site:check` と同じ中身（実行した、手元。`npm ci --prefix site` と `npm run build --prefix site` のあと `tests/test_site_build.py`）: 164 ページ、15 件 OK。
- `scripts/validate_all.py`（core、実行した、手元。main の aeba2d3 を取り込んだ状態）: PASS=1164 FAIL=0 SKIP=0（約 8 分）。
- `scripts/validate_repository.py`: 0 validation error(s)。`scripts/build_figures.py --check`: 46 モジュール、491 ファイル、差分 0、誤り 0。`scripts/build_slides.py`: 36 章、489 スライド、差分なし。
- `.claude/skills/session-docs/check_docs.py`: 文書 727 件、相対リンク 1860 件中の切れ 0 件。
- 未実行: `mise run marimo:check` と `scripts/marimo_browser_check.py`（ノートを 1 本も変えていないので不要）、`mise run site:check` の mise 経由（同じ中身を npm で手動実行した）、CI。
- 差分の漏洩検査と manifest の `verify`: 最後のコミットで実施（結果は最終報告に書く）。
- S184 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）CI の run ID（マージ後）。

## 残したこと

- 252 W の出どころは再現できなかった（種 160002 の窓 6 点・24 点目が 252.7 W）。
- L3-9 の 4 並列の倍率は、3 回の個別の測定値が残っていないので、再測定していない（未実行）。範囲の出し方を書いた。
- `mise install --locked` は `core:bun@latest is not in the lockfile` で失敗したので、`sh scripts/setup.sh` で `.venv` を作った。
