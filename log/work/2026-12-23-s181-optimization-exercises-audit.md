# S181 `optimization-exercises-audit`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s181-optimization-exercises-audit` |
| worktree | `.git-worktree/s181-optimization-exercises-audit` |
| Phase | 掘り下げ資料 |
| セッション文書 | `doc/sessions/S181-optimization-exercises-audit/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

S174 が書いた最適化の確かめる問い（L1 の 39 問、L2 の 31 問）を、書き手とは別の読み手として、解答を見る前に解き直して監査し、再現できた誤りを直す。特に、種を替えて結論が反転しないか、試験が弱められていないか、実行の問い 40 問が書かれたとおりに動くか、過去の監査が直した誤解が戻っていないか。

## 決めたこと

- 書き手の解説書は、自分の解き直しを終えるまで読まなかった。
- 直すのは再現できた誤りだけ。問いの数（39・31）と見出しの型は変えない。ページ本文と `src/` は触らない（見つけた 3 件は報告のみ）。
- 「各種類 8 問以上」を戻すため、L2-6-2 に「段」を足した（段は 7 → 8 問）。
- `mise install --locked` は全体の bun・pnpm の固定で失敗したので、`sh scripts/setup.sh` で `.venv` を作った。
- main（S180 の L3、S178 のページ修正）を取り込んだ。S178 が書き換えた L1-9・L1-12・L2-6・L2-10 のページを引く問いを見直し、答 L1-12-2(b) と L2-10-1(c) の 2 件を直した（`open_causes_opt.py` の再計算を CHECK と FACT に使った）。S180 の L3（`l3.md`、`opt_ex_l3.py`）は触っていない（S182 が監査する）。
- ユーザーと決めたことは無い（既定で進めた）。

## やったこと

- 新規: `doc/audit/2026-12-23-optimization-exercises.md`、`doc/sessions/S181-optimization-exercises-audit/{slides.html,解説書.md}`、`doc/yomiyasu/2026-12-23-S181-optimization-exercises-audit.md`、この記録。
- 変更: `book/deep-dive/optimization/exercises/{l1,l2}.md`（19 件の指摘の直し）、`tests/opt_ex_l1.py`・`tests/opt_ex_l2.py`（FACT 7 件を足し 4 件を拡張、CHECK の追加）、`tests/test_optimization_exercises.py`（基準を 6 から 8 に戻す 1 行）、索引 3 つ。

## 検証

- 実行した（手元）: 70 問を解き直し。解答の数字の誤りは 0 件。指摘は 19 件（中 4、低 15。うち 2 件は S178 取り込み後）、確認済み 19、直した 19、未再現 0。
- 実行した（手元）: 実行の問い 40 問（L2 は 18 問全部、L1 はコードブロックのある 11 問を問いの文のとおり、残りは試験と同じ呼び出し）。どれも 1 秒未満。
- 実行した（手元）: 種の替え（L2-4-2 は 14 通り、L2-5-2 は 142〜151 と 1〜9、L2-11-1 は 12 通り、L2-13-2 は 4 つの窓）。反転は L2-5-2 だけ。
- 実行した（手元）: `tests/test_optimization_exercises.py` 6 件 OK（約 6 秒）。Python 3.12.14・3.13.15・3.14.7・3.14.10 の差による違いなし（直す前の版で確認）。
- 実行した（手元）: yomiyasu のスキル（run、`--no-record`、L1・L2 の直す前と直したあとで 1 回ずつ。verify は未実行）。
- 閉じの検査（`validate_all.py` core、`check_docs.py`、`validate_repository.py`、`build_figures.py --check`、`mise run site:check`、handoff）の件数は、最終報告に書く。
- CI: S181 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- ページ側の 3 件（`l2-13` の 252 W、`l1-3`・`l2-1`・`l2-5` の σ = 0.115 の丸め、`l2-5` の表が 1 本の連鎖）は報告のみ。
