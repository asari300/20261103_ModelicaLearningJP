# S119 `solver-research`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s119-solver-research` |
| worktree | `.git-worktree/s119-solver-research` |
| Phase | 本編 第 4 波（所有者の指示の反映。教材の追加の準備） |
| セッション文書 | `doc/sessions/S119-solver-research/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

所有者の 2026-12-16 の指示（ソルバーの教材を大学入学レベルから掘り下げる形で、要件 12 個、網羅的に）のために、3 体の調査ワーカー（A 数学、B ツール、C FMI・連成・CAE）が書いた 6 ファイルを統合役として検査・照合・統合し、入口と教材の構成案、実験の計画を書く。本文の章は書かない。main の取り込みは親が行う。

## 決めたこと

- 要の事実は、要約を経由せず、curl で取れる原文（raw のソース・rst・adoc、docs の HTML）で取り直す。403・404 は回避しない。
- 台帳 3 本の形は統一せず、`recheck_s119` を足す。試験 `tests/test_solver_sources.py` を足す。
- 構成案の置き場所は (ア) 章の外 `book/deep-dive/solvers/` を推奨（既定。判断待ち）。
- 本文（05・21・27 章など）は直さず、食い違いを入口の 8 節に一覧する。

## やったこと

- 台帳の検査（JSON の構文、id の重複、URL の形、絶対パス）。B の引用 44 件の出典を取り直した本文と機械照合。
- 要の事実 33 件を原文で照合し、A・B・C の 6 か所を直した（C の OpenModelica の CS の既定と 1.27.2 の手引き、C の「Modelica の既定は DASSL」、C の Rumoca の実験、B の GMRES の出どころ、PyFMI の版、FMPy・OMSimulator・auto の追記、A の Dormand–Prince の係数の行）。
- 入口 `doc/research/solvers-2026-12-16.md`、セッション文書、索引・計画の行、この記録。

## 検証

数字で書く。区分は、実行した（手元）／未実行。

- 実行した（手元）: 台帳 3 本は JSON として読める。出典は A 92・B 69・C 79 の計 240、id の重複 0、絶対パス・メールの混入 0。URL が http(s) でないのは 5 件（B11 は記録のパス、C の 75〜78 は `repo:`）で、いずれもこのリポジトリ内のファイル。
- 実行した（手元）: 引用の機械照合は、B の引用を持つ 44 件の出典のうち 37 件が逐語で一致、7 件が不一致。不一致 7 件のうち 6 件（B20・B34・B37・B42・B59・B60）は別に原文を直接読んで一致を確かめた。残る B51（Wolfram の許容誤差の既定）は要約経由のまま。C の `evidence` は言い換えで、機械照合はしていない。
- 実行した（手元）: 照合は 33 件。一致 23、一致で追記 5、食い違い 3（OpenModelica 1.27.2 の CS の FMU の既定が Forward Euler、CVODE の GMRES の助言の出どころ、PyFMI の版）、取れなかった 2（OpenModelica v1.27.0 の手引きと Simulink の `relative-tolerance.html` が 404、Hairer の unige.ch が 403）。Dormand–Prince の係数は、SciPy の `rk.py` の分数と一致し、厳密な有理数で行和 = `c`、重みの和 = 1、FSAL、5 次の重みが次数条件 k = 0〜4、4 次の重みが k = 0〜3 を満たすことを計算で確かめた。
- 実行した（手元）: `python3 -I tests/test_solver_sources.py` は 2 件が通った。`.venv/bin/python scripts/validate_all.py`（core）は `PASS=352 FAIL=0 SKIP=0 EXPECTED_FAIL=0`（S118 の 350 から、S119 の 2 件が増えた）。
- 実行した（手元）: `.claude/skills/session-docs/check_docs.py` は `S119-solver-research/slides.html` を含め全デッキ OK、リンクは文書 500 件・相対リンク 1362 件・切れ 0 件。`validate_repository.py` は 0 validation error(s)。
- 未実行: omc・Rumoca・FMU・numpy の実験（計画だけ。依頼で今回は回さない）、`mise run check` と `lang:test` と `fmi:test`（触っていない）、`render_slides.py`（Playwright の描画の検査。CI の `browser` ジョブに任せる）、`build_slides.py`・`build_catalog.py`（`book/`・`catalog/` を触っていない）。
- 外部への要求: 利用者の名前・メール・このリポジトリの名前は送っていない。要求先は raw.githubusercontent.com、api.github.com（公開の読み取り）、openmodelica.org、specification.modelica.org、fmi-standard.org、pypi.org、netlib.org、docs.sciml.ai、mathworks.com、unige.ch。
- ステージした差分の漏洩検査: 下の「締めの検査」。
- CI の結果: S119 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 締めの検査

- 実行した（手元）: `.venv/bin/python scripts/validate_all.py`（core）は `PASS=352 FAIL=0 SKIP=0 EXPECTED_FAIL=0`。
- 実行した（手元）: `.venv/bin/python scripts/validate_repository.py` は 0 validation error(s)。
- 実行した（手元）: `check_docs.py` はデッキ全件 OK、リンクは文書 500 件・相対リンク 1362 件・切れ 0 件。
- ステージした差分の漏洩検査: ログイン名・メール・トークンの文字列は 0 件（`/hom` と `e/` を含む絶対パスも 0 件）。`git log main..HEAD --format=%ae` は noreply のアドレスだけ。
- `scripts/handoff.py build --base <最後の内容コミット>` → `verify`: 最後のコミット（manifest の再生成）で実行する。結果は報告に書く。

## 残したこと

解説書の 5 節と、入口の 7.2 節（判断待ち 22 件、既定つき）。05・21・27 章の食い違い 7 件は入口の 8 節に一覧した（本文は直していない）。
