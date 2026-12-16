# S161 `fix-terms-after-merge`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s161-fix-terms-after-merge` |
| worktree | `.git-worktree/s161-fix-terms-after-merge` |
| Phase | P6 |
| セッション文書 | `doc/sessions/S161-fix-terms-after-merge/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

main の CI（run 49922225856）の `core` が 1 件落ちた（`test_solver_audit.Terms.test_jacobian_is_written_in_katakana_in_prose`）。S156 の 5 ページを S158 の表記に合わせる。

## 決めたこと

- 試験は最初の失敗で止まるので、5 ページを grep して全件を確かめた。Jacobian は地の文の 2 か所（L2-10、L3-10）、最大差は 0 件、L1-10 の表の見出し「最大の誤差」は参照解との差なので「最大誤差」に。
- 図のモジュール・CSV・試験に字面は無く、`data/solver-extra-a/` は作り直していない。
- 前提のリンクの題（L2-10 の 4 行目）は S158 が残す扱い。L3-9 の「関連」行は S159 の持ち分で触っていない。

## やったこと

- `book/deep-dive/solvers/l3-10-fixed-realtime.md`・`l2-10-sparse-krylov.md`・`l1-10-clocks.md` を 1 行ずつ直した。
- 文書: `doc/sessions/S161-fix-terms-after-merge/`、`doc/yomiyasu/`、索引と計画に 1 行。

## 検証

- main の状態の core（手元）: PASS 835 / FAIL 1 / SKIP 0（CI と同じ 1 件のみ）。
- 字数（地の文、前 → 後）: L1-9 3797 → 3797、L1-10 3173 → 3173、L2-9 3499 → 3499、L2-10 3717 → 3714、L3-10 3112 → 3109。すべて 4000 以下。
- `test_solver_audit` と `test_solver_extra_a`（手元）: 32 件 OK。
- 直した後の core（手元）: PASS 836 / FAIL 0 / SKIP 0。`build_slides.py`: 36 章 489 スライド。`validate_repository.py`: 0 error。`check_docs.py`: 切れ 0 件（文書 624・相対リンク 1640）。
- ステージした差分の漏洩検査: 0 件（下で実行）。
- CI: S161 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 試験は最初の失敗で止まる作りのまま。
