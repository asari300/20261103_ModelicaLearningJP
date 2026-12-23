# S182 `optimization-l3-exercises-audit`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s182-optimization-l3-exercises-audit` |
| worktree | `.git-worktree/s182-optimization-l3-exercises-audit` |
| Phase | 掘り下げ資料 |
| セッション文書 | `doc/sessions/S182-optimization-l3-exercises-audit/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

S180 が書いた最適化 L3 の確かめる問い 32 問を、書き手とは別の読み手として、解答を見る前に解き直して監査し、再現できた誤りを直す。特に、ページが【未確認】・未実行とした事柄を問い・解答が事実として述べていないか、「選ぶ」「誤り」の条件、ライブラリの比較の言い過ぎ、試験の弱さ、「版」の表記、任意の実行 2 問。

## 決めたこと

- 書き手の解説書は、自分の解き直しを終えるまで読まなかった。
- 直すのは再現できた誤りだけ。問いの数（32）と見出しの型は変えない。ページ本文と `src/` は触らない（見つけた 4 件は報告のみ）。
- 試験は L3 のクラスと `tests/opt_ex_l3.py` だけを変えた（共通部分 `opt_ex_common.py` と L1・L2 は触っていない）。
- 「バージョン」16 か所を「版」に戻した（ページ・用語集は「版」）。
- `mise install --locked` は全体の bun・pnpm の固定で失敗したので、`sh scripts/setup.sh` で `.venv` を作った。
- ユーザーと決めたことは無い（既定で進めた）。

## やったこと

- 新規: `doc/audit/2026-12-23-optimization-exercises-l3.md`、`doc/sessions/S182-optimization-l3-exercises-audit/{slides.html,解説書.md}`、`doc/yomiyasu/2026-12-23-S182-optimization-l3-exercises-audit.md`、この記録。
- 変更: `book/deep-dive/optimization/exercises/l3.md`（12 件の指摘の直し）、`tests/opt_ex_l3.py`（問い・答の本文を読む補助、FACT 4 問と CHECK 2 問）、`tests/test_optimization_exercises.py`（L3 のクラスに表記の検査）、索引 3 つ（`doc/sessions/README.md`、`doc/yomiyasu/README.md`、`doc/plan/rebuild.md`）。

## 検証

- 実行した（手元）: 32 問を解き直し（`src/Python/optimization/` の関数を問いの呼び方で実行。数秒）。解答の数字に誤りは 0 件。誤りは条件・言い切り・根拠の 13 件（中 5、低 7、未再現 1）。
- 実行した（手元）: omc 1.27.2 で L3-1-1（`b=3`・`6`・`9`、`a=1`・`2`・`3`）と L3-3-3(ii)（rc 255）を一時フォルダで実行。記録・ページと合う。SciPy・SALib・Optuna・FMPy は手元に無く未実行。
- 実行した（手元）: `tests/test_optimization_exercises.py` 12 件 OK（約 3 秒。L3 のクラスは 6 件）。直す前の l3.md では L3 の 2 件が失敗することを確かめた。
- 実行した（手元）: yomiyasu のスキル（run、立場 説明、verify）。
- 実行した（手元、main 45defe2 を取り込んだ状態）: 下の「締めの検査」に数字を書く。
- CI: S182 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 締めの検査

- 実行した（手元、main 45defe2 を取り込んだ状態）: `scripts/validate_all.py` core 1138 件 PASS 1138・FAIL 0・SKIP 0（約 610 秒）。`check_docs.py` OK（文書 713 件・相対リンク 1839 件・切れ 0 件）、`validate_repository.py` 0 エラー、`build_figures.py --check` 46 モジュール・491 ファイル・差分 0・エラー 0、`mise run site:check` 15 件 OK。
- 実行した（手元、S181 が入った main 19162c6 を取り込んだあと）: `tests/test_optimization_exercises.py` 12 件 OK（約 6 秒）。索引 3 つの衝突は両方の行を残して解いた。マージ後の core は回していない（S181 は L1・L2 とその試験のみ。L3 の試験は上のとおり通る）。
- 漏洩検査: 追加行に `/home/`・ログイン名・メール・トークンなし、`git log main..HEAD --format=%ae` は noreply のみ。

## 残したこと

- ページ側の 4 件（`l3-10` の「`LPSolve` が受ける範囲」、`l3-9` の言い切りと倍率の範囲、`l3-4` の「連続の値に近いのは np=3」）は報告のみ。
- 未再現 1 件（L3-15-3 の SciPy の回数の数え方。SciPy が手元に無い）。
- ソルバーの `solvers/exercises/l3.md` の「バージョン」（5 行目、318 行目に 2 か所）は直していない。
