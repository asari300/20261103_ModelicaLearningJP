# S123 `solver-deep-dive-l1`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s123-solver-deep-dive-l1` |
| worktree | `.git-worktree/s123-solver-deep-dive-l1` |
| Phase | ソルバーの教材（S119 の構成案の最初の実装） |
| セッション文書 | `doc/sessions/S123-solver-deep-dive-l1/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が `/finish-session` でコピー） |

## 依頼

所有者の 2026-12-16 の指示「ソルバーの教材を、大学入学レベルから少しずつ掘り下げる形で作る。低レイヤに近い数学的な部分のため、まずは外観だけ示して必要に応じて学習者が能動的に学ぶ形がいいかも」。S119 の構成案（L0 = 05 章、L1 8・L2 8・L3 9 ページ、入口 1、置き場所は章の外 `book/deep-dive/solvers/`）の最初の実装として、型を固める。親から S123 としてワーカー（Sonnet）に渡された。マージと push は親。

## 決めたこと

- 置き場所は `book/deep-dive/solvers/`（D18 の既定）。ページの型・字数の目安（2500〜4000 字）・敬体（D20・D22 の既定）。ユーザーと決めたことではなく、S119 の判断待ちの既定どおり。
- 実験は numpy でなく標準ライブラリだけの Python。core の `.venv` に numpy が無く、新しい依存を入れない指示のため（親の指示は「numpy だけ」だったが、core で回すには標準ライブラリだけにするしかなかった）。
- X02 は係数の検算に、行和・重みの和だけでなく、根つき木の次数条件（17 個）の全部を使った。S119 の照合（`Σ b c^k = 1/(k+1)`）より強い。
- 05 章は元から 5936 字で型 B の上限 4000 字を超えていた。最初は導線を 1 文（+67 字）足したが、「すでに超えている章は 1 字も増やさない」決まりで差し戻された。同じ段落の言い換えを詰めても、導線の増分（最小で 41 字、URL を含む）を消せなかったので、05 章は変えず（5936 字のまま）、導線は `book/index.md` の目次だけにした。
- 参考文献は [309]〜[314]。直読（今回 curl で取得して読んだ）3 件は `本文`、Wikipedia と教科書の書誌は `要旨`。
- 折りたたみ（`<details>`）と marimo ノートは入れていない。

## やったこと

- `book/deep-dive/`: `README.md`、`_TEMPLATE.md`、`solvers/index.md`、`solvers/l1-3-explicit-implicit.md`、`l1-4-order-accuracy.md`、`l1-5-stiffness.md`。
- `src/Python/solvers/{rk,experiments}.py`、`src/Python/figures/fig_solvers.py`、`data/solvers/`（CSV 7・SVG 3）。
- `tests/test_solver_experiments.py`、`tests/test_deep_dive_shape.py`（どちらも `tests/validation_groups.json` の core）。`tests/test_site_build.py` に 1 件。
- `site/`: `deepdive` のコレクション、`pages/deep-dive/[...slug].astro`、リンクの書き換え、段のバッジ、ヘッダの「掘り下げ」、`site/README.md`。
- `book/index.md` に導線（05 章は変えない）、`book/glossary.md` に 9 項、`book/references.md` と `doc/research/sources-book.json` に [309]〜[314]（件数の表: 本文 99 → 102、要旨 85 → 88、合計 199 → 205）。`slides/chapters/05-numerics.html` を作り直し。`CLAUDE.md` の 2 節の表の `book/` の行に `deep-dive/` を 1 か所。
- `doc/sessions/S123-solver-deep-dive-l1/`、`doc/sessions/README.md`、`doc/plan/rebuild.md`。

## 検証

実行した（手元、Python 3.14.7）。OpenModelica・実 FMU・Rumoca・CI は今回回していない。

- 実験の数値: X01 の観測次数（刻み 0.0078125 s）Euler 1.00・Heun 2.01・RK4 4.01。誤差 1e-3 V 以下に要る `f` の評価は 1280・160・40 回。RK4 は 3.44e-15 V で下げ止まる。X04 の限界 `dt=0.002` s（100 歩後の大きさ 1、0.00199 s で 0.366、0.00201 s で 2.7）。2 蓄熱体の系は陽 Euler が 0.0025 s 以上で発散、陰 Euler は 0.02 s（250 歩）で誤差 0.00182。X02 は 4 つの表の次数が全部の木の条件で 1・2・4・5、DOPRI5 は FSAL、行和 = c、重みの和 = 1、`b̂` は 4 次。
- `.venv/bin/python scripts/validate_all.py`（core）: PASS=381 FAIL=0 SKIP=0 EXPECTED_FAIL=0。
- `.venv/bin/python scripts/validate_all.py --site`（`mise run site:check` の後）: SITE PASS=10 FAIL=0 SKIP=0。サイトは 80 ページ（75 → 80。`/deep-dive/` が 5）。
- `tests/test_solver_experiments.py` 19 件、`tests/test_deep_dive_shape.py` 10 件、`tests/test_references_status.py` 7 件、`tests/test_book_shape.py`（36 章）に失敗なし。
- `python3 scripts/validate_repository.py`: 0 件。`build_figures.py --check`: 25 モジュール、146 ファイル、差 0、誤り 0。`build_slides.py`: 36 章・489 枚（05 章を戻したので、`slides/` は main と同じ）。
- ページの字数（`inventory.py` の数え方）: L1-3 3462、L1-4 3032、L1-5 3353。05 章: 5936 → 5936（変えていない。上限 4000 はすでに超過）。
- `check_docs.py`、`handoff.py`、漏洩検査: 下の表。
- CI の結果: S123 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

| 検査 | 件数 |
| --- | --- |
| `check_docs.py`（デッキ・リンク） | スライド 120 件 OK / 文書 507 件・相対リンク 1377 件中の切れ 0 件 |
| `handoff.py build` → `verify` | 1290 ファイル、verified（最後のコミットで作り直した） |
| ステージした差分の漏洩検査（`/home/`・ログイン名・メール・トークン） | 0 件 |

## 残したこと

- 残り 22 ページ（L1-1・L1-2・L1-6・L1-7・L1-8、L2 の 8、L3 の 9）。順番の提案と所有者の判断待ち（8 件）は解説書の「次回」。
- 調査の 8 節の「既存の本文の食い違い 7 件」（05・21・27 章）は直していない。
- 推敲（yomiyasu）はかけていない。
- 実験の marimo ノート、`<details>` の折りたたみは入れていない。
