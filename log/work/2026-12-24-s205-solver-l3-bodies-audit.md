# S205 `solver-l3-bodies-audit`

| | |
| --- | --- |
| 日付 | 2026-12-24 |
| ブランチ | `feature/s205-solver-l3-bodies-audit` |
| worktree | `.git-worktree/s205-solver-l3-bodies-audit` |
| Phase | 保守（掘り下げ solvers L3 の本文の独立の監査） |
| セッション文書 | `doc/sessions/S205-solver-l3-bodies-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

`book/deep-dive/solvers/l3-1` から `l3-12` の 12 ページの本文を、書き手とは別に監査する。数字は `CLAIMS` と既存の試験が守っているので、説明の理由・条件・一般化、f の数え方、古くなった「未実行」「【未確認】」が、再計算・記録・他のページと合うかを見る。確認した誤りは、先に失敗する試験で再現してから最小に直す。S201 の「やること 8」（L1-9 の初期化）はこの回の担当ではない。

## 決めたこと

- 手元の omc は 1.28.0-dev.beta.2（開発版）で、教材と CI の 1.27.2 ではない。この回は omc を新しく動かしていない。1.28.0-dev.beta.2 の `-cvode*` の挙動は既存の記録（`data/omc-version-drift-2026-12/solver-om/flags.csv`）を読んだだけ。1.27.2 の注意は弱めていない（既定で進めた）。
- 一次資料は取り直さない。Scilab の `solver` の値、ngspice の MAXORD、OpenFOAM の `relTol 0`、各ツールの助言の原文、`-jacobian` の対象は「未再現」。
- 字数が 3990 以上のページ（L3-1・4・5・6・7）は直す前を超えない。削ったのは同じページ内の重複だけ（監査報告 §5 に行を書いた）。行数は変えない（`impact.csv` が L3 の行番号を指す）。
- L3-3 の実装の対応（`RK23`・ode3 は未実装、最初の刻みは呼び出し側）は表のセルに書いた（字数に入らない。文を表へ移したのではなく、表の行の「同じ点・違う点」の注意）。
- 図の説明文（SVG の `desc`）の誤りも直し、SVG を作り直した（差は説明文だけ）。
- 既存の試験 `tests/test_solver_exercises_l3.py` の数字の検査に、4 つの値（安定になる最小の歩数とその刻み）を足した（弱めていない）。既存の `tests/test_solver_audit.py` が守る文・`'MapleSim が 1e-5'` は、ページに残した。
- `cosim.py` の `stability_limit` の粗い走査（比 5.9〜6 で幅の狭い不安定域を飛ばす）は報告だけで、直していない（ページ・演習の値に影響しない）。

## やったこと

- 監査報告 `doc/audit/2026-12-24-solver-l3-bodies.md`（直した 23 件、未再現 7 件）。
- 対照実験 `src/Python/solvers/bodies_s3.py`、記録 `data/deep-dive-bodies-2026-12-s3/`（CSV 6、`README.md`）。
- 試験 `tests/test_deep_dive_bodies_s3.py`（26 件。`tests/validation_groups.json` の core に登録）。
- ページ 10 本（L3-1・2・3・4・5・6・7・10・11・12。L3-8・9 は誤りなし）、演習 `exercises/l3.md`、`src/marimo/dd_solver_cosim.py`、`src/Python/figures/fig_solver_om.py` と `data/solver-om/tolerance_work_precision.svg`、`tests/test_solver_exercises_l3.py`。
- セッション文書、本記録、索引の行（`doc/sessions/README.md`、`doc/plan/rebuild.md`、`doc/yomiyasu/README.md`）、yomiyasu の記録。

## 検証

- 新しい試験 26 件（`tests.test_deep_dive_bodies_s3`、約 12 秒）。直す前のページに当てると 22 件が落ち、直した後は 26 件とも通る（SKIP 0）。
- `validate_all.py`（core 全体）: PASS=1583 FAIL=0 SKIP=0（2117 s。main の 30d8695 をマージした 5fab042 の状態。間に別のワーカーの core が回っていたので、終わるのを待ってから 1 つだけ回した）
- 字数（`prose_chars`、前→後）: L3-1 3991→3991、L3-2 3619→3667、L3-3 3173、L3-4 4000→3998、L3-5 4000→3999、L3-6 3998→3991、L3-7 4000→3993、L3-8 2819、L3-9 3982、L3-10 3256→3480、L3-11 3558→3649、L3-12 3117→3189。
- `tests.test_omc_version_drift`: 16 件 OK（行数を変えていない）。`tests.test_solver_exercises_l3`: 7 件 OK。`tests.test_solver_audit`: 28 件 OK。`tests.test_marimo_dd_solver`: 18 件 OK。
- marimo（`.venv-marimo` と `.venv-browser` は別の worktree のものを `MARIMO_VENV` で借りた。何も入れていない）: `marimo check src/marimo/dd_solver_cosim.py` が通り、スクリプト実行が rc=0、ブラウザの検査（`marimo_browser_check.py`）はノート 1 本・部品 5・変化を確かめた 5・不具合 0。
- `check_docs.py`（`.claude/skills/session-docs/`）: スライド OK、リンク 文書 813 件・相対リンク 1942 件・切れ 0 件。`validate_repository.py`: 0 エラー。`build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。`build_catalog.py build`: `catalog/` に差なし。`build_slides.py` は章を変えていないので回していない。
- サイト: `npm ci` と `npm run build`（`ASTRO_TELEMETRY_DISABLED=1`）が成功（164 ページ）、`tests.test_site_build` 15 件 OK。
- omc・FMPy・Rumoca・SUNDIALS・SciPy・通信は動かしていない（実行していない）。Python の対照実験は標準ライブラリだけ（実行した）。
- 手元の CPU は実行の前に idle 40 % 以上・使える RAM 2000 MB 以上を確かめた。ほかのワーカーの `validate_all` が回っていないことも確かめてから core を回した（先に回っていたものが終わるのを待った）。
- yomiyasu（3.4.1）: run `20261224T024705Z-a548646c`、verify 合致。言い回しは直していない。
- 漏洩検査（ログイン名・メール・トークン・`/home/`・ホスト名・課金語）: ステージした差分で 0 件。作者のメールは noreply だけ。
- 作業中の逸脱: `mise install --locked` が失敗したので（ユーザー全体の bun@latest が lock に無い）、`sh scripts/setup.sh` で `.venv` を作った。標準入力から Python を渡す形（`python3 -`・`.venv/bin/python -` と ヒアドキュメント）を、誤って中身の空のまま 2 回出した（実行されたが何も動かしていない。拒否はされていない）。
- CI: S205 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 一次資料が要る未再現 7 件。
- `cosim.py` の `stability_limit` の粗い走査。`l2-8-comparison.md` 66 行の MapleSim の並べ方。
- 判断が要る事項は `doc/sessions/S205-solver-l3-bodies-audit/解説書.md` の「次回」。
