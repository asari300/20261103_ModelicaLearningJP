# S122 `optimization-sweep-research`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s122-optimization-sweep-research` |
| worktree | `.git-worktree/s122-optimization-sweep-research` |
| Phase | 本編の拡張（調査と構成案） |
| セッション文書 | `doc/sessions/S122-optimization-sweep-research/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

所有者の問い「パラメータ最適化やスイープ探索などは網羅している？」について、いまの教材の棚卸し、話題の地図、道具、FMI との接点、実験の案、構成案（2 案を比べて推奨 1 つ）、網羅性の点検を調査する。調査と構成案だけで、本文・`catalog/`・`site/`・`CLAUDE.md`・`.github/` は変えない。マージと push は親。

## 決めたこと

- 構成は (ア) 章の外の `book/deep-dive/optimization/` を推奨（既定のまま進めた判断。所有者の判断待ち）。
- 新しい依存（SciPy・SALib・pyDOE・Optuna・OMPython）は入れず、判断待ちにした。
- MathWorks は HTTP 403 のため回避せず、WebSearch の要約だけ（要旨）。数値実験・`omc` の実行はしていない（`omc --version` が 1.27.2 を返すことだけ確認）。

## やったこと

- 新規: `doc/research/optimization-sweep-2026-12-16.md`、`doc/research/sources-optimization-sweep-2026-12-16.json`（62 件。body 29・partial 9・summary 22・not_fetched 2、構文と id の重複なしを Python で検査）、`doc/sessions/S122-optimization-sweep-research/{slides.html,解説書.md}`、この記録。
- 変更: `doc/sessions/README.md`・`doc/plan/rebuild.md` に各 1 行。
- 直読（raw・HTML・API を curl で保存して読んだ）: OpenModelica の手引き 2 本と v1.27.2 のソース 3 本、OMOptim・OMSens・OMSysIdent・OMPython 4.1.0、FMI 3.0.2 と 2.0.5 の adoc と公開 HTML、FMPy・PyFMI・SciPy・ModestPy・scikit-optimize・Optuna・SALib・pyDOE・BoTorch・Optimization.jl・GenOpt・BOPTEST・Dakota・Modelon OCT・Dymola の紹介ページ・Wikipedia の JModelica.org。合計 36 件の出典。
- 発見: OMOptim は 1.28 を最後に削除され archive 済み（手引きの節は残る）。OMPython 4.1.0 に `ModelicaSystemDoE`（全組合せ・並列）がある。FMI 2.0.5 に随伴微分は無い。熱 FMU は `fmi2GetFMUstate` などが `fmi2Error`。

## 検証

数字で書く。

- 台帳 JSON: 62 件、id の重複 0、キー集合 1 種類、不正な read_level 0。
- 直読: 36 件（外部）。取得できなかった出典: MathWorks（HTTP 403）、JCGM 101 の本文（HEAD のみ）。
- 【未確認】: 22 件（報告の 9 節）。
- 実行した数値実験: 0。`omc` の実行: `omc --version` のみ。
- `.venv/bin/python scripts/validate_all.py`: 締めの検査で記録（下）。
- CI の結果: S122 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 締めの検査

- `.venv/bin/python scripts/validate_all.py`（core）: PASS=350 FAIL=0 SKIP=0。
- `.venv/bin/python scripts/validate_repository.py`: 0 件のエラー。
- `python3 -I .claude/skills/session-docs/check_docs.py`: 文書 501 件・相対リンク 1357 件・切れ 0 件、S122 の slides.html は OK。
- 追跡ファイルの漏洩検査（`/home/`・`@`・ログイン名）: 追加分に 0 件。コミットの作者メールは noreply。
- 最後のコミットで `scripts/handoff.py build --base "$(git rev-parse HEAD)"` → `verify`。
- 未実行: `mise run check` の全体（core は上で実行）、数値実験、`omc` の実験、CI（上の「CI の結果」の欄のとおり）。

## 残したこと

- 所有者の判断待ち 9 件（解説書の「次回」）。
- S119 の掘り下げ資料と段・命名をそろえる。
