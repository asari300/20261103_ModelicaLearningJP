# S201 `solver-l1-bodies-audit`

| | |
| --- | --- |
| 日付 | 2026-12-24 |
| ブランチ | `feature/s201-solver-l1-bodies-audit` |
| worktree | `.git-worktree/s201-solver-l1-bodies-audit` |
| Phase | 保守（掘り下げ solvers L1 の本文の独立の監査） |
| セッション文書 | `doc/sessions/S201-solver-l1-bodies-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

`book/deep-dive/solvers/l1-1` から `l1-11` の 11 ページの本文を、書き手とは別に監査する。数字は `CLAIMS` と既存の試験が守っているので、説明の理由・条件・一般化が、再計算・実行・記録・他のページと合うかを見る。L1-9 の「初期条件は多いほど安全」（S197 から持ち越し）を確かめる。確認した誤りは、先に失敗する試験で再現してから最小に直す。

## 決めたこと

- 手元の omc は 1.28.0-dev.beta.2（開発版）で、教材と CI の 1.27.2 ではない。版によらない原則（初期条件が多くても食い違わなければ実行できる）だけに使い、ページの omc の数値は手元の実行で判定しない。1.27.2 の注意は弱めていない（既定で進めた）。
- 一次資料は取り直さない。仕様 8.4・16.8、SUNDIALS の偶数重根、`delay` の仕様の原文、Simulink・MATLAB の助言は「未再現（一次資料が要る）」。
- 字数が 3990 以上のページは直す前を超えない。削ったのは同じページ内の重複だけ（監査報告 §5）。
- L1-6 の表に `atol` = 0 の行を足したが、`data/omc-version-drift-2026-12/impact.csv` が L1-6 の 73 行を指しており、行がずれて既存の試験が落ちた。行は消し、本文に書いた（既存の試験・CSV は変えない）。
- L1-10 の「入力が滑らかだからではありません」は既存の試験が守っているので残し、発散のせいでもないことを足した。

## やったこと

- 監査報告 `doc/audit/2026-12-24-solver-l1-bodies.md`（直した 18 件、見送り 1 件、未再現 4 件）。
- 対照実験 `src/Python/solvers/bodies_s1.py`、omc の 1 回の実行 `src/Modelica/solver-experiments/refresh_bodies_s1.py`、記録 `data/deep-dive-bodies-2026-12-s1/`。
- 試験 `tests/test_deep_dive_bodies_s1.py`（25 件。`tests/validation_groups.json` の core に登録）。
- ページ 9 本（L1-1・4・5・6・7・8・9・10・11）、演習 `exercises/l1.md`、`book/glossary.md`、`src/marimo/dd_solver_clock.py`・`dd_solver_beyond_ode.py`、`tests/test_marimo_prose_numbers.py`（古い言い方の戻りの見張りを 1 行）。
- セッション文書、本記録、索引の行（`doc/sessions/README.md`、`doc/plan/rebuild.md`、`doc/yomiyasu/README.md`）、yomiyasu の記録。

## 検証

- 新しい試験 25 件（`tests.test_deep_dive_bodies_s1`）。直す前のページ・演習・ノートに当てると 16 件が落ち（`git apply -R` で本文の直しだけを戻して確かめた）、直した後は 25 件とも通る（約 0.5 s、SKIP 0）。
- `validate_all.py`（core 全体）: PASS=1507 FAIL=0 SKIP=0（1012 s。main の c6922a2 をマージした 2868c21 の状態。最初の回は 1485 通り・2 落ち（L1-10 の「入力が滑らかだからではありません」の削除と、L1-6 の表の行による 73 行のずれ）で、直して回し直した。間に main が進んだので、マージしてもう一度回した）
- 字数（`prose_chars`、前→後）: L1-1 2816→2819、L1-2 3999、L1-3 3650、L1-4 3472→3544、L1-5 3648→3650、L1-6 3994→3979、L1-7 3993→3976、L1-8 3965→3982、L1-9 3999→3998、L1-10 3607→3747、L1-11 3270→3523。
- marimo（`.venv-marimo` と `.venv-browser` は別の worktree のものを `MARIMO_VENV` で借りた。何も入れていない）: `marimo check` が 2 本とも通り、スクリプト実行が rc=0、ブラウザの検査（`marimo_browser_check.py`）はノート 2 本・部品 10・変化を確かめた 10・不具合 0。
- `check_docs.py`（`.claude/skills/session-docs/`）: スライド OK、リンク 文書 799 件・相対リンク 1930 件・切れ 0 件。`validate_repository.py`: 0 エラー。`build_figures.py --check`: 46 モジュール・491 ファイル・差 0・エラー 0。`build_catalog.py build`: `catalog/` に差なし。`build_slides.py` は章を変えていないので回していない。
- サイト: `npm ci` と `npm run build`（`ASTRO_TELEMETRY_DISABLED=1`）が成功（164 ページ）、`tests.test_site_build` 15 件 OK。
- omc: 手元の 1.28.0-dev.beta.2 で `OverCheck.mo` を 1 回実行した（実行した）。1.27.2 では未実行。外部ライブラリ・FMU・実機は動かしていない。
- 手元の CPU は実行の前に idle 40 % 以上・使える RAM 2000 MB 以上を確かめた。ほかのワーカーの `validate_all` が回っていないことも確かめてから core を回した。
- 漏洩検査（ログイン名・メール・トークン・`/home/`・ホスト名・課金語）: ステージした差分で 0 件。作者のメールは noreply だけ。
- 自動モードで、標準入力から Python を渡す呼び出しを 2 回拒否された（どちらも誤って出した呼び出しで、中身は空か無関係。再試行も別の手段への迂回もしていない）。
- CI: S201 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- omc 1.27.2 での L1-9 の再実行（導入されていない）。
- 一次資料が要る 4 件（仕様 8.4・16.8、SUNDIALS の偶数重根、`delay` の仕様の原文、Simulink・MATLAB の助言）。
- L1-4（と 05 章）の「5/dt 回ぶん積み上がる」（S197 から判断待ち）。
- 判断が要る事項は `doc/sessions/S201-solver-l1-bodies-audit/解説書.md` の「次回」。
