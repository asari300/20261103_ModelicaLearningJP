# S174 `optimization-exercises`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s174-optimization-exercises` |
| worktree | `.git-worktree/s174-optimization-exercises` |
| Phase | 掘り下げ資料 |
| セッション文書 | `doc/sessions/S174-optimization-exercises/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

最適化・スイープ・同定の掘り下げ資料の L1（15 ページ）と L2（13 ページ）に、確かめる問いを 1 ページ 2〜3 問、全体で 60〜75 問、解答つきで足す。型は S173 のとおり。解答の数字は試験が計算し直す。

## 決めたこと

- 置き場は `book/deep-dive/optimization/exercises/l1.md`・`l2.md`。ページの本文は変えない（S172 が並行して直す。本文の誤りは直さず、報告に位置を書く）。
- 照合の仕組みは S173 の `tests/test_solver_exercises.py` の `parse`・`tokens`・`significant`・`matches` を `tests/opt_ex_common.py` から再利用する。S173 の試験の挙動は変えていない。
- L1 は L1 の本文だけで、L2 は本文と線形代数・微積・確率の初歩で解ける。段の問いは L1 が 3 問、L2 が 4 問。
- L2 は並行ワーカー（fork）に任せた（`l2.md` と `tests/opt_ex_l2.py`）。L1・試験の骨格・入口・サイトの試験・文書は本体が書いた。
- 乱数の問いは種を問題文に書き、解答は「この種ではこうなった」と断る。1 回の結果を一般化しない。
- ユーザーと決めたことは無い（既定で進めた）。

## やったこと

- 新規: `book/deep-dive/optimization/exercises/{l1,l2}.md`、`tests/test_optimization_exercises.py`、`tests/opt_ex_common.py`、`tests/opt_ex_l1.py`、`tests/opt_ex_l2.py`、`doc/sessions/S174-optimization-exercises/{slides.html,解説書.md}`、`doc/yomiyasu/2026-12-23-S174-optimization-exercises.md`、この作業記録。
- 変更: `book/deep-dive/optimization/index.md`（「確かめる問い」の表）、`tests/validation_groups.json`（core に登録）、`tests/test_site_build.py`（確かめる問いへのリンクと見出しの検査）、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`（各 1 行）。

## 検証

- 問い 70 問（L1 39、L2 31）。種類の延べ数は実行 40、手計算 30、誤り 24、解釈 11、段 7（複合の問いは種類ごとに数える）。1 ページ 2〜3 問。
- 実行した（手元）: `python3 tests/test_optimization_exercises.py` 6 件 OK（約 8 秒、上限 20 秒）。解答に書いた数字（小数点・指数つき、または 10 以上の整数）のうち、問題の文で与えた数字を除いた 647 個（L1 387、L2 260）を、試験が関数・式・CSV から計算し直して、書いた桁まで照合する。与えた数字は 496 個（L1 224、L2 272）で、試験の外。ほかに事実の検査（`FACTS`、ハッシュの一致や世代の数など）が L1 に 6 件、L2 に 14 件。
- 実行した（手元）: `npm ci`（188 パッケージ）と Astro のビルド（162 ページ。S173 の 160 に確かめる問い 2 ページ）のあと、`tests/test_site_build.py` 15 件 OK。
- 実行した（手元）: yomiyasu のスキル（run と verify、種類 manual）。意味が変わる恐れ 0 件。
- 実行した（手元）: S175 の監査の申し送り（8 点）を 70 問に 1 問ずつ当てた。数字の誤りは 0 件、理由の説明と問いの文を 20 か所直した（内訳は解説書の「決定と理由」）。L1 の実行の問い 11 問は書いたとおり実行して、解答と一致した。試験は 6 件 OK（約 6 秒）。
- ページの本文の誤り（直していない）: `book/deep-dive/optimization/l1-12-stop-scale-start.md` 41 行目「初期勾配との比にすると、どの `s` でも 11〜12 反復で、誤差はそろいます」。`startstop.unit_study(ts, y)` では、相対の誤差が `s = 0.0001` で 5.16e-9、`s` が 0.01 以上で 6.48e-7 と、2 桁違う（反復の数は 11〜12 でそろう）。同ページ L1-5 の丸め誤差の見積もり 5e-7 K² は、実測の停滞（`gradient.fd_bfgs(ts, y, None, 1e-10)` の最後の勾配 1.86e-5）の約 37 分の 1（本文は見積もりと断っている）。
- 最終の `scripts/validate_all.py`（core、main の S175 を取り込んだ後）: PASS=1064 FAIL=0 SKIP=0（796 秒）。`tests/test_optimization_exercises.py` 6 件と `tests/test_solver_exercises.py`（S175 で拡張）を含む。
- `check_docs.py`: 文書 683 件、リンク 1793 件中の切れ 0 件
- `scripts/validate_repository.py`: 0 validation error(s)（`.yomiyasu/` の作業ファイルを残したままだと 17 件出たので、消してから実行した）
- `scripts/build_figures.py --check`: 44 modules, 471 files, 0 differences, 0 errors
- manifest の `verify`: 最後のコミットで実施
- CI（push 後）: S174 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- セッション記録の `--check`: 親が行う。
- 差分の漏洩検査（`/home/`・ログイン名・メール・トークン）: 追加行 0 件（`git log main..HEAD --format=%ae` は noreply のみ）

## 残したこと

- 試験の外の数字: 問題の文で与えた 496 個と、解答に書いた 10 未満の整数・式の途中の数字（目で確かめた）。
- `mise install --locked` は、全体の pnpm・bun の固定で失敗した。`sh scripts/setup.sh` で `.venv` を作った。
- 問いが引用する本文の数字は S172 が本文を直す前のもの。S172 のマージ後に、問いの数字と本文を突き合わせ直す（引用した値の一覧は解説書の「次回」に書いた）。
- L3 の問いは別のセッション。
