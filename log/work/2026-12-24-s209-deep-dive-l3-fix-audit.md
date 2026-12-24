# S209 `deep-dive-l3-fix-audit`

| | |
| --- | --- |
| 日付 | 2026-12-24 |
| ブランチ | `feature/s209-deep-dive-l3-fix-audit` |
| worktree | `.git-worktree/s209-deep-dive-l3-fix-audit` |
| Phase | 保守（掘り下げ資料の本文の主張の検証） |
| セッション文書 | `doc/sessions/S209-deep-dive-l3-fix-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

S205（ソルバー L3 の 23 件）と S206（最適化 L3 の 15 件）の「直した後の文」38 件を、書き手と別の関数・種・条件で独立に確かめ、範囲・条件・版の書き方、試験が文を守っているか、消した文が同じページに残るか、写し（演習・用語集・ノート）が合うかを見る。確認できた誤りは先に落ちる試験で直す。

## 決めたこと

- L3-10 の限界は、「発散しない最小」と「定常解に落ち着く最小」を分けて書いた。S205 の試験は誤った境界を文として守っていたので、理由を注に書いて直した（弱めていない）。
- L3-1 の `-jacobian` は、記録に `dassl` の行しかないので「渡したのは `dassl` だけ」に弱めた。
- L3-7 の総説の順序の助言は、引用のまま残し、この系の結果を括弧に足した。
- 1.28 の感度の挙動（L3-3）は、ページが 3998 字で足せないため書かず、解説書の「次回」に残した。
- 「版」は「バージョン」にしていない。ユーザーと決めたことは無く、すべて既定で進めた。

## やったこと

- 報告 `doc/audit/2026-12-24-deep-dive-l3-fix-audit.md`、記録 `data/deep-dive-l3-fix-audit-2026-12/`（8 CSV と `provenance.json`）、生成 `src/Python/solvers/audit_l3.py`・`src/Python/optimization/audit_l3.py`、試験 `tests/test_deep_dive_l3_fix_audit.py`（core に登録）。
- ページの直し: ソルバー L3-1・L3-4・L3-7・L3-10、最適化 L3-9。演習 `book/deep-dive/solvers/exercises/l3.md` の L3-10-1 の答と、`tests/test_deep_dive_bodies_s3.py`・`tests/test_solver_exercises_l3.py` を揃えた。
- セッション文書、索引の行（`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`）、yomiyasu の記録。

## 検証

- 判定（38 件）: 支持 31、範囲・条件・版の不足 5（直した 3、直せない 2）、誤り 1、確かめられなかった 1、試験が文を守っていない 0。38 件の外に新しく 2 件（L3-4 の「上の表」、L3-7 の順序の助言）を直した。
- 先に落ちる試験: 新しい試験は、直す前のページでは L3-10・L3-1・L3-4・L3-7・L3-9 の文で落ちる。
- 試験の実行（手元、Python 3.14.7）: `tests/test_deep_dive_l3_fix_audit.py` 11 件が約 2 秒、`test_deep_dive_bodies_s3`・`_o3`・`test_solver_exercises_l3`・`test_omc_version_drift` と合わせて 75 件 OK、`test_deep_dive_shape` を含む 64 件 OK。
- 手元の omc の実行: 1.28.0-dev.beta.2 を 3 回（`--calculateSensitivities`、`-s=ida -idaSensitivity`）。1.27.2 は動かしていない。FMU・外部ライブラリ・Rumoca は動かしていない。
- 字数（`prose_chars`、前 → 後）: L3-1 3991 → 4000、L3-4 3998 → 3998、L3-7 3993 → 3993、L3-10 3480 → 3741、最適化 L3-9 3889 → 3911。4000 を超えたページ 0。
- yomiyasu: run `20261224T080615Z-e5d37a60`、verify 合う。直した文は意図した事実の訂正で、言い回しは直さなかった。
- 最終検査（core 全体、サイト、manifest、漏洩検査）: 下の「最終検査」を参照。
- CI: 【親が記入】

## 最終検査

最後のコミットで実行し、この節を書き足す。

## 残したこと

- 1.28 の感度の挙動、L3-1 の版の書き方、L3-5 の掛かり方。持ち主の判断は解説書の「次回」。
- 作業中の規則違反（報告にも書く）: 空の heredoc を標準入力に渡す Python（`python3 -` の形）を 1 回、誤って打った。自動の検査に拒否され、何も実行されていない。別の道具で回避していない。top と実行を 1 つのコマンドに続けて書き、idle が 40% 未満のときに短い検査を 1 回走らせた。そのあとは別のコマンドで待ってから実行した。
