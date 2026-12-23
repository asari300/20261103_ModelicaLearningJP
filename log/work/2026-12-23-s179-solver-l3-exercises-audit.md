# S179 `solver-l3-exercises-audit`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s179-solver-l3-exercises-audit` |
| worktree | `.git-worktree/s179-solver-l3-exercises-audit` |
| Phase | 掘り下げ資料 |
| セッション文書 | `doc/sessions/S179-solver-l3-exercises-audit/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

S176 が書いたソルバー L3 の確かめる問い 31 問を、書き手とは別の読み手として、解答を見る前に解き直して監査し、再現できた誤りを直す。特に、試験が弱められていないか、ページが【未確認】とした事柄を事実として述べていないか、「選ぶ」の答が 1 つに決まるか、任意の実行が記録と合うか。

## 決めたこと

- 書き手の解説書は、自分の解き直しを終えるまで読まなかった。
- 直すのは再現できた誤りだけ。問いの数（31）と見出しの型は変えない。ページ本文と `src/` は触らない（見つけた 2 件は報告のみ）。
- 「各種類 5 問以上」を戻すため、L3-5-2 に「解釈」を足した。
- `mise install --locked` は全体の bun・pnpm の固定で失敗したので、`sh scripts/setup.sh` で `.venv` を作った。
- ユーザーと決めたことは無い（既定で進めた）。

## やったこと

- 新規: `doc/audit/2026-12-23-solver-exercises-l3.md`、`doc/sessions/S179-solver-l3-exercises-audit/{slides.html,解説書.md}`、`doc/yomiyasu/2026-12-23-S179-solver-l3-exercises-audit.md`、この記録。
- 変更: `book/deep-dive/solvers/exercises/l3.md`（12 件の指摘の直し）、`tests/test_solver_exercises_l3.py`（基準を 5 に戻す、FACT 4 件を拡張、言い回しの検査を追加）、索引 3 つ（`doc/sessions/README.md`、`doc/yomiyasu/README.md`、`doc/plan/rebuild.md`）。

## 検証

- 実行した（手元）: 31 問を解き直し（`src/Python/solvers/` の関数を問いの呼び方で実行。数秒）。解答の数字に誤りは 0 件。誤りは条件と言い切りの 13 件（中 4、低 8、未再現 1）。
- 実行した（手元）: omc 1.27.2 で L3-1-1（`-noRootFinding`）・L3-1-3（`-cvodeLinearMultistepMethod`、`-lv=LOG_SOLVER`）を一時フォルダで実行。記録の CSV と全桁一致。Rumoca・FMPy は手元に無く未実行。
- 実行した（手元）: `tests/test_solver_exercises_l3.py` 7 件 OK（約 1 秒）。直す前の l3.md では 2 件が失敗することを確かめた。
- 実行した（手元）: yomiyasu のスキル（run、種類 manual、`--no-record`。verify は未実行）。
- 実行した（手元、main a3f7317 を取り込んだ状態）: `scripts/validate_all.py` core 1087 件 PASS 1087・FAIL 0・SKIP 0（約 585 秒）、`check_docs.py` OK（文書 700 件・相対リンク 1818 件・切れ 0 件）、`validate_repository.py` 0 エラー、`build_figures.py --check` 45 モジュール・482 ファイル・差分 0・エラー 0、`mise run site:check` 15 件 OK（163 ページ）。漏洩検査: 追加行に `/home/`・ログイン名・メール・トークンなし、`git log main..HEAD --format=%ae` は noreply のみ。
- 未実行: S178（L3-6 の「約 1.09 s」「106 回」の本文の直し）は main に未着。入ったあと、L3-6-1・L3-6-2・L3-9-1 の見直しを親が確かめる（cvode_events.csv の 68/106/125/127/127 は S178 の直しの影響を受けない見込み）。
- CI: S179 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）。

## 残したこと

- ページ側の 2 件（`l3-5` の「通信刻みに依らず」、`l3-11` の「`S = W`」）は報告のみ。
- 未再現 1 件（L3-7-1(b) の「入力の扱いが決める」。部品の順序を替えても結論は変わらなかった）。
